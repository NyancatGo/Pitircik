# -*- coding: utf-8 -*-
"""
Pıtırcık mobil uygulaması API'si (Flask Blueprint).

Robot bu modüle izinli ağdan nabız atar. Robot anahtarı ayarlandığında nabızlar imzalıdır.
Uygulama X-Uygulama-Anahtari başlığıyla konuşur; anahtar kayitlar/uygulama_anahtari.txt'de
durur ve yalnızca 127.0.0.1'den açılan /uygulama/eslestir sayfasında QR ile gösterilir.

OpenAI'ye giden TEK uç /uygulama/duy'dur: telefonda basılı tutarak söylenen sesi yazıya çevirir ve yalnız
metni döndürür (köprünün kendi stt_cagri işleviyle; günlük kotadan bir istek düşer). Öteki uçlar OpenAI'ye
gitmez; /uygulama/sor yalnızca robotun mevcut /sor -> /ask_text yolunu tetikleyen bir seri komut kuyruğa ekler.
Komut ve eylem kuyrukları kilitlidir.
"""
import functools
import hmac
import io
import ipaddress
import json
import math
import os
import re
import secrets
import sqlite3
import tempfile
import threading
import time
from collections import deque
from contextlib import contextmanager
from datetime import timedelta
from html import escape
from pathlib import Path
from statistics import median
from urllib.parse import quote, urlsplit

from flask import Blueprint, Response, jsonify, request

import ayarlar
import asistan_araclari as A
import alarmlar
import dogru_saat
import robot_kimlik
import karakter

bp = Blueprint("uygulama", __name__)

# --------------------------------------------------------------------------
# Ayarlar ve durum
# --------------------------------------------------------------------------
KUYRUK_MAX = 16                 # robot başına bekleyen komut+eylem tavanı
OGE_OMUR_SN = 30.0              # eski komut robot geri gelince çalıştırılmasın
TESLIM_SONUC_OMUR_SN = 90.0
TESLIM_SONUC_MAX = 128
NABIZ_KOMUT_MAX = 4
NABIZ_EYLEM_MAX = 4
CEVRIMICI_SN = 12.0             # son nabız bu kadar yeniyse robot çevrimiçi (birkaç kaçan nabız ekranı düşürmesin)
ROBOT_ISTEK_TAVAN_SN = 30.0      # firmware'in HTTP bekleme süresini az bir payla kapsar
UYGULAMA_AKTIF_SN = 8.0         # telefon bu sürede köprüye geldiyse robot sık nabız atar (yoksa seyrek)
SORU_MAX = 200
SOYLE_MAX = 200                 # seri satır 255 bayt tavanına sığmalı
SES_EN_AZ_BAYT = 16000          # 0,5 sn: robottaki bas-konuş butonuyla aynı alt sınır
GECMIS_SAAT = 24                # ruh hâli grafiği: son 24 saat, dakikada bir örnek

_DURUMLAR = ("IDLE", "LISTENING", "THINKING", "TALKING", "HAPPY", "SAD", "SURPRISED", "DIZZY", "SLEEPY")
_YUZLER = ("happy", "sad", "surprised", "dizzy", "listening", "thinking", "sleepy", "idle")
_IPTAL_HEDEFLERI = ("hepsi", "pomodoro", "zamanlayici", "hatirlatma")

_kilit = threading.RLock()
_son_durum = None               # son nabız gövdesi (doğrulanmış)
_son_gorulme = 0.0              # time.monotonic()
_robot_adres = None              # son geçerli nabzın gerçek TCP eş adresi
_robot_istekleri = {}            # istek -> (başlangıç, ilk nabız sıra numarası)
_nabiz_sira = 0                 # yalnız yeni robot durum paketinde artar
_gecmis = deque()               # (monotonic, m, e, durum) — dakikada bir örnek
_komutlar = deque()             # (monotonic, satır)
_eylemler = deque()             # (monotonic, eylem dict)
_teslimler = deque()            # (monotonic, robot açılışı, komut paketi)
_teslim_sonuclari = {}          # kimlik -> (monotonic, sonuç)
_robot_baslangic = None
_sohbet_surum = 0
_uygulama_son = None            # son geçerli anahtarlı uygulama isteği (monotonic)
# Robotun ağ görevi ses çalarken nabız atamaz. Konuştuğunu ve hâlâ burada olduğunu, verdiğimiz sesin süresinden
# biliriz. _ses_sira'dan sonra nabız gelirse gerçek durum yine önceliklidir.
MELODI_SN = {"neseli": 5.4, "dogum_gunu": 9.9, "kucuk_yildiz": 12.8, "ninni": 13.5}   # firmware MEL_* toplamları
OYUN_ANIM_SN = 2.2              # firmware OYUN_ANIM_MS: ses inmiş olsa da konuşma animasyondan sonra başlar
SES_PAY_SN = 3.0                # indirme, dolgu sözü ve ilk nabız payı (yalnız çevrimiçi sayılmak için)
SES_BEKLEME_SN = 16.0           # cevap verildi, ilk ses parçası üretiliyor: robot hâlâ düşünüyor (PARCA_BEKLEME_SN + pay)
_ses_sira = -1
_dusunme_bitis = _konusma_bitis = 0.0
_melodi_sn = _oyun_sn = 0.0
_calma_bitis = 0.0

robot_uyandi = threading.Event()  # robot bağlandı ya da uykudan uyandı: köprü OpenAI bağlantılarını şimdiden hazırlar

_kopru = None                   # pitircik_kopru modülü (dairesel import olmasın diye kayıt sırasında verilir)


def kaydet(kopru_modulu):
    """pitircik_kopru app.register_blueprint öncesi bir kez çağırır."""
    global _kopru
    _kopru = kopru_modulu


def _simdi():
    return time.monotonic()


def _hata(metin, kod=400):
    return jsonify({"hata": metin}), kod


def _istek_nesnesi():
    veri = request.get_json(silent=True)
    return veri if isinstance(veri, dict) else {}


# --------------------------------------------------------------------------
# Eşleştirme anahtarı
# --------------------------------------------------------------------------
def _anahtar_yolu():
    return Path(ayarlar.KAYIT_KLASORU) / "uygulama_anahtari.txt"


def _anahtar_yaz(anahtar):
    yol = _anahtar_yolu()
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=str(yol.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="ascii") as f:
            f.write(anahtar + "\n")
        os.replace(gecici, yol)
        try:
            os.chmod(yol, 0o600)
        except OSError:
            pass
    except Exception:
        try:
            os.remove(gecici)
        except OSError:
            pass
        raise


_anahtar_kilit = threading.Lock()
_anahtar_bellek = {}            # dosya yolu -> (son geçerli anahtar, dosyaya yazılabildi mi)


def anahtar_al():
    """Var olan anahtarı okur; yoksa/bozuksa yeni üretir. Değer loglanmaz.
    Dosya bir an okunamaz ya da yazılamazsa bellekteki anahtar geçerlidir: eşleşmiş telefon düşmesin."""
    yol = _anahtar_yolu()
    with _anahtar_kilit:
        bellek, yazildi = _anahtar_bellek.get(yol, ("", True))
        try:
            anahtar = yol.read_text(encoding="ascii").strip()
        except (FileNotFoundError, UnicodeDecodeError):
            anahtar = ""
        except OSError:
            if not bellek:
                raise       # köprü yeni açıldı ve dosya kilitli: yenisini yazıp eşleşmeyi silme
            return bellek
        yazildi_simdi = True
        if not re.fullmatch(r"[A-Za-z0-9_-]{20,128}", anahtar):
            anahtar = bellek if bellek and not yazildi else secrets.token_urlsafe(24)
            try:
                _anahtar_yaz(anahtar)
            except OSError:
                yazildi_simdi = False
        _anahtar_bellek[yol] = (anahtar, yazildi_simdi)
        return anahtar


def _yerel_ad(ad):
    try:
        return ad == "localhost" or ipaddress.ip_address(ad or "").is_loopback
    except ValueError:
        return False


def _yerel_mi():
    """Bu bilgisayardan, doğrudan açılan sayfa mı? Tarayıcıdaki başka bir site de 127.0.0.1'e istek atabilir:
    adres çubuğundaki ad (Host) ve isteği yapan sayfa (Origin) da yerel olmalı."""
    if not _yerel_ad(request.remote_addr) or not _yerel_ad(urlsplit("//" + request.host).hostname):
        return False
    kaynak = request.headers.get("Origin")
    return kaynak is None or _yerel_ad(urlsplit(kaynak).hostname)


@bp.before_request
def _anahtar_kapisi():
    """Uygulama uçları anahtar ister; /robot/* ve yalnız-yerel sayfalar ayrık."""
    if request.path.startswith("/robot/"):
        return None
    if request.path in ("/uygulama/eslestir", "/uygulama/anahtar_yenile"):
        return None         # bu ikisi kendi içinde 127.0.0.1 şartı uygular
    gelen = request.headers.get("X-Uygulama-Anahtari", "")
    if not gelen or not gelen.isascii() or not hmac.compare_digest(gelen, anahtar_al()):
        return _hata("anahtar gecersiz", 401)
    global _uygulama_son
    with _kilit:
        _uygulama_son = _simdi()
    return None


# --------------------------------------------------------------------------
# Girdi temizliği
# --------------------------------------------------------------------------
_DENETIM_RE = re.compile(r"[\x00-\x1f\x7f-\x9f]")
_TESLIM_KIMLIK = re.compile(r"[0-9a-f]{16}")


def _teslim_kimligi(deger):
    return deger if isinstance(deger, str) and _TESLIM_KIMLIK.fullmatch(deger) else None


def metin_temizle(deger, tavan=None):
    """Tek satır, denetim karakterisiz, kırpılmış metin. Boşsa ''."""
    if not isinstance(deger, str):
        return ""
    metin = " ".join(_DENETIM_RE.sub(" ", deger).split())
    return metin[:tavan].rstrip() if tavan is not None and len(metin) > tavan else metin


def _olcum(deger, alt, ust):
    """H ve I değerlerini yuvarlamak etkin kural kümesini değiştirebilir."""
    if isinstance(deger, bool) or not isinstance(deger, (int, float)):
        return None
    deger = float(deger)
    if deger != deger or deger in (float("inf"), float("-inf")):
        return None
    return max(alt, min(ust, deger))


def _sayi(deger, alt, ust, ondalik=False):
    deger = _olcum(deger, alt, ust)
    if deger is None:
        return None
    return round(deger, 2) if ondalik else int(deger)


def _bool(deger):
    return deger if isinstance(deger, bool) else None


# --------------------------------------------------------------------------
# Robot nabız doğrulama
# --------------------------------------------------------------------------
def _nabiz_dogrula(ham):
    if not isinstance(ham, dict):
        return None
    durum = ham.get("durum")
    if durum not in _DURUMLAR:
        return None
    m = _sayi(ham.get("m"), 0, 100, True)
    e = _sayi(ham.get("e"), 0, 100, True)
    if m is None or e is None:
        return None
    d = {
        "durum": durum, "m": m, "e": e,
        "s": _sayi(ham.get("s"), 0, 10),
        "h": _olcum(ham.get("h"), 0.0, 2.0),
        "i": _olcum(ham.get("i"), 0, 120),
        "kurallar": (lambda k: (k & 0x1FFE) if k is not None else None)(_sayi(ham.get("kurallar"), 0, 8190)),
        "sicaklik": _sayi(ham.get("sicaklik"), -40, 125, True),
        "ses": _sayi(ham.get("ses"), 0, 100),
        "uyku_sn": _sayi(ham.get("uyku_sn"), 1, 3600),
        "rssi": _sayi(ham.get("rssi"), -127, 127),
        "uptime_sn": _sayi(ham.get("uptime_sn"), 0, 10 ** 9),
        "heap": _sayi(ham.get("heap"), 0, 10 ** 9),
    }
    for ad in ("sohbet", "hmm", "yazi", "hareket", "cevrimdisi"):
        d[ad] = bool(ham.get(ad))
    for ad in ("alkis", "canli"):
        if isinstance(ham.get(ad), bool):
            d[ad] = ham[ad]
    ip = ham.get("ip")
    try:
        d["ip"] = str(ipaddress.ip_address(str(ip))) if ip else ""
    except ValueError:
        d["ip"] = ""
    surum = metin_temizle(ham.get("surum"), 16)
    d["surum"] = surum
    for alan in ("gece", "gece_kisik", "kalici_alarm", "uzak_melodi", "mimik"):
        if isinstance(ham.get(alan), bool):
            d[alan] = ham[alan]
    for alan in ("oyun_dokun", "oyun_hareket"):
        sayac = ham.get(alan)
        if type(sayac) is int and 0 <= sayac <= 0xFFFFFFFF:
            d[alan] = sayac
    yanit_ms = _sayi(ham.get("ilk_yanit_ms"), 0, 120000)
    if yanit_ms is not None:
        d["ilk_yanit_ms"] = yanit_ms
    neden = ham.get("kopru_durum")
    if neden in ("hazir", "wifi_yok", "kopru_yok", "cevrimdisi", "kimlik"):
        d["kopru_durum"] = neden
    d["sayaclar"] = _sayaclar_ayristir(ham.get("sayaclar"))
    d["sayaclar_ham"] = metin_temizle(ham.get("sayaclar"), 160)
    return d


def _sayaclar_ayristir(ham):
    """Nabızdaki X-Zamanlayici biçimi: P=calisma,kalan,tur,toplam;Z=kalan;H=kalan."""
    metin = metin_temizle(ham, 160)
    if not metin:
        return []
    sonuc = []
    for parca in metin.split(";")[:6]:
        parca = parca.strip()
        if not parca or "=" not in parca:
            continue
        tur, _, geri = parca.partition("=")
        tur = tur.strip().upper()
        alan = [a.strip() for a in geri.split(",")]
        try:
            if tur == "P" and len(alan) == 4 and alan[0].lower() in ("calisma", "mola"):
                kalan, tur_no, toplam = int(alan[1]), int(alan[2]), int(alan[3])
                if 0 <= kalan <= 7 * 86400 and 1 <= tur_no <= 99 and 1 <= toplam <= 99:
                    sonuc.append({"tur": "pomodoro", "evre": alan[0].lower(), "kalan_sn": kalan,
                                  "tur_no": tur_no, "tur_sayisi": toplam})
            elif tur in ("Z", "H") and len(alan) == 1:
                kalan = int(alan[0])
                if 0 <= kalan <= 7 * 86400:
                    sonuc.append({"tur": "zamanlayici" if tur == "Z" else "hatirlatma", "kalan_sn": kalan})
        except ValueError:
            continue
    return sonuc


# --------------------------------------------------------------------------
# Komut / eylem kuyruğu (kilitli)
# --------------------------------------------------------------------------
def _temizle_kilitli(simdi):
    while _komutlar and simdi - _komutlar[0][0] > OGE_OMUR_SN:
        _komutlar.popleft()
    while _eylemler and simdi - _eylemler[0][0] > OGE_OMUR_SN:
        _eylemler.popleft()
    while _teslimler and simdi - _teslimler[0][0] > OGE_OMUR_SN:
        _, _, paket = _teslimler.popleft()
        _teslim_sonuclari[paket["id"]] = (simdi, "zaman_asimi")
    while _teslim_sonuclari:
        kimlik, (an, _) = next(iter(_teslim_sonuclari.items()))
        if len(_teslim_sonuclari) <= TESLIM_SONUC_MAX and simdi - an < TESLIM_SONUC_OMUR_SN:
            break
        del _teslim_sonuclari[kimlik]


def _kuyruga_al(alan, deger, **cevap):
    """Yeni robotlar uygulama onayı verir. Eski robotlar dizi biçimini kullanır."""
    simdi = _simdi()
    with _kilit:
        _temizle_kilitli(simdi)
        if len(_komutlar) + len(_eylemler) + len(_teslimler) >= KUYRUK_MAX:
            return _hata("kuyruk dolu", 429)
        if _son_durum is not None and _robot_baslangic:
            if not _cevrimici_mi():
                return _hata("robot cevrimdisi", 503)
            kimlik = secrets.token_hex(8)
            _teslimler.append((simdi, _robot_baslangic, {"id": kimlik, alan: deger}))
            cevap["teslim_id"] = kimlik
        else:
            kuyruk = _komutlar if alan == "komut" else _eylemler
            kuyruk.append((simdi, deger))
        return jsonify({"ok": True, **cevap})


def _robot_durumu_simdi():
    with _kilit:
        return _robot_durumu_kilitli(_aktif_robot_istekleri_kilitli(_simdi()))


def _robot_bos_mu():
    """Dinleme, düşünme ve konuşma dışında soru/söyletme kabul. Üzgün, şaşkın, uykulu boş sayılır.
    Dinlerken gelen soru kullanıcının kaydını keserdi (firmware de reddeder)."""
    return _robot_durumu_simdi() not in (None, "LISTENING", "THINKING", "TALKING")


def robot_goruldu():
    """Robot /ask, /soyle veya /audio ile buradaysa nabız susmuş sayılmasın.

    Uzun soru sırasında nabız durur. Saat yenilenmezse telefon 12 sn sonra
    robotu düşmüş gösterir, oysa robot köprüyle konuşuyordur.
    """
    global _son_gorulme
    with _kilit:
        if _son_durum is not None and request.remote_addr == _robot_adres:
            _son_gorulme = _simdi()


def robot_cevabi(eylemler):
    """Robota cevap JSON'u verildi: ses parçalarından önce animasyon, sonra melodi var mı?"""
    global _ses_sira, _dusunme_bitis, _konusma_bitis, _calma_bitis, _melodi_sn, _oyun_sn
    with _kilit:
        _ses_sira, _dusunme_bitis = _nabiz_sira, _simdi() + SES_BEKLEME_SN
        _konusma_bitis = _calma_bitis = 0.0
        _melodi_sn = sum(MELODI_SN.get(e.get("ad"), 0.0) for e in eylemler or () if e.get("tur") == "melodi")
        _oyun_sn = OYUN_ANIM_SN if any(e.get("tur") in ("zar", "yazitura", "tkm") for e in eylemler or ()) else 0.0


def robot_sesi(ilk, sn):
    """Robota sn saniyelik ses verildi; parçalar sırayla çalınır."""
    global _ses_sira, _dusunme_bitis, _konusma_bitis, _calma_bitis
    with _kilit:
        if _son_durum is None or request.remote_addr != _robot_adres:
            return
        simdi = _simdi()
        _dusunme_bitis = 0.0
        _konusma_bitis = (simdi + _oyun_sn if ilk else max(simdi, _konusma_bitis)) + sn
        _calma_bitis = _konusma_bitis + _melodi_sn
        _ses_sira = _nabiz_sira


@contextmanager
def robot_istegi():
    """HTTP yanıtı hazırlanırken aynı robota ait çalışmayı mobilde görünür tut."""
    global _son_gorulme
    istek = object()
    with _kilit:
        if _son_durum is not None and request.remote_addr == _robot_adres:
            _son_gorulme = _simdi()
            _robot_istekleri[istek] = (_son_gorulme, _nabiz_sira)
    try:
        yield
    finally:
        with _kilit:
            _robot_istekleri.pop(istek, None)


def _aktif_robot_istekleri_kilitli(simdi):
    return [sira for bas, sira in _robot_istekleri.values() if simdi - bas < ROBOT_ISTEK_TAVAN_SN]


def _robot_durumu_kilitli(istekler):
    durum = (_son_durum or {}).get("durum")
    # İstekten sonra gelen gerçek robot durumu her zaman önceliklidir.
    if durum is not None and durum != "TALKING" and _nabiz_sira in istekler:
        return "THINKING"
    if durum is not None and _ses_sira == _nabiz_sira:
        if _simdi() < _konusma_bitis:
            return "TALKING"
        if _simdi() < _dusunme_bitis and durum != "TALKING":
            return "THINKING"
    return durum


def _caliyor_kilitli(simdi):
    return _ses_sira == _nabiz_sira and simdi < _calma_bitis + SES_PAY_SN


def _cevrimici_mi():
    with _kilit:
        simdi = _simdi()
        return _son_durum is not None and (simdi - _son_gorulme < CEVRIMICI_SN or _caliyor_kilitli(simdi)
                                           or bool(_aktif_robot_istekleri_kilitli(simdi)))


def robot_uyanik_mi():
    """Robot bağlı ve uyumuyor: birazdan soru gelebilir."""
    with _kilit:
        return _cevrimici_mi() and (_son_durum or {}).get("durum") != "SLEEPY"


def _mesgul_kontrol():
    """Soru/söyletme öncesi ortak kontrol. Sorun yoksa None."""
    if not _cevrimici_mi():
        return _hata("robot cevrimdisi", 503)
    if not _robot_bos_mu():
        return _hata("robot mesgul", 409)
    return None


@bp.route("/robot/nabiz", methods=["POST"])
def robot_nabiz():
    global _son_durum, _son_gorulme, _nabiz_sira, _robot_baslangic, _robot_adres, _ses_sira, _calma_bitis
    if not request.content_length or request.content_length > 8192:
        return _hata("nabiz boyutu gecersiz", 400)
    ham = request.get_json(silent=True)
    d = _nabiz_dogrula(ham)
    if d is None:
        return _hata("nabiz gecersiz")
    simdi = _simdi()
    baslangic = _teslim_kimligi(ham.get("teslim_baslangic"))
    imza_sira = request.headers.get("X-Robot-Sira", "")
    try:
        robot_anahtari = robot_kimlik.anahtar()
    except ValueError:
        return _hata("robot kimligi yapilandirilmamis", 503)
    if robot_anahtari and not robot_kimlik.dogrula(
        robot_anahtari, baslangic or "", imza_sira, request.headers.get("X-Robot-Imza", ""), request.get_data()
    ):
        return _hata("robot kimligi dogrulanamadi", 401)
    onay = _teslim_kimligi(ham.get("teslim_onay"))
    uygulandi = ham.get("teslim_uygulandi")
    with _kilit:
        if d["durum"] != "SLEEPY" and not robot_uyanik_mi():
            robot_uyandi.set()
        if _robot_adres != request.remote_addr or _robot_baslangic != baslangic:
            _robot_istekleri.clear()
        _robot_adres = request.remote_addr
        _nabiz_sira += 1
        d["nabiz_sira"] = _nabiz_sira
        _son_durum = d
        _son_gorulme = simdi
        if not _gecmis or simdi - _gecmis[-1][0] >= 60.0:
            _gecmis.append((simdi, d["m"], d["e"], d["durum"]))
            while _gecmis and simdi - _gecmis[0][0] > GECMIS_SAAT * 3600:
                _gecmis.popleft()
        _robot_baslangic = baslangic
        while _teslimler and _teslimler[0][1] != baslangic:
            _, _, paket = _teslimler.popleft()
            _teslim_sonuclari[paket["id"]] = (simdi, "baglanti_degisti")
        if _teslimler and _teslimler[0][2]["id"] == onay and isinstance(uygulandi, bool):
            _, _, paket = _teslimler.popleft()
            eylem = paket.get("eylem") or {}
            if uygulandi and eylem.get("tur") == "melodi":     # robot şimdi çalmaya başlıyor
                _ses_sira, _calma_bitis = _nabiz_sira, simdi + MELODI_SN.get(eylem.get("ad"), 0.0)
            _teslim_sonuclari[onay] = (simdi, "uygulandi" if uygulandi else "reddedildi")
        _temizle_kilitli(simdi)
        teslim = _teslimler[0][2] if _teslimler else None
        komutlar = [s for _, s in list(_komutlar)[:NABIZ_KOMUT_MAX]]
        for _ in range(len(komutlar)):
            _komutlar.popleft()
        eylemler = [e for _, e in list(_eylemler)[:NABIZ_EYLEM_MAX]]
        for _ in range(len(eylemler)):
            _eylemler.popleft()
        # Telefon açık değilse ve bekleyen iş yoksa robot seyrek nabız atar: ağ görevi
        # bas-konuş kaydına daha az takılır, etkin nokta daha az yorulur.
        uygulama_aktif = ((_uygulama_son is not None and simdi - _uygulama_son < UYGULAMA_AKTIF_SN)
                          or bool(_teslimler) or bool(_komutlar) or bool(_eylemler))
        try:
            bos = not (ham.get("alarm_kurulu") or teslim or komutlar or eylemler or _aktif_robot_istekleri_kilitli(simdi))
            yuz = karakter.nabiz(d, baslangic, simdi, bos)
            if yuz:
                komutlar.append(yuz)
        except (OSError, ValueError):
            pass  # Profil arızası temel nabız ve teslimi engellemez.
    cevap = {"komutlar": komutlar, "eylemler": eylemler, "uygulama_aktif": uygulama_aktif}
    if teslim:
        cevap["teslim"] = teslim
    if d.get("kalici_alarm"):
        try:
            cevap["alarm"] = alarmlar.nabiz(int(dogru_saat.epoch()), *(
                _teslim_kimligi(ham.get(alan)) or "" for alan in ("alarm_kurulu", "alarm_caldi", "alarm_denendi")
            ))
        except (OSError, sqlite3.Error):
            # Disk geçici olarak ulaşılamıyorsa robot önceden kurulmuş yuvasını korur.
            pass
    yanit = jsonify(cevap)
    if robot_anahtari:
        yanit.headers["X-Robot-Imza"] = robot_kimlik.imzala(
            robot_anahtari, "N2", baslangic, imza_sira, yanit.get_data())
    return yanit


@bp.route("/uygulama/teslim/<kimlik>", methods=["GET"])
def uygulama_teslim(kimlik):
    if not _teslim_kimligi(kimlik):
        return _hata("teslim kimligi gecersiz")
    with _kilit:
        _temizle_kilitli(_simdi())
        sonuc = _teslim_sonuclari.get(kimlik)
        if sonuc:
            return jsonify({"durum": sonuc[1]})
        if any(paket["id"] == kimlik for _, _, paket in _teslimler):
            return jsonify({"durum": "bekliyor"})
    return _hata("teslim bulunamadi", 404)


# --------------------------------------------------------------------------
# Durum ve sohbet
# --------------------------------------------------------------------------
@bp.route("/uygulama/karakter", methods=["GET", "POST", "DELETE"])
def uygulama_karakter():
    try:
        if request.method == "GET":
            return jsonify(profil=karakter.oku())
        veri = None if request.method == "DELETE" else _istek_nesnesi()
        with _kilit:
            profil = karakter.ayarla(veri, surumu_denetle=True,
                                      silme_revizyonu=request.args.get("revizyon"))
            if _son_durum:
                _son_durum.pop("karakter", None)
        return jsonify(profil=profil)
    except karakter.ProfilDegisti:
        return _hata("Profil değişti veya silindi. Ekranı yeniden açın.", 409)
    except ValueError:
        return _hata("Profil geçersiz", 400)
    except OSError:
        return _hata("Profil dosyasına erişilemedi", 503)


@bp.route("/uygulama/durum", methods=["GET"])
def uygulama_durum():
    with _kilit:
        simdi = _simdi()
        robot = dict(_son_durum) if _son_durum else None
        istekler = _aktif_robot_istekleri_kilitli(simdi)
        gecen = round(simdi - _son_gorulme, 1) if robot else None
        cevrimici = robot is not None and _cevrimici_mi()
        if robot:
            robot["durum"] = _robot_durumu_kilitli(istekler)
        surum = _sohbet_surum
    return jsonify({
        "robot": (dict(robot, cevrimici=cevrimici, son_gorulme_sn=gecen) if robot else
                  {"cevrimici": False, "son_gorulme_sn": None}),
        "kopru": {
            "surum": ayarlar.SURUM,
            "openai": _kopru is not None and _kopru._client is not None,
            "gunluk_istek": _kopru.gunluk_sohbet_oku() if _kopru else 0,
            "gunluk_sinir": _kopru.gunluk_sinir() if _kopru else ayarlar.GUNLUK_SINIR,
        },
        "sohbet_surum": surum,
    })


def _sohbet_dosyalari():
    bugun = dogru_saat.simdi().date()
    return [Path(ayarlar.KAYIT_KLASORU) / f"sorular_{(bugun - timedelta(days=1)):%Y-%m-%d}.jsonl",
            Path(ayarlar.KAYIT_KLASORU) / f"sorular_{bugun:%Y-%m-%d}.jsonl"]


def _sohbet_kayitlari(yollar):
    for yol in yollar:
        try:
            with open(yol, "r", encoding="utf-8") as f:
                for satir in f:
                    satir = satir.strip()
                    if not satir:
                        continue
                    try:
                        k = json.loads(satir)
                    except ValueError:
                        continue
                    if not isinstance(k, dict) or not k.get("cevap"):
                        continue
                    yield k
        except OSError:
            continue


def sohbet_oku(limit=50):
    """Bugün ve dünden son turlar. İç kullanım ve oturum verileri dışarı çıkmaz."""
    satirlar = deque(maxlen=max(1, min(int(limit), 200)))
    for k in _sohbet_kayitlari(_sohbet_dosyalari()):
        satirlar.append({
            "zaman": str(k.get("zaman") or ""),
            "duyulan": str(k.get("duyulan") or ""),
            "cevap": str(k.get("cevap") or ""),
            "duygu": str(k.get("duygu") or "notr"),
            "jest": str(k.get("jest") or "yok"),
            "sureler": k.get("sureler") if isinstance(k.get("sureler"), dict) else {},
        })
    return list(satirlar)


@bp.route("/uygulama/sohbet", methods=["GET"])
def uygulama_sohbet():
    try:
        limit = int(request.args.get("limit", 50))
    except ValueError:
        limit = 50
    with _kilit:
        surum = _sohbet_surum
    return jsonify({"turlar": sohbet_oku(limit), "sohbet_surum": surum})


def _sohbet_dokun():
    """Her yazılmış sohbet turu mobil tarafta bir güncelleme bildirir."""
    global _sohbet_surum
    with _kilit:
        _sohbet_surum += 1


# --------------------------------------------------------------------------
# Soru / söyletme / komut
# --------------------------------------------------------------------------
@bp.route("/uygulama/sor", methods=["POST"])
def uygulama_sor():
    metin = metin_temizle(_istek_nesnesi().get("metin"))
    if not metin:
        return _hata("metin bos")
    if len(metin) > SORU_MAX:
        return _hata(f"Soru {SORU_MAX} karakteri geçemez.")
    if len(metin.encode("utf-8")) > 250:
        return _hata("Soru 250 baytı geçemez.")
    hata = _mesgul_kontrol()
    if hata:
        return hata
    # Seri satır, sonlandırıcı hariç 255 bayt; Türkçe harf ortasında kesme.
    satir = "/sor " + metin
    return _kuyruga_al("komut", satir)


@bp.route("/uygulama/duy", methods=["POST"])
def uygulama_duy():
    """Telefonun mikrofonu: 16 kHz, 16 bit, tek kanal ham ses -> {"metin": ...}. Konuşma yoksa metin boştur.

    Robota bir şey göndermez. Telefon metni kendi denetiminden geçirip /uygulama/sor ile sorar."""
    if not request.content_length:
        return _hata("Ses gelmedi.")
    if request.content_length > ayarlar.MAX_ASK_BYTES:
        return _hata("Kayıt en fazla 6 saniye olabilir.", 413)
    pcm = request.get_data(cache=False)
    pcm = pcm[: len(pcm) // 2 * 2]
    if len(pcm) < SES_EN_AZ_BAYT:
        return _hata("Kayıt çok kısa.")
    hata = _mesgul_kontrol()        # robot soruyu zaten alamayacaksa kota harcama
    if hata:
        return hata
    kota = _kopru._on_kontrol()
    if kota:
        # 503 telefonda "robot çevrimdışı" demektir; burada eksik olan robot değil, köprünün OpenAI'si ya da kotası.
        return _hata("Günlük soru sınırı doldu.", 429) if kota[1] == 429 \
            else _hata("Köprü şu an sesi yazıya çeviremiyor.", 502)
    t0 = time.monotonic()
    try:
        duyulan, _ = _kopru.stt_cagri(_kopru._client, pcm)
    except Exception as ex:  # noqa: BLE001
        _kopru.log(f"  [HATA] /uygulama/duy: {type(ex).__name__}: {_kopru.guvenli_metin(ex)}")
        return _hata("Ses yazıya çevrilemedi. Tekrar dene.", 502)
    _kopru.log(f"  [TELEFON] {len(pcm) / 32000:.1f} sn ses yaziya cevrildi ({time.monotonic() - t0:.1f} sn)")
    return jsonify({"metin": "" if _kopru._bos_duyulan(duyulan) else metin_temizle(duyulan)})


@bp.route("/uygulama/soyle", methods=["POST"])
def uygulama_soyle():
    metin = metin_temizle(_istek_nesnesi().get("metin"))
    if not metin:
        return _hata("metin bos")
    if len(metin) > SOYLE_MAX:
        return _hata(f"Cümle {SOYLE_MAX} karakteri geçemez.")
    if len(metin.encode("utf-8")) > 248:
        return _hata("Cümle 248 baytı geçemez.")
    hata = _mesgul_kontrol()
    if hata:
        return hata
    return _kuyruga_al("komut", "/soyle " + metin)


def _komut_cevir(ad, veri):
    """İzin listesi: (satır, eylem, hata). Yalnız biri dolu döner."""
    if ad == "ses":
        n = _sayi(veri.get("deger"), 0, 100)
        return (f"/ses {n}", None, None) if n is not None else (None, None, "ses 0-100 olmali")
    if ad in ("sohbet", "hmm", "yazi", "hareket", "alkis", "canli", "gece"):
        b = _bool(veri.get("deger"))
        return (f"/{ad} {'ac' if b else 'kapa'}", None, None) if b is not None else (None, None, "deger true/false olmali")
    if ad == "uyku":
        n = _sayi(veri.get("deger"), 10, 3600)
        return (f"/uyku {n}", None, None) if n is not None else (None, None, "uyku 10-3600 sn olmali")
    if ad == "yuz":
        yuz = str(veri.get("deger") or "").strip().lower()
        return (f"/yuz {yuz}", None, None) if yuz in _YUZLER else (None, None, "bilinmeyen yuz")
    if ad == "unut":
        return "/unut", None, None
    if ad == "baglan":
        return "/baglan", None, None
    if ad == "nefes":
        return "/nefes", None, None
    if ad == "demo":
        return "/demo", None, None
    if ad == "cevrimdisi":
        b = _bool(veri.get("deger"))
        return ("/cevrimdisi" if b else "/cevrimici", None, None) if b is not None else (None, None, "deger true/false olmali")
    if ad == "bulanik":
        s = _sayi(veri.get("s"), 0, 10)
        h = _olcum(veri.get("h"), 0.0, 2.0)
        i = _olcum(veri.get("i"), 0, 120)
        if s is None or h is None or i is None:
            return None, None, "bulanik icin S(0-10), H(0-2), I(0-120) gerekli"
        return f"/bulanik {s} {h} {int(i) if i == int(i) else i}", None, None
    if ad == "sayac_iptal":
        hedef = str(veri.get("deger") or "hepsi").strip().lower()
        if hedef not in _IPTAL_HEDEFLERI:
            return None, None, "hedef gecersiz"
        return None, {"tur": "iptal", "hedef": hedef}, None
    return None, None, "bilinmeyen komut"


@bp.route("/uygulama/komut", methods=["POST"])
def uygulama_komut():
    veri = _istek_nesnesi()
    ad = str(veri.get("ad") or "").strip().lower()
    if ad == "gece":
        with _kilit:
            if "gece" not in (_son_durum or {}):
                return _hata("robot gece ayarini bildirmiyor", 409)
    satir, eylem, hata = _komut_cevir(ad, veri)
    if hata:
        return _hata(hata)
    with _kilit:
        return (_kuyruga_al("eylem", eylem, nabiz_sira=_nabiz_sira) if eylem is not None
                else _kuyruga_al("komut", satir, nabiz_sira=_nabiz_sira))


# --------------------------------------------------------------------------
# Sayaç / oyun (mevcut asistan araçlarının doğrulaması kullanılır)
# --------------------------------------------------------------------------
@bp.route("/uygulama/sayac", methods=["POST"])
def uygulama_sayac():
    veri = _istek_nesnesi()
    tur = str(veri.get("tur") or "").strip().lower()
    if tur not in ("zamanlayici", "hatirlatma", "pomodoro"):
        return _hata("tur gecersiz")
    if not _cevrimici_mi():
        return _hata("robot cevrimdisi", 503)
    with _kilit:
        sayaclar = (_son_durum or {}).get("sayaclar") or []
    if tur == "zamanlayici":
        arg = {"dakika": veri.get("dakika"), "etiket": metin_temizle(veri.get("etiket"), 80)}
        sonuc, eylemler = A._zamanlayici_kur(arg, {"sayaclar": sayaclar})
    elif tur == "hatirlatma":
        arg = {"dakika": veri.get("dakika"), "mesaj": metin_temizle(veri.get("mesaj"), 170)}
        sonuc, eylemler = A._hatirlatici_kur(arg, {"sayaclar": sayaclar})
    else:
        arg = {"calisma_dk": veri.get("calisma_dk"), "mola_dk": veri.get("mola_dk"),
               "tur_sayisi": veri.get("tur_sayisi")}
        sonuc, eylemler = A._pomodoro_baslat(arg, {"sayaclar": sayaclar})
    if "hata" in sonuc:
        return _hata(sonuc["hata"])
    return _kuyruga_al("eylem", eylemler[0], eylem=eylemler[0])


@bp.route("/uygulama/oyun", methods=["POST"])
def uygulama_oyun():
    veri = _istek_nesnesi()
    tur = str(veri.get("tur") or "").strip().lower()
    if not _cevrimici_mi():
        return _hata("robot cevrimdisi", 503)
    if _robot_durumu_simdi() == "LISTENING":
        # Oyun animasyonu dinlemeyi keser; konuşurken/düşünürken ise ekranda gösterilir.
        return _hata("robot mesgul", 409)
    if tur == "zar":
        sonuc, eylemler = A._zar_at({"adet": veri.get("adet", 1)}, {})
    elif tur == "yazitura":
        sonuc, eylemler = A._yazi_tura({}, {})
    elif tur == "tkm":
        sonuc, eylemler = A._tas_kagit_makas({"oyuncu": veri.get("oyuncu")}, {})
    else:
        return _hata("tur gecersiz")
    if "hata" in sonuc:
        return _hata(sonuc["hata"])
    return _kuyruga_al("eylem", eylemler[0], sonuc=sonuc)


@bp.route("/uygulama/melodi", methods=["POST"])
def uygulama_melodi():
    if hata := _mesgul_kontrol():
        return hata
    with _kilit:
        if not (_son_durum or {}).get("uzak_melodi"):
            return _hata("robot dogrudan melodi desteklemiyor", 409)
    sonuc, eylemler = A._sarki_soyle({"ad": _istek_nesnesi().get("ad")}, {})
    if "hata" in sonuc:
        return _hata(sonuc["hata"])
    return _kuyruga_al("eylem", eylemler[0])


@bp.route("/uygulama/alarmlar", methods=["GET", "POST"])
def uygulama_alarmlar():
    try:
        if request.method == "GET":
            return jsonify({"alarmlar": alarmlar.liste()})
        with _kilit:
            if not (_son_durum or {}).get("kalici_alarm"):
                return _hata("robot kalici alarm desteklemiyor veya henuz gorulmedi", 409)
        veri = _istek_nesnesi()
        alarm = alarmlar.kur(veri.get("saat"), veri.get("yarin"), veri.get("her_gun", False),
                             mesaj=veri.get("mesaj"))
        return jsonify({"alarm": alarm}), 201
    except ValueError as ex:
        return _hata(str(ex))
    except (OSError, sqlite3.Error):
        return _hata("alarm deposu kullanilamiyor", 503)


@bp.route("/uygulama/alarmlar/<int:kimlik>", methods=["DELETE"])
def uygulama_alarm_iptal(kimlik):
    try:
        if kimlik > 0xffffffff:
            return _hata("alarm bulunamadi", 404)
        alarm = alarmlar.iptal(kimlik)
        return jsonify({"alarm": alarm}) if alarm else _hata("alarm bulunamadi", 404)
    except (OSError, sqlite3.Error):
        return _hata("alarm deposu kullanilamiyor", 503)


# --------------------------------------------------------------------------
# Yapılacaklar (asistan_araclari ile aynı dosya, aynı kilit)
# --------------------------------------------------------------------------
def _liste_korumali(uc):
    """Dosya okunamıyor ya da yazılamıyorsa telefon HTML 500 yerine nedeni görsün."""
    @functools.wraps(uc)
    def sarili(*a, **k):
        try:
            return uc(*a, **k)
        except OSError:
            return _hata("Yapılacaklar dosyasına erişilemedi. Biraz sonra yeniden dene.", 502)
    return sarili


@bp.route("/uygulama/yapilacaklar", methods=["GET"])
@_liste_korumali
def yapilacaklar_liste():
    with A._yapilacak_kilit:
        maddeler = A._yapilacak_oku()
        return jsonify(maddeler=[dict(m, no=i) for i, m in enumerate(maddeler, 1)], sayi=len(maddeler))


@bp.route("/uygulama/yapilacaklar", methods=["POST"])
@_liste_korumali
def yapilacaklar_ekle():
    metin = metin_temizle(_istek_nesnesi().get("metin"), 200)
    if not metin:
        return _hata("metin bos")
    sonuc, _ = A._yapilacak_ekle({"madde": metin}, {})
    if "hata" in sonuc:
        return _hata(sonuc["hata"])
    return jsonify({"ok": True, "sayi": sonuc.get("sayi")})


@bp.route("/uygulama/yapilacaklar", methods=["DELETE"])
@_liste_korumali
def yapilacaklar_sil():
    if "id" in request.args:
        kalan = A.kimlikle_tamamla(request.args["id"])
        return jsonify(ok=True, kalan=kalan) if kalan is not None else _hata("Madde bulunamadı", 404)
    try:
        no = int(request.args.get("no", ""))
    except ValueError:
        return _hata("no gecersiz")
    sonuc, _ = A._yapilacak_tamamla({"madde": str(no)}, {})
    if "hata" in sonuc:
        return _hata(sonuc["hata"], 404)
    return jsonify({"ok": True, "kalan": sonuc.get("kalan")})


# --------------------------------------------------------------------------
# İstatistik
# --------------------------------------------------------------------------
@bp.route("/uygulama/istatistik", methods=["GET"])
def uygulama_istatistik():
    duygular = {}
    ilk_ses, toplam = [], []
    bugun = dogru_saat.simdi().strftime("%Y-%m-%d")
    tokenler = dict.fromkeys(("girdi", "onbellek", "cikti", "cagri"), 0)
    fiyat_usd = 0.0
    fiyatlanan = olculen = tur_sayisi = 0
    for t in _sohbet_kayitlari(_sohbet_dosyalari()[-1:]):
        if not str(t.get("zaman") or "").startswith(bugun):
            continue
        tur_sayisi += 1
        d = t.get("duygu")
        d = d if d in ("mutlu", "uzgun", "saskin") else "notr"
        duygular[d] = duygular.get(d, 0) + 1
        s = t.get("sureler")
        if isinstance(s, dict):
            for alan, liste in (("ilk_ses", ilk_ses), ("toplam", toplam)):
                deger = s.get(alan)
                if type(deger) in (int, float) and math.isfinite(deger) and deger >= 0:
                    liste.append(deger)
        tok = t.get("tokenler")
        if not isinstance(tok, dict) or any(type(tok.get(k)) is not int or tok[k] < 0 for k in tokenler):
            continue
        olculen += 1
        for alan in tokenler:
            tokenler[alan] += tok[alan]
        modeller = t.get("modeller")
        model = modeller.get("llm") if isinstance(modeller, dict) else None
        fiyatlar = ayarlar.LLM_FIYATLARI.get(model) if isinstance(model, str) else None
        if fiyatlar:
            giris, onbellek, cikis = fiyatlar
            onb = min(tok["girdi"], tok["onbellek"])
            fiyat_usd += ((tok["girdi"] - onb) * giris + onb * onbellek + tok["cikti"] * cikis) / 1_000_000
            fiyatlanan += 1
    ilk_ses.sort()
    with _kilit:
        simdi = _simdi()
        gecmis = [{"sn": round(simdi - an), "m": m, "e": e, "durum": durum}
                  for an, m, e, durum in _gecmis if simdi - an <= GECMIS_SAAT * 3600]
    return jsonify({
        "bugun_soru": tur_sayisi,
        "gunluk_sinir": _kopru.gunluk_sinir() if _kopru else ayarlar.GUNLUK_SINIR,
        "ortalama_ilk_ses_sn": round(sum(ilk_ses) / len(ilk_ses), 2) if ilk_ses else None,
        "medyan_ilk_ses_sn": round(median(ilk_ses), 2) if ilk_ses else None,
        "p90_ilk_ses_sn": round(ilk_ses[math.ceil(len(ilk_ses) * 0.9) - 1], 2) if ilk_ses else None,
        "ilk_ses_ornek": len(ilk_ses),
        "llm_kullanimi": dict(tokenler, olculen_tur=olculen, fiyatlanan_tur=fiyatlanan,
                              tahmini_usd=round(fiyat_usd, 6) if fiyatlanan else None),
        "ortalama_toplam_sn": round(sum(toplam) / len(toplam), 2) if toplam else None,
        "duygular": duygular,
        "ruh_gecmisi": gecmis,
    })


# --------------------------------------------------------------------------
# Eşleştirme (yalnız 127.0.0.1)
# --------------------------------------------------------------------------
def _istenen_adres():
    """Elle verilen ?adres=; geçerli bir IPv4 değilse None. Dönen metin sayfaya ve QR'a yazılır."""
    try:
        return str(ipaddress.IPv4Address(request.args.get("adres", "").strip()))
    except ValueError:
        return None


def _eslestirme_adresi():
    istenen = _istenen_adres()
    if istenen:
        return f"{istenen}:{ayarlar.PORT}"
    if _kopru is not None:
        try:
            ipler, varsayilan = _kopru.yerel_ipler()
            # Telefon bu etkin noktaya bağlıyken internet çıkış adresi farklı olabilir.
            if "192.168.137.1" in ipler:
                return f"192.168.137.1:{ayarlar.PORT}"
            if varsayilan:
                return f"{varsayilan}:{ayarlar.PORT}"
            if ipler:
                return f"{ipler[0]}:{ayarlar.PORT}"
        except Exception:
            pass
    return f"127.0.0.1:{ayarlar.PORT}"


_TAILSCALE_AG = ipaddress.ip_network("100.64.0.0/10")


def _tailscale_ip():
    """Bu laptopun Tailscale IPv4 adresi (100.64.0.0/10); Tailscale kapalı ya da kurulu değilse None.
    Önce arayüz adreslerine, bulunamazsa tailscale komutuna bakar."""
    if _kopru is not None:
        try:
            ipler, _ = _kopru.yerel_ipler()
            for ip in ipler:
                try:
                    if ipaddress.ip_address(ip) in _TAILSCALE_AG:
                        return ip
                except ValueError:
                    continue
        except Exception:
            pass
    import shutil
    import subprocess
    komut = shutil.which("tailscale")
    if not komut:
        return None
    try:
        ek = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {}
        sonuc = subprocess.run([komut, "ip", "-4"], capture_output=True, text=True, timeout=3, **ek)
        for satir in sonuc.stdout.split():
            if ipaddress.ip_address(satir.strip()) in _TAILSCALE_AG:
                return satir.strip()
    except Exception:
        pass
    return None


def _eslestirme_secenekleri():
    """[(başlık, açıklama, adres)]. Elle ?adres= verilirse yalnız o; Tailscale açıksa önce o."""
    yerel = _eslestirme_adresi()
    if _istenen_adres():
        return [("Seçilen adres", "Elle seçilen köprü adresi.", yerel)]
    secenekler = []
    ts = _tailscale_ip()
    if ts:
        secenekler.append(("Her yerden (Tailscale)",
                           "Telefonda Tailscale açıkken mobil veride ya da başka bir Wi-Fi'da da çalışır. "
                           "Önerilen budur.", f"{ts}:{ayarlar.PORT}"))
    if yerel.startswith("192.168.137.1:"):
        secenekler.append(("Aynı ağ (etkin nokta)",
                           "Telefon laptopun Mobil Etkin Noktasına bağlıyken çalışır.", yerel))
    else:                                         # laptop telefonun hotspot'unda: ek uygulama gerekmez, önce bu
        secenekler.insert(0, ("Aynı ağ (telefonun hotspot'u)",
                              "Laptop bu telefonun hotspot'una bağlıyken çalışır.", yerel))
    return secenekler


def _qr_svg(metin):
    import qrcode
    import qrcode.image.svg
    img = qrcode.make(metin, image_factory=qrcode.image.svg.SvgPathImage,
                      box_size=12, border=2)
    buf = io.BytesIO()
    img.save(buf)
    return buf.getvalue().decode("utf-8")


_ESLESIR_HTML = """<!doctype html>
<html lang="tr"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Pıtırcık — Telefon eşleştirme</title>
<style>
body{{background:#0B0B0F;color:#F5F5F7;font-family:system-ui,sans-serif;display:flex;justify-content:center;padding:24px}}
.kart{{max-width:420px;background:#16161D;border:1px solid #26262F;border-radius:20px;padding:28px;text-align:center}}
h1{{color:#FFC94D;font-size:24px}} p{{color:#A1A1AA;line-height:1.5}}
.qr{{background:#fff;border-radius:16px;padding:12px;display:inline-block;margin:12px 0}}
code{{background:#26262F;padding:2px 6px;border-radius:6px;font-size:13px}}
.uyari{{font-size:12px;color:#71717A;margin-top:16px}}
h2{{font-size:18px;margin:22px 0 4px}} .secenek+.secenek{{border-top:1px solid #26262F;margin-top:18px}}
</style></head><body><div class="kart">
<h1>Pıtırcık'ı eşleştir</h1>
<p>Uygulamada <b>QR ile eşleştir</b>'i açıp aşağıdaki kodlardan birini okut.</p>
{bloklar}
{ipucu}
<p class="uyari">Bu sayfa yalnızca bu bilgisayardan açılabilir. Anahtarı kimseyle paylaşma.</p>
</div></body></html>"""

_ESLESIR_BLOK = """<div class="secenek"><h2>{baslik}</h2><p>{aciklama}</p>
<div class="qr">{qr}</div>
<p>Kod çalışmazsa uygulamada elle gir:<br>Adres: <code>{adres}</code></p></div>"""

_ESLESIR_TAILSCALE_IPUCU = ("<p class=\"uyari\">Telefonu aynı ağda olmadan bağlamak için laptopa ve telefona "
                            "Tailscale kurup aynı hesapla giriş yap, sonra bu sayfayı yenile "
                            "(ayrıntı: belgeler/README_TAKIM.md).</p>")


@bp.route("/uygulama/eslestir", methods=["GET"])
def uygulama_eslestir():
    if not _yerel_mi():
        return _hata("yalniz yerel erisim", 403)
    anahtar = anahtar_al()
    secenekler = _eslestirme_secenekleri()
    bloklar = []
    for baslik, aciklama, adres in secenekler:
        icerik = f"pitircik://eslestir?adres={quote(adres, safe='')}&anahtar={quote(anahtar, safe='')}"
        try:
            qr = _qr_svg(icerik)
        except Exception:
            qr = "<p>QR üretilemedi; adresi elle gir.</p>"
        bloklar.append(_ESLESIR_BLOK.format(baslik=baslik, aciklama=aciklama, qr=qr, adres=escape(adres)))
    tailscale_var = any(b.startswith("Her yerden") for b, _, _ in secenekler)
    elle_secildi = len(secenekler) == 1 and secenekler[0][0] == "Seçilen adres"
    ipucu = "" if (tailscale_var or elle_secildi) else _ESLESIR_TAILSCALE_IPUCU
    html = _ESLESIR_HTML.format(bloklar="\n".join(bloklar), ipucu=ipucu)
    resp = Response(html, mimetype="text/html; charset=utf-8")
    resp.headers["Cache-Control"] = "no-store"
    resp.headers["X-Robots-Tag"] = "noindex"
    return resp


@bp.route("/uygulama/anahtar_yenile", methods=["POST"])
def uygulama_anahtar_yenile():
    if not _yerel_mi():
        return _hata("yalniz yerel erisim", 403)
    yeni = secrets.token_urlsafe(24)
    try:
        _anahtar_yaz(yeni)
    except OSError:
        return _hata("anahtar yazilamadi", 500)
    return jsonify({"ok": True})
