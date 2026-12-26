# -*- coding: utf-8 -*-
"""Yeni zekâ araçlarının çevrimdışı testleri. HTTP istekleri taklit edilir."""
import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ayarlar  # noqa: E402
import asistan_araclari as A  # noqa: E402

SONUCLAR = []


def kontrol(ad, kosul, ayrinti=""):
    SONUCLAR.append((ad, bool(kosul)))
    print(f"  [{'PASS' if kosul else 'FAIL'}] {ad}" + (f"  ({ayrinti})" if ayrinti else ""))
    return bool(kosul)


def arac(ad, **arg):
    sonuc, eylemler = A.arac_calistir(ad, arg, {})
    return sonuc, eylemler


def sema_testleri():
    print("\n== Araç şemaları ==")
    semalar = {s["function"]["name"]: s for s in A.ARAC_SEMALARI}
    for ad in ("tarih_hesapla", "doviz_kuru", "dunya_saati", "gunun_ozeti"):
        sema = semalar.get(ad)
        kontrol(f"{ad}: şema ve dağıtıcı kayıtlı", sema is not None and ad in A._ARAC_FN)
        if sema:
            parametre = sema["function"]["parameters"]
            kontrol(f"{ad}: strict şema alanları",
                    sema["function"]["strict"] is True and parametre["additionalProperties"] is False
                    and parametre["required"] == list(parametre["properties"]))


def tarih_testleri():
    print("\n== tarih_hesapla ==")
    r, e = arac("tarih_hesapla", islem="fark", tarih1="2028-02-28", tarih2="2028-03-01", gun=None)
    kontrol("Artık yılda fark 2 gün", e == [] and r.get("gun_farki") == 2
            and r.get("baslangic") == "28 Şubat 2028 Pazartesi"
            and r.get("bitis") == "1 Mart 2028 Çarşamba" and r.get("bitis_gunu") == "Çarşamba",
            str(r))
    kontrol("Fark hafta ve artan gün", arac("tarih_hesapla", islem="fark", tarih1="2026-12-01",
                                           tarih2="2026-12-20", gun=None)[0].get("hafta") == 2
            and arac("tarih_hesapla", islem="fark", tarih1="2026-12-01",
                     tarih2="2026-12-20", gun=None)[0].get("artan_gun") == 5)
    r, _ = arac("tarih_hesapla", islem="fark", tarih1="2027-01-15", tarih2="2026-12-15", gun=None)
    kontrol("Negatif fark mutlak hafta/artan gün kullanır", r.get("gun_farki") == -31
            and r.get("hafta") == 4 and r.get("artan_gun") == 3, str(r))
    r, _ = arac("tarih_hesapla", islem="ekle", tarih1="2026-12-31", tarih2=None, gun=1)
    kontrol("Pozitif gün ekleme", r.get("sonuc_iso") == "2027-01-01"
            and r.get("sonuc") == "1 Ocak 2027 Cuma" and r.get("gun") == 1, str(r))
    r, _ = arac("tarih_hesapla", islem="ekle", tarih1="2026-01-01", tarih2=None, gun=-1)
    kontrol("Negatif gün ekleme", r.get("sonuc_iso") == "2025-12-31", str(r))
    r, _ = arac("tarih_hesapla", islem="gun", tarih1="2026-12-08", tarih2=None, gun=None)
    kontrol("Haftanın günü ve yılın günü", r.get("haftanin_gunu") == "Salı"
            and r.get("hafta_sonu") is False and r.get("yilin_gunu") == 342, str(r))
    r, _ = arac("tarih_hesapla", islem="gun", tarih1="2026-12-13", tarih2=None, gun=None)
    kontrol("Hafta sonu doğru", r.get("haftanin_gunu") == "Pazar" and r.get("hafta_sonu") is True)
    kontrol("Bozuk tarih hatası", "hata" in arac("tarih_hesapla", islem="gun", tarih1="2026-02-30",
                                               tarih2=None, gun=None)[0])
    kontrol("Eksik tarih2 hatası", "hata" in arac("tarih_hesapla", islem="fark", tarih1="2026-12-08",
                                                 tarih2=None, gun=None)[0])
    kontrol("Aralık dışı yıl hatası", "hata" in arac("tarih_hesapla", islem="gun", tarih1="1899-12-31",
                                                    tarih2=None, gun=None)[0])
    r, e = A.arac_calistir("tarih_hesapla",
                           json.dumps({"islem": "fark", "tarih1": "2026-12-08",
                                       "tarih2": "2026-12-10", "gun": None}))
    kontrol("arac_calistir JSON çağrısı", e == [] and r.get("gun_farki") == 2, str(r))


def doviz_testleri():
    print("\n== doviz_kuru ==")
    A._arama_onbellek.clear()
    cagrilar = []

    def sahte_kur(url, zaman_asimi):
        cagrilar.append((url, zaman_asimi))
        from urllib.parse import parse_qs, urlparse
        q = parse_qs(urlparse(url).query)
        kaynak, hedef = q["base"][0], q["symbols"][0]
        if kaynak == "BOZ":
            raise TimeoutError("zaman aşımı")
        if kaynak == "HAT":
            return {"yanlis": True}
        oran = {"USD": 51.021, "EUR": 55.25, "TRY": 1.0}.get(kaynak)
        if oran is None or hedef != "TRY":
            return {"amount": 1.0, "base": kaynak, "date": "2026-12-07", "rates": {}}
        return {"amount": 1.0, "base": kaynak, "date": "2026-12-07", "rates": {"TRY": oran}}

    eski_http = A._http_json
    try:
        A._http_json = sahte_kur
        r, e = arac("doviz_kuru", kaynak="dolar", hedef=None, miktar=2.5)
        kontrol("Türkçe dolar -> USD ve çarpım/yuvarlama", e == [] and r.get("kaynak") == "USD"
                and r.get("hedef") == "TRY" and r.get("kur") == 51.021
                and r.get("sonuc") == 127.55 and r.get("tarih") == "2026-12-07", str(r))
        n = len(cagrilar)
        r, _ = arac("doviz_kuru", kaynak="USD", hedef="TRY", miktar=1)
        kontrol("Kur önbelleği ikinci çağrıda HTTP yapmaz", len(cagrilar) == n and r.get("kur") == 51.021)
        r, _ = arac("doviz_kuru", kaynak="avro", hedef=None, miktar=None)
        kontrol("Türkçe avro -> EUR", r.get("kaynak") == "EUR" and r.get("kur") == 55.25, str(r))
        r, _ = arac("doviz_kuru", kaynak="türk lirası", hedef="TRY", miktar=12.345)
        kontrol("Türk lirası -> TRY, aynı para biriminde istek yok", r.get("kaynak") == "TRY"
                and r.get("hedef") == "TRY" and r.get("kur") == 1.0 and r.get("sonuc") == 12.35, str(r))
        kontrol("URL base/symbols ve zaman aşımı doğru", cagrilar and all("base=" in u and "symbols=" in u
                and t == ayarlar.DOVIZ_ZAMAN_ASIMI for u, t in cagrilar), str(cagrilar[:2]))
        r, _ = arac("doviz_kuru", kaynak="altın", hedef=None, miktar=None)
        kontrol("Altın desteklenmiyor", r.get("hata") == "Altın ve kripto fiyatı veremiyorum; yalnız döviz kuru.")
        r, _ = arac("doviz_kuru", kaynak="ruble", hedef=None, miktar=None)
        kontrol("Ruble desteklenmiyor hatası", "hata" in r)
        r, _ = arac("doviz_kuru", kaynak="bilinmeyen", hedef=None, miktar=None)
        kontrol("Bilinmeyen para birimi hatası", "hata" in r)
        r, _ = arac("doviz_kuru", kaynak="ZZZ", hedef=None, miktar=None)
        kontrol("Kur bulunamazsa genel hata", r.get("hata") == "Kur bilgisi alınamadı.")
        r, _ = arac("doviz_kuru", kaynak="HAT", hedef=None, miktar=None)
        kontrol("Bozuk yanıt genel hata", r.get("hata") == "Kur bilgisi alınamadı.")
        r, _ = arac("doviz_kuru", kaynak="BOZ", hedef=None, miktar=None)
        kontrol("HTTP istisnası genel hata", r.get("hata") == "Kur bilgisi alınamadı.")
        kontrol("Geçersiz miktar hatası", "hata" in arac("doviz_kuru", kaynak="USD", hedef=None, miktar=0)[0]
                and "hata" in arac("doviz_kuru", kaynak="USD", hedef=None, miktar=1e10)[0])
    finally:
        A._http_json = eski_http
        A._arama_onbellek.clear()


def dunya_saati_testleri():
    print("\n== dunya_saati ==")
    A._arama_onbellek.clear()
    cagrilar = []

    def sahte_saat(url, zaman_asimi):
        cagrilar.append(url)
        if "geocoding-api.open-meteo.com" in url:
            if "Yokboyle" in url:
                return {"results": []}
            return {"results": [{"name": "Tokyo", "country": "Japonya",
                                 "latitude": 35.6895, "longitude": 139.6917}]}
        if "api.open-meteo.com/v1/forecast" in url:
            return {"utc_offset_seconds": 32400, "timezone": "Asia/Tokyo",
                    "current": {"temperature_2m": 10.0}}
        raise OSError("bilinmeyen URL")

    eski_http = A._http_json
    try:
        A._http_json = sahte_saat
        r, e = arac("dunya_saati", sehir="Tokyo")
        yerel_ofset = datetime.now().astimezone().utcoffset().total_seconds()
        beklenen_fark = round((32400 - yerel_ofset) / 1800.0) / 2.0
        kontrol("Saat, tarih ve şehir alanları", e == [] and r.get("sehir") == "Tokyo"
                and r.get("ulke") == "Japonya" and r.get("saat_dilimi") == "Asia/Tokyo"
                and len(r.get("saat", "")) == 5 and r.get("saat", "")[2] == ":"
                and r.get("saat", "").replace(":", "").isdigit() and "202" in r.get("tarih", ""), str(r))
        kontrol("Laptop ofsetine göre saat farkı", r.get("fark_saat") == beklenen_fark,
                f"beklenen {beklenen_fark}, gelen {r.get('fark_saat')}")
        n = len(cagrilar)
        r2, _ = arac("dunya_saati", sehir="Tokyo")
        kontrol("İkinci çağrıda geocoding ve forecast önbellekten", len(cagrilar) == n
                and r2.get("sehir") == "Tokyo")
        r, _ = arac("dunya_saati", sehir="Yokboyle")
        kontrol("Şehir yoksa Türkçe hata", r.get("hata") == "Şehir bulunamadı.")
    finally:
        A._http_json = eski_http
        A._arama_onbellek.clear()


def gunun_ozeti_testleri():
    print("\n== gunun_ozeti ==")
    A._hava_onbellek.clear()
    A._arama_onbellek.clear()
    eski_yol = ayarlar.YAPILACAKLAR_DOSYASI
    eski_http = A._http_json
    gecici = Path(tempfile.mkdtemp(prefix="pitircik_zeka_"))

    def sahte_hava(url, zaman_asimi):
        if "geocoding-api.open-meteo.com" in url:
            return {"results": [{"name": "Bartın", "country": "Türkiye",
                                 "latitude": 41.63, "longitude": 32.34}]}
        return {
            "current": {"temperature_2m": 12, "weather_code": 0,
                        "wind_speed_10m": 5, "relative_humidity_2m": 60},
            "daily": {"temperature_2m_max": [15, 14], "temperature_2m_min": [8, 7],
                      "precipitation_probability_max": [10, 20], "weather_code": [0, 1]},
        }

    try:
        ayarlar.YAPILACAKLAR_DOSYASI = gecici / "yapilacaklar.json"
        with open(ayarlar.YAPILACAKLAR_DOSYASI, "w", encoding="utf-8") as f:
            json.dump({"maddeler": [{"metin": f"Madde {i}", "tarih": "2026-12-08"}
                                    for i in range(1, 5)]}, f, ensure_ascii=False)
        A._http_json = sahte_hava
        baglam = {"sayaclar": [{"tur": "zamanlayici", "kalan_sn": 125},
                               {"tur": "pomodoro", "kalan_sn": 60}]}
        r, e = A.arac_calistir("gunun_ozeti", {}, baglam)
        kontrol("Özet tarih/saat ve eylemsiz sonuç", e == [] and len(r.get("saat", "")) == 5
                and "202" in r.get("tarih", ""), str(r)[:180])
        kontrol("Dört maddeden ilk üçü döner", r.get("yapilacaklar", {}).get("sayi") == 4
                and r.get("yapilacaklar", {}).get("ilk") == ["Madde 1", "Madde 2", "Madde 3"])
        kontrol("Sayaçlar dakikaya çevrilir", r.get("sayaclar") == [
            {"tur": "zamanlayici", "kalan_dk": 3}, {"tur": "pomodoro", "kalan_dk": 1}], str(r.get("sayaclar")))
        kontrol("Hava özete eklenir", r.get("hava", {}).get("sehir") == "Bartın")

        A._hava_onbellek.clear()

        def bozuk_hava(url, zaman_asimi):
            raise OSError("çevrimdışı")

        A._http_json = bozuk_hava
        r, e = A.arac_calistir("gunun_ozeti", {}, baglam)
        kontrol("Hava hatası diğer alanları bozmaz", e == [] and "hata" in r.get("hava", {})
                and r.get("yapilacaklar", {}).get("sayi") == 4 and len(r.get("sayaclar", [])) == 2
                and r.get("tarih") and r.get("saat"), str(r)[:180])
    finally:
        ayarlar.YAPILACAKLAR_DOSYASI = eski_yol
        A._http_json = eski_http
        A._hava_onbellek.clear()
        A._arama_onbellek.clear()
        try:
            os.remove(gecici / "yapilacaklar.json")
            os.rmdir(gecici)
        except OSError:
            pass


def talimat_testleri():
    print("\n== Sistem talimatı ==")
    metin = ayarlar.sistem_talimati_olustur(50, 50)
    for ad in ("tarih_hesapla", "doviz_kuru", "dunya_saati", "gunun_ozeti", "devam_dinle true"):
        kontrol(f"Talimatta '{ad}' geçiyor", ad in metin)


def alarm_sarki_testleri():
    print("\n== Saatli alarm ve şarkı ==")
    for ad in ("alarm_kur", "sarki_soyle"):
        kontrol(f"{ad}: şema ve dağıtıcı kayıtlı",
                ad in A._ARAC_FN and any(s["function"]["name"] == ad for s in A.ARAC_SEMALARI))
    aksam = datetime(2026, 12, 10, 22, 15, 0)
    sonuc, eylemler = A._alarm_kur({"saat": "08:00", "yarin": None, "mesaj": None}, {}, simdi=aksam)
    kontrol("akşam 08:00 -> yarın sabah, kalan doğru, hatırlatma eylemi",
            sonuc.get("gun") == "yarın" and eylemler and eylemler[0]["tur"] == "hatirlatma"
            and eylemler[0]["sn"] == (9 * 3600 + 45 * 60) and "Günaydın" in eylemler[0]["metin"]
            and eylemler[0]["metin"].startswith("Saat 08:00."), str(sonuc))
    sonuc, eylemler = A._alarm_kur({"saat": "23:30", "yarin": None, "mesaj": "ilaç zamanı"}, {}, simdi=aksam)
    kontrol("aynı gün ileri saat -> bugün, mesaj korunur",
            sonuc.get("gun") == "bugün" and eylemler[0]["sn"] == 75 * 60
            and eylemler[0]["metin"] == "Saat 23:30. ilaç zamanı", str(sonuc))
    sabah = datetime(2026, 12, 10, 9, 0, 0)
    sonuc, eylemler = A._alarm_kur({"saat": "15:00", "yarin": True, "mesaj": None}, {}, simdi=sabah)
    kontrol("'yarın 15:00' bugün ileride olsa da yarına kurulur",
            sonuc.get("gun") == "yarın" and eylemler[0]["sn"] == 30 * 3600, str(sonuc))
    kontrol("bozuk saat reddedilir",
            "hata" in A._alarm_kur({"saat": "25:00", "yarin": None, "mesaj": None}, {}, simdi=sabah)[0]
            and "hata" in A._alarm_kur({"saat": "sabah", "yarin": None, "mesaj": None}, {}, simdi=sabah)[0])
    kontrol("30 sn'den yakın alarm reddedilir",
            "hata" in A._alarm_kur({"saat": "09:00", "yarin": None, "mesaj": None}, {},
                                   simdi=datetime(2026, 12, 10, 8, 59, 45))[0])
    dolu = {"sayaclar": [{"tur": "zamanlayici", "kalan_sn": 60}] * int(ayarlar.SAYAC_MAX)}
    kontrol("sayaç tablosu doluysa alarm reddedilir",
            "hata" in A._alarm_kur({"saat": "08:00", "yarin": None, "mesaj": None}, dolu, simdi=aksam)[0])
    sonuc, eylemler = A.arac_calistir("sarki_soyle", {"ad": None}, {})
    kontrol("şarkı: ad yoksa neşeli, melodi eylemi", sonuc.get("ad") == "neseli"
            and eylemler == [{"tur": "melodi", "ad": "neseli"}])
    sonuc, eylemler = A.arac_calistir("sarki_soyle", {"ad": "dogum_gunu"}, {})
    kontrol("şarkı: doğum günü", eylemler == [{"tur": "melodi", "ad": "dogum_gunu"}])
    sonuc, eylemler = A.arac_calistir("sarki_soyle", {"ad": "bilinmeyen"}, {})
    kontrol("şarkı: bilinmeyen ad reddedilir", "hata" in sonuc and not eylemler)
    metin = ayarlar.SISTEM_TALIMATI_SABIT
    kontrol("talimat yeni araçları anlatıyor", "alarm_kur" in metin and "sarki_soyle" in metin)


def birim_testleri():
    for deger, kaynak, hedef, beklenen in [
        (1, "nautical mile", "km", 1.852),
        (1, "deniz mili", "m", 1852),
        (1852, "m", "deniz mili", 1),
        (10, "knot", "km/sa", 18.52),
        (20, "deniz mili", "km/sa", 37.04),
        (37.04, "km/sa", "deniz mili", 20),
        (1, "deniz mili/saat", "knot", 1),
    ]:
        r, _ = arac("birim_cevir", deger=deger, kaynak=kaynak, hedef=hedef)
        kontrol(f"{deger} {kaynak} -> {hedef}", r.get("deger") == beklenen, str(r))
    r, _ = arac("birim_cevir", deger=1, kaynak="nautical mile", hedef="knot")
    kontrol("Uzunluk hıza çevrilemez", "hata" in r)


def main():
    birim_testleri()
    alarm_sarki_testleri()
    sema_testleri()
    tarih_testleri()
    doviz_testleri()
    dunya_saati_testleri()
    gunun_ozeti_testleri()
    talimat_testleri()
    gecen = sum(1 for _ad, ok in SONUCLAR if ok)
    print(f"\nSONUC: {gecen}/{len(SONUCLAR)} PASS")
    return 0 if gecen == len(SONUCLAR) else 1


if __name__ == "__main__":
    raise SystemExit(main())
