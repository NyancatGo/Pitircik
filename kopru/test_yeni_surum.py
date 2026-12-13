"""Çevrimdışı alarm, imza ve yeni API sözleşmesi kontrolleri."""
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

import alarmlar as A
import ayarlar
import pitircik_kopru as K
import robot_kimlik as R
import uygulama_api as U


class YeniSurum(unittest.TestCase):
    def setUp(self):
        klasor = self.enterContext(tempfile.TemporaryDirectory())
        self.klasor = Path(klasor)
        self.enterContext(patch.object(ayarlar, "KAYIT_KLASORU", self.klasor))
        self.enterContext(patch.dict(os.environ, {"PITIRCIK_ROBOT_ANAHTARI": ""}))
        self.enterContext(patch.object(R, "_SIRALAR", {}))
        self.c = K.app.test_client()
        self.headers = {"X-Uygulama-Anahtari": U.anahtar_al()}
        self.simdi = datetime(2026, 12, 10, 5, 55, tzinfo=timezone.utc)
        self.an = int(self.simdi.timestamp())
        self.ham = {"durum": "IDLE", "m": 50, "e": 50, "teslim_baslangic": "abcd1234abcd1234"}

    def test_alarm_kalici_ve_tekrarlayan(self):
        a = A.kur("09:00", her_gun=True, simdi=self.simdi)
        self.assertEqual(A.kur("09:00", her_gun=True, simdi=self.simdi)["id"], a["id"])
        self.assertTrue((self.klasor / "alarmlar.sqlite3").is_file())
        self.assertEqual(A.liste(self.an)[0]["durum"], "bekliyor")
        y = A.nabiz(self.an, "", "", "")
        self.assertEqual(y["sn"], 300)
        olay = y["olay"]
        self.assertEqual(A.nabiz(self.an + 1, olay, "", "")["olay"], olay)
        self.assertEqual(A.liste(self.an + 1)[0]["durum"], "kuruldu")
        self.assertIsNone(A.nabiz(a["hedef"], "", olay, olay))
        self.assertIsNone(A.nabiz(a["hedef"] + 1, "", olay, olay))
        yeni = A.liste(a["hedef"])[0]
        self.assertEqual(yeni["hedef"] - a["hedef"], 86400)
        self.assertEqual(yeni["son_durum"], "caldi")

    def test_alarm_gecikme_ve_belirsizlik(self):
        a = A.kur("09:00", simdi=self.simdi)
        y = A.nabiz(a["hedef"] + 300, "", "", "")
        self.assertEqual(y["sn"], 0)
        self.assertEqual(y["gecerli_sn"], 0)
        self.assertIsNone(A.nabiz(a["hedef"] + 300, "", "", y["olay"]))
        self.assertEqual(A.liste(a["hedef"] + 301)[0]["durum"], "belirsiz")
        a = A.kur("09:02", simdi=self.simdi)
        self.assertIsNone(A.nabiz(a["hedef"] + 301, "", "", ""))
        self.assertIn("kacirildi", [a["durum"] for a in A.liste(a["hedef"] + 301)])

    def test_alarm_iptal_ancak_cihaz_uygulayinca_dogrulanir(self):
        a = A.kur("09:00", simdi=self.simdi)
        y = A.nabiz(self.an, "", "", "")
        self.assertEqual(A.iptal(a["id"])["durum"], "iptal_bekliyor")
        self.assertIsNone(A.nabiz(self.an + 1, y["olay"], "", ""))
        self.assertEqual(A.liste(self.an + 1)[0]["durum"], "iptal_bekliyor")
        self.assertIsNone(A.nabiz(self.an + 2, "", "", ""))
        self.assertEqual(A.liste(self.an + 2)[0]["durum"], "iptal")

    def test_nabiz_imza_yaniti_ve_tekrar_engeli(self):
        ham = json.dumps(self.ham).encode()
        anahtar = bytes.fromhex("a1" * 32)
        with patch.dict(os.environ, {"PITIRCIK_ROBOT_ANAHTARI": anahtar.hex()}):
            durum_ilk = self.c.get("/uygulama/durum", headers=self.headers).get_json()
            self.assertEqual(self.c.post("/robot/nabiz", json=self.ham).status_code, 401)
            self.assertEqual(self.c.get("/uygulama/durum", headers=self.headers).get_json()["robot"],
                             durum_ilk["robot"])
            self.assertEqual(self.c.get("/ping").get_json()["nabiz_baglami"], R.BAGLAM)
            oturum = self.ham["teslim_baslangic"]
            imza = R.imzala(anahtar, "N1", oturum, "1", ham)
            baslik = {"X-Robot-Sira": "1", "X-Robot-Imza": imza}
            self.assertEqual(self.c.post("/robot/nabiz", data=ham + b" ", content_type="application/json",
                                         headers=baslik).status_code, 401)
            ok = self.c.post("/robot/nabiz", data=ham, content_type="application/json", headers=baslik)
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(ok.headers.get("X-Robot-Imza"), R.imzala(anahtar, "N2", oturum, "1", ok.data))
            self.assertEqual(self.c.post("/robot/nabiz", data=ham, content_type="application/json",
                                         headers=baslik).status_code, 401)

    def test_eski_ve_yeni_robot_yetenekleri(self):
        self.assertEqual(self.c.post("/robot/nabiz", json=self.ham).status_code, 200)
        self.assertEqual(self.c.post("/uygulama/alarmlar", headers=self.headers,
                                     json={"saat": "09:00"}).status_code, 409)
        yeni = dict(self.ham, kalici_alarm=True, uzak_melodi=True, gece=False)
        self.assertEqual(self.c.post("/robot/nabiz", json=yeni).status_code, 200)
        cevap = self.c.post("/uygulama/alarmlar", headers=self.headers, json={"saat": "09:00"})
        self.assertEqual(cevap.status_code, 201)
        self.assertEqual(self.c.get("/uygulama/alarmlar", headers=self.headers).get_json()["alarmlar"][0]["saat"], "09:00")
        melodi = self.c.post("/uygulama/melodi", headers=self.headers, json={"ad": "ninni"})
        self.assertEqual(melodi.status_code, 200)
        nabiz = self.c.post("/robot/nabiz", json=yeni).get_json()
        self.assertEqual(nabiz["teslim"]["eylem"], {"tur": "melodi", "ad": "ninni"})
        self.c.post("/robot/nabiz", json=dict(yeni, teslim_onay=nabiz["teslim"]["id"], teslim_uygulandi=True))
        gece = self.c.post("/uygulama/komut", headers=self.headers, json={"ad": "gece", "deger": True})
        self.assertEqual(gece.status_code, 200)
        self.assertEqual(self.c.post("/robot/nabiz", json=yeni).get_json()["teslim"]["komut"], "/gece ac")

    def test_alarm_mesaji_ve_12_saat_once_teslim(self):
        # 08:55'te (TR) kurulan 09:00 alarmı: varsayılan sabah cümlesi
        a = A.kur("09:00", simdi=self.simdi)
        self.assertIsNone(a["mesaj"])
        self.assertEqual(A.nabiz(self.an, "", "", "")["metin"], "Saat 09:00. Günaydın, kalkma vakti!")
        A.iptal(a["id"])
        A.nabiz(self.an + 1, "", "", "")
        # Özel mesaj saklanır, 80 karaktere kısalır, boşluklar toplanır
        b = A.kur("15:30", simdi=self.simdi, mesaj="  İlacını   iç. " + "x" * 200)
        self.assertEqual(len(b["mesaj"]), A.MESAJ_EN_UZUN)
        self.assertTrue(b["mesaj"].startswith("İlacını iç. x"))
        # 15:30, 6,5 saat sonra: 12 saatlik pencerede, robot şimdiden alır (laptop sonra uyusa da çalar)
        y = A.nabiz(self.an + 2, "", "", "")
        self.assertEqual(y["sn"], b["hedef"] - (self.an + 2))
        self.assertTrue(y["metin"].startswith("Saat 15:30. İlacını iç."))
        self.assertLessEqual(len(y["metin"].encode("utf-8")), 199)       # robot tamponu 200 bayt
        A.iptal(b["id"])
        A.nabiz(self.an + 3, "", "", "")          # robot yuvayı bıraktı: iptal kesinleşir
        # 13 saat sonrası pencere dışında: henüz gönderilmez; öğleden sonra varsayılanı genel cümle
        c = A.kur("22:00", simdi=self.simdi)
        self.assertIsNone(A.nabiz(self.an + 4, "", "", ""))
        self.assertEqual(A.nabiz(c["hedef"] - 3600, "", "", "")["metin"], "Saat 22:00. Alarm zamanı geldi!")
        with self.assertRaises(ValueError):
            A.kur("10:00", simdi=self.simdi, mesaj=123)

    def test_eski_alarm_veritabani_mesaj_sutunu_alir(self):
        import sqlite3
        from contextlib import closing
        with closing(sqlite3.connect(self.klasor / "alarmlar.sqlite3")) as db, db:
            db.execute("""CREATE TABLE alarm (id INTEGER PRIMARY KEY AUTOINCREMENT, saat TEXT NOT NULL,
                          her_gun INTEGER NOT NULL, hedef INTEGER NOT NULL, durum TEXT NOT NULL,
                          son_durum TEXT, son_hedef INTEGER)""")
            db.execute("INSERT INTO alarm(saat,her_gun,hedef,durum) VALUES ('09:00',0,?, 'bekliyor')",
                       (self.an + 300,))
        self.assertEqual(A.liste(self.an)[0]["mesaj"], None)
        self.assertEqual(A.nabiz(self.an, "", "", "")["metin"], "Saat 09:00. Günaydın, kalkma vakti!")
        self.assertEqual(A.kur("10:00", simdi=self.simdi, mesaj="Ders")["mesaj"], "Ders")

    def test_alarm_araci_mesaji_kaydeder(self):
        import asistan_araclari as AA
        sonuc, eylemler = AA._alarm_kur({"saat": "07:30", "mesaj": "Sınav günü!"}, {"kalici_alarm": True},
                                        simdi=self.simdi)
        self.assertTrue(sonuc["tamam"])
        self.assertEqual(eylemler, [])
        self.assertEqual(sonuc["alarm"]["mesaj"], "Sınav günü!")
        self.assertEqual(sonuc["metin"], "Saat 07:30. Sınav günü!")

    def test_istatistik_metin_tasimaz_ve_tum_gunu_sayar(self):
        bugun = datetime.now().strftime("%Y-%m-%d")
        k = {"zaman": bugun, "cevap": "gizli ornek", "sureler": {"ilk_ses": 1.5},
             "modeller": {"llm": "gpt-6-luna"},
             "tokenler": {"girdi": 300, "onbellek": 200, "cikti": 20, "cagri": 1}}
        yol = self.klasor / f"sorular_{bugun}.jsonl"
        yol.write_text((json.dumps(k) + "\n") * 205, encoding="utf-8")
        d = self.c.get("/uygulama/istatistik", headers=self.headers).get_json()
        self.assertEqual(d["bugun_soru"], 205)
        self.assertEqual(d["medyan_ilk_ses_sn"], 1.5)
        self.assertEqual(d["p90_ilk_ses_sn"], 1.5)
        self.assertEqual(d["llm_kullanimi"]["girdi"], 61500)
        self.assertIsNotNone(d["llm_kullanimi"]["tahmini_usd"])
        self.assertNotIn("gizli ornek", json.dumps(d))


if __name__ == "__main__":
    unittest.main()
