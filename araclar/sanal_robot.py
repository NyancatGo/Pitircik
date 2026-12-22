"""Sanal robot: Pıtırcık 2.5'in köprüyle HTTP konuşmasını taklit eder (nabız, teslim onayı, soru, ses, sayaç, alarm).

Köprüyü, protokolü ve telefon uygulamasını robot olmadan sınamak içindir. Yüz, bulanık mantık, ses ve Wi-Fi
sınanmaz; bunlar için araclar/test_sanal_kart.py (gerçek firmware) ve fiziksel prova gerekir.

    python araclar/kabul_koprusu.py --kayit-klasoru ciktilar/aday/deneme --port 5055      # 1. pencere
    python araclar/sanal_robot.py --port 5055                                             # 2. pencere

Komut satırında: d dokun · s <soru> · k koptu/geldi · y yeniden başla · q çık. Gerçek köprüye (5000) bağlanmaz.
"""
import argparse
import hashlib
import hmac
import http.client
import json
import os
import random
import secrets
import sys
import threading
import time

SURUM = "2.5"
NABIZ_SN, NABIZ_BOS_SN, NABIZ_YAVAS_SN, NABIZ_ERKEN_SN = 1.0, 1.5, 10.0, 0.3
BOS = ("IDLE", "HAPPY", "SAD", "SURPRISED", "SLEEPY")


class KoprudenYok(OSError):
    pass


class SanalRobot:
    """Firmware'deki gibi tek ağ görevi: soru ya da anons sürerken nabız atılmaz."""

    def __init__(self, port, sunucu="127.0.0.1", hiz=1.0, sessiz=True, tohum=None):
        self.port, self.sunucu, self.hiz, self.sessiz = port, sunucu, hiz, sessiz
        self.z = random.Random(tohum)
        self.kilit = threading.RLock()
        self.ses, self.uyku_sn, self.cevrimdisi = 85, 60, False
        self.ayar = {"sohbet": True, "hmm": True, "yazi": False, "hareket": True, "alkis": True, "canli": True, "gece": True}
        self.alarm_denendi = self.alarm_caldi = ""      # kalıcı bellek: yeniden başlayınca silinmez
        self.ag_var, self.gunluk, self.uygulanan, self.soylenen, self.anahtar = True, [], [], [], None
        self.nabiz_sayisi = 0                           # köprünün 200 döndüğü nabızlar
        ham = os.environ.get("PITIRCIK_ROBOT_ANAHTARI", "").strip().lower()
        if ham:
            self.anahtar = bytes.fromhex(ham)
        self._sifirla()
        self._calis = True
        self._is = threading.Thread(target=self._dongu, daemon=True)

    # --- yaşam döngüsü
    def _sifirla(self):
        self.baslangic, self.oturum, self.t0 = secrets.token_hex(8), secrets.token_hex(4), time.monotonic()
        self.durum, self.son_etkilesim = "IDLE", self._an()
        self.dokunuslar, self.oyun_dokun, self.oyun_hareket, self.sayaclar = [], 0, 0, []
        self.onay, self.son_teslim, self.uygulama_aktif, self.baglam, self.sira = None, None, True, "", 0
        self.alarm, self.isler, self.kopru_var, self.openai, self.ilk_yanit_ms = None, [], False, False, 0
        self.erken, self.son_nabiz, self.durum_bitis = 0.0, -99.0, None

    def baslat(self):
        self._is.start()
        return self

    def kapat(self):
        self._calis = False
        if self._is.is_alive():
            self._is.join(5)

    def __enter__(self):
        return self.baslat()

    def __exit__(self, *_):
        self.kapat()

    def yeniden_basla(self):
        """Kart resetlenmiş gibi: yeni kimlikler, sayaçlar ve hafıza oturumu gider, kalıcı alarm kaydı kalır."""
        with self.kilit:
            self._sifirla()
        self._yaz("yeniden başladı")

    def _an(self):
        return (time.monotonic() - self.t0) * self.hiz

    def _uyu(self, sn):
        time.sleep(max(0.0, sn) / self.hiz)

    def _yaz(self, m):
        self.gunluk.append(m)
        if not self.sessiz:
            print(f"[{self._an():7.1f}] {m}", flush=True)

    def _gec(self, durum, sn=None):
        with self.kilit:
            self.durum, self.durum_bitis = durum, None if sn is None else self._an() + sn
            self.erken = self._an() + NABIZ_ERKEN_SN

    # --- HTTP
    def _http(self, yontem, yol, govde=None, baslik=None, zaman=5.0):
        if not self.ag_var:
            raise KoprudenYok("ağ yok")
        c = http.client.HTTPConnection(self.sunucu, self.port, timeout=zaman)
        try:
            c.request(yontem, yol, body=govde, headers=baslik or {})
            r = c.getresponse()
            veri = r.read()
            if not self.ag_var:
                raise KoprudenYok("ağ koptu")
            return r.status, r, veri
        except (OSError, http.client.HTTPException) as e:
            raise KoprudenYok(str(e)) from e
        finally:
            c.close()

    def ping(self):
        try:
            kod, _, veri = self._http("GET", "/ping", zaman=2)
        except KoprudenYok:
            self.kopru_var = False
            return False
        d = json.loads(veri) if kod == 200 else {}
        self.kopru_var, self.openai, self.baglam = bool(d.get("ok")), bool(d.get("openai")), d.get("nabiz_baglami", "")
        return self.kopru_var

    def _imza(self, yon, ham):
        onek = f"{yon}|{self.baglam}|{self.baslangic}|{self.sira}|".encode("ascii")
        return hmac.digest(self.anahtar, onek + ham, hashlib.sha256).hex()

    def _basliklar(self):
        m, e, s, h, i, _ = self.olcum()
        b = {"X-Oturum": self.oturum, "X-Ruh-Hali": f"M={round(m)};E={round(e)};S={s};H={h:.2f};I={round(i)}", "X-Sicaklik": "27",
             "X-Parcali": "1", "X-Sayac-Ekrani": "1", "X-Kalici-Alarm": "1"}
        if self.sayac_metni():
            b["X-Zamanlayici"] = self.sayac_metni()
        return b

    # --- ölçüm: iki kaba durum yeter, kuralları firmware hesaplar
    def olcum(self):
        an = self._an()
        with self.kilit:
            self.dokunuslar = [t for t in self.dokunuslar if an - t <= 60]
            s, i = min(10, len(self.dokunuslar)), min(120.0, an - self.son_etkilesim)
        if s >= 4:
            return 84.44, 84.44, s, 0.02, i, 1 << 1 | 1 << 7 | 1 << 10
        return (50.0, 84.44, s, 0.02, i, 1 << 4 | 1 << 7) if i < 40 else (50.0, 50.0, s, 0.02, i, 1 << 4 | 1 << 8)

    def sayac_metni(self):
        an, p = self._an(), []
        for s in self.sayaclar:
            kalan = max(0, int(s["bitis"] - an + 0.999))
            p.append(f"P={s['faz']},{kalan},{s['tur_no']},{s['tur_sayisi']}" if s["tur"] == "pomodoro" else
                     f"{'H' if s['tur'] == 'hatirlatma' else 'Z'}={kalan}")
        return ";".join(p)

    # --- nabız ve teslim
    def nabiz(self):
        m, e, s, h, i, kural = self.olcum()
        rq = {"teslim_baslangic": self.baslangic, "durum": self.durum, "m": m, "e": e, "s": s, "h": h, "i": i, "kurallar": kural,
              "oyun_dokun": self.oyun_dokun, "oyun_hareket": self.oyun_hareket, "sicaklik": 27.0, "ses": self.ses, **self.ayar,
              "gece_kisik": False, "uzak_melodi": True, "kalici_alarm": True, "uyku_sn": self.uyku_sn, "cevrimdisi": self.cevrimdisi,
              "kopru_durum": "cevrimdisi" if self.cevrimdisi else "hazir" if self.kopru_var else "kopru_yok",
              "sayaclar": self.sayac_metni(), "rssi": -55, "ip": "192.168.137.100", "uptime_sn": int(self._an()), "heap": 205000,
              "mimik": True, "surum": SURUM}
        if self.onay:
            rq["teslim_onay"], rq["teslim_uygulandi"] = self.onay
        if self.alarm:
            rq["alarm_kurulu"] = self.alarm["olay"]
        for ad in ("alarm_denendi", "alarm_caldi"):
            if getattr(self, ad):
                rq[ad] = getattr(self, ad)
        if self.ilk_yanit_ms:
            rq["ilk_yanit_ms"] = self.ilk_yanit_ms
        ham = json.dumps(rq).encode()
        b = {"X-Oturum": self.oturum, "Content-Type": "application/json"}
        if self.anahtar:
            if not self.baglam and not self.ping():
                return False
            self.sira += 1
            b.update({"X-Robot-Sira": str(self.sira), "X-Robot-Imza": self._imza("N1", ham)})
        vardi, self.son_nabiz = self.kopru_var, self._an()
        try:
            kod, r, veri = self._http("POST", "/robot/nabiz", ham, b, zaman=1.5)
        except KoprudenYok:
            self.kopru_var = False
            return False
        if kod != 200 or (self.anahtar and r.getheader("X-Robot-Imza") != self._imza("N2", veri)):
            self.kopru_var = False
            self._yaz(f"nabız HTTP {kod}")
            return False
        d, self.kopru_var = json.loads(veri), True
        self.nabiz_sayisi += 1
        self.uygulama_aktif = d.get("uygulama_aktif", True)
        if "alarm" in d:
            self._alarm_al(d["alarm"])
        t = d.get("teslim")
        if t and t["id"] != self.son_teslim:            # tekrar gelen paket ikinci kez uygulanmaz
            self.son_teslim = t["id"]
            oldu = self._eylem(t["eylem"]) if "eylem" in t else self._satir(t.get("komut", ""), uzak=True)
            self.onay, self.erken = (t["id"], bool(oldu)), self._an() + NABIZ_ERKEN_SN
        for e_ in d.get("eylemler", []):
            self._eylem(e_)
        for satir in d.get("komutlar", []):
            self._satir(satir, uzak=True)
        if not vardi:
            self.ping()                                  # 2.5: openai ve saat yenilenir
        return True

    def _satir(self, satir, uzak=False):
        ad, _, arg = satir.partition(" ")
        bos = self.durum in BOS and not self.isler
        oldu = True
        if ad in ("/sor", "/soyle") and arg:
            oldu = bos
            if bos:
                self._gec("THINKING")
                self.isler.append((ad[1:], arg))
        elif ad == "/yuz" and arg in ("happy", "sad", "surprised", "dizzy", "sleepy", "idle"):
            oldu = self.durum != "LISTENING"
            if oldu:
                self._gec(arg.upper(), None if arg in ("idle", "sleepy") else 3)
        elif ad == "/ses" and arg.isdigit():
            self.ses = int(arg)
        elif ad == "/uyku" and arg.isdigit():
            self.uyku_sn = int(arg)
        elif ad[1:] in self.ayar and arg in ("ac", "kapa"):
            self.ayar[ad[1:]] = arg == "ac"
        elif ad in ("/cevrimdisi", "/cevrimici"):
            self.cevrimdisi = ad == "/cevrimdisi"
        elif ad == "/unut":
            self.oturum = secrets.token_hex(4)
        elif ad == "/demo":
            oldu = bos
            if bos:
                self.ses, self.uyku_sn, self.sayaclar, self.cevrimdisi, self.oturum = 85, 60, [], False, secrets.token_hex(4)
        elif ad == "/mimik":
            oldu = self.durum == "IDLE" and not self.sayaclar
        elif ad == "/baglan":
            self.isler.append(("ping", ""))
        elif ad not in ("/nefes", "/bulanik", "/durum", "/sayac", "/sicaklik"):
            oldu = False
        self._yaz(f"{'uzak ' if uzak else ''}komut {satir!r} -> {'uygulandı' if oldu else 'reddedildi'}")
        self.uygulanan.append((satir, oldu))
        return oldu

    def _eylem(self, e):
        an, tur, oldu = self._an(), e.get("tur"), True
        if tur in ("zamanlayici", "hatirlatma"):
            oldu = len(self.sayaclar) < 4 and int(e.get("sn", -1)) >= 0
            if oldu:
                self.sayaclar.append({"tur": tur, "bitis": an + int(e["sn"]), "metin": e.get("metin", "")})
        elif tur == "pomodoro":
            self.sayaclar = [s for s in self.sayaclar if s["tur"] != "pomodoro"]
            self.sayaclar.append({"tur": tur, "faz": "calisma", "tur_no": 1, "tur_sayisi": e["tur_sayisi"], "bitis": an + e["calisma_sn"],
                                  "e": e})
        elif tur == "iptal":
            self.sayaclar = [s for s in self.sayaclar if e["hedef"] not in ("hepsi", s["tur"])]
        elif tur == "melodi":
            oldu = self.durum in BOS and not self.isler
            if oldu:
                self.isler.append(("melodi", e["ad"]))
        elif tur in ("zar", "yazitura", "tkm"):
            oldu = self.durum != "LISTENING"
        elif tur != "sayac_ekrani":
            oldu = False
        self._yaz(f"eylem {tur} -> {'uygulandı' if oldu else 'reddedildi'}")
        self.uygulanan.append((tur, oldu))
        return oldu

    # --- alarm
    def _alarm_al(self, a):
        if a is None:
            self.alarm = None
        elif a["olay"] != self.alarm_denendi and (not self.alarm or a["olay"] != self.alarm["olay"]):
            an = self._an()
            self.alarm = {"olay": a["olay"], "basla": an + a["sn"], "son": an + a["gecerli_sn"] + 1, "metin": a.get("metin", ""), "saat": a.get("saat", "")}

    def _alarm_dene(self):
        a, an = self.alarm, self._an()
        if not a or an < a["basla"]:
            return
        self.alarm = None
        if an >= a["son"]:
            return
        self.alarm_denendi = self.alarm_caldi = a["olay"]
        self._yaz(f"alarm çalıyor {a['saat']}")
        self.nabiz()
        self._uyu(1.0)
        self.isler.append(("soyle", a["metin"] or "Alarm zamanı geldi!"))

    # --- soru, anons, ses
    def dokun(self):
        with self.kilit:
            self.dokunuslar.append(self._an())
            self.oyun_dokun += 1
            self.son_etkilesim = self._an()
        self._gec("HAPPY", 2)

    def sor(self, soru):
        """Seri porttan /sor gibi."""
        return self._satir("/sor " + soru)

    def konus(self, pcm, oto=False):
        """Buton 1: dinle, kaydı /ask'a gönder."""
        with self.kilit:
            if self.durum not in BOS or self.isler:
                return False
            self._gec("LISTENING")
            self.isler.append(("oto" if oto else "ask", pcm))
            return True

    def _cal(self, d):
        """Parçalı sesi sırayla indirir, süresi kadar 'konuşur'. (tamam mı, toplam sn)"""
        toplam, n, basladi = 0.0, 0, False
        while True:
            try:
                kod, r, veri = self._http("GET", f"/audio/{d['id']}?p={n}" if d["pcm_bytes"] == -1 else f"/audio/{d['id']}", zaman=15)
            except KoprudenYok:
                kod, r, veri = 0, None, b""
            if kod != 200 or not veri:
                return False, toplam
            if not basladi:
                basladi = True
                self._gec("TALKING")
            self._uyu(len(veri) / 32000)
            toplam += len(veri) / 32000
            if r.getheader("X-Devam") != "1":
                return True, toplam
            n += 1

    def _cevapla(self, tur, veri):
        baslik, an = self._basliklar(), self._an()
        if tur in ("ask", "oto"):
            self._uyu(len(veri) / 32000)
            baslik["Content-Type"] = "application/octet-stream"
            if tur == "oto":
                baslik["X-Oto"] = "1"
            yol, govde = "/ask", veri
        elif tur == "sor":
            baslik["Content-Type"], yol, govde = "application/json", "/ask_text", json.dumps({"soru": veri}).encode()
        elif tur == "selam":
            yol, govde = "/selam", b""
        else:
            baslik["Content-Type"], yol, govde = "application/json", "/soyle", json.dumps({"metin": veri}).encode()
        self._gec("THINKING")
        d = None
        if not self.cevrimdisi:
            try:
                kod, _, ham = self._http("POST", yol, govde, baslik, zaman=25)
                d = json.loads(ham) if kod == 200 else None
                if kod != 200:
                    self._yaz(f"{yol} HTTP {kod}")
            except KoprudenYok as e:
                self.kopru_var = False
                self._yaz(f"{yol} yanıt yok ({e})")
        if d and d.get("sessiz"):
            return self._gec("IDLE")
        if d:
            self.ilk_yanit_ms = int((self._an() - an) * 1000)
            tamam, sn = self._cal(d)
            self.soylenen.append({"tur": tur, "cevap": d["cevap"], "tamam": tamam, "sn": round(sn, 2)})
            if tur in ("ask", "oto", "sor"):
                for e in d.get("eylemler", []):
                    self._eylem(e)
            if tamam:
                return self._gec({"mutlu": "HAPPY", "uzgun": "SAD", "saskin": "SURPRISED"}.get(d["duygu"], "IDLE"), 3)
        elif tur in ("ask", "oto", "sor"):
            self._gec("TALKING")                         # flash'taki hazır cümle
            self._uyu(2.5)
            self.soylenen.append({"tur": tur, "cevap": None, "tamam": False, "sn": 2.5})
        self._gec("IDLE")

    def _dongu(self):
        self.ping()
        if self.kopru_var:
            self.isler.append(("selam", ""))
        while self._calis:
            an = self._an()
            with self.kilit:
                if self.durum_bitis is not None and an >= self.durum_bitis:
                    self._gec("IDLE")
                if self.durum == "IDLE" and an - self.son_etkilesim >= self.uyku_sn:
                    self._gec("SLEEPY")
            if self.durum in BOS and not self.isler:
                self._alarm_dene()
                for s in [s for s in self.sayaclar if an >= s["bitis"]][:1]:
                    self._sayac_doldu(s)
            if self.isler:
                tur, veri = self.isler.pop(0)
                self.son_etkilesim = self._an()
                if tur == "ping":
                    self.ping()
                elif tur == "melodi":
                    self._uyu(6)
                else:
                    if self.onay and self.onay[0] == self.son_teslim:
                        self.nabiz()                     # "robot aldı" onayı cevabı beklemesin
                    self._cevapla(tur, veri)
                self.son_etkilesim = self._an()
                continue
            aralik = NABIZ_YAVAS_SN if not self.ag_var else NABIZ_SN if self.uygulama_aktif else NABIZ_BOS_SN
            if an - self.son_nabiz >= aralik or (self.erken and an >= self.erken):
                self.erken = 0.0
                self.nabiz()
            time.sleep(0.01)

    def _sayac_doldu(self, s):
        self.sayaclar.remove(s)
        metin = s.get("metin")
        if s["tur"] == "pomodoro":
            e = s["e"]
            if s["faz"] == "calisma" and s["tur_no"] >= s["tur_sayisi"]:
                metin = e["metinler"]["bitti"]
            else:
                calis = s["faz"] == "mola"
                metin = e["metinler"]["calisma" if calis else "mola"]
                self.sayaclar.append({**s, "faz": "calisma" if calis else "mola", "tur_no": s["tur_no"] + calis,
                                      "bitis": self._an() + e["calisma_sn" if calis else "mola_sn"]})
        self._yaz("sayaç doldu")
        self.isler.append(("soyle", metin or "Hatırlatma"))


def main():
    p = argparse.ArgumentParser(description="Robotsuz deneme için sanal Pıtırcık")
    p.add_argument("--port", type=int, required=True)
    p.add_argument("--sure", type=float, default=0, help="sn; 0: q yazılana kadar")
    a = p.parse_args()
    if a.port == 5000:
        p.error("5000 gerçek köprünün portu; sahte köprüyü başka portta aç.")
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8", errors="replace")
    with SanalRobot(a.port, sessiz=False) as r:
        if a.sure:
            time.sleep(a.sure)
            return
        for satir in sys.stdin:
            k, _, arg = satir.strip().partition(" ")
            if k == "q":
                break
            if k == "d":
                r.dokun()
            elif k == "s":
                r.sor(arg or "Merhaba")
            elif k == "k":
                r.ag_var = not r.ag_var
                r._yaz("ağ geldi" if r.ag_var else "ağ koptu")
            elif k == "y":
                r.yeniden_basla()


if __name__ == "__main__":
    main()
