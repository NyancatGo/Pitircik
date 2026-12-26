"""Firmware testleri: gerçek pitircik_ana.ino sanal kartta, gerçek köprü koduna karşı (OpenAI sahte).

    .venv\\Scripts\\python.exe araclar\\test_sanal_kart.py           # hepsi, paralel (~1 dk)
    .venv\\Scripts\\python.exe araclar\\test_sanal_kart.py demo      # adı geçenler

C++ derleyicisi ister (bkz. sanal_kart.py). Fiziksel robotun yerine geçmez: ses, radyo, bellek ve
gerçek zamanlama ancak robotta görülür.
"""
import os
import random
import re
import sqlite3
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(KOK / "araclar"), str(KOK / "araclar" / "sanal_kart")]
import sanal_kart as S  # noqa: E402

SONUC = []


def kontrol(ad, kosul, ayrinti=""):
    SONUC.append(bool(kosul))
    print(f"  [{'PASS' if kosul else 'FAIL'}] {ad}" + (f"  ({ayrinti})" if ayrinti and not kosul else ""), flush=True)


class Sahne:
    """Bir köprü + bir sanal kart. Kart boşta, sohbet modu açık, günün sözü gösterilmiş sayılır."""

    def __init__(self, hiz=3.0, kopru_acik=True, hazir=True, tercih=None, **ek):
        from demo_koprusu import DemoKoprusu
        port = S.bos_port()
        self.k = DemoKoprusu(port, stt=0.1, llm=0.2, tts=0.1)
        if kopru_acik:
            self.k.ac()
        ayar = {"sohbet": True, "soz_gun": int(time.strftime("%Y%m%d")), **(tercih or {})}
        self.r = S.SanalKart(S.derle(os.environ.get("SANAL_KART_INO") or S.INO), port, hiz=hiz, tercih=ayar, **ek)
        if hazir:
            self.r.hazir()
            self.r.bekle_durum("IDLE")

    def __enter__(self):
        return self.k, self.r

    def __exit__(self, *_):
        self.r.kapat()
        self.k.kapat()


def _bosalsin(r, sn=40):
    r.bekle(lambda: r.durum() not in ("TALKING", "THINKING", "LISTENING"), sn, "robot boşalsın")


def t_kisa_basis():
    """2.4.1: 80 ms'den kısa basışların çoğu, 60 ms'lik çift tıkların hepsi kaçıyordu."""
    with Sahne() as (_, r):
        n = 0
        for _i in range(8):
            r.uyu(random.random() * 0.05)
            r.bas(S.DUGME_2, 0.055)
            try:
                r.bekle(lambda: "Kurallar" in r.ekran()[0], 1.0)
                n += 1
                r.bekle(lambda: "Kurallar" not in r.ekran()[0], 6)
            except AssertionError:
                pass
        kontrol("55 ms'lik Buton 2 basışı MOD ekranını açar", n == 8, f"{n}/8")
        n = 0
        for _i in range(5):
            t = r.d["t"]
            r.bas(S.DUGME_2, 0.06)
            r.uyu(0.08)
            r.bas(S.DUGME_2, 0.06)
            r.uyu(0.4)
            n += bool(r.yazdi("[Nefes] 3 tur basladi", t))
            r.dokun(0.12)
            r.uyu(2.6)
        kontrol("60 ms'lik çift tık nefes egzersizini başlatır", n == 5, f"{n}/5")
        t = r.d["t"]
        r.pin(S.DUGME_2, 0)
        r.uyu(0.008)
        r.pin(S.DUGME_2, 1)
        r.uyu(1.0)
        kontrol("8 ms'lik parazit basış sayılmaz", "Kurallar" not in r.ekran()[0] and not r.durumlar(t))


def t_acilis():
    """Açılış animasyonu sürerken basılan düğmeler, UI başlayınca sırayla işlenip selamın üstüne biniyordu."""
    for ad, pin in (("Buton 1", S.DUGME_1), ("Buton 2", S.DUGME_2)):
        with Sahne(hiz=1.5, hazir=False) as (_, r):
            for an in (700, 1300):
                r.bekle(lambda an=an: r.d["t"] >= an, 10)
                r.bas(pin, 0.12)
            r.bekle(lambda: r.yazdi("Pitircik hazir"), 30)
            t = r.yazdi("Pitircik hazir")[0]
            yazilar = set()
            while r.d["t"] < t + 4000:
                yazilar.add(r.ekran()[0])
                time.sleep(0.03)
            kontrol(f"açılışta iki kez basılan {ad} sonradan işlenmez",
                    not any("Mesgul" in y or "Kurallar" in y for y in yazilar) and not r.yazdi("[Kayit]"), sorted(yazilar))
    with Sahne(hiz=1.5, hazir=False) as (_, r):
        r.bekle(lambda: r.d["t"] >= 700, 10)
        r.dugme1(True)
        r.bekle(lambda: r.yazdi("Pitircik hazir"), 30)
        t = r.yazdi("Pitircik hazir")[0]
        r.bekle(lambda: any(d == "LISTENING" for _, d in r.durumlar(t)) or r.yazdi("mesgul", t), 8, "basılı tutulan tuş algılansın")
        kontrol("açılış boyunca basılı tutulan Buton 1 yine algılanır", True)
        r.dugme1(False)


def t_eksik_donanim():
    """Wi-Fi'siz, mikrofonsuz ve amfisiz açılış: robot donmaz, elindekiyle çalışır."""
    from demo_koprusu import konusma
    with Sahne(kopru_acik=False, hazir=False, ag=0) as (k, r):
        r.hazir(40)
        r.bekle_durum("IDLE", sn=20)
        r.dugme1(True)
        r.bekle_durum("LISTENING", sn=4)
        r.konus(konusma(1.2))
        r.uyu(1.3)
        r.dugme1(False)
        r.bekle_durum("TALKING", sn=10)
        kontrol("Wi-Fi yokken hazır cümleyle konuşur", bool(r.yazdi("neden: Wi-Fi yok")))
        _bosalsin(r)
        r.komut("ag 1")
        k.ac()
        r.bekle(lambda: r.d["kopru"] and r.d["openai"], 60, "ağ gelince köprü")
        kontrol("Wi-Fi sonradan gelince kendisi bağlanır", True)
    with Sahne(mik=0) as (k, r):
        r.dugme1(True)
        r.uyu(1.5)
        r.dugme1(False)
        r.uyu(0.5)
        _bosalsin(r)
        r.seri("/sor Biraz yorgunum.")
        r.bekle(lambda: any("mola" in m for m in k.okunan), 12, "yazılı soru cevaplansın")
        kontrol("mikrofon yokken takılmaz, yazılı soruyu cevaplar", True)
    with Sahne(amfi=0) as (k, r):
        t = r.d["t"]
        r.seri("/sor Biraz yorgunum.")
        # Amfisiz cevap ~30 ms sürer; anlık durumu yoklamak onu kaçırır, robotun günlüğü kaçırmaz.
        r.bekle(lambda: any(d == "TALKING" for _, d in r.durumlar(t)), 12, "amfisiz cevap")
        _bosalsin(r)
        kontrol("amfi yokken cevap biter, robot boşa döner", r.durum() in ("IDLE", "HAPPY", "SAD"), r.durum())


def t_kopru_sonradan():
    """2.4.1: köprü robottan sonra açılınca /durum kalıcı olarak openai=yok diyor, saat kurulmuyordu."""
    with Sahne(kopru_acik=False) as (k, r):
        kontrol("köprü yokken openai yok", r.d["openai"] == 0 and r.d["kopru"] == 0)
        k.ac()
        r.bekle(lambda: r.d["kopru"], 20, "köprü bulunsun")
        r.uyu(3)
        kontrol("köprü sonradan açılınca openai ve saat gelir", r.d["openai"] == 1 and r.d["saat_kuruldu"] == 1, r.d)
        k.kapat()
        r.bekle(lambda: not r.d["kopru"], 20, "köprünün gittiği görülsün")
        k.ac()
        r.bekle(lambda: r.d["kopru"], 20, "köprü geri gelsin")
        r.uyu(3)
        r.seri("/demo")
        r.bekle(lambda: r.yazdi("[Demo]"), 3)
        kontrol("köprü yeniden başlayınca /demo OpenAI=ok yazar", "OpenAI=ok" in [s for _, s in r.gunluk() if "[Demo]" in s][-1])


def t_yuz_onizleme():
    """2.4.1: seri porttan /yuz thinking robotu 40 sn kilitliyordu."""
    with Sahne() as (_, r):
        for ad in ("thinking", "listening"):
            t = r.d["t"]
            r.seri(f"/yuz {ad}")
            r.bekle_durum(ad.upper(), sn=2)
            r.bekle_durum("IDLE", sn=12)
            sure = (r.durumlar(t)[-1][0] - r.durumlar(t)[0][0]) / 1000
            kontrol(f"/yuz {ad} 3 sn sonra boşa döner", 2.5 <= sure <= 4, f"{sure:.1f} sn")
        r.seri("/sor Merhaba Pıtırcık, bugün nasılsın?")
        r.bekle_durum("TALKING", sn=10)
        t = r.d["t"]
        r.seri("/yuz thinking")
        r.bekle_durum("IDLE", sn=12)
        kontrol("konuşurken yazılan /yuz thinking de robotu kilitlemez", r.d["t"] - t < 4500, f"{(r.d['t'] - t) / 1000:.1f} sn")


def _kart_sesleri():
    """phrases.h içindeki gerçek Türkçe cümleler (robotun kendi sesi)."""
    import numpy as np
    metin = (S.INO.parent / "phrases.h").read_text(encoding="utf-8")
    for govde in re.findall(r"PHRASE_\d+\[\] PROGMEM = \{(.*?)\};", metin, re.S):
        yield np.array([int(x, 16) for x in re.findall(r"0x([0-9A-Fa-f]{2})", govde)], np.uint8).tobytes()


def t_konusma_alkis_sanilmaz():
    """2.4.1: sunucu konuşurken robot dakikada 2-3 kez çift alkış sanıp nota çalıyordu."""
    import numpy as np
    with Sahne(hiz=2.5) as (_, r):
        r.uyu(1)
        parca = []
        for ham in _kart_sesleri():
            x = np.frombuffer(ham, "<i2").astype(float)
            parca += [x / np.sqrt(np.mean(x * x)) * 32768 * 10 ** (-19 / 20), np.zeros(6400)]
        ses = np.clip(np.concatenate(parca), -32000, 32000).astype("<i2")
        t = r.d["t"]
        r.konus(ses.tobytes())
        r.uyu(len(ses) / 16000 + 1)
        kontrol(f"{len(ses) / 16000:.0f} sn gerçek konuşma çift alkış sanılmaz", not r.yazdi("[Alkis]", t), r.yazdi("[Alkis]", t))
        n = 0
        for i in range(3):
            g = np.random.default_rng(i).normal(size=1200) * np.exp(-np.arange(1200) / 140.0)
            el = np.clip(g / np.max(np.abs(g)) * 13000, -32000, 32000).astype("<i2").tobytes()
            t = r.d["t"]
            r.konus(el)
            r.konus(el, 300 + 100 * i)
            r.uyu(2.2)
            n += bool(r.yazdi("[Alkis]", t))
            r.uyu(6.5)
        kontrol("çift alkış algılanır", n == 3, f"{n}/3")


def t_buton_uclari():
    from demo_koprusu import konusma
    with Sahne() as (k, r):
        for ms in (40, 150):
            r.dugme1(True)
            r.uyu(ms / 1000)
            r.dugme1(False)
            r.uyu(0.5)
            _bosalsin(r)
            kontrol(f"{ms} ms basış robotu kilitlemez, soru gitmez", r.d["ptt"] == 0 and not k.duyulan_ses)
        k.siradaki.append("Merhaba Pıtırcık, bugün nasılsın?")
        t = r.d["t"]
        r.dugme1(True)
        r.bekle_durum("LISTENING")
        r.konus(konusma(8))
        r.bekle_durum("TALKING", sn=12)
        kontrol("6 sn'yi geçen basış: 6 sn'lik kayıt gönderilir", abs(k.duyulan_ses[-1] - 6) < 0.3, k.duyulan_ses)
        _bosalsin(r)
        r.dugme1(False)
        r.uyu(3.5)
        kontrol("buton cevap bitene dek basılı kalınca robot boşa döner", r.durum() == "IDLE" and r.d["ptt"] == 0)
        k.llm_sn = 1.2
        k.siradaki.append("Merhaba Pıtırcık, bugün nasılsın?")
        r.dugme1(True)
        r.bekle_durum("LISTENING")
        r.konus(konusma(1.2))
        r.uyu(1.3)
        r.dugme1(False)
        r.bekle_durum("THINKING")
        r.uyu(0.4)
        r.dugme1(True)
        r.uyu(0.3)
        kontrol("düşünürken basınca Meşgul yazar", "Mesgul" in r.ekran()[0], r.ekran()[0])
        r.dugme1(False)
        r.bekle_durum("TALKING", sn=15)
        k.llm_sn = 0.2
        r.uyu(0.6)
        t = r.d["t"]
        k.siradaki.append("Saat kaç?")
        r.dugme1(True)
        r.bekle(lambda: any(d == "LISTENING" for _, d in r.durumlar(t)), 2, "konuşma kesilsin")
        kontrol("konuşurken basınca 0,6 sn içinde dinlemeye geçer", r.durumlar(t)[-1][0] - t < 600, r.durumlar(t))
        r.konus(konusma(1.0))
        r.uyu(1.1)
        r.dugme1(False)
        r.bekle_durum("TALKING", sn=10)
        kontrol("kesip sorulan soru cevaplanır", any(o.startswith("Saat") for o in k.okunan), k.okunan)


def t_demo():
    """belgeler/DEMO_SENARYOSU.md adım 1-12."""
    from demo_koprusu import K, konusma, sor
    import numpy as np
    with Sahne(hiz=2.5, hazir=False) as (k, r):
        r.bekle(lambda: "WiFi ok Kopru ok" in r.ekran()[0], 20)
        kontrol("1 öz-test ekranı", "Mik ok Amfi ok" in r.ekran()[0], r.ekran()[0])
        r.hazir()
        kontrol("1 selam söylenir", k.okunan == ["Merhaba, seni gördüğüme sevindim!"], k.okunan)
        r.bekle_durum("IDLE")
        r.uyu(2.5)
        r.don(0.35, 0, 0.94, 400)
        r.uyu(1.5)
        kontrol("2 eğince gözler o yöne", r.d["bak"] != [0, 0] and r.durum() == "IDLE")
        r.don(0, 0, 1, 400)
        r.uyu(1.2)
        t = r.d["t"]
        r.dokun()
        r.uyu(0.3)
        kontrol("3 dokununca mutlu", r.durum() == "HAPPY")
        for _ in range(3):
            r.dokun(0.08)
            r.uyu(0.2)
        r.uyu(0.3)
        kontrol("3 hızlı dokununca kıkırdar", r.yazdi("[Kikir]", t))
        r.uyu(3)
        r.salla(1100, 3, 1.4)
        r.bekle_durum("DIZZY", sn=3)
        r.bekle_durum("IDLE", sn=5)
        r.uyu(1.2)
        r.don(0, 0.05, -1, 600)
        r.bekle_durum("SURPRISED", sn=4)
        kontrol("4 sallayınca başı döner, ters çevirince şaşırır", True)
        r.don(0, 0, 1, 600)
        r.uyu(4)
        r.bas(S.DUGME_2, 0.12)
        r.uyu(0.8)
        kontrol("5 MOD ekranı", "Kurallar" in r.ekran()[0], r.ekran()[0])
        r.seri("/durum")
        r.seri("/bulanik 8 0 5")
        r.seri("/bulanik 0 1.8 10")
        r.uyu(0.3)
        kontrol("5 /bulanik sonuçları", r.yazdi("M=84.44 E=84.44 | R1 R7 R10") and r.yazdi("M=29.19 E=50.00 | R4 R6 R7 R12"))
        r.uyu(4)
        t = sor(r, k, "Merhaba Pıtırcık, bugün nasılsın?")
        kontrol("6 soru: dinle, düşün, konuş, jest", [d for _, d in r.durumlar(t)][:3] == ["LISTENING", "THINKING", "TALKING"]
                and r.yazdi("[Jest]", t), r.durumlar(t))
        r.uyu(3)
        t = sor(r, k, "Bugün Bartın'da hava nasıl?")
        kontrol("7 hava tek modelle, açık havada mutlu yüz", len(k.llm_istek) == 3 and r.durumlar(t)[-1][1] == "HAPPY", len(k.llm_istek))
        r.uyu(3)
        n = len(k.llm_istek)
        sor(r, k, "1 dakikalık çay zamanlayıcısı kur.")
        kontrol("8 çay sayacı modele gitmeden kurulur", r.d["sayac"] == 1 and len(k.llm_istek) == n)
        r.uyu(1)
        sor(r, k, "Peki az önce ne sordum?")
        eski = [m["content"] for m in k.llm_istek[-1]["messages"] if m["role"] == "user"]
        kontrol("9 önceki sorular hafızada", len(eski) == 4 and "çay" in eski[2], eski)
        r.uyu(3)
        t = sor(r, k, "Bugün ne yapsam bilemedim.")
        k.siradaki.append("Biraz yorgunum.")
        r.bekle(lambda: r.yazdi("butonsuz dinliyorum", t), 8, "butonsuz dinleme")
        r.uyu(0.5)
        r.konus(konusma(1.4))
        r.bekle(lambda: "O zaman kısa bir mola iyi gelir." in k.okunan, 15, "butonsuz cevap")
        kontrol("9b butonsuz cevap alınır", True)
        r.bekle(lambda: r.yazdi("[Sayac] anons"), 80, "çay anonsu")
        r.bekle_durum("TALKING", sn=10)
        kontrol("8 çay süresi dolunca söyler", "ay" in k.okunan[-1], k.okunan[-1])
        _bosalsin(r)
        r.bekle_durum("IDLE", sn=6)
        r.uyu(2)
        g = np.random.default_rng(1).normal(size=1200) * np.exp(-np.arange(1200) / 160.0)
        el = np.clip(g / np.max(np.abs(g)) * 13000, -32000, 32000).astype("<i2").tobytes()
        r.konus(el)
        r.konus(el, 420)
        r.bekle(lambda: "BUTON 1" in r.ekran()[0], 4, "alkış yazısı")
        kontrol("9b2 çift alkış yazısı", True)
        sor(r, k, "Saat kaç?")
        r.uyu(1)
        t = sor(r, k, "Taş kâğıt makas oynayalım. Ben taş!")
        # Köprü iki cümlenin sesini aynı anda ister; sahte OpenAI'ye varış sırası rastgele. (Robota veriliş sırası: test_kopru.py)
        son = sorted(k.okunan[-2:], key=lambda c: not c.startswith("Ben "))
        kontrol("9c taş-kâğıt-makas animasyonla", r.yazdi("[Oyun] animasyon (3)", t) and son[0].endswith(" seçtim.")
                and son[1] in [cumle for cumle, *_ in K._TKM_SONUC.values()], son)
        r.uyu(4)
        t = sor(r, k, "Pıtırcık, bize neşeli bir şarkı çal!")
        r.bekle(lambda: r.yazdi("[Dans]", t), 5, "dans")
        r.uyu(6.5)
        kontrol("9d şarkı ve dans", r.durum() in ("IDLE", "HAPPY"))
        r.seri("/cevrimdisi")
        r.uyu(0.3)
        n = len(k.istekler)
        t = sor(r, k, "Bir soru daha")
        k.siradaki.clear()
        kontrol("10 çevrimdışı hazır cümle", r.yazdi("Cevrimdisi (neden: zorunlu cevrimdisi)", t)
                and not [i for i in k.istekler[n:] if "/ask" in i[2]])
        r.seri("/cevrimici")
        r.uyu(1.5)
        t = r.d["t"]
        r.bas(S.DUGME_2, 0.09)
        r.uyu(0.12)
        r.bas(S.DUGME_2, 0.09)
        r.bekle(lambda: r.yazdi("[Nefes] tamam", t), 27, "nefes egzersizi")
        kontrol("11 çift tıkla 3 nefes", True)
        r.uyu(4)
        r.don(1, 0, 0.05, 600)
        r.bekle_durum("SLEEPY", sn=6)
        r.uyu(1)
        r.don(0, 0, 1, 600)
        r.bekle(lambda: r.durum() != "SLEEPY", 6, "uyanma")
        kontrol("12 yan yatınca uyur, dikleşince uyanır", True)


def t_alarm():
    from demo_koprusu import konusma
    with Sahne(hiz=2.5) as (k, r):
        def alarm(sn, mesaj):
            kod, j = k.uygulama("/uygulama/alarmlar", {"saat": (datetime.now() + timedelta(minutes=5)).strftime("%H:%M"), "mesaj": mesaj})
            assert kod == 201, j
            with closing(sqlite3.connect(k.klasor / "alarmlar.sqlite3")) as db, db:
                db.execute("UPDATE alarm SET hedef=? WHERE id=?", (int(time.time()) + sn, j["alarm"]["id"]))
            r.bekle(lambda: r.d["alarm"], 12, "alarm robota ulaşsın")
        alarm(4, "İlacını iç")
        r.bekle(lambda: r.yazdi("[Alarm] caliyor"), 20)
        r.uyu(2)
        kontrol("alarm ekranı", "Susturmak: BUTON 1" in r.ekran()[0], r.ekran()[0])
        r.dugme1(True)
        r.uyu(0.15)
        r.dugme1(False)
        r.bekle_durum("TALKING", sn=10)
        kontrol("Buton 1 susturur, kayıt başlatmaz, mesajı söyler", k.okunan[-1].endswith("İlacını iç") and not k.duyulan_ses, k.okunan[-1:])
        _bosalsin(r)
        # Kayıt sürerken vakti gelen alarm kaydı bölmez, iş bitince çalar.
        alarm(4, "Ders başlıyor")
        r.uyu(2.5)
        k.siradaki.append("Biraz yorgunum.")
        t = r.d["t"]
        r.dugme1(True)
        r.bekle_durum("LISTENING")
        r.konus(konusma(4.0))
        r.uyu(4.2)
        bolundu = bool(r.yazdi("[Alarm] caliyor", t))
        r.dugme1(False)
        r.bekle(lambda: r.yazdi("[Alarm] caliyor", t), 40, "alarm cevaptan sonra çalsın")
        kontrol("alarm kaydı bölmez, cevaptan sonra çalar", not bolundu and any("mola" in m for m in k.okunan), k.okunan[-3:])
        t = r.yazdi("[Alarm] caliyor", t)[0]
        r.bekle(lambda: r.yazdi("zil suresi doldu", t), 60, "kimse susturmazsa zil dursun")
        sure = (r.yazdi("zil suresi doldu", t)[0] - t) / 1000
        kontrol("susturulmayan zil 40 sn'de durur, mesajı söyler", 38 <= sure <= 42, f"{sure:.1f} sn")
        r.bekle(lambda: any(m.endswith("Ders başlıyor") for m in k.okunan), 15, "alarm mesajı")
        _bosalsin(r)


def t_telefon():
    """2.4.1: robot konuşurken telefon "boşta", ninni çalarken "çevrimdışı" görüyor, melodi onayı şarkı bitince geliyordu."""
    from demo_koprusu import konusma
    with Sahne(hiz=1.0) as (k, r):
        r.uyu(1.5)

        def izle(sn, bitti):
            iz, son = [], time.monotonic() + sn
            while time.monotonic() < son and not bitti():
                t = k.uygulama("/uygulama/durum")[1]["robot"]
                iz.append((r.durum(), t["durum"], t["cevrimici"]))
                time.sleep(0.05)
            return iz
        k.siradaki.append("Merhaba Pıtırcık, bugün nasılsın?")
        r.dugme1(True)
        r.bekle_durum("LISTENING")
        r.konus(konusma(1.2))
        r.uyu(1.3)
        r.dugme1(False)
        r.bekle_durum("TALKING")
        iz = izle(12, lambda: r.durum() != "TALKING")
        ayni = sum(t == "TALKING" for d, t, _ in iz if d == "TALKING")
        kontrol("robot konuşurken telefon konuşuyor görür", len(iz) > 20 and ayni >= 0.95 * len(iz), f"{ayni}/{len(iz)}")
        r.uyu(3)
        t0 = time.monotonic()
        kod, j = k.uygulama("/uygulama/melodi", {"ad": "ninni"})
        r.bekle(lambda: k.uygulama("/uygulama/teslim/" + j["teslim_id"])[1].get("durum") == "uygulandi", 14, "melodi onayı")
        kontrol("melodi onayı 3 sn içinde gelir", kod == 200 and time.monotonic() - t0 < 3, f"{time.monotonic() - t0:.1f} sn")
        iz = izle(15, lambda: False)
        kontrol("13,5 sn'lik ninni boyunca telefon robotu çevrimiçi görür", all(c for _, _, c in iz),
                f"{sum(not c for _, _, c in iz)}/{len(iz)} çevrimdışı")


def t_surum_252():
    """2.5.2: kesilen kural satırı, uykuda reddedilen melodi, kaybolan /soyle metni, bozuk UTF-8, görünmeyen esneme ve kalp."""
    def ozel_goz(r):
        """Konuşma yüzünün gözleri dolu bloktur; esneme ("> <") ve kalp gözde sol gözün üst ortası boştur."""
        _, p = r.ekran()
        return sum(p[y][x] for y in range(8, 11) for x in range(28, 40)) < 18

    with Sahne(hiz=1.0) as (_, r):
        for _i in range(5):
            r.dokun(0.1)
            r.uyu(0.6)
        r.uyu(2.2)
        t = r.d["t"]
        r.salla(130, 3.0, 1.72)
        r.uyu(1.2)
        r.seri("/durum")
        r.uyu(0.1)
        r.bas(S.DUGME_2, 0.1)
        r.uyu(0.6)
        satir = r.ekran()[0].split("Kurallar:")[1].strip().split("\n")[0]
        gercek = [s.split("Kurallar: ")[1].split(" |")[0] for z, s in r.gunluk() if z >= t and "Kurallar: " in s][-1]
        kontrol("MOD ekranında 7 kural da kesilmeden yazar",
                len(gercek) > 21 and satir.split() == gercek.replace("R", "").split(), f"{satir!r} / {gercek!r}")

    with Sahne(hiz=2.0, tercih={"uyku_sn": 10}) as (k, r):
        r.bekle_durum("SLEEPY", sn=40)
        r.uyu(3)
        _, j = k.uygulama("/uygulama/melodi", {"ad": "neseli"})
        r.bekle(lambda: k.uygulama("/uygulama/teslim/" + j["teslim_id"])[1].get("durum") != "bekliyor", 14, "melodi cevabı")
        kontrol("uyuyan robot telefondan melodi çalar",
                k.uygulama("/uygulama/teslim/" + j["teslim_id"])[1]["durum"] == "uygulandi" and r.durum() == "IDLE")
        r.uyu(8)
        # Uykudan önceki esneme: bazen onun yerine kısa bir söz söyler, on dakika içinde ikinci kez söylemez.
        for _i in range(3):
            t = r.d["t"]
            r.dokun()
            r.bekle(lambda t=t: r.yazdi("[Esneme]", t) or r.yazdi("kendiliginden", t), 40, "esneme")
            if r.yazdi("[Esneme]", t):
                break
            r.bekle_durum("SLEEPY", sn=15)
        goz = []
        while r.durum() == "IDLE" and len(goz) < 12:
            goz.append(ozel_goz(r))
            r.uyu(0.2)
        kontrol("esnerken kapalı gözler görünür", len(goz) > 5 and sum(goz[:10]) >= 0.8 * len(goz[:10]), goz)

    with Sahne(hiz=2.0) as (k, r):
        r.seri("/cevrimdisi")
        r.uyu(1)
        r.seri("/soyle Çok güzel bir gün")
        r.bekle(lambda: "Cok guzel bir gun" in r.ekran()[0].replace("\n", " "), 12, "/soyle metni ekranda")
        kontrol("/soyle sesi alamazsa ekranda kendi metni yazar", True)
        r.seri("/cevrimici")
        r.bekle(lambda: r.d["kopru"], 20, "köprü")
        _bosalsin(r)
        n, t = len(k.okunan), r.d["t"]
        r.seri("/soyle a" + "ş" * 140)                 # seri satır robotun 256 baytlık yuvasından uzun
        r.bekle(lambda: len(k.okunan) > n or r.yazdi("/soyle HTTP", t), 20, "uzun Türkçe metin")
        kontrol("yuvaya sığmayan Türkçe metin harf ortasından kesilmez", len(k.okunan) > n and "\ufffd" not in k.okunan[-1])


def t_kutlama():
    """Liste maddesi bitince kalp gözler; cevap soruyla biterse robot önce kutlar, sonra dinler."""
    import demo_koprusu as D
    asil = D.K._ses_cevabi

    def kutlayan(*a, **kw):
        a = list(a)
        a[12] = True                                    # kutlama: gerçekte silinen madde olunca
        return asil(*a, **kw)
    with Sahne(hiz=1.0) as (k, r):
        k.cevaplar["Sütü aldım, listeden sil."] = ("notr", "yok", "Harika! Sırada ne var?", True)
        D.K._ses_cevabi = kutlayan
        try:
            t = r.d["t"]
            r.seri("/sor Sütü aldım, listeden sil.")
            r.bekle_durum("TALKING", sn=15)
            r.bekle(lambda: r.durum() != "TALKING", 15)
            r.uyu(1.2)
            kontrol("liste bitince robot önce sevinir", r.durum() == "HAPPY" and r.yazdi("[Kutlama]", t), r.durum())
            r.bekle(lambda: r.yazdi("butonsuz dinliyorum", t), 8, "dinleme")
            sure = (r.yazdi("butonsuz dinliyorum", t)[0] - r.yazdi("[Kutlama]", t)[0]) / 1000
            kontrol("kutlamadan sonra soruyu dinler", 2.3 < sure < 5, f"{sure:.1f} sn")
        finally:
            D.K._ses_cevabi = asil


def t_baska_program():
    """Sanal kart yalnız Pıtırcık'a bağlı değil: ornek.ino bildirimsiz işlev, kesme, kuyruk ve Preferences kullanır."""
    exe = S.derle(S.KAYNAK / "ornek" / "ornek.ino")
    with tempfile.TemporaryDirectory() as k:
        bellek = Path(k) / "bellek.txt"
        with S.SanalKart(exe, tercih_dosyasi=bellek) as r:
            r.bekle(lambda: r.yazdi("ready, count = 0"), 5)
            for _ in range(10):
                r.bas(4)
                r.uyu(0.1)
            r.bekle(lambda: "Count 10" in r.ekran()[0], 3)
            kontrol("başka bir ESP32 programı çalışır: düğme sayılır, ekrana yazılır, LED yanar",
                    r.yazdi("press 10 (0xA)") and r.cikis(2) == 1, r.gunluk()[-3:])
        with S.SanalKart(exe, tercih_dosyasi=bellek) as r:
            kontrol("kalıcı bellek yeniden açılışta korunur", r.bekle(lambda: r.yazdi("ready, count = 10"), 5))


def t_demo_araci():
    """araclar/demo.py: robotsuz ve anahtarsız deneme ortamının komutları."""
    import demo
    with Sahne(tercih={"sohbet": False}) as (k, r):
        demo.uygula(r, "sev")
        r.bekle_durum("HAPPY", sn=2)
        kontrol("demo: sevilir, durumu yazar", "HAPPY" in demo.uygula(r, "durum") and "köprü bağlı" in demo.uygula(r, "durum"))
        demo.uygula(r, "sor Bugün Bartın'da hava nasıl?")
        r.bekle(lambda: any("Bartın" in c for c in k.okunan), 15, "cevap")
        kontrol("demo: soru gerçek köprüden cevaplanır, bilinmeyen komut listeyi verir", "Komutlar" in demo.uygula(r, "bilmem"))


def t_bellek_ve_ses_hatasi():
    from demo_koprusu import K, sor
    for no, ad in ((3, "ikinci ses tamponu"), (4, "ham kayıt tamponu")):
        with Sahne(psram_hata=[no]) as (k, r):
            t = sor(r, k, "Merhaba Pıtırcık, bugün nasılsın?")
            kontrol(f"{ad} ayrılamasa da cevap tam", r.durumlar(t)[-1][1] == "HAPPY" and len(k.okunan) == 4, k.okunan)
    with Sahne() as (k, r):
        K._tts_yedek_uret = lambda _m: (b"", "yok")
        k.tts_hata = lambda m: "Seninle" in m
        t = sor(r, k, "Merhaba Pıtırcık, bugün nasılsın?")
        kontrol("üçüncü cümlenin sesi yoksa boşa döner, takılmaz", r.yazdi("cevap yarida kesildi", t) and r.durum() == "IDLE")
        r.uyu(1)
        k.tts_hata = lambda _m: True
        t = sor(r, k, "Biraz yorgunum.")
        kontrol("hiç ses yoksa hazır cümle söyler", r.yazdi("Cevrimdisi (neden: ses parcasi alinamadi)", t))


def t_rastgele():
    """Rastgele olaylar; her turdan sonra robot kendine gelip soruya gerçek cevap vermeli."""
    from demo_koprusu import konusma
    z = random.Random(7)
    with Sahne(hiz=4) as (k, r):
        def olay():
            e = z.choice(["ptt", "ptt", "kisa", "mod", "mod2", "dokun", "salla", "yan", "ters", "seri", "tel", "kopru", "ag", "bekle"])
            if e == "ptt":
                k.siradaki.append(z.choice(["Saat kaç?", "Zar at", "Biraz yorgunum.", "", "Bir şarkı söyle"]))
                r.dugme1(True)
                r.uyu(z.uniform(0.3, 0.6))
                r.konus(konusma(z.uniform(0.5, 1.6)))
                r.uyu(z.uniform(0.4, 2.2))
                r.dugme1(False)
            elif e == "kisa":
                r.dugme1(True)
                r.uyu(z.uniform(0.03, 0.5))
                r.dugme1(False)
            elif e in ("mod", "mod2"):
                for _ in range(1 + (e == "mod2")):
                    r.bas(S.DUGME_2, 0.08)
                    r.uyu(0.1)
            elif e == "dokun":
                r.dokun(z.uniform(0.05, 0.3))
            elif e == "salla":
                r.salla(z.uniform(400, 1400), z.uniform(2, 5), z.uniform(0.5, 1.8))
            elif e in ("yan", "ters"):
                r.don(*((1, 0, 0.05) if e == "yan" else (0, 0.05, -1)), 400)
                r.uyu(z.uniform(0.5, 3))
                r.don(0, 0, 1, 400)
            elif e == "seri":
                r.seri(z.choice(["/sor Merhaba", "/soyle Deneme", "/nefes", "/demo", "/cevrimdisi", "/cevrimici", "/yuz sad",
                                 "/yuz thinking", "/yuz sleepy", "/tanit", "/baglan", "/unut", "/sayac iptal"]))
            elif e == "tel":
                yol, g = z.choice([("sor", {"metin": "Merhaba"}), ("soyle", {"metin": "Selam"}), ("oyun", {"tur": "zar", "adet": 2}),
                                   ("melodi", {"ad": "neseli"}), ("komut", {"ad": "nefes"}), ("komut", {"ad": "yuz", "deger": "happy"}),
                                   ("sayac", {"tur": "zamanlayici", "dakika": 0.1, "etiket": "çay"})])
                k.uygulama("/uygulama/" + yol, g)
            elif e == "kopru":
                k.kapat()
                r.uyu(z.uniform(0.5, 6))
                k.ac()
            elif e == "ag":
                r.komut("ag 0")
                r.uyu(z.uniform(0.5, 5))
                r.komut("ag 1")
            else:
                r.uyu(z.uniform(0.5, 4))
        tur, son = 0, time.monotonic() + 40
        while time.monotonic() < son:
            tur += 1
            for _ in range(z.randint(4, 10)):
                olay()
            r.dugme1(False)
            r.don(0, 0, 1, 300)
            r.seri("/cevrimici")
            r.bekle(lambda: r.durum() in ("IDLE", "HAPPY", "SLEEPY") and r.d["kopru"], 45, "kendine gelme")
            for _ in range(3):                         # araya giren anons ya da selam olabilir
                r.seri("/sayac iptal")
                r.seri("/yuz idle")
                r.uyu(1.2)
                k.siradaki[:] = ["Merhaba Pıtırcık, bugün nasılsın?"]
                n = len(k.okunan)
                r.dugme1(True)
                r.uyu(0.6)
                r.konus(konusma(1.2))
                r.uyu(1.4)
                r.dugme1(False)
                r.uyu(3)
                _bosalsin(r, 45)
                if "Merhaba!" in k.okunan[n:]:
                    break
            else:
                raise AssertionError(f"tur {tur}: soru cevaplanmadı")
        kontrol(f"{tur} rastgele turun hepsinde kendine geldi", tur >= 3, tur)


TESTLER = {ad[2:]: f for ad, f in list(globals().items()) if ad.startswith("t_")}


def main(argv):
    if argv[:1] == ["--tek"]:
        TESTLER[argv[1]]()
        return 0 if SONUC and all(SONUC) else 1
    try:
        S.derle(os.environ.get("SANAL_KART_INO") or S.INO)
    except RuntimeError as e:
        print(f"ATLANDI: {e}")
        return 1 if os.environ.get("SANAL_KART_ZORUNLU") else 0      # CI'da atlanan test yeşil görünmesin
    secilen = [a for a in TESTLER if not argv or a in argv]

    def kos(ad):
        r = subprocess.run([sys.executable, str(Path(__file__).resolve()), "--tek", ad], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", env={**os.environ, "PYTHONIOENCODING": "utf-8"}, timeout=400)
        return ad, r
    gecen = toplam = 0
    with ThreadPoolExecutor(max(2, min(len(secilen), (os.cpu_count() or 4) // 3))) as havuz:
        for ad, r in havuz.map(kos, secilen):
            print(f"\n== {ad} ==\n{r.stdout.rstrip()}")
            p, f = r.stdout.count("[PASS]"), r.stdout.count("[FAIL]")
            if r.returncode and not f:
                f = 1
                print("  [FAIL] " + r.stderr.strip()[-1800:])
            gecen, toplam = gecen + p, toplam + p + f
    print(f"\nSONUC: {gecen}/{toplam} PASS")
    return 0 if gecen == toplam and toplam else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
