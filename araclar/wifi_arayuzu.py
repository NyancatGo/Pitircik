# -*- coding: utf-8 -*-
"""Pıtırcık Wi-Fi penceresi: robotun hangi Wi-Fi'a gireceğini seçtirir, robotu USB'den oraya bağlar.

wifi_arayuzu.bat ile açılır. Sayfa yalnız bu bilgisayara açıktır (127.0.0.1); pencere kapanınca program da kapanır.
Şifre doğrudan robota gider: dosyaya, günlüğe ve sayfaya yazılmaz. Robotun yazılımını ve köprüyü değiştirmez.
Ek paket istemez. Pencere açılmazsa aynı işi wifi_ayarla.bat yazıyla yapar."""
import codecs
import hmac
import http.client
import ipaddress
import json
import os
import re
import secrets
import socket
import socketserver
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
SAYFA = Path(__file__).with_name("wifi_arayuzu.html")
PORT = 5051
KOPRU_PORT = 5000
ETKIN_IP = "192.168.137.1"          # Windows Mobil Etkin Nokta açıkken laptop hep bu adrestedir
TARAMA_SN = 5.0                     # Windows bir taramayı en geç 4 saniyede bitirir
AG_UNUT_SN = 25.0                   # tarama sırasında liste boşalabilir; ağ hemen kaybolmasın
SESSIZ_SN = 1800                    # sayfa kapandığını bildiremediyse program en geç bu kadar sonra kapanır
GIRIS_SN = 20                       # robot bir ağa 2-5 sn'de girer; geç girerse sayfa bunu köprüden yine görür
KOPRU_SN = 10                       # robotun ilk denemesi 4 sn sürebilir, sonra 1,5 sn'de bir dener


# --------------------------------------------------------------------------
# Robotla konuşma (USB seri port)
# --------------------------------------------------------------------------
class RobotSustu(Exception):
    """Robot beklenen cevabı vermedi."""


DURUM = re.compile(r"surum=(\S+) WiFi=(OK|YOK) IP=(\S+) RSSI=(-?\d+) \| Kopru=(OK|YOK) openai=(var|yok)")
ACILIS = re.compile(r"ESP-ROM|Pitircik aciliyor")
HABER = re.compile(r"Wi-Fi baglandi|/ping -> HTTP -?\d+.*\n")        # beklenen an geldi: durumu hemen sor


class Konusma:
    """Komutu yazar, cevabını bekler. Robotun yazdıkları günlüğe düşer, şifre düşmez."""

    def __init__(self, hat, gunluk, adim):
        self.hat, self.gunluk, self.adim, self.yazi = hat, gunluk, adim, ""
        self._coz = codecs.getincrementaldecoder("utf-8")("replace").decode
        self._yarim, self._son_durum = "", None

    def dinle(self, sn, kalip=None, bas=0):
        """Kalıp gelene kadar en fazla sn saniye okur; eşleşmeyi ya da None döner."""
        son = time.monotonic() + sn
        while True:
            gelen = self._coz(self.hat.oku())
            if gelen:
                self.yazi += gelen
                *satirlar, self._yarim = (self._yarim + gelen).split("\n")
                for satir in satirlar:                  # /durum sürekli sorulur; değişince durum() tek satır yazar
                    if not satir.startswith("[Durum]"):
                        self.gunluk(satir.rstrip("\r") + "\n")
            bulunan = re.search(kalip, self.yazi[bas:]) if kalip else None
            if bulunan or time.monotonic() >= son:
                return bulunan
            if not gelen:
                time.sleep(0.04)

    def durum(self, sn=2.0):
        """/durum cevabı: {'surum', 'wifi', 'ip', 'rssi', 'kopru', 'openai'}. Cevap gelmezse None."""
        bas = len(self.yazi)
        self.hat.yaz(b"/durum\n")
        b = self.dinle(sn, DURUM, bas)
        if not b:
            return None
        if (b[2], b[3], b[5], b[6]) != self._son_durum:
            self._son_durum = (b[2], b[3], b[5], b[6])
            self.gunluk(f"[Durum] {b[0]}\n")
        return {"surum": b[1], "wifi": b[2] == "OK", "ip": b[3], "rssi": int(b[4]), "kopru": b[5] == "OK", "openai": b[6] == "var"}

    def tanis(self, bas=0):
        """Robot /durum'a cevap verene kadar bekler. Kart yeni açıldıysa (~15 sn) açılışının bitmesini bekler."""
        basla = time.monotonic()
        while True:
            d = self.durum()
            if d:
                return d
            aciliyor = ACILIS.search(self.yazi, bas)
            if aciliyor:
                self.adim("acilis")
            if time.monotonic() - basla > (45 if aciliyor else 12):
                raise RobotSustu("/durum")

    def sor(self, komut, cevap, gizli=None):
        """Komutu cevabı gelene kadar en fazla üç kez yollar."""
        for _ in range(3):
            bas = len(self.yazi)
            self.gunluk(f"> {gizli or komut}\n")
            self.hat.yaz(f"{komut}\n".encode("utf-8"))
            if self.dinle(2.5, cevap, bas):
                return
            if ACILIS.search(self.yazi, bas):           # kart tam o sırada yeniden başladı: açılışta yazılan kaybolur
                self.tanis(bas)
        raise RobotSustu(komut.split()[0])


def robotu_bagla(hat, hedef, sifre, adim, gunluk, kopru_acik):
    """Robotu hedef ağa bağlar. Dönen: {'kod', 'ip', 'rssi', 'surum'}; kodların açıklaması wifi_arayuzu.html'de.

    hedef: 'ad', 'ip' (köprünün adresi), 'onek' (alt ağ boyu), 'ayni' (laptop da bu ağda) ve
    'yeni' (ad ile şifre robota yazılsın; değilse robotun kayıtlı ağı kalır, yalnız köprü adresi yenilenir)."""
    r = Konusma(hat, gunluk, adim)
    adim("konus")
    r.dinle(0.3)                                        # robotun eskiden kalmış yazıları
    hat.yaz(b"\n")                                      # yarım kalmış bir satır varsa kapansın
    d = r.tanis()
    adim("yaz")
    r.sor(f"/kopru {hedef['ip']}", r"Kopru adresi: \S+ ")
    r.sor("/cevrimici", "Cevrimici mod")
    bas = len(r.yazi)
    if hedef["yeni"]:
        r.sor(f"/ssid {hedef['ad']}", "SSID kaydedildi")
        r.sor(f"/sifre {sifre}", "Sifre kaydedildi", gizli="/sifre ••••••")
        uygulama = re.compile("Wi-Fi yeniden kuruluyor")
    else:
        r.sor("/baglan", "Baglaniliyor")
        uygulama = re.compile(r"/ping -> HTTP -?\d+")
    adim("wifi")

    ag = ipaddress.ip_network(f"{hedef['ip']}/{hedef['onek']}", strict=False)
    basla, uygulandi, girdi, iyi, gorulen = time.monotonic(), None, None, 0, bas

    def bitti(kod):
        return {"kod": kod, "ip": d["ip"], "rssi": d["rssi"], "surum": d["surum"]}

    while True:
        r.dinle(0.6, HABER, gorulen)
        gorulen = len(r.yazi)
        d = r.durum() or d
        simdi = time.monotonic()
        if uygulandi is None and uygulama.search(r.yazi, bas):
            uygulandi = simdi
        if hedef["yeni"] and uygulandi is None:         # robot konuşuyorsa yeni ağa sözü bitince geçer
            if simdi - basla > 45:
                raise RobotSustu("/sifre")
            continue
        if not d["wifi"]:
            girdi, iyi = None, 0
            adim("wifi")
            if simdi - (uygulandi or basla) > GIRIS_SN:
                return bitti("girilemedi")
            continue
        girdi = girdi or simdi
        burada = ipaddress.ip_address(d["ip"]) in ag
        if d["kopru"] and uygulandi is not None:        # /kopru bu işareti sıfırlar: yeni adrese ulaşıldı
            iyi += 1
            if d["openai"] and (burada or iyi > 2):
                return bitti("tamam")
            if iyi > 5:                                 # robot anahtarı /ping'den öğrenir, o biraz gecikebilir
                return bitti("tamam" if d["openai"] else "openai_yok")
            continue
        iyi, sn = 0, simdi - girdi
        if not hedef["ayni"]:
            if sn > 2:
                return bitti("laptop_uzak")
        elif not burada:
            if sn > 4:
                return bitti("baska_ag" if hedef["yeni"] else "eski_ag")
        else:
            adim("kopru")
            if sn > 1 and not kopru_acik():
                return bitti("kopru_kapali")
            if sn > KOPRU_SN:                           # 403: ağ tanınmıyor. Köprü cevap verdiği hâlde "yok" ise imza tutmuyor
                yazilan = r.yazi[bas:]
                return bitti("kopru_red" if "HTTP 403" in yazilan else
                             "kopru_kimlik" if "HTTP 401" in yazilan or "/ping -> HTTP 200" in yazilan else "kopru_ulasilmadi")


# --------------------------------------------------------------------------
# Durum ve iş
# --------------------------------------------------------------------------
def yerelden(port, yol, baslik=None, sn=1.5):
    """Bu bilgisayardaki sunucudan JSON; reddederse (401, 403) boş sözlük. Kapalıysa OSError.

    Açık port bağlantıyı hemen kabul eder. Windows kapalı portu 2 saniye dener, o yüzden bağlanmaya 0,3 sn verilir."""
    c = http.client.HTTPConnection("127.0.0.1", port, timeout=0.3)
    try:
        c.connect()
        c.sock.settimeout(sn)
        c.request("GET", yol, headers=baslik or {})
        y = c.getresponse()
        ham = y.read(65536)
        return json.loads(ham) if y.status == 200 else {}
    except http.client.HTTPException as e:
        raise OSError(str(e)) from None
    finally:
        c.close()


def kopru_kabul_eder(ip, onek):
    """Köprü robotu yalnız dar bir özel ağdan kabul eder (pitircik_kopru._robot_agi ile aynı ölçü)."""
    ag = ipaddress.ip_network(f"{ip}/{onek}", strict=False)
    return ag.is_private and ag.prefixlen >= 22


def metin_hatasi(metin, en_az, en_cok):
    """Robotun seri komutla alamayacağı metin: kısa, uzun, kenarı boşluklu (robot kırpar) ya da satır sonlu."""
    boy = len(metin.encode("utf-8"))
    if boy < en_az:
        return "kisa"
    if boy > en_cok:
        return "uzun"
    return "bosluk" if metin != metin.strip(" ") or re.search(r"[\x00-\x1f\x7f]", metin) else None


class Merkez:
    """Laptopun, robotun ve köprünün durumunu toplar; robotu bağlama işini yürütür."""

    def __init__(self, laptop, kopru=KOPRU_PORT, kayit=KOK / "kayitlar"):
        self.laptop, self.kopru, self.kayit = laptop, kopru, Path(kayit)
        self.anahtar = secrets.token_urlsafe(24)
        self.kilit = threading.RLock()
        self.portlar, self.gorulen = [], {}
        self._wifi, self._wifi_an, self._son_kartlar = {"hata": None, "bagli": {}, "aglar": []}, -99.0, None
        self.yer = {"ad": "", "tur": None, "ip": None, "onek": 24, "etkin": None}
        self.tarama_an, self.tara_iste, self._adlar = 0.0, True, {}
        self.kopru_acik, self.openai, self.canli, self.kopru_gorur, self._kopru_kacti = False, False, None, False, 0
        self.is_, self.gunluk, self.degisti = None, "", 0.0
        self.sessiz, self.kapandi, self.bakilan = 0, False, set()
        try:
            self.bilinen = str(json.loads((self.kayit / "robot_wifi.json").read_text(encoding="utf-8"))["ad"])
        except (OSError, ValueError, KeyError, TypeError):
            self.bilinen = None

    # --- toplama
    def yaz(self, parca):
        """Ayrıntılar bölümünde görünen günlük; yalnız bellekte durur."""
        with self.kilit:
            self.gunluk = (self.gunluk + parca)[-12000:]

    def _bir_kez(self, kim, sor):
        """PowerShell isteyen ad: bulununca bir daha sorulmaz, bulunamazsa 30 sn sonra yeniden sorulur."""
        an, ad = self._adlar.get(kim, (None, ""))
        if an is None or not ad and time.monotonic() - an > 30:
            ad = sor()
            self._adlar[kim] = (time.monotonic(), ad)
        return ad

    def laptopa_bak(self):
        """Robotun portu, laptopun adresi ve çevredeki ağlar."""
        portlar, kartlar, simdi = self.laptop.robot_portlari(), self.laptop.kartlar(), time.monotonic()
        with self.kilit:
            tara, self.tara_iste = self.tara_iste, False
            self.tarama_an = simdi if tara else self.tarama_an
        # Windows 11 her Wi-Fi sorgusunda konum simgesini yakar: tarama sürmüyor ve ağ değişmediyse seyrek sor.
        ara = 0 if simdi - self.tarama_an < TARAMA_SN + 2 or kartlar != self._son_kartlar else 3 if self._wifi["hata"] else 10
        if simdi - self._wifi_an >= ara:
            self._wifi, self._wifi_an, self._son_kartlar = self.laptop.wifi(tara), simdi, kartlar
            with self.kilit:
                self.gorulen.update({a["ad"]: (simdi, a) for a in self._wifi["aglar"]})
        wifi = self._wifi
        baglantilar = [k for k in kartlar if k["ip"] != ETKIN_IP and (k["tur"] == "wifi" or k["tur"] == "kablo" and k["cikis"])]
        baglantilar.sort(key=lambda k: (k["tur"] != "wifi", k["kimlik"] not in wifi["bagli"]))
        yer = {"ad": "", "tur": None, "ip": None, "onek": 24, "etkin": None}
        if baglantilar:
            k = baglantilar[0]
            yer.update(tur=k["tur"], ip=k["ip"], onek=k["onek"])
            if k["tur"] == "wifi":
                yer["ad"] = wifi["bagli"].get(k["kimlik"]) or self._bir_kez(k["ip"], lambda: self.laptop.baglanti_adi(k["sira"]))
        if any(k["ip"] == ETKIN_IP for k in kartlar):
            yer["etkin"] = self._bir_kez(ETKIN_IP, self.laptop.etkin_nokta_adi)
        else:
            self._adlar.pop(ETKIN_IP, None)
        with self.kilit:
            self.portlar, self.yer = portlar, yer
            self.gorulen = {ad: g for ad, g in self.gorulen.items() if simdi - g[0] < AG_UNUT_SN}

    def kopru_acik_mi(self):
        try:
            return isinstance(yerelden(self.kopru, "/ping", sn=1.0), dict)
        except (OSError, ValueError):
            return False

    def kopruye_bak(self):
        """Köprü açık mı, robot şu an ona bağlı mı? Robotun durumunu telefon uygulamasının yolundan okur."""
        acik, openai, canli, gorur = False, False, None, False
        try:
            openai = yerelden(self.kopru, "/ping").get("openai") is True
            acik = True
            anahtar = (self.kayit / "uygulama_anahtari.txt").read_text(encoding="ascii").strip()
            durum = yerelden(self.kopru, "/uygulama/durum", {"X-Uygulama-Anahtari": anahtar})
            robot, gorur = durum.get("robot") or {}, "robot" in durum
            # Köprü son nabızdan sonra 12 sn daha "çevrimiçi" der: robotun ağı değiştiyse eski nabız sayılmaz.
            if robot.get("cevrimici") and time.monotonic() - float(robot.get("son_gorulme_sn") or 0) > self.degisti:
                canli = {"ip": str(robot.get("ip") or ""), "rssi": robot.get("rssi"), "surum": robot.get("surum")}
        except (OSError, ValueError, TypeError, AttributeError):
            pass                                        # köprü kapalı ya da telefon hiç eşleşmemiş: bilinen kadarı kalır
        with self.kilit:
            self._kopru_kacti = 0 if acik else self._kopru_kacti + 1
            if acik or self._kopru_kacti > 1:           # tek kaçan istek ekranı titretmesin
                self.kopru_acik, self.openai, self.canli, self.kopru_gorur = acik, openai, canli, gorur
            nerede = self._robot_nerede()
            if nerede and nerede != self.bilinen and not self._mesgul():
                self._hatirla(nerede)

    def _robot_nerede(self):
        """Köprüye bağlı robotun ağının adı; bilinmiyorsa boş."""
        try:
            ip = ipaddress.ip_address(self.canli["ip"])
        except (TypeError, ValueError):
            return ""
        y = self.yer
        if y["etkin"] is not None and ip in ipaddress.ip_network(f"{ETKIN_IP}/24", strict=False):
            return y["etkin"]
        if not y["ip"] or ip not in ipaddress.ip_network(f"{y['ip']}/{y['onek']}", strict=False):
            return ""
        return y["ad"] if y["tur"] == "wifi" else self.bilinen or ""

    def _hatirla(self, ad):
        """Robotun kayıtlı ağı: bir dahaki sefere şifre sorulmasın. Yalnız ad yazılır."""
        self.bilinen = ad
        try:
            self.kayit.mkdir(parents=True, exist_ok=True)
            (self.kayit / "robot_wifi.json").write_text(json.dumps({"ad": ad}, ensure_ascii=False), encoding="utf-8")
        except OSError as e:
            self.yaz(f"[pencere] robot_wifi.json yazılamadı: {type(e).__name__}\n")

    def _dongu(self, islev, ara):
        while True:
            if self.sessiz < 10:                        # sayfa bakmıyorken boşuna çalışma
                try:
                    islev()
                except Exception as e:  # noqa: BLE001  (tek hata pencereyi dondurmasın, ayrıntılarda görünsün)
                    self.yaz(f"[pencere] {islev.__name__}: {type(e).__name__}: {e}\n")
                self.bakilan.add(islev.__name__)
            time.sleep(ara)

    def basla(self):
        for islev, ara in ((self.laptopa_bak, 1.5), (self.kopruye_bak, 2.0)):
            threading.Thread(target=self._dongu, args=(islev, ara), daemon=True).start()

    # --- sayfaya giden durum
    def _mesgul(self):
        return self.is_ is not None and self.is_["sonuc"] is None

    def durum(self):
        with self.kilit:
            y, simdi = self.yer, time.monotonic()
            aglar = [dict(a, laptop=a["ad"] == y["ad"], etkin=False) for _, a in self.gorulen.values()]
            for ad, etkin in ((y["etkin"], True), (y["ad"] if y["tur"] == "wifi" else None, False)):
                if ad and not any(a["ad"] == ad for a in aglar):
                    aglar.append({"ad": ad, "sinyal": 100, "sifreli": True, "kurumsal": False, "bantlar": [],
                                  "laptop": True, "etkin": etkin})
            for a in aglar:
                a["engel"] = ("kurumsal" if a.pop("kurumsal") else
                              "genis" if a["laptop"] and not a["etkin"] and y["ip"] and not kopru_kabul_eder(y["ip"], y["onek"]) else
                              "bant" if a["bantlar"] and "2,4" not in a["bantlar"] else None)
                del a["bantlar"]
            # Laptopun ağı önde. Etkin nokta ile telefonun hotspot'u birlikte açıksa telefonunki önce: o düzen kopmuyor.
            aglar.sort(key=lambda a: (not a["laptop"], a["etkin"], a["engel"] is not None, -a["sinyal"], a["ad"]))
            return {
                "hazir": len(self.bakilan) == 2,        # laptopa da köprüye de en az bir kez bakıldı
                "usb": self.portlar[0] if self.portlar else None,
                "canli": self.canli and dict(self.canli, ag=self._robot_nerede()),
                "bilinen": self.bilinen,
                "laptop": {"ad": y["ad"], "tur": y["tur"], "etkin": y["etkin"], "ip": y["ip"]},
                "kopru": {"acik": self.kopru_acik, "openai": self.openai, "gorur": self.kopru_gorur},
                "tarama": {"hata": self._wifi["hata"], "suruyor": self.tara_iste or simdi - self.tarama_an < TARAMA_SN},
                "aglar": aglar,
                "is": self.is_ and {"ad": self.is_["ad"], "yeni": self.is_["yeni"], "adim": self.is_["adim"],
                                    "sn": int(simdi - self.is_["an"]), "sonuc": self.is_["sonuc"]},
                "gunluk": self.gunluk,
            }

    # --- iş
    def bagla(self, ad, sifre):
        """Bağlama işini başlatır. Başlatılamazsa neden kodunu döner."""
        with self.kilit:
            if self._mesgul():
                return "mesgul"
            if not self.portlar:
                return "port_yok"
            hata = metin_hatasi(ad, 1, 32)
            if hata:
                return f"ad_{hata}"
            hata = sifre and metin_hatasi(sifre, 8, 63)
            if hata:
                return f"sifre_{hata}"
            y, ag = self.yer, self.gorulen.get(ad, (0, {}))[1]
            if not sifre and ag.get("sifreli") is not False and self.bilinen and self.bilinen != ad:
                return "sifre_gerek"                    # robot tek ağ saklar, o da bu değil
            if y["etkin"] is not None and (ad == y["etkin"] or not y["ip"]):
                hedef = {"ip": ETKIN_IP, "onek": 24, "ayni": True}
            elif y["ip"]:
                hedef = {"ip": y["ip"], "onek": y["onek"], "ayni": y["tur"] == "kablo" or not y["ad"] or ad == y["ad"]}
            else:
                return "laptop_agsiz"
            if hedef["ayni"] and hedef["ip"] != ETKIN_IP and not kopru_kabul_eder(hedef["ip"], hedef["onek"]):
                return "genis"                          # köprü 403 verir; robotu çalışan ağından koparma
            hedef.update(ad=ad, yeni=bool(sifre) or ag.get("sifreli") is False)
            self.is_ = {"ad": ad, "yeni": hedef["yeni"], "adim": "konus", "sonuc": None, "an": time.monotonic()}
            threading.Thread(target=self._calis, args=(self.portlar[0], hedef, sifre), daemon=True).start()
        return None

    def tamam(self):
        """Kullanıcı sonucu okudu: sayfa ağ listesine döner."""
        with self.kilit:
            if self._mesgul():
                return "mesgul"
            self.is_ = None
        return None

    def _calis(self, port, hedef, sifre):
        def adim(kod):
            with self.kilit:
                self.is_["adim"] = kod
        self.yaz(f"\n=== {hedef['ad']} ({port}, köprü {hedef['ip']}/{hedef['onek']}) ===\n")
        acildi = False
        try:
            with self.laptop.SeriPort(port) as hat:
                acildi = True
                if hedef["ayni"]:                       # port açılmadan yazılırsa çalışan robot köprüden düşer
                    self._kopruye_bildir(hedef)
                sonuc = robotu_bagla(hat, hedef, sifre, adim, self.yaz, self.kopru_acik_mi)
        except (RobotSustu, TimeoutError) as e:         # TimeoutError: robotun USB'si yazılanı almıyor
            sonuc = {"kod": "sustu"}
            self.yaz(f"[pencere] robot cevap vermedi: {e}\n")
        except OSError as e:                            # Windows'un port hataları
            sonuc = {"kod": "kablo" if acildi else "port_yok" if isinstance(e, FileNotFoundError) else
                     "port_mesgul" if isinstance(e, PermissionError) else "sustu"}
            self.yaz(f"[pencere] {port}: {type(e).__name__}: {e}\n")
        except Exception as e:  # noqa: BLE001  (iş yarım kalıp sayfa sonsuza kadar beklemesin)
            sonuc = {"kod": "sustu"}
            self.yaz(f"[pencere] beklenmeyen hata: {type(e).__name__}: {e}\n")
        with self.kilit:
            if sonuc["kod"] in ("tamam", "openai_yok", "kopru_kapali", "kopru_red", "kopru_kimlik",
                                "kopru_ulasilmadi", "laptop_uzak", "baska_ag"):
                self._hatirla(hedef["ad"])              # robot bu ağa girdi: ad ve şifre doğru
            elif self.bilinen == hedef["ad"] and sonuc["kod"] in ("girilemedi", "eski_ag"):
                self._hatirla("")
            self.canli, self.degisti = None, time.monotonic()
            self.is_["sonuc"] = sonuc

    def _kopruye_bildir(self, hedef):
        """Köprü yalnız tanıdığı ağları kabul eder. Etkin noktanın ağı sabit listede, ötekini bu dosyadan öğrenir."""
        dosya = self.kayit / "robot_agi.txt"
        try:
            if hedef["ip"] == ETKIN_IP:
                dosya.unlink(missing_ok=True)
            else:
                dosya.parent.mkdir(parents=True, exist_ok=True)
                dosya.write_text(f"{hedef['ip']}/{hedef['onek']}", encoding="utf-8")
        except OSError as e:
            self.yaz(f"[pencere] robot_agi.txt yazılamadı: {type(e).__name__}\n")

    def ac(self, ne):
        """Sayfadaki düğmelerin açtığı yerler. Liste sabittir, sayfadan yol ya da adres alınmaz."""
        yerler = {"wifi": ("ms-availablenetworks:", "ms-settings:network-wifi"), "wifi_ayari": ("ms-settings:network-wifi",),
                  "konum": ("ms-settings:privacy-location",), "etkin": ("ms-settings:network-mobilehotspot",),
                  "qr": (f"http://127.0.0.1:{self.kopru}/uygulama/eslestir",), "kopru": (str(KOK / "kopru" / "kopru_baslat.bat"),)}
        for yer in yerler.get(ne, ()):                  # ilki açılmazsa sıradaki
            try:
                self.laptop.ac(yer)
                return None
            except OSError as e:
                self.yaz(f"[pencere] {yer} açılamadı: {type(e).__name__}\n")
        return "acilamadi"

    def tara(self):
        with self.kilit:
            self.tara_iste = True

    def sayfa_var(self, var=True):
        with self.kilit:
            self.sessiz, self.kapandi = 0, not var

    def pencereyi_bekle(self):
        """Pencere kapanınca döner. Laptop uyurken geçen süreyi saymaz."""
        while True:
            time.sleep(1)
            with self.kilit:
                self.sessiz += 1
                if not self._mesgul() and self.sessiz > (3 if self.kapandi else SESSIZ_SN):
                    return


# --------------------------------------------------------------------------
# Yerel sunucu
# --------------------------------------------------------------------------
class Istek(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *_):
        pass

    def _yanit(self, kod, govde, tur="application/json; charset=utf-8", **baslik):
        ham = govde.encode("utf-8") if isinstance(govde, str) else json.dumps(govde, ensure_ascii=False).encode("utf-8")
        self.send_response(kod)
        for ad, deger in {"Content-Type": tur, "Content-Length": str(len(ham)), "Cache-Control": "no-store",
                          "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", **baslik}.items():
            self.send_header(ad.replace("_", "-"), deger)
        self.end_headers()
        self.wfile.write(ham)

    def _izinli(self, anahtar):
        """Başka bir web sitesi bu sunucuya istek atamasın: adres ve sayfaya özel anahtar tutmalı."""
        return (self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}"
                and hmac.compare_digest(anahtar.encode(), self.server.merkez.anahtar.encode()))

    def do_GET(self):
        m = self.server.merkez
        if self.path == "/kimlik":
            return self._yanit(200, {"program": "pitircik-wifi"})
        if self.path == "/" and self.headers.get("Host") == f"127.0.0.1:{self.server.server_port}":
            m.sayfa_var()
            nonce = secrets.token_urlsafe(12)
            sayfa = SAYFA.read_text(encoding="utf-8").replace("__ANAHTAR__", m.anahtar).replace("__NONCE__", nonce)
            return self._yanit(200, sayfa, "text/html; charset=utf-8", Content_Security_Policy=(
                f"default-src 'none'; script-src 'nonce-{nonce}'; style-src 'unsafe-inline'; img-src data:; "
                "connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'"))
        if self.path != "/durum":
            return self._yanit(404, {"hata": "yok"})
        if not self._izinli(self.headers.get("X-Anahtar", "")):
            return self._yanit(403, {"hata": "izin yok"})
        m.sayfa_var()
        return self._yanit(200, m.durum())

    def do_POST(self):
        m, boy = self.server.merkez, self.headers.get("Content-Length", "")
        if not boy.isdigit() or int(boy) > 4096:
            self.close_connection = True
            return self._yanit(413, {"hata": "boy"})
        ham = self.rfile.read(int(boy))
        if self.path == "/kapandi":                     # sendBeacon başlık koyamaz, anahtarı gövdede yollar
            if self._izinli(ham.decode("utf-8", "replace")):
                m.sayfa_var(False)
            return self._yanit(200, {})
        if not self._izinli(self.headers.get("X-Anahtar", "")):
            return self._yanit(403, {"hata": "izin yok"})
        try:
            veri = json.loads(ham or b"{}")
            ad, sifre, ne = (veri.get(alan, "") for alan in ("ad", "sifre", "ne"))
            if not all(isinstance(v, str) for v in (ad, sifre, ne)):
                raise ValueError
        except (ValueError, AttributeError):
            return self._yanit(400, {"hata": "istek"})
        m.sayfa_var()
        isler = {"/bagla": lambda: m.bagla(ad, sifre), "/tara": m.tara, "/tamam": m.tamam, "/ac": lambda: m.ac(ne)}
        if self.path not in isler:
            return self._yanit(404, {"hata": "yok"})
        hata = isler[self.path]()
        return self._yanit(200, dict(m.durum(), hata=hata))


class Sunucu(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = False                         # Windows aynı portu ikinci programa da sessizce verir

    def __init__(self, port, merkez):
        self.merkez = merkez
        super().__init__(("127.0.0.1", port), Istek)

    def handle_error(self, *_):                         # sayfa istek ortasında kapandı
        pass

    def server_bind(self):                              # HTTPServer burada DNS'e sorar; internetsiz laptopta saniyeler sürer
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]


def _zaten_acik():
    try:
        return yerelden(PORT, "/kimlik").get("program") == "pitircik-wifi"
    except (OSError, ValueError, AttributeError):
        return False


def main(laptop):
    merkez = Merkez(laptop)
    try:
        sunucu = Sunucu(PORT, merkez)
    except OSError:
        if _zaten_acik():                               # ikinci kez çift tıklandı: açık olan programın penceresini göster
            return laptop.pencere_ac(f"http://127.0.0.1:{PORT}/")
        sunucu = Sunucu(0, merkez)
    threading.Thread(target=sunucu.serve_forever, daemon=True).start()
    merkez.basla()
    laptop.pencere_ac(f"http://127.0.0.1:{sunucu.server_port}/")
    merkez.pencereyi_bekle()


if __name__ == "__main__":
    if os.name != "nt":
        sys.exit("Bu pencere Windows içindir.")
    import wifi_windows
    try:
        main(wifi_windows)
    except Exception as hata:  # noqa: BLE001  (pythonw'nin konsolu yok: hata sessizce kaybolmasın)
        wifi_windows.uyari(f"Pencere açılamadı ({type(hata).__name__}: {hata}).\n\nAynı işi araclar\\wifi_ayarla.bat yazıyla yapar.")
