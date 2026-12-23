"""Gerçek kart, ağ ve kişisel kayıt gerektirmeyen regresyon testleri."""
from concurrent.futures import ThreadPoolExecutor
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import alarmlar
import asistan_araclari as A
import ayarlar
import karakter as C
import pitircik_kopru as K
import robot_kimlik


class Gelisim(unittest.TestCase):
    def setUp(self):
        yol = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.multiple(ayarlar, KAYIT_KLASORU=yol, SAYAC_DOSYASI=yol / "sayac.json",
                                         YAPILACAKLAR_DOSYASI=yol / "liste.json"))
        self.enterContext(patch.object(robot_kimlik, "anahtar", return_value=None))
        C.ayarla(None)
        self.api = K.app.test_client()
        self.h = {"X-Uygulama-Anahtari": K.uygulama_api.anahtar_al()}
        self.p = dict(ad="Ada", favori="müziği", otonom=True, uyku=True)
        self.d = dict(m=82, e=80, s=8, h=.2, i=3, durum="IDLE", teslim_baslangic="1234567890abcdef")
        self.yol = "/uygulama/karakter"

    def test_nabiz_hassasiyeti_ve_oyun(self):
        veri = dict(self.d, i=15.9, h=.29996, oyun_dokun=13, oyun_hareket=6)
        self.api.post("/robot/nabiz", json=veri)
        robot = self.api.get("/uygulama/durum", headers=self.h).json["robot"]
        for alan in ("i", "h", "oyun_dokun", "oyun_hareket"):
            self.assertEqual(robot[alan], veri[alan])
        self.assertEqual(K.uygulama_api._komut_cevir("bulanik", veri)[0], "/bulanik 8 0.29996 15.9")
        self.assertNotIn("oyun_dokun", K.uygulama_api._nabiz_dogrula(self.d))

    def test_kumanda_metin_sinirlari(self):
        u = K.uygulama_api
        with patch.object(u, "_mesgul_kontrol", return_value=None), patch.object(
                u, "_kuyruga_al", return_value={"ok": True}) as kuyruk:
            for komut, sinir in (("soyle", 248), ("sor", 250)):
                yol = "/uygulama/" + komut
                for metin in ("a" * 200, "ş" * (sinir // 2)):
                    cevap = self.api.post(yol, json={"metin": metin}, headers=self.h)
                    self.assertEqual(cevap.status_code, 200)
                    kuyruk.assert_called_with("komut", "/" + komut + " " + metin)
                kuyruk.reset_mock()
                for metin in ("a" * 204, "a" * 200 + " son", "ş" * (sinir // 2) + "a"):
                    cevap = self.api.post(yol, json={"metin": metin}, headers=self.h)
                    self.assertEqual(cevap.status_code, 400)
                kuyruk.assert_not_called()

    def test_profil(self):
        self.assertEqual(self.api.get(self.yol).status_code, 401)
        self.assertEqual(self.api.post(self.yol, json={}, headers=self.h).status_code, 400)
        self.assertIsNone(self.api.get(self.yol, headers=self.h).json["profil"])
        self.api.post(self.yol, json=self.p, headers=self.h)
        self.assertIn("Ada", K._dogrudan_arac("Adım ne?", {})[0]["cevap"])
        self.assertIn("müziği", K._dogrudan_arac("Neyi severim?", {})[0]["cevap"])
        self.api.delete(self.yol, headers=self.h)
        self.assertIsNone(C.oku())

    def test_ogrenme(self):
        self.assertEqual(self.api.post("/robot/nabiz", json=self.d).json["komutlar"], [])
        C.ayarla(self.p)
        for s in [1, 2, 2]:
            self.api.post("/robot/nabiz", json=dict(self.d, s=s))
        durum = self.api.get("/uygulama/durum", headers=self.h).json["robot"]
        self.assertEqual(durum["karakter"]["sevgi"], 22)
        self.assertEqual(C.oku()["guven"], 51)
        self.api.post("/robot/nabiz", json=dict(self.d, h=1.3))
        self.assertEqual(C.oku()["guven"], 48)
        # Robot konuşurken nabız atamaz: sosyalliği cevaplanan soru artırır.
        with patch.object(K, "_client", object()), patch.object(K, "_ses_cevabi", return_value="ok"), \
                patch.object(K, "llm_cagri", return_value=({"cevap": "Selam!"}, None, [], {})):
            K.isle("Merhaba", 0.0, None, 50, 50, None, 0.0)
            self.assertEqual(C.oku()["sosyal"], 12)
            K.isle("", 0.0, None, 50, 50, None, 0.0)                 # "duyamadım" sohbet sayılmaz
        self.assertEqual(C.oku()["sosyal"], 12)

    def test_tepkiler(self):
        C.ayarla(self.p)
        for an in range(90):
            self.assertIsNone(C.nabiz(self.d.copy(), "a", an, True))
        self.assertIsNone(C.nabiz(self.d.copy(), "a", 90, False))
        self.assertIsNone(C.nabiz(dict(self.d, durum="LISTENING"), "a", 91, True))
        self.assertIsNone(C.nabiz(self.d.copy(), "a", 92, True))
        self.assertEqual(C.nabiz(self.d.copy(), "a", 93, True), "/yuz happy")
        self.assertIsNone(C.nabiz(self.d.copy(), "a", 94, True))
        for an in range(95, 183):
            self.assertIsNone(C.nabiz(dict(self.d, e=15, i=90), "a", an, True))
        self.assertEqual(C.nabiz(dict(self.d, e=15, i=90), "a", 183, True), "/yuz sleepy")
        C.ayarla(dict(self.p, otonom=False, uyku=False))
        for an in range(200):
            self.assertIsNone(C.nabiz(self.d.copy(), "a", an, True))

    def test_bozuk_profil(self):
        C._yol().write_text("{}", encoding="utf-8")
        self.assertEqual(self.api.post("/robot/nabiz", json=self.d).status_code, 200)
        self.assertEqual(self.api.delete(self.yol, headers=self.h).status_code, 200)

    def test_eski_form_silinen_profili_diriltemez(self):
        eski = self.api.post(self.yol, json=self.p, headers=self.h).json["profil"]
        self.api.delete(self.yol, headers=self.h)
        self.assertEqual(self.api.post(self.yol, json=eski, headers=self.h).status_code, 409)
        self.assertIsNone(C.oku())
        yeni = self.api.post(self.yol, json=self.p, headers=self.h).json["profil"]
        self.assertNotEqual(eski["revizyon"], yeni["revizyon"])
        self.assertEqual(self.api.post(self.yol, json=eski, headers=self.h).status_code, 409)

    def test_eski_ekran_guncel_profili_silemez(self):
        eski = self.api.post(self.yol, json=self.p, headers=self.h).json["profil"]
        yeni = self.api.post(self.yol, json=dict(eski, ad="Ece"), headers=self.h).json["profil"]
        for surum, kod in [(eski["revizyon"], 409), ("", 409), (yeni["revizyon"], 200)]:
            r = self.api.delete(self.yol, query_string={"revizyon": surum}, headers=self.h)
            self.assertEqual(r.status_code, kod)
            if kod == 409:
                self.assertEqual(C.oku()["ad"], "Ece")
        self.assertIsNone(C.oku())

    def test_es_zamanli_formlar(self):
        eski = C.ayarla(self.p)
        def gonder(ad):
            with K.app.test_client() as c:
                return c.post(self.yol, json=dict(eski, ad=ad), headers=self.h).status_code
        with ThreadPoolExecutor(4) as havuz:
            self.assertEqual(sorted(havuz.map(gonder, "ABCD")), [200, 409, 409, 409])

    def test_eski_profil_ve_puan(self):
        C._yol().write_text(json.dumps(dict(self.p, guven=49, sevgi=20, sosyal=12)))
        form = self.api.get(self.yol, headers=self.h).json["profil"]
        self.assertEqual(form["revizyon"], C.oku()["revizyon"])
        C.nabiz(dict(self.d, s=1), "x", 1, True)
        C.nabiz(dict(self.d, s=2), "x", 2, True)
        sonuc = self.api.post(self.yol, json=dict(form, ad="Ece"), headers=self.h)
        self.assertEqual(sonuc.json["profil"]["guven"], 50)
        self.assertIn("Ece", K._dogrudan_arac("Beni hatırlıyor musun?", {})[0]["cevap"])
        self.assertIn("Ece", K._dogrudan_arac("Aramız nasıl?", {})[0]["cevap"])
        self.assertEqual(self.api.post(self.yol, json=self.p, headers=self.h).status_code, 409)

    def test_soru_sinirlari(self):
        u = K.uygulama_api
        self.enterContext(patch.object(u, "_teslimler", type(u._teslimler)()))
        self.api.post("/robot/nabiz", json=self.d)
        for soru, kod in [("a"*201, 400), ("ş"*125+"a", 400), ("ş"*125, 200),
                          ("a"*200, 200), ("🙂"*63, 400)]:
            n = len(u._teslimler)
            r = self.api.post("/uygulama/sor", json={"metin": soru}, headers=self.h)
            self.assertEqual(r.status_code, kod)
            self.assertEqual(len(u._teslimler), n + (kod == 200))
            if kod == 200:
                self.assertEqual(u._teslimler[-1][2]["komut"], "/sor " + soru)

    def test_depolama_hatasi_kota_degil(self):
        self.enterContext(patch.object(K, "_client", object()))
        def sor():
            return self.api.post("/ask_text", json={"soru": "deneme"})
        with patch.object(K.os, "replace", side_effect=OSError):
            self.assertEqual(sor().status_code, 503)
        for ham in ("{}", "[]", "{", '{"tarih":"2026-01-01","sayi":-1}'):
            ayarlar.SAYAC_DOSYASI.write_text(ham)
            self.assertEqual(sor().status_code, 503)
            self.assertEqual(ayarlar.SAYAC_DOSYASI.read_text(), ham)
        ayarlar.SAYAC_DOSYASI.unlink()
        with patch.object(K, "gunluk_sinir", return_value=0):
            self.assertEqual(sor().status_code, 429)

    def test_yeni_kart_ve_sessiz_durumlar(self):
        C.ayarla(self.p)
        d = dict(self.d, mimik=True)
        for an in range(90):
            self.assertIsNone(C.nabiz(d.copy(), "a", an, True))
        for an, ayar in enumerate((dict(canli=False), dict(gece_kisik=True),
                                   dict(sayaclar_ham="Z=60"), dict(cevrimdisi=True)), 90):
            self.assertIsNone(C.nabiz(dict(d, **ayar), "a", an, True))
        self.assertEqual(C.nabiz(d.copy(), "a", 94, True), "/mimik happy")
        for an in range(95, 202):
            self.assertIsNone(C.nabiz(d.copy(), "a", an, True))
        self.assertIsNone(C.nabiz(d.copy(), "b", 202, True))

    def test_kota_es_zamanli(self):
        with patch.object(K, "gunluk_sinir", return_value=7):
            with ThreadPoolExecutor(8) as havuz:
                izinler = list(havuz.map(lambda _: K.sayac_kontrol_ve_artir(), range(32)))
            self.assertEqual(izinler.count(True), 7)
            self.assertEqual(izinler.count(False), 25)
            self.assertEqual(K.gunluk_sohbet_oku(), 7)

    def test_kopru_kart_uyumu(self):
        u = K.uygulama_api
        for alan in ("_teslimler", "_eylemler", "_komutlar", "_robot_istekleri"):
            self.enterContext(patch.object(u, alan, type(getattr(u, alan))()))
        for yeni, beklenen in ((True, "/mimik happy"), (False, "/yuz happy")):
            C.ayarla(self.p)
            d = dict(self.d, mimik=True) if yeni else self.d.copy()
            def nabiz(an, **ek):
                with patch.object(u, "_simdi", return_value=an):
                    r = self.api.post("/robot/nabiz", json=dict(d, **ek))
                    self.assertEqual(r.status_code, 200)
                    return r.json["komutlar"]
            for an in range(0, 90, 10):
                self.assertEqual(nabiz(an), [])
            self.assertEqual(nabiz(90, alarm_kurulu="01" * 8), [])
            self.assertEqual(nabiz(91), [beklenen])
            self.assertEqual(nabiz(92), [])

    def test_gorev(self):
        yol = "/uygulama/yapilacaklar"
        ayarlar.YAPILACAKLAR_DOSYASI.write_text('[{"metin":"A"},{"metin":"B"},{"metin":"C"}]')
        kimlik = self.api.get(yol, headers=self.h).json["maddeler"][1]["id"]
        A._yapilacak_tamamla({"madde": "1"}, {})
        for kod in (200, 404):
            self.assertEqual(self.api.delete(yol + "?id=" + kimlik, headers=self.h).status_code, kod)
        self.assertEqual([m["metin"] for m in A._yapilacak_oku()], ["C"])

    def test_alarm(self):
        t = datetime(2026, 12, 10, 5, 55, tzinfo=timezone.utc)
        an = int(t.timestamp())
        alarmlar.kur("10:00", simdi=t)
        x = alarmlar.nabiz(an, "", "", "")["olay"]
        alarmlar.nabiz(an+1, x, "", "")
        alarmlar.kur("09:00", simdi=t)
        y = alarmlar.nabiz(an+2, x, "", "")["olay"]
        alarmlar.nabiz(an+3, y, "", "")
        self.assertEqual([a["durum"] for a in alarmlar.liste(an+3)], ["kuruldu", "bekliyor"])
        self.assertEqual(alarmlar.nabiz(an+300, "", y, y)["olay"], x)

    def test_kota(self):
        with patch.object(K.os, "replace", side_effect=OSError):
            self.assertFalse(K.sayac_kontrol_ve_artir())
        with patch.object(K, "gunluk_sinir", return_value=1):
            self.assertTrue(K.sayac_kontrol_ve_artir())
            self.assertFalse(K.sayac_kontrol_ve_artir())


if __name__ == "__main__":
    unittest.main()
