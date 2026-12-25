# -*- coding: utf-8 -*-
"""
T15 dayanıklılık aracı (30 dk): soru yanıtlarını, robot durumunu ve ara komutların teslimini sınar.

  python araclar/dayaniklilik.py --deneme     : kuru çalışma (1 soru, 30 sn)
  python araclar/dayaniklilik.py              : gerçek koşu (30 dk, 2 dk'da bir soru; ~15-20 sent)

Eşleştirme anahtarı kayitlar/uygulama_anahtari.txt dosyasından okunur ve asla yazdırılmaz.
Yalnızca standart kütüphane kullanır.
"""
import argparse
import csv
import json
import re
import sys
import time
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timedelta
from pathlib import Path

PROJE_KOK = Path(__file__).resolve().parent.parent

SORULAR = [
    "Merhaba Pıtırcık, kendini kısaca tanıtır mısın?",
    "Bugün Bartın'da hava nasıl?",
    "348 çarpı 27 kaç eder?",
    "15 inç kaç santimetre eder?",
    "2026 yılının sonuna kaç gün kaldı?",
    "10 dolar kaç Türk lirası ediyor?",
    "Tokyo'da şu an saat kaç?",
    "PWM sinyali ne işe yarar, tek cümleyle anlat.",
    "Alan Turing kimdir, kısaca anlat.",
    "1 dakikalık deneme zamanlayıcısı kur.",
    "Bir zar atar mısın?",
    "Bugün günün özetini verir misin?",
    "Taş kâğıt makas oynayalım, ben taş!",
    "Teknoloji dünyasında son haberler neler?",
    "Az önce bana hangi konuda haber verdin ve şu an ruh hâlin nasıl?",
]

ARA_KOMUTLAR = [
    (3, 50.0, {"ad": "bulanik", "s": 8, "h": 0, "i": 5}),
    (6, 50.0, {"ad": "yuz", "deger": "happy"}),
    (9, 50.0, {"ad": "yuz", "deger": "surprised"}),
    (13, 50.0, {"ad": "yuz", "deger": "idle"}),
]

CSV_ALANLAR = ["zaman", "gecen_sn", "cevrimici", "durum", "heap", "rssi", "uptime_sn",
               "son_gorulme_sn", "soru_no", "olay"]

HEAP_MIN_ESIK = 100_000
HEAP_DUSUS_ESIK = 20_000
CEVRIMICI_ESIK = 0.90
ERISIM_SESSIZ_ESIK_SN = 35.0
SESSIZLIK_TAVAN_SN = 60.0
TESLIM_TAVAN_SN = 35.0  # Köprünün 30 saniyelik komut ömrü ve yoklama payı.
TESLIM_BITIS_DURUMLARI = {"uygulandi", "reddedildi", "baglanti_degisti", "zaman_asimi"}


# --------------------------------------------------------------------------
# Saf fonksiyonlar (testlenir)
# --------------------------------------------------------------------------
def anahtar_oku(kok=None, *, kayit_klasoru=None):
    """Eşleştirme anahtarı; yoksa/okunamazsa ''. Değer asla yazdırılmaz."""
    kok = PROJE_KOK if kok is None else kok
    try:
        klasor = Path(kayit_klasoru) if kayit_klasoru else Path(kok) / "kayitlar"
        return (klasor / "uygulama_anahtari.txt").read_text(encoding="ascii").strip()
    except (OSError, UnicodeDecodeError):
        return ""


def jsonl_satir_sayisi(kayit_klasoru, gun):
    yol = Path(kayit_klasoru) / f"sorular_{gun:%Y-%m-%d}.jsonl"
    try:
        with open(yol, "r", encoding="utf-8") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def jsonl_yeni_kayitlar(kayit_klasoru, bas_tarih, bitis_tarih, bas_satirlar):
    """Koşu sırasında JSONL'e eklenen kayıtlar. bas_satirlar: {gün(date): başlangıç satır sayısı}."""
    sonuc = []
    gun = bas_tarih
    while gun <= bitis_tarih:
        yol = Path(kayit_klasoru) / f"sorular_{gun:%Y-%m-%d}.jsonl"
        atla = int(bas_satirlar.get(gun, 0))
        try:
            with open(yol, "r", encoding="utf-8") as f:
                for i, satir in enumerate(f):
                    if i < atla:
                        continue
                    satir = satir.strip()
                    if not satir:
                        continue
                    try:
                        k = json.loads(satir)
                    except ValueError:
                        continue
                    if isinstance(k, dict):
                        sonuc.append(k)
        except OSError:
            pass
        gun += timedelta(days=1)
    return sonuc


def test_kayitlarini_sec(kayitlar, kabul_edilen_sorular):
    """Ses üreten en fazla bir yanıtı komutla eşleştir, anonsları ayrı tut."""
    kalan = Counter(soru.strip() for soru in kabul_edilen_sorular)
    secilen = []
    for kayit in kayitlar:
        ham = kayit.get("duyulan")
        if not kayit.get("cevap") or not isinstance(ham, str):
            continue
        modeller = kayit.get("modeller")
        if isinstance(modeller, dict) and modeller.get("tts") == "yok":
            continue
        soru = ham.strip()
        if not soru:
            secilen.append(dict(kayit, duyulan=""))
        elif kalan[soru] > 0:
            kalan[soru] -= 1
            secilen.append(kayit)
    return secilen


def ozet_hesapla(ornekler, gonderilen, yeni_jsonl):
    """ornekler: [{'cevrimici','heap','rssi','uptime_sn'}...] (sırayla). Döner: özet sözlüğü."""
    yeniden = 0
    onceki = None
    for o in ornekler:
        up = o.get("uptime_sn")
        if isinstance(up, (int, float)):
            if onceki is not None and up < onceki:
                yeniden += 1
            onceki = up
    heaps = [o["heap"] for o in ornekler if isinstance(o.get("heap"), (int, float))]
    rssiler = [o["rssi"] for o in ornekler if isinstance(o.get("rssi"), (int, float))]
    cevrimici = [1 if o.get("cevrimici") else 0 for o in ornekler]
    erisim = [
        1 if (o.get("cevrimici") or (isinstance(o.get("son_gorulme_sn"), (int, float))
                                     and float(o["son_gorulme_sn"]) < ERISIM_SESSIZ_ESIK_SN)) else 0
        for o in ornekler
    ]
    sessizler = [float(o["son_gorulme_sn"]) for o in ornekler if isinstance(o.get("son_gorulme_sn"), (int, float))]
    ilk_sesler = []
    cevaplanan = 0
    anons_sayisi = 0
    for k in yeni_jsonl:
        if not k.get("cevap"):
            continue
        if "duyulan" in k and k.get("duyulan") == "":
            anons_sayisi += 1
            continue
        cevaplanan += 1
        s = k.get("sureler") if isinstance(k.get("sureler"), dict) else {}
        v = s.get("ilk_ses", s.get("toplam"))
        if isinstance(v, (int, float)):
            ilk_sesler.append(float(v))
    return {
        "ornek_sayisi": len(ornekler),
        "yeniden_baslama": yeniden,
        "heap_bas": heaps[0] if heaps else None,
        "heap_min": min(heaps) if heaps else None,
        "heap_son": heaps[-1] if heaps else None,
        "rssi_min": min(rssiler) if rssiler else None,
        "rssi_ort": round(sum(rssiler) / len(rssiler), 1) if rssiler else None,
        "rssi_max": max(rssiler) if rssiler else None,
        "cevrimici_oran": round(sum(cevrimici) / len(cevrimici), 3) if cevrimici else 0.0,
        "erisim_oran": round(sum(erisim) / len(erisim), 3) if erisim else 0.0,
        "en_uzun_sessizlik_sn": round(max(sessizler), 1) if sessizler else None,
        "gonderilen": int(gonderilen),
        "cevaplanan": cevaplanan,
        "anons_sayisi": anons_sayisi,
        "ilk_ses_ort": round(sum(ilk_sesler) / len(ilk_sesler), 2) if ilk_sesler else None,
        "ilk_ses_min": round(min(ilk_sesler), 2) if ilk_sesler else None,
        "ilk_ses_max": round(max(ilk_sesler), 2) if ilk_sesler else None,
    }


def t15_karar(ozet, hedef_soru):
    """(pass_mi, nedenler). PASS: çökme yok, çevrimiçi ≥ %90, soruların çoğu cevaplandı, heap sabit."""
    nedenler = []
    if ozet["yeniden_baslama"] != 0:
        nedenler.append(f"robot {ozet['yeniden_baslama']} kez yeniden basladi")
    erisim_oran = ozet.get("erisim_oran", ozet["cevrimici_oran"])
    if erisim_oran < CEVRIMICI_ESIK:
        nedenler.append(f"erisim orani dusuk (%{erisim_oran * 100:.0f})")
    if ozet.get("en_uzun_sessizlik_sn") is not None and ozet["en_uzun_sessizlik_sn"] > SESSIZLIK_TAVAN_SN:
        nedenler.append(f"robot 60 sn'den uzun sessiz kaldi ({ozet['en_uzun_sessizlik_sn']} sn)")
    gerekli = hedef_soru if hedef_soru <= 3 else hedef_soru - 1
    if ozet["cevaplanan"] < gerekli:
        nedenler.append(f"cevaplanan soru az ({ozet['cevaplanan']}/{hedef_soru}, en az {gerekli} gerekli)")
    if ozet["heap_min"] is None:
        nedenler.append("heap olcumu yok")
    else:
        if ozet["heap_min"] < HEAP_MIN_ESIK:
            nedenler.append(f"heap cok dustu (en dusuk {ozet['heap_min']})")
        if ozet["heap_bas"] - ozet["heap_son"] > HEAP_DUSUS_ESIK:
            nedenler.append(f"heap suzuntusu ({ozet['heap_bas']} -> {ozet['heap_son']})")
    return (not nedenler), nedenler


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------
class Istemci:
    def __init__(self, url, anahtar):
        self.url = url.rstrip("/")
        self.anahtar = anahtar

    def _istek(self, yol, govde=None, zaman_asimi=5.0):
        veri = None if govde is None else json.dumps(govde, ensure_ascii=False).encode("utf-8")
        istek = urllib.request.Request(self.url + yol, data=veri,
                                       method="POST" if govde is not None else "GET")
        istek.add_header("X-Uygulama-Anahtari", self.anahtar)
        if veri is not None:
            istek.add_header("Content-Type", "application/json; charset=utf-8")
        try:
            with urllib.request.urlopen(istek, timeout=zaman_asimi) as r:
                return r.status, json.loads(r.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as e:
            try:
                return e.code, json.loads(e.read().decode("utf-8") or "{}")
            except ValueError:
                return e.code, {}
        except (urllib.error.URLError, OSError, ValueError):
            return 0, {}

    def durum(self):
        return self._istek("/uygulama/durum")

    def sor(self, metin):
        return self._istek("/uygulama/sor", {"metin": metin})

    def komut(self, govde):
        return self._istek("/uygulama/komut", govde)

    def teslim_durumu(self, kimlik):
        kod, cevap = self._istek(f"/uygulama/teslim/{kimlik}", zaman_asimi=1.0)
        if kod == 200 and isinstance(cevap, dict):
            durum = cevap.get("durum")
            if isinstance(durum, str) and durum in TESLIM_BITIS_DURUMLARI:
                return durum
        if kod in (401, 403, 404):
            return f"onay_http_{kod}"
        return None


def durum_satiri(kod, d):
    """/uygulama/durum cevabından CSV örneği."""
    r = d.get("robot") if isinstance(d, dict) and isinstance(d.get("robot"), dict) else {}
    return {
        "cevrimici": bool(kod == 200 and r.get("cevrimici")),
        "durum": r.get("durum", ""), "heap": r.get("heap"), "rssi": r.get("rssi"),
        "uptime_sn": r.get("uptime_sn"), "son_gorulme_sn": r.get("son_gorulme_sn"),
    }


# --------------------------------------------------------------------------
# Koşu
# --------------------------------------------------------------------------
def kos(a):
    anahtar = anahtar_oku(kayit_klasoru=a.kayit_klasoru)
    if not anahtar:
        print("HATA: kayitlar/uygulama_anahtari.txt bulunamadi (kopru bir kez acilmali).")
        return 2
    ist = Istemci(a.url, anahtar)
    kod, d = 0, {}
    for _ in range(3):
        kod, d = ist.durum()
        if kod == 200 and durum_satiri(kod, d)["cevrimici"]:
            break
        time.sleep(3.0)
    if kod != 200:
        print(f"HATA: kopru /uygulama/durum cevap vermedi (HTTP {kod}). Kopru acik mi?", flush=True)
        return 2
    if not durum_satiri(kod, d)["cevrimici"]:
        print("HATA: robot cevrimdisi gorunuyor (nabiz yok).", flush=True)
        return 2

    kayit = Path(a.kayit_klasoru)
    kayit.mkdir(parents=True, exist_ok=True)
    bas_zaman = datetime.now()
    bas_gun = bas_zaman.date()
    # Köprü günlüğü internetten denetlenen tarihle yazar; laptop saati yanlışsa bir gün oynayabilir.
    bir_gun = timedelta(days=1)
    bas_satirlar = {gun: jsonl_satir_sayisi(kayit, gun) for gun in (bas_gun - bir_gun, bas_gun, bas_gun + bir_gun)}
    csv_yol = kayit / f"dayaniklilik_{bas_zaman:%Y%m%d_%H%M%S}.csv"

    toplam_sn = a.sure_dk * 60.0
    hedef_soru = a.soru_sayisi
    ornekler, gonderilen = [], 0
    kabul_edilen_sorular = []
    ara_plan = [adim for adim in ARA_KOMUTLAR if adim[0] <= hedef_soru] if a.sure_dk >= 5.0 and not a.deneme else []
    ara_giden, ara_bekleyen, ara_sonuclar = set(), {}, Counter()
    son_soru_gecen = -1.0
    t0 = time.monotonic()
    sonraki_ornek = 0.0
    sonraki_soru = 2.0
    sonraki_teslim = 0.0
    print(f"T15 basladi: sure {a.sure_dk:g} dk, {hedef_soru} soru, ornek {a.ornek_aralik_sn:g} sn. CSV: {csv_yol.name}", flush=True)
    with open(csv_yol, "w", newline="", encoding="utf-8") as f:
        yazar = csv.DictWriter(f, fieldnames=CSV_ALANLAR)
        yazar.writeheader()

        def yaz(olay, soru_no="", **ek):
            satir = {"zaman": datetime.now().isoformat(timespec="seconds"),
                     "gecen_sn": round(time.monotonic() - t0, 1), "soru_no": soru_no, "olay": olay}
            satir.update(ek)
            yazar.writerow({k: satir.get(k, "") for k in CSV_ALANLAR})
            f.flush()

        while True:
            gecen = time.monotonic() - t0
            if gecen >= toplam_sn:
                break
            if gecen >= sonraki_ornek:
                sonraki_ornek = gecen + a.ornek_aralik_sn
                kod, d = ist.durum()
                o = durum_satiri(kod, d)
                olay = "ornek"
                if ornekler and isinstance(o["uptime_sn"], (int, float)):
                    onceki = next((x["uptime_sn"] for x in reversed(ornekler)
                                   if isinstance(x.get("uptime_sn"), (int, float))), None)
                    if onceki is not None and o["uptime_sn"] < onceki:
                        olay = "yeniden_baslama"
                ornekler.append(o)
                yaz(olay, **o)
            if gonderilen < hedef_soru and gecen >= sonraki_soru:
                sonraki_soru = gecen + a.soru_aralik_sn
                soru = SORULAR[gonderilen % len(SORULAR)]
                sonuc_kod = 0
                for deneme in range(6):
                    sonuc_kod, _ = ist.sor(soru)
                    if sonuc_kod not in (409, 503):
                        break
                    time.sleep(4.0)
                gonderilen += 1
                son_soru_gecen = gecen
                if sonuc_kod == 200:
                    kabul_edilen_sorular.append(soru)
                yaz("soru_gonderildi" if sonuc_kod == 200 else f"soru_hata_{sonuc_kod}", gonderilen)
                print(f"  [{gecen / 60:5.1f} dk] soru {gonderilen}/{hedef_soru}: HTTP {sonuc_kod}", flush=True)
            if ara_bekleyen and gecen >= sonraki_teslim:
                sonraki_teslim = gecen + 2.0
                for kimlik, (sno, bitis) in list(ara_bekleyen.items()):
                    sonuc = ist.teslim_durumu(kimlik)
                    if sonuc is None and time.monotonic() >= bitis:
                        sonuc = "onay_alinamadi"
                    if sonuc:
                        del ara_bekleyen[kimlik]
                        ara_sonuclar[sonuc] += 1
                        yaz(f"ara_komut_{sonuc}", sno)
            for idx, (sno, gecikme, govde) in enumerate(ara_plan):
                etkin_gecikme = min(gecikme, a.soru_aralik_sn * 0.55)
                if idx not in ara_giden and gonderilen == sno and son_soru_gecen >= 0 and (gecen - son_soru_gecen) >= etkin_gecikme:
                    ara_giden.add(idx)
                    kkod, cevap = ist.komut(govde)
                    kimlik = cevap.get("teslim_id") if isinstance(cevap, dict) else None
                    if kkod != 200 or not isinstance(cevap, dict) or cevap.get("ok") is not True:
                        sonuc = f"istek_http_{kkod}"
                    elif isinstance(kimlik, str) and re.fullmatch(r"[0-9a-f]{16}", kimlik):
                        ara_bekleyen[kimlik] = (sno, time.monotonic() + TESLIM_TAVAN_SN)
                        sonuc = "bekliyor"
                    else:
                        sonuc = "eski_protokol" if "teslim_id" not in cevap else "gecersiz_onay_kimligi"
                    if sonuc != "bekliyor":
                        ara_sonuclar[sonuc] += 1
                    yaz(f"ara_komut_{sonuc}", sno)
                    print(f"  [{gecen / 60:5.1f} dk] ara komut ({govde['ad']}): {sonuc}", flush=True)
            time.sleep(0.5)
            # Son soru gittiyse ve süre uzunsa cevap bekleme payı (en fazla 30 sn) süre içinde zaten örneklenir.
        for sno, _ in ara_bekleyen.values():
            ara_sonuclar["onay_alinamadi"] += 1
            yaz("ara_komut_onay_alinamadi", sno)
        for idx, (sno, _, _) in enumerate(ara_plan):
            if idx not in ara_giden:
                ara_sonuclar["gonderilmedi"] += 1
                yaz("ara_komut_gonderilmedi", sno)
        yaz("test_bitti")

    bitis_gun = datetime.now().date()
    yeni = test_kayitlarini_sec(jsonl_yeni_kayitlar(kayit, bas_gun - bir_gun, bitis_gun + bir_gun, bas_satirlar), kabul_edilen_sorular)
    ozet = ozet_hesapla(ornekler, gonderilen, yeni)
    _, nedenler = t15_karar(ozet, hedef_soru)
    for durum, sayi in ara_sonuclar.items():
        if durum not in ("uygulandi", "eski_protokol"):
            nedenler.append(f"ara komut {durum}: {sayi}")
    gecti = not nedenler

    print("\n--- T15 OZET ---", flush=True)
    print(f"Yeniden baslama : {ozet['yeniden_baslama']}", flush=True)
    print(f"Heap (bas/min/son): {ozet['heap_bas']} / {ozet['heap_min']} / {ozet['heap_son']}", flush=True)
    print(f"RSSI (min/ort/max): {ozet['rssi_min']} / {ozet['rssi_ort']} / {ozet['rssi_max']}", flush=True)
    print(f"Erisim orani (<35 sn) : %{ozet.get('erisim_oran', ozet['cevrimici_oran']) * 100:.0f}", flush=True)
    print(f"En uzun nabiz araligi (sn): {ozet.get('en_uzun_sessizlik_sn')}", flush=True)
    print(f"Koprunun cevrimici bayragi : %{ozet['cevrimici_oran'] * 100:.0f}", flush=True)
    print(f"Soru            : gonderilen {ozet['gonderilen']}, cevaplanan {ozet['cevaplanan']}, anons (/soyle) {ozet.get('anons_sayisi', 0)}", flush=True)
    if ara_plan:
        print(f"Ara komut robot onayi: {ara_sonuclar['uygulandi']}/{len(ara_plan)}", flush=True)
        if ara_sonuclar["eski_protokol"]:
            print(f"Eski protokol, uygulama onayi yok: {ara_sonuclar['eski_protokol']}", flush=True)
    print(f"Ilk ses (sn)    : ort {ozet['ilk_ses_ort']}, min {ozet['ilk_ses_min']}, max {ozet['ilk_ses_max']}", flush=True)
    soru_kayitlari = [k for k in yeni if k.get("cevap") and not ("duyulan" in k and k.get("duyulan") == "")]
    if soru_kayitlari:
        print("\n# | duygu | jest | sure(sn) | eylem | soru", flush=True)
        for idx, k in enumerate(soru_kayitlari, 1):
            sr = k.get("sureler") if isinstance(k.get("sureler"), dict) else {}
            sn = sr.get("ilk_ses", sr.get("toplam", "-"))
            ey = ",".join(str(e.get("tur", "")) for e in (k.get("eylemler") or []) if isinstance(e, dict)) or "-"
            duy = str(k.get("duyulan") or "")[:45]
            print(f"{idx} | {k.get('duygu', '-')} | {k.get('jest', '-')} | {sn} | {ey} | {duy}", flush=True)
    for n in nedenler:
        print(f"  ! {n}", flush=True)
    print("SONUC: T15 PASS" if gecti else "SONUC: T15 FAIL", flush=True)
    return 0 if gecti else 1


def main(argv=None):
    p = argparse.ArgumentParser(description="T15 dayaniklilik testi")
    p.add_argument("--deneme", action="store_true", help="kisa canli kosu: 1 soru, 36 sn")
    p.add_argument("--sure-dk", type=float, default=30.0)
    p.add_argument("--soru-aralik-sn", type=float, default=120.0)
    p.add_argument("--ornek-aralik-sn", type=float, default=10.0)
    p.add_argument("--soru-sayisi", type=int, default=15)
    p.add_argument("--url", default="http://127.0.0.1:5000")
    p.add_argument("--kayit-klasoru", default=str(PROJE_KOK / "kayitlar"))
    a = p.parse_args(argv)
    if a.deneme:
        a.sure_dk, a.soru_sayisi, a.ornek_aralik_sn = 0.6, 1, 5.0
    return kos(a)


if __name__ == "__main__":
    sys.exit(main())
