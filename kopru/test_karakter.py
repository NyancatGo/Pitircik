"""Gerçek kart, ağ ve kişisel kayıt gerektirmeyen regresyon testleri."""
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
        self.api.post("/robot/nabiz", json=dict(self.d, h=1.3, durum="TALKING"))
        self.assertEqual(C.oku()["guven"], 48)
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
