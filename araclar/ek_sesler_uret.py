"""Robotun kısa ek seslerini üretir (onaylı ses: OpenAI TTS sage + hazır cümlelerle aynı ses işleme).

  hmm   -> firmware/pitircik_ana/hmm.h          (düşünürken: HMM_COUNT, HMM_SESLER[])
  tatli -> firmware/pitircik_ana/tatli_sesler.h (kıkırdama KIKIR_*, esneme ESNEME_*)

Onaylı 9 cümleye (phrases.h) dokunulmaz. OPENAI_API_KEY ortam değişkeninden okunur.

  .venv\\Scripts\\python.exe araclar\\ek_sesler_uret.py hmm
  .venv\\Scripts\\python.exe araclar\\ek_sesler_uret.py tatli
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pitircik_cumleler as P  # noqa: E402
from pitircik_kopru import resample_24k_to_16k  # noqa: E402  (pitircik_cumleler kopru yolunu ekler)
import ayarlar  # noqa: E402

FW = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "firmware", "pitircik_ana")

# grup -> (dosya, [(dizi_ön_eki, metin, ek ton talimatı), ...])
GRUPLAR = {
    "hmm": ("hmm.h", [
        ("HMM", "Hımm...", "Düşünceli, yumuşak ve kısa bir 'hımm' sesi çıkar."),
        ("HMM", "Hmm, bakalım...", "Düşünceli ve meraklı söyle."),
        ("HMM", "Bir düşüneyim...", "Düşünceli ve sakin söyle."),
        # uzun bekleme (~8,5 sn) ve cok uzun bekleme (~14 sn) dolgu sozleri
        ("HMMUZUN", "Bir saniye, bakıyorum...", "Sakin, meşgul ve sevimli bir sesle söyle."),
        ("HMMUZUN", "Hmm, bu biraz uzun sürdü...", "Düşünceli ve hafif mahcup söyle."),
        ("HMMCOK", "Az kaldı, neredeyse hazır!", "Neşeli ve sabırlı bir sesle söyle."),
        ("HMMCOK", "İnternet biraz yavaş galiba, az kaldı.", "Sevimli ve hafif mahcup bir sesle söyle."),
    ]),
    "tatli": ("tatli_sesler.h", [
        ("KIKIR", "Hihihi!", "Gıdıklanmış gibi tatlı tatlı kıkırdayarak gül; kelime okur gibi değil, gerçek bir kıkırdama olsun."),
        ("KIKIR", "Hihi, gıdıklanıyorum!", "Kıkırdayarak, gıdıklanmış gibi neşeyle söyle."),
        ("ESNEME", "Haaah... uykum geldi.", "Önce gerçekten esne, sonra uykulu, yavaş ve yumuşak bir sesle söyle."),
    ]),
}


def sentez(client, metin: str, ek_talimat: str):
    r = client.audio.speech.create(model=ayarlar.TTS_MODEL, voice=ayarlar.TTS_SES, input=metin,
                                   instructions=f"{ayarlar.TTS_TALIMAT} {ek_talimat}", speed=ayarlar.TTS_HIZ,
                                   response_format="pcm")
    return resample_24k_to_16k(r.content)


def baslik(dosya: str, girdiler) -> int:
    toplam = sum(len(b) for _, _, b in girdiler)
    p = ["// ===========================================================",
         f"// Pitircik - ek sesler (araclar/ek_sesler_uret.py ile uretildi)",
         f"// {P.SAMPLE_RATE} Hz, 16-bit, mono, ham s16le; hazir cumlelerle ayni seviye (/ses {P.ESP_SES} referansi)",
         f"// Toplam: {toplam} bayt ({toplam / 1024:.1f} KB). Elle duzenlemeyin.",
         "// ===========================================================",
         "#pragma once", "#include <Arduino.h>", ""]
    onekler = []
    for ad, _, _ in girdiler:
        on = ad.rsplit("_", 1)[0]
        if on not in onekler:
            onekler.append(on)
    for ad, metin, _ in girdiler:
        p.append(f"// {ad}: {json.dumps(metin, ensure_ascii=True)}")
    p.append("")
    for ad, _, blob in girdiler:
        p += [P.c_dizi(blob, ad), ""]
    p += ["#ifndef PITIRCIK_EK_SES_TIPI", "#define PITIRCIK_EK_SES_TIPI",
          "typedef struct {", "  const uint8_t *data;", "  uint32_t       len;", "} EkSes;", "#endif", ""]
    for on in onekler:
        uyeler = [ad for ad, _, _ in girdiler if ad.rsplit("_", 1)[0] == on]
        dizi = "HMM_SESLER" if on == "HMM" else f"{on}_SESLER"
        p.append(f"#define {on}_COUNT {len(uyeler)}")
        p.append(f"const EkSes {dizi}[{on}_COUNT] PROGMEM = {{")
        p += [f"  {{ {ad}, {ad}_LEN }}," for ad in uyeler]
        p += ["};", ""]
    if "HMM" in onekler:
        p += ["typedef EkSes HmmSes;   // eski ad", ""]
    yol = os.path.join(FW, dosya)
    with open(yol, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(p))
    return toplam


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in GRUPLAR:
        P.die(f"Kullanim: ek_sesler_uret.py <{'|'.join(GRUPLAR)}>")
    anahtar = os.environ.get("OPENAI_API_KEY", "").strip()
    if not anahtar:
        P.die("OPENAI_API_KEY yok.")
    from openai import OpenAI
    client = OpenAI(api_key=anahtar, timeout=60.0)
    dosya, liste = GRUPLAR[sys.argv[1]]
    sayac, girdiler = {}, []
    for on, metin, ek in liste:
        i = sayac.get(on, 0)
        sayac[on] = i + 1
        veri = P.isle(sentez(client, metin, ek))
        print(f"  {on}_{i}: {metin!r} -> {len(veri) / 2 / P.SAMPLE_RATE:.2f} sn")
        girdiler.append((f"{on}_{i}", metin, veri))
    toplam = baslik(dosya, girdiler)
    print(f"Tamam: {dosya} ({toplam / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
