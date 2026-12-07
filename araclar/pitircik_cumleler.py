# -*- coding: utf-8 -*-
"""
Pıtırcık — çevrimdışı sabit cümle üreticisi (Pitircik.md Ek C'nin uyarlaması).

Çevrimdışı modun sabit cümlelerini sentezler, köprüyle AYNI ses işlemeden geçirir (filtre + EQ + zarf
dengeleyici), 16 kHz / 16-bit / mono yapar ve ESP32'ye gömülecek phrases.h dosyasını üretir.
Ses yüksekliği, köprü sesinin ESP32'de /ses 85 ile çalındığı hâline eşitlenir (cümleler ses çarpanından geçmez).

Modlar:
  --openai   (varsayılan) köprüyle AYNI ses: OpenAI gpt-4o-mini-tts, OPENAI_API_KEY ortam değişkeni gerekir
  --edge     yedek: Edge-TTS tr-TR-EmelNeural -> ffmpeg
  --mp3-dir  hazır ses dosyalarından (ffmpeg gerekir)

Kullanım:
  python pitircik_cumleler.py --edge --text cumleler.txt --out ..\\firmware\\pitircik_ana\\phrases.h
"""
import argparse
import asyncio
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

import numpy as np

AYIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kopru")
sys.path.insert(0, os.path.abspath(AYIR))
import ayarlar  # noqa: E402
from pitircik_kopru import postprocess_pcm16k, resample_24k_to_16k  # noqa: E402  (köprüyle aynı ses işleme)

SAMPLE_RATE = 16000
# Köprü sesi NORMALIZE_TARGET_DBFS tepesinde üretilir ve ESP32'de /ses ESP_SES ile çalınır.
# Hazır cümleler ses çarpanından geçmediği için aynı yükseklikte üretilir (-2 dBFS x 0,85 ≈ -3,4 dBFS).
ESP_SES = 85
HEDEF_DBFS = ayarlar.NORMALIZE_TARGET_DBFS + 20 * math.log10(ESP_SES / 100)
LIMIT_BAYT = 1258291  # 1,2 MB


def die(msg):
    print(f"\n[HATA] {msg}\n", file=sys.stderr)
    sys.exit(1)


def isle(x: np.ndarray) -> bytes:
    """Köprüdeki işlemin aynısı: sessizlik kırpma, filtre + EQ, zarf dengeleyici, HEDEF_DBFS tepe."""
    return postprocess_pcm16k(x, HEDEF_DBFS)


def ffmpeg_pcm16k(kaynak: str, tmp: str, i: int) -> np.ndarray:
    ff = shutil.which("ffmpeg")
    if not ff:
        die("ffmpeg bulunamadı (winget install Gyan.FFmpeg).")
    raw = os.path.join(tmp, f"p{i}.raw")
    r = subprocess.run([ff, "-y", "-loglevel", "error", "-i", kaynak, "-ar", "16000", "-ac", "1", "-f", "s16le", raw],
                       capture_output=True, text=True)
    if r.returncode != 0:
        die(f"ffmpeg başarısız:\n{r.stderr}")
    with open(raw, "rb") as f:
        return np.frombuffer(f.read(), dtype="<i2")


def sentez_edge(metin: str, ses: str, tmp: str, i: int) -> np.ndarray:
    try:
        import edge_tts
    except ImportError:
        die("edge-tts kurulu değil: pip install -U \"edge-tts>=7.3.1\"")
    mp3 = os.path.join(tmp, f"p{i}.mp3")
    try:
        asyncio.run(edge_tts.Communicate(metin, ses).save(mp3))
    except Exception as e:  # noqa: BLE001
        die(f"Edge-TTS başarısız: {e}")
    return ffmpeg_pcm16k(mp3, tmp, i)


def sentez_openai(client, metin: str) -> np.ndarray:
    r = client.audio.speech.create(model=ayarlar.TTS_MODEL, voice=ayarlar.TTS_SES, input=metin,
                                   instructions=ayarlar.TTS_TALIMAT, speed=ayarlar.TTS_HIZ, response_format="pcm")
    return resample_24k_to_16k(r.content)


def c_dizi(veri: bytes, ad: str) -> str:
    satirlar = [f"// {ad}: {len(veri)} bayt, {len(veri) // 2} ornek @ {SAMPLE_RATE} Hz s16le mono",
                f"const uint8_t {ad}[] PROGMEM = {{"]
    for k in range(0, len(veri), 16):
        satirlar.append("  " + ", ".join(f"0x{b:02X}" for b in veri[k:k + 16]) + ",")
    satirlar.append("};")
    satirlar.append(f"const uint32_t {ad}_LEN = {len(veri)};")
    return "\n".join(satirlar)


def baslik_yaz(girdiler, yol: str) -> int:
    toplam = sum(len(b) for _, _, b in girdiler)
    p = [
        "// ===========================================================",
        "// Pitircik - otomatik uretilmis sabit cumle verisi (pitircik_cumleler.py)",
        f"// {SAMPLE_RATE} Hz, 16-bit, mono, ham s16le, tepe {HEDEF_DBFS:.1f} dBFS "
        f"(kopru sesi x /ses {ESP_SES}; ses seviyesi carpanindan GECMEZ)",
        f"// Toplam: {toplam} bayt ({toplam / 1024:.1f} KB)",
        "// Elle duzenlemeyin.",
        "// ===========================================================",
        "#pragma once",
        "#include <Arduino.h>",
        "",
        f"#define PHRASE_SAMPLE_RATE   {SAMPLE_RATE}",
        f"#define PHRASE_COUNT         {len(girdiler)}",
        "#define PHRASE_IDX_ACILIS    7",
        "#define PHRASE_IDX_DUYAMADIM 8",
        "",
    ]
    for ad, metin, _ in girdiler:
        p.append(f"// {ad}: {json.dumps(metin, ensure_ascii=True)}")
    p.append("")
    for ad, _, blob in girdiler:
        p.append(c_dizi(blob, ad))
        p.append("")
    p += ["typedef struct {", "  const uint8_t *data;", "  uint32_t       len;", "} Phrase;", "",
          "const Phrase PHRASES[PHRASE_COUNT] PROGMEM = {"]
    for ad, _, _ in girdiler:
        p.append(f"  {{ {ad}, {ad}_LEN }},")
    p += ["};", ""]
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(p))
    return toplam


def main():
    ap = argparse.ArgumentParser(description="Pıtırcık çevrimdışı cümle üreticisi")
    mod = ap.add_mutually_exclusive_group()
    mod.add_argument("--openai", action="store_true", help="OpenAI TTS (varsayılan)")
    mod.add_argument("--edge", action="store_true", help="Edge-TTS yedeği")
    mod.add_argument("--mp3-dir", help="Hazır ses dosyaları klasörü")
    ap.add_argument("--text", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "cumleler.txt"))
    ap.add_argument("--out", default="phrases.h")
    ap.add_argument("--voice", default=ayarlar.EDGE_TTS_SES)
    ap.add_argument("--prefix", default="PHRASE")
    a = ap.parse_args()

    girdiler = []
    with tempfile.TemporaryDirectory() as tmp:
        if a.mp3_dir:
            dosyalar = sorted(f for f in os.listdir(a.mp3_dir) if f.lower().endswith((".mp3", ".wav", ".m4a")))
            if not dosyalar:
                die("Klasörde ses dosyası yok.")
            for i, ad in enumerate(dosyalar):
                x = ffmpeg_pcm16k(os.path.join(a.mp3_dir, ad), tmp, i)
                girdiler.append((f"{a.prefix}_{i}", ad, isle(x)))
        else:
            if not os.path.isfile(a.text):
                die(f"Metin dosyası yok: {a.text}")
            with open(a.text, encoding="utf-8-sig") as f:
                satirlar = [s.strip() for s in f if s.strip() and not s.strip().startswith("#")]
            if not satirlar:
                die("Metin dosyası boş.")
            client = None
            if not a.edge:
                anahtar = os.environ.get("OPENAI_API_KEY", "").strip()
                if not anahtar:
                    die("OPENAI_API_KEY yok. Ortam değişkenini ekleyin ya da --edge kullanın.")
                from openai import OpenAI
                client = OpenAI(api_key=anahtar, timeout=60.0)
            print(f"[{len(satirlar)}] cümle sentezleniyor ({'openai ' + ayarlar.TTS_SES if client else 'edge ' + a.voice})")
            for i, s in enumerate(satirlar):
                print(f"  [{i + 1}/{len(satirlar)}] {s}")
                x = sentez_openai(client, s) if client else sentez_edge(s, a.voice, tmp, i)
                girdiler.append((f"{a.prefix}_{i}", s, isle(x)))
    toplam = baslik_yaz(girdiler, a.out)
    print(f"\nTamam: {a.out}")
    print(f"  Cümle sayısı : {len(girdiler)}")
    print(f"  Toplam       : {toplam} bayt ({toplam / 1024:.1f} KB), süre {toplam / 2 / SAMPLE_RATE:.1f} sn")
    if len(girdiler) != 9:
        print("  UYARI: 9 cümle bekleniyordu (7 çevrimdışı + açılış + duyamadım).")
    if toplam > LIMIT_BAYT:
        die(f"Toplam {toplam} bayt > 1,2 MB sınırı.")
    print("  1,2 MB sınırı: OK")


if __name__ == "__main__":
    main()
