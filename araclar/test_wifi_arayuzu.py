"""Wi-Fi penceresinin testleri. Robota, köprüye ve laptopun Wi-Fi'ına dokunmaz.

    .venv\\Scripts\\python.exe araclar\\test_wifi_arayuzu.py

Son sınıf robotun gerçek yazılımını sanal kartta açıp gerçek köprü koduna bağlar; C++ derleyicisi ya da Arduino
kitaplıkları yoksa atlanır (bkz. sanal_kart.py). Windows sınıfı yalnız Windows'ta çalışır.
"""
import ctypes
import json
import os
import re
import socket
import struct
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "araclar"), str(KOK / "araclar" / "sanal_kart")]
import wifi_arayuzu as A  # noqa: E402

TELEFON, SIFRE = "Baran'ın telefonu", "dogru şifre 1"


class Saat:
    """wifi_arayuzu içindeki time yerine geçer: uyumak yerine ilerler, 45 saniyelik beklemeler anında biter."""

    def __init__(self):
        self.t = 100.0

    def monotonic(self):
        return self.t

    def sleep(self, sn):
        self.t += sn


class SahteRobot:
    """Robotun seri portu, firmware'in yazdığı satırlarla. aglar: ad -> (şifre, robotun aldığı IP, /ping sonucu)."""

    def __init__(self, saat, aglar, ssid="", sifre="", mesgul=0.0, acilis=0.0, sagir=False):
        self.saat, self.aglar, self.ssid, self.sifre, self.mesgul = saat, aglar, ssid, sifre, mesgul
        self.sagir, self.acik, self.gelenler, self.cikti = sagir, saat.t + acilis, [], []
        self.kopru, self.openai, self.bagli_an, self.yeniden_basla = False, True, saat.t, None
        self.ping_an = 0.0
        if acilis:
            self._soyle("ESP-ROM:esp32s3-20210327", "Pitircik aciliyor (2.5.2)...")
            self.cikti.append((self.acik, "Pitircik hazir"))

    def _soyle(self, *satirlar, an=None):
        self.cikti += [(an or self.saat.t, s) for s in satirlar]

    def _ag(self):
        ag = self.aglar.get(self.ssid)
        return ag if ag and ag[0] == self.sifre and self.saat.t >= self.bagli_an else None

    def oku(self):
        hazir = [s for an, s in self.cikti if an <= self.saat.t]
        self.cikti = [(an, s) for an, s in self.cikti if an > self.saat.t]
        return "".join(f"{s}\r\n" for s in hazir).encode()

    def _ping(self, an):
        ag = self.aglar.get(self.ssid)
        if not ag or ag[0] != self.sifre:
            return
        self._soyle(f"[Kopru] /ping -> HTTP {ag[2]} (9 ms) | kopru={'ok' if ag[2] == 200 else 'yok'} | openai=var", an=an)
        self.kopru, self.ping_an = ag[2] == 200, an

    def yaz(self, veri):
        for satir in veri.decode().split("\n")[:-1]:
            self.gelenler.append(satir)
            if self.sagir or self.saat.t < self.acik or not satir:
                continue
            if self.yeniden_basla and satir.startswith(self.yeniden_basla):      # tam bu komutta kart yeniden başlar
                self.yeniden_basla, self.acik = None, self.saat.t + 8
                self._soyle("Pitircik aciliyor (2.5.2)...")
                continue
            komut, _, arg = satir.partition(" ")
            ag = self._ag()
            if komut == "/durum":
                self._soyle("[Durum] IDLE | M=50.00", f"[Durum] surum=2.5.2 WiFi={'OK' if ag else 'YOK'} IP={ag[1] if ag else '-'} "
                            f"RSSI={-52 if ag else 0} | Kopru={'OK' if ag and self.kopru and self.saat.t >= self.ping_an else 'YOK'} "
                            f"openai={'var' if self.openai else 'yok'} | ses=85")
            elif komut == "/kopru":
                self.kopru = False
                self._soyle(f"Kopru adresi: {arg}:5000 (kaydedildi). /baglan ile dene.")
            elif komut == "/cevrimici":
                self._soyle("[Mod] Cevrimici mod aktif (Wi-Fi ve kopru varsa).")
            elif komut == "/ssid":
                self.ssid = arg
                self._soyle("SSID kaydedildi.")
            elif komut == "/sifre":
                self.sifre, self.bagli_an = arg, self.saat.t + self.mesgul + 3
                self._soyle("Sifre kaydedildi.")
                self._soyle("[Ag] Wi-Fi yeniden kuruluyor...", an=self.saat.t + self.mesgul + 0.2)
                ag = self.aglar.get(self.ssid)
                if ag and ag[0] == arg:
                    self._soyle(f"[Ag] Wi-Fi baglandi (IP {ag[1]}, RSSI -52 dBm)", an=self.bagli_an)
                self._ping(self.bagli_an + 0.5)
            elif komut == "/baglan":
                self._soyle("Baglaniliyor (Wi-Fi + /ping)...")
                self._ping(self.saat.t + 0.3)


class RobotuBaglama(unittest.TestCase):
    """Robotla konuşma ve hatanın nedenini ayırma."""

    def bagla(self, girilen=SIFRE, yeni=True, ayni=True, kopru_acik=True, ip="10.203.174.228", **robot):
        self.saat, self.gunluk, self.adimlar = Saat(), [], []
        aglar = {TELEFON: (SIFRE, "10.203.174.130", robot.pop("ping", 200)), "Eski ağ": ("eskisifre", "192.168.1.7", -1)}
        self.robot = SahteRobot(self.saat, aglar, **{"ssid": "Eski ağ", "sifre": "eskisifre", **robot})
        self.robot.openai = kopru_acik != "anahtarsiz"
        with patch.object(A, "time", self.saat):
            return A.robotu_bagla(self.robot, {"ad": TELEFON, "ip": ip, "onek": 24, "ayni": ayni, "yeni": yeni}, girilen,
                                  self.adimlar.append, self.gunluk.append, lambda: bool(kopru_acik))["kod"]

    def test_dogru_sifre(self):
        self.assertEqual(self.bagla(), "tamam")
        komutlar = [k for k in self.robot.gelenler if k and k != "/durum"]
        self.assertEqual(komutlar, ["/kopru 10.203.174.228", "/cevrimici", f"/ssid {TELEFON}", f"/sifre {SIFRE}"])
        self.assertNotIn(SIFRE, "".join(self.gunluk))                   # şifre ayrıntılarda da görünmez
        self.assertIn("/sifre ••••••", "".join(self.gunluk))
        self.assertLess("".join(self.gunluk).count("[Durum]"), 5)       # aynı durum tekrar tekrar yazılmaz

    def test_robot_ulasir_ulasmaz_soylenir(self):
        for i in range(8):                                              # yoklamanın neresine denk gelirse gelsin
            self.assertEqual(self.bagla(mesgul=i / 10), "tamam")
            self.assertLess(self.saat.t - self.robot.ping_an, 0.2)

    def test_yanlis_sifre(self):
        self.assertEqual(self.bagla("yanlis şifre"), "girilemedi")
        self.assertLess(self.saat.t - 100, 25)

    def test_bilinen_ag_yalniz_adres_yenilenir(self):
        self.assertEqual(self.bagla("", yeni=False, ssid=TELEFON, sifre=SIFRE), "tamam")
        self.assertFalse([k for k in self.robot.gelenler if k.startswith(("/ssid", "/sifre"))])

    def test_robot_eski_aginda(self):
        self.assertEqual(self.bagla("", yeni=False), "eski_ag")

    def test_laptop_baska_agda(self):
        self.assertEqual(self.bagla(ayni=False, ip="192.168.55.4", ping=-1), "laptop_uzak")

    def test_ag_cihazlari_ayiriyor(self):
        self.assertEqual(self.bagla(ip="10.9.9.9", ping=-1), "baska_ag")

    def test_kopru_sorunlari_ayrilir(self):
        for beklenen, sn, secenek in (("kopru_kapali", 6, {"ping": -1, "kopru_acik": False}), ("kopru_ulasilmadi", 15, {"ping": -1}),
                                      ("kopru_red", 15, {"ping": 403}), ("openai_yok", 8, {"kopru_acik": "anahtarsiz"})):
            with self.subTest(beklenen):
                self.assertEqual(self.bagla(**secenek), beklenen)
                self.assertLess(self.saat.t - 100, sn)

    def test_imza_tutmuyorsa_guvenlik_duvari_suclanmaz(self):
        eski = SahteRobot._ping

        def tanimaz(robot, an):
            eski(robot, an)
            robot.kopru = False                                         # /ping geçer, imzalı nabız reddedilir
        with patch.object(SahteRobot, "_ping", tanimaz):
            self.assertEqual(self.bagla(), "kopru_kimlik")

    def test_port_acilinca_robot_yeniden_baslarsa(self):
        self.assertEqual(self.bagla(acilis=16), "tamam")
        self.assertIn("acilis", self.adimlar)

    def test_robot_komut_ortasinda_yeniden_baslarsa(self):
        self.robot_ayari = SahteRobot.__init__

        def kur(robot, *a, **k):
            self.robot_ayari(robot, *a, **k)
            robot.yeniden_basla = "/ssid"
        with patch.object(SahteRobot, "__init__", kur):
            self.assertEqual(self.bagla(), "tamam")
        self.assertEqual(self.robot.ssid, TELEFON)

    def test_robot_konusurken_sozunu_bitirmesi_beklenir(self):
        self.assertEqual(self.bagla(mesgul=25), "tamam")

    def test_cevap_vermeyen_robot(self):
        with self.assertRaises(A.RobotSustu):
            self.bagla(sagir=True)
        self.assertLess(self.saat.t - 100, 20)


def _ag(ad, sinyal=80, sifreli=True, kurumsal=False, bantlar=("2,4",)):
    return {"ad": ad, "sinyal": sinyal, "sifreli": sifreli, "kurumsal": kurumsal, "bantlar": list(bantlar)}


class SahteLaptop:
    """wifi_windows modülünün yerine geçer."""

    WIFI = {"kimlik": "{W}", "sira": 12, "tur": "wifi", "ip": "10.203.174.228", "onek": 24, "cikis": True}
    KABLO = {"kimlik": "{K}", "sira": 3, "tur": "kablo", "ip": "192.168.1.20", "onek": 24, "cikis": True}
    ETKIN = {"kimlik": "{E}", "sira": 9, "tur": "wifi", "ip": "192.168.137.1", "onek": 24, "cikis": False}
    SANAL = [{"kimlik": "{T}", "sira": 5, "tur": "baska", "ip": "100.97.44.27", "onek": 32, "cikis": False},       # Tailscale
             {"kimlik": "{V}", "sira": 6, "tur": "kablo", "ip": "172.28.0.1", "onek": 20, "cikis": False}]         # WSL

    def __init__(self, *kartlar, bagli=TELEFON, hata=None, aglar=()):
        self.kart, self.bagli, self.hata, self.cevre = [*self.SANAL, *kartlar], bagli, hata, list(aglar)
        self.portlar, self.hat, self.acilan, self.sorulan = ["COM5"], None, [], 0

    def robot_portlari(self):
        return self.portlar

    def kartlar(self):
        return self.kart

    def wifi(self, tara=False):
        self.sorulan += 1
        return {"hata": self.hata, "bagli": {"{W}": self.bagli}, "aglar": self.cevre}

    def etkin_nokta_adi(self):
        return "BARAN-PC 4417"

    def baglanti_adi(self, sira):
        return f"kart {sira}"

    def SeriPort(self, port):
        if isinstance(self.hat, Exception):
            raise self.hat
        return self.hat

    def ac(self, hedef):
        if hedef.startswith("ms-availablenetworks"):
            raise OSError
        self.acilan.append(hedef)

    def pencere_ac(self, adres):
        self.pencere = adres


class Durum(unittest.TestCase):
    """Laptopun ağı, listenin sırası ve işin başlaması."""

    def setUp(self):
        self.klasor = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def merkez(self, laptop):
        m = A.Merkez(laptop, 9, self.klasor)
        m.laptopa_bak()
        return m

    def test_tailscale_ve_sanal_kart_kopru_adresi_olmaz(self):
        for kart, tur in ((SahteLaptop.WIFI, "wifi"), (SahteLaptop.KABLO, "kablo")):
            d = self.merkez(SahteLaptop(kart)).durum()
            self.assertEqual((d["laptop"]["ip"], d["laptop"]["tur"]), (kart["ip"], tur))
        self.assertIsNone(self.merkez(SahteLaptop()).durum()["laptop"]["ip"])

    def test_liste_sirasi_ve_engeller(self):
        laptop = SahteLaptop(SahteLaptop.WIFI, SahteLaptop.ETKIN, aglar=[
            _ag("eduroam", 90, kurumsal=True), _ag("Ev 5G", 85, bantlar=("5",)), _ag("Komşu", 40), _ag("Kafe", 60, bantlar=()), _ag(TELEFON, 70)])
        d = self.merkez(laptop).durum()
        self.assertEqual([(a["ad"], a["engel"]) for a in d["aglar"]],
                         [(TELEFON, None), ("BARAN-PC 4417", None), ("Kafe", None), ("Komşu", None), ("eduroam", "kurumsal"), ("Ev 5G", "bant")])
        self.assertEqual([a["ad"] for a in d["aglar"] if a["laptop"]], [TELEFON, "BARAN-PC 4417"])

    def test_konum_izni_yoksa_laptopun_agi_yine_bilinir(self):
        d = self.merkez(SahteLaptop(SahteLaptop.WIFI, bagli="", hata="konum")).durum()
        self.assertEqual((d["tarama"]["hata"], d["laptop"]["ad"], [a["ad"] for a in d["aglar"]]), ("konum", "kart 12", ["kart 12"]))

    def test_genis_okul_agi_engellenir(self):
        d = self.merkez(SahteLaptop(dict(SahteLaptop.WIFI, ip="10.20.33.44", onek=16), aglar=[_ag(TELEFON)])).durum()
        self.assertEqual(d["aglar"][0]["engel"], "genis")

    def test_kopru_kabul_olcusu_kopruyle_ayni(self):
        for ip, onek, kabul in (("10.203.174.228", 24, True), ("172.20.10.3", 28, True), ("10.20.33.44", 16, False), ("8.8.8.8", 24, False)):
            self.assertEqual(A.kopru_kabul_eder(ip, onek), kabul, ip)

    def test_kapali_kopru_pencereyi_bekletmez(self):
        """Windows kapalı kapıyı 2 saniye çalar. Burada cevap vermeyen dolu bir kapı onun yerine geçiyor."""
        with socket.create_server(("127.0.0.1", 0), backlog=0) as dolu:
            for _ in range(3):
                s = socket.socket()
                self.addCleanup(s.close)
                s.setblocking(False)
                s.connect_ex(dolu.getsockname())
            m = A.Merkez(SahteLaptop(), dolu.getsockname()[1], self.klasor)
            t = time.monotonic()
            self.assertFalse(m.kopru_acik_mi())
            self.assertLess(time.monotonic() - t, 0.8)

    def test_reddeden_kopru_acik_sayilir(self):
        """Ağı tanımayan köprü 403 der. O zaman "köprü kapalı, başlat" demek yanlış olur."""
        cevap = [200, b'{"ok": true}']

        class Kopru(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(cevap[0])
                self.end_headers()
                self.wfile.write(cevap[1])

            def log_message(self, *_):
                pass
        s = ThreadingHTTPServer(("127.0.0.1", 0), Kopru)
        self.addCleanup(s.server_close)
        self.addCleanup(s.shutdown)
        threading.Thread(target=s.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        m = A.Merkez(SahteLaptop(), s.server_port, self.klasor)
        for kod, govde, acik in ((200, b'{"ok": true}', True), (403, b"yasak", True), (200, b"<html>baska program", False)):
            cevap[:] = kod, govde
            self.assertEqual(m.kopru_acik_mi(), acik, kod)

    def test_ag_degismedikce_windowsa_az_sorulur(self):
        """Windows 11 her Wi-Fi sorgusunda konum simgesini yakar."""
        laptop, saat = SahteLaptop(SahteLaptop.WIFI), Saat()
        with patch.object(A, "time", saat):
            m = self.merkez(laptop)
            saat.t += 60
            m.laptopa_bak()
            onceki = laptop.sorulan
            for _ in range(6):
                saat.t += 1.5
                m.laptopa_bak()
            self.assertEqual(laptop.sorulan, onceki)
            laptop.kart = [dict(SahteLaptop.WIFI, ip="10.77.1.9")]
            m.laptopa_bak()
            self.assertEqual((laptop.sorulan, m.yer["ip"]), (onceki + 1, "10.77.1.9"))

    def test_bagla_onceden_denetler(self):
        laptop = SahteLaptop(SahteLaptop.WIFI, aglar=[_ag(TELEFON)])
        m = self.merkez(laptop)
        m.bilinen = "Eski ağ"
        for ad, sifre, kod in ((TELEFON, "kisa", "sifre_kisa"), (TELEFON, "x" * 64, "sifre_uzun"), (TELEFON, "bosluklu ", "sifre_bosluk"),
                               (TELEFON, "satir\nsonu1", "sifre_bosluk"), (TELEFON, "", "sifre_gerek"), ("", SIFRE, "ad_kisa"),
                               ("ğ" * 17, SIFRE, "ad_uzun"), (" ev", SIFRE, "ad_bosluk")):
            self.assertEqual(m.bagla(ad, sifre), kod)
        laptop.portlar = []
        m.laptopa_bak()
        self.assertEqual(m.bagla(TELEFON, SIFRE), "port_yok")
        self.assertIsNone(m.is_)
        self.assertEqual(self.merkez(SahteLaptop()).bagla(TELEFON, SIFRE), "laptop_agsiz")

    def _is(self, laptop, ad=TELEFON, sifre=SIFRE, sonuc=None):
        """İşi robotsuz yürütür; (sonuç kodu, robotu_bagla'ya giden hedef)."""
        m, hedefler = self.merkez(laptop), []

        def bagla(_hat, hedef, *_):
            hedefler.append(hedef)
            if isinstance(sonuc, Exception):
                raise sonuc
            return {"kod": sonuc or "tamam"}
        with patch.object(A, "robotu_bagla", bagla):
            self.assertIsNone(m.bagla(ad, sifre))
            son = time.monotonic() + 5
            while m._mesgul() and time.monotonic() < son:
                time.sleep(0.005)
        self.m = m
        return m.is_["sonuc"]["kod"], hedefler[0] if hedefler else None

    def test_kopru_adresi_secilen_aga_gore(self):
        hat, yol, onceki = _BosHat(), self.klasor / "robot_agi.txt", "10.1.2.3/24"
        for kartlar, ad, ip, ayni, dosya in (
                ([SahteLaptop.WIFI], TELEFON, "10.203.174.228", True, "10.203.174.228/24"),
                ([SahteLaptop.WIFI], "Komşu", "10.203.174.228", False, onceki),                     # laptop orada değil: ağı bilinmiyor
                ([SahteLaptop.WIFI, SahteLaptop.ETKIN], "BARAN-PC 4417", "192.168.137.1", True, None),
                ([SahteLaptop.KABLO], "Komşu", "192.168.1.20", True, "192.168.1.20/24")):
            yol.write_text(onceki, encoding="utf-8")
            laptop = SahteLaptop(*kartlar)
            laptop.hat = hat
            kod, hedef = self._is(laptop, ad)
            self.assertEqual((kod, hedef["ip"], hedef["ayni"], hedef["yeni"]), ("tamam", ip, ayni, True))
            self.assertEqual(yol.read_text(encoding="utf-8") if yol.exists() else None, dosya)
        self.assertTrue(hat.kapandi)

    def test_sifresiz_ag_yazilir_bilinen_ag_yazilmaz(self):
        laptop = SahteLaptop(SahteLaptop.WIFI, bagli="Kafe", aglar=[_ag("Kafe", sifreli=False), _ag(TELEFON)])
        laptop.hat = _BosHat()
        self.assertTrue(self._is(laptop, "Kafe", "")[1]["yeni"])
        laptop.bagli = TELEFON
        (self.klasor / "robot_wifi.json").write_text(json.dumps({"ad": TELEFON}), encoding="utf-8")
        self.assertFalse(self._is(laptop, TELEFON, "")[1]["yeni"])

    def test_port_hatalari(self):
        laptop = SahteLaptop(SahteLaptop.WIFI)
        for hata, kod in ((FileNotFoundError(), "port_yok"), (PermissionError(), "port_mesgul"), (OSError(121, "semafor"), "sustu")):
            laptop.hat = hata
            self.assertEqual(self._is(laptop)[0], kod)
        laptop.hat = _BosHat()
        # Kablo çıkınca Windows "aygıt komutu tanımadı" der, Python bunu PermissionError yapar: "port meşgul" sanılmasın.
        for hata, kod in ((PermissionError(), "kablo"), (OSError(), "kablo"), (TimeoutError(), "sustu"),
                          (A.RobotSustu(), "sustu"), (KeyError(), "sustu")):
            self.assertEqual(self._is(laptop, sonuc=hata)[0], kod)

    def test_robotun_agi_hatirlanir_sifresi_yazilmaz(self):
        laptop = SahteLaptop(SahteLaptop.WIFI)
        laptop.hat = _BosHat()
        self._is(laptop, sonuc="kopru_kapali")
        self.assertEqual(A.Merkez(laptop, kayit=self.klasor).bilinen, TELEFON)
        for dosya in self.klasor.iterdir():
            self.assertNotIn(SIFRE, dosya.read_text(encoding="utf-8"))
        self.assertNotIn(SIFRE, json.dumps(self.m.durum(), ensure_ascii=False))
        self._is(laptop, sonuc="girilemedi")                            # yanlış şifre yazıldı: robot artık bu ağı bilmiyor
        self.assertEqual(A.Merkez(laptop, kayit=self.klasor).bilinen, "")

    def test_ayar_sayfasi_acilmazsa_yedegi_acilir(self):
        laptop = SahteLaptop()
        m = self.merkez(laptop)
        self.assertIsNone(m.ac("wifi"))
        self.assertEqual(laptop.acilan, ["ms-settings:network-wifi"])
        self.assertEqual(m.ac("C:\\Windows\\System32\\calc.exe"), "acilamadi")      # sayfadan yol alınmaz
        self.assertTrue((KOK / "kopru" / "kopru_baslat.bat").is_file())


class _BosHat:
    kapandi = False

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.kapandi = True


class Sunucu(unittest.TestCase):
    """Sayfa ile program arasındaki yerel sunucu."""

    def setUp(self):
        klasor = self.enterContext(tempfile.TemporaryDirectory())
        self.m = A.Merkez(SahteLaptop(SahteLaptop.WIFI, aglar=[_ag(TELEFON)]), 9, klasor)
        self.m.laptopa_bak()
        self.s = A.Sunucu(0, self.m)
        threading.Thread(target=self.s.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True).start()
        self.addCleanup(self.s.server_close)
        self.addCleanup(self.s.shutdown)

    def iste(self, yol, govde=None, anahtar=True, **baslik):
        baslik = {"X-Anahtar": self.m.anahtar, **baslik} if anahtar else baslik
        veri = govde if isinstance(govde, (bytes, type(None))) else json.dumps(govde).encode()
        r = urllib.request.Request(f"http://127.0.0.1:{self.s.server_port}{yol}", data=veri, headers=baslik)
        try:
            with urllib.request.urlopen(r, timeout=5) as y:
                return y.status, y.read().decode(), y.headers
        except urllib.error.HTTPError as e:
            return e.code, e.read().decode(), e.headers

    def test_sayfa_acilir_ve_disari_cikmaz(self):
        kod, sayfa, baslik = self.iste("/", anahtar=False)
        self.assertEqual(kod, 200)
        self.assertIn(self.m.anahtar, sayfa)
        self.assertNotRegex(sayfa, r"__(ANAHTAR|NONCE)__")
        self.assertNotRegex(sayfa.replace("http://www.w3.org/", ""), r"https?://")          # internetsiz de açılır
        self.assertIn("default-src 'none'", baslik["Content-Security-Policy"])

    def test_baska_site_istek_atamaz(self):
        for yol, govde in (("/durum", None), ("/bagla", {"ad": TELEFON, "sifre": SIFRE}), ("/ac", {"ne": "kopru"})):
            self.assertEqual(self.iste(yol, govde, anahtar=False)[0], 403)
            self.assertEqual(self.iste(yol, govde, **{"X-Anahtar": "ü"})[0], 403)
            self.assertEqual(self.iste(yol, govde, Host="kotu.example")[0], 403)            # DNS yeniden bağlama
        self.assertEqual(self.iste("/", anahtar=False, Host="kotu.example")[0], 404)
        self.assertIsNone(self.m.is_)

    def test_bozuk_istekler(self):
        for govde in (b"{", b"[]", {"ad": 5}):
            self.assertEqual(self.iste("/bagla", govde)[0], 400)
        self.assertEqual(self.iste("/bagla", b"x" * 5000)[0], 413)
        self.assertEqual(self.iste("/yok", {})[0], 404)
        self.assertEqual(json.loads(self.iste("/bagla", {"ad": TELEFON, "sifre": "kisa"})[1])["hata"], "sifre_kisa")
        self.assertEqual(json.loads(self.iste("/durum")[1])["usb"], "COM5")

    def test_port_mesgulse_calisan_robotun_agi_silinmez(self):
        dosya = Path(self.m.kayit) / "robot_agi.txt"
        dosya.write_text("10.9.9.1/24", encoding="utf-8")
        self.m.laptop.SeriPort = lambda _port: (_ for _ in ()).throw(PermissionError(13, "Arduino açık"))
        self.assertIsNone(self.m.bagla(TELEFON, SIFRE))
        son = time.monotonic() + 5
        while self.m._mesgul() and time.monotonic() < son:
            time.sleep(0.01)
        self.assertEqual(self.m.is_["sonuc"]["kod"], "port_mesgul")
        self.assertEqual(dosya.read_text(encoding="utf-8"), "10.9.9.1/24")

    def test_genis_agda_robota_dokunulmaz(self):
        self.m.laptop.kart = [*SahteLaptop.SANAL, dict(SahteLaptop.WIFI, ip="10.20.33.44", onek=16)]
        self.m.laptopa_bak()
        self.assertEqual(self.m.bagla(TELEFON, SIFRE), "genis")
        self.assertIsNone(self.m.is_)

    def test_pencere_kapaninca_program_kapanir(self):
        self.iste("/kapandi", b"yanlis", anahtar=False)
        self.assertFalse(self.m.kapandi)
        self.iste("/kapandi", self.m.anahtar.encode(), anahtar=False)
        self.assertTrue(self.m.kapandi)
        self.iste("/durum")                                             # sayfa yenilendi ya da ikinci pencere açık
        self.assertFalse(self.m.kapandi)
        saat = Saat()
        with patch.object(A, "time", saat):
            self.m.kapandi, self.m.is_ = True, {"sonuc": None}
            bekleyen = threading.Thread(target=self.m.pencereyi_bekle, daemon=True)
            saat.sleep = lambda sn: (setattr(saat, "t", saat.t + sn), time.sleep(0.001))
            bekleyen.start()
            time.sleep(0.05)
            self.assertTrue(bekleyen.is_alive())                        # robot yazılırken pencere kapansa da iş biter
            self.m.is_["sonuc"] = {"kod": "tamam"}
            bekleyen.join(2)
            self.assertFalse(bekleyen.is_alive())

    def test_ikinci_cift_tiklama_acik_olani_gosterir(self):
        laptop = SahteLaptop()
        with patch.object(A, "PORT", self.s.server_port):
            A.main(laptop)
        self.assertEqual(laptop.pencere, f"http://127.0.0.1:{self.s.server_port}/")


class Sayfa(unittest.TestCase):
    def test_her_kodun_metni_var(self):
        """Program yeni bir kod verirse sayfa onu söyleyebilmeli; "sustu" sayfadaki varsayılan metindir."""
        kod, sayfa = (KOK / "araclar" / "wifi_arayuzu.py").read_text(encoding="utf-8"), A.SAYFA.read_text(encoding="utf-8")
        sonuclar = {"tamam", "openai_yok", "kopru_kapali", "kopru_red", "kopru_kimlik", "kopru_ulasilmadi", "laptop_uzak", "baska_ag",
                    "eski_ag", "girilemedi", "port_mesgul", "port_yok", "kablo"}
        self.assertLessEqual(set(re.findall(r'bitti\("(\w+)"', kod)), sonuclar)
        for k in sonuclar:
            self.assertIn(f'case "{k}"', sayfa)
        hatalar = re.findall(r'return f?"((?:ad|sifre|port|laptop)_\w+|acilamadi)"', kod)
        for k in hatalar + [f"{a}_{h}" for a in ("ad", "sifre") for h in ("kisa", "uzun", "bosluk")]:
            self.assertRegex(sayfa, rf"\n  {k}: ")
        for k in set(re.findall(r'adim\("(\w+)"\)', kod)):
            self.assertIn(f'"{k}"', sayfa)


@unittest.skipUnless(os.name == "nt", "yalnız Windows")
class Windows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        global W
        import wifi_windows as W

    @staticmethod
    def _ssid(ad):
        return struct.pack("<I32s", len(ad), ad)

    def test_ag_listesi_cozulur(self):
        """wlanapi.h yapıları: 628 baytlık ağ, 360 baytlık baz istasyonu kaydı."""
        def ag(ad, sinyal, sifreli, kimlik):
            return b"\0" * 512 + self._ssid(ad) + b"\0" * 56 + struct.pack("<IIIIII", sinyal, sifreli, kimlik, 0, 0, 0)

        def istasyon(ad, khz):
            return self._ssid(ad).ljust(92, b"\0") + struct.pack("<I", khz) + b"\0" * 264
        tr = TELEFON.encode()
        aglar = [ag(tr, 90, 1, 9), ag(tr, 96, 1, 9), ag(b"eduroam", 60, 1, 6), ag(b"Kafe", 40, 0, 1),
                 ag(b"", 50, 1, 7), ag(b"\xff\xfe", 30, 1, 7), ag(b"yeni\nsatir", 30, 1, 7)]       # gizli ve okunamayan: atlanır
        self.assertEqual({len(a) for a in aglar}, {628})
        bss = [istasyon(tr, 2437000), istasyon(b"eduroam", 5500000), istasyon(b"eduroam", 6135000), istasyon(b"Kafe", 2484000)]
        self.assertEqual({len(b) for b in bss}, {360})
        self.assertEqual(W.aglari_coz(struct.pack("<II", len(aglar), 0) + b"".join(aglar), struct.pack("<II", 0, len(bss)) + b"".join(bss)), [
            {"ad": TELEFON, "sinyal": 96, "sifreli": True, "kurumsal": False, "bantlar": ["2,4"]},
            {"ad": "eduroam", "sinyal": 60, "sifreli": True, "kurumsal": True, "bantlar": ["5", "6"]},
            {"ad": "Kafe", "sinyal": 40, "sifreli": False, "kurumsal": False, "bantlar": ["2,4"]}])
        self.assertEqual(W.aglari_coz(b"", b""), [])

    @unittest.skipUnless(ctypes.sizeof(ctypes.c_void_p) == 8, "64 bit ölçüleri")
    def test_yapi_olculeri(self):
        """mingw-w64 başlıklarından derlenip ölçüldü (iphlpapi.h, winbase.h)."""
        for yapi, alan, yer in ((W._Kart, "FriendlyName", 72), (W._Kart, "IfType", 100), (W._Kart, "OperStatus", 104),
                                (W._Kart, "FirstGatewayAddress", 208), (W._Adres, "Address", 16), (W._Adres, "OnLinkPrefixLength", 56),
                                (W._DCB, "ByteSize", 18), (W._DCB, "XonChar", 21)):
            self.assertEqual(getattr(yapi, alan).offset, yer, alan)
        self.assertEqual((ctypes.sizeof(W._DCB), ctypes.sizeof(W._Sureler)), (28, 20))

    def test_canli_sorgular_hata_vermez(self):
        for k in W.kartlar():
            self.assertRegex(k["ip"], r"^\d+\.\d+\.\d+\.\d+$")
            self.assertTrue(0 < k["onek"] <= 32)
        self.assertIsInstance(W.robot_portlari(), list)
        self.assertIn(W.wifi()["hata"], (None, "yok", "kapali", "konum"))
        with self.assertRaises(FileNotFoundError):
            W.SeriPort("COM251")


class GercekYazilim(unittest.TestCase):
    """Robotun gerçek yazılımı (sanal kart) + gerçek köprü kodu + bu program."""

    @classmethod
    def setUpClass(cls):
        import sanal_kart as S
        try:
            cls.exe, cls.S = S.derle(), S
        except (RuntimeError, OSError) as e:
            if os.environ.get("SANAL_KART_ZORUNLU"):
                raise
            raise unittest.SkipTest(f"sanal kart derlenemedi: {e}") from None
        from demo_koprusu import DemoKoprusu
        cls.k = DemoKoprusu(S.bos_port(), stt=0.1, llm=0.2, tts=0.1).ac()
        cls.k.anahtar()

    @classmethod
    def tearDownClass(cls):
        cls.k.kapat()

    def setUp(self):
        self.klasor = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.erisim = [f"1 127.0.0.1 {TELEFON}|{SIFRE}", "0 10.9.9.5 Eski ağ|eskisifre"]
        self.kart = None
        self._ac({"ssid": "Eski ağ", "pass": "eskisifre", "kopru_ip": "10.9.9.9", "soz_gun": int(time.strftime("%Y%m%d"))})
        self.addCleanup(lambda: self.kart.kapat())
        self.laptop = SahteLaptop(dict(SahteLaptop.WIFI, ip="127.0.0.1"), aglar=[_ag(TELEFON)])
        self.laptop.SeriPort = lambda _port: _KartHatti(self)
        self.m = A.Merkez(self.laptop, self.k.port, self.k.klasor)
        self.m.laptopa_bak()
        self.acinca_baslar = False

    def _ac(self, tercih=None):
        if self.kart:
            self.kart.kapat()
        self.kart = self.S.SanalKart(self.exe, self.k.port, hiz=3.0, tercih=tercih, tercih_dosyasi=self.klasor / "nvs.txt", erisim=self.erisim)

    def bagla(self, sifre):
        self.assertIsNone(self.m.bagla(TELEFON, sifre))
        son = time.monotonic() + 60
        while self.m._mesgul() and time.monotonic() < son:
            time.sleep(0.02)
        return self.m.is_["sonuc"]["kod"]

    def test_eski_agdan_telefona_gecer(self):
        self.kart.hazir()
        self.assertEqual(self.bagla(""), "eski_ag")
        self.assertEqual(self.bagla(SIFRE), "tamam", self.m.gunluk)
        self.assertEqual(self.bagla(""), "tamam", self.m.gunluk)        # artık şifresiz, tek tık
        self.assertNotIn(SIFRE, self.m.gunluk)
        son = time.monotonic() + 8
        while not (self.m.canli and self.m.bilinen) and time.monotonic() < son:
            time.sleep(0.1)
            self.m.kopruye_bak()
        d = self.m.durum()
        self.assertEqual((d["canli"]["ag"], d["canli"]["surum"], d["kopru"]), (TELEFON, "2.5.2", {"acik": True, "openai": True, "gorur": True}))

    def test_port_acilinca_kart_yeniden_baslasa_da_baglanir(self):
        self.acinca_baslar = True
        self.assertEqual(self.bagla(SIFRE), "tamam", self.m.gunluk)

    def test_telefon_yeniden_basladi_tek_tikla_duzelir(self):
        """Hotspot'un adresi değişti: robot ağda ama köprüyü eski adreste arıyor."""
        self.kart.kapat()
        (self.klasor / "nvs.txt").unlink(missing_ok=True)
        self.kart = None
        self._ac({"ssid": TELEFON, "pass": SIFRE, "kopru_ip": "10.9.9.9", "soz_gun": int(time.strftime("%Y%m%d"))})
        self.kart.hazir()
        self.assertEqual(self.bagla(""), "tamam", self.m.gunluk)

    def test_kopru_kapaliyken_soylenir_acilinca_robot_kendisi_baglanir(self):
        self.kart.hazir()
        self.k.kapat()
        try:
            self.assertEqual(self.bagla(SIFRE), "kopru_kapali", self.m.gunluk)
        finally:
            self.k.ac()
        son = time.monotonic() + 15
        while not self.m.canli and time.monotonic() < son:
            time.sleep(0.2)
            self.m.kopruye_bak()
        self.assertIsNotNone(self.m.canli)


class _KartHatti:
    """Sanal kartın seri portu, wifi_windows.SeriPort gibi."""

    def __init__(self, test):
        self.test = test
        if test.acinca_baslar:
            test._ac()
        self.son = 0 if test.acinca_baslar else test.kart.komut("gunluk 0")["son"]

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def oku(self):
        y = self.test.kart.komut(f"gunluk {self.son}")
        self.son = y["son"]
        return "".join(f"{s}\r\n" for _, s in y["satirlar"]).encode()

    def yaz(self, veri):
        for satir in veri.decode().split("\n")[:-1]:
            self.test.kart.seri(satir)


if __name__ == "__main__":
    unittest.main(verbosity=1)
