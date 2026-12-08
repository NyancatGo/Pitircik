# -*- coding: utf-8 -*-
"""
Pıtırcık köprüsü (laptop, Python/Flask).

ESP32'den gelen ses/yazıyı OpenAI'ye gönderir; cevabı (yazı + duygu + ekran metni + 16 kHz PCM ses) geri verir.
API anahtarı YALNIZCA OPENAI_API_KEY ortam değişkeninden okunur; hiçbir yere yazılmaz.
"""
import asyncio
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import uuid
import wave
from collections import OrderedDict, deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from datetime import datetime

import numpy as np
from flask import Flask, jsonify, request, Response
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from scipy.signal import butter, resample_poly, sosfilt, sosfiltfilt

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ayarlar  # noqa: E402
import asistan_araclari  # noqa: E402

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = ayarlar.MAX_CONTENT_LENGTH

# --------------------------------------------------------------------------
# Durum
# --------------------------------------------------------------------------
_client = None                      # OpenAI istemcisi (anahtar yoksa None)
_stt_modeller = list(ayarlar.STT_MODELLER)
_llm_modeller = list(ayarlar.LLM_MODELLER)
_llm_secenek_onbellek = {}          # model -> çalışan parametre seçenekleri
_stt_ipucu_onbellek = {}            # model -> ipucu gönderilsin mi (False: model reddetti)
_audio_cache = OrderedDict()
_audio_lock = threading.Lock()
_sayac_lock = threading.Lock()
_log_lock = threading.Lock()
# Oturum (X-Oturum) -> son turlar. Robot acikken hatirlanir; yeni kimlik veya kopru yeniden baslarsa sifir.
_hafiza = OrderedDict()
_hafiza_lock = threading.Lock()


def log(msg: str):
    print(msg, flush=True)


def guvenli_metin(s) -> str:
    """Hata mesajlarında anahtar sızmasın."""
    s = str(s)
    s = re.sub(r"sk-[A-Za-z0-9_\-\*\.]+", "sk-***", s)
    return s[:300]


# --------------------------------------------------------------------------
# Ekran metni temizleme (4 satır x 21 karakter, ASCII)
# --------------------------------------------------------------------------
_TR_HARITA = {
    "ğ": "g", "Ğ": "G", "ş": "s", "Ş": "S", "ı": "i", "İ": "I",
    "ö": "o", "Ö": "O", "ü": "u", "Ü": "U", "ç": "c", "Ç": "C",
    "’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "…": "...",
}


def ekran_temizle(metin: str) -> str:
    if not metin:
        return ""
    for k, v in _TR_HARITA.items():
        metin = metin.replace(k, v)
    metin = unicodedata.normalize("NFKD", metin)
    metin = "".join(ch for ch in metin if ord(ch) < 128 and (ch >= " " or ch in "\n\t"))
    kelimeler = metin.split()          # tüm boşluk/satır sonları tek boşluğa iner
    satirlar = []
    mevcut = ""
    for kel in kelimeler:
        while len(kel) > 21:           # tek kelime 21'den uzunsa böl
            if mevcut:
                satirlar.append(mevcut)
                mevcut = ""
            satirlar.append(kel[:21])
            kel = kel[21:]
        if not kel:
            continue
        if not mevcut:
            mevcut = kel
        elif len(mevcut) + 1 + len(kel) <= 21:
            mevcut += " " + kel
        else:
            satirlar.append(mevcut)
            mevcut = kel
    if mevcut:
        satirlar.append(mevcut)
    if len(satirlar) > 4:
        satirlar = satirlar[:4]
        son = satirlar[3]
        satirlar[3] = (son + "..") if len(son) + 2 <= 21 else (son[:19] + "..")
    return "\n".join(satirlar)


# --------------------------------------------------------------------------
# Ses işleme
# --------------------------------------------------------------------------
def pcm16k_to_wav_bytes(pcm_bytes: bytes) -> io.BytesIO:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(ayarlar.SAMPLE_RATE_ESP)
        w.writeframes(pcm_bytes)
    buf.seek(0)
    buf.name = "kayit.wav"
    return buf


def resample_24k_to_16k(pcm24k: bytes) -> np.ndarray:
    if len(pcm24k) % 2:
        pcm24k = pcm24k[:-1]
    x = np.frombuffer(pcm24k, dtype="<i2").astype(np.float32)
    if x.size == 0:
        return np.zeros(0, dtype=np.int16)
    y = resample_poly(x, 2, 3)
    return np.clip(np.round(y), -32768, 32767).astype(np.int16)


def _peaking_eq_sos(sr: int, f0: float, q: float, gain_db: float) -> np.ndarray:
    """Biquad peaking EQ SOS dizisi (Audio EQ Cookbook)."""
    A = 10.0 ** (gain_db / 40.0)
    w0 = 2.0 * np.pi * f0 / sr
    alpha = np.sin(w0) / (2.0 * q)
    cw0 = np.cos(w0)
    b0 = 1.0 + alpha * A
    b1 = -2.0 * cw0
    b2 = 1.0 - alpha * A
    a0 = 1.0 + alpha / A
    a1 = -2.0 * cw0
    a2 = 1.0 - alpha / A
    return np.array([[b0 / a0, b1 / a0, b2 / a0, 1.0, a1 / a0, a2 / a0]], dtype=np.float64)


def postprocess_pcm16k(samples: np.ndarray, target_dbfs: float = ayarlar.NORMALIZE_TARGET_DBFS) -> bytes:
    x = np.asarray(samples).astype(np.float32)
    if x.size == 0:
        return b""
    sr = ayarlar.SAMPLE_RATE_ESP
    frame = sr // 100                              # 10 ms
    n_frames = max(1, x.size // frame)
    esik = 32768.0 * (10.0 ** (ayarlar.SILENCE_THRESHOLD_DBFS / 20.0))
    aktif = []
    for i in range(n_frames):
        parca = x[i * frame:(i + 1) * frame] if i < n_frames - 1 else x[i * frame:]
        rms = float(np.sqrt(np.mean(parca * parca))) if parca.size else 0.0
        if rms > esik:
            aktif.append(i)
    if aktif:
        pad = int(sr * ayarlar.SILENCE_PAD_MS / 1000)
        bas = max(0, aktif[0] * frame - pad)
        son = min(x.size, (aktif[-1] + 1) * frame + pad)
        x = x[bas:son]
    if x.size > 64:
        # 240 Hz alti alt-bas ugultusunu kes, 2.8 kHz konusma netligini artir, 6.8 kHz ustunu yumusat
        sos_hpf = butter(4, 240.0, btype="highpass", fs=sr, output="sos")
        sos_eq = _peaking_eq_sos(sr, 2800.0, 1.0, 1.75)   # sosfiltfilt iki gecis yapar -> net +3.5 dB
        sos_lpf = butter(2, 6800.0, btype="lowpass", fs=sr, output="sos")
        x = sosfiltfilt(sos_hpf, x)
        x = sosfiltfilt(sos_eq, x)
        x = sosfiltfilt(sos_lpf, x)
    tepe = float(np.max(np.abs(x))) if x.size else 0.0
    if tepe > 0:
        xn = x / tepe
        # Bozunumsuz ileri-bakisli (look-ahead) zarf dengeleyici: ses kirpilmaz, sessiz heceler yukselir
        env = uniform_filter1d(
            maximum_filter1d(np.abs(xn), size=max(1, int(sr * 0.015))),
            size=max(1, int(sr * 0.045)),
        )
        g = np.minimum(2.2, 0.55 / np.maximum(env, 0.05))
        g = uniform_filter1d(g, size=max(1, int(sr * 0.025)))
        xn = xn * g
        yeni_tepe = float(np.max(np.abs(xn)))
        hedef = 32767.0 * (10.0 ** (target_dbfs / 20.0))
        x = xn * (hedef / yeni_tepe) if yeni_tepe > 0 else xn
    x = np.clip(np.round(x), -32768, 32767).astype("<i2")
    return x.tobytes()


def _edge_tts_pcm16k(metin: str):
    """Edge-TTS -> ffmpeg -> 16 kHz s16le mono. Başarısızsa None."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        log("  [TTS] ffmpeg yok: Edge-TTS yedegi devre disi")
        return None
    try:
        import edge_tts
    except ImportError:
        log("  [TTS] edge-tts kurulu degil")
        return None
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = os.path.join(tmp, "o.mp3")
        raw = os.path.join(tmp, "o.raw")

        async def uret():
            await edge_tts.Communicate(metin, ayarlar.EDGE_TTS_SES).save(mp3)

        try:
            asyncio.run(uret())
            r = subprocess.run(
                [ffmpeg, "-y", "-loglevel", "error", "-i", mp3, "-ar", "16000", "-ac", "1", "-f", "s16le", raw],
                capture_output=True, timeout=30)
            if r.returncode != 0:
                log("  [TTS] ffmpeg hatasi")
                return None
            with open(raw, "rb") as f:
                data = f.read()
            return np.frombuffer(data[: len(data) // 2 * 2], dtype="<i2")
        except Exception as e:  # noqa: BLE001
            log(f"  [TTS] Edge-TTS hatasi: {type(e).__name__}: {guvenli_metin(e)}")
            return None


_CUMLE_SONU = re.compile(r"(?<=[.!?…])\s+")


def cumlelere_bol(metin: str, ilk_min: int = 12) -> list:
    """Cevabı cümlelere böler.
    İlk parça `ilk_min` karakterden kısaysa sonrakiyle birleşir (varsayılan 12: eski davranış).
    Sonraki parçalar 12 karakter kuralına uyar; kısa kuyruk son cümleye eklenir."""
    sonuc, tampon = [], ""
    for parca in _CUMLE_SONU.split(metin.strip()):
        tampon = f"{tampon} {parca.strip()}".strip()
        esik = ilk_min if not sonuc else 12
        if len(tampon) >= esik:
            sonuc.append(tampon)
            tampon = ""
    if tampon:
        if sonuc:
            sonuc[-1] += " " + tampon
        else:
            sonuc.append(tampon)
    return sonuc


def _gecici_hata(exc) -> bool:
    ad = type(exc).__name__
    return "Timeout" in ad or "Connection" in ad


def _ton_ipucu(duygu, jest) -> str:
    """TTS'e eklenecek kısa ton. Kapalıysa ya da ipucu boşsa "". Dolu jest anahtarı duyguyu ezer."""
    if not getattr(ayarlar, "TTS_DUYGU_TONU", False):
        return ""
    tablo = getattr(ayarlar, "TTS_TON_IPUCU", None) or {}
    if not isinstance(tablo, dict):
        return ""
    if isinstance(jest, str) and jest in tablo:
        metin = str(tablo.get(jest) or "").strip()
        if metin:
            return metin
    if isinstance(duygu, str):
        return str(tablo.get(duygu) or "").strip()
    return ""


def _tts_talimat(ton_ipucu: str = "") -> str:
    """Boş ipucu = düz TTS_TALIMAT (diğer çağıranlar etkilenmez)."""
    ek = (ton_ipucu or "").strip()
    if not ek:
        return ayarlar.TTS_TALIMAT
    return f"{ayarlar.TTS_TALIMAT.rstrip()} {ek}"


def _openai_tts_16k(client, cumle: str, ton_ipucu: str = "") -> np.ndarray:
    """Tek cümle OpenAI TTS -> 16 kHz int16 (henüz işlenmemiş). Zaman aşımı/bağlantı hatasında bir kez daha dener.
    ton_ipucu boşsa talimat değişmez; doluysa TTS_TALIMAT sonuna eklenir. Model, ses ve hız aynı kalır."""
    talimat = _tts_talimat(ton_ipucu)
    for deneme in range(2):
        try:
            r = client.audio.speech.create(
                model=ayarlar.TTS_MODEL, voice=ayarlar.TTS_SES, input=cumle,
                instructions=talimat, speed=ayarlar.TTS_HIZ, response_format="pcm",
                timeout=ayarlar.TTS_ZAMAN_ASIMI)
            ham = r.content if hasattr(r, "content") else r.read()
            return resample_24k_to_16k(ham)
        except Exception as e:  # noqa: BLE001
            if deneme == 0 and _gecici_hata(e):
                log(f"  [TTS] {type(e).__name__} -> bir kez daha deneniyor")
                continue
            raise


def _ilk_basarili(gorevler):
    """İlk başarıyla bitenin sonucu. Biri hata verirse diğeri beklenir; ikisi de hata verirse yeniden fırlatılır.
    Kaybeden istek beklenmez."""
    if len(gorevler) == 1:
        return gorevler[0].result()
    bekleyen = set(gorevler)
    hata = None
    while bekleyen:
        biten, bekleyen = wait(bekleyen, return_when=FIRST_COMPLETED)
        for g in biten:
            try:
                return g.result()
            except Exception as e:  # noqa: BLE001
                hata = e
    raise hata


def _yedekli_cagir(fn, esik: float, etiket: str):
    """fn() esik saniyede bitmezse bir yedek çağrı açar; ilk başarıyla biteni döner.
    esik <= 0 ise fn() doğrudan çalışır. Havuz bu çağrıya özeldir (takılı istek yenilerini kuyruğa almasın);
    kaybeden beklenmez."""
    if esik <= 0:
        return fn()
    ex = ThreadPoolExecutor(max_workers=2)
    try:
        bas = time.time()
        adaylar = [ex.submit(fn)]
        if not adaylar[0].done():
            wait(adaylar, timeout=esik)
        if not adaylar[0].done():
            gecen = time.time() - bas
            log(f"  [{etiket}] yavas ({gecen:.1f} sn) -> yedek istek")
            adaylar.append(ex.submit(fn))
        return _ilk_basarili(adaylar)
    finally:
        ex.shutdown(wait=False, cancel_futures=True)


def tts_cumleleri(cumleler: list, client, bosluk_ms: int = ayarlar.TTS_CUMLE_ARASI_MS, ton_ipucu: str = ""):
    """OpenAI TTS'i cümle cümle PARALEL çalıştırır; her cümleyi köprü ses işlemesinden geçirip SIRAYLA verir.
    İlk cümle hazır olur olmaz verilir (sonrakiler arkada üretilmeye devam eder). Hata olursa istisna fırlatır.
    TTS_YEDEK_ISTEK açıksa eşiği aşan cümleye bir yedek istek açılır; ilk başarıyla biten kullanılır.
    bosluk_ms: 2. cümleden itibaren başa eklenen sessizlik.
    ton_ipucu: boşsa talimat değişmez; doluysa bu cevabın her cümlesine (yedek istek dahil) eklenir."""
    bosluk = bytes(2 * ayarlar.SAMPLE_RATE_ESP * bosluk_ms // 1000)
    ipucu = ton_ipucu or ""
    ex = ThreadPoolExecutor(max_workers=max(1, 2 * len(cumleler)))
    try:
        baslar, isler = [], []
        for cumle in cumleler:
            baslar.append(time.time())
            isler.append(ex.submit(_openai_tts_16k, client, cumle, ipucu))
        for i, (cumle, gorev, bas) in enumerate(zip(cumleler, isler, baslar)):
            adaylar = [gorev]
            if ayarlar.TTS_YEDEK_ISTEK and not gorev.done():
                esik = ayarlar.TTS_YEDEK_TABAN_SN + ayarlar.TTS_YEDEK_KARAKTER_SN * len(cumle)
                kalan = esik - (time.time() - bas)
                if kalan > 0:
                    wait([gorev], timeout=kalan)
                if not gorev.done():
                    gecen = time.time() - bas
                    log(f"  [TTS] cumle {i + 1} yavas ({gecen:.1f} sn) -> yedek istek")
                    adaylar.append(ex.submit(_openai_tts_16k, client, cumle, ipucu))
            pcm = postprocess_pcm16k(_ilk_basarili(adaylar), ayarlar.NORMALIZE_TARGET_DBFS)
            if pcm:
                yield (bosluk + pcm) if i else pcm
    finally:
        ex.shutdown(wait=False, cancel_futures=True)


def tts_uret(metin: str, client, ton_ipucu: str = ""):
    """(pcm16k_bytes, kaynak) döner; hiçbiri çalışmazsa (b'', 'yok').
    ton_ipucu boşsa talimat değişmez."""
    if client is not None:
        try:
            pcm = b"".join(tts_cumleleri(cumlelere_bol(metin) or [metin], client, ton_ipucu=ton_ipucu))
            if pcm:
                return pcm, "openai"
        except Exception as e:  # noqa: BLE001
            log(f"  [TTS] OpenAI TTS hatasi ({type(e).__name__}): {guvenli_metin(e)} -> Edge-TTS")
    ed = _edge_tts_pcm16k(metin)
    if ed is not None and ed.size:
        return postprocess_pcm16k(ed, ayarlar.NORMALIZE_TARGET_DBFS), "edge"
    return b"", "yok"


# --------------------------------------------------------------------------
# OpenAI çağrıları (model yedeği + parametre uyumu)
# --------------------------------------------------------------------------
def _model_yok(exc) -> bool:
    ad = type(exc).__name__
    s = str(exc).lower()
    return (ad == "NotFoundError" or "model_not_found" in s or "does not exist" in s
            or "do not have access to the model" in s)


def _sona_at(liste, model):
    """Bulunamayan modeli listenin sonuna at; sonraki isteklerde gecikme olmasin."""
    if model in liste and len(liste) > 1:
        liste.remove(model)
        liste.append(model)


def _dbfs_yazi(tepe: float) -> str:
    if tepe <= 1e-6:
        return "-inf"
    return f"{20.0 * np.log10(tepe / 32768.0):.1f}"


def stt_on_isle(pcm: bytes) -> bytes:
    """Mikrofon PCM'ini STT'den önce sadeleştirir. İşlenemezse girdi aynen döner."""
    if not isinstance(pcm, (bytes, bytearray)):
        return b""
    ham = bytes(pcm)
    try:
        return _stt_on_isle_uygula(ham)
    except Exception:  # noqa: BLE001
        return ham


def _stt_on_isle_uygula(pcm: bytes) -> bytes:
    """DC çıkar, yüksek geçiren, kenar sessizliğini kırp, tepeyi hedefe çek."""
    if len(pcm) < 2:
        return pcm
    kullan = pcm if len(pcm) % 2 == 0 else pcm[:-1]
    if len(kullan) < 2:
        return pcm
    sr = ayarlar.SAMPLE_RATE_ESP
    cerceve = int(sr * 0.020)                       # 20 ms
    if cerceve < 1 or len(kullan) < cerceve * 2:    # bir çerçeveden kısa (ör. 100 örnek)
        return pcm
    x = np.frombuffer(kullan, dtype="<i2").astype(np.float64)
    giris_n = int(x.size)
    x -= float(np.mean(x))                          # DC
    sos = butter(2, float(ayarlar.STT_HPF_HZ), btype="highpass", fs=sr, output="sos")
    x = np.asarray(sosfilt(sos, x), dtype=np.float64)
    n_cer = giris_n // cerceve
    rms = np.empty(n_cer, dtype=np.float64)
    for i in range(n_cer):
        p = x[i * cerceve:(i + 1) * cerceve]
        rms[i] = float(np.sqrt(np.mean(p * p))) if p.size else 0.0
    taban = float(np.percentile(rms, 10))           # gürültü tabanı
    mutlak = 32768.0 * (10.0 ** (-55.0 / 20.0))     # -55 dBFS
    goreli = taban * (10.0 ** (8.0 / 20.0))         # tabanın 8 dB üstü
    konusma = [i for i in range(n_cer) if rms[i] > goreli and rms[i] > mutlak]
    if konusma:
        pay = int(sr * float(ayarlar.STT_KIRP_PAD_MS) / 1000.0)
        bas = max(0, konusma[0] * cerceve - pay)
        son = min(x.size, (konusma[-1] + 1) * cerceve + pay)
        if son - bas >= int(0.3 * sr):              # daha kısası kelime keser; dokunma
            x = x[bas:son]
    tepe = float(np.max(np.abs(x))) if x.size else 0.0
    if tepe > 0.0:
        hedef = min(32767.0, 32768.0 * (10.0 ** (float(ayarlar.STT_HEDEF_DBFS) / 20.0)))
        kazanc = hedef / tepe
        tavan = 10.0 ** (float(ayarlar.STT_MAX_KAZANC_DB) / 20.0)
        if kazanc > tavan:
            kazanc = tavan
        if tepe * kazanc > 32767.0:                 # tam skalanın üstüne çıkma
            kazanc = 32767.0 / tepe
        x = x * kazanc
    y = np.clip(np.round(x), -32768, 32767).astype("<i2")
    tepe_son = float(np.max(np.abs(y))) if y.size else 0.0
    log(f"  [STT] girdi {giris_n / sr:.1f} sn -> {y.size / sr:.1f} sn, "
        f"tepe {_dbfs_yazi(tepe)} -> {_dbfs_yazi(tepe_son)} dBFS")
    return y.tobytes()


def _stt_kelimeler(metin: str) -> list:
    return [k for k in re.split(r"[^\w]+", (metin or "").lower()) if k]


def _stt_yanki_temizle(metin: str) -> str:
    """Sessizlikte model ipucu listesini okursa boş say (mevcut 'duyamadım' yolu).
    Yankı = listeden en az 3 kelime ve başka hiçbir şey yok. "Pıtırcık!" ya da "Bulanık mantık?" gibi
    kısa gerçek sorular korunur."""
    metin = (metin or "").strip()
    if not metin:
        return ""
    kelimeler = _stt_kelimeler(metin)
    ipucu = set(_stt_kelimeler(ayarlar.STT_IPUCU))
    if not kelimeler or (len(kelimeler) >= 3 and all(k in ipucu for k in kelimeler)):
        log("  [STT] ipucu yankisi -> bos sayildi")
        return ""
    return metin


def _stt_transkripsiyon(client, model: str, pcm: bytes, ipucu: bool):
    """Tek STT isteği. Her çağrı yeni bir WAV kurar (BytesIO bir kez okunur)."""
    kw = {"model": model, "file": pcm16k_to_wav_bytes(pcm), "language": "tr"}
    if ipucu:
        kw["prompt"] = ayarlar.STT_IPUCU
    return client.audio.transcriptions.create(**kw)


def stt_cagri(client, pcm: bytes):
    """(metin, model) döner. STT_ON_ISLEME açıksa PCM önce sadeleştirilir.
    Model ipucunu reddederse aynı model ipucusuz bir kez daha denenir; bu hatırlanır."""
    if ayarlar.STT_ON_ISLEME:
        pcm = stt_on_isle(pcm)
    son_hata = None
    for model in list(_stt_modeller):
        ipucu_gonder = _stt_ipucu_onbellek.get(model, True)
        for _deneme in range(2):
            # İpucu kararı lambda'dan önce sabitlenir; yedek istek aynı kararı kullanır.
            ip = bool(ipucu_gonder and ayarlar.STT_IPUCU)
            try:
                r = _yedekli_cagir(
                    lambda m=model, ip=ip, govde=pcm: _stt_transkripsiyon(client, m, govde, ip),
                    ayarlar.STT_YEDEK_SN, "STT")
                metin = getattr(r, "text", None)
                if metin is None and isinstance(r, str):
                    metin = r
                return _stt_yanki_temizle((metin or "").strip()), model
            except Exception as e:  # noqa: BLE001
                son_hata = e
                if _model_yok(e):
                    log(f"  [STT] {model} bulunamadi -> siradaki model")
                    _sona_at(_stt_modeller, model)
                    break
                if ip and "prompt" in str(e).lower():
                    _stt_ipucu_onbellek[model] = False
                    ipucu_gonder = False
                    log(f"  [STT] {model} ipucu kabul etmedi -> ipucusuz")
                    continue
                raise
    raise son_hata if son_hata else RuntimeError("STT modeli yok")


# Yüz jesti. Bilinmeyen değer "yok" olur (duygu gibi).
_JESTLER = ("yok", "goz_kirp", "kalp", "yildiz", "utanma", "gulme", "dusunme",
            "saskin_zipla", "uykulu", "merak")

_SEMA = {
    "name": "pitircik_cevap",
    "strict": True,
    "schema": {
        "type": "object",
        "properties": {
            "cevap": {"type": "string"},
            "duygu": {"type": "string", "enum": ["mutlu", "uzgun", "saskin", "notr"]},
            "ekran": {"type": "string"},
            "jest": {"type": "string", "enum": list(_JESTLER)},
            "devam_dinle": {"type": "boolean"},
        },
        "required": ["cevap", "duygu", "ekran", "jest", "devam_dinle"],
        "additionalProperties": False,
    },
}


def _jest_sec(ham) -> str:
    """Bilinmeyen, boş ya da dize olmayan jest → yok. Büyük/küçük harf duygu gibi aynen kalır."""
    if isinstance(ham, str) and ham in _JESTLER:
        return ham
    return "yok"


def _devam_sec(ham) -> bool:
    """Yalnızca gerçek bool. 1, "true", null → false."""
    return ham if isinstance(ham, bool) else False


def _llm_kw(model, mesajlar, sec, arac_gonder):
    """Tek tamamlanma gövdesi. messages kopyalanır; yedek istek sonraki tura karışmasın."""
    kw = {"model": model, "messages": list(mesajlar)}
    kw[sec["tok"]] = ayarlar.LLM_MAX_TOKENS
    kw["response_format"] = ({"type": "json_schema", "json_schema": _SEMA}
                              if sec["rf"] == "schema" else {"type": "json_object"})
    if sec.get("reasoning"):
        kw["reasoning_effort"] = sec["reasoning"]
    if arac_gonder and sec.get("arac", True):
        kw["tools"] = asistan_araclari.ARAC_SEMALARI
    return kw


def _llm_uyar(ex, sec, arac_gitti):
    """Parametre uyumu. 'dene' yeniden dener, 'yok' model yok, 'birak' bu model bitti, 'firlat' yukarı."""
    if _model_yok(ex):
        return "yok"
    if isinstance(ex, (json.JSONDecodeError, TypeError, KeyError, IndexError, AttributeError)):
        if sec.get("rf") == "schema":
            sec["rf"] = "json_object"
            return "dene"
        return "birak"
    s = str(ex).lower()
    if "reasoning" in s and sec.get("reasoning") is not None:
        sira = ayarlar.LLM_AKIL_SIRASI
        i = sira.index(sec["reasoning"]) if sec["reasoning"] in sira else len(sira) - 2
        sec["reasoning"] = sira[i + 1] if i + 1 < len(sira) else None
        return "dene"
    if "max_completion_tokens" in s and sec.get("tok") == "max_completion_tokens":
        sec["tok"] = "max_tokens"
        return "dene"
    if "max_tokens" in s and sec.get("tok") == "max_tokens":
        sec["tok"] = "max_completion_tokens"
        return "dene"
    if arac_gitti and ("tools" in s or "tool_choice" in s):
        sec["arac"] = False
        log(f"  [LLM] araclar kabul edilmedi -> aracssiz")
        return "dene"
    if ("response_format" in s or "json_schema" in s) and sec.get("rf") == "schema":
        sec["rf"] = "json_object"
        return "dene"
    return "firlat"


def _llm_mesaj_iste(client, model, mesajlar, sec, arac_gonder):
    """(mesaj, durum, hata). durum: tamam | yok | birak. Araç reddi bu model için hatırlanır."""
    son = None
    for _deneme in range(8):
        istek = _llm_kw(model, mesajlar, sec, arac_gonder)
        try:
            r = _yedekli_cagir(
                lambda k=istek: client.chat.completions.create(**k),
                ayarlar.LLM_YEDEK_SN, "LLM")
            mesaj = r.choices[0].message
            _llm_secenek_onbellek[model] = dict(sec)
            return mesaj, "tamam", None
        except Exception as ex:  # noqa: BLE001
            son = ex
            karar = _llm_uyar(ex, sec, "tools" in istek)
            if karar == "dene":
                continue
            if karar == "yok":
                log(f"  [LLM] {model} bulunamadi -> siradaki model")
                _sona_at(_llm_modeller, model)
                return None, "yok", ex
            if karar == "birak":
                return None, "birak", ex
            raise
    return None, "birak", son if son else RuntimeError("LLM modeli yok")


def _arac_cagrilarini_al(mesaj):
    """SDK tool_calls listesini API'ye geri konacak sözlüklere çevirir."""
    ham = getattr(mesaj, "tool_calls", None)
    if not ham:
        return []
    sonuc = []
    for c in ham:
        if isinstance(c, dict):
            fn = c.get("function") or {}
            ad = fn.get("name") or ""
            arg = fn.get("arguments")
            kimlik = c.get("id") or ""
            tur = c.get("type") or "function"
        else:
            fn = getattr(c, "function", None)
            ad = getattr(fn, "name", "") if fn is not None else ""
            arg = getattr(fn, "arguments", "{}") if fn is not None else "{}"
            kimlik = getattr(c, "id", "") or ""
            tur = getattr(c, "type", None) or "function"
        if not isinstance(arg, str):
            arg = json.dumps(arg or {}, ensure_ascii=False)
        sonuc.append({
            "id": str(kimlik),
            "type": tur,
            "function": {"name": str(ad), "arguments": arg},
        })
    return sonuc


def _arac_ozet(ad, argumanlar):
    """Log satırı için kısa argüman. Anahtar ve uzun metin yazılmaz."""
    try:
        if isinstance(argumanlar, str):
            arg = json.loads(argumanlar) if argumanlar.strip() else {}
        else:
            arg = argumanlar or {}
        if not isinstance(arg, dict):
            return ""
        if ad == "hava_durumu":
            return str(arg.get("sehir") or ayarlar.VARSAYILAN_SEHIR)
        if ad == "zamanlayici_kur":
            return f"{arg.get('dakika')} dk"
        if ad == "hatirlatici_kur":
            return f"{arg.get('dakika')} dk"
        if ad == "pomodoro_baslat":
            return str(arg.get("calisma_dk") if arg.get("calisma_dk") is not None else ayarlar.POMODORO_CALISMA_DK)
        if ad == "sayac_iptal":
            return str(arg.get("hedef") or "")
        if ad == "hesapla":
            return str(arg.get("ifade") or "")[:40]
        if ad == "birim_cevir":
            return f"{arg.get('deger')} {arg.get('kaynak')}->{arg.get('hedef')}"[:60]
        if ad in ("yapilacak_ekle", "yapilacak_tamamla"):
            return str(arg.get("madde") or "")[:40]
        if ad in ("vikipedi_ara", "haber_ara"):
            return str(arg.get("sorgu") or "")[:50]
        if ad == "zar_at":
            adet = arg.get("adet")
            return "1" if adet is None else str(adet)
        if ad == "yazi_tura":
            return "yazi-tura"
        if ad == "tas_kagit_makas":
            return str(arg.get("oyuncu") or "")
    except Exception:  # noqa: BLE001
        return ""
    return ""


def _baglam_sayac_uygula(baglam, eylemler):
    """Aynı turda kurulan sayaçlar SAYAC_MAX hesabına girsin."""
    sayaclar = baglam.setdefault("sayaclar", [])
    for ey in eylemler or []:
        if not isinstance(ey, dict):
            continue
        tur = ey.get("tur")
        if tur == "iptal":
            hedef = ey.get("hedef")
            if hedef == "hepsi":
                sayaclar.clear()
            elif hedef in ("pomodoro", "zamanlayici", "hatirlatma"):
                sayaclar[:] = [s for s in sayaclar if s.get("tur") != hedef]
        elif tur in ("pomodoro", "zamanlayici", "hatirlatma"):
            sayaclar.append({"tur": tur})


def _arac_iz_isle(iz, ad, sonuc):
    """Bu isteğin kutlama / hava izi. Kutlama yalnızca gerçekten silinen maddede."""
    if not isinstance(iz, dict) or not isinstance(sonuc, dict) or "hata" in sonuc:
        return
    if ad == "yapilacak_tamamla" and sonuc.get("tamam") is True:
        iz["kutlama"] = True
    elif ad == "hava_durumu" and isinstance(sonuc.get("simdi"), dict):
        iz["hava"] = sonuc


_HAVA_SIMDI_RE = re.compile(r"\b(?:simdi\w*|suanda\w*|su an\w*)")
_HAVA_BUGUN_RE = re.compile(
    r"\b(?:bugun\w*|bu gun\w*|bu aksam\w*|bu sabah\w*|bu gece\w*|bu ogle\w*)")
_HAVA_YARIN_RE = re.compile(r"\byarin\w*")


def _hava_kod_al(hava, gun):
    blok = hava.get(gun) if isinstance(hava, dict) else None
    if isinstance(blok, dict):
        return blok.get("kod")
    return None


def _wmo_duygu(kod, model_duygu):
    """WMO → yüz. 0–1 mutlu; bulut/sis modelde kalır; yağış üzgün; fırtına şaşkın."""
    try:
        if isinstance(kod, bool):
            return model_duygu
        k = int(kod)
    except (TypeError, ValueError):
        return model_duygu
    if 0 <= k <= 1:
        return "mutlu"
    if k in (2, 3) or 45 <= k <= 48:
        return model_duygu
    if 51 <= k <= 67 or 71 <= k <= 77 or 80 <= k <= 86:
        return "uzgun"
    if 95 <= k <= 99:
        return "saskin"
    return model_duygu


def _hava_yuzu(soru, cevap, model_duygu, hava):
    """Geçerli havadan son duygu. Soru şimdi/bugün ise şimdiki kod; değilse
    cevabın anlattığı gün; anlaşılmazsa yine şimdi."""
    simdi = _hava_kod_al(hava, "simdi")
    soru_n = asistan_araclari._birim_norm(soru)
    if _HAVA_SIMDI_RE.search(soru_n) or _HAVA_BUGUN_RE.search(soru_n):
        return _wmo_duygu(simdi, model_duygu)
    cevap_n = asistan_araclari._birim_norm(cevap)
    secilen = []
    if _HAVA_YARIN_RE.search(cevap_n):
        secilen.append(_hava_kod_al(hava, "yarin"))
    if _HAVA_BUGUN_RE.search(cevap_n):
        secilen.append(_hava_kod_al(hava, "bugun"))
    if _HAVA_SIMDI_RE.search(cevap_n):
        secilen.append(simdi)
    kod = secilen[0] if len(secilen) == 1 else simdi
    return _wmo_duygu(kod, model_duygu)


def _hafiza_json(cevap, duygu, ekran, jest, devam_dinle) -> str:
    """Hafızadaki asistan turu. Eski alanlar durur; jest ve devam_dinle eklenir."""
    return json.dumps(
        {"cevap": cevap, "duygu": duygu, "ekran": ekran,
         "jest": jest, "devam_dinle": bool(devam_dinle)},
        ensure_ascii=False)


def llm_cagri(client, soru: str, m: int, e: int, sicaklik, gecmis=None,
              sevilme=None, sallanma=None, ilgisizlik=None, sayaclar=None, arac_kullan=None,
              gunluk_sohbet=None, gun_dilimi=None):
    """(dict, model, eylemler, arac_iz) döner. dict: cevap, duygu, ekran (jest modelden gelir).
    gecmis: [(soru, cevap, duygu, ekran, jest, devam_dinle), ...] (eski 4'lü tur da okunur).
    Araç turu en fazla ARAC_TUR_MAX. Hafızaya araç mesajı yazılmaz; onu çağıran yapar.
    arac_kullan=False ise (selam) tools gönderilmez.
    arac_iz: {"kutlama": bool, "hava": dict|None} — yalnızca bu istek.
    gunluk_sohbet / gun_dilimi: sistem talimatına kısa bağlam (None = satır yok)."""
    if arac_kullan is None:
        arac_kullan = bool(ayarlar.ARACLAR_ACIK)
    temel = [{"role": "system", "content": ayarlar.sistem_talimati_olustur(
        m, e, sicaklik, None, sevilme, sallanma, ilgisizlik, sayaclar=sayaclar,
        gunluk_sohbet=gunluk_sohbet, gun_dilimi=gun_dilimi)}]
    for tur in (gecmis or ()):
        eski_soru, eski_cevap, eski_duygu, eski_ekran = tur[0], tur[1], tur[2], tur[3]
        eski_jest = tur[4] if len(tur) > 4 else "yok"
        eski_devam = tur[5] if len(tur) > 5 else False
        temel.append({"role": "user", "content": eski_soru})
        temel.append({"role": "assistant", "content": _hafiza_json(
            eski_cevap, eski_duygu, eski_ekran, eski_jest, eski_devam)})
    temel.append({"role": "user", "content": soru})
    son_hata = None
    tavan = max(0, int(ayarlar.ARAC_TUR_MAX))
    arac_iz = {"kutlama": False, "hava": None}
    for model in list(_llm_modeller):
        mesajlar = list(temel)
        eylemler = []
        baglam = {"sayaclar": [dict(s) for s in (sayaclar or []) if isinstance(s, dict)]}
        sec = dict(_llm_secenek_onbellek.get(model) or {
            "rf": "schema", "tok": "max_completion_tokens", "reasoning": ayarlar.LLM_AKIL_SIRASI[0]})
        if "arac" not in sec:
            sec["arac"] = True
        tur = 0
        sema_denendi = False
        sonraki = False
        for _emniyet in range(tavan + 4):
            gonder = bool(arac_kullan) and bool(sec.get("arac", True)) and tur < tavan
            mesaj, durum, hata = _llm_mesaj_iste(client, model, mesajlar, sec, gonder)
            if hata is not None and durum != "tamam":
                son_hata = hata
            if durum == "yok":
                sonraki = True
                break
            if durum != "tamam" or mesaj is None:
                sonraki = not eylemler
                break
            cagrilar = _arac_cagrilarini_al(mesaj) if gonder else []
            if cagrilar:
                mesajlar.append({
                    "role": "assistant",
                    "content": getattr(mesaj, "content", None),
                    "tool_calls": cagrilar,
                })
                for cagri in cagrilar:
                    ad = cagri["function"]["name"]
                    arg = cagri["function"]["arguments"]
                    t_arac = time.time()
                    sonuc, yeni = asistan_araclari.arac_calistir(ad, arg, baglam)
                    _arac_iz_isle(arac_iz, ad, sonuc)
                    log(f"  [ARAC] {ad}({_arac_ozet(ad, arg)}) {time.time() - t_arac:.1f} sn")
                    if yeni:
                        eylemler.extend(e for e in yeni if isinstance(e, dict))
                        _baglam_sayac_uygula(baglam, yeni)
                    mesajlar.append({
                        "role": "tool",
                        "tool_call_id": cagri["id"],
                        "content": json.dumps(sonuc, ensure_ascii=False),
                    })
                tur += 1
                continue
            try:
                veri = json.loads(getattr(mesaj, "content", None))
            except (json.JSONDecodeError, TypeError) as ex:
                son_hata = ex
                if not sema_denendi and sec.get("rf") == "schema":
                    sec["rf"] = "json_object"
                    sema_denendi = True
                    continue
                sonraki = not eylemler
                break
            if not isinstance(veri, dict):
                son_hata = TypeError("LLM JSON nesne degil")
                sonraki = not eylemler
                break
            return veri, model, eylemler, arac_iz
        if sonraki:
            continue
        break
    raise son_hata if son_hata else RuntimeError("LLM modeli yok")


# --------------------------------------------------------------------------
# Günlük sayaç, günlük dosyası, ses önbelleği
# --------------------------------------------------------------------------
def gunluk_sinir() -> int:
    try:
        return int(os.environ.get("PITIRCIK_GUNLUK_SINIR", ayarlar.GUNLUK_SINIR))
    except ValueError:
        return ayarlar.GUNLUK_SINIR


def sayac_kontrol_ve_artir() -> bool:
    """True: izin var (sayaç arttı). False: günlük sınır aşıldı."""
    bugun = datetime.now().strftime("%Y-%m-%d")
    with _sayac_lock:
        yol = ayarlar.SAYAC_DOSYASI
        sayi = 0
        try:
            with open(yol, "r", encoding="utf-8") as f:
                d = json.load(f)
            if d.get("tarih") == bugun:
                sayi = int(d.get("sayi", 0))
        except (OSError, ValueError):
            pass
        if sayi >= gunluk_sinir():
            return False
        try:
            os.makedirs(os.path.dirname(str(yol)), exist_ok=True)
            with open(yol, "w", encoding="utf-8") as f:
                json.dump({"tarih": bugun, "sayi": sayi + 1}, f)
        except OSError:
            pass
        return True


def gunluk_sohbet_oku() -> int:
    """Bugünkü sohbet sayısı. Sayaç dosyasını salt okur; artırmaz. Eski gün ya da bozuk dosya → 0."""
    bugun = datetime.now().strftime("%Y-%m-%d")
    with _sayac_lock:
        try:
            with open(ayarlar.SAYAC_DOSYASI, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict) and d.get("tarih") == bugun:
                return max(0, int(d.get("sayi", 0)))
        except (OSError, ValueError, TypeError):
            pass
    return 0


def jsonl_yaz(kayit: dict):
    try:
        os.makedirs(str(ayarlar.KAYIT_KLASORU), exist_ok=True)
        yol = os.path.join(str(ayarlar.KAYIT_KLASORU), f"sorular_{datetime.now():%Y-%m-%d}.jsonl")
        with _log_lock:
            with open(yol, "a", encoding="utf-8") as f:
                f.write(json.dumps(kayit, ensure_ascii=False) + "\n")
    except OSError as e:
        log(f"  [LOG] yazilamadi: {e}")


class SesParcalari:
    """Cümle cümle üretilen cevap sesi ("X-Parcali: 1" gönderen ESP32 için).
    Arka plandaki üretici ekle()/bitir() çağırır; GET /audio/<id>?p=n al(n) ile parça hazır olana kadar bekler."""

    def __init__(self, toplam: int):
        self.parcalar = []              # işlenmiş 16 kHz s16le mono parçalar (sırayla)
        self.toplam = toplam            # beklenen parça sayısı; bitir() gerçek sayıya eşitler
        self.bitti = False
        self.kosul = threading.Condition()

    def ekle(self, pcm: bytes):
        with self.kosul:
            self.parcalar.append(pcm)
            self.kosul.notify_all()

    def bitir(self):
        with self.kosul:
            self.bitti = True
            self.toplam = len(self.parcalar)
            self.kosul.notify_all()

    def al(self, n: int, zaman_asimi: float):
        """(pcm, devam_var) döner; parça yoksa / süre dolarsa (None, False)."""
        with self.kosul:
            self.kosul.wait_for(lambda: len(self.parcalar) > n or self.bitti, timeout=zaman_asimi)
            if n < len(self.parcalar):
                return self.parcalar[n], n + 1 < self.toplam
            return None, False

    def hepsi(self, zaman_asimi: float) -> bytes:
        with self.kosul:
            self.kosul.wait_for(lambda: self.bitti, timeout=zaman_asimi)
            return b"".join(self.parcalar)


def cache_ekle(veri) -> str:
    """veri: tek parça PCM (bytes) ya da SesParcalari."""
    kimlik = uuid.uuid4().hex[:8]
    with _audio_lock:
        _audio_cache[kimlik] = veri
        while len(_audio_cache) > ayarlar.AUDIO_CACHE_MAX:
            _audio_cache.popitem(last=False)
    return kimlik


# --------------------------------------------------------------------------
# İstek işleme
# --------------------------------------------------------------------------
_RUH_RE = re.compile(r"M\s*=\s*(-?\d+)\s*;\s*E\s*=\s*(-?\d+)")
_RUH_ALAN_RE = re.compile(r"(?:^|;)\s*([SHI])\s*=\s*([^;]*)")
_OTURUM_RE = re.compile(r"^[A-Za-z0-9_-]{4,32}$")


def _his_kisitla(metin, alt, ust, tam_sayi: bool):
    """Basliktaki sayiyi sinira kirpar. Yoksa veya sayi degilse None."""
    if metin is None:
        return None
    metin = metin.strip()
    if tam_sayi:
        if not re.fullmatch(r"-?\d+", metin):
            return None
        deger = int(metin)
    else:
        if not re.fullmatch(r"-?\d+(?:\.\d+)?", metin):
            return None
        deger = float(metin)
    return max(alt, min(ust, deger))


def ruh_hali_oku():
    """(m, e, sicaklik, sevilme, sallanma, ilgisizlik).
    Eski robot yalniz M/E gonderir. S (0-10), H (0-2) ve I (0-120) yoksa ya da bozuksa None; sayi varsa kirpilir."""
    m = e = 50
    baslik = request.headers.get("X-Ruh-Hali", "") or ""
    mt = _RUH_RE.search(baslik)
    if mt:
        m = max(0, min(100, int(mt.group(1))))
        e = max(0, min(100, int(mt.group(2))))
    alanlar = {harf: ham for harf, ham in _RUH_ALAN_RE.findall(baslik)}
    sevilme = _his_kisitla(alanlar.get("S"), 0, 10, True)
    sallanma = _his_kisitla(alanlar.get("H"), 0.0, 2.0, False)
    ilgisizlik = _his_kisitla(alanlar.get("I"), 0, 120, True)
    sic = None
    try:
        h = request.headers.get("X-Sicaklik")
        if h not in (None, ""):
            sic = float(h)
    except ValueError:
        sic = None
    return m, e, sic, sevilme, sallanma, ilgisizlik


def oturum_oku():
    """Gecerli X-Oturum. Yoksa veya `^[A-Za-z0-9_-]{4,32}$` disindaysa None (hafiza kapali)."""
    ham = (request.headers.get("X-Oturum") or "").strip()
    if _OTURUM_RE.fullmatch(ham):
        return ham
    return None


_SAYAC_GIRDI_MAX = 6
_SAYAC_SN_TAVAN = 7 * 24 * 3600


def _sayac_parca(parca):
    """Tek X-Zamanlayici parçası. Çöp ise None."""
    if "=" not in parca:
        return None
    tur, _, geri = parca.partition("=")
    tur = tur.strip().upper()
    geri = geri.strip()
    if tur == "P":
        alan = [a.strip() for a in geri.split(",")]
        if len(alan) != 4:
            return None
        evre = alan[0].lower()
        if evre not in ("calisma", "mola"):
            return None
        try:
            kalan = int(alan[1])
            tur_no = int(alan[2])
            tur_sayisi = int(alan[3])
        except ValueError:
            return None
        if not (0 <= kalan <= _SAYAC_SN_TAVAN and 1 <= tur_no <= 99 and 1 <= tur_sayisi <= 99):
            return None
        return {"tur": "pomodoro", "evre": evre, "kalan_sn": kalan,
                "tur_no": tur_no, "tur_sayisi": tur_sayisi}
    if tur not in ("H", "Z"):
        return None
    try:
        kalan = int(geri)
    except ValueError:
        return None
    if not (0 <= kalan <= _SAYAC_SN_TAVAN):
        return None
    return {"tur": "hatirlatma" if tur == "H" else "zamanlayici", "kalan_sn": kalan}


def zamanlayici_oku():
    """X-Zamanlayici: P=calisma|mola,kalan,tur,toplam; H=kalan; Z=kalan. En fazla 6, çöp yok sayılır."""
    ham = (request.headers.get("X-Zamanlayici") or "").strip()
    if not ham:
        return []
    parcalar = [p.strip() for p in ham.split(";") if p.strip()][:_SAYAC_GIRDI_MAX]
    return [k for k in (_sayac_parca(p) for p in parcalar) if k]


def hafiza_getir(oturum):
    """Oturumun eski turleri, eskiden yeniye. Gecersiz oturumda bos liste. Varsa en son kullanilan olur."""
    if not oturum:
        return []
    with _hafiza_lock:
        kuyruk = _hafiza.get(oturum)
        if kuyruk is None:
            return []
        _hafiza.move_to_end(oturum)
        return list(kuyruk)


def hafiza_ekle(oturum, soru, cevap, duygu, ekran, jest="yok", devam_dinle=False):
    """Gercek bir turu ekler. Oturum sayisi HAFIZA_OTURUM_MAX'i asarsa en eski oturum dusurulur.
    jest / devam_dinle asistan JSON'una yazilir; tur sayisi ve oturum kurallari ayni."""
    if not oturum:
        return
    jest = _jest_sec(jest)
    devam_dinle = _devam_sec(devam_dinle)
    with _hafiza_lock:
        kuyruk = _hafiza.get(oturum)
        if kuyruk is None:
            kuyruk = deque(maxlen=ayarlar.HAFIZA_TUR)
            _hafiza[oturum] = kuyruk
        else:
            _hafiza.move_to_end(oturum)
        kuyruk.append((soru, cevap, duygu, ekran, jest, devam_dinle))
        while len(_hafiza) > ayarlar.HAFIZA_OTURUM_MAX:
            _hafiza.popitem(last=False)


def _kayit(b: dict, tts_s: float, tts_kaynak: str, ilk_ses=None):
    """Konsol satırı + JSONL. b: duyulan, cevap, duygu, ekran, stt_s, llm_s, stt_model, llm_model, t0, hafiza_tur.
    Oturum kimligi yazilmaz."""
    toplam = time.time() - b["t0"]
    hafiza_tur = int(b.get("hafiza_tur", 0))
    sureler = {"stt": round(b["stt_s"], 2), "llm": round(b["llm_s"], 2), "tts": round(tts_s, 2), "toplam": round(toplam, 2)}
    ilk = ""
    if ilk_ses is not None:
        sureler["ilk_ses"] = round(ilk_ses, 2)
        ilk = f"ilk ses hazir {ilk_ses:.1f} sn | "
    log(f"[{datetime.now():%H:%M:%S}] STT {b['stt_s']:.1f} sn | LLM {b['llm_s']:.1f} sn | TTS {tts_s:.1f} sn | "
        f"{ilk}toplam {toplam:.1f} sn | hafiza {hafiza_tur} | \"{b['duyulan']}\" -> {b['duygu']}")
    jsonl_yaz({
        "zaman": datetime.now().isoformat(timespec="seconds"),
        "duyulan": b["duyulan"], "cevap": b["cevap"], "duygu": b["duygu"], "ekran": b["ekran"],
        "jest": b.get("jest", "yok"), "devam_dinle": b.get("devam_dinle") is True,
        "hafiza_tur": hafiza_tur,
        "eylemler": list(b.get("eylemler") or []),
        "sureler": sureler,
        "modeller": {"stt": b["stt_model"], "llm": b["llm_model"], "tts": tts_kaynak},
    })


def _parcali_ses_uret(kayit: SesParcalari, cumleler: list, b: dict):
    """Arka plan: cümle sesleri hazır oldukça kayda ekler. OpenAI hiç ses veremezse tüm cevap için Edge-TTS."""
    t = time.time()
    ilk_ses = None
    kaynak = "openai"
    try:
        for pcm in tts_cumleleri(cumleler, _client, bosluk_ms=0, ton_ipucu=b.get("ton_ipucu") or ""):
            kayit.ekle(pcm)
            if ilk_ses is None:
                ilk_ses = time.time() - b["t0"]
    except Exception as e:  # noqa: BLE001
        bos = not kayit.parcalar
        log(f"  [TTS] OpenAI TTS hatasi ({type(e).__name__}): {guvenli_metin(e)} -> "
            + ("Edge-TTS" if bos else "cevap kisa kesildi"))
        if bos:
            ed = _edge_tts_pcm16k(b["cevap"])
            if ed is not None and ed.size:
                kayit.ekle(postprocess_pcm16k(ed, ayarlar.NORMALIZE_TARGET_DBFS))
                ilk_ses = time.time() - b["t0"]
                kaynak = "edge"
            else:
                kaynak = "yok"
    finally:
        kayit.bitir()
    _kayit(b, time.time() - t, kaynak, ilk_ses=ilk_ses)


def _ses_cevabi(duyulan, cevap, duygu, ekran, stt_s, llm_s, stt_model, llm_model, t0, parcali,
                hafiza_tur, eylemler, kutlama=False, jest="yok", devam_dinle=False):
    """TTS + JSON. /ask, /ask_text, /soyle ve /selam aynı gövdeyi kullanır.
    kutlama: bu istekte yapılacaklar maddesi gerçekten düştüyse True.
    jest / devam_dinle eski robotta yok sayılır. Ton, bu cevabın her cümlesine eklenir."""
    eylemler = list(eylemler or [])
    jest = _jest_sec(jest)
    devam_dinle = _devam_sec(devam_dinle)
    ton = _ton_ipucu(duygu, jest)
    b = {"duyulan": duyulan, "cevap": cevap, "duygu": duygu, "ekran": ekran, "stt_s": stt_s, "llm_s": llm_s,
         "stt_model": stt_model, "llm_model": llm_model, "t0": t0, "hafiza_tur": hafiza_tur,
         "eylemler": eylemler, "jest": jest, "devam_dinle": devam_dinle, "ton_ipucu": ton}
    govde = {"duyulan": duyulan, "cevap": cevap, "duygu": duygu, "ekran": ekran,
             "jest": jest, "devam_dinle": devam_dinle,
             "eylemler": eylemler, "kutlama": bool(kutlama)}
    if parcali:
        # Yalnızca parçalı yol: kısa ilk cümle ("Merhaba!") tek başına kalsın. Eski yol varsayılan 12'yi kullanır.
        cumleler = cumlelere_bol(cevap, ilk_min=ayarlar.ILK_PARCA_MIN_KR) or [cevap]
        kayit = SesParcalari(len(cumleler))
        kimlik = cache_ekle(kayit)
        threading.Thread(target=_parcali_ses_uret, args=(kayit, cumleler, b), daemon=True).start()
        govde.update({"id": kimlik, "pcm_bytes": -1})
        return jsonify(govde)
    t = time.time()
    pcm, tts_kaynak = tts_uret(cevap, _client, ton_ipucu=ton)
    tts_s = time.time() - t
    kimlik = cache_ekle(pcm) if pcm else ""
    _kayit(b, tts_s, tts_kaynak)
    govde.update({"id": kimlik, "pcm_bytes": len(pcm)})
    return jsonify(govde)


def isle(duyulan: str, stt_s: float, stt_model, m, e, sic, t0: float, parcali: bool = False,
         sevilme=None, sallanma=None, ilgisizlik=None, oturum=None, sayaclar=None):
    """STT sonrası ortak hat: LLM -> temizle -> TTS -> önbellek -> JSON.
    parcali=True: JSON LLM'den hemen sonra döner (pcm_bytes=-1); ses arka planda cümle cümle üretilir,
    ESP32 GET /audio/<id>?p=0,1,... ile alır.
    Hafizaya yalniz gercek LLM cevabi yazilir (sessiz yol, bos cevap yedegi, arac mesaji ve istisna yazilmaz)."""
    llm_s = 0.0
    llm_model = None
    hafiza_tur = 0
    eylemler = []
    kutlama = False
    jest = "yok"
    devam_dinle = False
    if len(duyulan.strip()) < 2:
        cevap, duygu, ekran = ayarlar.SESSIZ_CEVAP, "saskin", ayarlar.SESSIZ_EKRAN
    else:
        gecmis = hafiza_getir(oturum)
        hafiza_tur = len(gecmis)
        t = time.time()
        veri, llm_model, eylemler, arac_iz = llm_cagri(
            _client, duyulan, m, e, sic, gecmis, sevilme, sallanma, ilgisizlik, sayaclar=sayaclar,
            gunluk_sohbet=gunluk_sohbet_oku(), gun_dilimi=ayarlar.gun_dilimi_yazi(datetime.now().hour))
        llm_s = time.time() - t
        ham_cevap = str(veri.get("cevap", "")).strip()
        cevap = ham_cevap or "Hmm, bir an düşündüm ama söyleyemedim."
        duygu = veri.get("duygu", "notr")
        if duygu not in ("mutlu", "uzgun", "saskin", "notr"):
            duygu = "notr"
        jest = _jest_sec(veri.get("jest", "yok"))
        devam_dinle = _devam_sec(veri.get("devam_dinle", False))
        hava = arac_iz.get("hava") if isinstance(arac_iz, dict) else None
        if isinstance(hava, dict) and "hata" not in hava:
            # Hava yüzü yalnızca duyguyu değiştirir; jest ve devam_dinle aynı kalır.
            duygu = _hava_yuzu(duyulan, cevap, duygu, hava)
        ekran = ekran_temizle(str(veri.get("ekran", "")) or cevap) or ekran_temizle(cevap)
        if ham_cevap:
            hafiza_ekle(oturum, duyulan, cevap, duygu, ekran, jest, devam_dinle)
        kutlama = bool(arac_iz.get("kutlama")) if isinstance(arac_iz, dict) else False
    return _ses_cevabi(duyulan, cevap, duygu, ekran, stt_s, llm_s, stt_model, llm_model,
                       t0, parcali, hafiza_tur, eylemler, kutlama, jest, devam_dinle)


def _on_kontrol():
    """503 / 429 kontrolü; sorun yoksa None."""
    if _client is None:
        return jsonify({"hata": "OPENAI_API_KEY yok"}), 503
    if not sayac_kontrol_ve_artir():
        return jsonify({"hata": "gunluk sinir asildi"}), 429
    return None


@app.after_request
def baglanti_kapat(resp):
    resp.headers["Connection"] = "close"      # HTTP keep-alive yok
    return resp


@app.errorhandler(413)
def _e413(_e):
    return jsonify({"hata": "govde cok buyuk"}), 413


@app.route("/ping", methods=["GET"])
def ping():
    simdi = datetime.now().astimezone()
    fark = simdi.utcoffset()
    return jsonify({
        "ok": True,
        "openai": _client is not None,
        "surum": ayarlar.SURUM,
        "zaman": int(time.time()),
        "utc_fark_sn": int(fark.total_seconds()) if fark is not None else 0,
    })


@app.route("/ask", methods=["POST"])
def ask():
    t0 = time.time()
    if request.content_length is None:
        return jsonify({"hata": "Content-Length zorunlu"}), 400
    if request.content_length == 0:
        return jsonify({"hata": "govde bos"}), 400
    if request.content_length > ayarlar.MAX_ASK_BYTES:
        return jsonify({"hata": "govde cok buyuk"}), 413
    pcm = request.get_data()
    if len(pcm) == 0:
        return jsonify({"hata": "govde bos"}), 400
    if len(pcm) > ayarlar.MAX_ASK_BYTES:
        return jsonify({"hata": "govde cok buyuk"}), 413
    pcm = pcm[: len(pcm) // 2 * 2]
    on = _on_kontrol()
    if on:
        return on
    m, e, sic, sevilme, sallanma, ilgisizlik = ruh_hali_oku()
    oturum = oturum_oku()
    sayaclar = zamanlayici_oku()
    try:
        t = time.time()
        duyulan, stt_model = stt_cagri(_client, pcm)
        stt_s = time.time() - t
        return isle(duyulan, stt_s, stt_model, m, e, sic, t0, parcali=_parcali_mi(),
                    sevilme=sevilme, sallanma=sallanma, ilgisizlik=ilgisizlik, oturum=oturum,
                    sayaclar=sayaclar)
    except Exception as ex:  # noqa: BLE001
        log(f"  [HATA] /ask: {type(ex).__name__}: {guvenli_metin(ex)}")
        return jsonify({"hata": "openai hatasi"}), 503


@app.route("/ask_text", methods=["POST"])
def ask_text():
    t0 = time.time()
    veri = request.get_json(silent=True) or {}
    soru = str(veri.get("soru", "")).strip()
    if not soru:
        return jsonify({"hata": "soru bos"}), 400
    on = _on_kontrol()
    if on:
        return on
    m, e, sic, sevilme, sallanma, ilgisizlik = ruh_hali_oku()
    try:
        return isle(soru, 0.0, None, m, e, sic, t0, parcali=_parcali_mi(),
                    sevilme=sevilme, sallanma=sallanma, ilgisizlik=ilgisizlik, oturum=oturum_oku(),
                    sayaclar=zamanlayici_oku())
    except Exception as ex:  # noqa: BLE001
        log(f"  [HATA] /ask_text: {type(ex).__name__}: {guvenli_metin(ex)}")
        return jsonify({"hata": "openai hatasi"}), 503


_SOYLE_MAX = 300
def _gun_dilimi(saat: int) -> str:
    """Selam cümlesi. Saat sınırları ayarlar.gun_dilimi_yazi ile aynı (11–17 öğle → selamda gündüz)."""
    dilim = ayarlar.gun_dilimi_yazi(saat)
    if dilim == "sabah":
        return "sabah (Günaydın de)"
    if dilim == "öğle":
        return "gündüz (Merhaba ya da İyi günler de)"
    if dilim == "akşam":
        return "akşam (İyi akşamlar de)"
    return "gece, geç saat (Günaydın DEME; selam ver ve nazikçe dinlenmesini öner)"


def _selam_istegi() -> str:
    simdi = datetime.now()
    return (f"[Sistem: robot az önce açıldı. Saat {simdi:%H:%M}, günün dilimi: {_gun_dilimi(simdi.hour)}. "
            "Bu dilime ve ruh hâline uygun, en fazla 1 kısa cümlelik bir selam ver.]")
_DUYGULAR = ("mutlu", "uzgun", "saskin", "notr")


def _duygu_sec(ham, varsayilan="notr"):
    duygu = str(ham or varsayilan).strip().lower()
    return duygu if duygu in _DUYGULAR else varsayilan


@app.route("/soyle", methods=["POST"])
def soyle():
    """Sayaç/hatırlatma çalınca robot hazır metni sesletir. LLM yok, hafızaya yazılmaz."""
    t0 = time.time()
    veri = request.get_json(silent=True) or {}
    metin = str(veri.get("metin", "")).strip()
    if not metin:
        return jsonify({"hata": "metin bos"}), 400
    if len(metin) > _SOYLE_MAX:
        metin = metin[:_SOYLE_MAX]
    on = _on_kontrol()
    if on:
        return on
    duygu = _duygu_sec(veri.get("duygu"))
    ekran = ekran_temizle(metin) or ekran_temizle(metin)
    # /soyle: jest yok, devam_dinle false (gövdedeki alan yok sayılır).
    return _ses_cevabi("", metin, duygu, ekran, 0.0, 0.0, None, None, t0, _parcali_mi(), 0, [],
                       jest="yok", devam_dinle=False)


@app.route("/selam", methods=["POST"])
def selam():
    """Açılış selamı. Araç yok, hafızaya yazılmaz. X-Ruh-Hali / X-Oturum / X-Zamanlayici okunur."""
    t0 = time.time()
    on = _on_kontrol()
    if on:
        return on
    m, e, sic, sevilme, sallanma, ilgisizlik = ruh_hali_oku()
    oturum_oku()
    sayaclar = zamanlayici_oku()
    try:
        t = time.time()
        veri, llm_model, _eylem, _iz = llm_cagri(
            _client, _selam_istegi(), m, e, sic, None, sevilme, sallanma, ilgisizlik,
            sayaclar=sayaclar, arac_kullan=False)
        llm_s = time.time() - t
        ham = str(veri.get("cevap", "")).strip()
        cevap = ham or "Merhaba!"
        duygu = _duygu_sec(veri.get("duygu"))
        ekran = ekran_temizle(str(veri.get("ekran", "")) or cevap) or ekran_temizle(cevap)
        # /selam: modelin jest / devam_dinle değeri yok sayılır.
        return _ses_cevabi("", cevap, duygu, ekran, 0.0, llm_s, None, llm_model, t0, _parcali_mi(), 0, [],
                           jest="yok", devam_dinle=False)
    except Exception as ex:  # noqa: BLE001
        log(f"  [HATA] /selam: {type(ex).__name__}: {guvenli_metin(ex)}")
        return jsonify({"hata": "openai hatasi"}), 503


def _parcali_mi() -> bool:
    """ESP32 sesi cümle cümle almak istiyor mu? (yeni yazılım "X-Parcali: 1" gönderir)"""
    return request.headers.get("X-Parcali", "").strip() == "1"


def _pcm_cevabi(pcm: bytes) -> Response:
    resp = Response(pcm, mimetype="application/octet-stream")
    resp.headers["Content-Length"] = str(len(pcm))
    return resp


@app.route("/audio/<kimlik>", methods=["GET"])
def audio(kimlik):
    """Eski yol: tüm ses, bir kez indirilince silinir.
    Parçalı yol (?p=n): n. cümle hazır olana kadar bekler; X-Devam: 1 = sonraki parça var, 0 = son parça.
    Son parça (ya da olmayan parça) istendikten sonra kayıt silinir."""
    p = request.args.get("p")
    with _audio_lock:
        kayit = _audio_cache.get(kimlik)
        if kayit is not None and not isinstance(kayit, SesParcalari):
            _audio_cache.pop(kimlik, None)
    if kayit is None:
        return jsonify({"hata": "yok"}), 404
    if not isinstance(kayit, SesParcalari):
        return _pcm_cevabi(kayit)
    if p is None:                                   # parçalı kaydın tamamı (hata ayıklama için)
        pcm, devam = kayit.hepsi(2 * ayarlar.PARCA_BEKLEME_SN), False
    else:
        try:
            n = int(p)
        except ValueError:
            n = -1
        if n < 0:
            return jsonify({"hata": "p gecersiz"}), 400
        pcm, devam = kayit.al(n, ayarlar.PARCA_BEKLEME_SN)
    if not devam:
        with _audio_lock:
            _audio_cache.pop(kimlik, None)
    if not pcm:
        return jsonify({"hata": "parca yok"}), 404
    resp = _pcm_cevabi(pcm)
    resp.headers["X-Devam"] = "1" if devam else "0"
    return resp


# --------------------------------------------------------------------------
# Başlangıç
# --------------------------------------------------------------------------
def yerel_ipler():
    ipler = []
    varsayilan = None
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))            # paket gönderilmez; yalnızca varsayılan arayüz seçilir
        varsayilan = s.getsockname()[0]
        s.close()
    except OSError:
        pass
    try:
        for ip in socket.gethostbyname_ex(socket.gethostname())[2]:
            if not ip.startswith("127.") and ip not in ipler:
                ipler.append(ip)
    except OSError:
        pass
    if varsayilan and varsayilan not in ipler:
        ipler.insert(0, varsayilan)
    return ipler, varsayilan


def modelleri_dogrula():
    global _stt_modeller, _llm_modeller
    try:
        mevcut = {m.id for m in _client.models.list()}
    except Exception as e:  # noqa: BLE001
        log(f"  [MODEL] liste alinamadi ({type(e).__name__}); istek aninda yedege gecilecek")
        return
    for ad, liste in (("STT", "_stt_modeller"), ("LLM", "_llm_modeller")):
        mevcut_liste = [m for m in globals()[liste] if m in mevcut]
        if mevcut_liste:
            globals()[liste] = mevcut_liste + [m for m in globals()[liste] if m not in mevcut_liste]
        log(f"  [MODEL] {ad}: " + (globals()[liste][0] if mevcut_liste else globals()[liste][0] + " (listede yok, istek aninda denenecek)"))


def baslat():
    global _client
    anahtar = os.environ.get("OPENAI_API_KEY", "").strip()
    if anahtar:
        try:
            from openai import OpenAI
            _client = OpenAI(api_key=anahtar, timeout=25.0, max_retries=0)
            log("OPENAI_API_KEY bulundu (deger yazdirilmaz)")
            modelleri_dogrula()
        except Exception as e:  # noqa: BLE001
            _client = None
            log(f"OpenAI istemcisi baslatilamadi: {type(e).__name__}")
    else:
        _client = None
        log("OPENAI_API_KEY bulunamadi -> OpenAI'siz calisiyorum (/ask 503 doner, ESP32 cevrimdisi olur)")
    if not shutil.which("ffmpeg"):
        log("UYARI: ffmpeg yok -> Edge-TTS yedegi devre disi")
    ipler, varsayilan = yerel_ipler()
    log("=" * 60)
    for ip in ipler or ["127.0.0.1"]:
        isaret = "   <- varsayilan ag (buyuk ihtimalle Wi-Fi)" if ip == varsayilan else ""
        log(f"KOPRU HAZIR -> http://{ip}:{ayarlar.PORT}{isaret}")
    log("ESP32'ye seri portta: /kopru <ip>")
    log("=" * 60)


if __name__ == "__main__":
    baslat()
    app.run(host=ayarlar.HOST, port=ayarlar.PORT, debug=False, use_reloader=False, threaded=True)
