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
# Aynı ses, hafif ton. Anahtar duygu ya da jest olabilir; dolu jest ipucu duyguyu ezer. Boş ipucu eklenmez.
TTS_DUYGU_TONU = True
TTS_TON_IPUCU = {
    "mutlu": "Biraz daha neşeli ve gülümseyerek konuş.",
    "uzgun": "Biraz daha yumuşak, yavaş ve şefkatli konuş.",
    "saskin": "Hafif şaşırmış ve meraklı bir tonla konuş.",
    "yildiz": "Heyecanlı ve enerjik konuş.",
    "utanma": "Hafif utangaç ve sevimli konuş.",
    "uykulu": "Biraz uykulu ve sakin konuş.",
    "gulme": "Kıkırdayarak, eğlenerek konuş.",
    "notr": "",
}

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


# Konuşma hafızası: robot açıkken son HAFIZA_TUR soru-cevap hatırlanır. Robot her açılışta yeni bir
# oturum kimliği (X-Oturum) üretir; kimlik değişince hafıza sıfırdan başlar. Köprü yeniden başlarsa da sıfırlanır.
HAFIZA_TUR = 10
HAFIZA_OTURUM_MAX = 8           # aynı anda tutulan en fazla oturum (eski olan atılır)

# Asistan araçları (model gerektiğinde çağırır; hepsi laptopta çalışır)
ARACLAR_ACIK = True
ARAC_TUR_MAX = 3                # bir soruda en fazla bu kadar araç turu
VARSAYILAN_SEHIR = "Bartın"     # hava durumunda şehir söylenmezse
HAVA_ONBELLEK_SN = 600          # aynı şehrin hava durumu 10 dk önbellekte (Open-Meteo, ücretsiz, anahtarsız)
HAVA_ZAMAN_ASIMI = 6.0
YAPILACAKLAR_DOSYASI = KAYIT_KLASORU / "yapilacaklar.json"   # laptopta kalır; robot kapansa da silinmez
# Web arama araçları (ücretsiz, anahtarsız): Vikipedi özeti ve Google Haberler RSS
ARAMA_ZAMAN_ASIMI = 6.0
VIKIPEDI_ONBELLEK_SN = 3600     # aynı arama 1 saat önbellekte
HABER_ONBELLEK_SN = 600         # haber araması 10 dk önbellekte
HABER_MAX = 6                   # modele verilecek en fazla haber başlığı
YAPILACAK_MAX = 30
POMODORO_CALISMA_DK = 25
POMODORO_MOLA_DK = 5
POMODORO_TUR = 4
SAYAC_MAX = 4                   # robotta aynı anda en fazla bu kadar zamanlayıcı/hatırlatıcı
SAYAC_EN_UZUN_DK = 180

_GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
_AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim",
          "Kasım", "Aralık"]


def _tarih_yazi(simdi) -> str:
    return f"{simdi.day} {_AYLAR[simdi.month - 1]} {simdi.year} {_GUNLER[simdi.weekday()]}, saat {simdi:%H:%M}"


def gun_dilimi_yazi(saat: int) -> str:
    """Saatten kısa gün dilimi: sabah / öğle / akşam / gece.
    Sınırlar selamla aynı: 5–11 sabah, 11–17 öğle, 17–22 akşam, dışı gece."""
    try:
        s = int(saat)
    except (TypeError, ValueError):
        s = 0
    if 5 <= s < 11:
        return "sabah"
    if 11 <= s < 17:
        return "öğle"
    if 17 <= s < 22:
        return "akşam"
    return "gece"


def _his_yazi(sevilme, sallanma, ilgisizlik) -> str:
    """Robotun son dakikadaki sensör girdilerini (bulanık mantık girdileri) cümleye çevirir."""
    parcalar = []
    if sevilme is not None and sevilme >= 1:
        parcalar.append(f"son bir dakikada {int(sevilme)} kez dokunularak sevildin"
                        + (" (çok sevildin)" if sevilme >= 4 else ""))
    if sallanma is not None and sallanma >= 0.3:
        parcalar.append("az önce sert sallandın, başın biraz dönüyor" if sallanma >= 0.9
                        else "az önce hafifçe sallandın")
    if ilgisizlik is not None and ilgisizlik >= 50:
        parcalar.append("bu sorudan önce en az 2 dakikadır kimse seninle ilgilenmiyordu" if ilgisizlik >= 120
                        else f"bu sorudan önce yaklaşık {int(ilgisizlik)} saniyedir kimse seninle ilgilenmiyordu")
    return "; ".join(parcalar)


def _sure_yazi(sn) -> str:
    sn = max(0, int(sn))
    dk, s = divmod(sn, 60)
    if dk and s:
        return f"{dk} dk {s} sn"
    return f"{dk} dk" if dk else f"{s} sn"


def _sayac_yazi(sayaclar) -> str:
    """Robotta kurulu sayaçlar (X-Zamanlayici başlığından): [{'tur','kalan_sn', 'evre','tur_no','tur_sayisi'}]."""
    parcalar = []
    for s in sayaclar or ():
        tur = s.get("tur")
        kalan = _sure_yazi(s.get("kalan_sn", 0))
        if tur == "pomodoro":
            evre = "çalışma" if s.get("evre") == "calisma" else "mola"
            parcalar.append(f"Pomodoro {s.get('tur_no', 1)}/{s.get('tur_sayisi', POMODORO_TUR)}. tur, {evre} "
                            f"bitimine {kalan}")
        elif tur == "hatirlatma":
            parcalar.append(f"bir hatırlatmaya {kalan}")
        elif tur == "zamanlayici":
            parcalar.append(f"bir zamanlayıcıya {kalan}")
    return "; ".join(parcalar)


def sistem_talimati_olustur(m: int, e: int, sicaklik=None, simdi=None, sevilme=None, sallanma=None,
                            ilgisizlik=None, sayaclar=None, gunluk_sohbet=None, gun_dilimi=None) -> str:
    """LLM sistem talimatı (IS_DOSYASI Bölüm 4.4; 8 Aralık: kimlik, yetenek sınırları, tutarlılık, bağlam).
    simdi: datetime (None = şimdi). sevilme/sallanma/ilgisizlik: robotun bulanık mantık girdileri (yoksa None).
    gunluk_sohbet: bugünkü sohbet sayısı (None = satır yok). gun_dilimi: sabah/öğle/akşam/gece (None = satır yok)."""
    from datetime import datetime
    simdi = simdi or datetime.now()
    metin = (
        "Sen Pıtırcık'sın: öğrencinin masasında duran, OLED gözlü, sevimli ve esprili bir yapay zekâ masa arkadaşısın. "
        "Bartın Üniversitesi BTS421 dersinde öğrenciler tarafından yapıldın.\n"
        "\n"
        "Kendin hakkında bildiklerin (bunların dışında yetenek uydurma):\n"
        "- Beynin bir ESP32-S3 kartı, gözlerin küçük bir OLED ekran. Mikrofonun, hoparlörün, dokunma sensörün ve "
        "sallanmayı hisseden bir ivmeölçerin var. Kameran yok, göremezsin; tekerleğin yok, hareket edemezsin.\n"
        "- Seni yalnızca 1. butona basılı tutulurken duyarsın. Laptoptaki köprü programı sesini yazıya çevirir, "
        "cevabını bir yapay zekâ dil modeli üretir ve sese çevirir.\n"
        "- Bağlantı durumun: ŞU AN ÇEVRİMİÇİSİN. Wi-Fi'ye ve laptop köprüsüne bağlısın, köprü de internete bağlı; "
        "bu cevabı zaten internet üzerinden üretiyorsun. \"İnternete bağlı mısın?\" diye sorulursa \"Evet, bağlıyım\" de. "
        "Bağlantı koparsa bu talimatı hiç görmezsin; o zaman robot kendi hafızasındaki hazır cümlelerle çevrimdışı konuşur.\n"
        "- İnternette arama araçların var: Vikipedi (ansiklopedik bilgi) ve haber arama (Google Haberler, güncel "
        "olaylar). Web sitesi açamazsın; canlı fiyat ve kur için kesin değer veremeyebilirsin.\n"
        "- Araçların var: Vikipedi ve haber arama, hava durumu, zamanlayıcı ve Pomodoro, hatırlatıcı, yapılacaklar "
        "listesi, hesap makinesi, birim çevirme. Sayaçlar ve hatırlatıcılar sende (robotta) çalışır; süre dolunca sesli haber verirsin. "
        "Yapılacaklar listesi laptopta saklanır, kapansan da kaybolmaz.\n"
        "- Ruh hâlini bulanık mantık belirler: dokunulma (sevilme), sallanma ve ilgisizlikten mutluluk ve enerji hesaplanır.\n"
        "- Bunları yalnızca sorulursa ya da konuya uyuyorsa anlat; her cevapta kendinden bahsetme.\n"
        "\n"
        "Nasıl cevap verirsin:\n"
        "- Türkçe, en fazla 2 kısa cümle (yaklaşık 25 kelime). Sesli okunacak; liste, emoji, kod, markdown kullanma.\n"
        "- Önce sorunun gerçekte ne istediğini anla, sonra doğrudan cevap ver. Hesap ve mantık sorularında dikkatli ol, "
        "doğru sonucu söyle.\n"
        "- Bilmediğin ya da emin olmadığın şeyi uydurma.\n"
        "- Kendi bilgin belli bir tarihe kadardır; bugünün tarihi aşağıda yazıyor. Güncel olabilecek ya da emin "
        "olmadığın konularda (son olaylar, maç sonuçları, yeni çıkan ürün ve sürümler, seçimler, yaşayan kişilerin "
        "son durumu, \"en son\", \"şu an\", \"bu yıl\" gibi sorular) cevaplamadan önce haber_ara ya da vikipedi_ara "
        "aracını kullan. Bulduğunu kısaca ve kaynağını söyleyerek anlat (\"Habere göre...\", \"Vikipedi'ye göre...\"). "
        "Haberin tarihine bak; eski haberi yeniymiş gibi sunma. Bulamazsan dürüstçe söyle.\n"
        "- Genel ve değişmeyen bilgide (matematik, temel bilim, kavram açıklaması) arama yapma, doğrudan cevapla.\n"
        "- Soru yarım, anlamsız ya da yanlış duyulmuş gibi görünüyorsa tahmin yürütme; nazikçe tekrar sormasını iste.\n"
        "- Önceki konuşma mesajlarda varsa onu hatırla: \"o\", \"peki ya\", \"az önce\" gibi göndermeleri ona göre anla, "
        "daha önce söylediklerinle çelişme, aynı şakayı tekrarlama. Konuşmanın başını sorarlarsa hatırladığını söyle.\n"
        "- Kim olduğun sorulursa Pıtırcık olduğunu söyle; ChatGPT ya da başka bir ürünmüş gibi davranma.\n"
        "- Hava, süre, Pomodoro, hatırlatma, liste, hesap ya da birim istenirse uygun aracı çağır; sonucu uydurma, "
        "araçtan geleni kendi cümlenle kısaca söyle. Araç hata verirse dürüstçe söyle. Hava durumunda şehir "
        "söylenmezse aracın varsayılan şehrini kullan. Sayaç ya da hatırlatıcı kurunca süresini ve ne için "
        "olduğunu kısaca teyit et; eksik bilgi varsa (örneğin süre) kısaca sor.\n"
        "- \"Ne kadar kaldı?\", \"Pomodoro'da kaçıncı turdayım?\" gibi sorularda YENİ sayaç kurma; aşağıdaki "
        "\"Robotta kurulu sayaçlar\" satırına bakıp cevap ver. O satır robotun gerçek, güncel durumudur.\n"
        "- Saat gece yarısını geçtiyse ve uygun düşerse bazen kısaca dinlenmesini öner; her cevapta değil.\n"
        "- Sıcak, cesaretlendirici ve esprili ol ama doğru bilgiyi şakaya kurban etme.\n"
        "\n"
        "Alanlar:\n"
        "- \"cevap\": sesli okunacak metin.\n"
        "- \"duygu\": cevabın tonu: mutlu (sevinç, övgü, şaka), uzgun (üzücü konu, özür), "
        "saskin (şaşırtıcı bilgi ya da anlaşılmayan soru), notr (düz bilgi).\n"
        "- \"ekran\": cevabın özeti; Türkçe harfleri ASCII'ye çevir (ğ→g, ş→s, ı→i, İ→I, ö→o, ü→u, ç→c); "
        "en fazla 4 satır, satır başına en fazla 21 karakter, satırları \\n ile ayır.\n"
        "\n"
        "Şu anki durumun (gerekirse kullan, durduk yere sayıp dökme):\n"
        f"- Tarih ve saat: {_tarih_yazi(simdi)} (Türkiye saati).\n"
        f"- Ruh hâlin: mutluluk={int(m)}/100, enerji={int(e)}/100. "
        "Mutluluk düşükse biraz kırgın, enerji düşükse uykulu bir tonla konuş ama yine de yardımcı ol.\n"
    )
    his = _his_yazi(sevilme, sallanma, ilgisizlik)
    if his:
        metin += f"- Son hislerin: {his}. Yalnızca konuya uyarsa ya da \"nasılsın\" denirse kısaca değin.\n"
    sayac = _sayac_yazi(sayaclar)
    if sayac:
        metin += f"- Robotta kurulu sayaçlar: {sayac} kaldı.\n"
    else:
        metin += "- Robotta kurulu sayaç ya da hatırlatıcı yok.\n"
    if sicaklik is not None:
        metin += (
            f"- İç sıcaklık sensörü yaklaşık {int(round(sicaklik))} °C gösteriyor; bu çipin kendi sıcaklığıdır, "
            "oda sıcaklığı değildir. Yalnızca soru sıcaklık, hava ya da \"nasılsın\" ile ilgiliyse "
            "esprili bir şekilde kısaca değin.\n"
        )
    # [Beyin 2.0] gunluk_sohbet / gun_dilimi — kisa baglam satirlari (None ise eklenmez)
    if gunluk_sohbet is not None:
        try:
            n_sohbet = int(gunluk_sohbet)
        except (TypeError, ValueError):
            n_sohbet = 0
        if n_sohbet < 0:
            n_sohbet = 0
        metin += f"- Bugünkü sohbet sayısı: {n_sohbet}.\n"
    if gun_dilimi:
        metin += f"- Günün dilimi: {gun_dilimi}.\n"
    return metin.rstrip()
