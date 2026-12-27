# -*- coding: utf-8 -*-
"""Masaüstündeki tek tıklık Pıtırcık kısayolları. Soru sormaz, şifre istemez.

    pythonw kisayol.py telefon          robotu telefonun hotspot'una bağlar (gerekirse laptopu da)
    pythonw kisayol.py telefon2         robotu laptopun o an bağlı olduğu hotspot'a bağlar (arkadaşın telefonu; ad yazmak gerekmez)
    pythonw kisayol.py laptop           robotu laptopun hotspot'una bağlar; hotspot kapalıysa robota dokunmadan uyarır
    pythonw kisayol.py qr [ayni|uzak]   telefon QR'larını o an üretir, dener ve pencere açıkken 5 saniyede bir yeniden dener

Wi-Fi şifreleri burada yazılı değildir: Windows'un zaten sakladığı şifre tıklama anında okunur ve doğrudan robota gider.
Böylece şifre değişince de doğrusu kullanılır, GitHub'a da şifre çıkmaz. Robotla konuşan kod wifi_arayuzu.py'dedir."""
import ctypes
import http.client
import ipaddress
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote

import wifi_arayuzu as A

TELEFON_AGI = "Xiaomi 15T Pro"          # telefonun hotspot adı; değişirse yalnız burası değişir
DOKUNULMADI = "Robotta hiçbir şey değişmedi."
ADIMLAR = {"konus": "Robotla konuşuyorum", "acilis": "Robot açılıyor, bekliyorum", "yaz": "Eski ağı siliyorum, yenisini yazıyorum",
           "wifi": "Robot yeni ağa giriyor", "kopru": "Robot köprüyü arıyor"}


class Dur(Exception):
    """İş yarıda kaldı: başlık, ne yapılacağı ve gerekirse düğme (yazı, açılacak yer)."""

    def __init__(self, baslik, aciklama, dugme=None):
        super().__init__(baslik)
        self.baslik, self.aciklama, self.dugme = baslik, aciklama, dugme


HATALAR = {
    "mesgul": ("Robot meşgul", "Birkaç saniye sonra yeniden tıkla."),
    "port_yok": ("Robot laptopa takılı değil", "Robotun USB kablosunu laptopa tak, 15 saniye bekle, yeniden tıkla."),
    "port_mesgul": ("Robotun USB'si başka programda açık", "Wi-Fi penceresi ya da Arduino açıksa kapat, yeniden tıkla."),
    "kablo": ("USB bağlantısı koptu", "Kabloyu çıkar, 2 saniye bekle, yeniden tak. Gözleri açılınca yeniden tıkla."),
    "sustu": ("Robot cevap vermedi", "USB kablosunu çıkar, 2 saniye bekle, yeniden tak. Gözleri açılınca yeniden tıkla."),
    "openai_yok": ("Robot bağlandı ama yapay zekâ hazır değil", "Köprü penceresinde OPENAI_API_KEY: VAR yazmalı. İnternete de bak."),
    "kopru_kapali": ("Robot ağa girdi ama köprü kapalı", "3 - Köprüyü başlat'a tıkla."),
    "kopru_red": ("Köprü bu ağı kabul etmedi", "Köprü penceresini kapat, 3 - Köprüyü başlat'a tıkla, yeniden dene."),
    "kopru_kimlik": ("Köprü robotu tanımadı", "Köprü penceresini kapat, 3 - Köprüyü başlat'a tıkla, yeniden dene."),
    "kopru_ulasilmadi": ("Robot ağa girdi ama köprüye ulaşamadı", "Yeniden tıkla. Yine olmazsa köprüyü kapatıp aç."),
    "laptop_uzak": ("Robot ve laptop ayrı ağlarda", "Laptopu da aynı ağa bağla, yeniden tıkla."),
    "baska_ag": ("Robot laptopu göremiyor", "Bu ağ cihazları birbirinden ayırıyor. Öteki kısayolu dene."),
    "girilemedi": ("Robot ağa giremedi", "Hotspot 2,4 GHz olmalı. Robotu yaklaştırıp yeniden tıkla ya da öteki kısayolu dene."),
}


# --------------------------------------------------------------------------
# Windows'tan okunanlar (testte yerine sahtesi geçer)
# --------------------------------------------------------------------------
class Windows:
    def __init__(self):
        import wifi_windows
        self.w = wifi_windows

    def __getattr__(self, ad):                          # robot_portlari, kartlar, wifi, SeriPort, ac...
        return getattr(self.w, ad)

    def kayitli_sifre(self, ad):
        """Windows'un bu Wi-Fi için sakladığı şifre; kayıt yoksa boş."""
        wlan, h, surum = self.w._wlan, ctypes.c_void_p(), ctypes.c_uint32()
        if wlan is None or wlan.WlanOpenHandle(2, None, ctypes.byref(surum), ctypes.byref(h)):
            return ""
        try:
            _, liste = self.w._wlan_al(lambda p: 8 + 532 * ctypes.c_uint32.from_address(p).value, wlan.WlanEnumInterfaces, h, None)
            for i in range(int.from_bytes(liste[:4], "little")):
                guid, xml = ctypes.create_string_buffer(liste[8 + 532 * i:24 + 532 * i], 16), ctypes.c_wchar_p()
                duz, izin = ctypes.c_uint32(4), ctypes.c_uint32()                   # 4: şifreyi düz metin ver
                if wlan.WlanGetProfile(h, guid, ctypes.c_wchar_p(ad), None, ctypes.byref(xml), ctypes.byref(duz), ctypes.byref(izin)):
                    continue
                try:
                    alan = {e.tag.rpartition("}")[2]: e.text or "" for e in ET.fromstring(xml.value).iter()}
                finally:
                    wlan.WlanFreeMemory(xml)
                if alan.get("protected") == "false" and alan.get("keyMaterial"):
                    return alan["keyMaterial"]
        finally:
            wlan.WlanCloseHandle(h, None)
        return ""

    def etkin_nokta(self):
        """Laptopun kendi hotspot'u: {'acik', 'ad', 'sifre', 'bant'}; laptopta internet yoksa Windows bilgi vermez, None döner."""
        yazi = self.w._powershell(
            self.w._PROFIL + "if($p){$m=[Windows.Networking.NetworkOperators.NetworkOperatorTetheringManager,"
            "Windows.Networking.NetworkOperators,ContentType=WindowsRuntime]::CreateFromConnectionProfile($p); "
            "$c=$m.GetCurrentAccessPointConfiguration(); @{acik=($m.TetheringOperationalState -eq 'On');ad=$c.Ssid;"
            "sifre=$c.Passphrase;bant=[int]$c.Band}|ConvertTo-Json -Compress}")
        try:
            return json.loads(yazi)
        except ValueError:
            return None

    def laptopu_bagla(self, ad):
        subprocess.run(["netsh", "wlan", "connect", f"name={ad}", f"ssid={ad}"], capture_output=True, timeout=15,
                       creationflags=self.w.PENCERESIZ, stdin=subprocess.DEVNULL)

    def kopruyu_baslat(self):
        """os.startfile olmaz: Windows kabuğu C:\\Users\\Public\\Desktop yolunu kullanıcının kendi masaüstüne çevirebiliyor."""
        subprocess.Popen(["cmd.exe", "/c", str(A.KOK / "kopru" / "kopru_baslat.bat")], creationflags=subprocess.CREATE_NEW_CONSOLE,
                         cwd=A.KOK)

    def tailscale(self):
        """tailscale status --json; kurulu değilse ya da cevap vermezse None."""
        yol = shutil.which("tailscale") or r"C:\Program Files\Tailscale\tailscale.exe"
        try:
            r = subprocess.run([yol, "status", "--json"], capture_output=True, timeout=6, creationflags=self.w.PENCERESIZ,
                               stdin=subprocess.DEVNULL)
            return json.loads(r.stdout.decode("utf-8", "replace"))
        except (OSError, ValueError, subprocess.TimeoutExpired):
            return None


# --------------------------------------------------------------------------
# Ortak
# --------------------------------------------------------------------------
def kopruyu_ac(m, adim):
    """Köprü kapalıysa kendi penceresinde açar ve hazır olmasını bekler."""
    if m.kopru_acik_mi():
        return
    adim("Köprü kapalıydı, açıyorum")
    m.laptop.kopruyu_baslat()
    for _ in range(80):
        time.sleep(0.5)
        if m.kopru_acik_mi():
            return
    raise Dur("Köprü açılmadı", "Açılan siyah pencerede ne yazdığına bak. " + DOKUNULMADI)


def ag_ici(ip, y, etkin):
    """Robotun adresi beklenen ağda mı?"""
    try:
        return ipaddress.ip_address(ip) in ipaddress.ip_network(f"{A.ETKIN_IP}/24" if etkin else f"{y['ip']}/{y['onek']}", strict=False)
    except ValueError:
        return False


# --------------------------------------------------------------------------
# Robotu bir ağdan ötekine geçirme
# --------------------------------------------------------------------------
def telefona_hazirla(m, adim):
    """Telefonun hotspot'u gerçekten açık mı, laptop da orada mı? Dönen: (ağ adı, şifre)."""
    adim("Telefonunun hotspot'una bakıyorum")
    for _ in range(12):                                 # Windows bir taramayı en geç 4 saniyede bitirir
        if m.yer["tur"] == "wifi" and m.yer["ad"] == TELEFON_AGI or TELEFON_AGI in m.gorulen:
            break
        time.sleep(0.6)
        m.laptopa_bak()
    else:
        raise Dur("Telefonunun hotspot'u kapalı", f"Telefonda hotspot'u aç ({TELEFON_AGI}), sonra yeniden tıkla. " + DOKUNULMADI)
    bantlar = m.gorulen.get(TELEFON_AGI, (0, {}))[1].get("bantlar")
    if bantlar and "2,4" not in bantlar:
        raise Dur("Telefonunun hotspot'u 5 GHz'de", "Robot yalnız 2,4 GHz görür. Telefonda hotspot ayarından 2,4 GHz'i seç, "
                  "yeniden tıkla. " + DOKUNULMADI)
    sifre = m.laptop.kayitli_sifre(TELEFON_AGI)
    if not sifre:
        raise Dur("Hotspot şifresini Windows bilmiyor", f"Laptopu bir kez {TELEFON_AGI} ağına elle bağla, sonra yeniden tıkla. "
                  + DOKUNULMADI, ("Wi-Fi listesini aç", "ms-availablenetworks:"))
    if m.yer["tur"] != "wifi" or m.yer["ad"] != TELEFON_AGI:        # robot köprüyü ancak laptop da oradaysa bulur
        adim("Laptopu da telefonun hotspot'una bağlıyorum")
        m.laptop.laptopu_bagla(TELEFON_AGI)
        for _ in range(30):
            time.sleep(0.6)
            m.laptopa_bak()
            if m.yer["tur"] == "wifi" and m.yer["ad"] == TELEFON_AGI and m.yer["ip"]:
                break
        else:
            raise Dur("Laptop telefonun hotspot'una giremedi", f"Laptopun Wi-Fi listesinden {TELEFON_AGI} ağını seç, sonra yeniden "
                      "tıkla. " + DOKUNULMADI, ("Wi-Fi listesini aç", "ms-availablenetworks:"))
    return TELEFON_AGI, sifre


def telefon2_hazirla(m, adim):
    """Başka birinin telefonu: laptop hangi hotspot'a bağlıysa robot da oraya gider. Dönen: (ağ adı, şifre)."""
    adim("Laptopun bağlı olduğu hotspot'a bakıyorum")
    liste = ("Wi-Fi listesini aç", "ms-availablenetworks:")
    for _ in range(12):                                 # yeni bağlanan laptop adresini birkaç saniyede alır
        if m.yer["tur"] == "wifi" and m.yer["ad"] and m.yer["ip"]:
            break
        time.sleep(0.6)
        m.laptopa_bak()
    else:
        raise Dur("Laptop bir hotspot'a bağlı değil", "Laptopu arkadaşının hotspot'una bağla, sonra yeniden tıkla. "
                  + DOKUNULMADI, liste)
    ad = m.yer["ad"]
    if ad == TELEFON_AGI:
        raise Dur("Laptop hâlâ senin telefonunda", "Laptopu arkadaşının hotspot'una bağla, sonra yeniden tıkla. Kendi telefonun "
                  "için TELEFONA kısayolunu kullan. " + DOKUNULMADI, liste)
    if not A.kopru_kabul_eder(m.yer["ip"], m.yer["onek"]):          # yurt, okul, kafe: robot girse de köprü onu reddeder
        raise Dur(f"{ad} bir telefon hotspot'u değil", "Okul, yurt ya da kafe ağında robot köprüye bağlanamaz. Laptopu arkadaşının "
                  "hotspot'una bağla, sonra yeniden tıkla. " + DOKUNULMADI, liste)
    bantlar = m.gorulen.get(ad, (0, {}))[1].get("bantlar")
    if bantlar and "2,4" not in bantlar:
        raise Dur(f"{ad} 5 GHz'de", "Robot yalnız 2,4 GHz görür. Arkadaşının telefonunda hotspot ayarından 2,4 GHz'i seç "
                  "(iPhone'da Uyumluluğu Artır), yeniden tıkla. " + DOKUNULMADI)
    sifre = m.laptop.kayitli_sifre(ad)
    if not sifre:                                       # şifresiz ağ: robot oraya bu yoldan giremez
        raise Dur(f"{ad} için kayıtlı şifre yok", "Bu şifresiz bir ağ olabilir. Laptopu arkadaşının şifreli hotspot'una bağla, "
                  "sonra yeniden tıkla. " + DOKUNULMADI, liste)
    return ad, sifre


def laptopa_hazirla(m, adim):
    """Laptopun kendi hotspot'u açık mı? Dönen: (ağ adı, şifre)."""
    adim("Laptopun hotspot'una bakıyorum")
    ayar = ("Hotspot ayarını aç", "ms-settings:network-mobilehotspot")
    e = m.laptop.etkin_nokta()
    if e is None:
        raise Dur("Laptopta internet yok", "Önce laptopu okulun Wi-Fi'ına bağla (giriş sayfası çıkarsa gir), sonra laptopun "
                  "hotspot'unu aç ve yeniden tıkla. " + DOKUNULMADI, ("Wi-Fi listesini aç", "ms-availablenetworks:"))
    if not e["acik"]:
        raise Dur("Laptopun hotspot'u kapalı", "Aşağıdaki düğmeye bas, Mobil etkin nokta'yı aç, sonra bu kısayola yeniden tıkla. " + DOKUNULMADI, ayar)
    if e["bant"] == 2:                                  # TetheringWiFiBand: 0 otomatik, 1 2,4 GHz, 2 5 GHz
        raise Dur("Laptopun hotspot'u 5 GHz'de", "Robot yalnız 2,4 GHz görür. Ayarda Düzenle'ye basıp bandı 2,4 GHz yap, "
                  "yeniden tıkla. " + DOKUNULMADI, ayar)
    for _ in range(12):                                 # yeni açılan hotspot adresini birkaç saniyede alır
        if m.yer["etkin"]:
            break
        time.sleep(0.6)
        m.laptopa_bak()
    else:
        raise Dur("Laptopun hotspot'u tam açılmadı", "Hotspot'u kapatıp aç, sonra yeniden tıkla. " + DOKUNULMADI, ayar)
    m.yer["etkin"] = e["ad"]
    return e["ad"], e["sifre"]


def gecir(kime, m, adim):
    """Robotu telefonun, ikinci telefonun ya da laptopun hotspot'una geçirir. Önce her şeyi denetler, robota en son dokunur.

    Dönen: ('gecti' ya da 'zaten', ağ adı). Olmazsa Dur."""
    adim("Robotun kablosuna bakıyorum")
    m.laptopa_bak()
    if not m.portlar:
        raise Dur(HATALAR["port_yok"][0], HATALAR["port_yok"][1] + " " + DOKUNULMADI)
    ad, sifre = {"telefon": telefona_hazirla, "telefon2": telefon2_hazirla, "laptop": laptopa_hazirla}[kime](m, adim)
    kopruyu_ac(m, adim)
    m.kopruye_bak()
    r = robot_durumu(m)
    if m.canli and m.openai and not r.get("cevrimdisi") and ag_ici(m.canli["ip"], m.yer, kime == "laptop"):
        return "zaten", ad
    for deneme in (1, 2):
        hata = m.bagla(ad, sifre)
        if hata:
            raise Dur(*HATALAR.get(hata, ("Robot bağlanamadı", f"Beklenmeyen durum: {hata}. {DOKUNULMADI}")))
        son = None
        while m.is_["sonuc"] is None:
            if m.is_["adim"] != son:
                son = m.is_["adim"]
                adim(ADIMLAR.get(son, son) + (" (ikinci deneme)" if deneme == 2 else ""))
            time.sleep(0.1)
        kod = m.is_["sonuc"]["kod"]
        if kod == "tamam":
            return "gecti", ad
        if kod != "girilemedi":                         # ağa girememe çoğu kez geçicidir: bir kez daha dene
            break
    raise Dur(*HATALAR.get(kod, ("Robot bağlanamadı", f"Kod: {kod}. Yeniden tıkla.")))


def robot_durumu(m):
    """Robotun köprüdeki son durumu; bilinmiyorsa boş."""
    try:
        return A.yerelden(m.kopru, "/uygulama/durum", {"X-Uygulama-Anahtari": anahtar_oku(m)}).get("robot") or {}
    except (OSError, ValueError, AttributeError):
        return {}


def en_uzun_susma(m, sn=10):
    """Robotun sn saniye içinde köprüye en uzun kaç saniye ses vermediği. Hiç görünmezse sn döner.

    Ağ değişirkenki sessizlik sayılmaz: önce yeni ağdan ilk ses beklenir, 3 saniye de yerleşmesine verilir."""
    for _ in range(16):
        r = robot_durumu(m)
        if r.get("cevrimici") and float(r.get("son_gorulme_sn") or 0) < 1.5:
            break
        time.sleep(0.5)
    time.sleep(3)
    en, bas = 0.0, time.monotonic()
    while time.monotonic() - bas < sn:
        r = robot_durumu(m)
        en = max(en, float(r.get("son_gorulme_sn") or 0) if r.get("cevrimici") else sn)
        time.sleep(0.5)
    return en


# --------------------------------------------------------------------------
# Telefon QR'ları
# --------------------------------------------------------------------------
def anahtar_oku(m):
    return (m.kayit / "uygulama_anahtari.txt").read_text(encoding="ascii").strip()


def dene(ip, port, anahtar):
    """Telefonun yapacağı isteği QR'daki adres ve anahtarla yapar. Dönen: HTTP kodu ya da 0 (ulaşılamadı)."""
    c = http.client.HTTPConnection(ip, port, timeout=2)
    try:
        c.request("GET", "/uygulama/durum", headers={"X-Uygulama-Anahtari": anahtar})
        return c.getresponse().status
    except (OSError, http.client.HTTPException):
        return 0
    finally:
        c.close()


def qr_metni(ip, port, anahtar):
    """Uygulamanın okuduğu metin; köprünün eşleştirme sayfasıyla aynı (uygulama_api.uygulama_eslestir)."""
    return f"pitircik://eslestir?adres={quote(f'{ip}:{port}', safe='')}&anahtar={quote(anahtar, safe='')}"


def qr_ayni(m, anahtar):
    """Aynı ağ QR'ı: {'ip', 'metin' (yanlışsa None), 'not', 'iyi'}. Çalışmayacak QR hiç gösterilmez."""
    y = m.yer
    telefonda = y["tur"] == "wifi" and y["ad"] == TELEFON_AGI
    if telefonda or y["etkin"] is None:
        ip, onek = y["ip"], y["onek"]
        yazi = "Laptop telefonunun hotspot'unda. Uygulamada bunu okut." if telefonda else f"Telefonunu da {y['ad'] or 'laptopun'} ağına bağla."
    else:
        ip, onek, yazi = A.ETKIN_IP, 24, f"Önce telefonunu laptopun hotspot'una bağla: {y['etkin'] or 'laptopun hotspot adı'}"
    if not ip:
        return {"ip": None, "metin": None, "iyi": False, "not": "Laptop hiçbir ağa bağlı değil. Telefonunun hotspot'unu aç, laptopu ona bağla."}
    kod = dene(ip, m.kopru, anahtar)
    if kod == 403 and telefonda and A.kopru_kabul_eder(ip, onek):   # hotspot adres değiştirmiş: köprüye yenisini bildir
        m._kopruye_bildir({"ip": ip, "onek": onek})
        kod = dene(ip, m.kopru, anahtar)
    if kod == 200:
        return {"ip": ip, "metin": qr_metni(ip, m.kopru, anahtar), "iyi": True, "not": yazi}
    return {"ip": ip, "metin": None, "iyi": False, "not": {
        403: f"Laptop şu an {y['ad'] or 'başka bir'} ağında, telefon buradan bağlanamaz. Telefonunun ya da laptopun hotspot'unu "
             "kullan, olmazsa Tailscale QR'ını okut.",
        401: "Köprünün anahtarı değişmiş. Köprü penceresini kapatıp 3 - Köprüyü başlat'a tıkla."}.get(kod, "Köprü bu adresten cevap vermiyor.")}


def qr_uzak(m, anahtar):
    """Tailscale QR'ı; alanlar qr_ayni ile aynı."""
    d = m.laptop.tailscale()
    if d is None:
        return {"ip": None, "metin": None, "iyi": False, "not": "Laptopta Tailscale bulunamadı ya da cevap vermiyor."}
    ben = d.get("Self") or {}
    ip = next((a for a in ben.get("TailscaleIPs") or [] if ":" not in a), None)
    if d.get("BackendState") != "Running" or not ip:
        return {"ip": None, "metin": None, "iyi": False, "not": "Laptopta Tailscale kapalı. Saatin yanındaki simgesinden Connect'e bas."}
    if dene(ip, m.kopru, anahtar) != 200:
        return {"ip": ip, "metin": None, "iyi": False, "not": "Köprü Tailscale adresinden cevap vermiyor. Köprüyü kapatıp yeniden aç."}
    telefon = [p for p in (d.get("Peer") or {}).values() if p.get("OS") in ("android", "iOS")]
    acik, internet = any(p.get("Online") for p in telefon), ben.get("Online")
    yazi = ("Laptop Tailscale'e ulaşamıyor, internetine bak." if not internet else
            "Telefonunda da Tailscale açık. Her ağdan çalışır." if acik else
            "Telefonunda Tailscale kapalı. Önce telefonda Tailscale'i aç, sonra okut.")
    return {"ip": ip, "metin": qr_metni(ip, m.kopru, anahtar), "iyi": bool(internet and acik), "not": yazi}


def robot_yazisi(m):
    """(yazı, iyi mi)"""
    if not m.openai:
        return "Köprü açık ama yapay zekâ hazır değil. Köprü penceresinde OPENAI_API_KEY: VAR yazmalı.", False
    if m.canli:
        return f"Köprü açık, robot bağlı ({m._robot_nerede() or m.canli['ip']}).", True
    return "Köprü açık ama robot bağlı değil. Robotu telefona ya da laptopa bağlayan kısayola tıkla.", False


def qr_denetle(m, hangi):
    """Adresleri ve anahtarı baştan okur, her QR'ı gerçekten dener."""
    m.laptopa_bak()
    m.kopruye_bak()
    try:
        anahtar = anahtar_oku(m)
    except OSError:                                     # telefon hiç eşleşmemiş: köprü anahtarı bu sayfada üretir
        c = http.client.HTTPConnection("127.0.0.1", m.kopru, timeout=5)
        c.request("GET", "/uygulama/eslestir")
        c.getresponse().read()
        c.close()
        anahtar = anahtar_oku(m)
    islev = {"ayni": qr_ayni, "uzak": qr_uzak}
    return {"qr": {ad: f(m, anahtar) for ad, f in islev.items() if hangi in (None, ad)}, "robot": robot_yazisi(m)}


# --------------------------------------------------------------------------
# Pencere
# --------------------------------------------------------------------------
ZEMIN, YAZI, SOLUK, SARI, YESIL, KIRMIZI = "#10131b", "#f6f7fc", "#afb8d1", "#ffcf62", "#5fd38d", "#ff8a7a"


class Pencere:
    def __init__(self, baslik, en):
        import tkinter as tk
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except (AttributeError, OSError):
            pass
        self.tk, self.kok = tk, tk.Tk()
        self.olcek = self.kok.winfo_fpixels("1i") / 96
        self.kok.title("Pıtırcık")
        self.kok.configure(bg=ZEMIN, padx=self.px(26), pady=self.px(20))
        self.kok.resizable(False, False)
        self.en, self.kuyruk, self.mesgul, self.kapat = self.px(en), queue.Queue(), False, False
        self.yazi("PITIRCIK", 10, SARI, "bold").pack()
        self.baslik = self.yazi(baslik, 19, YAZI, "bold")
        self.baslik.pack(pady=(0, self.px(8)))
        self.kok.protocol("WM_DELETE_WINDOW", self.kapatildi)
        self.kok.attributes("-topmost", True)           # tıklanınca öne gelsin, sonra öteki pencereleri kapatmasın
        self.kok.after(1500, lambda: self.kok.attributes("-topmost", False))
        self.kok.after(60, self._bosalt)

    def px(self, n):
        return round(n * self.olcek)

    def yazi(self, metin, boy, renk=YAZI, kalin="normal", ana=None, en=None):
        return self.tk.Label(ana or self.kok, text=metin, font=("Segoe UI", boy, kalin), fg=renk, bg=ZEMIN,
                             wraplength=en or self.en, justify="center")

    def dugme(self, metin, islev, ana=None):
        return self.tk.Button(ana or self.kok, text=metin, command=islev, font=("Segoe UI", 11, "bold"), fg="#10131b", bg=SARI,
                              activebackground="#ffe09a", relief="flat", padx=self.px(16), pady=self.px(6), cursor="hand2")

    def ortala(self):
        k = self.kok
        k.update_idletasks()
        k.geometry(f"+{(k.winfo_screenwidth() - k.winfo_reqwidth()) // 2}+{max(0, (k.winfo_screenheight() - k.winfo_reqheight()) // 3)}")

    def kapatildi(self):
        if self.mesgul:                                 # robota yarım ayar kalmasın: iş arkada bitince kapanır
            self.kapat = True
            self.kok.withdraw()
        else:
            self.kok.destroy()

    def _bosalt(self):
        while not self.kuyruk.empty():
            islev = self.kuyruk.get()
            islev()
        if self.kapat and not self.mesgul:
            return self.kok.destroy()
        self.kok.after(60, self._bosalt)

    def sonra(self, islev):
        """Başka iş parçacığından ekrana dokunmanın tek yolu."""
        self.kuyruk.put(islev)


def gecis_penceresi(kime, m):
    p = Pencere({"telefon": "Robotu telefona bağlıyorum", "telefon2": "Robotu telefon 2'ye bağlıyorum",
                 "laptop": "Robotu laptopa bağlıyorum"}[kime], 430)
    durum = p.yazi("Başlıyorum…", 13, SOLUK)
    durum.pack(pady=p.px(6))
    ek = p.yazi("USB kablosunu çıkarma.", 11, SOLUK)
    ek.pack()
    alt = p.tk.Frame(p.kok, bg=ZEMIN)
    alt.pack(pady=(p.px(14), 0))

    def bitti(baslik, renk, metin, ek_metin, dugme=None):
        p.mesgul = False
        p.baslik.config(text=baslik, fg=renk)
        durum.config(text=metin, fg=YAZI)
        ek.config(text=ek_metin)
        if dugme:
            p.dugme(dugme[0], dugme[1], alt).pack(side="left", padx=p.px(5))
        p.dugme("Kapat", p.kok.destroy, alt).pack(side="left", padx=p.px(5))
        p.ortala()

    def calis():
        bas = time.monotonic()
        try:
            sonuc, ad = gecir(kime, m, lambda t: p.sonra(lambda: durum.config(text=t + "…")))
        except Dur as e:
            baslik, aciklama, d = e.baslik, e.aciklama, e.dugme
            return p.sonra(lambda: bitti(baslik, KIRMIZI, aciklama, "", d and (d[0], lambda: m.laptop.ac(d[1]))))
        except Exception as e:  # noqa: BLE001  (pythonw'nin konsolu yok: hata sessizce kaybolmasın)
            hata = f"{type(e).__name__}: {e}"
            return p.sonra(lambda: bitti("Beklenmeyen bir hata oldu", KIRMIZI, "Yeniden tıkla. Olmazsa 5 - Robotu Wi-Fi'a bağla'yı kullan.", hata))
        finally:
            gunluk_yaz(m)
        sn = round(time.monotonic() - bas)
        metin = f"Robot zaten {ad} ağındaydı." if sonuc == "zaten" else f"Robot {ad} ağına geçti ({sn} saniye)."
        telefon = ("Telefondaki uygulama bağlanmazsa QR'ı yeniden okut." if kime == "telefon" else
                   f"Telefonunu {ad} ağına bağla ya da Tailscale'i aç, sonra QR'ı okut.")
        qr = ("QR'ı göster", lambda: subprocess.Popen([sys.executable, str(Path(__file__).resolve()), "qr"]))
        p.sonra(lambda: bitti("TAMAM, robot hazır", YESIL, metin, telefon + "\nBağlantının sağlamlığını ölçüyorum, 15 saniye…", qr))
        en = en_uzun_susma(m)
        son = ("Bağlantı sağlam." if en < 3.5 else
               f"DİKKAT: bağlantı dalgalı, robot bir ara {en:.0f} saniye sustu. " +
               ("Öteki kısayol daha sağlam olabilir." if kime == "laptop" else "Robotu telefona yaklaştır."))
        p.sonra(lambda: ek.config(text=f"{telefon}\n{son}", fg=SOLUK if en < 3.5 else SARI))

    p.mesgul = True
    threading.Thread(target=calis, daemon=True).start()
    p.ortala()
    p.kok.mainloop()


def gunluk_yaz(m):
    """Son geçişin ayrıntısı; bir sorun olursa bakmak için. Robotla konuşan kod şifreyi buraya yazmaz."""
    try:
        (m.kayit / "gecis_son.txt").write_text(time.strftime("%Y-%m-%d %H:%M:%S\n") + m.gunluk, encoding="utf-8")
    except OSError:
        pass


def qr_ciz(tuval, metin, boy):
    """QR'ı çizer. Kenarda 4 birim beyaz boşluk kalır: kamera onu arar."""
    import qrcode
    q = qrcode.QRCode(border=4)
    q.add_data(metin)
    q.make(fit=True)
    kare = q.get_matrix()
    b = boy // len(kare)
    kay = (boy - b * len(kare)) // 2
    tuval.delete("all")
    for y, satir in enumerate(kare):
        for x, dolu in enumerate(satir):
            if dolu:
                tuval.create_rectangle(kay + x * b, kay + y * b, kay + (x + 1) * b, kay + (y + 1) * b, fill="black", width=0)


def qr_penceresi(hangi, m):
    adlar = {"ayni": "Aynı ağ", "uzak": "Tailscale"}
    p = Pencere("QR kodlarını deniyorum…", 360 if hangi else 760)
    robot = p.yazi("", 12, SOLUK)
    robot.pack(pady=(0, p.px(10)))
    sira = p.tk.Frame(p.kok, bg=ZEMIN)
    sira.pack()
    boy, kutular = p.px(340), {}
    for ad in [hangi] if hangi else adlar:
        k = p.tk.Frame(sira, bg=ZEMIN)
        k.pack(side="left", padx=p.px(12), anchor="n")
        p.yazi(adlar[ad], 15, SARI, "bold", k).pack()
        tuval = p.tk.Canvas(k, width=boy, height=boy, bg=ZEMIN, highlightthickness=0)
        tuval.pack(pady=p.px(6))
        adres, bilgi = p.yazi("", 11, SOLUK, ana=k), p.yazi("", 11, YAZI, ana=k, en=boy)
        adres.pack()
        bilgi.pack()
        kutular[ad] = {"tuval": tuval, "adres": adres, "not": bilgi, "metin": ""}
    alt = p.yazi("", 10, SOLUK)
    alt.pack(pady=(p.px(12), 0))

    def goster(d):
        for ad, q in d["qr"].items():
            k = kutular[ad]
            if q["metin"] != k["metin"]:
                k["metin"] = q["metin"]
                k["tuval"].config(bg="white" if q["metin"] else "#1b2030")
                if q["metin"]:
                    qr_ciz(k["tuval"], q["metin"], boy)
                else:
                    k["tuval"].delete("all")
                    k["tuval"].create_text(boy // 2, boy // 2, text="Şu an\nçalışmaz", fill=KIRMIZI, justify="center", font=("Segoe UI", 20, "bold"))
            k["adres"].config(text=f"{q['ip']}:{m.kopru}" if q["metin"] else "")
            k["not"].config(text=("✓ " if q["iyi"] else "! ") + q["not"], fg=YESIL if q["iyi"] else SARI if q["metin"] else KIRMIZI)
        var = any(q["metin"] for q in d["qr"].values())
        p.baslik.config(text="QR kodları doğru" if var else "Şu an okutulacak QR yok", fg=YESIL if var else KIRMIZI)
        robot.config(text=d["robot"][0], fg=SOLUK if d["robot"][1] else SARI)
        alt.config(text=f"Son deneme {time.strftime('%H:%M:%S')}. Pencere açıkken kendiliğinden yenilenir. Kodu kimseyle paylaşma.")

    def hata(baslik, metin):
        p.baslik.config(text=baslik, fg=KIRMIZI)
        robot.config(text=metin, fg=YAZI)
        for k in kutular.values():                      # denenemeyen QR ekranda kalmasın
            k["metin"] = ""
            k["tuval"].delete("all")
            k["tuval"].config(bg=ZEMIN)
            k["adres"].config(text="")
            k["not"].config(text="")

    def calis():
        ilk = True
        while True:
            try:
                if ilk:
                    kopruyu_ac(m, lambda t: p.sonra(lambda: robot.config(text=t + "…")))
                if m.kopru_acik_mi():
                    d = qr_denetle(m, hangi)
                    p.sonra(lambda d=d: goster(d))
                else:
                    p.sonra(lambda: hata("Köprü kapandı", "3 - Köprüyü başlat'a tıkla. Açılınca kodlar kendiliğinden gelir."))
            except Dur as e:
                p.sonra(lambda e=e: hata(e.baslik, e.aciklama))
            except Exception as e:  # noqa: BLE001  (tek hata pencereyi dondurmasın)
                p.sonra(lambda e=e: hata("QR denenemedi, yeniden deniyorum", f"{type(e).__name__}: {e}"))
            ilk = False
            time.sleep(5)

    threading.Thread(target=calis, daemon=True).start()
    p.ortala()
    p.kok.mainloop()


def main(arg):
    m = A.Merkez(Windows())
    if arg[:1] in (["telefon"], ["telefon2"], ["laptop"]):
        return gecis_penceresi(arg[0], m)
    if arg[:1] == ["qr"] and arg[1:] in ([], ["ayni"], ["uzak"]):
        return qr_penceresi(arg[1] if arg[1:] else None, m)
    sys.exit(__doc__)


if __name__ == "__main__":
    if os.name != "nt":
        sys.exit("Bu kısayollar Windows içindir.")
    try:
        main(sys.argv[1:])
    except Exception as hata:  # noqa: BLE001
        ctypes.windll.user32.MessageBoxW(None, f"Pencere açılamadı ({type(hata).__name__}: {hata}).", "Pıtırcık", 0x30)
