# -*- coding: utf-8 -*-
"""
Pıtırcık asistan araçları.

Model (OpenAI function calling) çağırır; köprü laptopta çalıştırır.
Sayaç / Pomodoro / hatırlatma robotta çalışır: buradan yalnızca "eylem" döner.
Hata asla fırlatılmaz; sonuç {"hata": "..."} olur.
"""
import ast
import json
import math
import os
import re
import secrets
import tempfile
import threading
import time
import unicodedata
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

import ayarlar
import alarmlar
import dogru_saat

_GEO_URL = "https://geocoding-api.open-meteo.com/v1/search"
_TAHMIN_URL = "https://api.open-meteo.com/v1/forecast"
_HAVA_GUNCEL = "temperature_2m,weather_code,wind_speed_10m,relative_humidity_2m"
_HAVA_GUNLUK = "temperature_2m_max,temperature_2m_min,precipitation_probability_max,weather_code"

_WIKI_ARA_URL = "https://{dil}.wikipedia.org/w/api.php"
_WIKI_OZET_URL = "https://{dil}.wikipedia.org/api/rest_v1/page/summary/{baslik}"
_HABER_URL = "https://news.google.com/rss/search"
_ARAMA_UA = "Pitircik-masa-robotu/1.0 (ogrenci ders projesi)"
_HTTP_TAVAN = 600_000          # tek yanıtta en fazla bayt (RSS/JSON)

_hava_onbellek = {}
_hava_kilit = threading.Lock()
_arama_onbellek = {}
_arama_kilit = threading.Lock()
_yapilacak_kilit = threading.Lock()

# WMO hava kodu -> kısa Türkçe
_WMO = {
    0: "açık", 1: "çoğunlukla açık", 2: "parçalı bulutlu", 3: "kapalı",
    45: "sisli", 48: "kırağılı sis",
    51: "hafif çisenti", 53: "çisenti", 55: "yoğun çisenti",
    56: "hafif donan çisenti", 57: "yoğun donan çisenti",
    61: "hafif yağmur", 63: "yağmur", 65: "şiddetli yağmur",
    66: "hafif donan yağmur", 67: "şiddetli donan yağmur",
    71: "hafif kar", 73: "kar", 75: "yoğun kar", 77: "kar taneleri",
    80: "hafif sağanak", 81: "sağanak", 82: "şiddetli sağanak",
    85: "hafif kar sağanağı", 86: "yoğun kar sağanağı",
    95: "gök gürültülü sağanak", 96: "dolu ile fırtına", 99: "şiddetli dolu ile fırtına",
}

# Her anahtar 3 kısa cümle. Eylem kurulurken secrets.choice ile biri seçilir (firmware dizgi bekler).
POMODORO_METINLERI = {
    "mola": (
        "Çalışma bitti, biraz mola ver.",
        "Tur bitti, kısa bir mola iyi gelir.",
        "Aferin, şimdi biraz nefeslen.",
    ),
    "calisma": (
        "Mola bitti, hadi devam edelim.",
        "Mola doldu, kaldığın yerden devam.",
        "Hazırsan yeni tura geçelim.",
    ),
    "bitti": (
        "Turlar bitti, aferin, dinlenmeyi hak ettin.",
        "Pomodoro bitti, çok iyi çalıştın.",
        "Hepsi tamam, şimdi rahatça dinlen.",
    ),
}

_ZAMAN_KALIP = (
    "{ad} için kurduğun süre doldu!",
    "{ad} hazır, süre doldu!",
    "Ding dong, {ad} süren bitti!",
)
_ZAMAN_BOS = (
    "Ding dong, süre doldu!",
    "Süre doldu, bak bakalım!",
    "Zaman doldu, hazır mısın?",
)
_WIKI_OZET_TAVAN = 600
_MADDE_BENZERLIK = 0.8

_HESAP_FN = {"sqrt", "sin", "cos", "tan", "log", "ln", "abs", "round"}
_HESAP_AD = {"pi", "e"}
_US_TAVAN = 1000
_SONUC_TAVAN = 10 ** 12
_X_RE = re.compile(r"(?i)(?<![A-Za-z])x(?![A-Za-z])")
_VIRGUL_RE = re.compile(r"(\d),(\d)")
_YUVARLA_RE = re.compile(r"(?i)\bround\(((?:[^()]|\([^()]*\))*),\s*(\d{1,2})\s*\)")

# kategori -> kod -> SI çarpanı (sıcaklık ayrı)
_CARPAN = {
    "uzunluk": {"mm": 0.001, "cm": 0.01, "m": 1.0, "km": 1000.0, "inc": 0.0254,
                "ft": 0.3048, "yd": 0.9144, "mil": 1609.344, "deniz_mili": 1852.0},
    "kutle": {"g": 1.0, "kg": 1000.0, "ton": 1_000_000.0, "lb": 453.59237, "oz": 28.349523125},
    "hacim": {"ml": 1.0, "l": 1000.0, "gal": 3785.411784, "bardak": 200.0},
    "hiz": {"ms": 1.0, "kmsa": 1000.0 / 3600.0, "mph": 1609.344 / 3600.0, "knot": 1852.0 / 3600.0},
    "sure": {"sn": 1.0, "dk": 60.0, "saat": 3600.0, "gun": 86400.0, "hafta": 604800.0},
    "veri": {"b": 1.0, "kb": 1024.0, "mb": 1024.0 ** 2, "gb": 1024.0 ** 3, "tb": 1024.0 ** 4},
}


def _sema(ad, aciklama, ozellikler):
    """Strict OpenAI function şeması. Bütün alanlar required (yoksa null)."""
    return {
        "type": "function",
        "function": {
            "name": ad,
            "description": aciklama,
            "strict": True,
            "parameters": {
                "type": "object",
                "properties": ozellikler,
                "required": list(ozellikler),
                "additionalProperties": False,
            },
        },
    }


def _yazi(aciklama):
    return {"type": "string", "description": aciklama}


def _yazi_veya_yok(aciklama):
    return {"type": ["string", "null"], "description": aciklama}


def _sayi(aciklama):
    return {"type": "number", "description": aciklama}


def _sayi_veya_yok(aciklama):
    return {"type": ["number", "null"], "description": aciklama}


def _tam_veya_yok(aciklama):
    return {"type": ["integer", "null"], "description": aciklama}


ARAC_SEMALARI = [
    _sema("hava_durumu",
          "Bir şehrin şu anki havasını, bugünün ve yarının özetini getirir. Şehir söylenmezse varsayılan şehir kullanılır.",
          {"sehir": _yazi_veya_yok("Şehir adı. Bilinmiyorsa null.")}),
    _sema("zamanlayici_kur",
          "Yalnızca açık kurma isteğinde yeni sayaç açar. Kalan süre için robot durumunu kullan.",
          {"dakika": _sayi("Süre, dakika. 0'dan büyük, üst sınır ayardaki en uzun süre."),
           "etiket": _yazi("Ne için kurulduğu (çay, ders gibi). Kısa, Türkçe harflerle (ç, ğ, ı, ö, ş, ü) yaz.")}),
    _sema("pomodoro_baslat",
          "Yalnızca kullanıcı Pomodoro ya da çalışma turu başlatmanı açıkça isterse çağır. Kararsız ya da yorgun "
          "kullanıcıya kendiliğinden başlatma, önce sor. Kalan süre için robot durumunu kullan.",
          {"calisma_dk": _sayi_veya_yok("Çalışma dakikası. Null ise varsayılan."),
           "mola_dk": _sayi_veya_yok("Mola dakikası. Null ise varsayılan."),
           "tur_sayisi": _tam_veya_yok("Tur sayısı (1-12). Null ise varsayılan.")}),
    _sema("hatirlatici_kur",
          "Yalnızca açık istekle belirtilen dakika sonra sesli hatırlatma kurar.",
          {"dakika": _sayi("Kaç dakika sonra hatırlatılacak."),
           "mesaj": _yazi("Robotun sesli söyleyeceği kısa, doğal Türkçe ifade; Türkçe harflerle yaz (ör. 'su içme zamanı', 'annemi arama vakti').")}),
    _sema("sayac_iptal",
          "Robottaki sayaçları iptal eder.",
          {"hedef": {"type": "string", "enum": ["hepsi", "pomodoro", "zamanlayici", "hatirlatma"],
                     "description": "İptal edilecek tür. hepsi = tamamı."}}),
    _sema("sayac_ekrani",
          "Çalışan sayacın kalan süresini robotun OLED ekranında açar veya gizler. Kullanıcı ekranı isterse çağır.",
          {"mod": {"type": "string", "enum": ["sureli", "tam_ekran", "gizle"],
                   "description": "sureli: belirtilen süre göster. tam_ekran: kullanıcı gizleyene veya sayaçlar bitene kadar göster. gizle: ekranı kapat, sayacı çalışır bırak."},
           "sure_sn": _tam_veya_yok("sureli için gösterim süresi saniye cinsinden, belirtilmezse null (10 saniye). Diğer modlarda null.")}),
    _sema("yapilacak_ekle", "Yapılacaklar listesine madde ekler. Liste laptopta durur.",
          {"madde": _yazi("Eklenecek madde.")}),
    _sema("yapilacaklari_listele", "Yapılacaklar listesini numaralı döner.", {}),
    _sema("yapilacak_tamamla",
          "Listeden madde düşer. madde, sıra numarası ('2') ya da metnin bir parçası olabilir.",
          {"madde": _yazi("Numara veya metin.")}),
    _sema("yapilacaklari_temizle", "Yapılacaklar listesini tamamen boşaltır.", {}),
    _sema("vikipedi_ara",
          "Vikipedi'de arar ve en uygun maddenin kısa özetini getirir. Kişi, yer, kurum, kavram, tarih, bilim gibi "
          "ansiklopedik sorularda ve bilgisinden emin olmadığın konularda kullan. Önce Türkçe, bulamazsa İngilizce arar.",
          {"sorgu": _yazi("Aranacak konu; kısa ve öz (ör. 'Nikola Tesla', 'Bartın Üniversitesi', 'PWM').")}),
    _sema("haber_ara",
          "Güncel haberlerde arar (Google Haberler, Türkçe). Son olaylar, maç sonuçları, yeni çıkan ürünler, "
          "seçimler, yaşayan kişilerin son durumu gibi bilgin eski olabilecek konularda kullan. "
          "Her haber için başlık, kaynak ve tarih döner.",
          {"sorgu": _yazi("Kısa anahtar kelimeler (ör. 'Galatasaray maç sonucu', 'iPhone yeni model').")}),
    _sema("hesapla",
          "Güvenli hesap makinesi. + - * / // % **, parantez, sqrt, sin, cos, tan (derece), log, ln, abs, round, pi, e.",
          {"ifade": _yazi("Matematik ifadesi. Ondalık virgül ve x çarpım kabul edilir.")}),
    _sema("birim_cevir",
          "Uzunluk, kütle, sıcaklık, hacim, hız, süre ve veri birimi çevirir. Türkçe veya İngilizce birim adı olur.",
          {"deger": _sayi("Çevrilecek sayı."),
           "kaynak": _yazi("Kaynak birim (cm, inç, kg, F, km/sa...)."),
           "hedef": _yazi("Hedef birim.")}),
    _sema("zar_at",
          "1 ile 3 zar atar (gerçek rastgele). Sonucu kendi cümlenle söyle; sayıları uydurma.",
          {"adet": _tam_veya_yok("Zar adedi, 1-3. Null ise 1 zar.")}),
    _sema("yazi_tura",
          "Yazı tura atar (gerçek rastgele). Sonuç yazi ya da tura. Sonucu kendi cümlenle söyle.",
          {}),
    _sema("tas_kagit_makas",
          "Taş kağıt makas. Robot seçimini rastgele yapar. Sonuç kazandin, kaybettin ya da berabere. "
          "Sonucu kendi cümlenle söyle.",
          {"oyuncu": {"type": "string", "enum": ["tas", "kagit", "makas"],
                      "description": "Kullanıcının seçimi."}}),
    _sema("tarih_hesapla",
          "Tarih hesaplar: iki tarih arası gün (ör. sınava kaç gün kaldı), bir tarihe gün ekleme, bir tarihin "
          "haftanın hangi günü olduğu. Bugünün tarihi talimatta; göreli tarihleri (yarın, gelecek cuma, 15 Ocak) "
          "YYYY-MM-DD'ye sen çevir.",
          {"islem": {"type": "string", "enum": ["fark", "ekle", "gun"],
                     "description": "Yapılacak tarih işlemi."},
           "tarih1": _yazi_veya_yok("Başlangıç ya da incelenecek tarih (YYYY-MM-DD). Null ise bugün."),
           "tarih2": _yazi_veya_yok("Fark işleminde bitiş tarihi (YYYY-MM-DD)."),
           "gun": _tam_veya_yok("Eklenecek ya da çıkarılacak gün sayısı; ekle işleminde zorunlu.")}),
    _sema("doviz_kuru",
          "İki para birimi arasındaki günlük referans kurunu getirir ve miktarı çevirir. Kaynak kod ya da Türkçe "
          "para birimi adı olabilir; hedef verilmezse TRY kullanılır.",
          {"kaynak": _yazi("Para birimi kodu ya da Türkçe adı (dolar, avro, USD gibi)."),
           "hedef": _yazi_veya_yok("Hedef para birimi. Null ise TRY."),
           "miktar": _sayi_veya_yok("Çevrilecek miktar. Null ise 1.")}),
    _sema("dunya_saati",
          "Başka bir şehrin yerel saatini, tarihini, saat dilimini ve laptopa göre saat farkını getirir.",
          {"sehir": _yazi("Saati öğrenilecek şehir.")}),
    _sema("gunun_ozeti",
          "Günün kısa özeti: tarih, varsayılan şehrin havası, yapılacaklar ve robottaki sayaçlar. 'Bugün neler var', "
          "'günüm nasıl', 'sabah özeti' gibi isteklerde kullan.",
          {}),
    _sema("alarm_kur",
          "Belirli bir SAATTE çalacak alarm kurar ('yarın sabah 8'de uyandır', 'saat 15:30'da haber ver'). "
          "'X dakika sonra' istekleri için hatirlatici_kur kullan. Her gün istendiyse her_gun true. "
          "Alarmın kalıcı olup olmadığını araç sonucundan söyle.",
          {"saat": _yazi("24 saat biçiminde HH:MM (ör. '08:00', '15:30')."),
           "yarin": {"type": ["boolean", "null"],
                     "description": "Kullanıcı açıkça 'yarın' dediyse true; null ise saatin bir sonraki gelişi."},
           "mesaj": _yazi_veya_yok("Zil susunca söylenecek kısa mesaj (ör. 'İlacını içme vakti.'); "
                                   "kullanıcı özel bir şey söylemediyse null."),
           "her_gun": {"type": ["boolean", "null"], "description": "Yalnız her gün açıkça istendiyse true."}}),
    _sema("sarki_soyle",
          "Robotun hoparlöründen kısa bir melodi çalar, robot gözleriyle dans eder. Kullanıcı şarkı, melodi, müzik ya "
          "da dans isterse çağır. Sözleri sen okuma; tek kısa giriş cümlesi kur, melodiyi robot çalar.",
          {"ad": {"type": ["string", "null"], "enum": ["dogum_gunu", "kucuk_yildiz", "ninni", "neseli", None],
                  "description": "dogum_gunu: doğum günü şarkısı; kucuk_yildiz: Parla parla küçük yıldız; "
                                 "ninni: Brahms ninnisi; neseli: Pıtırcık'ın neşeli şarkısı. Null ise neseli."}}),
]

_ARAC_ADLARI = {s["function"]["name"] for s in ARAC_SEMALARI}


# --------------------------------------------------------------------------
# Ortak
# --------------------------------------------------------------------------
def _hata(metin):
    return {"hata": metin}, []


def _sayaclar(baglam):
    if isinstance(baglam, dict):
        ham = baglam.get("sayaclar") or []
    elif isinstance(baglam, list):
        ham = baglam
    else:
        ham = []
    return [s for s in ham if isinstance(s, dict)]


def _sayac_dolu(baglam):
    return len(_sayaclar(baglam)) >= int(ayarlar.SAYAC_MAX)


def _dakika_sn(dakika):
    """(saniye, hata). 0 < dakika <= SAYAC_EN_UZUN_DK, saniyeye yuvarlanır."""
    if isinstance(dakika, bool) or dakika is None:
        return None, "Süre sayı olmalı."
    try:
        deger = float(dakika)
    except (TypeError, ValueError):
        return None, "Süre sayı olmalı."
    tavan = float(ayarlar.SAYAC_EN_UZUN_DK)
    if not math.isfinite(deger) or deger <= 0 or deger > tavan:
        return None, f"Süre 0 ile {int(tavan)} dakika arasında olmalı."
    sn = int(round(deger * 60.0))
    if sn <= 0 or sn > int(tavan) * 60:
        return None, f"Süre 0 ile {int(tavan)} dakika arasında olmalı."
    return sn, None


def _opsiyonel_sn(deger, varsayilan_dk):
    if deger is None or deger == "":
        return _dakika_sn(varsayilan_dk)
    return _dakika_sn(deger)


def _tam_sayi(deger, alt, ust, ad):
    if isinstance(deger, bool) or deger is None:
        return None, f"{ad} sayı olmalı."
    try:
        sayi = float(deger)
    except (TypeError, ValueError):
        return None, f"{ad} sayı olmalı."
    if not math.isfinite(sayi) or not sayi.is_integer():
        return None, f"{ad} tam sayı olmalı."
    n = int(sayi)
    if n < alt or n > ust:
        return None, f"{ad} {alt} ile {ust} arasında olmalı."
    return n, None


def _bayt_kirp(metin, bayt=199):
    """Robotun metin yuvası 200 bayttır, Türkçe harf 2 bayt tutar. Sığmazsa kelime sonundan kırpar."""
    ham = metin.encode("utf-8")
    if len(ham) <= bayt:
        return metin
    kisa = ham[:bayt - 3].decode("utf-8", "ignore")
    return (kisa.rsplit(" ", 1)[0] if " " in kisa[-40:] else kisa).rstrip(" .,;:") + "…"


def _kisa(metin, tavan):
    metin = " ".join(str(metin or "").split())
    if len(metin) > tavan:
        metin = metin[:tavan].rstrip()
    return metin


# --------------------------------------------------------------------------
# Hava
# --------------------------------------------------------------------------
def _http_json(url, zaman_asimi):
    """GET JSON. Testler bu fonksiyonu taklit eder; canlıda urllib kullanır."""
    istek = Request(url, headers={"User-Agent": _ARAMA_UA, "Accept": "application/json"})
    with urlopen(istek, timeout=zaman_asimi) as yanit:
        return json.loads(yanit.read(_HTTP_TAVAN).decode("utf-8"))


def _http_metin(url, zaman_asimi):
    """GET metin (RSS). Testler taklit eder."""
    istek = Request(url, headers={"User-Agent": _ARAMA_UA, "Accept": "application/rss+xml, text/xml"})
    with urlopen(istek, timeout=zaman_asimi) as yanit:
        return yanit.read(_HTTP_TAVAN).decode("utf-8", errors="replace")


# --------------------------------------------------------------------------
# Web arama: Vikipedi özeti ve Google Haberler RSS (ücretsiz, anahtarsız)
# --------------------------------------------------------------------------
def _arama_oku(anahtar, omur_sn):
    with _arama_kilit:
        kayit = _arama_onbellek.get(anahtar)
        if not kayit:
            return None
        an, veri = kayit
        if time.time() - an > float(omur_sn):
            _arama_onbellek.pop(anahtar, None)
            return None
        return json.loads(json.dumps(veri))


def _arama_yaz(anahtar, veri):
    with _arama_kilit:
        _arama_onbellek[anahtar] = (time.time(), veri)
        if len(_arama_onbellek) > 64:
            eski = min(_arama_onbellek, key=lambda k: _arama_onbellek[k][0])
            _arama_onbellek.pop(eski, None)


def _vikipedi_ara(arg, _baglam):
    sorgu = _kisa(arg.get("sorgu"), 120)
    if not sorgu:
        return _hata("Arama sözcüğü boş.")
    for dil in ("tr", "en"):
        anahtar = f"wiki|{dil}|{_metin_norm(sorgu)}"
        kayit = _arama_oku(anahtar, ayarlar.VIKIPEDI_ONBELLEK_SN)
        if kayit:
            return kayit, []
        try:
            ara = _http_json(_WIKI_ARA_URL.format(dil=dil) + "?" + urlencode({
                "action": "query", "list": "search", "srsearch": sorgu, "srlimit": 3,
                "format": "json", "utf8": 1}), ayarlar.ARAMA_ZAMAN_ASIMI)
            bulunan = ((ara or {}).get("query") or {}).get("search") or []
            if not bulunan or not bulunan[0].get("title"):
                continue
            baslik = str(bulunan[0]["title"])
            ozet = _http_json(_WIKI_OZET_URL.format(dil=dil, baslik=quote(baslik.replace(" ", "_"), safe="")),
                              ayarlar.ARAMA_ZAMAN_ASIMI) or {}
            metin = _kisa(ozet.get("extract"), _WIKI_OZET_TAVAN)
            if not metin:
                continue
            sonuc = {"kaynak": f"Vikipedi ({dil})", "baslik": str(ozet.get("title") or baslik), "ozet": metin,
                     "diger_maddeler": [str(b["title"]) for b in bulunan[1:3] if b.get("title")]}
            _arama_yaz(anahtar, sonuc)
            return sonuc, []
        except Exception:  # noqa: BLE001
            continue
    return _hata("Vikipedi'de bulunamadı ya da şu an erişilemedi.")


def _rss_tarih(ham):
    """RSS pubDate -> yerel 'YYYY-AA-GG SS:DD'. Okunamazsa boş."""
    try:
        an = parsedate_to_datetime(str(ham))
        if an.tzinfo is not None:
            an = an.astimezone()
        return f"{an:%Y-%m-%d %H:%M}"
    except Exception:  # noqa: BLE001
        return ""


def _haber_ara(arg, _baglam):
    sorgu = _kisa(arg.get("sorgu"), 120)
    if not sorgu:
        return _hata("Arama sözcüğü boş.")
    anahtar = f"haber|{_metin_norm(sorgu)}"
    kayit = _arama_oku(anahtar, ayarlar.HABER_ONBELLEK_SN)
    if kayit:
        return kayit, []
    try:
        xml = _http_metin(_HABER_URL + "?" + urlencode({"q": sorgu, "hl": "tr", "gl": "TR", "ceid": "TR:tr"}),
                          ayarlar.ARAMA_ZAMAN_ASIMI)
        if "<!DOCTYPE" in xml[:500].upper() or "<!ENTITY" in xml.upper():
            return _hata("Haber yanıtı okunamadı.")     # dış varlık / DTD kabul edilmez
        kok = ET.fromstring(xml)
        haberler = []
        for oge in kok.iter("item"):
            baslik = _kisa(oge.findtext("title"), 200)
            if not baslik:
                continue
            haberler.append({"baslik": baslik, "kaynak": _kisa(oge.findtext("source"), 60),
                             "tarih": _rss_tarih(oge.findtext("pubDate"))})
            if len(haberler) >= int(ayarlar.HABER_MAX):
                break
        if not haberler:
            return _hata("Bu konuda haber bulunamadı.")
        sonuc = {"kaynak": "Google Haberler", "sorgu": sorgu, "haberler": haberler}
        _arama_yaz(anahtar, sonuc)
        return sonuc, []
    except Exception:  # noqa: BLE001
        return _hata("Haberlere şu an erişilemedi.")


def _sehir_anahtar(sehir):
    return _birim_norm(sehir) or _birim_norm(ayarlar.VARSAYILAN_SEHIR)


def _onbellek_oku(anahtar):
    with _hava_kilit:
        kayit = _hava_onbellek.get(anahtar)
        if not kayit:
            return None
        an, veri = kayit
        if time.time() - an > float(ayarlar.HAVA_ONBELLEK_SN):
            _hava_onbellek.pop(anahtar, None)
            return None
        return json.loads(json.dumps(veri))


def _onbellek_yaz(anahtar, veri):
    with _hava_kilit:
        _hava_onbellek[anahtar] = (time.time(), veri)
        if len(_hava_onbellek) > 32:
            eski = min(_hava_onbellek, key=lambda k: _hava_onbellek[k][0])
            _hava_onbellek.pop(eski, None)


def _wmo_yazi(kod):
    try:
        return _WMO.get(int(kod), "bilinmeyen hava")
    except (TypeError, ValueError):
        return "bilinmeyen hava"


def _wmo_kod(kod):
    """WMO kodu (tam sayı). Bool ve bozuk değer None."""
    try:
        if isinstance(kod, bool):
            return None
        return int(kod)
    except (TypeError, ValueError):
        return None


def _onda(deger, basamak=1):
    sayi = round(float(deger), basamak)
    if abs(sayi - round(sayi)) < 1e-9:
        return int(round(sayi))
    return sayi


def _gun_ozet(gunluk, indeks):
    kod = gunluk["weather_code"][indeks]
    return {
        "en_yuksek": _onda(gunluk["temperature_2m_max"][indeks]),
        "en_dusuk": _onda(gunluk["temperature_2m_min"][indeks]),
        "yagmur_olasiligi": int(round(float(gunluk["precipitation_probability_max"][indeks]))),
        "durum": _wmo_yazi(kod),
        "kod": _wmo_kod(kod),
    }


def _hava_url_konum(sehir):
    return _GEO_URL + "?" + urlencode({"name": sehir, "count": 1, "language": "tr"})


def _hava_url_tahmin(enlem, boylam):
    return _TAHMIN_URL + "?" + urlencode({
        "latitude": enlem,
        "longitude": boylam,
        "current": _HAVA_GUNCEL,
        "daily": _HAVA_GUNLUK,
        "timezone": "auto",
        "forecast_days": 2,
    })


def _hava_getir(sehir):
    zaman = float(ayarlar.HAVA_ZAMAN_ASIMI)
    konum = _http_json(_hava_url_konum(sehir), zaman)
    sonuclar = (konum or {}).get("results") or []
    if not sonuclar:
        return {"hata": "Şehir bulunamadı."}
    ilk = sonuclar[0]
    ad = str(ilk.get("name") or sehir)
    tahmin = _http_json(_hava_url_tahmin(ilk["latitude"], ilk["longitude"]), zaman)
    simdi = tahmin["current"]
    gunluk = tahmin["daily"]
    return {
        "sehir": ad,
        "simdi": {
            "sicaklik": _onda(simdi["temperature_2m"]),
            "durum": _wmo_yazi(simdi["weather_code"]),
            "kod": _wmo_kod(simdi["weather_code"]),
            "ruzgar_kmh": _onda(simdi["wind_speed_10m"]),
            "nem": int(round(float(simdi["relative_humidity_2m"]))),
        },
        "bugun": _gun_ozet(gunluk, 0),
        "yarin": _gun_ozet(gunluk, 1),
    }


def _hava_durumu(arg, _baglam):
    try:
        sehir = arg.get("sehir")
        sehir = str(sehir).strip() if sehir else ""
        if not sehir:
            sehir = str(ayarlar.VARSAYILAN_SEHIR)
        anahtar = _sehir_anahtar(sehir)
        hazir = _onbellek_oku(anahtar)
        if hazir is not None:
            return hazir, []
        veri = _hava_getir(sehir)
        if "hata" not in veri:
            _onbellek_yaz(anahtar, veri)
        return veri, []
    except Exception:  # noqa: BLE001
        return {"hata": "Hava durumu alınamadı."}, []


# --------------------------------------------------------------------------
# Sayaç eylemleri (robot uygular)
# --------------------------------------------------------------------------
def _etiket_ad(etiket):
    """İlk harfi Türkçe büyütür (i -> İ, ı -> I)."""
    ilk = {"i": "İ", "ı": "I"}.get(etiket[0], etiket[0].upper())
    return f"{ilk}{etiket[1:]}"


def zamanlayici_metin_secenekleri(etiket):
    """Zamanlayıcı bitiş cümleleri. Boş etiket için de 3 kısa varyant."""
    etiket = _kisa(etiket, 80)
    if not etiket:
        return _ZAMAN_BOS
    ad = _etiket_ad(etiket)
    return tuple(kalip.format(ad=ad) for kalip in _ZAMAN_KALIP)


def _zamanlayici_metin(etiket):
    return secrets.choice(zamanlayici_metin_secenekleri(etiket))


def _zamanlayici_kur(arg, baglam):
    if _sayac_dolu(baglam):
        return _hata(f"En fazla {int(ayarlar.SAYAC_MAX)} sayaç aynı anda çalışabilir.")
    sn, hata = _dakika_sn(arg.get("dakika"))
    if hata:
        return _hata(hata)
    metin = _zamanlayici_metin(arg.get("etiket"))
    eylem = {"tur": "zamanlayici", "sn": sn, "metin": metin}
    return {"tamam": True, "sn": sn, "metin": metin}, [eylem]


def _pomodoro_baslat(arg, baglam):
    if _sayac_dolu(baglam):
        return _hata(f"En fazla {int(ayarlar.SAYAC_MAX)} sayaç aynı anda çalışabilir.")
    calisma, hata = _opsiyonel_sn(arg.get("calisma_dk"), ayarlar.POMODORO_CALISMA_DK)
    if hata:
        return _hata("Çalışma süresi: " + hata)
    mola, hata = _opsiyonel_sn(arg.get("mola_dk"), ayarlar.POMODORO_MOLA_DK)
    if hata:
        return _hata("Mola süresi: " + hata)
    if arg.get("tur_sayisi") is None:
        tur, hata = int(ayarlar.POMODORO_TUR), None
        if tur < 1 or tur > 12:
            hata = "Tur sayısı 1 ile 12 arasında olmalı."
    else:
        tur, hata = _tam_sayi(arg.get("tur_sayisi"), 1, 12, "Tur sayısı")
    if hata:
        return _hata(hata)
    eylem = {
        "tur": "pomodoro",
        "calisma_sn": calisma,
        "mola_sn": mola,
        "tur_sayisi": tur,
        "metinler": {anahtar: secrets.choice(secenekler) for anahtar, secenekler in POMODORO_METINLERI.items()},
    }
    return {"tamam": True, "calisma_sn": calisma, "mola_sn": mola, "tur_sayisi": tur}, [eylem]


def _hatirlatici_kur(arg, baglam):
    if _sayac_dolu(baglam):
        return _hata(f"En fazla {int(ayarlar.SAYAC_MAX)} sayaç aynı anda çalışabilir.")
    sn, hata = _dakika_sn(arg.get("dakika"))
    if hata:
        return _hata(hata)
    mesaj = _kisa(arg.get("mesaj"), 180)
    if not mesaj:
        return _hata("Hatırlatma mesajı boş.")
    metin = _bayt_kirp(f"Hatırlatma: {mesaj}")
    eylem = {"tur": "hatirlatma", "sn": sn, "metin": metin}
    return {"tamam": True, "sn": sn, "metin": metin}, [eylem]


def _sayac_iptal(arg, _baglam):
    hedef = str(arg.get("hedef") or "").strip().lower()
    if hedef not in ("hepsi", "pomodoro", "zamanlayici", "hatirlatma"):
        return _hata("Hedef hepsi, pomodoro, zamanlayici veya hatirlatma olmalı.")
    return {"tamam": True, "hedef": hedef}, [{"tur": "iptal", "hedef": hedef}]


def _sayac_ekrani(arg, baglam):
    if not baglam.get("sayac_ekrani_destekli"):
        return _hata("Sayaç ekranı için robot yazılımı güncellenmeli.")
    mod = arg.get("mod")
    if mod not in ("sureli", "tam_ekran", "gizle"):
        return _hata("Ekran modu geçersiz.")
    if mod != "gizle" and not _sayaclar(baglam):
        return _hata("Ekranda gösterilecek çalışan bir sayaç yok.")
    eylem = {"tur": "sayac_ekrani", "mod": mod}
    if mod == "sureli":
        sure = arg.get("sure_sn")
        sn, hata = _tam_sayi(10 if sure is None else sure, 1, 7 * 24 * 60 * 60, "Gösterim süresi")
        if hata:
            return _hata(hata)
        eylem["sn"] = sn
    return {"tamam": True, **eylem}, [eylem]


# --------------------------------------------------------------------------
# Yapılacaklar (JSON dosya, kilit, atomik yazım)
# --------------------------------------------------------------------------
def _yapilacak_yol():
    return Path(ayarlar.YAPILACAKLAR_DOSYASI)


def _yapilacak_oku():
    """Dosya yoksa boş liste. Okunamıyorsa OSError: boş sanıp üstüne yazmak bütün listeyi silerdi."""
    yol = _yapilacak_yol()
    try:
        with open(yol, "r", encoding="utf-8") as f:
            veri = json.load(f)
    except FileNotFoundError:
        return []
    except ValueError:                      # bozuk dosya: kenara al, yeni liste açılsın
        os.replace(yol, yol.with_suffix(".bozuk"))
        return []
    ham = veri.get("maddeler") if isinstance(veri, dict) else veri
    if not isinstance(ham, list):
        return []
    temiz = []
    eski = False
    for madde in ham:
        if isinstance(madde, dict) and str(madde.get("metin") or "").strip():
            kimlik = madde.get("id")
            if not isinstance(kimlik, str) or not re.fullmatch("[0-9a-f]{32}", kimlik) or any(x["id"] == kimlik for x in temiz):
                kimlik = secrets.token_hex(16)
                eski = True
            temiz.append({"id": kimlik, "metin": str(madde["metin"]), "tarih": str(madde.get("tarih") or "")})
    if eski and len(temiz) == len(ham):
        _yapilacak_yaz(temiz)
    return temiz


def _yapilacak_yaz(maddeler):
    yol = _yapilacak_yol()
    yol.parent.mkdir(parents=True, exist_ok=True)
    fd, gecici = tempfile.mkstemp(dir=str(yol.parent), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump({"maddeler": maddeler}, f, ensure_ascii=False)
        os.replace(gecici, yol)
    except Exception:
        try:
            os.remove(gecici)
        except OSError:
            pass
        raise


def _liste_sonuc(maddeler):
    return {
        "maddeler": [{"no": i + 1, "metin": m["metin"], "tarih": m["tarih"]} for i, m in enumerate(maddeler)],
        "sayi": len(maddeler),
    }


def _metin_norm(metin):
    return _birim_norm(metin).replace(" ", "")


def _duzenleme(a, b):
    """Düzenleme mesafesi. Listeler en fazla YAPILACAK_MAX."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    once = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        simdi = [i]
        for j, cb in enumerate(b, 1):
            simdi.append(min(simdi[j - 1] + 1, once[j] + 1, once[j - 1] + (ca != cb)))
        once = simdi
    return once[-1]


def _benzerlik(a, b):
    if a == b:
        return 1.0
    if not a or not b:
        return 0.0
    return 1.0 - _duzenleme(a, b) / max(len(a), len(b))


def _madde_bul(maddeler, sorgu):
    """(indeks, hata). Tam numara, tam (normalize) metin, ya da tek aday (benzerlik >= 0.8).
    İki veya daha fazla yakın aday: hata metni onları listeler, indeks None."""
    sorgu = str(sorgu or "").strip()
    if re.fullmatch(r"\d+", sorgu):
        n = int(sorgu)
        if 1 <= n <= len(maddeler):
            return n - 1, None
        return None, None
    hedef = _metin_norm(sorgu)
    if not hedef:
        return None, None
    normlar = [_metin_norm(m["metin"]) for m in maddeler]
    for i, nrm in enumerate(normlar):
        if nrm == hedef:
            return i, None
    yakin = [i for i, nrm in enumerate(normlar) if _benzerlik(hedef, nrm) >= _MADDE_BENZERLIK]
    if len(yakin) == 1:
        return yakin[0], None
    if len(yakin) >= 2:
        adlar = "; ".join(str(maddeler[i]["metin"]) for i in yakin)
        return None, f"Birden fazla madde uyuyor: {adlar}. Hangisini diyorsun?"
    return None, None


def _yapilacak_ekle(arg, _baglam):
    madde = _kisa(arg.get("madde"), 200)
    if not madde:
        return _hata("Madde boş.")
    with _yapilacak_kilit:
        maddeler = _yapilacak_oku()
        if len(maddeler) >= int(ayarlar.YAPILACAK_MAX):
            return _hata(f"Liste dolu (en fazla {int(ayarlar.YAPILACAK_MAX)}).")
        maddeler.append({"id": secrets.token_hex(16), "metin": madde, "tarih": dogru_saat.simdi().strftime("%Y-%m-%d")})
        _yapilacak_yaz(maddeler)
        return {"tamam": True, "metin": madde, "sayi": len(maddeler)}, []


def _yapilacaklari_listele(_arg, _baglam):
    with _yapilacak_kilit:
        return _liste_sonuc(_yapilacak_oku()), []


def kimlikle_tamamla(kimlik):
    with _yapilacak_kilit:
        maddeler = _yapilacak_oku()
        for i, madde in enumerate(maddeler):
            if madde["id"] == kimlik:
                maddeler.pop(i)
                _yapilacak_yaz(maddeler)
                return len(maddeler)
    return None


def _yapilacak_tamamla(arg, _baglam):
    with _yapilacak_kilit:
        maddeler = _yapilacak_oku()
        indeks, belirsiz = _madde_bul(maddeler, arg.get("madde"))
        if belirsiz:
            return _hata(belirsiz)
        if indeks is None:
            return _hata("Madde bulunamadı.")
        silinen = maddeler.pop(indeks)
        _yapilacak_yaz(maddeler)
        return {"tamam": True, "metin": silinen["metin"], "kalan": len(maddeler)}, []


def _yapilacaklari_temizle(_arg, _baglam):
    with _yapilacak_kilit:
        _yapilacak_yaz([])
        return {"tamam": True, "sayi": 0}, []


# --------------------------------------------------------------------------
# Hesap makinesi (ast, eval yok)
# --------------------------------------------------------------------------
def _ifade_norm(ham):
    s = str(ham or "").strip()
    if not s or len(s) > 200:
        raise ValueError("İfade boş ya da çok uzun.")
    s = s.replace("×", "*").replace("÷", "/").replace("·", "*")
    # round(10/3,2): buradaki virgül ondalık değil, basamak ayırıcı. round(3,14) ise 3,14'tür.
    s = _YUVARLA_RE.sub(lambda e: f"round({e[1]}, {e[2]})" if re.search(r"[^\d\s]", e[1]) else e[0], s)
    s = _VIRGUL_RE.sub(r"\1.\2", s)
    s = _X_RE.sub("*", s)
    s = re.sub(r"\s+", " ", s).strip()
    if not s or len(s) > 200:
        raise ValueError("İfade boş ya da çok uzun.")
    return s


def _buyukluk(deger):
    if isinstance(deger, bool) or isinstance(deger, complex):
        raise ValueError("Sonuç geçersiz.")
    if isinstance(deger, int):
        if abs(deger) > _SONUC_TAVAN:
            raise ValueError("Sonuç çok büyük.")
        return deger
    if isinstance(deger, float):
        if not math.isfinite(deger) or abs(deger) > _SONUC_TAVAN:
            raise ValueError("Sonuç çok büyük.")
        return deger
    raise ValueError("Sonuç geçersiz.")


def _yuvarla_hesap(deger):
    deger = _buyukluk(deger)
    if isinstance(deger, int):
        return deger
    if abs(deger) < 1e-9:
        return 0
    yakin = round(deger, 10)
    if abs(yakin - round(yakin)) < 1e-8:
        return int(round(yakin))
    metin = f"{yakin:.8g}"
    sayi = float(metin)
    if abs(sayi - round(sayi)) < 1e-8:
        return int(round(sayi))
    return sayi


def _us_al(taban, us):
    if isinstance(us, bool) or not isinstance(us, (int, float)):
        raise ValueError("Üs geçersiz.")
    if abs(float(us)) > _US_TAVAN:
        raise ValueError("Üs çok büyük.")
    if isinstance(taban, float) and not math.isfinite(taban):
        raise ValueError("Sonuç çok büyük.")
    if isinstance(taban, (int, float)) and not isinstance(taban, bool) and abs(taban) > 1 and float(us) > 0:
        if math.log10(abs(float(taban))) * float(us) > 12.0001:
            raise ValueError("Sonuç çok büyük.")
    if isinstance(taban, (int, float)) and taban < 0 and not float(us).is_integer():
        raise ValueError("Negatif sayının kesirli üssü yok.")
    us_hesap = int(us) if float(us).is_integer() else us
    return _buyukluk(taban ** us_hesap)


def _fonk_cagir(ad, arglar):
    if any(isinstance(a, bool) for a in arglar):
        raise ValueError("Argüman geçersiz.")
    if ad == "sqrt":
        if len(arglar) != 1 or arglar[0] < 0:
            raise ValueError("sqrt için negatif olmayan bir sayı gerek.")
        return math.sqrt(arglar[0])
    if ad == "sin":
        if len(arglar) != 1:
            raise ValueError("sin bir sayı alır.")
        return math.sin(math.radians(float(arglar[0])))
    if ad == "cos":
        if len(arglar) != 1:
            raise ValueError("cos bir sayı alır.")
        return math.cos(math.radians(float(arglar[0])))
    if ad == "tan":
        if len(arglar) != 1:
            raise ValueError("tan bir sayı alır.")
        derece = float(arglar[0])
        if abs((derece % 180.0) - 90.0) < 1e-6:
            raise ValueError("tan bu açıda tanımsız.")
        return math.tan(math.radians(derece))
    if ad == "log":
        if len(arglar) != 1 or arglar[0] <= 0:
            raise ValueError("log için pozitif sayı gerek.")
        return math.log10(float(arglar[0]))
    if ad == "ln":
        if len(arglar) != 1 or arglar[0] <= 0:
            raise ValueError("ln için pozitif sayı gerek.")
        return math.log(float(arglar[0]))
    if ad == "abs":
        if len(arglar) != 1:
            raise ValueError("abs bir sayı alır.")
        return abs(arglar[0])
    if ad == "round":
        if len(arglar) == 1:
            return round(float(arglar[0]))
        if len(arglar) == 2 and float(arglar[1]).is_integer() and abs(int(arglar[1])) <= 8:
            return round(float(arglar[0]), int(arglar[1]))
        raise ValueError("round en fazla 8 basamak.")
    raise ValueError("Bu fonksiyon yok.")


def _dugum_hesap(dugum, derinlik):
    if derinlik > 40:
        raise ValueError("İfade çok iç içe.")
    if isinstance(dugum, ast.Expression):
        return _dugum_hesap(dugum.body, derinlik + 1)
    if isinstance(dugum, ast.Constant):
        if isinstance(dugum.value, bool) or not isinstance(dugum.value, (int, float)):
            raise ValueError("İfadede yalnızca sayı olur.")
        return _buyukluk(dugum.value)
    if isinstance(dugum, ast.UnaryOp) and isinstance(dugum.op, (ast.UAdd, ast.USub)):
        deger = _dugum_hesap(dugum.operand, derinlik + 1)
        return _buyukluk(+deger if isinstance(dugum.op, ast.UAdd) else -deger)
    if isinstance(dugum, ast.BinOp):
        if isinstance(dugum.op, ast.Pow):
            taban = _dugum_hesap(dugum.left, derinlik + 1)
            us = _dugum_hesap(dugum.right, derinlik + 1)
            return _us_al(taban, us)
        sol = _dugum_hesap(dugum.left, derinlik + 1)
        sag = _dugum_hesap(dugum.right, derinlik + 1)
        if isinstance(dugum.op, ast.Add):
            return _buyukluk(sol + sag)
        if isinstance(dugum.op, ast.Sub):
            return _buyukluk(sol - sag)
        if isinstance(dugum.op, ast.Mult):
            return _buyukluk(sol * sag)
        if isinstance(dugum.op, ast.Div):
            return _buyukluk(sol / sag)
        if isinstance(dugum.op, ast.FloorDiv):
            return _buyukluk(sol // sag)
        if isinstance(dugum.op, ast.Mod):
            return _buyukluk(sol % sag)
        raise ValueError("Bu işlem yok.")
    if isinstance(dugum, ast.Name):
        if dugum.id == "pi":
            return math.pi
        if dugum.id == "e":
            return math.e
        raise ValueError("Bu ad kullanılamaz.")
    if isinstance(dugum, ast.Call):
        if not isinstance(dugum.func, ast.Name) or dugum.func.id not in _HESAP_FN:
            raise ValueError("Bu fonksiyon yok.")
        if dugum.keywords:
            raise ValueError("Bu fonksiyon yok.")
        arglar = [_dugum_hesap(a, derinlik + 1) for a in dugum.args]
        return _buyukluk(_fonk_cagir(dugum.func.id, arglar))
    raise ValueError("Bu ifade güvenli değil.")


def _hesapla(arg, _baglam):
    try:
        ifade = _ifade_norm(arg.get("ifade"))
        agac = ast.parse(ifade, mode="eval")
        deger = _yuvarla_hesap(_dugum_hesap(agac, 0))
        return {"deger": deger, "ifade": ifade}, []
    except Exception as ex:  # noqa: BLE001
        mesaj = str(ex).strip() or "İfade hesaplanamadı."
        if len(mesaj) > 120 or "eval" in mesaj.lower():
            mesaj = "İfade hesaplanamadı."
        return {"hata": mesaj}, []


# --------------------------------------------------------------------------
# Birim çevirme
# --------------------------------------------------------------------------
def _birim_norm(metin):
    s = str(metin or "").strip()
    s = s.replace("İ", "i").replace("I", "i").replace("ı", "i")
    s = s.replace("Ş", "s").replace("ş", "s").replace("Ğ", "g").replace("ğ", "g")
    s = s.replace("Ü", "u").replace("ü", "u").replace("Ö", "o").replace("ö", "o")
    s = s.replace("Ç", "c").replace("ç", "c")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    s = s.lower().replace("°", " ")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _takma_kur():
    tablo = {}

    def ekle(kategori, kod, *adlar):
        for ad in adlar:
            anahtar = _birim_norm(ad).replace(" ", "")
            tablo.setdefault(anahtar, {})[kategori] = kod

    ekle("uzunluk", "mm", "mm", "milimetre", "milimetre", "millimeter", "millimetre")
    ekle("uzunluk", "cm", "cm", "santimetre", "santim", "centimeter", "centimetre")
    ekle("uzunluk", "m", "m", "metre", "meter")
    ekle("uzunluk", "km", "km", "kilometre", "kilometer")
    ekle("uzunluk", "inc", "inc", "inç", "inch", "inches", "in")
    ekle("uzunluk", "ft", "ayak", "feet", "foot", "ft")
    ekle("uzunluk", "yd", "yarda", "yard", "yards", "yd")
    ekle("uzunluk", "deniz_mili", "deniz mili", "nautical mile", "nautical miles")
    ekle("uzunluk", "mil", "mil", "mile", "miles", "mi")
    ekle("kutle", "g", "g", "gr", "gram", "gramme")
    ekle("kutle", "kg", "kg", "kilogram", "kilogramme", "kilo")
    ekle("kutle", "ton", "ton", "tonne")
    ekle("kutle", "lb", "lb", "lbs", "libre", "pound", "pounds")
    ekle("kutle", "oz", "oz", "ons", "ounce", "ounces")
    ekle("sicaklik", "c", "c", "santigrat", "celsius", "celcius", "centigrade")
    ekle("sicaklik", "f", "f", "fahrenhayt", "fahrenheit")
    ekle("sicaklik", "k", "k", "kelvin")
    ekle("hacim", "ml", "ml", "mililitre", "milliliter", "millilitre")
    ekle("hacim", "l", "l", "lt", "litre", "liter")
    ekle("hacim", "gal", "gal", "galon", "gallon")
    ekle("hacim", "bardak", "bardak")
    ekle("hiz", "kmsa", "km/sa", "km/h", "km/saat", "kmh", "kmsa", "kph", "kilometre/saat")
    ekle("hiz", "ms", "m/sn", "m/s", "mps", "metre/saniye")
    ekle("hiz", "mph", "mph", "mil/sa", "mil/h", "mil/saat", "mile/saat")
    ekle("hiz", "knot", "knot", "knots", "kn", "kts", "deniz mili", "deniz mili/saat")
    ekle("sure", "sn", "sn", "s", "saniye", "sec", "second", "seconds")
    ekle("sure", "dk", "dk", "dakika", "dak", "min", "minute", "minutes")
    ekle("sure", "saat", "saat", "h", "hr", "hour", "hours")
    ekle("sure", "gun", "gun", "gün", "day", "days")
    ekle("sure", "hafta", "hafta", "week", "weeks")
    ekle("veri", "b", "b", "byte", "bytes", "bayt")
    ekle("veri", "kb", "kb", "kilobyte", "kilobytes", "kilobayt")
    ekle("veri", "mb", "mb", "megabyte", "megabytes", "megabayt")
    ekle("veri", "gb", "gb", "gigabyte", "gigabytes", "gigabayt")
    ekle("veri", "tb", "tb", "terabyte", "terabytes", "terabayt")
    return tablo


_TAKMA = _takma_kur()


def _birim_bul(ad):
    anahtar = _birim_norm(ad).replace(" ", "")
    return _TAKMA.get(anahtar)


def _sicaklik_cevir(deger, kaynak, hedef):
    if kaynak == "c":
        c = deger
    elif kaynak == "f":
        c = (deger - 32.0) * 5.0 / 9.0
    elif kaynak == "k":
        c = deger - 273.15
    else:
        raise ValueError("birim")
    if hedef == "c":
        return c
    if hedef == "f":
        return c * 9.0 / 5.0 + 32.0
    if hedef == "k":
        return c + 273.15
    raise ValueError("birim")


def _yuvarla_birim(deger, sicaklik):
    if not math.isfinite(deger) or abs(deger) > 1e15:
        raise ValueError("Sonuç çok büyük.")
    if sicaklik:
        sayi = round(deger, 1)
    else:
        sayi = float(f"{deger:.6g}")
    if abs(sayi - round(sayi)) < 1e-9:
        return int(round(sayi))
    return sayi


def _birim_cevir(arg, _baglam):
    try:
        if isinstance(arg.get("deger"), bool):
            return _hata("Değer sayı olmalı.")
        deger = float(arg.get("deger"))
        if not math.isfinite(deger):
            return _hata("Değer sayı olmalı.")
        kaynak = _birim_bul(arg.get("kaynak"))
        hedef = _birim_bul(arg.get("hedef"))
        if not kaynak or not hedef:
            eksik = arg.get("kaynak") if not kaynak else arg.get("hedef")
            return _hata(f"Birim tanınmadı: {eksik}")
        # "Deniz mili" hem uzunluk hem de hız için kullanılır.
        kategori = next((k for k in kaynak if k in hedef), None)
        if kategori is None:
            return _hata("Bu birimler birbirine çevrilemez.")
        if kategori == "sicaklik":
            sonuc = _sicaklik_cevir(deger, kaynak[kategori], hedef[kategori])
        else:
            carpan = _CARPAN[kategori]
            sonuc = deger * carpan[kaynak[kategori]] / carpan[hedef[kategori]]
        return {
            "deger": _yuvarla_birim(sonuc, kategori == "sicaklik"),
            "hedef": hedef[kategori],
            "girdi": deger if isinstance(arg.get("deger"), int) and not isinstance(arg.get("deger"), bool) else deger,
        }, []
    except Exception:  # noqa: BLE001
        return _hata("Birim çevrilemedi.")


# --------------------------------------------------------------------------
# Oyunlar (secrets: laptopla gerçek rastgele; model sayıyı uydurmasın)
# --------------------------------------------------------------------------
_TKM = ("tas", "kagit", "makas")
# Anahtar, değeri yener.
_TKM_YENER = {"tas": "makas", "kagit": "tas", "makas": "kagit"}


def _zar_at(arg, _baglam):
    ham = arg.get("adet")
    if ham is None:
        adet = 1
    elif isinstance(ham, bool) or not isinstance(ham, int):
        return _hata("Zar adedi tam sayı olmalı.")
    else:
        adet, hata = _tam_sayi(ham, 1, 3, "Zar adedi")
        if hata:
            return _hata(hata)
    sonuclar = [secrets.randbelow(6) + 1 for _ in range(adet)]
    return {"sonuclar": sonuclar, "toplam": sum(sonuclar)}, [{"tur": "zar", "sonuclar": list(sonuclar)}]


def _yazi_tura(_arg, _baglam):
    sonuc = secrets.choice(("yazi", "tura"))
    return {"sonuc": sonuc}, [{"tur": "yazitura", "sonuc": sonuc}]


def _tas_kagit_makas(arg, _baglam):
    oyuncu = arg.get("oyuncu")
    if oyuncu not in _TKM:
        return _hata("Seçim tas, kagit ya da makas olmalı.")
    robot = secrets.choice(_TKM)
    if robot == oyuncu:
        sonuc = "berabere"
    elif _TKM_YENER[oyuncu] == robot:
        sonuc = "kazandin"
    else:
        sonuc = "kaybettin"
    return (
        {"robot": robot, "oyuncu": oyuncu, "sonuc": sonuc},
        [{"tur": "tkm", "robot": robot, "oyuncu": oyuncu, "sonuc": sonuc}],
    )


# --------------------------------------------------------------------------
# Tarih, döviz, dünya saati ve günün özeti
# --------------------------------------------------------------------------
_TARIH_GUNLER = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
_TARIH_AYLAR = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos",
                "Eylül", "Ekim", "Kasım", "Aralık")
_DOVIZ_URL = "https://api.frankfurter.dev/v1/latest"
_DOVIZ_NOT = "Avrupa Merkez Bankası'nın günlük referans kuru; anlık piyasa fiyatı değildir."
_PARA_ADLARI = {
    "dolar": "USD", "abd dolari": "USD", "amerikan dolari": "USD", "usd": "USD",
    "euro": "EUR", "avro": "EUR", "eur": "EUR",
    "sterlin": "GBP", "ingiliz sterlini": "GBP", "pound": "GBP", "gbp": "GBP",
    "frank": "CHF", "isvicre frangi": "CHF", "chf": "CHF",
    "yen": "JPY", "japon yeni": "JPY", "jpy": "JPY",
    "lira": "TRY", "tl": "TRY", "turk lirasi": "TRY", "try": "TRY",
}


def _tarih_tr(tarih):
    return f"{tarih.day} {_TARIH_AYLAR[tarih.month - 1]} {tarih.year} {_TARIH_GUNLER[tarih.weekday()]}"


def _tarih_ayristir(deger):
    if deger is None:
        tarih = dogru_saat.simdi().date()
    else:
        if not isinstance(deger, str):
            raise ValueError("Tarih YYYY-MM-DD biçiminde olmalı.")
        try:
            tarih = datetime.strptime(deger, "%Y-%m-%d").date()
        except ValueError:
            raise ValueError("Geçersiz tarih; YYYY-MM-DD biçimini kullan.") from None
    if not 1900 <= tarih.year <= 2200:
        raise ValueError("Tarih yılı 1900 ile 2200 arasında olmalı.")
    return tarih


def _tarih_hesapla(arg, _baglam):
    try:
        islem = arg.get("islem")
        if islem not in ("fark", "ekle", "gun"):
            return _hata("İşlem fark, ekle ya da gun olmalı.")
        baslangic = _tarih_ayristir(arg.get("tarih1"))
        if islem == "fark":
            if arg.get("tarih2") is None:
                return _hata("Fark için tarih2 gerekli.")
            bitis = _tarih_ayristir(arg.get("tarih2"))
            fark = (bitis - baslangic).days
            return {
                "islem": islem, "baslangic": _tarih_tr(baslangic), "bitis": _tarih_tr(bitis),
                "gun_farki": fark, "hafta": abs(fark) // 7, "artan_gun": abs(fark) % 7,
                "bitis_gunu": _TARIH_GUNLER[bitis.weekday()],
            }, []
        if islem == "ekle":
            if arg.get("gun") is None:
                return _hata("Gün eklemek için gun alanı gerekli.")
            gun, hata = _tam_sayi(arg.get("gun"), -36500, 36500, "Gün")
            if hata:
                return _hata(hata)
            sonuc = baslangic + timedelta(days=gun)
            if not 1900 <= sonuc.year <= 2200:
                return _hata("Sonuç yılı 1900 ile 2200 arasında olmalı.")
            return {
                "islem": islem, "baslangic": _tarih_tr(baslangic), "gun": gun,
                "sonuc": _tarih_tr(sonuc), "sonuc_iso": sonuc.isoformat(),
            }, []
        return {
            "islem": islem, "tarih": _tarih_tr(baslangic),
            "haftanin_gunu": _TARIH_GUNLER[baslangic.weekday()],
            "hafta_sonu": baslangic.weekday() >= 5, "yilin_gunu": baslangic.timetuple().tm_yday,
        }, []
    except ValueError as ex:
        return _hata(str(ex))
    except Exception:  # noqa: BLE001
        return _hata("Tarih hesaplanamadı.")


def _para_birimi(deger, ad):
    ham = str(deger or "").strip()
    norm = _birim_norm(ham)
    if norm in ("altin", "gram altin", "bitcoin", "btc"):
        raise ValueError("Altın ve kripto fiyatı veremiyorum; yalnız döviz kuru.")
    if norm in ("ruble", "rus rublesi", "rub"):
        raise ValueError("Bu para birimi desteklenmiyor.")
    if norm in _PARA_ADLARI:
        return _PARA_ADLARI[norm]
    if re.fullmatch(r"[A-Za-z]{3}", ham):
        return ham.upper()
    raise ValueError(f"{ad} para birimi tanınmadı.")


def _doviz_kuru(arg, _baglam):
    try:
        kaynak = _para_birimi(arg.get("kaynak"), "Kaynak")
        hedef = _para_birimi(arg.get("hedef") or "TRY", "Hedef")
        ham_miktar = arg.get("miktar")
        if ham_miktar is None:
            miktar = 1
        elif isinstance(ham_miktar, bool):
            return _hata("Miktar 0'dan büyük ve en fazla 1000000000 olmalı.")
        else:
            try:
                miktar = float(ham_miktar)
            except (TypeError, ValueError):
                return _hata("Miktar sayı olmalı.")
        if not math.isfinite(miktar) or not 0 < miktar <= 1e9:
            return _hata("Miktar 0'dan büyük ve en fazla 1000000000 olmalı.")
        if kaynak == hedef:
            return {
                "kaynak": kaynak, "hedef": hedef, "miktar": miktar, "kur": 1.0,
                "sonuc": round(miktar, 2), "tarih": dogru_saat.simdi().date().isoformat(), "not": _DOVIZ_NOT,
            }, []
        anahtar = f"doviz:{kaynak}:{hedef}"
        kayit = _arama_oku(anahtar, ayarlar.DOVIZ_ONBELLEK_SN)
        if kayit is None:
            url = _DOVIZ_URL + "?" + urlencode({"base": kaynak, "symbols": hedef})
            try:
                veri = _http_json(url, ayarlar.DOVIZ_ZAMAN_ASIMI)
                kur = float((veri or {}).get("rates", {})[hedef])
                tarih = str((veri or {}).get("date") or "")
                if not math.isfinite(kur) or kur <= 0 or not tarih:
                    raise ValueError("kur")
                kayit = {"kur": kur, "tarih": tarih}
                _arama_yaz(anahtar, kayit)
            except Exception:  # noqa: BLE001
                return _hata("Kur bilgisi alınamadı.")
        kur = round(float(kayit["kur"]), 4)
        return {
            "kaynak": kaynak, "hedef": hedef, "miktar": miktar, "kur": kur,
            "sonuc": round(miktar * float(kayit["kur"]), 2),
            "tarih": str(kayit["tarih"]), "not": _DOVIZ_NOT,
        }, []
    except ValueError as ex:
        return _hata(str(ex))
    except Exception:  # noqa: BLE001
        return _hata("Kur bilgisi alınamadı.")


def _yerel_ofset_sn():
    fark = datetime.now().astimezone().utcoffset()
    return fark.total_seconds() if fark is not None else 0.0


def _dunya_saati(arg, _baglam):
    try:
        sehir = _kisa(arg.get("sehir"), 100)
        if not sehir:
            return _hata("Şehir bulunamadı.")
        kayit = _arama_oku(f"dunya:{_birim_norm(sehir)}", ayarlar.DUNYA_SAATI_ONBELLEK_SN)
        if kayit is None:
            try:
                konum = _http_json(_hava_url_konum(sehir), ayarlar.HAVA_ZAMAN_ASIMI)
                sonuclar = (konum or {}).get("results") or []
                if not sonuclar:
                    return _hata("Şehir bulunamadı.")
                ilk = sonuclar[0]
                url = _TAHMIN_URL + "?" + urlencode({
                    "latitude": ilk["latitude"], "longitude": ilk["longitude"],
                    "current": "temperature_2m", "timezone": "auto",
                })
                tahmin = _http_json(url, ayarlar.HAVA_ZAMAN_ASIMI)
                ofset = float(tahmin["utc_offset_seconds"])
                if not math.isfinite(ofset):
                    raise ValueError("ofset")
                kayit = {
                    "sehir": str(ilk.get("name") or sehir), "ulke": str(ilk.get("country") or ""),
                    "ofset": ofset, "saat_dilimi": str(tahmin.get("timezone") or ""),
                }
                if not kayit["saat_dilimi"]:
                    raise ValueError("saat dilimi")
                _arama_yaz(f"dunya:{_birim_norm(sehir)}", kayit)
            except Exception:  # noqa: BLE001
                return _hata("Saat bilgisi alınamadı.")
        ofset = float(kayit["ofset"])
        uzak_zaman = dogru_saat.simdi(timezone.utc).replace(tzinfo=None) + timedelta(seconds=ofset)
        fark = round((ofset - _yerel_ofset_sn()) / 1800.0) / 2.0
        return {
            "sehir": str(kayit["sehir"]), "ulke": str(kayit["ulke"]),
            "saat": uzak_zaman.strftime("%H:%M"), "tarih": _tarih_tr(uzak_zaman.date()),
            "saat_dilimi": str(kayit["saat_dilimi"]), "fark_saat": _onda(fark, 1),
        }, []
    except Exception:  # noqa: BLE001
        return _hata("Saat bilgisi alınamadı.")


_ALARM_EN_UZUN_SN = 48 * 3600
_MELODILER = {"dogum_gunu": 10, "kucuk_yildiz": 13, "ninni": 14, "neseli": 6}   # karttaki notaların süresi (sn)


def _alarm_kur(arg, baglam, simdi=None):
    """Yetenek bildirilmişse köprüye kaydet, eski kartta geçici sayaç kullan."""
    her_gun = arg.get("her_gun")
    if her_gun is not None and type(her_gun) is not bool:
        return _hata("Tekrar bilgisi geçersiz.")
    if baglam.get("kalici_alarm"):
        try:
            alarm = alarmlar.kur(arg.get("saat"), arg.get("yarin"), her_gun is True, simdi,
                                 mesaj=_kisa(arg.get("mesaj"), alarmlar.MESAJ_EN_UZUN) or None)
        except ValueError as ex:
            return _hata(str(ex))
        return {"tamam": True, "kalici": True, "alarm": alarm,
                "metin": alarmlar.alarm_metni(alarm["saat"], alarm.get("mesaj")),
                "not": "Robot kapansa da alarm silinmez. Zamanı gelince zil çalar (Buton 1 susturur), "
                       "sonra mesajı söyler."}, []
    if her_gun:
        return _hata("Robot günlük alarmı desteklemiyor.")
    if _sayac_dolu(baglam):
        return _hata(f"En fazla {int(ayarlar.SAYAC_MAX)} sayaç aynı anda çalışabilir.")
    simdi = simdi or dogru_saat.simdi()
    try:
        hedef = alarmlar.hedef_saat(arg.get("saat"), arg.get("yarin"), simdi)
    except ValueError as ex:
        return _hata(str(ex))
    saat, dakika = hedef.hour, hedef.minute
    sn = int(round((hedef - simdi).total_seconds()))
    if sn < 30:
        return _hata("Alarm en az 30 saniye sonrası için kurulabilir.")
    if sn > _ALARM_EN_UZUN_SN:
        return _hata("Alarm en fazla 48 saat sonrası için kurulabilir.")
    mesaj = _kisa(arg.get("mesaj"), 160)
    if not mesaj:
        mesaj = "Günaydın, kalkma vakti!" if 4 <= saat < 11 else "Alarm zamanı geldi!"
    metin = _bayt_kirp(f"Saat {saat:02d}:{dakika:02d}. {mesaj}")
    gun = "bugün" if hedef.date() == simdi.date() else "yarın"
    eylem = {"tur": "hatirlatma", "sn": sn, "metin": metin}
    return {"tamam": True, "saat": f"{saat:02d}:{dakika:02d}", "gun": gun, "kalan_dk": round(sn / 60),
            "metin": metin, "not": "Robot kapanırsa ya da yeniden başlarsa alarm silinir."}, [eylem]


def _sarki_soyle(arg, _baglam):
    ad = arg.get("ad") or "neseli"
    if not isinstance(ad, str) or ad not in _MELODILER:
        return _hata("Şarkı adı dogum_gunu, kucuk_yildiz, ninni ya da neseli olmalı.")
    return {"tamam": True, "ad": ad, "sure_sn": _MELODILER[ad]}, [{"tur": "melodi", "ad": ad}]


def _gunun_ozeti(_arg, baglam):
    simdi = dogru_saat.simdi()
    sonuc = {
        "tarih": _tarih_tr(simdi.date()), "saat": simdi.strftime("%H:%M"),
        "hava": {"hata": "Hava durumu alınamadı."},
        "yapilacaklar": {"sayi": 0, "ilk": []}, "sayaclar": [],
    }
    try:
        hava, _eylemler = _hava_durumu({"sehir": None}, baglam)
        if isinstance(hava, dict):
            sonuc["hava"] = hava
    except Exception:  # noqa: BLE001
        pass
    try:
        with _yapilacak_kilit:
            maddeler = _yapilacak_oku()
        sonuc["yapilacaklar"] = {
            "sayi": len(maddeler), "ilk": [str(m["metin"]) for m in maddeler[:3]],
        }
    except Exception:  # noqa: BLE001
        pass
    try:
        sayaclar = []
        for sayac in _sayaclar(baglam):
            kalan = float(sayac.get("kalan_sn", 0))
            if not math.isfinite(kalan):
                continue
            sayaclar.append({"tur": str(sayac.get("tur") or ""),
                             "kalan_dk": max(0, int(math.ceil(kalan / 60.0)))})
        sonuc["sayaclar"] = sayaclar
    except Exception:  # noqa: BLE001
        pass
    return sonuc, []


# --------------------------------------------------------------------------
# Dağıtıcı
# --------------------------------------------------------------------------
_ARAC_FN = {
    "hava_durumu": _hava_durumu,
    "zamanlayici_kur": _zamanlayici_kur,
    "pomodoro_baslat": _pomodoro_baslat,
    "hatirlatici_kur": _hatirlatici_kur,
    "sayac_iptal": _sayac_iptal,
    "sayac_ekrani": _sayac_ekrani,
    "yapilacak_ekle": _yapilacak_ekle,
    "yapilacaklari_listele": _yapilacaklari_listele,
    "yapilacak_tamamla": _yapilacak_tamamla,
    "yapilacaklari_temizle": _yapilacaklari_temizle,
    "hesapla": _hesapla,
    "birim_cevir": _birim_cevir,
    "vikipedi_ara": _vikipedi_ara,
    "haber_ara": _haber_ara,
    "zar_at": _zar_at,
    "yazi_tura": _yazi_tura,
    "tas_kagit_makas": _tas_kagit_makas,
    "tarih_hesapla": _tarih_hesapla,
    "doviz_kuru": _doviz_kuru,
    "dunya_saati": _dunya_saati,
    "gunun_ozeti": _gunun_ozeti,
    "alarm_kur": _alarm_kur,
    "sarki_soyle": _sarki_soyle,
}


def arac_calistir(ad, argumanlar_json, baglam=None):
    """(sonuc_dict, eylemler_list). Bilinmeyen araç ve bozuk JSON hata döner, fırlatmaz."""
    try:
        if isinstance(argumanlar_json, str):
            arg = json.loads(argumanlar_json) if argumanlar_json.strip() else {}
        elif argumanlar_json is None:
            arg = {}
        elif isinstance(argumanlar_json, dict):
            arg = argumanlar_json
        else:
            return {"hata": "Argümanlar geçersiz."}, []
        if not isinstance(arg, dict):
            return {"hata": "Argümanlar nesne olmalı."}, []
        fn = _ARAC_FN.get(ad)
        if fn is None:
            return {"hata": f"Bilinmeyen araç: {ad}"}, []
        sonuc, eylemler = fn(arg, baglam or {})
        if not isinstance(sonuc, dict):
            return {"hata": "Araç sonuç vermedi."}, []
        eylemler = [e for e in (eylemler or []) if isinstance(e, dict)]
        return sonuc, eylemler
    except Exception:  # noqa: BLE001
        return {"hata": "Araç çalışmadı."}, []
