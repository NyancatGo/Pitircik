"""Robotun ek seslerini üretir -> firmware/pitircik_ana/ek_sesler.h (IMA-ADPCM, 4 kat az flash).

Onaylı ses: OpenAI TTS (sage, TTS_HIZ) + hazır cümlelerle aynı ses işleme (pitircik_cumleler.isle),
sonra ADPCM (araclar/adpcm.py). Robottaki çözücü: firmware/pitircik_ana/adpcm.h.
Onaylı 9 cümleye (phrases.h) dokunulmaz. OPENAI_API_KEY ortam değişkeninden okunur.

  .venv\\Scripts\\python.exe araclar\\ek_sesler_uret.py
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adpcm  # noqa: E402
import pitircik_cumleler as P  # noqa: E402
from pitircik_kopru import resample_24k_to_16k  # noqa: E402  (pitircik_cumleler kopru yolunu ekler)
import ayarlar  # noqa: E402

CIKTI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "firmware", "pitircik_ana", "ek_sesler.h")

# (dizi ön eki, söylenecek metin, ek ton talimatı) — aynı ön ek = aynı kümeden rastgele seçilir
SESLER = [
    # düşünürken dolgu (kısa / uzun / çok uzun bekleme)
    ("HMM", "Hımm...", "Düşünceli, yumuşak ve kısa bir 'hımm' sesi çıkar."),
    ("HMM", "Hmm, bakalım...", "Düşünceli ve meraklı söyle."),
    ("HMM", "Bir düşüneyim...", "Düşünceli ve sakin söyle."),
    ("HMMUZUN", "Bir saniye, bakıyorum...", "Sakin, meşgul ve sevimli bir sesle söyle."),
    ("HMMUZUN", "Hmm, bu biraz uzun sürdü...", "Düşünceli ve hafif mahcup söyle."),
    ("HMMCOK", "Az kaldı, neredeyse hazır!", "Neşeli ve sabırlı bir sesle söyle."),
    ("HMMCOK", "İnternet biraz yavaş galiba, az kaldı.", "Sevimli ve hafif mahcup bir sesle söyle."),
    # tatlı tepkiler
    ("KIKIR", "Hihihi!", "Gıdıklanmış gibi tatlı tatlı kıkırdayarak gül; gerçek bir kıkırdama olsun."),
    ("KIKIR", "Hihi, gıdıklanıyorum!", "Kıkırdayarak, gıdıklanmış gibi neşeyle söyle."),
    ("ESNEME", "Haaah... uykum geldi.", "Önce gerçekten esne, sonra uykulu, yavaş ve yumuşak söyle."),
    ("SALLA", "Uuu, başım döndü!", "Sersemlemiş, komik ve sevimli bir sesle söyle."),
    ("SALLA", "Vay, dünya dönüyor!", "Başı dönmüş gibi şaşkın ve komik söyle."),
    ("TERS", "Aaa, ters döndüm!", "Şaşırmış ve gülerek söyle."),
    ("TERS", "Hop! Her şey tepetaklak!", "Şaşkın ve eğlenerek söyle."),
    ("UYAN", "Hı? Buradayım!", "Yeni uyanmış, mahmur ama sevimli söyle."),
    ("UYAN", "Uyandım, uyandım!", "Yeni uyanmış, hafif telaşlı ve sevimli söyle."),
    ("OZLE", "Seni özledim!", "Çok sevinçli ve sıcak bir sesle söyle."),
    ("OZLE", "Sonunda geldin, yaşasın!", "Heyecanlı ve sevinçli söyle."),
    ("SEVGI", "Çok tatlısın!", "Utangaç ve çok mutlu söyle."),
    ("SEVGI", "Bunu çok sevdim!", "Mutlu ve sıcak söyle."),
    ("KUTLA", "Yaşasın, bir iş daha bitti!", "Coşkulu ve gururlu söyle."),
    ("KUTLA", "Süper, listeden bir şey eksildi!", "Neşeli ve kutlar gibi söyle."),
    # kendiliğinden (nadiren, koşula göre)
    ("BOSTA", "Hey, buradayım!", "Neşeli ve dikkat çekmek isteyen sevimli bir sesle söyle."),
    ("BOSTA", "Biraz sıkıldım...", "Hafif sıkılmış, sevimli ve yumuşak söyle."),
    ("BOSTA", "Su içmeyi unutma!", "Şefkatli ve hatırlatır gibi söyle."),
    ("BOSTA", "Bir mola iyi gelebilir.", "Sakin ve şefkatli söyle."),
    ("BOSTA", "Bu sessizlik çok huzurlu.", "Sakin ve huzurlu söyle."),
    ("BOSTA", "Bugün yeni bir şey öğrendin mi?", "Meraklı ve sıcak söyle."),
    ("GECE", "Saat geç oldu, biraz dinlen.", "Yumuşak, sakin ve şefkatli söyle."),
    ("GECE", "Uykun gelmedi mi? Benim geldi.", "Uykulu ve sevimli söyle."),
    ("SABAH", "Günaydın! Bugün harika bir gün olacak!", "Enerjik ve neşeli söyle."),
    ("POMO", "Harika gidiyorsun, devam!", "Cesaretlendirici ve sıcak söyle."),
    ("POMO", "Odaklanmışsın, süpersin!", "Gururlu ve cesaretlendirici söyle."),
    ("NEFESBAS", "Hadi birlikte nefes alalım.", "Çok sakin, yavaş ve yumuşak söyle."),
    ("NEFESSON", "Çok güzel, şimdi daha sakinsin.", "Sakin, yumuşak ve memnun söyle."),
]


def sentez(client, metin: str, ek_talimat: str) -> bytes:
    r = client.audio.speech.create(model=ayarlar.TTS_MODEL, voice=ayarlar.TTS_SES, input=metin,
                                   instructions=f"{ayarlar.TTS_TALIMAT} {ek_talimat}", speed=ayarlar.TTS_HIZ,
                                   response_format="pcm")
    return P.isle(resample_24k_to_16k(r.content))       # 16 kHz s16le, hazır cümlelerle aynı seviye


def c_dizi(ad: str, veri: bytes, ornek: int) -> str:
    satir = [f"// {ad}: {ornek} ornek ({ornek / P.SAMPLE_RATE:.2f} sn), {len(veri)} bayt ADPCM",
             f"static const uint8_t {ad}[] PROGMEM = {{"]
    for k in range(0, len(veri), 20):
        satir.append("  " + ",".join(f"0x{b:02X}" for b in veri[k:k + 20]) + ",")
    satir.append("};")
    return "\n".join(satir)


def main():
    anahtar = os.environ.get("OPENAI_API_KEY", "").strip()
    if not anahtar:
        P.die("OPENAI_API_KEY yok.")
    from openai import OpenAI
    client = OpenAI(api_key=anahtar, timeout=60.0, max_retries=2)

    with ThreadPoolExecutor(6) as ex:
        pcm_list = list(ex.map(lambda s: sentez(client, s[1], s[2]), SESLER))

    import numpy as np
    sayac, girdiler, toplam, en_kotu = {}, [], 0, 99.0
    for (on, metin, _), pcm in zip(SESLER, pcm_list):
        i = sayac.get(on, 0)
        sayac[on] = i + 1
        x = np.frombuffer(pcm, dtype="<i2")
        kod = adpcm.kodla(x)
        snr = adpcm.snr_db(x, adpcm.coz(kod, x.size))
        en_kotu = min(en_kotu, snr)
        toplam += len(kod)
        girdiler.append((on, f"{on}_{i}", metin, kod, x.size))
        print(f"  {on}_{i}: {metin!r} -> {x.size / P.SAMPLE_RATE:.2f} sn, {len(kod)} B, SNR {snr:.1f} dB")

    p = ["// ===========================================================",
         "// Pitircik - ek sesler (araclar/ek_sesler_uret.py ile uretildi). Elle duzenlemeyin.",
         f"// IMA-ADPCM 4 bit, {P.SAMPLE_RATE} Hz mono; hazir cumlelerle ayni seviye (/ses {P.ESP_SES} referansi).",
         f"// Toplam {toplam} bayt ({toplam / 1024:.1f} KB). Cozucu: adpcm.h",
         "// ===========================================================",
         "#pragma once", "#include <Arduino.h>", "#include \"adpcm.h\"", ""]
    for _, ad, metin, _, _ in girdiler:
        p.append(f"// {ad}: {json.dumps(metin, ensure_ascii=True)}")
    p.append("")
    for _, ad, _, kod, ornek in girdiler:
        p += [c_dizi(ad, kod, ornek), ""]
    onekler = []
    for on, *_ in girdiler:
        if on not in onekler:
            onekler.append(on)
    for on in onekler:
        uyeler = [(ad, ornek) for o, ad, _, _, ornek in girdiler if o == on]
        p.append(f"#define {on}_COUNT {len(uyeler)}")
        p.append(f"static const AdpcmSes {on}_SESLER[{on}_COUNT] = {{")
        p += [f"  {{ {ad}, {ornek}u }}," for ad, ornek in uyeler]
        p += ["};", ""]
    with open(CIKTI, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(p))
    print(f"Tamam: ek_sesler.h | {len(girdiler)} ses, {toplam / 1024:.1f} KB, en kotu SNR {en_kotu:.1f} dB")


if __name__ == "__main__":
    main()
