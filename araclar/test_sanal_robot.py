"""Protokol testleri: kabul_koprusu.py (OpenAI'siz gerçek köprü) + sanal_robot.py + telefon istekleri.

    .venv\\Scripts\\python.exe araclar\\test_sanal_robot.py

Köprüyü ve protokolü sınar; fiziksel T15'in yerine geçmez. Kayıtları geçici klasöre yazar, 5000 portuna dokunmaz.
"""
import json
import os
import socket
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK / "araclar"))
import dayaniklilik  # noqa: E402
from sanal_robot import SanalRobot  # noqa: E402

PCM = b"\x00\x08\x00\xf8" * 12000            # 1,5 sn


class Protokol(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        os.environ.pop("PITIRCIK_ROBOT_ANAHTARI", None)     # sanal robot da imzasız olsun
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            cls.port = s.getsockname()[1]
        cls.gecici = tempfile.TemporaryDirectory(prefix="pitircik_robot_", ignore_cleanup_errors=True)
        cls.klasor = Path(cls.gecici.name)
        cls._kopru_ac()

    @classmethod
    def _kopru_ac(cls):
        # PITIRCIK_ROBOT_ANAHTARI boş: kabul köprüsü Windows'taki gerçek imza anahtarını almasın.
        ortam = {k: v for k, v in os.environ.items() if k != "OPENAI_API_KEY"}
        ortam.update(PITIRCIK_ROBOT_ANAHTARI="", PYTHONIOENCODING="utf-8")
        cls.kopru = subprocess.Popen([sys.executable, str(KOK / "araclar" / "kabul_koprusu.py"), "--kayit-klasoru", str(cls.klasor),
                                      "--port", str(cls.port)], env=ortam, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        son = time.monotonic() + 30
        while time.monotonic() < son:
            try:
                urllib.request.urlopen(f"http://127.0.0.1:{cls.port}/ping", timeout=1).close()
                return
            except OSError:
                time.sleep(0.1)
        raise RuntimeError("Kabul köprüsü açılmadı")

    @classmethod
    def _kopru_kapat(cls):
        cls.kopru.terminate()
        cls.kopru.wait(10)

    @classmethod
    def tearDownClass(cls):
        cls._kopru_kapat()
        cls.gecici.cleanup()

    def setUp(self):
        self._robot(4.0)

    def _robot(self, hiz):
        self.r = SanalRobot(self.port, hiz=hiz).baslat()
        self.addCleanup(self.r.kapat)
        # Köprü bu robotu ilk nabızda tanır; öncesinde gönderilen komut "baglanti_degisti" olur.
        self.bekle(lambda: self.r.soylenen and self.r.nabiz_sayisi and self.bos(), 10, "selam ve ilk nabız")

    # --- yardımcılar
    def bekle(self, kosul, sn=8.0, ne=""):
        son = time.monotonic() + sn
        while time.monotonic() < son:
            if v := kosul():
                return v
            time.sleep(0.02)
        self.fail(f"{sn} sn içinde olmadı: {ne} | durum={self.r.durum} günlük={self.r.gunluk[-6:]}")

    def bos(self):
        return self.r.durum not in ("LISTENING", "THINKING", "TALKING") and not self.r.isler

    def tel(self, yol, govde=None, yontem=None):
        anahtar = (self.klasor / "uygulama_anahtari.txt").read_text(encoding="ascii").strip()
        ses = isinstance(govde, bytes)
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}/uygulama{yol}", headers={"X-Uygulama-Anahtari": anahtar,
                                   "Content-Type": "application/octet-stream" if ses else "application/json"},
                                   method=yontem or ("GET" if govde is None else "POST"),
                                   data=govde if ses else None if govde is None else json.dumps(govde).encode())
        try:
            with urllib.request.urlopen(r, timeout=5) as y:
                return y.status, json.loads(y.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def robot(self):
        return self.tel("/durum")[1]["robot"]

    def teslim(self, kimlik):
        return self.bekle(lambda: (d := self.tel(f"/teslim/{kimlik}")[1].get("durum")) != "bekliyor" and d, 8, "teslim sonucu")

    # --- testler
    def test_nabiz_telefona_yansir(self):
        self.r.dokun()
        d = self.bekle(lambda: (x := self.robot())["durum"] == "HAPPY" and x, 5, "dokunuş telefonda")
        self.assertTrue(d["cevrimici"])
        self.assertEqual((d["surum"], d["s"], d["oyun_dokun"]), ("2.5", 1, 1))

    def test_komut_teslimi_ve_onayi(self):
        kod, j = self.tel("/komut", {"ad": "ses", "deger": 40})
        self.assertEqual(kod, 200)
        self.assertEqual(self.teslim(j["teslim_id"]), "uygulandi")
        self.assertEqual(self.r.ses, 40)
        self.assertEqual([u for u in self.r.uygulanan if u[0] == "/ses 40"], [("/ses 40", True)])
        self.bekle(lambda: self.robot()["ses"] == 40, 5, "ses telefonda")

    def test_yazili_soru_uctan_uca(self):
        kod, j = self.tel("/sor", {"metin": "Çok güzel bir gün, değil mi?"})
        self.assertEqual((kod, self.teslim(j["teslim_id"])), (200, "uygulandi"))
        self.bekle(lambda: any(s["tur"] == "sor" for s in self.r.soylenen) and self.bos(), 10, "cevap")
        s = [s for s in self.r.soylenen if s["tur"] == "sor"][-1]
        self.assertEqual((s["cevap"], s["tamam"]), ("Kabul denemesi tamam.", True))
        turlar = self.tel("/sohbet")[1]["turlar"]
        self.assertEqual((turlar[-1]["duyulan"], turlar[-1]["cevap"]), ("Çok güzel bir gün, değil mi?", "Kabul denemesi tamam."))

    def test_telefonun_mikrofonundan_soru_uctan_uca(self):
        # Telefon sesi yazıya çevirtir, metni soru olarak yollar, cevabı robot söyler.
        kod, j = self.tel("/duy", PCM)
        self.assertEqual((kod, j), (200, {"metin": "Kabul denemesi"}))
        self.assertFalse(any(s["tur"] in ("sor", "ask") for s in self.r.soylenen))   # ses tek başına robotu konuşturmaz
        kod, j = self.tel("/sor", {"metin": j["metin"]})
        self.assertEqual((kod, self.teslim(j["teslim_id"])), (200, "uygulandi"))
        self.bekle(lambda: any(s["tur"] == "sor" and s["tamam"] for s in self.r.soylenen) and self.bos(), 10, "robot cevabı söylesin")
        tur = self.tel("/sohbet")[1]["turlar"][-1]
        self.assertEqual((tur["duyulan"], tur["cevap"]), ("Kabul denemesi", "Kabul denemesi tamam."))

    def test_sesli_soru_parcali_ses_ve_mesgul(self):
        self.r.kapat()
        self._robot(1.0)
        self.r.konus(PCM)
        self.bekle(lambda: self.robot()["durum"] in ("THINKING", "TALKING"), 5, "telefonda meşgul")
        self.assertEqual(self.tel("/sor", {"metin": "araya giren"})[0], 409)
        self.bekle(lambda: any(s["tur"] == "ask" and s["tamam"] for s in self.r.soylenen) and self.bos(), 10, "sesli cevap")
        self.assertEqual(self.tel("/sohbet")[1]["turlar"][-1]["duyulan"], "Kabul denemesi")

    def test_sayac_dolunca_anons(self):
        kod, j = self.tel("/sayac", {"tur": "zamanlayici", "dakika": 0.1, "etiket": "çay"})
        self.assertEqual((kod, self.teslim(j["teslim_id"])), (200, "uygulandi"))
        d = self.bekle(lambda: (x := self.robot())["sayaclar"] and x, 5, "sayaç telefonda")
        self.assertEqual(d["sayaclar"][0]["tur"], "zamanlayici")
        self.bekle(lambda: any(s["tur"] == "soyle" for s in self.r.soylenen), 10, "anons")
        self.bekle(lambda: not self.robot()["sayaclar"], 5, "sayaç silinsin")

    def _alarm(self, sn):
        kod, j = self.tel("/alarmlar", {"saat": (datetime.now() + timedelta(minutes=5)).strftime("%H:%M"), "mesaj": "Deneme"})
        self.assertEqual(kod, 201, j)
        with closing(sqlite3.connect(self.klasor / "alarmlar.sqlite3")) as db, db:
            db.execute("UPDATE alarm SET hedef=? WHERE id=?", (int(time.time()) + sn, j["alarm"]["id"]))
        self.bekle(lambda: self.r.alarm, 6, "alarm robota ulaşsın")
        return j["alarm"]["id"]

    def _alarm_durumu(self, kimlik):
        return next(a["durum"] for a in self.tel("/alarmlar")[1]["alarmlar"] if a["id"] == kimlik)

    def test_alarm_bir_kez_calar(self):
        i = self._alarm(2)
        self.bekle(lambda: any(s["tur"] == "soyle" for s in self.r.soylenen), 10, "alarm mesajı")
        self.bekle(lambda: self._alarm_durumu(i) == "caldi", 6, "köprü çaldığını bilsin")
        n = sum("alarm çalıyor" in g for g in self.r.gunluk)
        time.sleep(1)
        self.assertEqual((n, sum("alarm çalıyor" in g for g in self.r.gunluk)), (1, 1))

    def test_alarm_iptal(self):
        i = self._alarm(600)
        self.assertEqual(self.tel(f"/alarmlar/{i}", yontem="DELETE")[0], 200)
        self.bekle(lambda: self.r.alarm is None and self._alarm_durumu(i) == "iptal", 8, "iptal robotta uygulansın")

    def test_ag_kopup_gelince_komut_iki_kez_uygulanmaz(self):
        self.r.ag_var = False
        time.sleep(0.3)
        kod, j = self.tel("/komut", {"ad": "uyku", "deger": 45})
        self.assertEqual(kod, 200)
        self.r.ag_var = True
        self.assertEqual(self.teslim(j["teslim_id"]), "uygulandi")
        self.assertEqual([u for u in self.r.uygulanan if u[0] == "/uyku 45"], [("/uyku 45", True)])

    def test_cevap_gelirken_ag_koparsa_takilmaz(self):
        self.r.sor("Merhaba")
        self.bekle(lambda: self.r.durum in ("THINKING", "TALKING"), 5, "soru başlasın")
        self.r.ag_var = False
        self.bekle(self.bos, 15, "boşa dönsün")
        self.r.ag_var = True
        self.bekle(lambda: self.r.kopru_var, 8, "köprü geri gelsin")
        self.r.sor("Tekrar")
        self.bekle(lambda: self.r.soylenen[-1]["tur"] == "sor" and self.r.soylenen[-1]["tamam"], 10, "sonraki soru cevaplansın")

    def test_yeniden_baslayan_robot_eski_komutu_almaz(self):
        self.r.ag_var = False
        time.sleep(0.3)
        _, j = self.tel("/komut", {"ad": "ses", "deger": 11})
        self.r.yeniden_basla()
        self.r.ag_var = True
        self.assertEqual(self.teslim(j["teslim_id"]), "baglanti_degisti")
        self.assertNotIn(("/ses 11", True), self.r.uygulanan)
        self.assertNotEqual(self.r.ses, 11)

    def test_kopru_yeniden_baslayinca_devam(self):
        self._kopru_kapat()
        self.bekle(lambda: not self.r.kopru_var, 8, "köprünün gittiği görülsün")
        self.r.sor("Kimse var mı?")
        self.bekle(lambda: self.r.soylenen[-1]["cevap"] is None and self.bos(), 12, "hazır cümle")
        self._kopru_ac()
        self.bekle(lambda: self.r.kopru_var and self.r.openai, 10, "köprü ve openai geri gelsin")
        self.bekle(lambda: self.robot()["cevrimici"], 8, "telefon robotu görsün")

    def test_dayaniklilik_araci_kisa_kosu(self):
        self.r.kapat()
        with SanalRobot(self.port) as r:
            self.bekle(lambda: r.soylenen and r.nabiz_sayisi, 10, "selam")
            kod = dayaniklilik.main(["--deneme", "--url", f"http://127.0.0.1:{self.port}", "--kayit-klasoru", str(self.klasor)])
        self.assertEqual(kod, 0)


if __name__ == "__main__":
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8", errors="replace")
    unittest.main()
