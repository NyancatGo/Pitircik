"""Gerçek köprü kodu, sahte OpenAI: sanal kart denemeleri için aynı süreçte çalışan köprü.

Hızlı yollar, araçlar, parçalı ses, akış, hafıza, sayaç ve uygulama API'si gerçektir. Yalnız ses→yazı, dil modeli,
yazı→ses ve hava servisi sahtedir; internete çıkmaz, para harcamaz, `kayitlar/` klasörüne dokunmaz.
"""
import json
import logging
import os
import sys
import tempfile
import threading
import time
from pathlib import Path
from types import SimpleNamespace

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "kopru"))
os.environ.pop("OPENAI_API_KEY", None)
os.environ["PITIRCIK_ROBOT_ANAHTARI"] = ""

import numpy as np  # noqa: E402
from werkzeug.serving import make_server  # noqa: E402

import asistan_araclari  # noqa: E402
import ayarlar  # noqa: E402
import pitircik_kopru as K  # noqa: E402

logging.getLogger("werkzeug").setLevel(logging.ERROR)

CEVAPLAR = {
    "Merhaba Pıtırcık, bugün nasılsın?": ("mutlu", "goz_kirp", "Merhaba! Bugün keyfim çok yerinde. Seninle konuşmak bana iyi geldi.", False),
    "Bugün Bartın'da hava nasıl?": ("notr", "yok", "Bartın'da hava açık! Şu an 12 derece, yağmur beklenmiyor.", False),
    "Peki az önce ne sordum?": ("notr", "dusunme", "Çay için sayaç kurmamı istedin. Ondan önce havayı sormuştun.", False),
    "Bugün ne yapsam bilemedim.": ("notr", "yok", "Küçük bir plan yapalım! Bugün enerjin nasıl?", True),
    "Biraz yorgunum.": ("notr", "yok", "O zaman kısa bir mola iyi gelir. Sonra yirmi dakika çalışırız.", False),
}


def konusma(sn=1.6, dbfs=-20.0, hz=16000):
    """Konuşma benzeri s16le mono ses: birkaç harmonik, hece aralarında 12 dB alçalan ama kesilmeyen zarf."""
    t = np.arange(int(sn * hz)) / hz
    hece = np.clip(np.sin(2 * np.pi * 4.2 * t - 0.6) + 0.55, 0.25, 1)
    ton = sum(np.sin(2 * np.pi * 145 * k * t + k) / k for k in range(1, 9))
    x = ton * hece
    x = x / (np.sqrt(np.mean(x * x)) + 1e-9) * 32768 * 10 ** (dbfs / 20)
    return np.clip(x, -32000, 32000).astype("<i2").tobytes()


class SahteIstemci:
    def __init__(self, kopru):
        self.k = kopru
        self.audio = SimpleNamespace(transcriptions=SimpleNamespace(create=self._stt), speech=SimpleNamespace(create=self._tts))
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._llm))

    def _stt(self, **kw):
        ham = kw["file"].read()
        self.k.duyulan_ses.append((len(ham) - 44) / 32000)
        time.sleep(self.k.stt_sn)
        return SimpleNamespace(text=self.k.siradaki.pop(0) if self.k.siradaki else "")

    def _tts(self, **kw):
        metin = kw["input"]
        time.sleep(self.k.tts_sn)
        if self.k.tts_hata and self.k.tts_hata(metin):
            raise RuntimeError("tts hatasi (deneme)")
        self.k.okunan.append(metin)
        ham = np.frombuffer(konusma(0.35 + 0.062 * len(metin), -18, 24000), "<i2")
        return SimpleNamespace(content=ham.tobytes())

    def _llm(self, **kw):
        self.k.llm_istek.append(kw)
        soru = [m["content"] for m in kw["messages"] if m["role"] == "user"][-1]
        if soru.startswith("[Sistem: robot az önce açıldı"):
            duygu, jest, cevap, devam = "mutlu", "yok", "Merhaba, seni gördüğüme sevindim!", False
        else:
            duygu, jest, cevap, devam = self.k.cevaplar.get(soru, ("notr", "yok", "Tamam, bunu birlikte düşünelim.", False))
        govde = json.dumps({"duygu": duygu, "jest": jest, "cevap": cevap, "ekran": cevap, "devam_dinle": devam}, ensure_ascii=False)
        if not kw.get("stream"):
            time.sleep(self.k.llm_sn)
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=govde, tool_calls=None))], usage=None)

        def akis():
            time.sleep(self.k.llm_sn * 0.6)
            n = max(1, len(govde) // 12)
            for i in range(0, len(govde), n):
                time.sleep(self.k.llm_sn * 0.4 / 12)
                yield SimpleNamespace(usage=None, choices=[SimpleNamespace(delta=SimpleNamespace(content=govde[i:i + n], tool_calls=None))])
        return akis()


def _hava(url, _sure):
    if "geocoding" in url:
        return {"results": [{"name": "Bartın", "latitude": 41.63, "longitude": 32.34}]}
    return {"current": {"temperature_2m": 12.3, "weather_code": 0, "wind_speed_10m": 8.0, "relative_humidity_2m": 70},
            "daily": {"temperature_2m_max": [15.2, 14.0], "temperature_2m_min": [8.0, 7.5],
                      "precipitation_probability_max": [10, 40], "weather_code": [0, 61]}}


class DemoKoprusu:
    """ac()/kapat() ile aynı portta açılıp kapanabilen köprü (köprü penceresini kapatıp açmak gibi)."""

    def __init__(self, port, stt=0.3, llm=0.6, tts=0.3, sessiz=True, host="127.0.0.1"):
        self.host = host
        self.port, self.stt_sn, self.llm_sn, self.tts_sn = port, stt, llm, tts
        self.siradaki, self.okunan, self.llm_istek, self.duyulan_ses = [], [], [], []
        self.cevaplar, self.tts_hata = dict(CEVAPLAR), None
        self._gecici = tempfile.TemporaryDirectory(prefix="pitircik_demo_")
        self.klasor = Path(self._gecici.name)
        ayarlar.KAYIT_KLASORU = self.klasor
        ayarlar.SAYAC_DOSYASI = self.klasor / "gunluk_sayac.json"
        ayarlar.YAPILACAKLAR_DOSYASI = self.klasor / "yapilacaklar.json"
        asistan_araclari._http_json = _hava
        K._client = SahteIstemci(self)
        K._llm_modeller[:] = ["sahte-llm"]
        K._stt_modeller[:] = ["sahte-stt"]
        self.kayit = []
        K.log = (lambda m: self.kayit.append(m)) if sessiz else (lambda m: (self.kayit.append(m), print("   [kopru]", m)))
        self.istekler = []
        self._sunucu = None
        if not getattr(K.app, "_demo_izle", False):
            K.app._demo_izle = True

            @K.app.after_request
            def _izle(yanit):
                from flask import request
                K.app._demo_liste.append((time.monotonic(), request.method, request.path, yanit.status_code))
                return yanit
        K.app._demo_liste = self.istekler

    def __enter__(self):
        return self.ac()

    def __exit__(self, *_):
        self.kapat()
        self._gecici.cleanup()

    def ac(self):
        self._sunucu = make_server(self.host, self.port, K.app, threaded=True)
        self._sunucu.daemon_threads = True
        threading.Thread(target=self._sunucu.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        return self

    def kapat(self):
        if self._sunucu:
            self._sunucu.shutdown()
            self._sunucu.server_close()
            self._sunucu = None

    def anahtar(self):
        return K.uygulama_api.anahtar_al()

    def uygulama(self, yol, govde=None, yontem=None):
        """Telefonun yaptığı istek: (kod, json)."""
        import urllib.error
        import urllib.request
        veri = None if govde is None else json.dumps(govde, ensure_ascii=False).encode()
        r = urllib.request.Request(f"http://127.0.0.1:{self.port}{yol}", data=veri, method=yontem or ("POST" if veri is not None else "GET"),
                                   headers={"X-Uygulama-Anahtari": self.anahtar(), "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(r, timeout=10) as y:
                return y.status, json.loads(y.read() or b"{}")
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read() or b"{}")


def sor(kart, kopru, metin, sn=1.6, bekle_cevap=True):
    """Buton 1'e bas, konuş, bırak. Dinleme yüzü açılınca konuşur (ekrana bakan kullanıcı gibi)."""
    kopru.siradaki.append(metin)
    t0 = kart.d["t"]
    kart.dugme1(True)
    kart.bekle(lambda: kart.durum() == "LISTENING", 4, "dinleme yüzü")
    kart.konus(konusma(sn))
    kart.uyu(sn + 0.15)
    kart.dugme1(False)
    if bekle_cevap:
        kart.bekle(lambda: any(d == "TALKING" for _, d in kart.durumlar(t0)), 30, f"cevap: {metin}")
        kart.bekle(lambda: kart.durum() not in ("TALKING", "THINKING"), 40, "cevabın bitmesi")
    return t0
