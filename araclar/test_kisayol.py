"""Masaüstü kısayollarının testleri. Robota, köprüye ve laptopun Wi-Fi'ına dokunmaz.

    .venv\\Scripts\\python.exe araclar\\test_kisayol.py
"""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path[:0] = [str(Path(__file__).resolve().parent)]
import kisayol as K  # noqa: E402
import wifi_arayuzu as A  # noqa: E402
from test_wifi_arayuzu import Saat, SahteLaptop, SahteRobot, _ag  # noqa: E402

TEL, PC, ANAHTAR = K.TELEFON_AGI, "BARAN-PC 4417", "deneme_anahtari_0123456789"
OKUL = dict(SahteLaptop.WIFI, ip="10.20.33.44", onek=16)


class Laptop(SahteLaptop):
    """etkin: laptopun hotspot'unun durumu. baglan: laptopu_bagla çağrılınca geçilecek kart."""

    def __init__(self, *kartlar, etkin=None, sifreler=None, baglan=None, tailscale=None, **k):
        super().__init__(*kartlar, **k)
        self.etkin, self.sifreler, self.baglan, self.ts = etkin, {TEL: "telefon şifresi"} if sifreler is None else sifreler, baglan, tailscale
        self.baglanan, self.acilan_port = [], 0

    def etkin_nokta(self):
        return self.etkin

    def kayitli_sifre(self, ad):
        return self.sifreler.get(ad, "")

    def laptopu_bagla(self, ad):
        self.baglanan.append(ad)
        if self.baglan:
            self.kart, self.bagli = [*self.SANAL, self.baglan], ad

    def tailscale(self):
        return self.ts

    def SeriPort(self, port):
        self.acilan_port += 1
        return super().SeriPort(port)


def acik(**k):
    return {"acik": True, "ad": PC, "sifre": "laptop şifresi", "bant": 1, **k}


class Hat(SahteRobot):
    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass


class Gecis(unittest.TestCase):
    def setUp(self):
        self.klasor = Path(self.enterContext(tempfile.TemporaryDirectory()))
        (self.klasor / "uygulama_anahtari.txt").write_text(ANAHTAR, encoding="ascii")
        self.saat, self.adimlar = Saat(), []
        self.enterContext(patch.object(K.time, "sleep", lambda sn: None))
        self.enterContext(patch.object(A.Merkez, "kopru_acik_mi", lambda m: True))
        self.durum = {"robot": {}}
        self.enterContext(patch.object(A, "yerelden", lambda port, yol, *a, **k: {"openai": True} if yol == "/ping" else self.durum))

    def gecir(self, kime, laptop, aglar=None):
        self.laptop, self.m = laptop, A.Merkez(laptop, 9, self.klasor)
        self.robot = laptop.hat = Hat(self.saat, aglar if aglar is not None else {
            TEL: ("telefon şifresi", "10.203.174.130", 200), PC: ("laptop şifresi", "192.168.137.55", 200)}, "Eski ağ", "eskisifre")

        def bagla(hat, hedef, sifre, *a, asil=A.robotu_bagla):
            with patch.object(A, "time", self.saat):
                return asil(hat, hedef, sifre, *a)
        with patch.object(A, "robotu_bagla", bagla):
            return K.gecir(kime, self.m, self.adimlar.append)

    def durur(self, kime, laptop, baslik):
        """Uyarı çıkar, robotun portu hiç açılmaz ve robotun ağı aynı kalır."""
        with self.assertRaises(K.Dur) as h:
            self.gecir(kime, laptop)
        self.assertIn(baslik, h.exception.baslik)
        self.assertIn(K.DOKUNULMADI, h.exception.aciklama)
        self.assertEqual((laptop.acilan_port, self.robot.gelenler, self.robot.ssid), (0, [], "Eski ağ"))
        return h.exception

    def test_telefona_gecer(self):
        self.assertEqual(self.gecir("telefon", Laptop(SahteLaptop.WIFI, bagli=TEL)), ("gecti", TEL))
        self.assertEqual((self.robot.ssid, self.robot.sifre), (TEL, "telefon şifresi"))
        self.assertIn("/kopru 10.203.174.228", self.robot.gelenler)
        self.assertEqual((self.klasor / "robot_agi.txt").read_text(), "10.203.174.228/24")
        self.assertEqual(self.laptop.baglanan, [])

    def test_laptop_okul_agindaysa_o_da_telefona_gecer(self):
        laptop = Laptop(OKUL, bagli="BARU-OGRENCI", aglar=[_ag(TEL)], baglan=SahteLaptop.WIFI)
        self.assertEqual(self.gecir("telefon", laptop), ("gecti", TEL))
        self.assertEqual(laptop.baglanan, [TEL])

    def test_telefon2_laptopun_agina_gecer(self):
        ark = "Arkadaşın iPhone'u"
        laptop = Laptop(SahteLaptop.WIFI, bagli=ark, aglar=[_ag(ark), _ag(TEL)], sifreler={ark: "arkadaş şifresi"})
        self.assertEqual(self.gecir("telefon2", laptop, {ark: ("arkadaş şifresi", "10.203.174.131", 200)}), ("gecti", ark))
        self.assertEqual((self.robot.ssid, self.robot.sifre), (ark, "arkadaş şifresi"))
        self.assertIn("/kopru 10.203.174.228", self.robot.gelenler)
        self.assertEqual(laptop.baglanan, [])

    def test_telefon2_hazir_degilse_robota_dokunulmaz(self):
        self.durur("telefon2", Laptop(), "bağlı değil")
        self.durur("telefon2", Laptop(SahteLaptop.WIFI, bagli=TEL), "senin telefonunda")
        self.durur("telefon2", Laptop(SahteLaptop.WIFI, bagli="Ali", aglar=[_ag("Ali", bantlar=("5",))], sifreler={"Ali": "x"}), "5 GHz")
        self.durur("telefon2", Laptop(SahteLaptop.WIFI, bagli="Ali", aglar=[_ag("Ali")]), "kayıtlı şifre yok")
        # Yurt ya da kafe: şifresi kayıtlı ama ağ geniş. Köprü oradan gelen robotu kabul etmez.
        self.durur("telefon2", Laptop(OKUL, bagli="Yurt", aglar=[_ag("Yurt")], sifreler={"Yurt": "yurt şifresi"}), "hotspot'u değil")
        self.durur("telefon2", Laptop(OKUL, bagli="BARU-OGRENCI"), "hotspot'u değil")

    def test_laptopa_gecer(self):
        laptop = Laptop(OKUL, SahteLaptop.ETKIN, bagli="BARU-OGRENCI", etkin=acik())
        self.assertEqual(self.gecir("laptop", laptop), ("gecti", PC))
        self.assertEqual((self.robot.ssid, self.robot.sifre), (PC, "laptop şifresi"))
        self.assertIn("/kopru 192.168.137.1", self.robot.gelenler)

    def test_ikisi_birden_acikken_de_dogru_aga_gider(self):
        for kime, ag, adres in (("telefon", TEL, "10.203.174.228"), ("laptop", PC, "192.168.137.1")):
            with self.subTest(kime):
                self.assertEqual(self.gecir(kime, Laptop(SahteLaptop.WIFI, SahteLaptop.ETKIN, bagli=TEL, etkin=acik())), ("gecti", ag))
                self.assertIn(f"/kopru {adres}", self.robot.gelenler)

    def test_hazir_degilse_robota_dokunulmaz(self):
        okulda = {"bagli": "BARU-OGRENCI"}
        e = self.durur("laptop", Laptop(OKUL, etkin=acik(acik=False), **okulda), "hotspot'u kapalı")
        self.assertEqual(e.dugme[1], "ms-settings:network-mobilehotspot")
        self.durur("laptop", Laptop(OKUL, SahteLaptop.ETKIN, etkin=acik(bant=2), **okulda), "5 GHz")
        self.durur("laptop", Laptop(OKUL, etkin=acik(), **okulda), "tam açılmadı")
        self.durur("laptop", Laptop(etkin=None), "internet yok")
        self.durur("telefon", Laptop(OKUL, aglar=[_ag("Komşu")], **okulda), "hotspot'u kapalı")
        self.durur("telefon", Laptop(OKUL, aglar=[_ag(TEL, bantlar=("5",))], **okulda), "5 GHz")
        self.durur("telefon", Laptop(OKUL, aglar=[_ag(TEL)], sifreler={}, **okulda), "şifresini Windows bilmiyor")
        self.durur("telefon", Laptop(OKUL, aglar=[_ag(TEL)], **okulda), "giremedi")

    def test_kablo_takili_degilse(self):
        laptop = Laptop(SahteLaptop.WIFI, bagli=TEL)
        laptop.portlar = []
        self.durur("telefon", laptop, "takılı değil")

    def test_zaten_oradaysa_hemen_biter(self):
        self.durum = {"robot": {"cevrimici": True, "son_gorulme_sn": 0.5, "ip": "10.203.174.130"}}
        laptop = Laptop(SahteLaptop.WIFI, bagli=TEL)
        self.assertEqual((self.gecir("telefon", laptop), laptop.acilan_port), (("zaten", TEL), 0))
        self.durum["robot"]["cevrimdisi"] = True            # çevrimdışı moddaki robot hazır sayılmaz
        self.assertEqual(self.gecir("telefon", Laptop(SahteLaptop.WIFI, bagli=TEL)), ("gecti", TEL))

    def test_giremezse_iki_kez_dener(self):
        with self.assertRaises(K.Dur) as h:
            self.gecir("telefon", Laptop(SahteLaptop.WIFI, bagli=TEL), aglar={})
        self.assertIn("giremedi", h.exception.baslik)
        self.assertEqual(sum(k.startswith("/sifre") for k in self.robot.gelenler), 2)

    def test_sifre_gunluge_dusmez(self):
        self.gecir("telefon", Laptop(SahteLaptop.WIFI, bagli=TEL))
        K.gunluk_yaz(self.m)
        self.assertNotIn("telefon şifresi", (self.klasor / "gecis_son.txt").read_text(encoding="utf-8") + "".join(self.adimlar))


class Qr(unittest.TestCase):
    def setUp(self):
        self.klasor = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.kodlar, self.denenen = {}, []

    def ayni(self, *kartlar, **k):
        m = A.Merkez(Laptop(*kartlar, **k), 5000, self.klasor)
        m.laptopa_bak()

        def dene(ip, port, anahtar):
            self.denenen.append((ip, port, anahtar))
            kod = self.kodlar.get(ip, 200)
            return kod.pop(0) if isinstance(kod, list) else kod
        with patch.object(K, "dene", dene):
            return K.qr_ayni(m, ANAHTAR), K.qr_uzak(m, ANAHTAR)

    def test_adres_secimi(self):
        for kartlar, bagli, ip in (((SahteLaptop.WIFI,), TEL, "10.203.174.228"),
                                   ((SahteLaptop.WIFI, SahteLaptop.ETKIN), TEL, "10.203.174.228"),      # telefon hotspot veriyor
                                   ((OKUL, SahteLaptop.ETKIN), "BARU-OGRENCI", "192.168.137.1")):
            q, _ = self.ayni(*kartlar, bagli=bagli)
            self.assertEqual((q["ip"], q["iyi"]), (ip, True))
            self.assertEqual(q["metin"], f"pitircik://eslestir?adres={ip}%3A5000&anahtar={ANAHTAR}")

    def test_calismayan_qr_gosterilmez(self):
        self.kodlar = {OKUL["ip"]: 403}
        q, _ = self.ayni(OKUL, bagli="BARU-OGRENCI")
        self.assertIsNone(q["metin"])
        self.assertIn("BARU-OGRENCI", q["not"])
        for kod in (0, 401):
            self.kodlar = {SahteLaptop.WIFI["ip"]: kod}
            self.assertIsNone(self.ayni(SahteLaptop.WIFI, bagli=TEL)[0]["metin"])
        self.assertIsNone(self.ayni()[0]["metin"])

    def test_telefon_adres_degistirince_kopruye_bildirilir(self):
        self.kodlar = {"10.9.8.7": [403, 200]}
        q, _ = self.ayni(dict(SahteLaptop.WIFI, ip="10.9.8.7"), bagli=TEL)
        self.assertTrue(q["iyi"])
        self.assertEqual((self.klasor / "robot_agi.txt").read_text(), "10.9.8.7/24")

    def test_tailscale(self):
        def ts(durum="Running", telefon=True, **k):
            return {"BackendState": durum, "Self": {"TailscaleIPs": ["fd7a::1", "100.97.44.27"], "Online": True, **k},
                    "Peer": {"x": {"OS": "android", "Online": telefon}}}
        for d, var, iyi in ((ts(), True, True), (ts(telefon=False), True, False), (ts(Online=False), True, False),
                            (ts("Stopped"), False, False), (None, False, False)):
            _, q = self.ayni(SahteLaptop.WIFI, bagli=TEL, tailscale=d)
            self.assertEqual((bool(q["metin"]), q["iyi"]), (var, iyi), q["not"])
        self.kodlar = {"100.97.44.27": 0}
        self.assertIsNone(self.ayni(SahteLaptop.WIFI, bagli=TEL, tailscale=ts())[1]["metin"])

    def test_kopru_ayni_metni_uretir(self):
        """Köprünün eşleştirme sayfası bu biçimi değiştirirse burası da değişmeli."""
        kaynak = (A.KOK / "kopru" / "uygulama_api.py").read_text(encoding="utf-8")
        self.assertIn("""f"pitircik://eslestir?adres={quote(adres, safe='')}&anahtar={quote(anahtar, safe='')}\"""", kaynak)


if __name__ == "__main__":
    unittest.main()
