# -*- coding: utf-8 -*-
"""Pıtırcık köprüsü ayarları. API anahtarı BURADA YOKTUR (yalnızca OPENAI_API_KEY ortam değişkeni)."""
from pathlib import Path

SURUM = "1.0.0"

HOST = "0.0.0.0"
PORT = 5000

MAX_CONTENT_LENGTH = 256 * 1024
MAX_ASK_BYTES = 192000          # 6 sn @ 16 kHz s16le mono

SAMPLE_RATE_ESP = 16000
SAMPLE_RATE_OPENAI_TTS = 24000

AUDIO_CACHE_MAX = 10
GUNLUK_SINIR = 300              # env: PITIRCIK_GUNLUK_SINIR ile ezilebilir

# Model adları (sırayla denenir; bulunamazsa sıradakine geçilir)
STT_MODELLER = ["gpt-transcribe", "gpt-4o-mini-transcribe"]
LLM_MODELLER = ["gpt-6-luna", "gpt-5.4-nano", "gpt-5-mini"]
TTS_MODEL = "gpt-4o-mini-tts"   # 6 Ocak 2027'de kapanacak; demo öncesi kullanılır
TTS_SES = "sage"
TTS_HIZ = 1.15
TTS_ALTERNATIF_SESLER = ["coral", "nova", "shimmer", "sage"]
TTS_TALIMAT = "Tatlı, sevimli, sıcak ve neşeli genç bir arkadaş sesiyle konuş; doğal, güler yüzlü ve akıcı Türkçe olsun."

EDGE_TTS_SES = "tr-TR-EmelNeural"
TTS_ZAMAN_ASIMI = 6.0           # tek cümlelik TTS isteği (sn); aşılırsa bir kez daha denenir
TTS_CUMLE_ARASI_MS = 100        # cümle cümle üretilen sesin arasına eklenen ek sessizlik
PARCA_BEKLEME_SN = 15.0         # GET /audio/<id>?p=n: parça hazır olana kadar en fazla bu kadar bekle
# Parçalı modda ilk parça bu kadar karakterse tek başına kalır ("Merhaba!" = 8 -> ayrı, "Evet." = 5 -> birleşir).
ILK_PARCA_MIN_KR = 6
# Yavaş cümleye bir yedek TTS isteği. Eşik = taban + karakter * uzunluk; normal TTS süresi cümle uzadıkça artar
# (8 kr ≈ 1.58 sn, 60 kr ≈ 2.1 sn, 120 kr ≈ 2.7 sn). TTS_YEDEK_ISTEK=False ile kapanır.
TTS_YEDEK_ISTEK = True
TTS_YEDEK_TABAN_SN = 1.5
TTS_YEDEK_KARAKTER_SN = 0.01

LLM_MAX_TOKENS = 200
# Akıl yürütme seviyesi deneme sırası (None = parametreyi gönderme). 7 Aralık ölçümü, gpt-6-luna:
# none 1,66 sn | low 1,91 sn | 'minimal' desteklenmiyor (400)
LLM_AKIL_SIRASI = ["none", "low", None]
# Yavaş STT/LLM çağrısına tek yedek istek (ilk başarı kullanılır). 7 Aralık ölçümü:
# STT 0.7-1.7 sn, LLM 1.3-3.2 sn; bir LLM çağrısı 22 sn takıldı. 0 = kapalı.
# Kopya yalnız çağrı yavaşsa para harcar.
STT_YEDEK_SN = 3.0
LLM_YEDEK_SN = 4.0

# STT ön işlemesi: fısıltı, uçtaki tık/sessizlik, yüksek tepe
STT_ON_ISLEME = True
STT_HPF_HZ = 80                 # uğultu ve elde tutma gürültüsü
STT_KIRP_PAD_MS = 300           # ilk/son konuşma çerçevesinin iki yanı
STT_HEDEF_DBFS = -3.0           # tepe hedefi
STT_MAX_KAZANC_DB = 20          # sessiz kayda en fazla bu kadar kazanç
# Özel ad ve teknik sözcükler için ipucu (model sessizlikte listeyi tekrar edebilir).
STT_IPUCU = "Pıtırcık, Bartın, ESP32, PWM, OLED, bulanık mantık, Arduino, sensör, mikrodenetleyici"

SILENCE_THRESHOLD_DBFS = -45.0
SILENCE_PAD_MS = 120
NORMALIZE_TARGET_DBFS = -2.0

PROJE_KOK = Path(__file__).resolve().parent.parent
KAYIT_KLASORU = PROJE_KOK / "kayitlar"
SAYAC_DOSYASI = KAYIT_KLASORU / "gunluk_sayac.json"

SESSIZ_CEVAP = "Seni tam duyamadım, bir daha söyler misin?"
SESSIZ_EKRAN = "Seni duyamadim,\nbir daha soyler\nmisin?"


def sistem_talimati_olustur(m: int, e: int, sicaklik=None) -> str:
    """LLM sistem talimatı (IS_DOSYASI Bölüm 4.4)."""
    metin = (
        "Sen Pıtırcık'sın: öğrencinin masasında duran, OLED gözlü, sevimli ve esprili bir yapay zekâ masa arkadaşısın.\n"
        "Bartın Üniversitesi BTS421 dersinde öğrenciler tarafından yapıldın.\n"
        "Kurallar:\n"
        "- Türkçe cevap ver. En fazla 2 kısa cümle (yaklaşık 25 kelime). Sesli okunacak; liste, emoji, kod, markdown kullanma.\n"
        "- Sıcak, cesaretlendirici ve kısa ol. Bilmediğin şeyi uydurma; emin değilsen kısaca söyle.\n"
        "- \"duygu\": cevabın tonuna göre mutlu, uzgun, saskin ya da notr.\n"
        "- \"ekran\": cevabın özeti; Türkçe harfleri ASCII'ye çevir (ğ→g, ş→s, ı→i, İ→I, ö→o, ü→u, ç→c); "
        "en fazla 4 satır, satır başına en fazla 21 karakter, satırları \\n ile ayır.\n"
        f"Bağlam: Pıtırcık'ın şu anki ruh hâli mutluluk={int(m)}/100, enerji={int(e)}/100. "
        "Mutluluk düşükse biraz kırgın, enerji düşükse uykulu bir tonla konuş ama yine de yardımcı ol."
    )
    if sicaklik is not None:
        metin += (
            f" İç sıcaklık sensörü yaklaşık {int(round(sicaklik))} °C gösteriyor; bu çipin kendi sıcaklığıdır, "
            "oda sıcaklığı değildir. Yalnızca soru sıcaklık, hava ya da \"nasılsın\" ile ilgiliyse "
            "esprili bir şekilde kısaca değin."
        )
    return metin
