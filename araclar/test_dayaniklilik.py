# -*- coding: utf-8 -*-
"""dayaniklilik.py çevrimdışı testleri (sahte yerel HTTP sunucusu; ağa/OpenAI'ye çıkmaz)."""
import io
import json
import os
import sys
import tempfile
import threading
from contextlib import redirect_stdout
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dayaniklilik as D  # noqa: E402

SONUCLAR = []
GIZLI = "TESTANAHTARI_abcdefghijklmnopqrstuvwxyz0123456789"


def kontrol(ad, kosul, ayrinti=""):
    SONUCLAR.append((ad, bool(kosul)))
    print(f"  [{'PASS' if kosul else 'FAIL'}] {ad}" + (f"  ({ayrinti})" if ayrinti else ""))


def ornek(heap=200000, up=100, cevrimici=True, rssi=-40, son_gorulme=1.0):
    return {"heap": heap, "uptime_sn": up, "cevrimici": cevrimici, "rssi": rssi, "son_gorulme_sn": son_gorulme}


def saf_testler():
    print("\n== saf fonksiyonlar ==")
    with tempfile.TemporaryDirectory() as t:
        kok = Path(t)
        (kok / "kayitlar").mkdir()
        kontrol("anahtar yoksa bos", D.anahtar_oku(kok) == "")
        (kok / "kayitlar" / "uygulama_anahtari.txt").write_text(GIZLI + "\n", encoding="ascii")
        kontrol("anahtar okunur", D.anahtar_oku(kok) == GIZLI)

    iyi = [ornek(200000, 10), ornek(199000, 20), ornek(198500, 30)]
    o = D.ozet_hesapla(iyi, 1, [{"cevap": "a", "sureler": {"ilk_ses": 3.0, "toplam": 5.0}},
                                {"cevap": "b", "sureler": {"toplam": 5.0}}])
    kontrol("yeniden baslama yok", o["yeniden_baslama"] == 0)
    kontrol("ilk_ses ortalamasi (ilk_ses yoksa toplam)", o["ilk_ses_ort"] == 4.0, str(o["ilk_ses_ort"]))
    kontrol("cevaplanan sayisi", o["cevaplanan"] == 2)
    kontrol("kararli kosu PASS", D.t15_karar(o, 2)[0])

    o_anons = D.ozet_hesapla(iyi, 1, [
        {"duyulan": "saat kac", "cevap": "Saat 19.", "sureler": {"ilk_ses": 2.0}},
        {"duyulan": "", "cevap": "Sure doldu!", "sureler": {"ilk_ses": 1.0}},
    ])
    kontrol("anons (/soyle) cevaplanan sayisini sisirmez",
            o_anons["cevaplanan"] == 1 and o_anons["anons_sayisi"] == 1, str(o_anons))

    secilen = D.test_kayitlarini_sec([
        {"duyulan": "sesli deneme", "cevap": "test disi"},
        {"duyulan": "sabit soru", "cevap": "ses uretilemedi", "modeller": {"tts": "yok"}},
        {"duyulan": "", "cevap": "sessiz anons", "modeller": {"tts": "yok"}},
        {"duyulan": "sabit soru", "cevap": "ilk yanit"},
        {"duyulan": "sabit soru", "cevap": "yinelenen yanit"},
        {"duyulan": "", "cevap": "anons"},
    ], ["sabit soru"])
    kontrol("yalniz kabul edilen sesli test yaniti bir kez sayilir, sesli anons ayridir",
            [k["cevap"] for k in secilen] == ["ilk yanit", "anons"])

    dus = [ornek(200000, 100), ornek(199000, 110), ornek(198000, 5)]
    o = D.ozet_hesapla(dus, 1, [{"cevap": "a"}])
    kontrol("uptime dususu yeniden baslama", o["yeniden_baslama"] == 1)
    kontrol("yeniden baslama FAIL", not D.t15_karar(o, 1)[0])

    sizinti = [ornek(200000, 10), ornek(170000, 20), ornek(160000, 30)]
    o = D.ozet_hesapla(sizinti, 1, [{"cevap": "a"}])
    kontrol("heap suzuntusu FAIL", not D.t15_karar(o, 1)[0])

    az = [ornek(90000, 10), ornek(90000, 20)]
    o = D.ozet_hesapla(az, 1, [{"cevap": "a"}])
    kontrol("heap min < 100 KB FAIL", not D.t15_karar(o, 1)[0])

    kopuk = [ornek(up=10, cevrimici=False, son_gorulme=None)] * 5 + [ornek(up=20)]
    o = D.ozet_hesapla(kopuk, 1, [{"cevap": "a"}])
    kontrol("nabiz hic yoksa FAIL", not D.t15_karar(o, 1)[0])

    konusma = [ornek(up=10, cevrimici=True, son_gorulme=1.0),
               ornek(up=20, cevrimici=False, son_gorulme=12.0),
               ornek(up=30, cevrimici=False, son_gorulme=24.0)]
    o = D.ozet_hesapla(konusma, 1, [{"cevap": "a"}])
    kontrol("konusma sirasi nabiz boslugu erisim_oran=1.0 PASS",
            o["erisim_oran"] == 1.0 and D.t15_karar(o, 1)[0], str(o))

    uzun_kopuk = [ornek(up=10, cevrimici=True, son_gorulme=1.0),
                  ornek(up=20, cevrimici=False, son_gorulme=75.0)]
    o = D.ozet_hesapla(uzun_kopuk, 1, [{"cevap": "a"}])
    kontrol("60 sn ustu gercek kopma FAIL", not D.t15_karar(o, 1)[0], str(o))

    o = D.ozet_hesapla(iyi, 15, [{"cevap": "a"}] * 13)
    kontrol("15 sorudan 13 cevap FAIL (en az 14)", not D.t15_karar(o, 15)[0])
    o = D.ozet_hesapla(iyi, 15, [{"cevap": "a"}] * 14)
    kontrol("15 sorudan 14 cevap PASS", D.t15_karar(o, 15)[0])

    with tempfile.TemporaryDirectory() as t:
        bugun = datetime.now().date()
        yol = Path(t) / f"sorular_{bugun:%Y-%m-%d}.jsonl"
        yol.write_text(json.dumps({"cevap": "eski"}) + "\n", encoding="utf-8")
        bas = {bugun: D.jsonl_satir_sayisi(t, bugun)}
        with open(yol, "a", encoding="utf-8") as f:
            f.write(json.dumps({"cevap": "yeni1", "sureler": {"ilk_ses": 2.0}}) + "\n\nbozuk\n")
            f.write(json.dumps({"cevap": "yeni2"}) + "\n")
        yeni = D.jsonl_yeni_kayitlar(t, bugun, bugun, bas)
        kontrol("yalniz yeni JSONL satirlari okunur", [k["cevap"] for k in yeni] == ["yeni1", "yeni2"], str(yeni))


class Sahte(BaseHTTPRequestHandler):
    sor_sayisi = 0
    sor_409 = 1
    uptime = 1000
    gelen_anahtarlar = []

    def log_message(self, *a):
        pass

    def _yaz(self, kod, nesne):
        b = json.dumps(nesne).encode("utf-8")
        self.send_response(kod)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def do_GET(self):
        Sahte.gelen_anahtarlar.append(self.headers.get("X-Uygulama-Anahtari"))
        Sahte.uptime += 5
        self._yaz(200, {"robot": {"cevrimici": True, "durum": "IDLE", "heap": 198000,
                                  "rssi": -35, "uptime_sn": Sahte.uptime, "son_gorulme_sn": 1.0}})

    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0))
        self.rfile.read(n)
        Sahte.gelen_anahtarlar.append(self.headers.get("X-Uygulama-Anahtari"))
        Sahte.sor_sayisi += 1
        if Sahte.sor_sayisi <= Sahte.sor_409:
            self._yaz(409, {"hata": "robot mesgul"})
        else:
            self._yaz(200, {"ok": True})


def uctan_uca():
    print("\n== uctan uca (sahte sunucu) ==")
    with tempfile.TemporaryDirectory() as t:
        kok = Path(t)
        kayit = kok / "kayitlar"
        kayit.mkdir()
        bugun = datetime.now().date()
        (kayit / f"sorular_{bugun:%Y-%m-%d}.jsonl").write_text(
            json.dumps({"cevap": "eski"}) + "\n", encoding="utf-8")
        # sahte anahtar dosyasi: dayaniklilik.PROJE_KOK'u gecici klasore yonlendir
        (kayit / "uygulama_anahtari.txt").write_text(GIZLI + "\n", encoding="ascii")
        D.PROJE_KOK = kok
        sunucu = ThreadingHTTPServer(("127.0.0.1", 0), Sahte)
        port = sunucu.server_address[1]
        threading.Thread(target=sunucu.serve_forever, daemon=True).start()

        # soru gittikten sonra JSONL'e cevap dussun (kopru yerine test yazar)
        def jsonl_yaz():
            import time
            while Sahte.sor_sayisi < 2:
                time.sleep(0.2)
            with open(kayit / f"sorular_{bugun:%Y-%m-%d}.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps({"duyulan": D.SORULAR[0], "cevap": "tamam", "sureler": {"ilk_ses": 2.5}}) + "\n")
        threading.Thread(target=jsonl_yaz, daemon=True).start()

        tampon = io.StringIO()
        import time as _t
        eski = _t.sleep
        _t.sleep = lambda s: eski(min(s, 0.2))        # 409 bekleme ve dongu hizlansin
        try:
            with redirect_stdout(tampon):
                kod = D.main(["--sure-dk", "0.15", "--soru-sayisi", "1", "--ornek-aralik-sn", "1",
                              "--url", f"http://127.0.0.1:{port}", "--kayit-klasoru", str(kayit)])
        finally:
            _t.sleep = eski
            sunucu.shutdown()
        cikti = tampon.getvalue()
        kontrol("T15 PASS cikis kodu 0", kod == 0, cikti[-300:])
        kontrol("409 sonrasi yeniden denendi", Sahte.sor_sayisi >= 2, str(Sahte.sor_sayisi))
        csvler = list(kayit.glob("dayaniklilik_*.csv"))
        kontrol("CSV olustu ve dolu", len(csvler) == 1 and len(csvler[0].read_text(encoding="utf-8").splitlines()) >= 3)
        kontrol("anahtar sunucuya gitti", GIZLI in Sahte.gelen_anahtarlar)
        csv_metin = csvler[0].read_text(encoding="utf-8") if csvler else ""
        kontrol("anahtar cikti/CSV'de yok", GIZLI not in cikti and GIZLI not in csv_metin)
        kontrol("ozet T15 PASS yaziyor", "SONUC: T15 PASS" in cikti)


def ara_komut_teslim_testi():
    print("\n== ara komut robot onayi (sahte sunucu) ==")
    with tempfile.TemporaryDirectory() as t:
        kayit = Path(t)
        yol = kayit / f"sorular_{datetime.now():%Y-%m-%d}.jsonl"
        komutlar = []
        yoklamalar = []

        class TeslimSunucusu(Sahte):
            def do_POST(self):
                govde = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                if self.path == "/uygulama/sor":
                    with yol.open("a", encoding="utf-8") as f:
                        f.write(json.dumps({"duyulan": govde["metin"], "cevap": "tamam"}) + "\n")
                    self._yaz(200, {"ok": True})
                    return
                kimlik = f"{len(komutlar) + 1:016x}"
                komutlar.append(kimlik)
                cevap = {"ok": True}
                if len(komutlar) != 4:
                    cevap["teslim_id"] = kimlik
                self._yaz(200, cevap)

            def do_GET(self):
                if not self.path.startswith("/uygulama/teslim/"):
                    super().do_GET()
                    return
                kimlik = self.path.rsplit("/", 1)[1]
                yoklamalar.append(kimlik)
                if kimlik == komutlar[0]:
                    if yoklamalar.count(kimlik) == 1:
                        self._yaz(503, {})
                        return
                    durum = "uygulandi"
                elif kimlik == komutlar[1]:
                    durum = "reddedildi"
                else:
                    durum = "bekliyor"
                self._yaz(200, {"durum": durum})

        saniye = 0.0

        def bekle(sure):
            nonlocal saniye
            saniye += sure

        tampon = io.StringIO()
        with ThreadingHTTPServer(("127.0.0.1", 0), TeslimSunucusu) as sunucu:
            threading.Thread(target=sunucu.serve_forever, daemon=True).start()
            saat = SimpleNamespace(monotonic=lambda: saniye, sleep=bekle)
            try:
                with patch.object(D, "anahtar_oku", return_value=GIZLI), patch.object(D, "time", saat), redirect_stdout(tampon):
                    kod = D.main(["--sure-dk", "5", "--soru-sayisi", "13", "--soru-aralik-sn", "10",
                                  "--url", f"http://127.0.0.1:{sunucu.server_port}", "--kayit-klasoru", t])
            finally:
                sunucu.shutdown()
        cikti = tampon.getvalue()
        csv_metin = next(kayit.glob("dayaniklilik_*.csv")).read_text(encoding="utf-8")
        kontrol("HTTP 503 sonrasi ayni ara komut onayi yeniden sorgulanir",
                len(komutlar) == 4 and yoklamalar.count(komutlar[0]) == 2 and "ara_komut_uygulandi" in csv_metin)
        kontrol("HTTP 200 ile kabul edilen ama robotun reddettigi komut T15 FAIL",
                kod == 1 and "cevaplanan 13" in cikti and "ara_komut_reddedildi" in csv_metin)
        kontrol("bekleyen ara komut zaman sinirinda onaysiz kaydedilir",
                "ara_komut_onay_alinamadi" in csv_metin and "Ara komut robot onayi: 1/4" in cikti)
        kontrol("eski protokol uygulandi sayilmaz ve teslim kimligi gunluge girmez",
                "Eski protokol, uygulama onayi yok: 1" in cikti and all(k not in cikti + csv_metin for k in komutlar))


if __name__ == "__main__":
    saf_testler()
    uctan_uca()
    ara_komut_teslim_testi()
    gecen = sum(1 for _, k in SONUCLAR if k)
    print(f"\nSONUC: {gecen}/{len(SONUCLAR)} PASS")
    for ad, k in SONUCLAR:
        if not k:
            print("  BASARISIZ:", ad)
    sys.exit(0 if gecen == len(SONUCLAR) else 1)
