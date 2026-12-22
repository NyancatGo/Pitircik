"""Çevrimdışı alarm, imza ve yeni API sözleşmesi kontrolleri."""
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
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


class SonKontrol(unittest.TestCase):
    """22 Aralık son kontrolünde bulunan hatalar: 20 Aralık günlüğü ve demo cümlelerinin yazıya döküm biçimleri."""

    def _hizli(self, soru, sayaclar=()):
        y = K._dogrudan_arac(soru, {"sayaclar": list(sayaclar)})
        return y and (y[0]["cevap"], y[2])

    def test_demo_cumleleri_noktalama_degisse_de_hizli_yolda(self):
        for soru in ("Taş kâğıt makas oynayalım, ben taş!", "Taş kağıt makas oynayalım. Ben taş.",
                     "Taş, kağıt, makas oynayalım. Ben taş.", "Taş-kağıt-makas oynayalım! Ben taş!",
                     "Taş kağıt makas oynayalım mı? Ben taş.", "Pıtırcık! Taş kağıt makas. Ben taşı seçiyorum."):
            with self.subTest(soru):
                eylem = self._hizli(soru)[1][0]
                self.assertEqual((eylem["tur"], eylem["oyuncu"]), ("tkm", "tas"))
        self.assertEqual(self._hizli("Taş kağıt makas. Ben kağıdı seçtim.")[1][0]["oyuncu"], "kagit")
        for soru in ("Pıtırcık! Bize neşeli bir şarkı çal.", "Hey Pıtırcık, bize neşeli bir şarkı çal!"):
            with self.subTest(soru):
                self.assertEqual(self._hizli(soru)[1], [{"tur": "melodi", "ad": "neseli"}])
        eylem = self._hizli("Bir dakikalık bir çay zamanlayıcısı kur.")[1][0]
        self.assertEqual((eylem["tur"], eylem["sn"]), ("zamanlayici", 60))
        self.assertIn("ay", eylem["metin"])

    def test_benzer_ama_komut_olmayan_cumleler_modele_kalir(self):
        for soru in ("Taş kağıt makas oynayalım", "Taş kağıt makas nasıl oynanır?", "Ben taş severim.",
                     "Taş kağıt makas oynamayalım. Ben taş.", "1,5 dakikalık zamanlayıcı kur.",
                     "Zar atma.", "Bir şarkı söyleme.", "Yüzünü yıka.", "Bana iki dakikalık bir masal anlat."):
            with self.subTest(soru):
                self.assertIsNone(self._hizli(soru))

    def test_hava_sorusu_virgul_ve_kesmesiz_varsayilan_sehir(self):
        for soru, sehir in (("Bugün, Bartın'da hava nasıl?", "Bartın"), ("Bugün Bartında hava nasıl?", None),
                            ("Hey Pıtırcık, bugün Bartın’da hava nasıl?", "Bartın"), ("Bugün hava nasıl?", None)):
            with self.subTest(soru):
                self.assertEqual(K._hava_on_sehir(soru), (True, sehir))
        self.assertEqual(K._hava_on_sehir("Bugün Ankarada hava nasıl?"), (False, None))

    def test_yuzunu_gormek_istiyorum_sayac_ekranini_kapatir(self):
        sayac = [{"tur": "zamanlayici", "kalan_sn": 40}]
        for soru in ("Tamam, şimdi yüzünü görmek istiyorum.", "Yüzünü göster", "Artık gözlerini göster!"):
            with self.subTest(soru):
                veri, _, eylemler, _ = K.llm_cagri(None, soru, 50, 50, None, sayaclar=sayac, sayac_ekrani_destekli=True)
                self.assertEqual(eylemler, [{"tur": "sayac_ekrani", "mod": "gizle"}])
                self.assertTrue(veri["cevap"])

    def _model(self, soru):
        """Model aracı 'taş' ile çağırır; ikinci turda cevap verir. (eylemler, modele dönen araç sonucu)"""
        gelen = []

        def create(**kw):
            gelen.append(kw["messages"])
            if len(gelen) == 1:
                mesaj = SimpleNamespace(content=None, tool_calls=[SimpleNamespace(id="a1", type="function", function=SimpleNamespace(
                    name="tas_kagit_makas", arguments='{"oyuncu": "tas"}'))])
            else:
                mesaj = SimpleNamespace(content=json.dumps({"duygu": "notr", "jest": "yok", "cevap": "Hangisini seçtin?",
                                                            "ekran": "", "devam_dinle": True}), tool_calls=None)
            return SimpleNamespace(choices=[SimpleNamespace(message=mesaj)], usage=None)
        istemci = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        with patch.object(K, "log"):
            _, _, eylemler, _ = K.llm_cagri(istemci, soru, 50, 50, None)
        return eylemler, json.loads(gelen[1][-1]["content"])

    def test_telefon_robotu_ses_calarken_konusuyor_ve_cevrimici_gorur(self):
        # Robotun ağ görevi ses çalarken nabız atamaz: telefon konuşan robotu "boşta", ninni çalanı "çevrimdışı" görüyordu.
        with tempfile.TemporaryDirectory() as klasor, patch.object(ayarlar, "KAYIT_KLASORU", Path(klasor)), \
                patch.dict(os.environ, {"PITIRCIK_ROBOT_ANAHTARI": ""}), patch.object(U, "_teslimler", type(U._teslimler)()):
            c, saat, bas = K.app.test_client(), [1000.0], {"X-Uygulama-Anahtari": U.anahtar_al()}
            with patch.object(U, "_simdi", lambda: saat[0]):
                def nabiz(**ek):
                    return c.post("/robot/nabiz", json={"durum": "IDLE", "m": 50, "e": 50, "teslim_baslangic": "abcd1234abcd1234",
                                                        "uzak_melodi": True, **ek}).get_json()

                def durum():
                    r = c.get("/uygulama/durum", headers=bas).get_json()["robot"]
                    return r["durum"], r["cevrimici"]
                nabiz()
                kayit = K.SesParcalari(2)
                kayit.ekle(bytes(32000 * 4))
                kayit.ekle(bytes(32000 * 3))
                kayit.bitir()
                kimlik = K.cache_ekle(kayit)
                U.robot_cevabi([{"tur": "melodi", "ad": "ninni"}])
                self.assertEqual(durum(), ("THINKING", True))   # cevap hazır, ilk ses üretiliyor
                for p in (0, 1):
                    self.assertEqual(c.get(f"/audio/{kimlik}?p={p}").status_code, 200)
                saat[0] += 6.5                                  # 4 + 3 sn'lik iki parça
                self.assertEqual(durum(), ("TALKING", True))
                self.assertEqual(c.post("/uygulama/sor", headers=bas, json={"metin": "a"}).status_code, 409)
                saat[0] += 12.0                                 # 13,5 sn'lik ninni sürüyor, 18,5 sn'dir nabız yok
                self.assertEqual(durum(), ("IDLE", True))
                saat[0] += 10.0                                 # ninni bitti, robot hâlâ sessiz
                self.assertFalse(durum()[1])
                nabiz()
                self.assertEqual(c.get(f"/audio/{K.cache_ekle(bytes(32000 * 5))}").status_code, 200)
                self.assertEqual(durum()[0], "TALKING")
                nabiz(durum="HAPPY")                            # gerçek durum her zaman önceliklidir
                self.assertEqual(durum()[0], "HAPPY")
                self.assertEqual(c.post("/uygulama/melodi", headers=bas, json={"ad": "ninni"}).status_code, 200)
                t = nabiz()["teslim"]
                nabiz(teslim_onay=t["id"], teslim_uygulandi=True)
                saat[0] += 13.0
                self.assertTrue(durum()[1])

    def test_melodi_sureleri_firmware_ile_ayni(self):
        import re
        ino = (Path(K.__file__).resolve().parents[1] / "firmware/pitircik_ana/pitircik_ana.ino").read_text(encoding="utf-8")
        for ad, sn in U.MELODI_SN.items():
            govde = re.search(rf"MEL_{ad.upper()}\[\] = \{{(.*?)\}};", ino, re.S)[1]
            self.assertAlmostEqual(sum(int(m) for m in re.findall(r"\{\d+,(\d+)\}", govde)) / 1000, sn, delta=0.1, msg=ad)

    def test_ikinci_kopru_ayni_portta_acilmaz(self):
        # Windows aynı portu iki sürece verir: ikinci pencere "KOPRU HAZIR" yazar, istekler eski sürüme gider.
        import socket
        import subprocess
        import sys
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            s.listen()
            port = s.getsockname()[1]
            self.assertTrue(K.kopru_acik_mi(port))
            kod = f"import ayarlar, runpy; ayarlar.PORT = {port}; runpy.run_path('pitircik_kopru.py', run_name='__main__')"
            r = subprocess.run([sys.executable, "-c", kod], cwd=Path(K.__file__).parent, timeout=60,
                               env={**os.environ, "OPENAI_API_KEY": ""}, capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("zaten bir kopru acik", r.stderr)
        self.assertFalse(K.kopru_acik_mi(port))

    def test_model_kullanici_yerine_tas_secemez(self):
        # 20 Aralık 19:26: "oyun oynayabilir miyiz?" -> robot taşı kendisi seçip oynadı.
        for soru in ("Mesela oyun oynayabilir miyiz seninle?", "Taş kağıt makas oynayalım mı?", "Bir daha oynayalım.",
                     "Taş makas kağıt oynayalım mı?", "Kağıt, taş, makas oynayalım!", "Taş, kağıt veya makas oynar mısın?",
                     "Seninle makas taş ya da kağıt oynayalım."):
            with self.subTest(soru):
                eylemler, sonuc = self._model(soru)
                self.assertEqual(eylemler, [])
                # Butonsuz dinleme tek kelimelik "Taş!" cevabını kaçırıyor: model butona bastırmalı.
                self.assertIn("devam_dinle false", sonuc["hata"])
        for soru in ("Taş.", "Ben taşı seçiyorum bu sefer.", "Bu sefer taş diyorum, hadi bakalım.",
                     "Taş makas kağıt oynayalım, ben taş diyorum.", "Kağıt taş makas! Taş!"):
            with self.subTest(soru):
                eylemler, sonuc = self._model(soru)
                self.assertEqual([e["tur"] for e in eylemler], ["tkm"])
                self.assertEqual(sonuc["oyuncu"], "tas")


class TelefonMikrofonu(unittest.TestCase):
    """/uygulama/duy: telefondan gelen ses -> yalnız metin."""
    PCM = b"\x10\x20" * 24000              # 1,5 sn

    def setUp(self):
        klasor = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(ayarlar, "KAYIT_KLASORU", klasor))
        self.enterContext(patch.object(ayarlar, "SAYAC_DOSYASI", klasor / "gunluk_sayac.json"))
        self.enterContext(patch.object(K, "_client", object()))
        self.enterContext(patch.object(K, "log", lambda _m: None))
        self.enterContext(patch.dict(os.environ, {"PITIRCIK_ROBOT_ANAHTARI": ""}))
        self.stt = self.enterContext(patch.object(K, "stt_cagri", return_value=("Bugün hava nasıl?", "sahte")))
        self.c = K.app.test_client()
        self.baslik = {"X-Uygulama-Anahtari": U.anahtar_al(), "Content-Type": "application/octet-stream"}
        self._robot("IDLE")

    def _robot(self, durum):
        self.assertEqual(self.c.post("/robot/nabiz", json={"durum": durum, "m": 50, "e": 50}).status_code, 200)

    def _duy(self, pcm=PCM):
        r = self.c.post("/uygulama/duy", data=pcm, headers=self.baslik)
        return r.status_code, r.get_json()

    def test_ses_metne_doner_ve_kotadan_bir_duser(self):
        self.assertEqual(self._duy(), (200, {"metin": "Bugün hava nasıl?"}))
        self.assertEqual(self.stt.call_args.args[1], self.PCM)
        self.assertEqual(K.gunluk_sohbet_oku(), 1)
        self.assertEqual(self._duy(self.PCM + b"\x01")[0], 200)          # tek kalan bayt örneği kaydırmaz
        self.assertEqual(self.stt.call_args.args[1], self.PCM)

    def test_anahtarsiz_kisa_uzun_ve_bos_ses_kota_harcamaz(self):
        self.assertEqual(self.c.post("/uygulama/duy", data=self.PCM).status_code, 401)
        self.assertEqual(self._duy(b"")[0], 400)
        self.assertEqual(self._duy(b"\0" * (U.SES_EN_AZ_BAYT - 2))[0], 400)
        self.assertEqual(self._duy(b"\0" * (ayarlar.MAX_ASK_BYTES + 2))[0], 413)
        self.stt.assert_not_called()
        self.assertEqual(K.gunluk_sohbet_oku(), 0)
        self.assertEqual(self._duy(b"\1" * ayarlar.MAX_ASK_BYTES)[0], 200)   # tam 6 sn geçer

    def test_robot_mesgul_ya_da_cevrimdisiyken_ses_cevrilmez(self):
        for durum in ("LISTENING", "THINKING", "TALKING"):
            self._robot(durum)
            self.assertEqual(self._duy()[0], 409)
        self._robot("IDLE")
        with patch.object(U, "_cevrimici_mi", return_value=False):
            self.assertEqual(self._duy()[0], 503)
        self.stt.assert_not_called()
        self.assertEqual(K.gunluk_sohbet_oku(), 0)

    def test_konusma_yoksa_metin_bos_doner(self):
        for ham in ("", " ", "...", "a", "\n"):
            with self.subTest(ham):
                self.stt.return_value = (ham, None)
                self.assertEqual(self._duy(), (200, {"metin": ""}))
        self.stt.return_value = ("Saat\nkaç?\x07", "sahte")
        self.assertEqual(self._duy()[1], {"metin": "Saat kaç?"})

    def test_kota_ve_openai_hatasi_robot_cevrimdisi_gibi_gorunmez(self):
        with patch.dict(os.environ, {"PITIRCIK_GUNLUK_SINIR": "0"}):
            self.assertEqual(self._duy(), (429, {"hata": "Günlük soru sınırı doldu."}))
        self.stt.side_effect = RuntimeError("ag")
        kod, govde = self._duy()
        self.assertEqual((kod, "çevrilemedi" in govde["hata"]), (502, True))
        with patch.object(K, "_client", None):
            self.assertEqual(self._duy()[0], 502)


if __name__ == "__main__":
    unittest.main()
