# -*- coding: utf-8 -*-
"""
Pıtırcık köprüsü testleri.

  python test_kopru.py --offline   : sahte OpenAI istemcisi ile (anahtar gerekmez)
  python test_kopru.py             : OPENAI_API_KEY ortam değişkeni varsa CANLI test
"""
import json
import os
import sys
import tempfile
import time
import wave
from pathlib import Path
from types import SimpleNamespace

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ayarlar  # noqa: E402
import pitircik_kopru as K  # noqa: E402

SONUCLAR = []
KAYIT = Path(ayarlar.PROJE_KOK) / "kayitlar"
KAYIT.mkdir(exist_ok=True)


def kontrol(ad, kosul, ayrinti=""):
    SONUCLAR.append((ad, bool(kosul)))
    print(f"  [{'PASS' if kosul else 'FAIL'}] {ad}" + (f"  ({ayrinti})" if ayrinti else ""))
    return bool(kosul)


def wav_kaydet(yol, pcm: bytes, sr=16000):
    with wave.open(str(yol), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm)


def sine24k(sure=1.0, f=440.0, genlik=12000, bas_sessiz=0.4, son_sessiz=0.4):
    sr = 24000
    t = np.arange(int(sure * sr)) / sr
    x = (genlik * np.sin(2 * np.pi * f * t)).astype("<i2")
    return (np.zeros(int(bas_sessiz * sr), "<i2").tobytes() + x.tobytes() + np.zeros(int(son_sessiz * sr), "<i2").tobytes())


# --------------------------- sahte OpenAI ---------------------------------
class SahteOpenAI:
    def __init__(self, transcript="Bugün hava nasıl", tts_hata=False, llm_hata=None, tts_zaman_asimi=0):
        self.transcript = transcript
        self.tts_hata = tts_hata
        self.tts_zaman_asimi = tts_zaman_asimi     # ilk N TTS çağrısı zaman aşımı verir
        self.cagrilar = []
        self.llm_hata = llm_hata
        self.audio = SimpleNamespace(
            transcriptions=SimpleNamespace(create=self._stt),
            speech=SimpleNamespace(create=self._tts))
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._llm))
        self.models = SimpleNamespace(list=lambda: [SimpleNamespace(id="gpt-4o-mini-transcribe"),
                                                    SimpleNamespace(id="gpt-5-mini")])

    def _stt(self, **kw):
        self.cagrilar.append(("stt", kw["model"]))
        if kw["model"] == "gpt-transcribe":
            raise Exception("Error code: 404 - model_not_found: The model `gpt-transcribe` does not exist")
        assert kw["file"].name == "kayit.wav" and kw["language"] == "tr"
        return SimpleNamespace(text=self.transcript)

    def _llm(self, **kw):
        self.cagrilar.append(("llm", kw["model"], dict(kw)))
        if self.llm_hata:
            raise self.llm_hata
        if kw["model"] in ("gpt-6-luna", "gpt-5.4-nano"):
            raise Exception("Error code: 404 - model_not_found")
        if "temperature" in kw:
            raise Exception("temperature gonderilmemeli")
        if kw.get("reasoning_effort") in ("minimal", "none"):   # yedek sırasını (none -> low) sınamak için
            raise Exception(f"Unsupported value: reasoning_effort '{kw['reasoning_effort']}'")
        if "max_tokens" in kw:
            raise Exception("Unsupported parameter: 'max_tokens'. Use 'max_completion_tokens'")
        cevap = {"cevap": "Merhaba, ben Pıtırcık! Bugün hava güzel görünüyor, ders çalışmak için harika bir gün.",
                 "duygu": "mutlu",
                 "ekran": "Merhaba, ben Pıtırcık! Bugün hava güzel, çalışmaya başlayalım ve eğlenelim şimdi hemen"}
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(cevap, ensure_ascii=False)))])

    def _tts(self, **kw):
        self.cagrilar.append(("tts", kw["model"], kw["response_format"], kw["input"]))
        if self.tts_hata:
            raise Exception("tts hatasi")
        if self.tts_zaman_asimi > 0:
            self.tts_zaman_asimi -= 1
            raise APITimeoutError("Request timed out.")
        assert kw["response_format"] == "pcm" and kw.get("timeout") == ayarlar.TTS_ZAMAN_ASIMI
        return SimpleNamespace(content=sine24k())


class APITimeoutError(Exception):
    """openai.APITimeoutError ile aynı adı taşır (köprü hata türünü adından tanır)."""


def offline_testler():
    print("\n== ekran_temizle ==")
    kontrol("Türkçe harfler ASCII", K.ekran_temizle("ĞÜŞİÖÇ ğüşıöç hâlâ") == "GUSIOC gusioc hala")
    e = K.ekran_temizle("Bugün hava çok güzel görünüyor, dışarı çıkmak için harika bir gün!")
    satirlar = e.split("\n")
    kontrol("satır ≤ 21 ve ≤ 4", all(len(s) <= 21 for s in satirlar) and len(satirlar) <= 4, repr(e))
    kontrol("yalnızca ASCII", all(ord(c) < 128 for c in e))
    uzun = K.ekran_temizle("bir iki üç dört beş altı yedi sekiz dokuz on onbir oniki onüç ondört onbeş onaltı yirmi")
    s = uzun.split("\n")
    kontrol(">4 satır -> son satır '..' ile biter, ≤ 21", len(s) == 4 and s[3].endswith("..") and len(s[3]) <= 21, repr(uzun))
    kontrol("21+ karakterlik tek kelime bölünür", all(len(x) <= 21 for x in K.ekran_temizle("a" * 50).split("\n")))
    kontrol("boş metin", K.ekran_temizle("") == "")
    kontrol("emoji atılır", "😀" not in K.ekran_temizle("selam 😀 dostum"))

    print("\n== ses işleme ==")
    ham = sine24k(1.0)
    a16 = K.resample_24k_to_16k(ham)
    kontrol("24→16 kHz süre korunur", abs(len(a16) - (len(ham) // 2) * 2 // 3) <= 4, f"{len(a16)} örnek")
    pcm = K.postprocess_pcm16k(a16, -3.0)
    x = np.frombuffer(pcm, "<i2").astype(np.float32)
    tepe_db = 20 * np.log10(np.max(np.abs(x)) / 32768.0)
    kontrol("tepe ≈ -3 dBFS", abs(tepe_db + 3.0) < 0.2, f"{tepe_db:.2f} dBFS")
    sure_s = len(x) / 16000.0
    kontrol("baş/son sessizlik kırpıldı (≈1.0+0.3 sn)", 1.0 <= sure_s <= 1.35, f"{sure_s:.2f} sn")
    kontrol("int16 aralığı", x.max() <= 32767 and x.min() >= -32768)
    kontrol("tamamen sessiz giriş çökmez", len(K.postprocess_pcm16k(np.zeros(16000, np.int16))) > 0)
    w = K.pcm16k_to_wav_bytes(b"\x00\x00" * 160)
    with wave.open(w, "rb") as wf:
        kontrol("WAV başlığı 16 kHz mono 16-bit", (wf.getframerate(), wf.getnchannels(), wf.getsampwidth()) == (16000, 1, 2))
    kontrol("WAV .name", K.pcm16k_to_wav_bytes(b"\x00\x00").name == "kayit.wav")

    print("\n== Flask (anahtarsız) ==")
    gecici = Path(tempfile.mkdtemp(prefix="pitircik_test_"))
    ayarlar.SAYAC_DOSYASI = gecici / "sayac.json"
    ayarlar.KAYIT_KLASORU = gecici
    os.environ.pop("PITIRCIK_GUNLUK_SINIR", None)
    K._client = None
    c = K.app.test_client()
    r = c.get("/ping")
    kontrol("/ping 200, openai=false", r.status_code == 200 and r.get_json()["openai"] is False and r.get_json()["ok"] is True)
    kontrol("Connection: close", r.headers.get("Connection") == "close")
    kontrol("/ask anahtarsız 503", c.post("/ask", data=b"\x01\x00" * 100, content_type="application/octet-stream").status_code == 503)
    kontrol("/ask_text anahtarsız 503", c.post("/ask_text", json={"soru": "selam"}).status_code == 503)
    kontrol("/ask boş gövde 400", c.post("/ask", data=b"", content_type="application/octet-stream").status_code == 400)
    kontrol("/ask_text boş soru 400", c.post("/ask_text", json={"soru": "  "}).status_code == 400)
    kontrol("/ask > 192000 bayt 413", c.post("/ask", data=b"\x01\x00" * 100000, content_type="application/octet-stream").status_code == 413)
    kontrol("/ask > 256 KB 413", c.post("/ask", data=b"\x01\x00" * 140000, content_type="application/octet-stream").status_code == 413)
    kontrol("/audio bilinmeyen id 404", c.get("/audio/yok123").status_code == 404)

    print("\n== sahte OpenAI ile hat ==")
    sahte = SahteOpenAI()
    K._client = sahte
    K._llm_secenek_onbellek.clear()
    K._stt_modeller = list(ayarlar.STT_MODELLER)
    K._llm_modeller = list(ayarlar.LLM_MODELLER)
    sorular = ["Merhaba, kimsin?", "Bana ders çalışma tavsiyesi ver", "PWM nedir?"]
    for i, soru in enumerate(sorular):
        r = c.post("/ask_text", json={"soru": soru}, headers={"X-Ruh-Hali": "M=72;E=30", "X-Sicaklik": "31"})
        j = r.get_json()
        ok = r.status_code == 200 and all(k in j for k in ("id", "duyulan", "cevap", "duygu", "ekran", "pcm_bytes"))
        kontrol(f"/ask_text '{soru}' alanlar tam", ok, f"HTTP {r.status_code}")
        if not ok:
            continue
        sat = j["ekran"].split("\n")
        kontrol("  ekran ≤4×21 ve ASCII", len(sat) <= 4 and all(len(s) <= 21 for s in sat) and all(ord(ch) < 128 for ch in j["ekran"]), repr(j["ekran"]))
        kontrol("  duygu geçerli", j["duygu"] in ("mutlu", "uzgun", "saskin", "notr"))
        a = c.get(f"/audio/{j['id']}")
        sure = len(a.data) / 32000.0
        kontrol("  /audio 16 kHz PCM, Content-Length dolu",
                a.status_code == 200 and len(a.data) == j["pcm_bytes"] and a.headers.get("Content-Length") == str(len(a.data)),
                f"{sure:.2f} sn")
        kontrol("  /audio ikinci indirme 404 (tek kullanımlık)", c.get(f"/audio/{j['id']}").status_code == 404)
        if i == 0:
            wav_kaydet(KAYIT / "test_sahte_ornek.wav", a.data)
    llm_cagrilari = [x for x in sahte.cagrilar if x[0] == "llm"]
    son = llm_cagrilari[-1][2]
    kontrol("LLM: temperature gönderilmedi", "temperature" not in son)
    kontrol("LLM: yedek modele geçildi (gpt-5-mini)", son["model"] == "gpt-5-mini")
    kontrol("LLM: max_completion_tokens=200", son.get("max_completion_tokens") == 200)
    kontrol("LLM: sistem talimatında M/E/sıcaklık", "mutluluk=72/100" in son["messages"][0]["content"] and "31 °C" in son["messages"][0]["content"])
    kontrol("LLM: json_schema", son["response_format"]["type"] == "json_schema")
    kontrol("LLM: ilk deneme reasoning_effort=none", llm_cagrilari[0][2].get("reasoning_effort") == "none")
    kontrol("LLM: 'none' desteklenmeyince 'low'a geçildi", son.get("reasoning_effort") == "low")
    kontrol("LLM: 2. çağrıdan itibaren seçenekler önbellekte (ilk istekten sonra yalnız 1 deneme)",
            len([x for x in llm_cagrilari if x[1] == "gpt-5-mini"]) < len(llm_cagrilari))

    print("\n== /ask (sahte STT) ==")
    sahte.transcript = "Bugün hava nasıl"
    pcm_ses = (np.sin(np.arange(16000) / 16000 * 2 * np.pi * 300) * 8000).astype("<i2").tobytes()
    r = c.post("/ask", data=pcm_ses, content_type="application/octet-stream", headers={"X-Ruh-Hali": "M=50;E=50"})
    j = r.get_json()
    kontrol("/ask normal 200", r.status_code == 200 and j["duyulan"] == "Bugün hava nasıl", f"HTTP {r.status_code}")
    kontrol("STT yedeğe geçti (gpt-4o-mini-transcribe)", ("stt", "gpt-4o-mini-transcribe") in sahte.cagrilar)
    c.get(f"/audio/{j['id']}")
    sahte.transcript = " "
    n_llm = len([x for x in sahte.cagrilar if x[0] == "llm"])
    r = c.post("/ask", data=pcm_ses, content_type="application/octet-stream")
    j = r.get_json()
    kontrol("/ask sessiz -> LLM'siz 'duyamadım' cevabı",
            r.status_code == 200 and j["duygu"] == "saskin" and j["ekran"] == ayarlar.SESSIZ_EKRAN
            and len([x for x in sahte.cagrilar if x[0] == "llm"]) == n_llm and j["pcm_bytes"] > 0)
    sahte.transcript = "a"
    r = c.post("/ask", data=pcm_ses, content_type="application/octet-stream")
    kontrol("/ask 1 karakter -> 'duyamadım'", r.get_json()["duygu"] == "saskin")

    print("\n== parçalı ses (X-Parcali: 1, GET /audio/<id>?p=n) ==")
    ayarlar.SAYAC_DOSYASI = gecici / "sayac_parcali.json"
    K._client = SahteOpenAI()
    K._llm_secenek_onbellek.clear()
    r = c.post("/ask_text", json={"soru": "Merhaba"}, headers={"X-Parcali": "1", "X-Ruh-Hali": "M=60;E=60"})
    j = r.get_json() or {}
    kontrol("JSON LLM'den hemen sonra döner, pcm_bytes = -1",
            r.status_code == 200 and j.get("pcm_bytes") == -1 and j.get("id") and j.get("ekran"), f"HTTP {r.status_code}")
    a0 = c.get(f"/audio/{j.get('id')}?p=0")
    kontrol("p=0: 200, Content-Length dolu, X-Devam: 1",
            a0.status_code == 200 and a0.headers.get("Content-Length") == str(len(a0.data))
            and len(a0.data) > 3200 and a0.headers.get("X-Devam") == "1", f"{len(a0.data)} bayt")
    a1 = c.get(f"/audio/{j.get('id')}?p=1")
    kontrol("p=1: son parça, X-Devam: 0", a1.status_code == 200 and a1.headers.get("X-Devam") == "0" and len(a1.data) > 3200)
    kontrol("parçalar çift bayt (s16le)", len(a0.data) % 2 == 0 and len(a1.data) % 2 == 0)
    kontrol("son parçadan sonra kayıt silinir (404)", c.get(f"/audio/{j.get('id')}?p=1").status_code == 404)
    j2 = c.post("/ask_text", json={"soru": "Merhaba"}, headers={"X-Parcali": "1"}).get_json()
    kontrol("p geçersiz -> 400", c.get(f"/audio/{j2['id']}?p=-1").status_code == 400
            and c.get(f"/audio/{j2['id']}?p=x").status_code == 400)
    kontrol("olmayan parça -> 404", c.get(f"/audio/{j2['id']}?p=5").status_code == 404)
    r = c.post("/ask", data=pcm_ses, content_type="application/octet-stream", headers={"X-Parcali": "1"})
    j3 = r.get_json() or {}
    kontrol("/ask (ses) parçalı: pcm_bytes = -1", r.status_code == 200 and j3.get("pcm_bytes") == -1)
    tum = c.get(f"/audio/{j3.get('id')}")
    kontrol("p'siz istek parçalı kaydın tamamını verir", tum.status_code == 200 and len(tum.data) > 6400)
    kontrol("başlıksız eski istemci hâlâ tek parça alır",
            c.post("/ask_text", json={"soru": "Merhaba"}).get_json().get("pcm_bytes", 0) > 0)
    K._client = SahteOpenAI(tts_hata=True)
    j4 = c.post("/ask_text", json={"soru": "Merhaba"}, headers={"X-Parcali": "1"}).get_json()
    a = c.get(f"/audio/{j4['id']}?p=0")
    kontrol("parçalı + OpenAI TTS hatası -> Edge-TTS tek parça",
            a.status_code == 200 and a.headers.get("X-Devam") == "0" and len(a.data) > 8000)

    print("\n== cümle cümle paralel TTS ==")
    kontrol("cümlelere bölme (kısa 'Merhaba!' sonrakiyle birleşir)",
            K.cumlelere_bol("Merhaba! Bugün hava çok güzel. Ders çalışalım mı?")
            == ["Merhaba! Bugün hava çok güzel.", "Ders çalışalım mı?"])
    kontrol("tek cümle bölünmez", K.cumlelere_bol("PWM bir sinyal tekniğidir") == ["PWM bir sinyal tekniğidir"])
    kontrol("kısa son parça öncekine eklenir",
            K.cumlelere_bol("Bugün hava çok güzel görünüyor. Evet!") == ["Bugün hava çok güzel görünüyor. Evet!"])
    kontrol("boş metin -> boş liste", K.cumlelere_bol("  ") == [])

    class SiraSahte(SahteOpenAI):
        def _tts(self, **kw):
            self.cagrilar.append(("tts", kw["model"], kw["response_format"], kw["input"]))
            ilk = kw["input"].startswith("Birinci")
            time.sleep(0.35 if ilk else 0.3)            # ilk cümle daha geç bitse de önce verilmeli
            return SimpleNamespace(content=np.full(24000, 1000 if ilk else 2000, "<i2").tobytes())

    eski_pp = K.postprocess_pcm16k
    K.postprocess_pcm16k = lambda x, hedef=None: np.asarray(x, "<i2").tobytes()   # içeriği bozmadan izle
    try:
        t = time.time()
        parcalar = list(K.tts_cumleleri(["Birinci cümle burada.", "İkinci cümle de burada!"], SiraSahte()))
        sure = time.time() - t
    finally:
        K.postprocess_pcm16k = eski_pp
    bosluk_n = ayarlar.SAMPLE_RATE_ESP * ayarlar.TTS_CUMLE_ARASI_MS // 1000
    if kontrol("2 cümle -> 2 parça", len(parcalar) == 2, f"{len(parcalar)} parça"):
        p0, p1 = np.frombuffer(parcalar[0], "<i2"), np.frombuffer(parcalar[1], "<i2")
        kontrol("sıra korunur (geç biten ilk cümle önce)", abs(np.median(p0) - 1000) < 5 and abs(np.median(p1[bosluk_n:]) - 2000) < 5)
        kontrol(f"cümle arası {ayarlar.TTS_CUMLE_ARASI_MS} ms sessizlik", np.all(p1[:bosluk_n] == 0))
    kontrol("cümleler paralel üretildi", sure < 0.6, f"{sure:.2f} sn (sırayla olsa ~0.65)")

    s_tek = SahteOpenAI(tts_zaman_asimi=1)
    _, kaynak = K.tts_uret("Tek cümlelik bir cevap bu.", s_tek)
    kontrol("TTS zaman aşımı -> bir kez daha denendi, OpenAI sesi",
            kaynak == "openai" and len([x for x in s_tek.cagrilar if x[0] == "tts"]) == 2)

    print("\n== Edge-TTS yedeği (gerçek) ==")
    s_iki = SahteOpenAI(tts_zaman_asimi=2)
    _, kaynak = K.tts_uret("Tek cümlelik bir cevap bu.", s_iki)
    kontrol("iki kez zaman aşımı -> Edge-TTS yedeği", kaynak == "edge")
    sahte_tts_hata = SahteOpenAI(tts_hata=True)
    t = time.time()
    pcm_e, kaynak = K.tts_uret("Merhaba, ben Pıtırcık!", sahte_tts_hata)
    sure = len(pcm_e) / 32000.0
    kontrol("OpenAI TTS hata -> Edge-TTS devreye girdi", kaynak == "edge" and len(pcm_e) > 8000, f"{sure:.2f} sn, {time.time()-t:.1f} sn sürdü")
    if pcm_e:
        wav_kaydet(KAYIT / "test_edge_ornek.wav", pcm_e)
        xe = np.frombuffer(pcm_e, "<i2").astype(np.float32)
        kontrol(f"Edge çıktısı {ayarlar.NORMALIZE_TARGET_DBFS} dBFS",
                abs(20 * np.log10(np.max(np.abs(xe)) / 32768.0) - ayarlar.NORMALIZE_TARGET_DBFS) < 0.3)

    print("\n== günlük sınır (T13) ==")
    ayarlar.SAYAC_DOSYASI = gecici / "sayac2.json"
    os.environ["PITIRCIK_GUNLUK_SINIR"] = "2"
    K._client = SahteOpenAI()
    kodlar = [c.post("/ask_text", json={"soru": f"soru {i}"}).status_code for i in range(3)]
    kontrol("3. istekte 429", kodlar == [200, 200, 429], str(kodlar))
    os.environ.pop("PITIRCIK_GUNLUK_SINIR", None)
    with open(ayarlar.SAYAC_DOSYASI, "w", encoding="utf-8") as f:
        json.dump({"tarih": "2000-01-01", "sayi": 999}, f)
    os.environ["PITIRCIK_GUNLUK_SINIR"] = "2"
    kontrol("gece yarısı sıfırlama (eski tarih)", K.sayac_kontrol_ve_artir() is True)
    os.environ.pop("PITIRCIK_GUNLUK_SINIR", None)

    print("\n== ses önbelleği (en fazla 10) ==")
    K._audio_cache.clear()
    kimlikler = [K.cache_ekle(b"\x00\x00" * (i + 1)) for i in range(13)]
    kontrol("önbellek ≤ 10", len(K._audio_cache) == 10)
    kontrol("en eskiler silindi", kimlikler[0] not in K._audio_cache and kimlikler[-1] in K._audio_cache)

    print("\n== OpenAI hatası -> 503, anahtar sızmaz ==")
    K._client = SahteOpenAI(llm_hata=Exception("Incorrect API key provided: sk-proj-ABCDEF123456. Authentication"))
    K._llm_secenek_onbellek.clear()
    ayarlar.SAYAC_DOSYASI = gecici / "sayac3.json"
    r = c.post("/ask_text", json={"soru": "selam"})
    kontrol("LLM yetki hatası -> 503", r.status_code == 503)
    kontrol("guvenli_metin anahtarı maskeler", "ABCDEF" not in K.guvenli_metin("key sk-proj-ABCDEF123456 hata"))

    print("\n== günlük (JSONL) ==")
    dosyalar = list(gecici.glob("sorular_*.jsonl"))
    kontrol("JSONL dosyası oluştu", len(dosyalar) == 1)
    if dosyalar:
        icerik = dosyalar[0].read_text(encoding="utf-8")
        satirlar = [json.loads(s) for s in icerik.splitlines() if s.strip()]
        kontrol("JSONL alanları (zaman, duyulan, cevap, duygu, sureler, modeller)",
                all({"zaman", "duyulan", "cevap", "duygu", "sureler", "modeller"} <= set(s) for s in satirlar), f"{len(satirlar)} kayıt")
        kontrol("JSONL'de anahtar yok", "sk-" not in icerik)
        kontrol("parçalı kayıtlarda 'ilk_ses' süresi var", any("ilk_ses" in s["sureler"] for s in satirlar))


def canli_testler():
    print("\n== CANLI test (OPENAI_API_KEY var) ==")
    K.baslat()
    c = K.app.test_client()
    ayarlar.SAYAC_DOSYASI = Path(tempfile.mkdtemp(prefix="pitircik_canli_")) / "sayac.json"
    r = c.get("/ping")
    kontrol("/ping openai=true", r.get_json().get("openai") is True)
    for soru in ["Merhaba, kimsin?", "Bana ders çalışma tavsiyesi ver", "PWM nedir?"]:
        r = c.post("/ask_text", json={"soru": soru}, headers={"X-Ruh-Hali": "M=60;E=60"})
        j = r.get_json() or {}
        sat = j.get("ekran", "").split("\n")
        ok = r.status_code == 200 and len(sat) <= 4 and all(len(s) <= 21 for s in sat)
        kontrol(f"/ask_text '{soru}'", ok, f"HTTP {r.status_code} | {j.get('cevap', '')[:60]}")
        if r.status_code == 200 and j.get("id"):
            a = c.get(f"/audio/{j['id']}")
            kontrol("  ses 16 kHz PCM", a.status_code == 200 and len(a.data) > 3200, f"{len(a.data)/32000:.2f} sn")
            wav_kaydet(KAYIT / f"test_canli_{abs(hash(soru)) % 10000}.wav", a.data)
    sureler = []
    for i in range(5):
        t = time.time()
        r = c.post("/ask_text", json={"soru": "Bugün hava nasıl?"}, headers={"X-Ruh-Hali": "M=50;E=50"})
        if r.status_code == 200:
            c.get(f"/audio/{r.get_json()['id']}")
        sureler.append(time.time() - t)
    ort = sum(sureler) / len(sureler)
    kontrol("5 denemenin ortalaması ≤ 4 sn", ort <= 4.0, f"ortalama {ort:.2f} sn")
    # /ask turu: OpenAI TTS ile soru sesi üret
    pcm, kaynak = K.tts_uret("Bugün hava nasıl?", K._client)
    kontrol("TTS ile soru sesi üretildi", len(pcm) > 3200, kaynak)
    r = c.post("/ask", data=pcm[:ayarlar.MAX_ASK_BYTES], content_type="application/octet-stream", headers={"X-Ruh-Hali": "M=50;E=50"})
    kontrol("/ask uçtan uca", r.status_code == 200, f"duyulan={r.get_json().get('duyulan') if r.status_code == 200 else r.status_code}")
    # ses örnekleri
    for ses in ["coral", "nova", "shimmer"]:
        try:
            rr = K._client.audio.speech.create(model=ayarlar.TTS_MODEL, voice=ses, input="Merhaba, ben Pıtırcık! Bugün sana nasıl yardım edebilirim?",
                                               instructions=ayarlar.TTS_TALIMAT, response_format="pcm")
            wav_kaydet(KAYIT / f"ses_ornek_{ses}.wav", K.postprocess_pcm16k(K.resample_24k_to_16k(rr.content), -3.0))
            kontrol(f"ses örneği {ses}", True)
        except Exception as e:  # noqa: BLE001
            kontrol(f"ses örneği {ses}", False, K.guvenli_metin(e))


if __name__ == "__main__":
    offline = "--offline" in sys.argv
    if offline:
        offline_testler()
    elif os.environ.get("OPENAI_API_KEY", "").strip():
        offline_testler()
        canli_testler()
    else:
        print("OPENAI_API_KEY yok -> yalnızca çevrimdışı (sahte) testler çalışıyor.")
        offline_testler()
    gecen = sum(1 for _, ok in SONUCLAR if ok)
    print(f"\nSONUC: {gecen}/{len(SONUCLAR)} PASS")
    for ad, ok in SONUCLAR:
        if not ok:
            print(f"  BASARISIZ: {ad}")
    sys.exit(0 if gecen == len(SONUCLAR) else 1)
