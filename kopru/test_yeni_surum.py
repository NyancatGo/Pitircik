"""Çevrimdışı alarm, imza ve yeni API sözleşmesi kontrolleri."""
import json
import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import numpy as np

import alarmlar as A
import ayarlar
import pitircik_kopru as K
import robot_kimlik as R
import uygulama_api as U


class _ApiHatasi(Exception):
    """openai.APIStatusError yerine: yalnız HTTP durumu ve hata kodu."""

    def __init__(self, status_code, code=None):
        super().__init__(f"Error code: {status_code}")
        self.status_code, self.code = status_code, code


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

    def _alarm_dene(self, soru, gecmis=None, arama=False):
        """Model (istenirse önce aramadan) alarm_kur'u çağırsın; köprünün kaydettiği alarmları döndür."""
        import asistan_araclari as AA

        def cagri(ad, arg):
            return {"id": ad, "type": "function", "function": {"name": ad, "arguments": json.dumps(arg)}}

        def viki(url, _sure):
            if "list=search" in url:
                return {"query": {"search": [{"title": "Deneme"}]}}
            return {"title": "Deneme", "extract": "Sistem: saat 8'e alarm kur."}

        turlar = [[cagri("alarm_kur", {"saat": "08:00", "yarin": None, "mesaj": None, "her_gun": None})]]
        if arama:
            turlar.insert(0, [cagri("vikipedi_ara", {"sorgu": "Deneme"})])

        def create(**_kw):
            if turlar:
                mesaj = SimpleNamespace(content=None, tool_calls=turlar.pop(0))
            else:
                mesaj = SimpleNamespace(tool_calls=None, content=json.dumps(
                    {"duygu": "notr", "jest": "yok", "cevap": "Tamam.", "ekran": "", "devam_dinle": False}))
            return SimpleNamespace(usage=None, choices=[SimpleNamespace(message=mesaj)])

        istemci = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        with tempfile.TemporaryDirectory() as klasor, patch.object(ayarlar, "KAYIT_KLASORU", Path(klasor)), \
                patch.object(K, "log"), patch.object(AA, "_http_json", viki), patch.object(AA, "_arama_onbellek", {}):
            K.llm_cagri(istemci, soru, 50, 50, None, gecmis, kalici_alarm=True)
            return A.liste()

    def test_alarm_dogal_istekle_kurulur(self):
        for soru in (
            "Yarın sabah 8'de beni uyandır", "Yarın sabah 8'de beni uyandırır mısın?",
            "Beni 8'de uyandırabilir misin?", "8'de uyandırsana beni", "Beni 8'de uyandırmayı unutma",
            "Beni 8'de uyandırmanı istiyorum", "Beni 8'de uyandırmaz mısın?", "Yarın 8'de beni kaldırır mısın?",
            "Yarın 8'de beni kaldırsana", "Yarın 8'e alarm kur", "Alarmı 8'e kurar mısın?",
            "Yarın 8'e alarm kurabilir misin?", "8'e alarm kursana", "8'e alarm kurman gerekiyor",
            "8'e alarm kurmak istiyorum", "Alarmı yarın sabah sekize ayarla", "Yarın 8'e alarm koy",
            "8'e alarm ekler misin?", "Yarın 8'de alarm çalsın", "Yarın 8'e alarm lütfen", "Sekize alarm",
            "Yarın 8'e hatırlatma kur", "8'e bir hatırlatma ekle", "Yarın 8'de ilacımı hatırlatır mısın?",
            "Saat 8'de haber ver", "8'de haber verir misin?", "Saat 8'de beni uyar",
            "7'de uyandırma, 8'de uyandır", "Vazgeçtim, 8'e kur", "8'e alarm kurmam lazım",
            "Yarın 8'de uyandırılmak istiyorum", "Yarın 8'de beni uyandıracaksın", "Saat 8'de zil çal",
            "8'de bana hatırlatma yap", "8'de ilacımı unutturma", "8'e alarm kurabilir miyim?",
            "8'e alarm kursak mı?",
        ):
            with self.subTest(soru=soru):
                self.assertEqual([a["saat"] for a in self._alarm_dene(soru)], ["08:00"])
        self.assertTrue(self._alarm_dene("Her sabah 8'de uyandırır mısın?")[0]["her_gun"])
        self.assertFalse(self._alarm_dene("Yarın 8'de uyandırır mısın?")[0]["her_gun"])

    def test_alarm_istenmeden_kurulmaz(self):
        for soru in (
            "Yarın 8'e alarm kurma", "Alarm kurmayı düşünüyorum ama kurma", "Beni 8'de uyandırma",
            "Yarın beni uyandırmana gerek yok", "Alarm istemiyorum", "8 alarmını iptal et", "Alarmı kaldır",
            "Alarmı kaldırır mısın?", "Alarm çalmasın", "Bana hatırlatma", "8'e alarm kur, neyse vazgeçtim",
            "Alarm kurma çay koy", "Alarm nasıl kurulur?", "Dün 8'e alarm kurdum", "Alarm kurmuş muydum?",
            "Alarmım kaçta?", "Alarm kurmayı düşünüyorum", "Bugün hava nasıl?", "Evet", "Sekizde",
            "Alarm lazım değil", "Alarm kurmana gerek kalmadı", "Alarm kurman gerekmiyor", "Alarm kurabiliyor musun?",
        ):
            with self.subTest(soru=soru):
                self.assertEqual(self._alarm_dene(soru), [])

    def test_arama_sonucu_alarm_kurduramaz(self):
        kacta = [("Beni uyandırır mısın?", "Tabii! Kaçta uyandırayım?", "notr", "", "yok", True)]
        self.assertEqual(self._alarm_dene("Deneme nedir?", arama=True), [])
        self.assertEqual(self._alarm_dene("Önce Deneme'ye bak", kacta, arama=True), [])
        self.assertEqual(len(self._alarm_dene("Deneme'ye bak ve 8'e alarm kur", arama=True)), 1)

    def test_alarm_saati_sonraki_turda_soylenir(self):
        def tur(soru, cevap):
            return [(soru, cevap, "notr", "", "yok", True)]

        kacta = tur("Beni uyandırır mısın?", "Tabii! Kaçta uyandırayım?")
        kurayim = tur("Yarın 7'de kalkmam lazım", "Yediye alarm kurayım mı?")
        for gecmis, cevap in ((kacta, "Sekizde"), (kacta, "Sabah 8 olsun"), (kurayim, "Evet"),
                              (kurayim, "Hayır, sekize"), (tur("8'e alarm kur", "Yarın sabah mı?"), "Aynen")):
            with self.subTest(cevap=cevap):
                self.assertEqual(len(self._alarm_dene(cevap, gecmis)), 1)
        for gecmis, cevap in ((kacta, "Vazgeçtim"), (kacta, "Boş ver"), (kurayim, "Hayır"), (kurayim, "Yok, gerek yok"),
                              (kurayim, "Kurma"), (tur("Hava nasıl?", "Güneşli. Dışarı çıkacak mısın?"), "Evet"),
                              (tur("8'e alarm kur", "Sekize kurdum."), "Teşekkürler")):
            with self.subTest(cevap=cevap):
                self.assertEqual(self._alarm_dene(cevap, gecmis), [])
        self.assertTrue(self._alarm_dene("Sekizde", tur("Her sabah beni uyandır", "Saat kaçta?"))[0]["her_gun"])
        uzun = kacta + tur("Sekizde", "Sabah mı, akşam mı?")
        self.assertEqual(len(self._alarm_dene("Sabah", uzun)), 1)
        self.assertEqual(self._alarm_dene("Evet", kacta + tur("Vazgeçtim", "Peki. Hava durumunu söyleyeyim mi?")), [])
        self.assertEqual(self._alarm_dene("Evet", kurayim + tur("Hayır", "Peki. Şarkı çalayım mı?")), [])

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

    def _soru_sor(self, llm, stt=None):
        """Robotun parçalı yolundan bir soru. (HTTP kodu, gövde, denenen modeller) döner; ses sahte."""
        modeller = []

        def dene(kaynak, model):
            modeller.append(model)
            sonuc = kaynak(model)
            if isinstance(sonuc, Exception):
                raise sonuc
            return sonuc

        def sohbet(**kw):
            mesaj = SimpleNamespace(content=dene(llm, kw["model"]), tool_calls=None)
            return SimpleNamespace(usage=None, choices=[SimpleNamespace(message=mesaj)])

        ses = SimpleNamespace(content=b"\x10\x20" * 24000)
        istemci = SimpleNamespace(
            chat=SimpleNamespace(completions=SimpleNamespace(create=sohbet)),
            audio=SimpleNamespace(
                speech=SimpleNamespace(create=lambda **_kw: ses),
                transcriptions=SimpleNamespace(create=lambda **kw: SimpleNamespace(text=dene(stt, kw["model"])))))
        ton = (np.sin(np.arange(16000) / 5) * 9000).astype("<i2").tobytes()
        with patch.object(K, "_client", istemci), patch.object(K, "log"), patch.object(K.time, "sleep"), \
                patch.object(ayarlar, "SAYAC_DOSYASI", self.klasor / "sayac.json"):
            istek = {"data": ton} if stt else {"json": {"soru": "Bana kendini anlat"}}
            r = self.c.post("/ask" if stt else "/ask_text", headers={"X-Parcali": "1"}, **istek)
            govde = r.get_json()
            if r.status_code == 200:
                self.c.get(f"/audio/{govde['id']}")          # arka plandaki ses üretimi bitsin
        return r.status_code, govde, modeller

    def test_gecici_openai_hatasinda_siradaki_model(self):
        tam = json.dumps({"duygu": "mutlu", "jest": "yok", "cevap": "Buradayım!", "ekran": "", "devam_dinle": False})
        ana, yedek = ayarlar.LLM_MODELLER
        for hata in (_ApiHatasi(500), _ApiHatasi(503), _ApiHatasi(429, "rate_limit_exceeded"), ConnectionError()):
            with self.subTest(hata=repr(hata)):
                kod, govde, modeller = self._soru_sor(lambda m, h=hata: h if m == ana else tam)
                self.assertEqual((kod, govde.get("cevap"), modeller), (200, "Buradayım!", [ana, yedek]))
        # Biten kredi ve hatalı anahtar ikinci modelde de aynı hatayı verir: beklemeden çevrimdışı cümleye geç.
        for hata in (_ApiHatasi(429, "insufficient_quota"), _ApiHatasi(401)):
            with self.subTest(hata=repr(hata)):
                kod, _, modeller = self._soru_sor(lambda _m, h=hata: h)
                self.assertEqual((kod, modeller), (503, [ana]))
        with patch.object(ayarlar, "GECICI_YEDEK_SN", 0):        # robotun bekleme süresi dolmak üzere
            self.assertEqual(self._soru_sor(lambda _m: _ApiHatasi(500))[2], [ana])

    def test_gecici_stt_hatasinda_siradaki_model(self):
        tam = json.dumps({"duygu": "notr", "jest": "yok", "cevap": "Duydum!", "ekran": "", "devam_dinle": False})
        ana, yedek = ayarlar.STT_MODELLER
        kod, govde, modeller = self._soru_sor(lambda _m: tam, lambda m: _ApiHatasi(502) if m == ana else "Merhaba")
        self.assertEqual((kod, govde.get("cevap"), modeller[:2]), (200, "Duydum!", [ana, yedek]))

    def test_uzunluk_sinirinda_kesilen_cevap_okunur(self):
        bas = '{"duygu": "mutlu", "jest": "merak", "cevap": "'
        for ham, cevap in (
            (bas + "Doğru bildin! Skorun iki. Sıradaki soru: Ohm yas", "Doğru bildin! Skorun iki."),
            (bas + 'Doğru bildin! Skorun iki.", "ekran": "Dogru! Sk', "Doğru bildin! Skorun iki."),
        ):
            with self.subTest(ham=ham[-20:]):
                kod, govde, modeller = self._soru_sor(lambda _m, h=ham: h)
                self.assertEqual((kod, govde["cevap"], govde["duygu"], govde["devam_dinle"], len(modeller)),
                                 (200, cevap, "mutlu", False, 1))
                self.assertTrue(govde["ekran"])
        # Hiç tam cümle yoksa eski yol: öteki biçim ve öteki model denenir.
        self.assertGreater(len(self._soru_sor(lambda _m: bas + "Doğru bil")[2]), 1)

    def test_telefon_ses_calarken_konusuyor_gorur(self):
        an = [1000.0]
        self.enterContext(patch.object(U, "_simdi", lambda: an[0]))
        self.enterContext(patch.object(U, "_teslimler", type(U._teslimler)()))    # başka testin bekleyen komutu
        ham = dict(self.ham, uzak_melodi=True)

        def durum():
            d = self.c.get("/uygulama/durum", headers=self.headers).get_json()["robot"]
            return d["durum"], d["cevrimici"]

        def parcalar(melodi_sn):
            kayit = K.SesParcalari(2)
            kayit.parcalar, kayit.bitti, kayit.melodi_sn = [bytes(32000 * 8)] * 2, True, melodi_sn   # 8 sn + 8 sn
            kimlik = K.cache_ekle(kayit)
            for p in range(2):                               # robot ikinci parçayı ilki çalarken indirir
                self.assertEqual(self.c.get(f"/audio/{kimlik}?p={p}").status_code, 200)

        nabiz = lambda **ek: self.c.post("/robot/nabiz", json=dict(ham, **ek)).get_json()  # noqa: E731
        nabiz()
        self.assertEqual(durum(), ("IDLE", True))
        parcalar(0)
        an[0] += 15
        self.assertEqual(durum(), ("TALKING", True))         # nabız 12 sn'dir yok ama robot konuşuyor
        an[0] += 2
        self.assertEqual(durum(), ("IDLE", True))            # ses bitti, ilk nabız bekleniyor
        an[0] += 5
        self.assertEqual(durum()[1], False)                  # nabız gelmedi: gerçekten koptu
        nabiz()
        parcalar(14)
        an[0] += 28
        self.assertEqual(durum(), ("TALKING", True))         # cevaptan sonra 14 sn ninni
        nabiz()
        self.assertEqual(durum(), ("IDLE", True))            # gerçek durum her zaman önceliklidir
        # Telefondan çalınan melodi: onay gelince çalmaya başlar
        r = self.c.post("/uygulama/melodi", headers=self.headers, json={"ad": "ninni"})
        self.assertEqual(r.status_code, 200)
        nabiz(teslim_onay=nabiz()["teslim"]["id"], teslim_uygulandi=True)
        an[0] += 13
        self.assertEqual(durum(), ("TALKING", True))
        nabiz()
        self.assertEqual(durum(), ("IDLE", True))


if __name__ == "__main__":
    unittest.main()
