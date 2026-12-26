// Pitircik ana yazilimi (ESP32-S3 N16R8) - gercek donanim surumu
// Gozler (RoboEyes), dokunma, sallama, butonlar, bulanik mantik (eFLL), Wi-Fi, bas-konus,
// laptop koprusu (HTTP), cevrimdisi mod (flash'ta hazir cumleler).
// Wokwi sanal ikizinden tasindi; yapay zeka koprudedir, anahtar bu kartta YOKTUR.

#include <Arduino.h>
#include <esp_random.h>
#include <psa/crypto.h>
#include <Wire.h>
#include <WiFi.h>
#include <esp_wifi.h>
#include <HTTPClient.h>
#include <Preferences.h>
#include <ArduinoJson.h>
#include <ESP_I2S.h>
#include <Fuzzy.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <FluxGarage_RoboEyes.h>
#include <math.h>
#include <string.h>
#include <time.h>
#include <sys/time.h>
#if SOC_USB_SERIAL_JTAG_SUPPORTED
#pragma GCC diagnostic push
#pragma GCC diagnostic ignored "-Wvolatile"
#include <hal/usb_serial_jtag_ll.h>
#pragma GCC diagnostic pop
#endif
#include "phrases.h"
#include "adpcm.h"
#include "ek_sesler.h"      // HMM_*, KIKIR_*, SALLA_* ... (ek_sesler_uret.py, IMA-ADPCM)
#include "cizimler.h"       // yuzKalpGoz, yuzEsneme, yuzUyku, yuzNefes
#include "ifadeler.h"       // jest yuzleri, oyun animasyonlari, acilis
#include "vad.h"           // sohbet modu: butonsuz dinleme
#include "alkis.h"         // alkisla cagirma ve ani seste irkilme
#include "hareket.h"        // egik bakis, yan yatma, ters cevirme
#include "sallama.h"
#include "sozler.h"         // gununSozu

// --------------------------- PINLER ve SABITLER -----------------------------
#define PIN_MIC_WS        4
#define PIN_MIC_SCK       5
#define PIN_MIC_SD        6
#define PIN_AMP_DIN       7
#define PIN_AMP_BCLK      15
#define PIN_AMP_LRC       16

#define PIN_BTN_MOD       39
#define PIN_BTN_PTT       40
#define PIN_I2C_SDA       41
#define PIN_I2C_SCL       42
#define PIN_TOUCH         47

#define SCREEN_W          128
#define SCREEN_H          64
#define MPU_ADDR          0x68

#define AUDIO_RATE        16000
#define REC_MAX_SAMPLES   96000            // 6 sn @ 16 kHz
#define REC_MAX_BYTES     (REC_MAX_SAMPLES * 2)   // 192000
#define REC_MIN_SAMPLES   8000             // 0,5 sn
#define REC_SKIP_SAMPLES  2000             // mikrofon oturma gurultusu + eski tampon
#define REC_TAIL_TRIM_MS  80               // buton birakma tik'i (yalniz buton yolu)
#define MIC_HAM_SHIFT     8                // 24 bit veri, 32 bit cercevede; tam cozunurluk
#define MIC_OTO_EK_KAT    4.0f             // /mik tavaninin ustune en fazla +12 dB
#define PLAY_MAX_BYTES    (512 * 1024)

#define GIRDI_ARALIK_MS    5               // butonlar ve dokunma ayri gorevde bu aralikla ornekler
#define GIRDI_ELEK         6               // art arda bu kadar ayni ornek = kesin degisim (30 ms)
#define OZLEDIM_MS         300000UL        // bu kadar uyuduysa uyanis "ozledim"
#define KIKIR_PENCERE_MS   1500UL          // bu surede 3 dokunus = gidiklanma
#define KIKIR_BEKLE_MS     4000UL
#define SOZ_MS             4000UL          // gunun sozu ekranda
#define CIFT_TIK_MS        400UL           // Buton 2 cift tik -> nefes
#define NEFES_TUR          3UL
#define NEFES_FAZ_MS       4000UL          // 4 sn al, 4 sn ver
#define TERS_BEKLE_MS      5000UL
#define ESNEME_ONCE_MS     4000UL          // uykudan bu kadar once esne
#define HAPPY_TOUCH_MS     2000
#define EMOTION_HOLD_MS    3000
#define DIZZY_MS           2500
#define MOD_INFO_MS        4000
#define MESGUL_EKRAN_MS    1200UL
#define MOD_TEK_GECIKME_MS 350UL        // tek tik MOD'u geciktir; cift tik paneli gostermesin
#define THINKING_SAFETY_MS 40000UL      // son care: HTTP 25 sn + parca beklemesinin ustunde
#define WIFI_KOTU_MS       20000UL      // bu kadar kopuksa reconnect (auto-reconnect yetmezse)
#define SALLA_BEKLE_MS     8000UL
#define SEVGI_BEKLE_MS     30000UL
#define SPONT_ARA_MS       600000UL     // kendiliginden replik: en fazla 10 dk'da bir
#define QCMD_LEN           16
// Dusunurken dolgu sozleri: insan gibi, yalniz bekleme uzayinca
#define HMM_K1_MS          4000UL          // kisa "hmm" (her seferinde degil)
#define HMM_K2_MS          8500UL          // "Bir saniye, bakiyorum..."
#define HMM_K3_MS          14000UL         // "Az kaldi..."
#define HMM_SERI_MS        45000UL         // son konusmadan bu kadar icinde: seri sohbet, kisa hmm yok
#define HMM_KISA_ARA_MS    90000UL         // kisa hmm en fazla bu aralikla bir
#define HMM_KISA_OLASILIK  60U             // uygunsa yuzde kac ihtimalle kisa hmm
#define THINK_GAZE_MS      800UL           // bakis: NE, N, NW, N
#define THINK_NARROW_MS    2500UL          // sonra goz yuksekligi 30
#define THINK_SWEAT_MS     8000UL          // yavas cevap: ter
#define LIP_GECIKME_MS     80UL            // I2S DMA gecikmesi
#define LIP_RING           8
#define LISTEN_SAFETY_MS   9000UL
#define TALK_SAFETY_MS     45000UL
#define WIFI_RETRY_MS      30000UL
#define NABIZ_MS           1000UL          // telefon uygulamasi aciksa: komut en gec ~1 sn'de alinsin
// Telefon kapali ve bekleyen is yoksa. Eskiden 4000: uygulama yeni acilinca ilk komut 4 sn'ye kadar
// bekliyordu. Bas-konus artik nabizla carpismaz (buton basiliyken ya da komut kuyruktayken nabiz
// baslamaz), o yuzden 1,5 sn. Eski davranis icin derlemede -DNABIZ_BOS_MS=4000UL.
#ifndef NABIZ_BOS_MS
#define NABIZ_BOS_MS       1500UL
#endif
#define NABIZ_YAVAS_MS     10000UL          // Wi-Fi yokken
#define NABIZ_ERKEN_MS     300UL
#define QUZAK_LEN          6
#define ALKIS_EFENDIM_MS   650UL
#define ALKIS_UI_BEKLE_MS  5000UL
#define IRKILME_MS         1500UL
#define IRKILME_ARA_MS     60000UL
#define UYKU_KAPANIS_MS    1000UL
#define YUMUSAK_GECIS_MS   650UL
#define UYAN_KIRP_MS       380UL
#define CIFT_KIRP_ARA_MS   420UL
#define SICAKLIK_SOGUK_C   18.0f
#define SICAKLIK_SICAK_C   32.0f           // kalibresiz MPU cip sicakligi odadan yuksek okur; yanlis "erime" olmasin
#define SICAKLIK_ARA_MS    3600000UL
#define TITREME_MS         2800UL
#define ERIME_MS           3500UL

// Cevrimdisi mod icin ASCII hazir cumleler (phrases.h'deki sesle ayni sirada)
static const char *OFFLINE_EKRAN[] = {
  "Su an internete\nulasamiyorum ama\nburadayim!",
  "Bunu birlikte\nsonra arastiralim.\nYanindayim!",
  "Baglanti yok,\nama ben hala\ndinliyorum!",
  "Kisa bir mola\nverip suyunu\nicmeyi unutma!",
  "Cevrimdisiyim,\nsorunu not et\nsonra bakalim.",
  "Harika gidiyorsun,\ncalismaya devam!",
  "Ag yok ama\nPitircik seninle\nmasada!"
};
static const int OFFLINE_COUNT = sizeof(OFFLINE_EKRAN) / sizeof(OFFLINE_EKRAN[0]);

// --------------------------- TIPLER -----------------------------------------
enum PitircikState {
  ST_IDLE = 0, ST_LISTENING, ST_THINKING, ST_TALKING,
  ST_HAPPY, ST_SAD, ST_SURPRISED, ST_DIZZY, ST_SLEEPY
};

enum DuyguTipi { DUYGU_NOTR = 0, DUYGU_MUTLU, DUYGU_UZGUN, DUYGU_SASKIN };

enum CmdType : uint8_t {
  CMD_REC = 1,        // bas-konus kaydi
  CMD_ASK_TEXT,       // yazili soru
  CMD_SFX,            // ses efekti
  CMD_OPENING,        // acilis cumlesi
  CMD_PLAY_PHRASE,    // hazir cumle (UI emniyet siniri)
  CMD_RECONNECT,      // /baglan
  CMD_MIC_OLC,        // /mikolc: butonsuz olcum, kopruye gitmez
  CMD_SOYLE,          // anons: POST /soyle, sonra konus
  CMD_SELAM,          // acilis: POST /selam (govde yok)
  CMD_REC_OTO,        // sohbet modu: butonsuz dinleme (VAD)
  CMD_MELODI,
  CMD_ALARM_ZIL       // kalici alarm calarken UI her 1,5 sn'de bir gonderir (gece de tam ses)
};

enum SfxId : uint8_t {
  SFX_TOUCH = 0, SFX_DIZZY, SFX_REC_START, SFX_SHORT_BEEP, SFX_ERROR, SFX_BOOT, SFX_ALARM,
  SFX_HOP, SFX_OZLEDIM, SFX_CIVIL, SFX_KUTLAMA, SFX_NOTA,
  SFX_DINLE                 // sohbet modu: "seni dinliyorum" iki yumusak nota
};

// Ek ses klipleri (hmmTask kuyrugu). Dolgu: HMM / HMMUZUN / HMMCOK.
// Digerleri tepki veya kendiliginden replik (ADPCM).
enum SesKlipTur : uint8_t {
  KLIP_HMM = 0, KLIP_KIKIR, KLIP_ESNEME, KLIP_HMM_UZUN, KLIP_HMM_COK,
  KLIP_SALLA, KLIP_TERS, KLIP_UYAN, KLIP_OZLE, KLIP_SEVGI, KLIP_KUTLA,
  KLIP_BOSTA, KLIP_GECE, KLIP_SABAH, KLIP_POMO, KLIP_NEFESBAS, KLIP_NEFESSON,
  KLIP_TUR_ADET
};
static uint32_t gSonKonusmaBitis = 0;          // son cevabin bittigi an (UI): seri sohbet algisi
struct SesIstek {
  uint8_t tur;
  uint32_t reqId;
};

enum KonusmaSonuc : uint8_t {
  KONUSMA_TAMAM = 0,   // tum parcalar basariyla calindi
  KONUSMA_KESILDI,     // ag/indirme hatasi ya da cevrimdisi yedek (tam yanit degil)
  KONUSMA_IPTAL        // reqId != gActiveReqId (soz kesme ya da UI emniyet siniri)
};

enum EvtType : uint8_t {
  EVT_THINKING = 1, EVT_REC_SHORT, EVT_TALK_START, EVT_TALK_DONE,
  EVT_ANONS_YOK,      // kopru yok ya da ses yarida kesildi: UI metni ekranda gostersin
  EVT_SELAM_OLMADI,   // selam olmadi: UI IDLE, acilis cumlesi calindi/calinacak
  EVT_KUTLAMA,        // yapilacak bitti: kalp goz + mutlu
  EVT_SESSIZ,         // sohbet modu: duyulan konusma degilmis, sessizce bosa don
  EVT_ALKIS,          // cift alkis -> uyari ekrani (kayit baslatmaz)
  EVT_IRKILME,        // ani yuksek ses -> 1.5 sn SURPRISED
  EVT_DANS,           // melodi basliyor: duygu alani = melodi no; dans yuzu
  EVT_KALICI_ALARM,
  EVT_REC_START,      // netTask kayda gercekten basladi (reqId ile)
  EVT_TALK_KESILDI    // parcali yanit yarida kesildi: IDLE'a don, devam/jest yok
};

// Kopru "eylemler" ogesi. Metinler UTF-8, tampon 200 bayt (sonu 0).
enum EylemTur : uint8_t {
  EYLEM_ZAMAN = 1, EYLEM_HATIR, EYLEM_POMO, EYLEM_IPTAL,
  EYLEM_OYUN,               // zar / yazi-tura / tas-kagit-makas: ekranda animasyon
  EYLEM_SAYAC_EKRAN,
  EYLEM_MELODI              // kopru sarki_soyle: cevaptan sonra melodi + dans (kuyruga girmez)
};
enum OyunTur : uint8_t { OYUN_ZAR = 1, OYUN_YAZITURA, OYUN_TKM };
// Melodi notasi (sarki_soyle): f Hz, ms sure
struct Nota { uint16_t f; uint16_t ms; };   // f = 0: es (sus)
enum MelodiNo : uint8_t { MELODI_YOK = 0, MELODI_DOGUM_GUNU, MELODI_KUCUK_YILDIZ, MELODI_NINNI, MELODI_NESELI };
enum SayacEkranModu : uint8_t { SAYAC_EKRAN_GIZLI = 0, SAYAC_EKRAN_SURELI, SAYAC_EKRAN_TAM };

// Kopru "jest": cevaptan sonra yuzle yapilan hareket
enum JestTur : uint8_t {
  JEST_YOK = 0, JEST_GOZ_KIRP, JEST_KALP, JEST_YILDIZ, JEST_UTANMA, JEST_GULME,
  JEST_DUSUNME, JEST_SASKIN_ZIPLA, JEST_UYKULU, JEST_MERAK
};

#define OYUN_ANIM_MS     2200UL        // oyun animasyonu; cevap bundan sonra baslar
#define JEST_MS          2200UL        // cevaptan sonraki jest yuzu
#define OTO_DINLE_GECIKME_MS 350UL     // hoparlor yankisi sonsun
#define OTO_DINLE_MAX    3             // butonsuz ust uste en fazla
enum IptalHedef : uint8_t {
  IPTAL_HEPSI = 0, IPTAL_POMO, IPTAL_ZAMAN, IPTAL_HATIR
};

#define SAYAC_MAX     4
#define METIN_BAYT    200
#define ANONS_EKRAN_MS 5000UL
#define SAYAC_SN_TAVAN 604800L          // 7 gun

struct EylemMsg {
  uint64_t teslimId;
  uint8_t tur;
  uint8_t hedef;
  int32_t sn;
  int32_t calismaSn;
  int32_t molaSn;
  int16_t turSayisi;
  char metin[METIN_BAYT];    // zaman/hatir metni, ya da pomo mola
  char metin2[METIN_BAYT];   // pomo calisma
  char metin3[METIN_BAYT];   // pomo bitti
  uint8_t veri[4];           // oyun: zar degerleri / tura / robot,oyuncu,sonuc
};

struct AlarmYuvasi {
  char olay[17];
  uint32_t baslaMs;
  uint32_t sonMs;
  char saat[6];                // "08:00" (ekranda)
  char metin[METIN_BAYT];      // zil susunca soylenecek cumle (kopru yazar)
};

// Kopru siradaki alarmi en fazla ~12 saat once yollar: laptop gece uyusa da robot kendi saatiyle calar.
#ifndef ALARM_ONCEDEN_MAX_SN
#define ALARM_ONCEDEN_MAX_SN (13L * 3600L)
#endif
#define ALARM_ZIL_MS      40000UL   // susturulmazsa zil bu kadar tekrarlanir, sonra mesaj soylenir
#define ALARM_ZIL_ARA_MS  1500UL    // iki zil arasi

struct NetCmd {
  uint8_t  type;
  uint8_t  arg;          // sfx id / phrase idx
  uint32_t reqId;
  uint64_t teslimId;    // dogrudan melodi baslarken onaylanir
  int16_t  m, e;
  int16_t  s, i;         // S 0-10 dokunma, I 0-120 bosta sn (soru aninda)
  float    h;            // H 0-2 sallama tepesi (soru aninda)
  int16_t  tempC;        // -999 = bilinmiyor
  char     text[256];
};

struct NetEvt {
  uint8_t  type;
  uint8_t  duygu;
  uint32_t reqId;
  uint8_t  jest;         // JestTur (TALK_DONE)
  uint8_t  devam;        // 1: cevap soruyla bitti, butonsuz dinle (TALK_DONE)
};

// Kopru nabzindan UI'ya gelen tek seri komut satiri. Gizli ayar komutlari UI'de reddedilir.
struct UzakCmd {
  uint64_t teslimId;
  char text[256];
};

struct TeslimOnayi {
  uint64_t id;
  bool uygulandi;
};
static TeslimOnayi gTeslimOnayi = {};
static portMUX_TYPE gTeslimMux = portMUX_INITIALIZER_UNLOCKED;

// Sonuc: gercek (kopru) cevap ya da cevrimdisi yedek
struct Answer {
  bool real;
  bool parcali;          // pcm_bytes == -1: ses parca parca gelir
  DuyguTipi duygu;
  char ekran[160];
  char audioId[24];
  size_t pcmBytes;
  int offlineIdx;
  bool kutlama = false;  // kopru "kutlama": true (yapilacak tamamlandi)
  uint8_t jest = 0;      // JestTur
  bool devamDinle = false;
  uint32_t oyunMs = 0;   // != 0: oyun eylemi geldi (animasyon bitmeden konusma baslamaz)
  bool sessiz = false;   // sohbet modu: kopru "konusma yok" dedi (cevap calinmaz)
  uint8_t melodi = 0;    // != 0: cevaptan sonra calinacak melodi (MELODI_*)
};

// Oyun animasyonu (UI): sayacKuyrukAl doldurur, UI dongusu alir
static EylemMsg gOyunMsg;
static bool gOyunVar = false;
static bool gMelodiVar = false;         // telefondan melodi kabul edildi: UI dongusu robotu uyandirir
static volatile uint32_t gOyunReq = 0;         // bu istekte dolgu sozu yok
static bool gSohbetAcik = false;               // Preferences "sohbet": butonsuz devam dinleme
static volatile bool gAlkisAcik = true;        // Preferences "alkis": alkisla cagirma
static bool gGeceAcik = true;                  // Preferences "gece": 23-07 arasi kisik ekran + yari ses
static volatile bool gGeceKis = false;         // UI: su an gece saatlerinde mi
static volatile bool gGeceMuaf = false;        // ag: alarm/sayac anonsu calarken gece kisma yok
static bool gCanliAcik = true;                 // Preferences "canli": yuz gecisleri + sicaklik tepkisi
static volatile uint32_t gAmpSonBitisMs = 0;
static uint32_t gUyanKirpMs = 0;
static uint8_t gYumusakGecis = 0;              // 0 yok, 1 happy->idle, 2 sad->idle
static uint32_t gYumusakBasMs = 0;
static uint32_t gSicaklikSonMs = 0;
static AlkisDet gAlkis;
static bool gAlkisAktif = false;
static int32_t gAlkisBuf[256];
static volatile bool gOtoDinle = false;        // su an butonsuz dinleniyor
static bool gOtoHazirlik = false;              // yalniz UI: nota ve gurultu olcumu bitene kadar normal yuz
static volatile bool gOtoIstek = false;        // ag gorevi: bu /ask butonsuz kayittan (X-Oto)

// Hareket (ivme olcer) ve ritueller: yalniz UI gorevi kullanir
static Hareket gHar;
static bool gHareketAcik = true;               // Preferences "hareket"
static bool gEgikAktif = false;                // egik bakis suruyor (applyIdleMood konumu ellemez)
static uint32_t gUykuBasMs = 0;                // SLEEPY'ye girilen an (ozledim icin)
static int32_t gSozGun = 0;                    // Preferences "soz_gun" (YYYYMMDD)
static volatile float gMikSeviye = 0.0f;       // dinlerken ses seviyesi 0..1 (ag gorevi yazar)

static QueueHandle_t qCmd = NULL;
static QueueHandle_t qEvt = NULL;
static QueueHandle_t qHmm = NULL;             // UI -> hmmTask, tek istek
static QueueHandle_t qEylem = NULL;           // ag -> UI, doluysa birak (bekleme yok)
static QueueHandle_t qUzak = NULL;            // ag -> UI, uygulama komut satirlari
static SemaphoreHandle_t xTextMutex = NULL;
static SemaphoreHandle_t xFuzzyMutex = NULL;
static SemaphoreHandle_t xAmpMutex = NULL;    // klip boyunca; ic ice alinmaz
static TaskHandle_t gUiTask = NULL;
static TaskHandle_t gNetTask = NULL;
static TaskHandle_t gHmmTask = NULL;
static TaskHandle_t gGirdiTask = NULL;

// --------------------------- PAYLASILAN DURUM -------------------------------
static char gSharedEkran[160] = "";

static char gSsid[64] = "";
static char gPass[64] = "";
static char gKopruIp[32] = "";
static uint16_t gKopruPort = 5000;
static int gSes = 50;
static volatile bool gHmmAcik = true;         // Preferences "hmm", /hmm ac|kapa
static bool gKonusmaYazi = false;             // Preferences "yazi": ac = eski metin
static int gUykuSn = 60;
static int gMicShift = 14;              // /mik: azami kazanc (kayit otomatik seviyelendirilir)
static volatile bool gWifiBgOnly = true;
static wifi_power_t gTxPower = WIFI_POWER_13dBm;
static bool gWifiBasladi = false;                 // wifiBegin bir kez gercekten calisti

static volatile bool gForceOffline = false;
static volatile bool gWifiReconfig = false;
static volatile bool gBridgeOk = false;
static uint8_t gNabizHata = 0;             // art arda kacan nabiz; 3 olunca kopru yok
static volatile bool gNabizKimlikHata = false;
static char gRobotAnahtari[65] = "";      // xTextMutex; yalniz yerel seri kurulum
static char gNabizBaglami[17] = "";       // ag gorevi
static AlarmYuvasi gAlarm = {};           // ag gorevi
static char gAlarmDenendi[17] = "";
static char gAlarmCaldi[17] = "";
static char gAlarmMetin[METIN_BAYT] = "";  // xTextMutex: ag gorevi yazar, UI zil bitince soyletir
static char gAlarmSaat[6] = "";            // xTextMutex
static uint32_t gBirakildiMs = 0;
static uint32_t gIlkYanitMs = 0;           // ag gorevi; buton birakma -> ilk cevap PCM'i
static bool gUygulamaAktif = true;         // kopru: telefon yakinda baglandi / bekleyen is var (yalniz ag gorevi)
static volatile bool gBridgeOpenai = false;
static volatile bool gBootNetDone = false;
#if SOC_USB_SERIAL_JTAG_SUPPORTED
static portMUX_TYPE gUsbRxMux = portMUX_INITIALIZER_UNLOCKED;
static uint32_t gUsbRxBootDrain = 0;
static uint32_t gUsbRxKurtar = 0;
#endif
static volatile bool gPttHeld = false;
static volatile uint32_t gActiveReqId = 0;

// Butonlar ve dokunma. Ekran cizimi UI dongusunu ~45 ms tutar; ornekleme oradayken 80 ms'den kisa basislar
// kaciyor, cift tik cogu zaman sayilmiyordu. Ornekleyici kesinlesen degisimleri sayar, UI sirayla isler.
struct Girdi {
  uint8_t pin;
  volatile bool kararli;         // yalniz ornekleyici: son kesin seviye (true = HIGH)
  uint8_t say;                   // yalniz ornekleyici: art arda farkli ornek
  volatile uint32_t degisim;     // ornekleyici artirir
  uint32_t islenen;              // yalniz UI
};
static Girdi gDokunma = { PIN_TOUCH, false, 0, 0, 0 };
static Girdi gButon1 = { PIN_BTN_PTT, true, 0, 0, 0 };
static Girdi gButon2 = { PIN_BTN_MOD, true, 0, 0, 0 };
static uint8_t gGirdiElek = GIRDI_ELEK;

// DEMO DUZELTMESI (cihazda denenmedi): cevabi hazir istek; dolgu (hmm) bunu gorunce bir dilimde susar.
static volatile uint32_t gCevapHazirId = 0;
static volatile int gOfflineIdx = 0;

static volatile PitircikState gState = ST_IDLE;
static volatile uint32_t gNabizIste = 0;       // UI durum degisince erken nabiz ister (0 = yok)
static constexpr char YAZILIM_SURUMU[] = "2.5.2";
static portMUX_TYPE gOlcumMux = portMUX_INITIALIZER_UNLOCKED;
static volatile uint32_t gOyunDokun = 0, gOyunHareket = 0;
static volatile float gLastM = 50.0f, gLastE = 50.0f, gLastS = 0.0f, gLastH = 0.0f, gLastI = 0.0f;

// Saat: /ping zaman (UTC epoch) + utc_fark_sn. Yerel = epoch + fark.
static volatile bool gSaatKuruldu = false;
static volatile int32_t gUtcFarkSn = 0;
static bool gSaatLog = false;

// UI sayac tablosu. Yalniz uiTask yazar. Ag gorevi yalniz baslik tamponunu okur.
struct SayacKaydi {
  uint8_t tur;             // 0 = bos, EYLEM_ZAMAN / HATIR / POMO
  uint8_t faz;             // pomo: 0 calisma, 1 mola
  int16_t turNo;           // 1..turSayisi
  int16_t turSayisi;
  int32_t calismaSn;
  int32_t molaSn;
  uint32_t basMs;          // zamanlayicinin ya da su anki Pomodoro fazinin baslangici
  uint32_t bitisMs;
  bool bekliyor;           // sure doldu, bosta iken anons
  char metin[METIN_BAYT];
  char metinMola[METIN_BAYT];
  char metinCalisma[METIN_BAYT];
  char metinBitti[METIN_BAYT];
};
static SayacKaydi gSayac[SAYAC_MAX];
static SayacEkranModu gSayacEkranModu = SAYAC_EKRAN_GIZLI;
static uint32_t gSayacEkranBitisMs = 0;

// X-Zamanlayici. UI en fazla saniyede bir (ve tablo degisince) yazar.
static char gZamanHdr[128] = "";
static portMUX_TYPE gZamanMux = portMUX_INITIALIZER_UNLOCKED;

// Bu reqId THINKING'deyken hmm kuyruga yazilmaz (anons ve selam).
static uint32_t gSessizReq = 0;
static uint32_t gAnonsReq = 0;
static uint32_t gSelamReq = 0;
static char gAnonsMetin[METIN_BAYT] = "";

// Konusma hafizasi: 8 kucuk harf hex. UI (/unut) yazar, ag gorevi baslikta okur.
static char gOturum[9] = "00000000";
static portMUX_TYPE gOturumMux = portMUX_INITIALIZER_UNLOCKED;
static volatile float gMpuTempC = NAN;
static volatile float gTempOverrideC = NAN;
static volatile uint16_t gFiredMask = 0;
static float currentTempC();

static int16_t *gRecBuf = NULL;
static float *gRecRaw = NULL;             // kirpmadan ham kayit; NULL ise eski yol
static int16_t *gPlayBuf = NULL;

static bool gOledOk = false, gMpuOk = false, gMicOk = false, gAmpOk = false;

Preferences prefs;
I2SClass micI2S;
I2SClass ampI2S;

// --------------------------- EKRAN ve ROBOEYES ------------------------------
Adafruit_SSD1306 display(SCREEN_W, SCREEN_H, &Wire, -1);
RoboEyes<Adafruit_SSD1306> roboEyes(display);

// --------------------------- BULANIK MANTIK (eFLL) --------------------------
static Fuzzy *gFuzzy = NULL;

static const char *stateName(PitircikState s) {
  switch (s) {
    case ST_IDLE:      return "IDLE";
    case ST_LISTENING: return "LISTENING";
    case ST_THINKING:  return "THINKING";
    case ST_TALKING:   return "TALKING";
    case ST_HAPPY:     return "HAPPY";
    case ST_SAD:       return "SAD";
    case ST_SURPRISED: return "SURPRISED";
    case ST_DIZZY:     return "DIZZY";
    case ST_SLEEPY:    return "SLEEPY";
    default:           return "?";
  }
}

// Bu islevler tip tanimlarindan sonra durmali: Arduino butun bildirimleri dosyadaki ilk islevin onune ekler.
static void girdiOrnekle(Girdi &g) {
  if ((digitalRead(g.pin) == HIGH) == g.kararli) { g.say = 0; return; }
  if (++g.say < gGirdiElek) return;
  g.say = 0;
  g.kararli = !g.kararli;
  g.degisim = g.degisim + 1;
}

static void girdileriOrnekle() {
  girdiOrnekle(gDokunma);
  girdiOrnekle(gButon1);
  girdiOrnekle(gButon2);
}

static void girdiTask(void *pv) {
  (void)pv;
  for (;;) {
    girdileriOrnekle();
    vTaskDelay(pdMS_TO_TICKS(GIRDI_ARALIK_MS));
  }
}

// UI: siradaki kesin degisimi uygular. true: seviye degisti. Dongu basina en fazla bir degisim.
static bool girdiDegisti(Girdi &g, bool &seviye) {
  if (g.islenen == g.degisim) return false;
  g.islenen++;
  seviye = !seviye;
  return true;
}

// Acilis animasyonu surerken (UI dongusu yokken) basilip birakilanlar sonradan islenmesin.
// Dongu baslarken hala basili olan tus tek degisim olarak kalir: basili tutan yine dinlenir.
static void girdiBasla(Girdi &g, bool seviye) {
  uint32_t degisim;
  bool kararli;
  do {                               // ornekleyici araya girerse ikisi farkli andan okunur, tus ters calisir
    degisim = g.degisim;
    kararli = g.kararli;
  } while (degisim != g.degisim);
  g.islenen = degisim - (kararli != seviye ? 1u : 0u);
}

static void initFuzzy() {
  gFuzzy = new Fuzzy();

  FuzzyInput *inS = new FuzzyInput(1);
  FuzzySet *sAz   = new FuzzySet(0, 0, 1, 3);
  FuzzySet *sOrta = new FuzzySet(1, 3.5, 3.5, 6);
  FuzzySet *sCok  = new FuzzySet(4, 7, 10, 10);
  inS->addFuzzySet(sAz);
  inS->addFuzzySet(sOrta);
  inS->addFuzzySet(sCok);
  gFuzzy->addFuzzyInput(inS);

  FuzzyInput *inH = new FuzzyInput(2);
  FuzzySet *hSakin = new FuzzySet(0, 0, 0.2, 0.5);
  FuzzySet *hHafif = new FuzzySet(0.3, 0.7, 0.7, 1.1);
  FuzzySet *hSert  = new FuzzySet(0.9, 1.3, 2, 2);
  inH->addFuzzySet(hSakin);
  inH->addFuzzySet(hHafif);
  inH->addFuzzySet(hSert);
  gFuzzy->addFuzzyInput(inH);

  FuzzyInput *inI = new FuzzyInput(3);
  FuzzySet *iYeni  = new FuzzySet(0, 0, 10, 30);
  FuzzySet *iBiraz = new FuzzySet(15, 40, 40, 70);
  FuzzySet *iUzun  = new FuzzySet(50, 80, 120, 120);
  inI->addFuzzySet(iYeni);
  inI->addFuzzySet(iBiraz);
  inI->addFuzzySet(iUzun);
  gFuzzy->addFuzzyInput(inI);

  FuzzyOutput *outM = new FuzzyOutput(1);
  FuzzySet *mUzgun  = new FuzzySet(0, 0, 20, 40);
  FuzzySet *mNormal = new FuzzySet(30, 50, 50, 70);
  FuzzySet *mMutlu  = new FuzzySet(60, 80, 100, 100);
  outM->addFuzzySet(mUzgun);
  outM->addFuzzySet(mNormal);
  outM->addFuzzySet(mMutlu);
  gFuzzy->addFuzzyOutput(outM);

  FuzzyOutput *outE = new FuzzyOutput(2);
  FuzzySet *eYorgun = new FuzzySet(0, 0, 20, 40);
  FuzzySet *eOrta   = new FuzzySet(30, 50, 50, 70);
  FuzzySet *eCanli  = new FuzzySet(60, 80, 100, 100);
  outE->addFuzzySet(eYorgun);
  outE->addFuzzySet(eOrta);
  outE->addFuzzySet(eCanli);
  gFuzzy->addFuzzyOutput(outE);

  // R1: S = COK -> M = MUTLU
  FuzzyRuleAntecedent *ifR1 = new FuzzyRuleAntecedent();
  ifR1->joinSingle(sCok);
  FuzzyRuleConsequent *thenR1 = new FuzzyRuleConsequent();
  thenR1->addOutput(mMutlu);
  gFuzzy->addFuzzyRule(new FuzzyRule(1, ifR1, thenR1));

  // R2: S = ORTA VE I = YENI -> M = MUTLU
  FuzzyRuleAntecedent *ifR2 = new FuzzyRuleAntecedent();
  ifR2->joinWithAND(sOrta, iYeni);
  FuzzyRuleConsequent *thenR2 = new FuzzyRuleConsequent();
  thenR2->addOutput(mMutlu);
  gFuzzy->addFuzzyRule(new FuzzyRule(2, ifR2, thenR2));

  // R3: S = ORTA VE (I = BIRAZ VEYA I = UZUN) -> M = NORMAL
  FuzzyRuleAntecedent *ifR3Or = new FuzzyRuleAntecedent();
  ifR3Or->joinWithOR(iBiraz, iUzun);
  FuzzyRuleAntecedent *ifR3 = new FuzzyRuleAntecedent();
  ifR3->joinWithAND(sOrta, ifR3Or);
  FuzzyRuleConsequent *thenR3 = new FuzzyRuleConsequent();
  thenR3->addOutput(mNormal);
  gFuzzy->addFuzzyRule(new FuzzyRule(3, ifR3, thenR3));

  // R4: S = AZ VE (I = YENI VEYA I = BIRAZ) -> M = NORMAL
  FuzzyRuleAntecedent *ifR4Or = new FuzzyRuleAntecedent();
  ifR4Or->joinWithOR(iYeni, iBiraz);
  FuzzyRuleAntecedent *ifR4 = new FuzzyRuleAntecedent();
  ifR4->joinWithAND(sAz, ifR4Or);
  FuzzyRuleConsequent *thenR4 = new FuzzyRuleConsequent();
  thenR4->addOutput(mNormal);
  gFuzzy->addFuzzyRule(new FuzzyRule(4, ifR4, thenR4));

  // R5: S = AZ VE I = UZUN -> M = UZGUN
  FuzzyRuleAntecedent *ifR5 = new FuzzyRuleAntecedent();
  ifR5->joinWithAND(sAz, iUzun);
  FuzzyRuleConsequent *thenR5 = new FuzzyRuleConsequent();
  thenR5->addOutput(mUzgun);
  gFuzzy->addFuzzyRule(new FuzzyRule(5, ifR5, thenR5));

  // R6: H = SERT -> M = UZGUN
  FuzzyRuleAntecedent *ifR6 = new FuzzyRuleAntecedent();
  ifR6->joinSingle(hSert);
  FuzzyRuleConsequent *thenR6 = new FuzzyRuleConsequent();
  thenR6->addOutput(mUzgun);
  gFuzzy->addFuzzyRule(new FuzzyRule(6, ifR6, thenR6));

  // R7: I = YENI -> E = CANLI
  FuzzyRuleAntecedent *ifR7 = new FuzzyRuleAntecedent();
  ifR7->joinSingle(iYeni);
  FuzzyRuleConsequent *thenR7 = new FuzzyRuleConsequent();
  thenR7->addOutput(eCanli);
  gFuzzy->addFuzzyRule(new FuzzyRule(7, ifR7, thenR7));

  // R8: I = BIRAZ -> E = ORTA
  FuzzyRuleAntecedent *ifR8 = new FuzzyRuleAntecedent();
  ifR8->joinSingle(iBiraz);
  FuzzyRuleConsequent *thenR8 = new FuzzyRuleConsequent();
  thenR8->addOutput(eOrta);
  gFuzzy->addFuzzyRule(new FuzzyRule(8, ifR8, thenR8));

  // R9: I = UZUN -> E = YORGUN
  FuzzyRuleAntecedent *ifR9 = new FuzzyRuleAntecedent();
  ifR9->joinSingle(iUzun);
  FuzzyRuleConsequent *thenR9 = new FuzzyRuleConsequent();
  thenR9->addOutput(eYorgun);
  gFuzzy->addFuzzyRule(new FuzzyRule(9, ifR9, thenR9));

  // R10: S = COK -> E = CANLI
  FuzzyRuleAntecedent *ifR10 = new FuzzyRuleAntecedent();
  ifR10->joinSingle(sCok);
  FuzzyRuleConsequent *thenR10 = new FuzzyRuleConsequent();
  thenR10->addOutput(eCanli);
  gFuzzy->addFuzzyRule(new FuzzyRule(10, ifR10, thenR10));

  // R11: H = HAFIF -> E = CANLI
  FuzzyRuleAntecedent *ifR11 = new FuzzyRuleAntecedent();
  ifR11->joinSingle(hHafif);
  FuzzyRuleConsequent *thenR11 = new FuzzyRuleConsequent();
  thenR11->addOutput(eCanli);
  gFuzzy->addFuzzyRule(new FuzzyRule(11, ifR11, thenR11));

  // R12: H = SERT -> E = YORGUN
  FuzzyRuleAntecedent *ifR12 = new FuzzyRuleAntecedent();
  ifR12->joinSingle(hSert);
  FuzzyRuleConsequent *thenR12 = new FuzzyRuleConsequent();
  thenR12->addOutput(eYorgun);
  gFuzzy->addFuzzyRule(new FuzzyRule(12, ifR12, thenR12));
}

static void evalFuzzy(float sVal, float hVal, float iVal, float *outM, float *outE, uint16_t *firedMask) {
  if (sVal < 0.0f) sVal = 0.0f;
  if (sVal > 10.0f) sVal = 10.0f;
  if (hVal < 0.0f) hVal = 0.0f;
  if (hVal > 2.0f) hVal = 2.0f;
  if (iVal < 0.0f) iVal = 0.0f;
  if (iVal > 120.0f) iVal = 120.0f;

  xSemaphoreTake(xFuzzyMutex, portMAX_DELAY);
  gFuzzy->setInput(1, sVal);
  gFuzzy->setInput(2, hVal);
  gFuzzy->setInput(3, iVal);
  gFuzzy->fuzzify();
  *outM = gFuzzy->defuzzify(1);
  *outE = gFuzzy->defuzzify(2);
  uint16_t mask = 0;
  for (int r = 1; r <= 12; r++) {
    if (gFuzzy->isFiredRule(r)) mask |= (uint16_t)(1u << r);
  }
  xSemaphoreGive(xFuzzyMutex);
  *firedMask = mask;
}

static void formatFiredRules(uint16_t mask, char *buf, size_t bufLen) {
  buf[0] = '\0';
  size_t pos = 0;
  for (int r = 1; r <= 12; r++) {
    if (mask & (1u << r)) {
      int n = snprintf(buf + pos, bufLen - pos, "%sR%d", (pos > 0 ? " " : ""), r);
      if (n > 0 && pos + (size_t)n < bufLen) pos += (size_t)n;
    }
  }
  if (pos == 0) strncpy(buf, "-", bufLen - 1);
  buf[bufLen - 1] = '\0';
}

// --------------------------- METIN YARDIMCILARI -----------------------------
static void turkishToAscii(const char *src, char *dst, size_t dstSize) {
  size_t i = 0, o = 0;
  while (src[i] != '\0' && o + 1 < dstSize) {
    uint8_t c = (uint8_t)src[i];
    if (c < 0x80) {
      dst[o++] = (char)c;
      i++;
    } else if (c == 0xC3 && src[i + 1] != '\0') {
      uint8_t c2 = (uint8_t)src[i + 1];
      char rep = '?';
      if (c2 == 0x87) rep = 'C';
      else if (c2 == 0xA7) rep = 'c';
      else if (c2 == 0x96) rep = 'O';
      else if (c2 == 0xB6) rep = 'o';
      else if (c2 == 0x9C) rep = 'U';
      else if (c2 == 0xBC) rep = 'u';
      dst[o++] = rep;
      i += 2;
    } else if (c == 0xC4 && src[i + 1] != '\0') {
      uint8_t c2 = (uint8_t)src[i + 1];
      char rep = '?';
      if (c2 == 0x9E) rep = 'G';
      else if (c2 == 0x9F) rep = 'g';
      else if (c2 == 0xB0) rep = 'I';
      else if (c2 == 0xB1) rep = 'i';
      dst[o++] = rep;
      i += 2;
    } else if (c == 0xC5 && src[i + 1] != '\0') {
      uint8_t c2 = (uint8_t)src[i + 1];
      char rep = '?';
      if (c2 == 0x9E) rep = 'S';
      else if (c2 == 0x9F) rep = 's';
      dst[o++] = rep;
      i += 2;
    } else {
      if ((c & 0xE0) == 0xC0 && src[i + 1]) i += 2;
      else if ((c & 0xF0) == 0xE0 && src[i + 1] && src[i + 2]) i += 3;
      else i++;
    }
  }
  dst[o] = '\0';
}

// 4 satir x 21 karakter kelime kaydirma
static void drawTalkScreen(const char *asciiText) {
  if (!gOledOk) return;
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);

  char lines[4][22];
  for (int l = 0; l < 4; l++) lines[l][0] = '\0';

  int lineIdx = 0;
  int col = 0;
  const char *p = asciiText;
  while (*p && lineIdx < 4) {
    if (*p == '\r') { p++; continue; }
    if (*p == '\n') {
      lines[lineIdx][col] = '\0';
      lineIdx++;
      col = 0;
      p++;
      continue;
    }
    while (*p == ' ' && col == 0) p++;
    if (!*p || *p == '\n') continue;

    int wlen = 0;
    while (p[wlen] && p[wlen] != ' ' && p[wlen] != '\n' && p[wlen] != '\r') wlen++;
    if (wlen > 21) wlen = 21;

    int needSpace = (col > 0) ? 1 : 0;
    if (col + needSpace + wlen > 21) {
      lines[lineIdx][col] = '\0';
      lineIdx++;
      col = 0;
      needSpace = 0;
      if (lineIdx >= 4) break;
    }
    if (needSpace) lines[lineIdx][col++] = ' ';
    for (int k = 0; k < wlen && col < 21; k++) {
      lines[lineIdx][col++] = p[k];
    }
    lines[lineIdx][col] = '\0';
    p += wlen;
    while (*p == ' ') p++;
  }

  for (int l = 0; l < 4; l++) {
    display.setCursor(2, 10 + l * 13);
    display.print(lines[l]);
  }
  display.display();
}

// Sayac satiri en fazla 21 karakter. Bos string = aktif sayac yok.
static void sayacModSatiri(char *dst, size_t n);

static void drawModScreen(float valM, float valE, float valS, float valH, float valI, uint16_t mask) {
  if (!gOledOk) return;
  char rulesBuf[32];
  formatFiredRules(mask, rulesBuf, sizeof(rulesBuf));
  // Satira 21 karakter sigar. Yedi ve daha cok kural etkinse "R" harfleri atilir: en fazla 9 kural
  // birlikte calisabilir, "1 2 3 6 7 8 10 11 12" 20 karakterdir.
  char rLine[32];
  size_t o = 0;
  const bool kisa = strlen(rulesBuf) > 21;
  for (const char *p = rulesBuf; *p; p++) if (!kisa || *p != 'R') rLine[o++] = *p;
  rLine[o] = '\0';

  char sayacLine[22];
  sayacModSatiri(sayacLine, sizeof(sayacLine));
  bool sayacVar = sayacLine[0] != '\0';

  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  if (!sayacVar) {
    display.setCursor(0, 4);
    display.printf("M:%d  E:%d", (int)lroundf(valM), (int)lroundf(valE));
    display.setCursor(0, 18);
    display.printf("S:%d H:%.1f I:%d", (int)lroundf(valS), valH, (int)lroundf(valI));
    display.setCursor(0, 34);
    display.print("Kurallar:");
    display.setCursor(0, 46);
    display.print(rLine);
    float tc = currentTempC();
    if (!isnan(tc)) {
      display.setCursor(0, 56);
      display.printf("Sicaklik: %d C", (int)lroundf(tc));
    }
    display.display();
    return;
  }

  // Aktif sayac varken 6. satir sigsin diye aralik sikisir. Icerik ayni.
  display.setCursor(0, 0);
  display.printf("M:%d  E:%d", (int)lroundf(valM), (int)lroundf(valE));
  display.setCursor(0, 10);
  display.printf("S:%d H:%.1f I:%d", (int)lroundf(valS), valH, (int)lroundf(valI));
  display.setCursor(0, 20);
  display.print("Kurallar:");
  display.setCursor(0, 30);
  display.print(rLine);
  float tc = currentTempC();
  if (!isnan(tc)) {
    display.setCursor(0, 42);
    display.printf("Sicaklik: %d C", (int)lroundf(tc));
  }
  display.setCursor(0, 54);
  display.print(sayacLine);
  display.display();
}

// --------------------------- MPU6050 HAM WIRE -------------------------------
static bool initMpuRaw() {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x6B);
  Wire.write(0x00);
  if (Wire.endTransmission() != 0) return false;
  delay(20);
  return true;
}

static bool readMpuAccelG(float *axG, float *ayG, float *azG) {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x3B);
  if (Wire.endTransmission(false) != 0) return false;
  if (Wire.requestFrom((uint8_t)MPU_ADDR, (uint8_t)8) != 8) return false;

  uint8_t b[8];
  for (int i = 0; i < 8; i++) b[i] = Wire.read();

  int16_t rx = (int16_t)((b[0] << 8) | b[1]);
  int16_t ry = (int16_t)((b[2] << 8) | b[3]);
  int16_t rz = (int16_t)((b[4] << 8) | b[5]);
  *axG = (float)rx / 16384.0f;
  *ayG = (float)ry / 16384.0f;
  *azG = (float)rz / 16384.0f;
  int16_t rt = (int16_t)((b[6] << 8) | b[7]);
  gMpuTempC = (float)rt / 340.0f + 36.53f;
  return true;
}

// MPU6050 kendi cipinin sicakligini olcer; kart isindikca oda sicakligindan birkac derece yuksek okur.
// /sicaklik ofset <C> ile bir kez kalibre edilir (Preferences "sic_ofset").
static float gSicOfset = 0.0f;

static float currentTempC() {
  float o = gTempOverrideC;
  if (!isnan(o)) return o;
  float s = gMpuTempC;
  return isnan(s) ? s : s + gSicOfset;
}

// --------------------------- ROBOEYES YARDIMCILARI --------------------------
// THINKING bakis/daralma/ter yalniz UI tik'inde. Cikista applyFaceForState
// merak, ter, yukseklik ve konumu sifirlar; bu bayraklar da birakilir.
static bool gThinkDirty = false;
static uint8_t gThinkStep = 0xFF;
static bool gThinkNarrow = false;
static bool gThinkSweat = false;

// Pomodoro durumu: -1 yok, 0 calisma, 1 mola (gSayac yalniz UI gorevinde)
static int pomodoroFaz() {
  for (int i = 0; i < SAYAC_MAX; i++) {
    if (gSayac[i].tur == EYLEM_POMO) return gSayac[i].faz ? 1 : 0;
  }
  return -1;
}

static void applyIdleMood(float valM, float valE) {
  roboEyes.setWidth(36, 36);
  roboEyes.setHeight(36, 36);
  roboEyes.setBorderradius(8, 8);
  roboEyes.setSpacebetween(10);
  roboEyes.setHFlicker(OFF, 0);
  roboEyes.setCuriosity(OFF);
  roboEyes.setSweat(OFF);
  roboEyes.setAutoblinker(ON, 3, 2);

  int pomo = pomodoroFaz();
  if (pomo == 0) {                                 // calisma: sakin, odakli
    roboEyes.setMood(DEFAULT);
    roboEyes.setHeight(26, 26);
    roboEyes.setAutoblinker(ON, 5, 2);
    roboEyes.setIdleMode(OFF);
    if (!gEgikAktif) roboEyes.setPosition(DEFAULT);
    return;
  }
  if (pomo == 1) {                                 // mola: rahat, mutlu
    roboEyes.setMood(HAPPY);
    if (!gEgikAktif) {
      roboEyes.setPosition(DEFAULT);
      roboEyes.setIdleMode(ON, 3, 2);
    }
    return;
  }

  if (gEgikAktif) {                                // egik bakis konumu ellenmez
    roboEyes.setMood(valM > 65.0f ? HAPPY : (valM < 35.0f || valE < 35.0f) ? TIRED : DEFAULT);
    roboEyes.setIdleMode(OFF);
    return;
  }

  if (valM > 65.0f) {
    roboEyes.setMood(HAPPY);
    roboEyes.setPosition(DEFAULT);
  } else if (valM < 35.0f) {
    roboEyes.setMood(TIRED);
    roboEyes.setPosition(S);
  } else if (valE < 35.0f) {
    roboEyes.setMood(TIRED);
    roboEyes.setPosition(DEFAULT);
  } else {
    roboEyes.setMood(DEFAULT);
    roboEyes.setPosition(DEFAULT);
  }

  if (valE >= 60.0f) {
    roboEyes.setIdleMode(ON, 2, 2);
  } else {
    roboEyes.setIdleMode(OFF);
  }
}

static void applyFaceForState(PitircikState st, float valM, float valE) {
  roboEyes.setWidth(36, 36);
  roboEyes.setHeight(36, 36);
  roboEyes.setBorderradius(8, 8);
  roboEyes.setSpacebetween(10);
  roboEyes.setHFlicker(OFF, 0);
  roboEyes.setCuriosity(OFF);
  roboEyes.setSweat(OFF);
  roboEyes.setIdleMode(OFF);
  roboEyes.setPosition(DEFAULT);

  switch (st) {
    case ST_IDLE:
      applyIdleMood(valM, valE);
      break;
    case ST_LISTENING:
      roboEyes.setMood(DEFAULT);
      if (gOtoHazirlik) break;
      roboEyes.setWidth(42, 42);
      roboEyes.setHeight(50, 50);
      roboEyes.setBorderradius(16, 16);
      roboEyes.setSpacebetween(8);
      roboEyes.setPosition(N);
      roboEyes.setAutoblinker(OFF);
      roboEyes.open(1, 1);
      break;
    case ST_THINKING:
      roboEyes.setMood(DEFAULT);
      roboEyes.setCuriosity(ON);
      roboEyes.setPosition(NE);
      roboEyes.setAutoblinker(ON, 2, 1);
      gThinkDirty = true;             // katman bitince yuz yeniden kurulursa tik tazeler
      break;
    case ST_TALKING:
      roboEyes.setAutoblinker(OFF);
      break;
    case ST_HAPPY:
      roboEyes.setMood(HAPPY);
      roboEyes.setAutoblinker(ON, 3, 2);
      break;
    case ST_SAD:
      roboEyes.setMood(TIRED);
      roboEyes.setPosition(S);
      roboEyes.setAutoblinker(ON, 4, 2);
      break;
    case ST_SURPRISED:
      roboEyes.setMood(DEFAULT);
      roboEyes.setWidth(42, 42);
      roboEyes.setHeight(48, 48);
      roboEyes.setSweat(ON);
      roboEyes.setAutoblinker(OFF);
      roboEyes.open(1, 1);
      break;
    case ST_DIZZY:
      roboEyes.setMood(DEFAULT);
      roboEyes.setWidth(38, 34);
      roboEyes.setHeight(46, 22);
      roboEyes.setHFlicker(ON, 3);
      roboEyes.setAutoblinker(OFF);
      roboEyes.anim_confused();
      break;
    case ST_SLEEPY:
      roboEyes.setMood(TIRED);
      roboEyes.setHeight(10, 10);
      roboEyes.setPosition(S);
      roboEyes.setAutoblinker(ON, 5, 2);
      break;
  }
}

static void erkenNabizIste() {
  const uint32_t istek = millis() + NABIZ_ERKEN_MS;
  gNabizIste = istek == 0 ? 1 : istek;
}

static void logStateTransition(PitircikState nextSt, float valM, float valE) {
  PitircikState oncekiSt = gState;
  if (nextSt == ST_SLEEPY && gState != ST_SLEEPY) gUykuBasMs = millis();
  gState = nextSt;
  if (nextSt != ST_LISTENING) gOtoHazirlik = false;
  erkenNabizIste();
  Serial.printf("[%7lu ms] Durum -> %s\r\n", (unsigned long)millis(), stateName(nextSt));
  if (gOledOk) {
    applyFaceForState(nextSt, valM, valE);
    if (gCanliAcik) {
      if (oncekiSt == ST_SLEEPY && nextSt != ST_SLEEPY && nextSt != ST_TALKING) {
        roboEyes.eyeLheightCurrent = 2;
        roboEyes.eyeRheightCurrent = 2;
        gUyanKirpMs = millis() + UYAN_KIRP_MS;
        if (gUyanKirpMs == 0) gUyanKirpMs = 1;
      }
      if (nextSt == ST_IDLE) {
        if (oncekiSt == ST_HAPPY && valM <= 65.0f && pomodoroFaz() != 1) {
          gYumusakGecis = 1;
          gYumusakBasMs = millis();
        } else if (oncekiSt == ST_SAD && valM >= 35.0f && valE >= 35.0f) {
          gYumusakGecis = 2;
          gYumusakBasMs = millis();
        }
      } else {
        gYumusakGecis = 0;
      }
    } else {
      gYumusakGecis = 0;
      gUyanKirpMs = 0;
    }
  }
}

// THINKING'den cikinca cagrilir: tik bir sonraki yuzeye sizmasin.
static void thinkingAnimClear() {
  gThinkDirty = false;
  gThinkStep = 0xFF;
  gThinkNarrow = false;
  gThinkSweat = false;
}

// ~25 FPS. Merak acik kalir. Bakis 800 ms: NE, N, NW, N.
// 2.5 sn sonra yukseklik 30, 8 sn sonra ter. setHeight her karede degil
// (kirpip acma ile cakismasin).
static void thinkingFaceTick(uint32_t now, uint32_t entered) {
  uint32_t elapsed = now - entered;
  uint8_t step = (uint8_t)((elapsed / THINK_GAZE_MS) % 4U);
  bool narrow = elapsed >= THINK_NARROW_MS;
  bool sweat = elapsed >= THINK_SWEAT_MS;
  bool repos = gThinkDirty || (step != gThinkStep);

  if (gThinkDirty || narrow != gThinkNarrow) {
    if (narrow) roboEyes.setHeight(30, 30);
    gThinkNarrow = narrow;
    repos = true;
  }
  if (repos) {
    static const uint8_t gaze[4] = { NE, N, NW, N };
    roboEyes.setCuriosity(ON);
    roboEyes.setPosition(gaze[step]);
    gThinkStep = step;
  }
  if (gThinkDirty || sweat != gThinkSweat) {
    roboEyes.setSweat(sweat ? ON : OFF);
    gThinkSweat = sweat;
  }
  gThinkDirty = false;
}

// ============================================================================
//  SES: CALMA (Core 0) - amfi hep acik; bos kalinca amfiye veri yazilmaz
//  xAmpMutex: playMonoRam, playPhrase, sfxPlay, adpcmCal. Her biri tum klip
//  ve kendi flush'i boyunca tutar. Ic ice alma yok (tone/flush/ampWrite kilit almaz).
// ============================================================================
static void ampLock() {
  if (xAmpMutex) xSemaphoreTake(xAmpMutex, portMAX_DELAY);
}

static void ampUnlock() {
  gAmpSonBitisMs = millis();
  if (xAmpMutex) xSemaphoreGive(xAmpMutex);
}

// true: baska klip kilidi tutmuyor. Alip hemen birakir; ic ice kilit yok.
static bool ampMusait() {
  if (!xAmpMutex) return true;
  if (xSemaphoreTake(xAmpMutex, 0) != pdTRUE) return false;
  xSemaphoreGive(xAmpMutex);
  return true;
}

// Dolgu (hmm) bitene kadar bekler, sonra birakir. Cagiran sonra kendi klibini kilitler.
static bool ampSirasiGeldi(uint32_t reqId) {
  gCevapHazirId = reqId;              // DEMO DUZELTMESI: calan hmm sonuna kadar beklenmesin
  ampLock();
  ampUnlock();
  return reqId == gActiveReqId;
}

static void ampWriteStereo(const int16_t *st, size_t frames) {
  if (!gAmpOk) return;
  ampI2S.write((const uint8_t *)st, frames * 4);
}

// Gece 23-07 arasi ses yariya iner; alarm ve sayac anonslari (gGeceMuaf) tam seste kalir.
static inline int etkinSes() {
  int v = gSes;
  if (gGeceKis && !gGeceMuaf) v = v / 2;
  return v;
}

static void flushAmpSilence(int ms) {
  if (!gAmpOk) return;
  static int16_t z[512];            // 256 cerceve stereo
  memset(z, 0, sizeof(z));
  int frames = ms * (AUDIO_RATE / 1000);
  while (frames > 0) {
    int n = frames > 256 ? 256 : frames;
    ampWriteStereo(z, n);
    frames -= n;
  }
}

static inline int16_t applyVol(int32_t s) {
  s = s * etkinSes() / 100;
  if (s > 32767) s = 32767;
  if (s < -32768) s = -32768;
  return (int16_t)s;
}

// Dudak: oynatici yazar, UI okur. 32 bit volatile, kilit yok.
// seq en son yazilir; UI due'u gecmis en buyuk seq'i alir.
static volatile uint32_t gLipDue[LIP_RING];
static volatile uint32_t gLipLvl[LIP_RING];   // 0..1000 = 0..1
static volatile uint32_t gLipSeq[LIP_RING];
static uint32_t gLipPub = 0;

static void lipPublish(float level, uint32_t delayMs) {
  if (level < 0.0f) level = 0.0f;
  if (level > 1.0f) level = 1.0f;
  uint32_t milli = (uint32_t)(level * 1000.0f + 0.5f);
  if (milli > 1000u) milli = 1000u;
  uint32_t seq = gLipPub + 1u;
  uint32_t i = (seq - 1u) % (uint32_t)LIP_RING;
  gLipLvl[i] = milli;
  gLipDue[i] = millis() + delayMs;
  gLipSeq[i] = seq;
  gLipPub = seq;
}

// Kaynak orneklerden (ses seviyesi ONCESI). dB = 20*log10(rms/32768),
// seviye = clamp((dB+40)/30, 0, 1).
static void lipPublishRms(int64_t sq, size_t n) {
  float level = 0.0f;
  if (n > 0 && sq > 0) {
    float rms = sqrtf((float)((double)sq / (double)n));
    if (rms >= 1.0f) {
      float db = 20.0f * log10f(rms / 32768.0f);
      level = (db + 40.0f) / 30.0f;
      if (level < 0.0f) level = 0.0f;
      if (level > 1.0f) level = 1.0f;
    }
  }
  lipPublish(level, LIP_GECIKME_MS);
}

static float lipRead(uint32_t now) {
  uint32_t bestSeq = 0;
  uint32_t bestLvl = 0;
  bool any = false;
  for (int i = 0; i < LIP_RING; i++) {
    uint32_t seq = gLipSeq[i];
    if (seq == 0) continue;
    uint32_t due = gLipDue[i];
    uint32_t lvl = gLipLvl[i];
    if ((int32_t)(now - due) < 0) continue;
    if (!any || (int32_t)(seq - bestSeq) > 0) {
      any = true;
      bestSeq = seq;
      bestLvl = lvl;
    }
  }
  if (!any) return 0.0f;
  return (float)bestLvl / 1000.0f;
}

static int16_t flashS16(const uint8_t *p, size_t sampleIndex) {
  size_t o = sampleIndex * 2;
  return (int16_t)((uint16_t)p[o] | ((uint16_t)p[o + 1] << 8));
}

// mono RAM verisi (kopru sesi); ses seviyesi uygulanir.
// reqId her 256 ornekte bir bakilir: gActiveReqId degisirse bir dilim icinde susar.
// sonrakiIniyor true ve sonraki parca calma bitince inmis olursa sona sessizlik yazilmaz:
// sonraki parca DMA bosalmadan araliksiz calar. Donus: sessizlik atlandiysa true.
static bool onIndirBasarili();
static bool playMonoRamAk(const int16_t *pcm, size_t samples, uint32_t reqId, bool sonrakiIniyor) {
  if (!gAmpOk) return false;
  if (reqId != gActiveReqId) return false;
  ampLock();
  if (gBirakildiMs && samples && reqId == gActiveReqId) {
    gIlkYanitMs = millis() - gBirakildiMs;
    gBirakildiMs = 0;
    Serial.printf("[Olcum] Birakma -> ilk cevap PCM: %lu ms\r\n", (unsigned long)gIlkYanitMs);
  }
  int16_t st[512];
  size_t i = 0;
  while (i < samples && reqId == gActiveReqId) {
    size_t n = samples - i;
    if (n > 256) n = 256;
    int64_t sq = 0;
    for (size_t k = 0; k < n; k++) {
      int32_t raw = pcm[i + k];
      sq += (int64_t)raw * (int64_t)raw;
      int16_t v = applyVol(raw);
      st[2 * k] = v;
      st[2 * k + 1] = v;
    }
    ampWriteStereo(st, n);
    lipPublishRms(sq, n);
    i += n;
  }
  bool akis = sonrakiIniyor && reqId == gActiveReqId && onIndirBasarili();
  if (!akis) {
    lipPublish(0.0f, LIP_GECIKME_MS + 16);   // son dilim (16 ms) kapani 0 ezmesin
    if (reqId == gActiveReqId) flushAmpSilence(80);
  }
  ampUnlock();
  return akis;
}

static void playMonoRam(const int16_t *pcm, size_t samples, uint32_t reqId) {
  playMonoRamAk(pcm, samples, reqId, false);
}

// flash'taki hazir cumle (bayt dizisi, little-endian int16)
// pitircik_cumleler.py bunlari /ses 85 yuksekliginde uretir; bu yuzden olcek gSes/85:
// /ses 85'te aynen (onayli ses), daha dusukte kopru sesiyle ayni oranda kisilir.
#define PHRASE_REF_SES 85
static void playPhrase(int idx, uint32_t reqId) {
  if (!gAmpOk || idx < 0 || idx >= PHRASE_COUNT) return;
  if (reqId != gActiveReqId) return;
  const uint8_t *p = PHRASES[idx].data;
  size_t samples = PHRASES[idx].len / 2;
  ampLock();
  int16_t st[512];
  size_t i = 0;
  while (i < samples && reqId == gActiveReqId) {
    size_t n = samples - i;
    if (n > 256) n = 256;
    int64_t sq = 0;
    for (size_t k = 0; k < n; k++) {
      int32_t s = flashS16(p, i + k);
      sq += (int64_t)s * (int64_t)s;
      s = s * etkinSes() / PHRASE_REF_SES;
      if (s > 32767) s = 32767;
      if (s < -32768) s = -32768;
      int16_t v = (int16_t)s;
      st[2 * k] = v;
      st[2 * k + 1] = v;
    }
    ampWriteStereo(st, n);
    lipPublishRms(sq, n);
    i += n;
  }
  lipPublish(0.0f, LIP_GECIKME_MS + 16);   // son dilim (16 ms) kapani 0 ezmesin
  if (reqId == gActiveReqId) flushAmpSilence(80);
  ampUnlock();
}

// ses efekti: f0 -> f1 suprulen sinus parcasi
static void toneSeg(float f0, float f1, int ms, float amp, float &phase) {
  int n = ms * (AUDIO_RATE / 1000);
  int16_t st[512];
  int idx = 0;
  int edge = 80;                    // 5 ms yumusatma
  if (edge * 2 > n) edge = n / 2;
  float a = amp * etkinSes() / 100.0f;
  for (int i = 0; i < n; i++) {
    float t = (float)i / (float)n;
    float f = f0 + (f1 - f0) * t;
    phase += 2.0f * PI * f / (float)AUDIO_RATE;
    if (phase > 2.0f * PI) phase -= 2.0f * PI;
    float env = 1.0f;
    if (i < edge) env = (float)i / (float)edge;
    else if (n - i < edge) env = (float)(n - i) / (float)edge;
    int16_t v = (int16_t)(sinf(phase) * a * env);
    st[idx++] = v;
    st[idx++] = v;
    if (idx >= 512) { ampWriteStereo(st, 256); idx = 0; }
  }
  if (idx > 0) ampWriteStereo(st, idx / 2);
}

static void silenceSeg(int ms) {
  flushAmpSilence(ms);
}

static void sfxPlay(uint8_t id) {
  if (!gAmpOk) return;
  ampLock();
  float ph = 0.0f;
  const float A = 9000.0f;
  int tail = 80;
  switch (id) {
    case SFX_TOUCH:                                  // bi-bip
      toneSeg(880, 880, 40, A, ph); silenceSeg(10); toneSeg(1320, 1320, 40, A, ph);
      break;
    case SFX_DIZZY:                                  // vuuu (inen ton)
      toneSeg(700, 200, 400, A, ph);
      break;
    case SFX_REC_START:                              // tik (30 ms sessizlik, 80 degil)
      toneSeg(1800, 1800, 25, A, ph);
      tail = 30;
      break;
    case SFX_SHORT_BEEP:                             // bip
      toneSeg(1000, 1000, 60, A, ph);
      break;
    case SFX_ERROR:                                  // bip-bip (alcak)
      toneSeg(220, 220, 80, A, ph); silenceSeg(20); toneSeg(220, 220, 80, A, ph);
      break;
    case SFX_BOOT:                                   // acilis melodisi
      toneSeg(523, 523, 90, A, ph); toneSeg(659, 659, 90, A, ph); toneSeg(784, 784, 130, A, ph);
      break;
    case SFX_ALARM:                                  // iki ton, yumusak chime
      toneSeg(659, 659, 80, A * 0.65f, ph);
      silenceSeg(35);
      toneSeg(880, 880, 140, A * 0.65f, ph);
      break;
    case SFX_HOP:                                    // ters cevrilince "boing"
      toneSeg(260, 950, 170, A * 0.8f, ph);
      toneSeg(950, 760, 70, A * 0.6f, ph);
      break;
    case SFX_OZLEDIM:                                // iki tatli yukselen nota
      toneSeg(660, 660, 110, A * 0.6f, ph);
      silenceSeg(30);
      toneSeg(990, 990, 190, A * 0.6f, ph);
      break;
    case SFX_CIVIL:                                  // cok kisik minik civilti
      toneSeg(2600, 3300, 70, A * 0.12f, ph);
      tail = 30;
      break;
    case SFX_KUTLAMA:                                // dort hizli yukselen nota (Do Mi Sol Do)
      toneSeg(1047, 1047, 80, A * 0.6f, ph);
      toneSeg(1319, 1319, 80, A * 0.6f, ph);
      toneSeg(1568, 1568, 80, A * 0.6f, ph);
      toneSeg(2093, 2093, 170, A * 0.6f, ph);
      break;
    case SFX_NOTA:                                   // tek yumusak nota (nefes, gunun sozu)
      toneSeg(784, 784, 160, A * 0.35f, ph);
      break;
    case SFX_DINLE:                                  // sohbet: yukselen iki kisa nota
      toneSeg(988, 988, 55, A * 0.30f, ph);
      silenceSeg(15);
      toneSeg(1319, 1319, 70, A * 0.30f, ph);
      tail = 30;
      break;
  }
  flushAmpSilence(tail);
  ampUnlock();
}

// ADPCM ek sesler: playPhrase ile ayni olcek (gSes/85, kirpma).
// Ayni kategoride ayni klip ust uste gelmez. Log, kilitten ONCE (amfi kilitliyken yazdirma).
static int gKlipSon[KLIP_TUR_ADET];
static volatile uint8_t gTepkiCal = 0;          // UI: tepki dudagi ciz (hmm dolgusu degil)
static volatile uint8_t gTepkiDuygu = DUYGU_NOTR;
static volatile uint8_t gBostaYuz = 0;          // UI: gercekten bosta (kendiliginden replik kesilir)

static void klipSonSifirla() {
  for (int i = 0; i < (int)KLIP_TUR_ADET; i++) gKlipSon[i] = -1;
}

// Listeden rastgele (ayni klip ust uste gelmez). Kilit DISARIDA alinir.
static int ekSesSec(int adet, int *son) {
  int idx = 0;
  if (adet > 1) {
    do {
      idx = (int)(esp_random() % (uint32_t)adet);
    } while (idx == *son);
  }
  *son = idx;
  return idx;
}

// true: bu tur bir liste. yuz: konusma agzi (dolgu sozu THINKING yuzunu bozmasin).
static bool klipBilgi(uint8_t tur, const AdpcmSes **liste, int *adet, DuyguTipi *emo, bool *yuz) {
  *emo = DUYGU_NOTR;
  *yuz = false;
  switch (tur) {
    case KLIP_HMM:       *liste = HMM_SESLER; *adet = HMM_COUNT; return true;
    case KLIP_HMM_UZUN:  *liste = HMMUZUN_SESLER; *adet = HMMUZUN_COUNT; return true;
    case KLIP_HMM_COK:   *liste = HMMCOK_SESLER; *adet = HMMCOK_COUNT; return true;
    case KLIP_KIKIR:     *liste = KIKIR_SESLER; *adet = KIKIR_COUNT; *emo = DUYGU_MUTLU; *yuz = true; return true;
    case KLIP_ESNEME:    *liste = ESNEME_SESLER; *adet = ESNEME_COUNT; *emo = DUYGU_UZGUN; *yuz = true; return true;
    case KLIP_SALLA:     *liste = SALLA_SESLER; *adet = SALLA_COUNT; *emo = DUYGU_SASKIN; *yuz = true; return true;
    case KLIP_TERS:      *liste = TERS_SESLER; *adet = TERS_COUNT; *emo = DUYGU_SASKIN; *yuz = true; return true;
    case KLIP_UYAN:      *liste = UYAN_SESLER; *adet = UYAN_COUNT; *emo = DUYGU_SASKIN; *yuz = true; return true;
    case KLIP_OZLE:      *liste = OZLE_SESLER; *adet = OZLE_COUNT; *emo = DUYGU_MUTLU; *yuz = true; return true;
    case KLIP_SEVGI:     *liste = SEVGI_SESLER; *adet = SEVGI_COUNT; *emo = DUYGU_MUTLU; *yuz = true; return true;
    case KLIP_KUTLA:     *liste = KUTLA_SESLER; *adet = KUTLA_COUNT; *emo = DUYGU_MUTLU; *yuz = true; return true;
    case KLIP_BOSTA:     *liste = BOSTA_SESLER; *adet = BOSTA_COUNT; *emo = DUYGU_NOTR; *yuz = true; return true;
    case KLIP_GECE:      *liste = GECE_SESLER; *adet = GECE_COUNT; *emo = DUYGU_UZGUN; *yuz = true; return true;
    case KLIP_SABAH:     *liste = SABAH_SESLER; *adet = SABAH_COUNT; *emo = DUYGU_MUTLU; *yuz = true; return true;
    case KLIP_POMO:      *liste = POMO_SESLER; *adet = POMO_COUNT; *emo = DUYGU_MUTLU; *yuz = true; return true;
    case KLIP_NEFESBAS:  *liste = NEFESBAS_SESLER; *adet = NEFESBAS_COUNT; *emo = DUYGU_NOTR; *yuz = true; return true;
    case KLIP_NEFESSON:  *liste = NEFESSON_SESLER; *adet = NEFESSON_COUNT; *emo = DUYGU_MUTLU; *yuz = true; return true;
    default: return false;
  }
}

static bool klipDurumUygun(bool dolgu) {
  if (dolgu) return gState == ST_THINKING;
  // Buton 1 basiliysa siradaki tepki klibi baslamaz; yoksa kayit klip bitene kadar beklerdi.
  return !gPttHeld && gState != ST_LISTENING && gState != ST_THINKING && gState != ST_TALKING;
}

// 256 ornek coz, olcekle, stereo yaz. Cagiran amp kilidini tutar. Dudak = playMonoRam RMS.
// reqId degisirse ya da durum uymazsa bir dilim icinde susar.
static void adpcmCal(const AdpcmSes &k, uint32_t reqId, bool dolgu, bool yuz, DuyguTipi emo, bool yalnizBosta) {
  AdpcmCozucu coz;
  adpcmBaslat(coz);
  static int16_t mono[256];
  static int16_t st[512];             // yalniz bu gorev; yigina binmesin
  if (yuz) {
    gTepkiDuygu = (uint8_t)emo;
    gTepkiCal = 1;
  }
  while (reqId == gActiveReqId && klipDurumUygun(dolgu) && !(yalnizBosta && !gBostaYuz)
         && !(dolgu && gCevapHazirId == reqId)) {   // DEMO DUZELTMESI: cevap geldiyse hmm kesilir
    size_t n = adpcmCoz(coz, k, mono, 256);
    if (n == 0) break;
    int64_t sq = 0;
    for (size_t j = 0; j < n; j++) {
      int32_t s = mono[j];
      sq += (int64_t)s * (int64_t)s;
      s = s * etkinSes() / PHRASE_REF_SES;
      if (s > 32767) s = 32767;
      if (s < -32768) s = -32768;
      int16_t v = (int16_t)s;
      st[2 * j] = v;
      st[2 * j + 1] = v;
    }
    ampWriteStereo(st, n);
    lipPublishRms(sq, n);
  }
  if (yuz) gTepkiCal = 0;
  lipPublish(0.0f, LIP_GECIKME_MS + 16);
  if (reqId == gActiveReqId) flushAmpSilence(80);
}

// Dolgu sozu. [Hmm] satiri kilitten once: buyuk log amfi mutex'ini tutmasin.
static void playHmm(uint32_t reqId, uint8_t tur) {
  const AdpcmSes *liste = NULL;
  int adet = 0;
  DuyguTipi emo = DUYGU_NOTR;
  bool yuz = false;
  if (!klipBilgi(tur, &liste, &adet, &emo, &yuz) || adet <= 0) return;
  (void)emo;
  (void)yuz;
  const char *ad = "kisa";
  if (tur == KLIP_HMM_UZUN) ad = "uzun";
  else if (tur == KLIP_HMM_COK) ad = "cok uzun";
  if (!(gHmmAcik && gSes > 0 && gAmpOk && gState == ST_THINKING && gActiveReqId == reqId)) return;
  if (gCevapHazirId == reqId) return;   // DEMO DUZELTMESI: cevap hazir, dolgu baslatma
  int idx = ekSesSec(adet, &gKlipSon[tur]);
  Serial.printf("[Hmm] %s bekleme, klip %d\r\n", ad, idx);
  ampLock();
  bool ok = gHmmAcik && gSes > 0 && gAmpOk && gState == ST_THINKING && gActiveReqId == reqId
            && gCevapHazirId != reqId;
  if (ok) adpcmCal(liste[idx], reqId, true, false, DUYGU_NOTR, false);
  ampUnlock();
}

// Tepki / kendiliginden replik. Konusma, dinleme veya dusunme basladiysa calmaz.
static void playTepki(uint8_t tur) {
  const AdpcmSes *liste = NULL;
  int adet = 0;
  DuyguTipi emo = DUYGU_NOTR;
  bool yuz = false;
  if (!klipBilgi(tur, &liste, &adet, &emo, &yuz) || adet <= 0) return;
  if (tur == KLIP_HMM || tur == KLIP_HMM_UZUN || tur == KLIP_HMM_COK) return;
  bool kendili = (tur == KLIP_BOSTA || tur == KLIP_GECE || tur == KLIP_POMO);
  ampLock();
  bool ok = gSes > 0 && gAmpOk && klipDurumUygun(false) && !(kendili && !gBostaYuz);
  if (ok) {
    int idx = ekSesSec(adet, &gKlipSon[tur]);
    uint32_t benim = gActiveReqId;       // barge-in id'yi artirinca bir dilimde susar
    adpcmCal(liste[idx], benim, false, yuz, emo, kendili);
  }
  ampUnlock();
}

// Ek ses gorevi (eski adi hmmTask). Net gorevi HTTP'de beklerken de calar. Core 0.
static void hmmTask(void *pv) {
  (void)pv;
  klipSonSifirla();
  for (;;) {
    SesIstek is;
    if (!qHmm || xQueueReceive(qHmm, &is, portMAX_DELAY) != pdTRUE) {
      vTaskDelay(pdMS_TO_TICKS(50));
      continue;
    }
    if (is.tur == KLIP_HMM || is.tur == KLIP_HMM_UZUN || is.tur == KLIP_HMM_COK) playHmm(is.reqId, is.tur);
    else playTepki(is.tur);
  }
}

// UI / kutlama: tepki iste (bloklamaz). Kuyruk doluysa false; cagiran SFX'e duser.
static bool tatliSesIste(uint8_t tur) {
  if (!qHmm) return false;
  SesIstek is;
  is.tur = tur;
  is.reqId = 0;
  return xQueueSend(qHmm, &is, 0) == pdTRUE;
}

// Esneme klibinin suresi (ms); yuz animasyonu bununla esitlenir
static uint32_t esnemeSureMs() {
  if (ESNEME_COUNT <= 0) return 2500;
  return (uint32_t)((uint64_t)ESNEME_SESLER[0].ornek * 1000ULL / (uint64_t)PHRASE_SAMPLE_RATE);
}

// ============================================================================
//  AG: Wi-Fi, kopru HTTP istemcisi (duz HTTP) - Core 0
// ============================================================================
static void sendEvtJ(uint8_t type, uint8_t duygu, uint32_t reqId, uint8_t jest, bool devam) {
  NetEvt ev;
  ev.type = type;
  ev.duygu = duygu;
  ev.reqId = reqId;
  ev.jest = jest;
  ev.devam = devam ? 1 : 0;
  xQueueSend(qEvt, &ev, pdMS_TO_TICKS(100));
}

static void sendEvt(uint8_t type, uint8_t duygu, uint32_t reqId) {
  sendEvtJ(type, duygu, reqId, JEST_YOK, false);
}

static bool bridgeConfigured() {
  bool ok;
  xSemaphoreTake(xTextMutex, portMAX_DELAY);
  ok = (gKopruIp[0] != '\0');
  xSemaphoreGive(xTextMutex);
  return ok;
}

static void bridgeUrl(const char *path, char *out, size_t n) {
  xSemaphoreTake(xTextMutex, portMAX_DELAY);
  snprintf(out, n, "http://%s:%u%s", gKopruIp, (unsigned)gKopruPort, path);
  xSemaphoreGive(xTextMutex);
}

static bool wifiKotuDurum(wl_status_t st) {
  return st == WL_DISCONNECTED || st == WL_CONNECTION_LOST
      || st == WL_CONNECT_FAILED || st == WL_NO_SSID_AVAIL;
}

// Protokol, uyku ve TX gucu yalniz burada (gercek kurulum). Baglaninca tekrarlanmaz.
static bool wifiBegin() {
  char ssid[64], pass[64];
  xSemaphoreTake(xTextMutex, portMAX_DELAY);
  strncpy(ssid, gSsid, sizeof(ssid) - 1); ssid[sizeof(ssid) - 1] = '\0';
  strncpy(pass, gPass, sizeof(pass) - 1); pass[sizeof(pass) - 1] = '\0';
  xSemaphoreGive(xTextMutex);
  if (ssid[0] == '\0') return false;
  WiFi.mode(WIFI_STA);
  WiFi.setSleep(false);
  esp_wifi_set_protocol(WIFI_IF_STA, gWifiBgOnly ? (WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G)
                                                 : (WIFI_PROTOCOL_11B | WIFI_PROTOCOL_11G | WIFI_PROTOCOL_11N));
  WiFi.setAutoReconnect(true);
  if (gWifiBasladi) WiFi.disconnect(false);   // yalniz gercek yeniden kurulum
  WiFi.begin(ssid, pass);
  WiFi.setSleep(false);
  esp_wifi_set_ps(WIFI_PS_NONE);
  WiFi.setTxPower(gTxPower);
  gWifiBasladi = true;
  memset(pass, 0, sizeof(pass));
  return true;
}

static bool waitWifi(uint32_t ms) {
  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && (millis() - t0) < ms) {
    vTaskDelay(pdMS_TO_TICKS(250));
  }
  return WiFi.status() == WL_CONNECTED;
}

// Yerel tarih: YYYYMMDD ve yilin gunu (0..365). Saat hic kurulmadiysa false.
static bool yerelTarih(int32_t *kod, int *yilGunu) {
  portENTER_CRITICAL(&gZamanMux);
  bool kur = gSaatKuruldu;
  int32_t fark = gUtcFarkSn;
  portEXIT_CRITICAL(&gZamanMux);
  if (!kur) return false;
  time_t yerel = time(NULL) + (time_t)fark;
  struct tm tmv;
  if (!gmtime_r(&yerel, &tmv)) return false;
  if (kod) *kod = (int32_t)(tmv.tm_year + 1900) * 10000 + (tmv.tm_mon + 1) * 100 + tmv.tm_mday;
  if (yilGunu) *yilGunu = tmv.tm_yday;
  return true;
}

// false: saat hic kurulmadi. saat/dakika yerel (UTC + utc_fark_sn).
static bool yerelSaat(int *saat, int *dakika) {
  portENTER_CRITICAL(&gZamanMux);
  bool kur = gSaatKuruldu;
  int32_t fark = gUtcFarkSn;
  portEXIT_CRITICAL(&gZamanMux);
  if (!kur) return false;
  time_t simdi = time(NULL);
  time_t yerel = simdi + (time_t)fark;
  struct tm tmv;
  if (!gmtime_r(&yerel, &tmv)) return false;
  if (saat) *saat = tmv.tm_hour;
  if (dakika) *dakika = tmv.tm_min;
  return true;
}

static void saatKur(JsonDocument &d) {
  JsonVariant vz = d["zaman"];
  JsonVariant vf = d["utc_fark_sn"];
  if (vz.isNull() || vf.isNull()) return;
  int64_t zaman = vz.as<int64_t>();
  int32_t fark = vf.as<int32_t>();
  if (zaman < 1000000000LL) return;
  struct timeval tv;
  tv.tv_sec = (time_t)zaman;
  tv.tv_usec = 0;
  if (settimeofday(&tv, NULL) != 0) return;
  portENTER_CRITICAL(&gZamanMux);
  gUtcFarkSn = fark;
  gSaatKuruldu = true;
  portEXIT_CRITICAL(&gZamanMux);
  if (!gSaatLog) {
    int sa = 0, dk = 0;
    if (yerelSaat(&sa, &dk)) {
      Serial.printf("[Saat] %02d:%02d\r\n", sa, dk);
      gSaatLog = true;
    }
  }
}

static bool bridgePingSure(uint16_t timeoutMs) {
  gBridgeOk = false;
  gBridgeOpenai = false;
  if (WiFi.status() != WL_CONNECTED || !bridgeConfigured()) return false;
  char url[96];
  bridgeUrl("/ping", url, sizeof(url));
  WiFiClient client;
  HTTPClient http;
  http.setReuse(false);
  http.setConnectTimeout(timeoutMs);
  http.setTimeout(timeoutMs);
  if (!http.begin(client, url)) return false;
  uint32_t t0 = millis();
  int code = http.GET();
  uint32_t ms = millis() - t0;
  if (code == 200) {
    String body = http.getString();
    JsonDocument d;
    if (!deserializeJson(d, body)) {
      gBridgeOk = d["ok"] | false;
      if (gBridgeOk) gNabizHata = 0;
      gBridgeOpenai = d["openai"] | false;
      const char *baglam = d["nabiz_baglami"] | "";
      if (strlen(baglam) == 16 && strspn(baglam, "0123456789abcdef") == 16) {
        memcpy(gNabizBaglami, baglam, sizeof(gNabizBaglami));
      } else {
        gNabizBaglami[0] = '\0';
      }
      saatKur(d);
    }
  }
  String errStr = (code < 0) ? http.errorToString(code) : String("");
  http.end();
  if (code < 0) {
    Serial.printf("[Kopru] /ping -> HTTP %d (%s, %lu ms) | kopru=%s | openai=%s\r\n",
                  code, errStr.c_str(), (unsigned long)ms,
                  gBridgeOk ? "ok" : "yok", gBridgeOpenai ? "var" : "yok");
  } else {
    Serial.printf("[Kopru] /ping -> HTTP %d (%lu ms) | kopru=%s | openai=%s\r\n",
                  code, (unsigned long)ms,
                  gBridgeOk ? "ok" : "yok", gBridgeOpenai ? "var" : "yok");
  }
  return gBridgeOk;
}

static bool bridgePing() { return bridgePingSure(4000); }

static DuyguTipi parseDuygu(const char *s) {
  if (!s) return DUYGU_NOTR;
  if (strcmp(s, "mutlu") == 0) return DUYGU_MUTLU;
  if (strcmp(s, "uzgun") == 0) return DUYGU_UZGUN;
  if (strcmp(s, "saskin") == 0) return DUYGU_SASKIN;
  return DUYGU_NOTR;
}

static uint8_t parseJest(const char *s) {
  if (!s) return JEST_YOK;
  static const char *const adlar[] = { "yok", "goz_kirp", "kalp", "yildiz", "utanma", "gulme",
                                       "dusunme", "saskin_zipla", "uykulu", "merak" };
  for (uint8_t i = 0; i < sizeof(adlar) / sizeof(adlar[0]); i++) {
    if (strcmp(s, adlar[i]) == 0) return i;
  }
  return JEST_YOK;
}

static uint8_t tkmKod(const char *s) {           // 0 tas, 1 kagit, 2 makas
  if (s && strcmp(s, "kagit") == 0) return 1;
  if (s && strcmp(s, "makas") == 0) return 2;
  return 0;
}

static void makeOffline(Answer &a, const char *reason) {
  int idx = gOfflineIdx % OFFLINE_COUNT;
  gOfflineIdx = gOfflineIdx + 1;
  a.real = false;
  a.parcali = false;
  a.duygu = DUYGU_NOTR;
  a.pcmBytes = 0;
  a.offlineIdx = idx;
  a.audioId[0] = '\0';
  strncpy(a.ekran, OFFLINE_EKRAN[idx], sizeof(a.ekran) - 1);
  a.ekran[sizeof(a.ekran) - 1] = '\0';
  Serial.printf("[YZ] Cevap veren: Cevrimdisi (neden: %s)\r\n", reason);
}

// Yeni kimlik yerel tamponda; gOturum'a kisa kritik bolgede kopyalanir.
static void oturumUret(char *dst) {
  snprintf(dst, 9, "%08x", (unsigned)esp_random());
  dst[8] = '\0';
}

static void oturumYaz(const char *src) {
  portENTER_CRITICAL(&gOturumMux);
  strncpy(gOturum, src, 8);
  gOturum[8] = '\0';
  portEXIT_CRITICAL(&gOturumMux);
}

static void oturumOku(char *dst) {
  portENTER_CRITICAL(&gOturumMux);
  strncpy(dst, gOturum, 8);
  dst[8] = '\0';
  portEXIT_CRITICAL(&gOturumMux);
}

static void zamanHdrOku(char *dst, size_t n) {
  if (!dst || n == 0) return;
  portENTER_CRITICAL(&gZamanMux);
  strncpy(dst, gZamanHdr, n - 1);
  dst[n - 1] = '\0';
  portEXIT_CRITICAL(&gZamanMux);
}

static void addCommonHeaders(HTTPClient &http, int m, int e, int s, float h, int i, int tempC) {
  char oturum[9];
  oturumOku(oturum);
  http.addHeader("X-Oturum", oturum);
  char hdr[48];
  snprintf(hdr, sizeof(hdr), "M=%d;E=%d;S=%d;H=%.2f;I=%d", m, e, s, h, i);
  http.addHeader("X-Ruh-Hali", hdr);
  if (tempC > -900) {
    snprintf(hdr, sizeof(hdr), "%d", tempC);
    http.addHeader("X-Sicaklik", hdr);
  }
  char zbuf[128];
  zamanHdrOku(zbuf, sizeof(zbuf));
  if (zbuf[0] != '\0') http.addHeader("X-Zamanlayici", zbuf);
}

// /audio/<id> -> gPlayBuf (akis); basari: true. Cevaptan vazgecilirse (reqId degisir) indirme birakilir:
// yavas agda ag gorevi eski sesle mesgul kaldigi surece Buton 1 dinleme acamiyordu.
static bool downloadAudio(const char *id, size_t expected, size_t *gotBytes, uint32_t reqId) {
  char path[40];
  snprintf(path, sizeof(path), "/audio/%s", id);
  char url[112];
  bridgeUrl(path, url, sizeof(url));
  WiFiClient client;
  HTTPClient http;
  http.setReuse(false);
  http.setConnectTimeout(5000);
  http.setTimeout(10000);
  if (!http.begin(client, url)) return false;
  int code = http.GET();
  if (code != 200) {
    Serial.printf("  [Kopru] /audio HTTP %d\r\n", code);
    http.end();
    return false;
  }
  int len = http.getSize();
  if (len <= 0) len = (int)expected;
  if ((size_t)len > PLAY_MAX_BYTES) { http.end(); return false; }
  WiFiClient *stream = http.getStreamPtr();
  uint8_t *dst = (uint8_t *)gPlayBuf;
  size_t got = 0;
  uint32_t last = millis();
  while (got < (size_t)len && reqId == gActiveReqId && (http.connected() || stream->available())) {
    size_t avail = stream->available();
    if (avail) {
      size_t n = (size_t)len - got;
      if (n > avail) n = avail;
      int r = stream->readBytes((char *)(dst + got), n);
      if (r > 0) { got += (size_t)r; last = millis(); }
    } else {
      if (millis() - last > 8000) break;
      vTaskDelay(pdMS_TO_TICKS(5));
    }
  }
  http.end();
  *gotBytes = got;
  return got == (size_t)len;
}

// /audio/<id>?p=<n> -> dst (gPlayBuf ya da onden indirmede gPlayBuf2). 200 ve gercek Content-Length sart.
// Kopru parcayi uretene kadar bekleyebilir (n=0'da ~3 sn). X-Devam: 1 ise devam.
static bool downloadSegmentTo(const char *id, int n, uint8_t *dst, size_t *gotBytes, bool *more, uint32_t reqId) {
  *gotBytes = 0;
  *more = false;
  char path[48];
  snprintf(path, sizeof(path), "/audio/%s?p=%d", id, n);
  char url[112];
  bridgeUrl(path, url, sizeof(url));
  WiFiClient client;
  HTTPClient http;
  http.setReuse(false);
  http.setConnectTimeout(5000);
  http.setTimeout(15000);
  if (!http.begin(client, url)) return false;
  const char *hdrKeys[] = {"X-Devam"};
  http.collectHeaders(hdrKeys, 1);
  int code = http.GET();
  if (code != 200) {
    Serial.printf("  [Kopru] /audio?p=%d HTTP %d\r\n", n, code);
    http.end();
    return false;
  }
  int len = http.getSize();
  if (len <= 0 || (size_t)len > PLAY_MAX_BYTES) { http.end(); return false; }
  bool cont = (http.header("X-Devam") == "1");
  WiFiClient *stream = http.getStreamPtr();
  if (!stream) { http.end(); return false; }
  size_t got = 0;
  uint32_t last = millis();
  while (got < (size_t)len && reqId == gActiveReqId && (http.connected() || stream->available())) {
    size_t avail = stream->available();
    if (avail) {
      size_t nread = (size_t)len - got;
      if (nread > avail) nread = avail;
      int r = stream->readBytes((char *)(dst + got), nread);
      if (r > 0) { got += (size_t)r; last = millis(); }
    } else {
      if (millis() - last > 8000) break;
      vTaskDelay(pdMS_TO_TICKS(5));
    }
  }
  http.end();
  *gotBytes = got;
  if (got != (size_t)len) return false;
  *more = cont;
  return true;
}

static bool downloadSegment(const char *id, int n, size_t *gotBytes, bool *more, uint32_t reqId) {
  return downloadSegmentTo(id, n, (uint8_t *)gPlayBuf, gotBytes, more, reqId);
}

// Parcali cevapta sonraki cumle, onceki calarken ikinci tampona (gPlayBuf2) ayri bir gorevde iner;
// cumle arasindaki indirme beklemesi ve 80 ms sessizlik kalkar. 0 yapilirsa eski sira: cal, sonra indir.
// gPlayBuf2 ayrilamazsa ya da gorev acilamazsa da eski siraya duser.
#ifndef PARCA_ONDEN_INDIR
#define PARCA_ONDEN_INDIR 1
#endif
static int16_t *gPlayBuf2 = NULL;
struct OnIndirIs {
  char id[24];
  int n;
  uint32_t reqId;
  int16_t *dst;
  size_t got;
  bool more;
  bool ok;
  TaskHandle_t sahip;
  volatile bool bitti;
};
static OnIndirIs gOnIndir = {};
static bool gOnIndirAcik = false;     // yalniz ag gorevi: bir onden indirme baslatildi

static void onIndirGorevi(void *pv) {
  OnIndirIs *is = (OnIndirIs *)pv;
  is->ok = downloadSegmentTo(is->id, is->n, (uint8_t *)is->dst, &is->got, &is->more, is->reqId);
  TaskHandle_t sahip = is->sahip;
  is->bitti = true;
  xTaskNotifyGive(sahip);
  vTaskDelete(NULL);
}

// Iptal edilen cevabin indirmesi surerken yenisi baslatilmaz (tampon hala yaziliyor olabilir).
static bool onIndirBaslat(const char *id, int n, int16_t *dst, uint32_t reqId) {
  if (!PARCA_ONDEN_INDIR || dst == NULL) return false;
  if (gOnIndirAcik && !gOnIndir.bitti) return false;
  strncpy(gOnIndir.id, id, sizeof(gOnIndir.id) - 1);
  gOnIndir.id[sizeof(gOnIndir.id) - 1] = '\0';
  gOnIndir.n = n;
  gOnIndir.reqId = reqId;
  gOnIndir.dst = dst;
  gOnIndir.got = 0;
  gOnIndir.more = false;
  gOnIndir.ok = false;
  gOnIndir.sahip = xTaskGetCurrentTaskHandle();
  gOnIndir.bitti = false;
  (void)ulTaskNotifyTake(pdTRUE, 0);
  gOnIndirAcik = true;
  if (xTaskCreatePinnedToCore(onIndirGorevi, "parcaIndir", 8192, &gOnIndir, 1, NULL, 0) != pdPASS) {
    gOnIndir.bitti = true;
    gOnIndirAcik = false;
    Serial.println("  [Kopru] onden indirme gorevi acilamadi -> sirali indirme");
    return false;
  }
  return true;
}

static bool onIndirBasarili() {
  return gOnIndir.bitti && gOnIndir.ok;
}

// HTTP zaman asimlari indirmeyi her durumda bitirir. Cevap iptal edilirse beklemeden false doner;
// indirme de arka planda birakir (yalniz gPlayBuf2'ye yazar), o zamana dek yeni onden indirme baslamaz.
static bool onIndirBekle(size_t *got, bool *more, uint32_t reqId) {
  while (!gOnIndir.bitti) {
    if (reqId != gActiveReqId) return false;
    (void)ulTaskNotifyTake(pdTRUE, pdMS_TO_TICKS(50));
  }
  gOnIndirAcik = false;
  *got = gOnIndir.got;
  *more = gOnIndir.more;
  return gOnIndir.ok;
}

static void metinKopya(char *dst, size_t n, const char *src) {
  if (!dst || n == 0) return;
  if (!src) src = "";
  size_t boy = strnlen(src, n);
  if (boy == n) {                       // sigmiyor: Turkce harfin ortasindan kesme, kopru bozuk UTF-8'i reddeder
    boy = n - 1;
    while (boy > 0 && ((uint8_t)src[boy] & 0xC0) == 0x80) boy--;
  }
  memcpy(dst, src, boy);
  dst[boy] = '\0';
}

static int32_t sayiAl(JsonVariant v, int32_t yok) {
  if (v.isNull()) return yok;
  return v.as<int32_t>();
}

// true: taninan eylem. Metinler sabit tampona kopyalanir.
// --------------------------- MELODILER (eski, telifsiz parcalar + ozgun) ----------
// Do4 262 Re 294 Mi 330 Fa 349 Sol 392 La 440 Si 494 | Do5 523 Re 587 Mi 659 Fa 698 Sol 784 La 880 Si 988 Do6 1047
static const Nota MEL_DOGUM_GUNU[] = {   // Happy Birthday (1893, kamu mali)
  {392,285},{392,95},{440,380},{392,380},{523,380},{494,760},
  {392,285},{392,95},{440,380},{392,380},{587,380},{523,760},
  {392,285},{392,95},{784,380},{659,380},{523,380},{494,380},{440,760},
  {698,285},{698,95},{659,380},{523,380},{587,380},{523,1140}};
static const Nota MEL_KUCUK_YILDIZ[] = { // Ah vous dirai-je maman (18. yy, kamu mali)
  {523,260},{523,260},{784,260},{784,260},{880,260},{880,260},{784,520},
  {698,260},{698,260},{659,260},{659,260},{587,260},{587,260},{523,520},
  {784,260},{784,260},{698,260},{698,260},{659,260},{659,260},{587,520},
  {784,260},{784,260},{698,260},{698,260},{659,260},{659,260},{587,520},
  {523,260},{523,260},{784,260},{784,260},{880,260},{880,260},{784,520},
  {698,260},{698,260},{659,260},{659,260},{587,260},{587,260},{523,780}};
static const Nota MEL_NINNI[] = {        // Brahms ninnisi (1868, kamu mali), sade
  {330,300},{330,300},{392,900},{330,300},{330,300},{392,900},
  {330,300},{392,300},{523,600},{494,600},{440,600},{440,600},{392,600},
  {294,300},{330,300},{349,600},{294,600},{294,300},{330,300},{349,900},
  {294,300},{349,300},{494,300},{440,300},{392,600},{494,600},{523,1200}};
static const Nota MEL_NESELI[] = {       // Pitircik'in ozgun neseli ezgisi
  {523,180},{659,180},{784,180},{1047,360},{784,180},{880,180},{784,180},{659,360},
  {698,180},{880,180},{784,180},{659,180},{523,180},{587,180},{659,360},{0,120},
  {523,180},{659,180},{784,180},{1047,180},{988,180},{784,180},{880,180},{988,180},{1047,540}};

static const Nota *melodiTablo(uint8_t no, size_t *adet) {
  switch (no) {
    case MELODI_DOGUM_GUNU:   *adet = sizeof(MEL_DOGUM_GUNU) / sizeof(Nota);   return MEL_DOGUM_GUNU;
    case MELODI_KUCUK_YILDIZ: *adet = sizeof(MEL_KUCUK_YILDIZ) / sizeof(Nota); return MEL_KUCUK_YILDIZ;
    case MELODI_NINNI:        *adet = sizeof(MEL_NINNI) / sizeof(Nota);        return MEL_NINNI;
    case MELODI_NESELI:       *adet = sizeof(MEL_NESELI) / sizeof(Nota);       return MEL_NESELI;
    default:                  *adet = 0;                                       return nullptr;
  }
}

static uint32_t melodiSureMs(uint8_t no) {
  size_t adet = 0;
  const Nota *t = melodiTablo(no, &adet);
  uint32_t top = 0;
  for (size_t i = 0; t && i < adet; i++) top += t[i].ms;
  return top;
}

static uint8_t melodiNo(const char *ad) {
  if (!ad) return MELODI_YOK;
  if (strcmp(ad, "dogum_gunu") == 0) return MELODI_DOGUM_GUNU;
  if (strcmp(ad, "kucuk_yildiz") == 0) return MELODI_KUCUK_YILDIZ;
  if (strcmp(ad, "ninni") == 0) return MELODI_NINNI;
  if (strcmp(ad, "neseli") == 0) return MELODI_NESELI;
  return MELODI_YOK;
}

static bool eylemCoz(JsonObject o, EylemMsg *m) {
  memset(m, 0, sizeof(*m));
  const char *tur = o["tur"] | "";
  if (strcmp(tur, "zamanlayici") == 0) {
    m->tur = EYLEM_ZAMAN;
    m->sn = sayiAl(o["sn"], 0);
    metinKopya(m->metin, sizeof(m->metin), o["metin"] | "");
    return true;
  }
  if (strcmp(tur, "hatirlatma") == 0) {
    m->tur = EYLEM_HATIR;
    m->sn = sayiAl(o["sn"], 0);
    metinKopya(m->metin, sizeof(m->metin), o["metin"] | "");
    return true;
  }
  if (strcmp(tur, "pomodoro") == 0) {
    m->tur = EYLEM_POMO;
    m->calismaSn = sayiAl(o["calisma_sn"], 0);
    m->molaSn = sayiAl(o["mola_sn"], 0);
    {
      int32_t ts = sayiAl(o["tur_sayisi"], 0);
      if (ts > 32767) ts = 32767;
      if (ts < 0) ts = 0;
      m->turSayisi = (int16_t)ts;
    }
    metinKopya(m->metin, sizeof(m->metin), o["metinler"]["mola"] | "");
    metinKopya(m->metin2, sizeof(m->metin2), o["metinler"]["calisma"] | "");
    metinKopya(m->metin3, sizeof(m->metin3), o["metinler"]["bitti"] | "");
    return true;
  }
  if (strcmp(tur, "sayac_ekrani") == 0) {
    m->tur = EYLEM_SAYAC_EKRAN;
    const char *mod = o["mod"] | "";
    if (strcmp(mod, "sureli") == 0) {
      m->hedef = SAYAC_EKRAN_SURELI;
      m->sn = sayiAl(o["sn"], 0);
      return m->sn > 0 && m->sn <= SAYAC_SN_TAVAN;
    }
    if (strcmp(mod, "tam_ekran") == 0) m->hedef = SAYAC_EKRAN_TAM;
    else if (strcmp(mod, "gizle") == 0) m->hedef = SAYAC_EKRAN_GIZLI;
    else return false;
    return true;
  }
  if (strcmp(tur, "zar") == 0) {
    m->tur = EYLEM_OYUN;
    m->hedef = OYUN_ZAR;
    JsonArray s = o["sonuclar"].as<JsonArray>();
    int adet = 0;
    if (!s.isNull()) {
      for (size_t k = 0; k < s.size() && adet < 3; k++) {
        int v = s[k] | 0;
        if (v >= 1 && v <= 6) m->veri[adet++] = (uint8_t)v;
      }
    }
    if (adet == 0) return false;
    m->sn = adet;
    return true;
  }
  if (strcmp(tur, "yazitura") == 0) {
    m->tur = EYLEM_OYUN;
    m->hedef = OYUN_YAZITURA;
    m->veri[0] = (strcmp(o["sonuc"] | "", "tura") == 0) ? 1 : 0;
    return true;
  }
  if (strcmp(tur, "tkm") == 0) {
    m->tur = EYLEM_OYUN;
    m->hedef = OYUN_TKM;
    m->veri[0] = tkmKod(o["robot"] | "tas");
    m->veri[1] = tkmKod(o["oyuncu"] | "tas");
    const char *sn = o["sonuc"] | "berabere";
    m->veri[2] = (strcmp(sn, "kazandin") == 0) ? 1 : (strcmp(sn, "kaybettin") == 0) ? 2 : 0;
    return true;
  }
  if (strcmp(tur, "melodi") == 0) {
    m->tur = EYLEM_MELODI;
    m->hedef = melodiNo(o["ad"] | "");
    return m->hedef != 0;
  }
  if (strcmp(tur, "iptal") == 0) {
    const char *h = o["hedef"] | "";
    m->tur = EYLEM_IPTAL;
    if (strcmp(h, "hepsi") == 0) m->hedef = IPTAL_HEPSI;
    else if (strcmp(h, "pomodoro") == 0) m->hedef = IPTAL_POMO;
    else if (strcmp(h, "zamanlayici") == 0) m->hedef = IPTAL_ZAMAN;
    else if (strcmp(h, "hatirlatma") == 0) m->hedef = IPTAL_HATIR;
    else return false;
    return true;
  }
  return false;
}

// uygula false: /soyle ve /selam. Alanlar okunur, kuyruga yazilmaz.
// Donus: kuyruga bir oyun eylemi yazildi mi (cevap animasyondan sonra baslar).
static EylemMsg gAgEylem;             // Yalniz ag gorevi; buyuk metin tamponlari ortak.
static uint8_t gAgMelodi = 0;         // Yalniz ag gorevi: bu cevaptaki melodi
static bool eylemleriIsle(JsonDocument &d, bool uygula) {
  JsonArray arr = d["eylemler"].as<JsonArray>();
  if (arr.isNull()) return false;
  EylemMsg &m = gAgEylem;
  bool oyun = false;
  for (size_t i = 0; i < arr.size(); i++) {
    JsonObject o = arr[i];
    if (o.isNull()) continue;
    memset(&m, 0, sizeof(m));
    if (!eylemCoz(o, &m)) {
      if (uygula) {
        const char *tur = o["tur"] | "";
        if (tur[0]) Serial.printf("[Sayac] bilinmeyen eylem: %s\r\n", tur);
      }
      continue;
    }
    if (!uygula) continue;
    if (m.tur == EYLEM_MELODI) {          // cevap konusulduktan sonra ag gorevi calar
      gAgMelodi = m.hedef;
      continue;
    }
    if (!qEylem) {
      Serial.printf("[Sayac] kuyruk yok, eylem birakildi\r\n");
    } else if (xQueueSend(qEylem, &m, 0) != pdTRUE) {
      Serial.printf("[Sayac] kuyruk dolu, eylem birakildi\r\n");
    } else if (m.tur == EYLEM_OYUN) {
      oyun = true;
    }
  }
  return oyun;
}

static void teslimOnayla(uint64_t id, bool uygulandi) {
  if (id == 0) return;
  portENTER_CRITICAL(&gTeslimMux);
  gTeslimOnayi = {id, uygulandi};
  portEXIT_CRITICAL(&gTeslimMux);
  erkenNabizIste();
}

static uint64_t gSonGidenOnay = 0;    // yalniz ag gorevi: kopruye ulastirilan son teslim onayi

// Telefondan gelen soru/soyletme islenmeden once onayi kopruye ulastirilmamis mi?
static bool onayBekliyor() {
  portENTER_CRITICAL(&gTeslimMux);
  const uint64_t id = gTeslimOnayi.id;
  portEXIT_CRITICAL(&gTeslimMux);
  return id != 0 && id != gSonGidenOnay;
}

static void robotNabiz();

// Telefondan gelen komut isleniyor: UI onayi birkac ms sonra yazar (ayri gorev). En fazla 150 ms
// bekleyip tek kisa nabizla onayi kopruye ulastirir; cevap/sarki bitmesini beklemez.
static void uzakOnayiGonder(uint32_t reqId) {
  uint32_t t0 = millis();
  while (!onayBekliyor() && (uint32_t)(millis() - t0) < 150u && reqId == gActiveReqId) {
    vTaskDelay(pdMS_TO_TICKS(5));
  }
  if (onayBekliyor() && reqId == gActiveReqId) robotNabiz();
}

// Net gorevi bostayken durum bildirir ve uygulama komutlarini alir. OpenAI cagrisi yoktur.
static bool nabizImza(const char *yon, const uint8_t *anahtar, const char *oturum,
                      const char *sira, const String &ham, char *hex) {
  char onek[64];
  int n = snprintf(onek, sizeof(onek), "%s|%s|%s|%s|", yon, gNabizBaglami, oturum, sira);
  if (n <= 0 || n >= (int)sizeof(onek)) return false;
  if (psa_crypto_init() != PSA_SUCCESS) return false;
  const psa_algorithm_t algoritma = PSA_ALG_HMAC(PSA_ALG_SHA_256);
  psa_key_attributes_t ozellikler = PSA_KEY_ATTRIBUTES_INIT;
  psa_set_key_type(&ozellikler, PSA_KEY_TYPE_HMAC);
  psa_set_key_bits(&ozellikler, 256);
  psa_set_key_algorithm(&ozellikler, algoritma);
  psa_set_key_usage_flags(&ozellikler, PSA_KEY_USAGE_SIGN_MESSAGE);
  mbedtls_svc_key_id_t kimlik = MBEDTLS_SVC_KEY_ID_INIT;
  if (psa_import_key(&ozellikler, anahtar, 32, &kimlik) != PSA_SUCCESS) return false;
  psa_mac_operation_t islem = PSA_MAC_OPERATION_INIT;
  uint8_t imza[32];
  size_t boyut = 0;
  bool ok = psa_mac_sign_setup(&islem, kimlik, algoritma) == PSA_SUCCESS
         && psa_mac_update(&islem, (const uint8_t *)onek, (size_t)n) == PSA_SUCCESS
         && psa_mac_update(&islem, (const uint8_t *)ham.c_str(), ham.length()) == PSA_SUCCESS
         && psa_mac_sign_finish(&islem, imza, sizeof(imza), &boyut) == PSA_SUCCESS
         && boyut == sizeof(imza);
  psa_mac_abort(&islem);
  psa_destroy_key(kimlik);
  if (ok) for (size_t i = 0; i < sizeof(imza); i++) snprintf(hex + i * 2, 3, "%02x", imza[i]);
  return ok;
}

static bool nabizEsit(const String &gelen, const char *beklenen) {
  if (gelen.length() != 64) return false;
  unsigned fark = 0;
  for (size_t i = 0; i < 64; i++) fark |= (unsigned char)gelen[i] ^ (unsigned char)beklenen[i];
  return fark == 0;
}

static void alarmYuvasiAl(JsonVariantConst veri) {
  if (veri.isUnbound()) return;           // eski kopru
  if (veri.isNull()) { gAlarm = {}; return; }
  const char *olay = veri["olay"] | "";
  int sn = veri["sn"] | -1;
  int gecerliSn = veri["gecerli_sn"] | -1;
  if (strlen(olay) != 16 || strspn(olay, "0123456789abcdef") != 16 ||
      sn < 0 || sn > ALARM_ONCEDEN_MAX_SN || gecerliSn < sn || gecerliSn > ALARM_ONCEDEN_MAX_SN + 900L ||
      strcmp(olay, gAlarmDenendi) == 0) return;
  if (strcmp(olay, gAlarm.olay) == 0) return;
  memcpy(gAlarm.olay, olay, sizeof(gAlarm.olay));
  metinKopya(gAlarm.saat, sizeof(gAlarm.saat), veri["saat"] | "");
  metinKopya(gAlarm.metin, sizeof(gAlarm.metin), veri["metin"] | "");
  uint32_t now = millis();
  gAlarm.baslaMs = now + (uint32_t)sn * 1000u;
  gAlarm.sonMs = now + (uint32_t)gecerliSn * 1000u + 999u;
}

static void robotNabiz() {
  if (WiFi.status() != WL_CONNECTED || !bridgeConfigured()) return;
  char hexAnahtar[65];
  xSemaphoreTake(xTextMutex, portMAX_DELAY);
  memcpy(hexAnahtar, gRobotAnahtari, sizeof(hexAnahtar));
  xSemaphoreGive(xTextMutex);
  bool imzali = hexAnahtar[0] != '\0';
  if (imzali && !gNabizBaglami[0]) {
    if (!bridgePingSure(700) || !gNabizBaglami[0]) {
      gNabizKimlikHata = true;
      gBridgeOk = false;
      return;
    }
  }
  char url[96];
  bridgeUrl("/robot/nabiz", url, sizeof(url));
  WiFiClient client;
  HTTPClient http;
  http.setReuse(false);
  http.setConnectTimeout(700);
  http.setTimeout(800);                 // kisa kacirma net gorevini 2 sn dondurmasin
  if (!http.begin(client, url)) return; // HTTPClient begin basarisizsa end cagrilmaz

  JsonDocument rq;
  static char baslangic[17] = "";
  static uint32_t sonSira = 0;
  static uint64_t sonTeslim = 0;    // Yalniz ag gorevi; tekrar gelen paket ikinci kez kuyruga girmez.
  if (baslangic[0] == '\0') {
    snprintf(baslangic, sizeof(baslangic), "%08x%08x", (unsigned)esp_random(), (unsigned)esp_random());
  }
  rq["teslim_baslangic"] = baslangic;
  portENTER_CRITICAL(&gTeslimMux);
  const TeslimOnayi onay = gTeslimOnayi;
  portEXIT_CRITICAL(&gTeslimMux);
  char onayId[17];
  if (onay.id != 0) {
    snprintf(onayId, sizeof(onayId), "%016llx", (unsigned long long)onay.id);
    rq["teslim_onay"] = onayId;
    rq["teslim_uygulandi"] = onay.uygulandi;
  }
  rq["durum"] = stateName(gState);
  // Ayni hesaplama turunun girdilerini, ciktilarini ve kural maskesini gonder.
  portENTER_CRITICAL(&gOlcumMux);
  const float m = gLastM, e = gLastE, s = gLastS, h = gLastH, i = gLastI;
  const uint16_t mask = gFiredMask;
  portEXIT_CRITICAL(&gOlcumMux);
  rq["m"] = m;
  rq["e"] = e;
  rq["s"] = s;
  rq["h"] = h;
  rq["i"] = i;
  rq["kurallar"] = mask;
  rq["oyun_dokun"] = gOyunDokun;
  rq["oyun_hareket"] = gOyunHareket;
  float sicaklik = currentTempC();
  if (!isnan(sicaklik)) rq["sicaklik"] = sicaklik;
  rq["ses"] = gSes;
  rq["sohbet"] = gSohbetAcik;
  rq["hmm"] = gHmmAcik;
  rq["yazi"] = gKonusmaYazi;
  rq["hareket"] = gHareketAcik;
  rq["alkis"] = gAlkisAcik;
  rq["canli"] = gCanliAcik;
  rq["gece"] = gGeceAcik;
  rq["gece_kisik"] = gGeceKis;
  rq["uzak_melodi"] = true;
  rq["kalici_alarm"] = true;
  if (gAlarm.olay[0]) rq["alarm_kurulu"] = gAlarm.olay;
  if (gAlarmDenendi[0]) rq["alarm_denendi"] = gAlarmDenendi;
  if (gAlarmCaldi[0]) rq["alarm_caldi"] = gAlarmCaldi;
  if (gIlkYanitMs != 0) rq["ilk_yanit_ms"] = gIlkYanitMs;
  rq["kopru_durum"] = gForceOffline ? "cevrimdisi" : gNabizKimlikHata ? "kimlik" :
                      !gBridgeOk ? "kopru_yok" : "hazir";
  rq["uyku_sn"] = gUykuSn;
  rq["cevrimdisi"] = gForceOffline;
  char sayaclar[128];
  zamanHdrOku(sayaclar, sizeof(sayaclar));
  rq["sayaclar"] = sayaclar;
  rq["rssi"] = WiFi.RSSI();
  rq["ip"] = WiFi.localIP().toString();
  rq["uptime_sn"] = millis() / 1000UL;
  rq["heap"] = ESP.getFreeHeap();
  rq["mimik"] = true;             // Bosken, konusmayi kesmeden kisa jest
  rq["surum"] = YAZILIM_SURUMU;             // uygulamanin Ayarlar ekraninda gorunur: yeni yazilim yuklendi mi
  String payload;
  serializeJson(rq, payload);

  char oturum[9];
  oturumOku(oturum);
  http.addHeader("X-Oturum", oturum);    // koprude loglanmaz, uygulamaya gonderilmez
  http.addHeader("Content-Type", "application/json");
  char sira[11] = "";
  uint8_t anahtar[32];
  if (imzali) {
    for (size_t i = 0; i < sizeof(anahtar); i++) {
      char h[] = {hexAnahtar[i * 2], hexAnahtar[i * 2 + 1], '\0'};
      anahtar[i] = (uint8_t)strtoul(h, nullptr, 16);
    }
    snprintf(sira, sizeof(sira), "%lu", (unsigned long)++sonSira);
    char imza[65];
    if (!nabizImza("N1", anahtar, baslangic, sira, payload, imza)) { http.end(); return; }
    http.addHeader("X-Robot-Sira", sira);
    http.addHeader("X-Robot-Imza", imza);
    const char *basliklar[] = {"X-Robot-Imza"};
    http.collectHeaders(basliklar, 1);
  }
  uint32_t t0 = millis();
  int code = http.POST(payload);
  uint32_t sure = millis() - t0;
  int komutSayisi = 0;
  bool eylemVar = false;
  const bool kopruYoktu = !gBridgeOk;
  if (code == 200) {
    String body = http.getString();
    if (imzali) {
      char beklenen[65];
      if (!nabizImza("N2", anahtar, baslangic, sira, body, beklenen) ||
          !nabizEsit(http.header("X-Robot-Imza"), beklenen)) {
        gNabizKimlikHata = true;
        gBridgeOk = false;
        gNabizBaglami[0] = '\0';
        http.end();
        return;
      }
    }
    gNabizKimlikHata = false;
    gBridgeOk = true;
    gNabizHata = 0;
    if (onay.id != 0) gSonGidenOnay = onay.id;
    JsonDocument d;
    if (!deserializeJson(d, body)) {
      alarmYuvasiAl(d["alarm"].as<JsonVariantConst>());
      gUygulamaAktif = d["uygulama_aktif"] | true;   // eski kopru alani gondermez: hizli kal
      JsonObject teslim = d["teslim"].as<JsonObject>();
      const char *idMetni = teslim["id"] | "";
      if (strlen(idMetni) == 16 && strspn(idMetni, "0123456789abcdef") == 16) {
        const uint64_t id = strtoull(idMetni, nullptr, 16);
        if (id != 0 && id != sonTeslim) {
          JsonObject eylem = teslim["eylem"].as<JsonObject>();
          const char *satir = teslim["komut"] | "";
          const size_t uzunluk = strlen(satir);
          bool kuyrukta = false;
          if (!eylem.isNull()) {
            EylemMsg &m = gAgEylem;
            if (eylemCoz(eylem, &m)) {
              m.teslimId = id;
              kuyrukta = qEylem && xQueueSend(qEylem, &m, 0) == pdTRUE;
              eylemVar = kuyrukta;
            } else {
              teslimOnayla(id, false);
              kuyrukta = true;
            }
          } else if (uzunluk && uzunluk < sizeof(UzakCmd::text)) {
            UzakCmd uzak = {};
            uzak.teslimId = id;
            metinKopya(uzak.text, sizeof(uzak.text), satir);
            kuyrukta = qUzak && xQueueSend(qUzak, &uzak, 0) == pdTRUE;
            if (kuyrukta) komutSayisi++;
          } else {
            teslimOnayla(id, false);
            kuyrukta = true;
          }
          if (kuyrukta) sonTeslim = id;
        }
      }
      eylemleriIsle(d, true);
      eylemVar = eylemVar || d["eylemler"].size() > 0;
      JsonArray komutlar = d["komutlar"].as<JsonArray>();
      if (!komutlar.isNull()) {
        for (JsonVariant v : komutlar) {
          if (!v.is<const char *>()) continue;
          const char *satir = v.as<const char *>();
          if (!satir || satir[0] == '\0' || strlen(satir) > 255) continue;
          UzakCmd uzak = {};
          metinKopya(uzak.text, sizeof(uzak.text), satir);
          if (qUzak && xQueueSend(qUzak, &uzak, 0) == pdTRUE) komutSayisi++;
          else Serial.println("[Uzak] komut kuyrugu dolu, komut birakildi");
          if (komutSayisi >= 4) break;    // kopru de nabiz basina en fazla 4 gonderir
        }
      }
    }
  } else if (code == 401) {
    gNabizBaglami[0] = '\0';
    gNabizKimlikHata = true;
    gBridgeOk = false;
  } else if (code < 0 || code >= 500) {
    // Tek zaman asimi kopruyu yok sayip nabzi 10 sn'ye cikariyordu.
    if (gNabizHata < 3) gNabizHata++;
    if (gNabizHata >= 3) gBridgeOk = false;
  }
  http.end();

  // Basarili nabizlar sessiz; hata/komut/eylem logu saniyede bir satiri gecmez.
  static uint32_t sonLog = 0;
  static int bekleyenHata = 0;
  static uint32_t sonSure = 0;
  if (code != 200) {
    bekleyenHata = code;
    sonSure = sure;
  }
  uint32_t simdi = millis();
  if ((uint32_t)(simdi - sonLog) >= 1000UL) {
    if (komutSayisi > 0 || eylemVar) {
      Serial.printf("[Nabiz] HTTP 200, %lu ms | komut=%d eylem=%s\r\n",
                    (unsigned long)sure, komutSayisi, eylemVar ? "var" : "yok");
      sonLog = simdi;
    } else if (bekleyenHata != 0) {
      Serial.printf("[Nabiz] HTTP %d, %lu ms\r\n", bekleyenHata, (unsigned long)sonSure);
      bekleyenHata = 0;
      sonLog = simdi;
    }
  }
  // Kopru robottan sonra acildi ya da yeniden basladi: openai ve saat yalniz /ping ile gelir.
  // Nabiz gectigi icin kacan ping kopruyu yok saydirmaz; en fazla 3 kez denenir.
  static uint8_t pingBorcu = 0;
  if (code != 200 || !gBridgeOk) return;
  if (kopruYoktu) pingBorcu = 3;
  if (pingBorcu == 0) return;
  if (bridgePingSure(1500)) pingBorcu = 0;
  else { pingBorcu--; gBridgeOk = true; }
}

static const int KOPRU_TAMAM = 0;
static const int KOPRU_JSON = 1;
static const int KOPRU_SES_BUYUK = 2;
static const int KOPRU_SES_YOK = 3;

// JSON govdesinden Answer doldurur, gerekirse sesi indirir.
// eylemForward yalniz /ask ve /ask_text icin true.
static int kopruGovdeUygula(const String &body, Answer &a, bool isAudio, bool eylemForward, uint32_t ms, uint32_t reqId) {
  JsonDocument d;
  if (deserializeJson(d, body)) return KOPRU_JSON;
  const char *id = d["id"] | "";
  const char *duyulan = d["duyulan"] | "";
  const char *cevap = d["cevap"] | "";
  const char *duygu = d["duygu"] | "notr";
  const char *ekran = d["ekran"] | "";
  // isaretli oku: -1 = parcali. size_t olursa ArduinoJson -1'i 0 yapar.
  int32_t pcmBytes = d["pcm_bytes"] | 0;

  Serial.printf("[YZ] Cevap veren: Kopru (HTTP 200, %lu ms)\r\n", (unsigned long)ms);
  if (isAudio) Serial.printf("  Duyulan: %s\r\n", duyulan);
  if (pcmBytes >= 0) {
    Serial.printf("  Cevap: %s | duygu=%s | ses=%u bayt\r\n", cevap, duygu, (unsigned)pcmBytes);
  } else {
    Serial.printf("  Cevap: %s | duygu=%s | ses=%ld bayt\r\n", cevap, duygu, (long)pcmBytes);
  }

  gAgMelodi = 0;
  bool oyunVar = eylemleriIsle(d, eylemForward);
  a.melodi = eylemForward ? gAgMelodi : (uint8_t)MELODI_YOK;
  gAgMelodi = 0;
  a.kutlama = eylemForward && (d["kutlama"] | false);
  a.jest = eylemForward ? parseJest(d["jest"] | "yok") : (uint8_t)JEST_YOK;
  a.devamDinle = eylemForward && (d["devam_dinle"] | false);
  a.oyunMs = oyunVar ? millis() : 0;
  if (a.oyunMs == 0 && oyunVar) a.oyunMs = 1;
  if (a.jest != JEST_YOK || a.devamDinle) {
    Serial.printf("  jest=%s devam_dinle=%d\r\n", d["jest"] | "yok", a.devamDinle ? 1 : 0);
  }

  a.real = true;
  a.parcali = false;
  a.duygu = parseDuygu(duygu);
  a.offlineIdx = -1;
  a.pcmBytes = 0;
  a.audioId[0] = '\0';
  char tmp[160];
  turkishToAscii(ekran[0] ? ekran : cevap, tmp, sizeof(tmp));   // kopru zaten temizledi; emniyet
  strncpy(a.ekran, tmp, sizeof(a.ekran) - 1);
  a.ekran[sizeof(a.ekran) - 1] = '\0';

  if (pcmBytes > (int32_t)PLAY_MAX_BYTES) return KOPRU_SES_BUYUK;
  if (pcmBytes == -1 && id[0] != '\0') {
    a.parcali = true;
    strncpy(a.audioId, id, sizeof(a.audioId) - 1);
    a.audioId[sizeof(a.audioId) - 1] = '\0';
    a.pcmBytes = 0;
    Serial.printf("[YZ] ses parca parca gelecek (id=%s)\r\n", a.audioId);
    return KOPRU_TAMAM;
  }
  if (pcmBytes > 0 && id[0] != '\0') {
    size_t got = 0;
    uint32_t t1 = millis();
    if (!downloadAudio(id, (size_t)pcmBytes, &got, reqId)) {
      Serial.printf("  [Kopru] ses indirilemedi (%u/%u bayt)\r\n", (unsigned)got, (unsigned)pcmBytes);
      return KOPRU_SES_YOK;
    }
    Serial.printf("  [Kopru] ses indirildi: %u bayt (%lu ms)\r\n", (unsigned)got, (unsigned long)(millis() - t1));
    a.pcmBytes = got;
  }
  return KOPRU_TAMAM;
}

// Kopruye soru gonder (ses ya da yazi). reasonOut: cevrimdisi nedeni.
static void bridgeAsk(bool isAudio, const char *soru, size_t audioBytes,
                      int m, int e, int s, float h, int i, int tempC, uint32_t reqId, Answer &a) {
  if (reqId != gActiveReqId) return;
  if (gForceOffline) { makeOffline(a, "zorunlu cevrimdisi"); return; }
  if (WiFi.status() != WL_CONNECTED) { makeOffline(a, "Wi-Fi yok"); return; }
  if (!bridgeConfigured()) { makeOffline(a, "kopru IP girilmemis"); return; }
  if (gNabizKimlikHata) { makeOffline(a, "kopru kimligi dogrulanamadi"); return; }
  // Nabiz art arda kactiysa (etkin noktada kisa takilmalar olur) soruyu hemen cevrimdisi gecme:
  // kisa bir ping dene; kopru gercekten yoksa en fazla ~2 sn kaybedilir. Basari nabiz sayacini sifirlar.
  if (gNabizHata >= 3 && !bridgePingSure(2000)) { makeOffline(a, "kopru yanit vermiyor"); return; }
  if (!gBridgeOk && !bridgePing()) { makeOffline(a, "kopru yanit vermiyor"); return; }

  char url[96];
  bridgeUrl(isAudio ? "/ask" : "/ask_text", url, sizeof(url));
  String payload;
  if (!isAudio) {
    JsonDocument rq;
    rq["soru"] = soru;
    serializeJson(rq, payload);
  }
  uint32_t t0 = millis();
  int code = 0;
  String body;
  for (uint8_t deneme = 0; deneme < 2; deneme++) {
    if (reqId != gActiveReqId) return;
    WiFiClient client;
    HTTPClient http;
    http.setReuse(false);
    http.setConnectTimeout(deneme == 0 ? 1800 : 3000);
    http.setTimeout(25000);
    if (!http.begin(client, url)) { makeOffline(a, "http.begin hatasi"); return; }
    addCommonHeaders(http, m, e, s, h, i, tempC);
    http.addHeader("X-Parcali", "1");
    http.addHeader("X-Sayac-Ekrani", "1");
    http.addHeader("X-Kalici-Alarm", "1");
    if (isAudio && gOtoIstek) http.addHeader("X-Oto", "1");
    if (isAudio) {
      http.addHeader("Content-Type", "application/octet-stream");
      code = http.POST((uint8_t *)gRecBuf, audioBytes);
    } else {
      http.addHeader("Content-Type", "application/json");
      code = http.POST(payload);
    }
    if (code == HTTP_CODE_OK) body = http.getString();
    http.end();
    // HTTPClient bu kodu istek basligi ve govdesi gonderilmeden once verir.
    if (code != HTTPC_ERROR_CONNECTION_REFUSED || deneme != 0 || reqId != gActiveReqId) break;
    Serial.println("[Ag] Soru baglantisi acilamadi; bir kez daha deneniyor.");
    vTaskDelay(pdMS_TO_TICKS(150));
  }
  if (reqId != gActiveReqId) return;
  uint32_t ms = millis() - t0;
  if (code != HTTP_CODE_OK) {
    char why[48];
    snprintf(why, sizeof(why), "HTTP %d (%s)", code, code < 0 ? HTTPClient::errorToString(code).c_str() : "kopru reddetti");
    if (code < 0) gBridgeOk = false;
    makeOffline(a, why);
    return;
  }

  if (isAudio && gOtoIstek) {
    // Butonsuz kayit: kopru "konusma yok" derse "duyamadim" denmez, robot sessizce bekler
    JsonDocument sd;
    if (!deserializeJson(sd, body) && (sd["sessiz"] | false)) {
      a.real = false;
      a.sessiz = true;
      Serial.printf("[Sohbet] kopru: konusma degil (%lu ms)\r\n", (unsigned long)ms);
      return;
    }
  }

  int kr = kopruGovdeUygula(body, a, isAudio, true, ms, reqId);
  if (reqId != gActiveReqId) return;
  if (kr == KOPRU_JSON) makeOffline(a, "JSON bozuk");
  else if (kr == KOPRU_SES_BUYUK) makeOffline(a, "ses > 512 KB");
  else if (kr == KOPRU_SES_YOK) makeOffline(a, "ses indirme hatasi");
}

// Oyun eylemi varsa (zar, yazi-tura, tas-kagit-makas) ekrandaki animasyon bitene kadar
// konusma baslamaz; sonuc once gorulur, sonra soylenir.
static bool oyunAnimBekle(const Answer &a, uint32_t reqId) {
  if (a.oyunMs == 0) return true;
  uint32_t sonNabiz = 0;
  while ((millis() - a.oyunMs) < OYUN_ANIM_MS) {
    if (reqId != gActiveReqId) return false;
    // Nabiz en fazla ~1,5 sn surer; animasyon bitmek uzereyse konusmayi geciktirmesin.
    uint32_t gecenAnim = millis() - a.oyunMs;
    bool nabizSigar = gecenAnim + 1600u < OYUN_ANIM_MS;
    if (nabizSigar && (sonNabiz == 0 || (uint32_t)(millis() - sonNabiz) >= NABIZ_MS)) {
      robotNabiz();
      sonNabiz = millis();
    }
    vTaskDelay(pdMS_TO_TICKS(40));
  }
  return reqId == gActiveReqId;
}

// yedekCumle false: cevrimdisi cumle yok, KONUSMA_KESILDI doner (anons / selam kendisi karar verir).
static KonusmaSonuc speakAnswer(Answer &a, uint32_t reqId, bool yedekCumle) {
  if (reqId != gActiveReqId) {
    Serial.println("  [YZ] Gec gelen yanit yok sayildi (UI emniyet siniri asilmisti).");
    return KONUSMA_IPTAL;
  }

  if (a.real && a.parcali) {
    // Parca 0 ekrandan once iner. Kopru bekleyebilir; bu arada UI reqId'yi artirmis olabilir.
    size_t got = 0;
    bool more = false;
    uint32_t t1 = millis();
    bool ok = downloadSegment(a.audioId, 0, &got, &more, reqId);
    uint32_t segMs = millis() - t1;
    if (reqId != gActiveReqId) {
      Serial.println("  [YZ] Gec gelen yanit yok sayildi (UI emniyet siniri asilmisti).");
      return KONUSMA_IPTAL;
    }
    if (!ok) {
      if (!yedekCumle) return KONUSMA_KESILDI;
      makeOffline(a, "ses parcasi alinamadi");
    } else {
      xSemaphoreTake(xTextMutex, portMAX_DELAY);
      strncpy(gSharedEkran, a.ekran, sizeof(gSharedEkran) - 1);
      gSharedEkran[sizeof(gSharedEkran) - 1] = '\0';
      xSemaphoreGive(xTextMutex);
      // Hmm klibi ve oyun animasyonu beklenirken 1. parca da insin.
      // Onden indirme YALNIZ gPlayBuf2'ye yazar; calma hep gPlayBuf'tan. Boylece iptal edilen
      // cevabin yarim kalan indirmesi sonraki cevabin tamponuna asla dokunmaz.
      bool onde = more && onIndirBaslat(a.audioId, 1, gPlayBuf2, reqId);
      // Dolgu klip bitene kadar bekle; TALK yuzu hmm ustune binmesin.
      // Iptalde onden indirme beklenmez; kendi basina biter, o bitene kadar yenisi baslamaz (sirali iner).
      if (!ampSirasiGeldi(reqId) || !oyunAnimBekle(a, reqId)) {
        Serial.println("  [YZ] Gec gelen yanit yok sayildi (UI emniyet siniri asilmisti).");
        return KONUSMA_IPTAL;
      }
      sendEvt(EVT_TALK_START, (uint8_t)a.duygu, reqId);
      int n = 0;
      bool kesildi = false;          // sonraki parca alinamadi: cevap yarim
      bool sessizlikBorcu = false;   // son parca sessizliksiz bitti, ardi gelmedi
      for (;;) {
        Serial.printf("  [Kopru] parca %d: %u bayt (%lu ms bekleme)\r\n",
                      n, (unsigned)got, (unsigned long)segMs);
        sessizlikBorcu = playMonoRamAk(gPlayBuf, got / 2, reqId, onde);
        if (!more) break;
        if (reqId != gActiveReqId) break;
        n++;
        t1 = millis();
        bool parcaOk;
        if (onde) {
          parcaOk = onIndirBekle(&got, &more, reqId);
          // PSRAM ici kopya birkac ms; I2S DMA kuyrugu bu sureyi doldurur.
          if (parcaOk) memcpy(gPlayBuf, gPlayBuf2, got);
        } else {
          parcaOk = downloadSegment(a.audioId, n, &got, &more, reqId);
        }
        segMs = millis() - t1;
        onde = false;
        if (reqId != gActiveReqId) break;
        if (!parcaOk) {
          kesildi = true;
          Serial.printf("  [Kopru] parca %d alinamadi, cevap yarida kesildi\r\n", n);
          break;
        }
        if (more && reqId == gActiveReqId) onde = onIndirBaslat(a.audioId, n + 1, gPlayBuf2, reqId);
      }
      if (sessizlikBorcu) {
        // Normalde olmaz (sessizlik yalniz sonraki parca hazirken atlanir); iptal arada kalirsa kapat.
        ampLock();
        lipPublish(0.0f, LIP_GECIKME_MS + 16);
        if (reqId == gActiveReqId) flushAmpSilence(80);
        ampUnlock();
      }
      if (reqId != gActiveReqId) return KONUSMA_IPTAL;
      if (kesildi) {
        sendEvt(EVT_TALK_KESILDI, (uint8_t)DUYGU_NOTR, reqId);
        return KONUSMA_KESILDI;
      }
      sendEvtJ(EVT_TALK_DONE, (uint8_t)a.duygu, reqId, a.jest, a.devamDinle);
      return KONUSMA_TAMAM;
    }
  }

  if (!a.real && !yedekCumle) return KONUSMA_KESILDI;

  xSemaphoreTake(xTextMutex, portMAX_DELAY);
  strncpy(gSharedEkran, a.ekran, sizeof(gSharedEkran) - 1);
  gSharedEkran[sizeof(gSharedEkran) - 1] = '\0';
  xSemaphoreGive(xTextMutex);
  // Dolgu klip bitene kadar bekle; TALK yuzu hmm ustune binmesin.
  if (!ampSirasiGeldi(reqId) || !oyunAnimBekle(a, reqId)) {
    Serial.println("  [YZ] Gec gelen yanit yok sayildi (UI emniyet siniri asilmisti).");
    return KONUSMA_IPTAL;
  }
  sendEvt(EVT_TALK_START, (uint8_t)a.duygu, reqId);

  if (a.real) {
    if (a.pcmBytes >= 2) {
      playMonoRam(gPlayBuf, a.pcmBytes / 2, reqId);
    } else {
      sfxPlay(SFX_SHORT_BEEP);
      for (int w = 0; w < 30 && reqId == gActiveReqId; w++) vTaskDelay(pdMS_TO_TICKS(100));
    }
  } else {
    playPhrase(a.offlineIdx, reqId);
  }
  if (reqId != gActiveReqId) return KONUSMA_IPTAL;
  sendEvtJ(EVT_TALK_DONE, (uint8_t)a.duygu, reqId, a.real ? a.jest : (uint8_t)JEST_YOK,
           a.real && a.devamDinle);
  return a.real ? KONUSMA_TAMAM : KONUSMA_KESILDI;
}

// /mik'in eski olcegi: ham (>> MIC_HAM_SHIFT) * oldGain == >> gMicShift
static float micOldGain() {
  int sh = gMicShift - MIC_HAM_SHIFT;
  if (sh < 0) sh = 0;
  if (sh > 16) sh = 16;
  return 1.0f / (float)(1u << (unsigned)sh);
}

// Bos okumada dondurmeden bekle. I2S zaman asimi zaten bekler; bu yedektir.
static void micIdle() {
  vTaskDelay(pdMS_TO_TICKS(5));
}

// Ortak okuma: isinma atilir, DC filtresi uygulanir.
// gRecRaw varsa kirpmadan float; yoksa eski >> gMicShift + sert kirpma.
// stopOnRelease: buton yolu (gPttHeld). *released, dongu buton birakilinca bittiyse true.
// vad != NULL: sohbet modu. Konusma beklenir (onceki 300 ms tutulur), sustugunda biter.
// *karar: VAD_BITTI (kayit hazir) ya da VAD_VAZGEC (konusma yok / istek degisti).
#define OTO_ONCESI_ORNEK  4800u                // 300 ms: konusma basindan onceki pay
static size_t captureMic(size_t limit, uint32_t guardMs, bool stopOnRelease, bool *released,
                         Vad *vad, uint32_t reqId, VadKarar *karar) {
  if (released) *released = false;
  if (karar) *karar = VAD_VAZGEC;
  if (limit > REC_MAX_SAMPLES) limit = REC_MAX_SAMPLES;

  int32_t buf[256];
  size_t skipped = 0;
  int guard = 0;
  while (skipped < REC_SKIP_SAMPLES && guard < 40) {
    if ((stopOnRelease || vad) && reqId != gActiveReqId) return 0;
    if (stopOnRelease && !gPttHeld) return 0;
    size_t n = micI2S.readBytes((char *)buf, sizeof(buf)) / 4;
    if (n == 0) { guard++; micIdle(); continue; }
    skipped += n;
  }

  if (skipped < REC_SKIP_SAMPLES) return 0;
  if (vad) vadBaslat(*vad, millis());
  size_t count = 0;
  float px = 0.0f, py = 0.0f;
  bool first = true;
  bool useRaw = (gRecRaw != NULL);
  uint32_t t0 = millis();
  while (count < limit && (millis() - t0) < guardMs) {
    if (stopOnRelease && !gPttHeld) {
      if (released) *released = true;
      gBirakildiMs = millis();
      break;
    }
    if ((vad || stopOnRelease) && reqId != gActiveReqId) {
      if (karar) *karar = VAD_VAZGEC;
      break;
    }
    size_t n = micI2S.readBytes((char *)buf, sizeof(buf)) / 4;
    if (n == 0) { micIdle(); continue; }
    // Tik ve eski ornekler bitti. Ilk kullanilabilir blok artik elimizde.
    if (stopOnRelease && count == 0) {
      if (!gPttHeld || reqId != gActiveReqId) return 0;
      sendEvt(EVT_REC_START, 0, reqId);
    }
    float parcaSq = 0.0f;
    size_t parcaN = 0;
    for (size_t i = 0; i < n && count < limit; i++) {
      float x = (float)(buf[i] >> (useRaw ? MIC_HAM_SHIFT : gMicShift));
      if (first) { px = x; first = false; }
      float y = x - px + 0.995f * py;          // DC cikaran yuksek geciren filtre
      px = x;
      py = y;
      parcaSq += y * y;
      parcaN++;
      if (useRaw) {
        gRecRaw[count++] = y;
      } else {
        if (y > 32767.0f) y = 32767.0f;
        if (y < -32768.0f) y = -32768.0f;
        gRecBuf[count++] = (int16_t)y;
      }
    }
    // Dinlerken goz tepkisi: eski /mik olcegine cevir (konusma ~ -25..-10 dBFS), 0..1
    if (parcaN > 0) {
      float rms = sqrtf(parcaSq / (float)parcaN) * (useRaw ? micOldGain() : 1.0f);
      float lv = 0.0f;
      if (rms > 1.0f) {
        lv = (20.0f * log10f(rms / 32768.0f) + 45.0f) / 30.0f;
        if (lv < 0.0f) lv = 0.0f;
        if (lv > 1.0f) lv = 1.0f;
      }
      gMikSeviye = lv;
      if (vad) {
        float db = rms > 1.0f ? 20.0f * log10f(rms / 32768.0f) : -90.0f;
        bool tabanHazirdi = vad->tabanHazir;
        VadKarar k = vadGuncelle(*vad, db, millis());
        if (!tabanHazirdi && vad->tabanHazir) sendEvt(EVT_REC_START, 0, reqId);
        if (k == VAD_BEKLIYOR && count >= 2u * OTO_ONCESI_ORNEK) {
          // Konusma yok: yalniz son 300 ms kalsin (6 sn tavani konusmaya kalsin)
          if (useRaw) memmove(gRecRaw, gRecRaw + (count - OTO_ONCESI_ORNEK), OTO_ONCESI_ORNEK * sizeof(float));
          else memmove(gRecBuf, gRecBuf + (count - OTO_ONCESI_ORNEK), OTO_ONCESI_ORNEK * sizeof(int16_t));
          count = OTO_ONCESI_ORNEK;
        }
        if (k == VAD_BITTI || k == VAD_VAZGEC) {
          if (karar) *karar = k;
          break;
        }
        if (k == VAD_KONUSUYOR && karar) *karar = VAD_KONUSUYOR;
      }
    }
  }
  if (vad && karar && *karar == VAD_KONUSUYOR) *karar = VAD_BITTI;   // 6 sn tavani doldu
  gMikSeviye = 0.0f;
  return count;
}

// Kazanc sonrasi en sessiz 100 ms pencerenin RMS'i (dBFS).
static float noiseFloorDbfs(size_t count) {
  if (count == 0 || !gRecBuf) return -99.0f;
  size_t win = (size_t)((100u * (uint32_t)AUDIO_RATE) / 1000u);
  if (win < 1) win = 1;
  if (win > count) win = count;
  int64_t sq = 0;
  for (size_t i = 0; i < win; i++) {
    int32_t s = gRecBuf[i];
    sq += (int64_t)s * (int64_t)s;
  }
  int64_t best = sq;
  for (size_t i = win; i < count; i++) {
    int32_t add = gRecBuf[i];
    int32_t sub = gRecBuf[i - win];
    sq += (int64_t)add * (int64_t)add - (int64_t)sub * (int64_t)sub;
    if (sq < best) best = sq;
  }
  if (best < 0) best = 0;
  float rms = (float)sqrt((double)best / (double)win);
  return rms > 0.5f ? 20.0f * log10f(rms / 32768.0f) : -99.0f;
}

// Kirp (istege bagli), seviyele, gRecBuf'a yaz, tek satir log.
// doTrim: buton birakildi. atLimit: 6 sn ornek tavani (kirpma yok, "[6 sn siniri]").
static size_t finishMic(size_t count, bool doTrim, bool atLimit, bool withNoise) {
  if (count > REC_MAX_SAMPLES) count = REC_MAX_SAMPLES;
  if (doTrim && !atLimit) {
    size_t trim = (size_t)(((uint32_t)REC_TAIL_TRIM_MS * (uint32_t)AUDIO_RATE) / 1000u);
    if (trim > 0 && count >= (size_t)REC_MIN_SAMPLES + trim) count -= trim;
  }

  float oldGain = micOldGain();
  float gain = oldGain;
  float hamAmp = 0.0f;
  int peak = 0;
  double sq = 0.0;

  if (gRecRaw) {
    float rawPeak = 0.0f;
    for (size_t i = 0; i < count; i++) {
      float a = gRecRaw[i];
      if (a < 0.0f) a = -a;
      if (a > rawPeak) rawPeak = a;
    }
    float maxGain = oldGain * MIC_OTO_EK_KAT;
    float target = 32767.0f * powf(10.0f, -3.0f / 20.0f);   // tepe -3 dBFS
    if (rawPeak > 0.0f) {
      gain = target / rawPeak;
      if (gain > maxGain) gain = maxGain;
    }
    hamAmp = rawPeak * oldGain;
    for (size_t i = 0; i < count; i++) {
      float s = gRecRaw[i] * gain;
      if (s > 32767.0f) s = 32767.0f;
      if (s < -32768.0f) s = -32768.0f;
      int32_t r = (int32_t)lroundf(s);
      if (r > 32767) r = 32767;
      if (r < -32768) r = -32768;
      int16_t sample = (int16_t)r;
      gRecBuf[i] = sample;
      int a = sample < 0 ? -(int)sample : (int)sample;
      if (a > peak) peak = a;
      sq += (double)sample * (double)sample;
    }
  } else {
    for (size_t i = 0; i < count; i++) {
      int16_t sample = gRecBuf[i];
      int a = sample < 0 ? -(int)sample : (int)sample;
      if (a > peak) peak = a;
      sq += (double)sample * (double)sample;
    }
    hamAmp = (float)peak;
    gain = oldGain;
  }

  float dur = (float)count / (float)AUDIO_RATE;
  float rms = count ? (float)sqrt(sq / (double)count) : 0.0f;
  float hamDb = hamAmp > 0.0f ? 20.0f * log10f(hamAmp / 32768.0f) : -99.0f;
  float pk = peak > 0 ? 20.0f * log10f((float)peak / 32768.0f) : -99.0f;
  float rd = rms > 0.5f ? 20.0f * log10f(rms / 32768.0f) : -99.0f;
  float gainDb = (oldGain > 0.0f && gain > 0.0f) ? 20.0f * log10f(gain / oldGain) : 0.0f;
  if (withNoise) {
    float taban = noiseFloorDbfs(count);
    Serial.printf("[Kayit] %.2f sn, %u bayt, ham tepe %.1f dBFS, kazanc %+.1f dB, tepe %.1f dBFS, RMS %.1f dBFS, gurultu tabani %.1f dBFS (shift=%d)%s\r\n",
                  dur, (unsigned)(count * 2), hamDb, gainDb, pk, rd, taban, gMicShift,
                  atLimit ? " [6 sn siniri]" : "");
  } else {
    Serial.printf("[Kayit] %.2f sn, %u bayt, ham tepe %.1f dBFS, kazanc %+.1f dB, tepe %.1f dBFS, RMS %.1f dBFS (shift=%d)%s\r\n",
                  dur, (unsigned)(count * 2), hamDb, gainDb, pk, rd, gMicShift,
                  atLimit ? " [6 sn siniri]" : "");
  }
  return count;
}

// Liste zaferi: cevap bittikten sonra kutlama arpeji + UI'ye kalp goz olayi
static void kutlamaYap(const Answer &a, uint32_t reqId) {
  if (!a.real || !a.kutlama || reqId != gActiveReqId) return;
  Serial.println("[Kutlama] yapilacak tamamlandi");
  sendEvt(EVT_KUTLAMA, 0, reqId);       // sesten once: arpej 490 ms surer, butonsuz dinleme 350 ms'de baslar
  sfxPlay(SFX_KUTLAMA);
  tatliSesIste(KLIP_KUTLA);             // kuyruk doluysa arpej yeter
}

// Cevap bittikten sonra melodi: UI dans yuzu gosterir. Buton 1 (istek degisirse) keser.
static void melodiCal(const Answer &a, uint32_t reqId) {
  if (!a.real || a.melodi == MELODI_YOK || !gAmpOk || reqId != gActiveReqId) return;
  size_t adet = 0;
  const Nota *t = melodiTablo(a.melodi, &adet);
  if (!t || adet == 0) return;
  Serial.printf("[Melodi] %u (%lu ms)\r\n", (unsigned)a.melodi, (unsigned long)melodiSureMs(a.melodi));
  sendEvt(EVT_DANS, a.melodi, reqId);
  const float genlik = (a.melodi == MELODI_NINNI) ? 3200.0f : 4500.0f;
  ampLock();
  float ph = 0.0f;
  for (size_t i = 0; i < adet && reqId == gActiveReqId; i++) {
    int ms = t[i].ms;
    if (t[i].f == 0) { silenceSeg(ms); continue; }
    int calan = ms * 88 / 100;
    toneSeg(t[i].f, t[i].f, calan, genlik, ph);
    silenceSeg(ms - calan);
  }
  flushAmpSilence(60);
  ampUnlock();
}

// bas-konus kaydi
static void doRecord(const NetCmd &c) {
  if (c.reqId != gActiveReqId) return;
  if (!gPttHeld) {
    gBirakildiMs = 0;
    Serial.println("[Kayit] baslamadan birakildi -> atlandi");
    return;
  }
  gBirakildiMs = 0;
  gIlkYanitMs = 0;
  if (!gMicOk) {
    Serial.println("[Kayit] mikrofon yok");
    sfxPlay(SFX_SHORT_BEEP);
    sendEvt(EVT_REC_SHORT, 0, c.reqId);
    return;
  }
  sfxPlay(SFX_REC_START);
  bool released = false;
  size_t count = captureMic(REC_MAX_SAMPLES, 7000, true, &released, NULL, c.reqId, NULL);
  if (!count) {
    gBirakildiMs = 0;
    Serial.println("[Kayit] kullanilabilir ornek gelmeden bitti");
    return;
  }
  bool atLimit = (count >= REC_MAX_SAMPLES);
  count = finishMic(count, released, atLimit, false);

  if (c.reqId != gActiveReqId) {
    gBirakildiMs = 0;
    Serial.println("[Kayit] iptal (UI durum degistirdi)");
    return;
  }
  if (count < REC_MIN_SAMPLES) {
    gBirakildiMs = 0;
    Serial.println("[Kayit] cok kisa (<0,5 sn) -> soru gonderilmedi");
    if (c.reqId != gActiveReqId) return;
    // Amfi bosta ise "duyamadim" cumlesi (konusma yuzu). Doluysa kisa bip.
    if (gAmpOk && ampMusait()) {
      xSemaphoreTake(xTextMutex, portMAX_DELAY);
      strncpy(gSharedEkran, "Seni duyamadim, bir daha soyler misin?", sizeof(gSharedEkran) - 1);
      gSharedEkran[sizeof(gSharedEkran) - 1] = '\0';
      xSemaphoreGive(xTextMutex);
      sendEvt(EVT_TALK_START, (uint8_t)DUYGU_NOTR, c.reqId);
      playPhrase(PHRASE_IDX_DUYAMADIM, c.reqId);
      if (c.reqId == gActiveReqId) sendEvt(EVT_TALK_DONE, (uint8_t)DUYGU_NOTR, c.reqId);
    } else {
      sfxPlay(SFX_SHORT_BEEP);
      sendEvt(EVT_REC_SHORT, 0, c.reqId);
    }
    return;
  }
  sendEvt(EVT_THINKING, 0, c.reqId);
  Answer a{};
  bridgeAsk(true, NULL, count * 2, c.m, c.e, c.s, c.h, c.i, c.tempC, c.reqId, a);
  KonusmaSonuc ks = speakAnswer(a, c.reqId, true);
  gBirakildiMs = 0;
  if (ks == KONUSMA_TAMAM) {
    kutlamaYap(a, c.reqId);
    melodiCal(a, c.reqId);
  }
}

// Sohbet modu: robot soruyla bitirdi, buton beklemeden dinler.
// Konusma gelmezse sessizce bosa doner (EVT_REC_SHORT, "duyamadim" yok).
static void doRecordOto(const NetCmd &c) {
  if (c.reqId != gActiveReqId) return;
  if (!gMicOk) {
    sendEvt(EVT_REC_SHORT, 0, c.reqId);
    return;
  }
  sfxPlay(SFX_DINLE);
  if (c.reqId != gActiveReqId) return;
  Vad v;
  VadKarar karar = VAD_VAZGEC;
  size_t count = captureMic(REC_MAX_SAMPLES, VAD_BEKLE_MS + VAD_EN_UZUN_MS + 1000u, false, NULL,
                            &v, c.reqId, &karar);
  if (c.reqId != gActiveReqId) {
    Serial.println("[Sohbet] dinleme birakildi (buton / dokunus)");
    return;
  }
  if (karar != VAD_BITTI || count < REC_MIN_SAMPLES) {
    Serial.println("[Sohbet] konusma gelmedi -> bosta");
    sendEvt(EVT_REC_SHORT, 0, c.reqId);
    return;
  }
  // Sondaki sessizligin cogu atilir (900 ms -> ~250 ms)
  size_t kes = (size_t)(((uint32_t)(VAD_SUS_MS - 250u) * (uint32_t)AUDIO_RATE) / 1000u);
  bool atLimit = (count >= REC_MAX_SAMPLES);
  if (!atLimit && count >= (size_t)REC_MIN_SAMPLES + kes) count -= kes;
  Serial.println("[Sohbet] butonsuz kayit tamam");
  count = finishMic(count, false, atLimit, false);
  sendEvt(EVT_THINKING, 0, c.reqId);
  Answer a{};
  gOtoIstek = true;
  bridgeAsk(true, NULL, count * 2, c.m, c.e, c.s, c.h, c.i, c.tempC, c.reqId, a);
  gOtoIstek = false;
  if (a.sessiz) {
    sendEvt(EVT_SESSIZ, 0, c.reqId);
    return;
  }
  KonusmaSonuc ks = speakAnswer(a, c.reqId, true);
  if (ks == KONUSMA_TAMAM) {
    kutlamaYap(a, c.reqId);
    melodiCal(a, c.reqId);
  }
}

// /mikolc: N sn olcum. Tik yok, UI yok, kopru yok. Ayni isleme.
static void doMicOlc(const NetCmd &c) {
  PitircikState st = gState;
  if (st != ST_IDLE && st != ST_HAPPY && st != ST_SLEEPY) {
    Serial.println("simdi olmaz");
    return;
  }
  if (!gMicOk) {
    Serial.println("[Kayit] mikrofon yok");
    return;
  }
  unsigned sec = c.arg;
  if (sec < 1) sec = 1;
  if (sec > 6) sec = 6;
  size_t limit = (size_t)sec * (size_t)AUDIO_RATE;
  uint32_t guardMs = sec * 1000u + 1000u;
  size_t count = captureMic(limit, guardMs, false, NULL, NULL, 0, NULL);
  finishMic(count, false, false, true);
}

// metin NULL: govdesiz POST (/selam). Aksi halde {"metin":...} (/soyle).
// Basarisiz olursa cevrimdisi cumle URETMEZ.
static bool kopruKonus(const char *path, const char *metin, const NetCmd &c, Answer &a) {
  if (gForceOffline || WiFi.status() != WL_CONNECTED || !bridgeConfigured()) return false;
  if (gNabizKimlikHata) return false;   // imzasi tutmayan kopruye metin gonderme, sesini calma (bridgeAsk ile ayni)
  if (!gBridgeOk && !bridgePing()) return false;

  char url[96];
  bridgeUrl(path, url, sizeof(url));
  WiFiClient client;
  HTTPClient http;
  http.setReuse(false);
  http.setConnectTimeout(5000);
  http.setTimeout(25000);
  if (!http.begin(client, url)) return false;
  addCommonHeaders(http, c.m, c.e, c.s, c.h, c.i, c.tempC);
  http.addHeader("X-Parcali", "1");

  uint32_t t0 = millis();
  int code;
  if (metin) {
    http.addHeader("Content-Type", "application/json");
    JsonDocument rq;
    rq["metin"] = metin;
    String payload;
    serializeJson(rq, payload);
    code = http.POST(payload);
  } else {
    uint8_t bos = 0;
    code = http.POST(&bos, 0);
  }
  uint32_t ms = millis() - t0;
  if (code != 200) {
    Serial.printf("[Kopru] %s HTTP %d\r\n", path, code);
    if (code < 0) gBridgeOk = false;
    http.end();
    return false;
  }
  String body = http.getString();
  http.end();
  // eylemler okunur, uygulanmaz
  return kopruGovdeUygula(body, a, false, false, ms, c.reqId) == KOPRU_TAMAM;
}

static void doAskText(const NetCmd &c) {
  Answer a{};
  // Telefondan gelen soru: "robot aldi" onayi cevap/sarki bitmeden telefona ulassin (tek kisa nabiz).
  if (c.arg == 1) uzakOnayiGonder(c.reqId);
  if (c.reqId != gActiveReqId) return;
  bridgeAsk(false, c.text, 0, c.m, c.e, c.s, c.h, c.i, c.tempC, c.reqId, a);
  if (c.reqId != gActiveReqId) return;
  // Cevaptan once ek nabiz yok: zayif agda cevabi 1,5 sn'ye kadar geciktiriyordu.
  KonusmaSonuc ks = speakAnswer(a, c.reqId, true);
  if (ks == KONUSMA_TAMAM) {
    kutlamaYap(a, c.reqId);
    melodiCal(a, c.reqId);
  }
}

// Chime, sonra /soyle, sonra mevcut konusma yolu. Kopru yoksa UI metni gosterir.
static void doSoyle(const NetCmd &c) {
  if (c.reqId != gActiveReqId) return;
  struct GeceMuafKapsam {
    bool aktif;
    explicit GeceMuafKapsam(bool a) : aktif(a) { if (aktif) gGeceMuaf = true; }
    ~GeceMuafKapsam() { if (aktif) gGeceMuaf = false; }
  } muaf(c.arg == 1);                    // alarm uyandirmali: gece de tam ses
  if (c.arg == 2) uzakOnayiGonder(c.reqId);   // telefondan soyletme: onay hemen ulassin
  if (c.reqId != gActiveReqId) return;
  sfxPlay(SFX_ALARM);
  if (c.reqId != gActiveReqId) return;
  Answer a;
  memset(&a, 0, sizeof(a));
  bool ok = kopruKonus("/soyle", c.text, c, a);
  if (c.reqId != gActiveReqId) return;
  KonusmaSonuc ks = ok ? speakAnswer(a, c.reqId, false) : KONUSMA_KESILDI;
  if (c.reqId != gActiveReqId) return;
  if (ks == KONUSMA_KESILDI) {
    sendEvt(EVT_ANONS_YOK, 0, c.reqId);
  }
}

// Acilista bir kez. Olmazsa bugunku acilis cumlesi (melodi + flash).
static void doSelam(const NetCmd &c) {
  if (c.reqId != gActiveReqId) return;
  Answer a;
  memset(&a, 0, sizeof(a));
  Serial.printf("[Selam] kopru\r\n");
  bool ok = kopruKonus("/selam", NULL, c, a);
  if (c.reqId != gActiveReqId) return;
  if (ok) {
    KonusmaSonuc ks = speakAnswer(a, c.reqId, false);
    if (ks == KONUSMA_TAMAM || ks == KONUSMA_IPTAL) return;
    if (gState != ST_THINKING) return;   // ilk parca calip yarida kesildiyse yuz IDLE'a doner; ikinci selam calma
  }
  if (c.reqId != gActiveReqId) return;
  Serial.printf("[Selam] olmadi, acilis cumlesi\r\n");
  sendEvt(EVT_SELAM_OLMADI, 0, c.reqId);
  sfxPlay(SFX_BOOT);
  playPhrase(PHRASE_IDX_ACILIS, c.reqId);
}

static void alarmDene(uint32_t now) {
  if (!gAlarm.olay[0]) return;
  if ((int32_t)(now - gAlarm.sonMs) >= 0) { gAlarm = {}; return; }
  if ((int32_t)(now - gAlarm.baslaMs) < 0 || !gAmpOk || !ampMusait() || gPttHeld ||
      uxQueueMessagesWaiting(qCmd) != 0 ||
      gState == ST_LISTENING || gState == ST_THINKING || gState == ST_TALKING) return;

  // Zilden once kalici olay kaydi: reset olursa ikinci bir zil calmaz.
  Preferences alarmPrefs;
  if (!alarmPrefs.begin("alarm", false)) return;
  size_t yazilan = alarmPrefs.putString("son", gAlarm.olay);
  alarmPrefs.end();
  if (!yazilan) return;
  memcpy(gAlarmDenendi, gAlarm.olay, sizeof(gAlarmDenendi));
  xSemaphoreTake(xTextMutex, portMAX_DELAY);
  metinKopya(gAlarmSaat, sizeof(gAlarmSaat), gAlarm.saat);
  // Eski kopru metin yollamaz: genel cumle.
  metinKopya(gAlarmMetin, sizeof(gAlarmMetin), gAlarm.metin[0] ? gAlarm.metin : "Alarm zamanı geldi!");
  xSemaphoreGive(xTextMutex);
  gAlarm = {};
  // UI zili tekrarlar (Buton 1, MOD ya da dokunus susturur; en fazla ALARM_ZIL_MS), sonra mesaji soyletir.
  NetEvt ev{};
  ev.type = EVT_KALICI_ALARM;
  if (xQueueSend(qEvt, &ev, pdMS_TO_TICKS(500)) != pdTRUE) {
    gGeceMuaf = true;                     // olay kuyrugu doluysa en azindan bir kez cal
    sfxPlay(SFX_ALARM);
    gGeceMuaf = false;
  }
  memcpy(gAlarmCaldi, gAlarmDenendi, sizeof(gAlarmCaldi));
  erkenNabizIste();
}

static void netTask(void *pv) {
  (void)pv;
  // acilis: Wi-Fi + ping (en fazla ~12 sn), sonra UI'ye haber
  if (wifiBegin()) {
    bool ok = waitWifi(10000);
    if (ok) {
      Serial.printf("[Ag] Wi-Fi baglandi (IP %s, RSSI %d dBm)\r\n",
                    WiFi.localIP().toString().c_str(), WiFi.RSSI());
      bridgePing();
    } else {
      Serial.println("[Ag] Wi-Fi baglanamadi -> cevrimdisi modda aciliyor (kopuk kalirsa reconnect)");
    }
  } else {
    Serial.println("[Ag] Wi-Fi bilgisi yok (/ssid ve /sifre ile girin) -> cevrimdisi mod");
  }
  gBootNetDone = true;

  uint32_t lastRetry = millis();
  uint32_t wifiKotuBas = 0;
  uint32_t sonNabiz = millis() - NABIZ_YAVAS_MS;
  bool wasConnected = (WiFi.status() == WL_CONNECTED);
  alkisTamSifirla(gAlkis, millis());
  gAlkisAktif = false;
  NetCmd cmd;
  for (;;) {
    bool conn = (WiFi.status() == WL_CONNECTED);
    bool agIsi = false;
    if (conn != wasConnected) {
      wasConnected = conn;
      if (conn) {
        Serial.printf("[Ag] Wi-Fi baglandi (IP %s, RSSI %d dBm)\r\n",
                      WiFi.localIP().toString().c_str(), WiFi.RSSI());
        bridgePing();
        sonNabiz = millis() - NABIZ_YAVAS_MS;
        agIsi = true;
      } else { Serial.println("[Ag] Wi-Fi koptu"); gBridgeOk = false; }
    }
    if (gWifiReconfig) {
      gWifiReconfig = false;
      if (wifiBegin()) Serial.println("[Ag] Wi-Fi yeniden kuruluyor...");
      lastRetry = millis();
      wifiKotuBas = 0;
      agIsi = true;
    }
    // auto-reconnect acikken surucu hala deniyorsa begin() yok.
    // Yalniz kalici kopuk durumlarda, 20 sn sonra, en fazla 30 sn'de bir reconnect.
    {
      wl_status_t wst = WiFi.status();
      if (gWifiBasladi && wifiKotuDurum(wst)) {
        if (wifiKotuBas == 0) wifiKotuBas = millis();
        if ((uint32_t)(millis() - wifiKotuBas) > WIFI_KOTU_MS
            && (uint32_t)(millis() - lastRetry) >= WIFI_RETRY_MS) {
          lastRetry = millis();
          WiFi.reconnect();
          Serial.println("[Ag] Wi-Fi yeniden deneniyor...");
        }
      } else {
        wifiKotuBas = 0;
      }
    }

    uint32_t simdi = millis();
    alarmDene(simdi);
    uint32_t istek = gNabizIste;
    bool erken = istek != 0 && (int32_t)(simdi - istek) >= 0;
    // Yerel kumanda, yapay zeka cevrimdisi modundayken de normal aralikta calisir.
    // Ikinci alkisi HTTP ile bolme.
    // Telefon kapaliyken ve bekleyen is yokken seyrek; durum degisince yine erken nabiz gider.
    uint32_t aralik = !conn ? NABIZ_YAVAS_MS : (gUygulamaAktif ? NABIZ_MS : NABIZ_BOS_MS);
    bool alkisBekliyor = gAlkisAktif && alkisIkinciBekliyor(gAlkis, simdi);
    // Buton basiliyken ya da komut beklerken nabiz baslatma: kayit/cevap bir HTTP turu beklemesin.
    // Takili kalan buton telefonda robotu cevrimdisi gostermesin diye en fazla 7 sn.
    static uint32_t pttBasMs = 0;
    if (!gPttHeld) pttBasMs = 0;
    else if (pttBasMs == 0) pttBasMs = simdi | 1u;
    bool pttTaze = gPttHeld && (uint32_t)(simdi - pttBasMs) < 7000u;
    bool komutSirada = pttTaze || uxQueueMessagesWaiting(qCmd) > 0;
    if (!agIsi && !alkisBekliyor && !komutSirada && (erken || (uint32_t)(simdi - sonNabiz) >= aralik)) {
      if (erken) gNabizIste = 0;
      robotNabiz();
      sonNabiz = millis();
    }

    bool alkisUygun = gAlkisAcik && gMicOk && gBootNetDone
                      && (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY)
                      && !gTepkiCal && ampMusait()
                      && (uint32_t)(millis() - gAmpSonBitisMs) >= 600u
                      && uxQueueMessagesWaiting(qCmd) == 0
                      && uxQueueMessagesWaiting(qHmm) == 0;
    TickType_t bekleTick = pdMS_TO_TICKS(200);
    if (alkisUygun) {
      if (!gAlkisAktif) {
        alkisDevamBaslat(gAlkis, millis());
        gAlkisAktif = true;
      }
      float oldGain = micOldGain();
      for (int kare = 0; kare < 10; kare++) {
        if (!gAlkisAcik || gTepkiCal || !ampMusait()
            || (gState != ST_IDLE && gState != ST_HAPPY && gState != ST_SLEEPY)
            || uxQueueMessagesWaiting(qCmd) > 0 || uxQueueMessagesWaiting(qHmm) > 0) {
          gAlkisAktif = false;
          break;
        }
        size_t n = micI2S.readBytes((char *)gAlkisBuf, sizeof(gAlkisBuf)) / 4;
        if (n == 0) { micIdle(); break; }
        float tepe = 0.0f;
        double sq = 0.0;
        for (size_t i = 0; i < n; i++) {
          float x = (float)(gAlkisBuf[i] >> MIC_HAM_SHIFT);
          if (gAlkis.ilkOrnek) { gAlkis.px = x; gAlkis.ilkOrnek = false; }
          float y = x - gAlkis.px + 0.995f * gAlkis.py;
          gAlkis.px = x;
          gAlkis.py = y;
          float a = fabsf(y) * oldGain;
          if (a > tepe) tepe = a;
          sq += (double)a * (double)a;
        }
        float rms = (float)sqrt(sq / (double)n);
        float tepeDb = (tepe > 1.0f) ? 20.0f * log10f(tepe / 32768.0f) : -90.0f;
        float rmsDb = (rms > 1.0f) ? 20.0f * log10f(rms / 32768.0f) : -90.0f;
        float sivri = (rms > 1.0f) ? (tepe / rms) : 1.0f;
        AlkisOlay ao = alkisGuncelle(gAlkis, tepeDb, rmsDb, sivri, millis(), gState == ST_IDLE);
        if (ao == ALKIS_CIFT) {
          sendEvt(EVT_ALKIS, 0, 0);
          gAlkisAktif = false;
          break;
        }
        if (ao == ALKIS_IRKILME) {
          sendEvt(EVT_IRKILME, 0, 0);
          gAlkisAktif = false;
          break;
        }
      }
      bekleTick = 0;
    } else {
      gAlkisAktif = false;
    }

    if (xQueueReceive(qCmd, &cmd, bekleTick) == pdTRUE) {
      switch (cmd.type) {
        case CMD_REC:        doRecord(cmd); break;
        case CMD_REC_OTO:    doRecordOto(cmd); break;
        case CMD_ASK_TEXT:   doAskText(cmd); break;
        case CMD_SFX:
          // Tepki klibi calarken bip bekletilmez: ag gorevi klip boyunca durur, bip de gec calardi.
          if (ampMusait()) sfxPlay(cmd.arg);
          break;
        case CMD_ALARM_ZIL:
          if (cmd.reqId != gActiveReqId) break;
          gGeceMuaf = true;                  // alarm gece de tam ses
          sfxPlay(SFX_ALARM);
          vTaskDelay(pdMS_TO_TICKS(120));
          if (cmd.reqId == gActiveReqId) sfxPlay(SFX_ALARM);
          gGeceMuaf = false;
          break;
        case CMD_SOYLE:      doSoyle(cmd); break;
        case CMD_SELAM:      doSelam(cmd); break;
        case CMD_MELODI: {
          bool hazir = cmd.reqId == gActiveReqId && !gPttHeld && gAmpOk && ampMusait() &&
                       gState != ST_LISTENING && gState != ST_THINKING && gState != ST_TALKING;
          teslimOnayla(cmd.teslimId, hazir);
          if (!hazir) break;
          if (onayBekliyor()) robotNabiz();     // calarken nabiz yok: onay sarkinin bitmesini beklemesin
          Answer melodi{};
          melodi.real = true;
          melodi.melodi = cmd.arg;
          melodiCal(melodi, cmd.reqId);
          break;
        }
        case CMD_OPENING:
          if (cmd.reqId != gActiveReqId) break;
          xSemaphoreTake(xTextMutex, portMAX_DELAY);
          strncpy(gSharedEkran, "Merhaba, ben Pitircik!", sizeof(gSharedEkran) - 1);
          gSharedEkran[sizeof(gSharedEkran) - 1] = '\0';
          xSemaphoreGive(xTextMutex);
          sendEvt(EVT_TALK_START, (uint8_t)DUYGU_NOTR, cmd.reqId);
          sfxPlay(SFX_BOOT);
          if (cmd.reqId == gActiveReqId) playPhrase(PHRASE_IDX_ACILIS, cmd.reqId);
          if (cmd.reqId == gActiveReqId) sendEvt(EVT_TALK_DONE, (uint8_t)DUYGU_NOTR, cmd.reqId);
          break;
        case CMD_PLAY_PHRASE: {
          Answer a;
          a.real = false;
          a.parcali = false;
          a.duygu = DUYGU_NOTR;
          a.pcmBytes = 0;
          a.offlineIdx = cmd.arg;
          a.audioId[0] = '\0';
          a.ekran[0] = '\0';
          if (cmd.reqId == gActiveReqId) {
            sendEvt(EVT_TALK_START, 0, cmd.reqId);   // metin UI'de zaten gosteriliyor
            playPhrase(cmd.arg, cmd.reqId);
            if (cmd.reqId == gActiveReqId) sendEvt(EVT_TALK_DONE, 0, cmd.reqId);
          }
          break;
        }
        case CMD_RECONNECT:
          if (WiFi.status() != WL_CONNECTED) {
            WiFi.disconnect(false);
            vTaskDelay(pdMS_TO_TICKS(150));
            wifiBegin();
            waitWifi(10000);
          }
          bridgePing();
          sonNabiz = millis() - NABIZ_YAVAS_MS;
          break;
        case CMD_MIC_OLC:    doMicOlc(cmd); break;
      }
    }
  }
}

// ============================================================================
//  UI (Core 1): ekran, sensorler, durum makinesi, seri komutlar
// ============================================================================

// Konusma yuzu (yazi kapali). Dudak seviyesi ~80 ms gecikmeli.
static float gTalkSmooth = 0.0f;
static bool gTalkOpen = false;
static uint32_t gBlinkEnd = 0;
static uint32_t gNextBlink = 0;

static void talkFaceReset() {
  gTalkSmooth = 0.0f;
  gTalkOpen = false;
  gBlinkEnd = 0;
  gNextBlink = 0;
}

static void drawTalkFace(DuyguTipi emo, uint32_t now) {
  if (!gOledOk) return;

  float target = lipRead(now);
  float k = (target > gTalkSmooth) ? 0.6f : 0.25f;   // saldiri / birakis
  gTalkSmooth += (target - gTalkSmooth) * k;
  if (gTalkSmooth < 0.0f) gTalkSmooth = 0.0f;
  if (gTalkSmooth > 1.0f) gTalkSmooth = 1.0f;
  float lv = gTalkSmooth;

  if (gTalkOpen) {
    if (lv < 0.05f) gTalkOpen = false;
  } else if (lv > 0.10f) {
    gTalkOpen = true;
  }

  if (gNextBlink == 0) gNextBlink = now + 2500u + (esp_random() % 2001u);
  bool blinking = false;
  if (gBlinkEnd != 0 && (int32_t)(now - gBlinkEnd) < 0) {
    blinking = true;
  } else {
    gBlinkEnd = 0;
    if ((int32_t)(now - gNextBlink) >= 0) {
      gBlinkEnd = now + 120u;
      gNextBlink = now + 2500u + (esp_random() % 2001u);
      blinking = true;
    }
  }

  display.clearDisplay();

  const int ew = 30;
  const int ehFull = 22;
  const int exL = 22;
  const int exR = 76;
  int eh = blinking ? 3 : ehFull;
  int ey = blinking ? (6 + (ehFull - 3) / 2) : 6;
  int er = (eh < 8) ? 1 : 7;
  display.fillRoundRect(exL, ey, ew, eh, er, SSD1306_WHITE);
  display.fillRoundRect(exR, ey, ew, eh, er, SSD1306_WHITE);

  if (!blinking && emo == DUYGU_MUTLU) {
    // alt kapak: gozun altini siyaha boya
    display.fillRoundRect(exL - 1, ey + 13, ew + 2, 14, 6, SSD1306_BLACK);
    display.fillRoundRect(exR - 1, ey + 13, ew + 2, 14, 6, SSD1306_BLACK);
  } else if (!blinking && emo == DUYGU_UZGUN) {
    // dis ust koseler
    display.fillTriangle(exL, ey, exL + 14, ey, exL, ey + 11, SSD1306_BLACK);
    display.fillTriangle(exR + ew - 1, ey, exR + ew - 15, ey, exR + ew - 1, ey + 11, SSD1306_BLACK);
  }

  const int my = 47;
  if (emo == DUYGU_SASKIN) {
    int rad = 4 + (int)(lv * 8.0f + 0.5f);
    if (rad > 12) rad = 12;
    display.fillCircle(64, my, rad, SSD1306_WHITE);
    int hole = rad - 3;
    if (hole < 1) hole = 1;
    display.fillCircle(64, my, hole, SSD1306_BLACK);
  } else if (!gTalkOpen && emo == DUYGU_MUTLU) {
    display.drawLine(46, 44, 56, 49, SSD1306_WHITE);
    display.drawLine(56, 49, 72, 49, SSD1306_WHITE);
    display.drawLine(72, 49, 82, 44, SSD1306_WHITE);
    display.drawLine(46, 45, 56, 50, SSD1306_WHITE);
    display.drawLine(56, 50, 72, 50, SSD1306_WHITE);
    display.drawLine(72, 50, 82, 45, SSD1306_WHITE);
  } else if (!gTalkOpen && emo == DUYGU_UZGUN) {
    display.drawLine(46, 50, 56, 45, SSD1306_WHITE);
    display.drawLine(56, 45, 72, 45, SSD1306_WHITE);
    display.drawLine(72, 45, 82, 50, SSD1306_WHITE);
    display.drawLine(46, 51, 56, 46, SSD1306_WHITE);
    display.drawLine(56, 46, 72, 46, SSD1306_WHITE);
    display.drawLine(72, 46, 82, 51, SSD1306_WHITE);
  } else if (!gTalkOpen) {
    display.fillRect(48, my - 1, 32, 3, SSD1306_WHITE);
  } else {
    int h = 3 + (int)(lv * 16.0f + 0.5f);
    int w = 34 + (int)(lv * 8.0f + 0.5f);
    int r = h / 2;
    if (r < 1) r = 1;
    display.fillRoundRect(64 - w / 2, my - h / 2, w, h, r, SSD1306_WHITE);
  }
  display.display();
}

// yazi ac: eski metin. yazi kapa: konusma yuzu. fresh: yeni cumle, agzi sifirla.
static void showTalk(const char *text, DuyguTipi emo, uint32_t now, bool fresh) {
  if (!gOledOk) return;
  if (gKonusmaYazi) drawTalkScreen(text);
  else {
    if (fresh) talkFaceReset();
    drawTalkFace(emo, now);
  }
}

// Dusunurken kademeli dolgu sozu (insan gibi):
//  - 4 sn: kisa "hmm" — ama seri sohbette (son cevaptan 45 sn icinde) hic, 90 sn'de en fazla bir, %60 ihtimal
//  - 8,5 sn: "Bir saniye, bakiyorum..."   - 14 sn: "Az kaldi..."  (uzun bekleme sessiz kalmasin)
// Her kademe bu istekte en fazla bir kez. Cevap gelince (THINKING biter) hicbiri calmaz.
static void hmmKuyruga(uint8_t tur, uint32_t rid) {
  SesIstek is;
  is.tur = tur;
  is.reqId = rid;
  xQueueSend(qHmm, &is, 0);
}

static void maybeQueueHmm(uint32_t now, uint32_t entered) {
  if (gState != ST_THINKING) return;
  if (!gHmmAcik || !gAmpOk || gSes <= 0 || !qHmm) return;
  uint32_t rid = gActiveReqId;
  if (gSessizReq != 0 && rid == gSessizReq) return;   // anons / selam: dolgu yok
  if (gOyunReq != 0 && rid == gOyunReq) return;       // oyun animasyonu: dolgu yok
  static uint32_t kademeReq = 0;
  static uint8_t kademe = 0;
  static bool kisaAtla = false;
  static uint32_t sonKisaHmm = 0;
  if (rid != kademeReq) {
    kademeReq = rid;
    kademe = 0;
    bool seri = gSonKonusmaBitis != 0 && (uint32_t)(entered - gSonKonusmaBitis) < HMM_SERI_MS;
    bool yakin = sonKisaHmm != 0 && (uint32_t)(now - sonKisaHmm) < HMM_KISA_ARA_MS;
    bool zar = (esp_random() % 100U) < HMM_KISA_OLASILIK;
    kisaAtla = seri || yakin || !zar;
  }
  uint32_t gecen = now - entered;
  if (kademe == 0 && gecen >= HMM_K1_MS) {
    kademe = 1;
    if (!kisaAtla) {
      sonKisaHmm = now;
      hmmKuyruga(KLIP_HMM, rid);
    }
  }
  if (kademe == 1 && gecen >= HMM_K2_MS) {
    kademe = 2;
    hmmKuyruga(KLIP_HMM_UZUN, rid);
  }
  if (kademe == 2 && gecen >= HMM_K3_MS) {
    kademe = 3;
    hmmKuyruga(KLIP_HMM_COK, rid);
  }
}

// --------------------------- SAYAC (yalniz UI yazar) ------------------------
static bool sendCmd(uint8_t type, uint8_t arg, uint32_t reqId, const char *text);

static int32_t sureSinir(int32_t sn) {
  if (sn < 0) return 0;
  if (sn > SAYAC_SN_TAVAN) return (int32_t)SAYAC_SN_TAVAN;
  return sn;
}

static void sayacFazBaslat(SayacKaydi &s, uint32_t now, int32_t sn) {
  s.basMs = now;
  s.bitisMs = now + (uint32_t)sureSinir(sn) * 1000UL;
  s.bekliyor = false;
}

static uint32_t sayacKalanSn(const SayacKaydi &s, uint32_t now) {
  if (s.tur == 0 || s.bekliyor) return 0;
  int32_t d = (int32_t)(s.bitisMs - now);
  if (d <= 0) return 0;
  return ((uint32_t)d + 999UL) / 1000UL;
}

static const SayacKaydi *sayacEkranSec(uint32_t now) {
  if (gSayacEkranModu == SAYAC_EKRAN_GIZLI) return nullptr;
  if (gSayacEkranModu == SAYAC_EKRAN_SURELI && (int32_t)(now - gSayacEkranBitisMs) >= 0) {
    gSayacEkranModu = SAYAC_EKRAN_GIZLI;
    return nullptr;
  }
  const SayacKaydi *secim = nullptr;
  uint32_t enAzKalan = UINT32_MAX;
  bool devamEdiyor = false;
  for (const SayacKaydi &s : gSayac) {
    // Anons bekleyen Pomodoro'nun sonraki fazinda ekran yeniden gorunur.
    if (s.tur != 0) devamEdiyor = true;
    uint32_t kalan = sayacKalanSn(s, now);
    if (kalan != 0 && kalan < enAzKalan) {
      secim = &s;
      enAzKalan = kalan;
    }
  }
  if (!devamEdiyor) gSayacEkranModu = SAYAC_EKRAN_GIZLI;
  return secim;
}

static void sayacEkraniCiz(const SayacKaydi &s, uint32_t now) {
  char pomoEtiket[24];
  const char *etiket = s.tur == EYLEM_HATIR ? "HATIRLATMA" : "ZAMANLAYICI";
  if (s.tur == EYLEM_POMO) {
    snprintf(pomoEtiket, sizeof(pomoEtiket), "POMO %d/%d %s",
             (int)s.turNo, (int)s.turSayisi, s.faz ? "MOLA" : "CALISMA");
    etiket = pomoEtiket;
  }
  yuzSayac(display, etiket, sayacKalanSn(s, now), (s.bitisMs - s.basMs) / 1000UL);
}

static void zamanHdrYaz(const char *src) {
  if (!src) src = "";
  portENTER_CRITICAL(&gZamanMux);
  strncpy(gZamanHdr, src, sizeof(gZamanHdr) - 1);
  gZamanHdr[sizeof(gZamanHdr) - 1] = '\0';
  portEXIT_CRITICAL(&gZamanMux);
}

// P=calisma|mola,kalan,tur,toplam ; H=kalan ; Z=kalan . Bos ise baslik yok.
static void zamanHdrGuncelle(uint32_t now) {
  char buf[128];
  size_t pos = 0;
  int nent = 0;
  buf[0] = '\0';
  for (int pass = 0; pass < 3; pass++) {
    uint8_t tur = (pass == 0) ? EYLEM_POMO : (pass == 1) ? EYLEM_HATIR : EYLEM_ZAMAN;
    for (int i = 0; i < SAYAC_MAX && nent < 6; i++) {
      SayacKaydi *s = &gSayac[i];
      if (s->tur != tur) continue;
      char parca[40];
      uint32_t rem = sayacKalanSn(*s, now);
      if (tur == EYLEM_POMO) {
        snprintf(parca, sizeof(parca), "P=%s,%lu,%d,%d",
                 s->faz ? "mola" : "calisma",
                 (unsigned long)rem, (int)s->turNo, (int)s->turSayisi);
      } else if (tur == EYLEM_HATIR) {
        snprintf(parca, sizeof(parca), "H=%lu", (unsigned long)rem);
      } else {
        snprintf(parca, sizeof(parca), "Z=%lu", (unsigned long)rem);
      }
      parca[sizeof(parca) - 1] = '\0';
      size_t plen = strlen(parca);
      size_t need = plen + (pos > 0 ? 1u : 0u);
      if (pos + need >= sizeof(buf)) break;
      if (pos > 0) buf[pos++] = ';';
      memcpy(buf + pos, parca, plen);
      pos += plen;
      buf[pos] = '\0';
      nent++;
    }
  }
  zamanHdrYaz(buf);
}

static void mmssYaz(uint32_t sec, unsigned *mm, unsigned *ss) {
  if (sec > 99u * 60u + 59u) sec = 99u * 60u + 59u;
  *mm = (unsigned)(sec / 60u);
  *ss = (unsigned)(sec % 60u);
}

static void sayacModSatiri(char *dst, size_t n) {
  if (!dst || n == 0) return;
  dst[0] = '\0';
  uint32_t now = millis();
  int pomo = -1;
  int best = -1;
  uint32_t bestRem = 0xFFFFFFFFu;
  int diger = 0;
  for (int i = 0; i < SAYAC_MAX; i++) {
    if (gSayac[i].tur == 0) continue;
    if (gSayac[i].tur == EYLEM_POMO) { pomo = i; continue; }
    diger++;
    uint32_t rem = sayacKalanSn(gSayac[i], now);
    if (best < 0 || rem < bestRem) { best = i; bestRem = rem; }
  }
  char tmp[32];
  tmp[0] = '\0';
  if (pomo >= 0) {
    unsigned mm = 0, ss = 0;
    mmssYaz(sayacKalanSn(gSayac[pomo], now), &mm, &ss);
    snprintf(tmp, sizeof(tmp), "Pomo %d/%d %s %02u:%02u",
             (int)gSayac[pomo].turNo, (int)gSayac[pomo].turSayisi,
             gSayac[pomo].faz ? "mola" : "cal", mm, ss);
  } else if (best >= 0) {
    unsigned mm = 0, ss = 0;
    mmssYaz(bestRem, &mm, &ss);
    const char *ad = (gSayac[best].tur == EYLEM_HATIR) ? "Hatir" : "Zaman";
    if (diger > 1) snprintf(tmp, sizeof(tmp), "%s %02u:%02u +%d", ad, mm, ss, diger - 1);
    else snprintf(tmp, sizeof(tmp), "%s %02u:%02u", ad, mm, ss);
  }
  tmp[sizeof(tmp) - 1] = '\0';
  size_t lim = n - 1;
  if (lim > 21) lim = 21;
  strncpy(dst, tmp, lim);
  dst[lim] = '\0';
}

static int sayacBosSlot() {
  for (int i = 0; i < SAYAC_MAX; i++) if (gSayac[i].tur == 0) return i;
  return -1;
}

static int sayacPomoSlot() {
  for (int i = 0; i < SAYAC_MAX; i++) if (gSayac[i].tur == EYLEM_POMO) return i;
  return -1;
}

static bool sayacUygula(const EylemMsg *m) {
  if (!m) return false;
  if (m->tur == EYLEM_SAYAC_EKRAN) {
    gSayacEkranModu = (SayacEkranModu)m->hedef;
    if (gSayacEkranModu == SAYAC_EKRAN_SURELI) {
      gSayacEkranBitisMs = millis() + (uint32_t)m->sn * 1000UL;
    }
    Serial.printf("[Sayac] ekran mod=%u sure=%ld\r\n", (unsigned)m->hedef, (long)m->sn);
    return true;
  }
  if (m->tur == EYLEM_IPTAL) {
    const char *ad = "hepsi";
    for (int i = 0; i < SAYAC_MAX; i++) {
      uint8_t t = gSayac[i].tur;
      if (t == 0) continue;
      bool sil = (m->hedef == IPTAL_HEPSI)
                 || (m->hedef == IPTAL_POMO && t == EYLEM_POMO)
                 || (m->hedef == IPTAL_ZAMAN && t == EYLEM_ZAMAN)
                 || (m->hedef == IPTAL_HATIR && t == EYLEM_HATIR);
      if (sil) memset(&gSayac[i], 0, sizeof(gSayac[i]));
    }
    if (m->hedef == IPTAL_POMO) ad = "pomodoro";
    else if (m->hedef == IPTAL_ZAMAN) ad = "zamanlayici";
    else if (m->hedef == IPTAL_HATIR) ad = "hatirlatma";
    Serial.printf("[Sayac] iptal %s\r\n", ad);
    return true;
  }
  if (m->tur == EYLEM_ZAMAN || m->tur == EYLEM_HATIR) {
    if (m->sn < 0) {
      Serial.printf("[Sayac] sure gecersiz, birakildi\r\n");
      return false;
    }
    int slot = sayacBosSlot();
    if (slot < 0) {
      Serial.printf("[Sayac] tablo dolu, birakildi\r\n");
      return false;
    }
    SayacKaydi *s = &gSayac[slot];
    memset(s, 0, sizeof(*s));
    s->tur = m->tur;
    metinKopya(s->metin, sizeof(s->metin), m->metin);
    sayacFazBaslat(*s, millis(), m->sn);
    Serial.printf("[Sayac] %s %ld sn\r\n",
                  m->tur == EYLEM_HATIR ? "hatirlatma" : "zamanlayici", (long)sureSinir(m->sn));
    return true;
  }
  if (m->tur == EYLEM_POMO) {
    if (m->calismaSn < 1 || m->molaSn < 1 || m->turSayisi < 1) {
      Serial.printf("[Sayac] pomodoro gecersiz, birakildi\r\n");
      return false;
    }
    int slot = sayacPomoSlot();
    if (slot < 0) slot = sayacBosSlot();
    if (slot < 0) {
      Serial.printf("[Sayac] tablo dolu, birakildi\r\n");
      return false;
    }
    int16_t tur = m->turSayisi;
    if (tur > 99) {
      Serial.printf("[Sayac] tur sayisi 99 ile sinirlandi\r\n");
      tur = 99;
    }
    SayacKaydi *s = &gSayac[slot];
    memset(s, 0, sizeof(*s));
    s->tur = EYLEM_POMO;
    s->faz = 0;
    s->turNo = 1;
    s->turSayisi = tur;
    s->calismaSn = sureSinir(m->calismaSn);
    s->molaSn = sureSinir(m->molaSn);
    metinKopya(s->metinMola, sizeof(s->metinMola), m->metin);
    metinKopya(s->metinCalisma, sizeof(s->metinCalisma), m->metin2);
    metinKopya(s->metinBitti, sizeof(s->metinBitti), m->metin3);
    sayacFazBaslat(*s, millis(), s->calismaSn);
    Serial.printf("[Sayac] pomodoro calisma %ld mola %ld tur %d\r\n",
                  (long)s->calismaSn, (long)s->molaSn, (int)s->turSayisi);
    return true;
  }
  return false;
}

static void sayacKuyrukAl(uint32_t now) {
  if (!qEylem) return;
  static EylemMsg m;                 // yalniz uiTask
  bool degisti = false;
  while (xQueueReceive(qEylem, &m, 0) == pdTRUE) {
    if (m.tur == EYLEM_MELODI) {
      bool hazir = gAmpOk && ampMusait() && !gPttHeld &&
                   (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SAD || gState == ST_SURPRISED
                    || gState == ST_SLEEPY);
      NetCmd melodi{};
      melodi.type = CMD_MELODI;
      melodi.arg = m.hedef;
      melodi.reqId = gActiveReqId;
      melodi.teslimId = m.teslimId;
      if (hazir && xQueueSend(qCmd, &melodi, 0) == pdTRUE) gMelodiVar = true;
      else teslimOnayla(m.teslimId, false);
      continue;
    }
    if (m.tur == EYLEM_OYUN) {
      if (m.teslimId != 0 && gState == ST_LISTENING) {
        // Telefondan gelen oyun, kullanicinin kaydini kesmesin.
        Serial.println("[Oyun] robot dinliyor; uzak oyun reddedildi");
        teslimOnayla(m.teslimId, false);
        continue;
      }
      gOyunMsg = m;
      gOyunVar = true;
      gOyunReq = gActiveReqId;
      teslimOnayla(m.teslimId, true);
      continue;
    }
    bool uygulandi = sayacUygula(&m);
    if (uygulandi) degisti = true;
    if (m.teslimId != 0) {
      if (degisti) zamanHdrGuncelle(now);
      teslimOnayla(m.teslimId, uygulandi);
      degisti = false;
    }
  }
  if (degisti) zamanHdrGuncelle(now);
}

static void sayacSureleri(uint32_t now) {
  for (int i = 0; i < SAYAC_MAX; i++) {
    if (gSayac[i].tur == 0 || gSayac[i].bekliyor) continue;
    if ((int32_t)(now - gSayac[i].bitisMs) >= 0) gSayac[i].bekliyor = true;
  }
}

// gAnonsMetin'i soyletir: chime + kopru sesi (gece tam ses); kopru yoksa UI metni gosterir.
// Gonderilemezse kimlikler geri alinir. Yalniz uiTask.
static bool anonsBaslat() {
  uint32_t onceki = gActiveReqId;
  uint32_t eskiSessiz = gSessizReq;
  uint32_t eskiAnons = gAnonsReq;
  gActiveReqId = onceki + 1;
  gSessizReq = gActiveReqId;
  gAnonsReq = gActiveReqId;
  if (sendCmd(CMD_SOYLE, 1, gActiveReqId, gAnonsMetin)) return true;   // 1: sayac/alarm anonsu
  gActiveReqId = onceki;
  gSessizReq = eskiSessiz;
  gAnonsReq = eskiAnons;
  return false;
}

// Bosta degilse bekliyor kalir. Gonderilemezse faz geri alinir.
static bool sayacAnonsDene(uint32_t now) {
  int idx = -1;
  for (int i = 0; i < SAYAC_MAX; i++) {
    if (gSayac[i].tur != 0 && gSayac[i].bekliyor) { idx = i; break; }
  }
  if (idx < 0) return false;

  static SayacKaydi yedek;           // geri alma; UI yiginina binmesin
  SayacKaydi *s = &gSayac[idx];
  yedek = *s;

  const char *kaynak = s->metin;
  bool sil = false;
  if (s->tur == EYLEM_POMO) {
    if (s->faz == 0 && s->turNo >= s->turSayisi) {
      kaynak = s->metinBitti;
      sil = true;
    } else if (s->faz == 0) {
      kaynak = s->metinMola;
      s->faz = 1;
      sayacFazBaslat(*s, now, s->molaSn);
      Serial.printf("[Sayac] pomo mola tur %d/%d\r\n", (int)s->turNo, (int)s->turSayisi);
    } else {
      kaynak = s->metinCalisma;
      s->faz = 0;
      if (s->turNo < 32000) s->turNo++;
      sayacFazBaslat(*s, now, s->calismaSn);
      Serial.printf("[Sayac] pomo calisma tur %d/%d\r\n", (int)s->turNo, (int)s->turSayisi);
    }
  } else {
    sil = true;
  }
  metinKopya(gAnonsMetin, sizeof(gAnonsMetin), kaynak);
  if (sil) memset(s, 0, sizeof(*s));
  zamanHdrGuncelle(now);

  if (!anonsBaslat()) {
    *s = yedek;
    zamanHdrGuncelle(now);
    return false;
  }
  Serial.printf("[Sayac] anons\r\n");
  return true;
}

static void sayacTemizle() {
  for (int i = 0; i < SAYAC_MAX; i++) memset(&gSayac[i], 0, sizeof(gSayac[i]));
  gSayacEkranModu = SAYAC_EKRAN_GIZLI;
}

static void sayacListele(uint32_t now) {
  int n = 0;
  for (int i = 0; i < SAYAC_MAX; i++) {
    SayacKaydi *s = &gSayac[i];
    if (s->tur == 0) continue;
    n++;
    uint32_t rem = sayacKalanSn(*s, now);
    unsigned mm = (unsigned)(rem / 60u);
    unsigned ss = (unsigned)(rem % 60u);
    const char *bek = s->bekliyor ? " bekliyor" : "";
    if (s->tur == EYLEM_POMO) {
      Serial.printf("[Sayac] Pomo %d/%d %s %u:%02u%s\r\n",
                    (int)s->turNo, (int)s->turSayisi,
                    s->faz ? "mola" : "calisma", mm, ss, bek);
    } else if (s->tur == EYLEM_HATIR) {
      Serial.printf("[Sayac] Hatir %u:%02u%s | %s\r\n", mm, ss, bek, s->metin);
    } else {
      Serial.printf("[Sayac] Zaman %u:%02u%s | %s\r\n", mm, ss, bek, s->metin);
    }
  }
  if (n == 0) Serial.printf("[Sayac] yok\r\n");
}

static void anonsMetinAscii(char *dst, size_t n) {
  const char *src = gAnonsMetin[0] ? gAnonsMetin : "Hatirlatma";
  turkishToAscii(src, dst, n);
  if (dst[0] == '\0') {
    strncpy(dst, "Hatirlatma", n - 1);
    dst[n - 1] = '\0';
  }
}

static void printHelp() {
  Serial.println("Komutlar: /ssid <ad> | /sifre <sifre> | /kopru <ip> | /baglan | /sor <metin> | /soyle <metin> | /nefes | /ses <0-100> | "
                 "/cevrimdisi | /cevrimici | /durum | /bulanik S H I | /sicaklik [C|sensor|ofset <C>] | "
                 "/yuz <ad> | /uyku <sn> | /mik <8-20> | /mikolc <1-6> | /unut | /demo | /tanit | "
                 "/hmm <ac|kapa> | /yazi <ac|kapa> | /hareket <ac|kapa|kalibre> | /sohbet <ac|kapa> | "
                 "/alkis <ac|kapa> | /canli <ac|kapa> | /gece <ac|kapa> | /sayac [iptal] | /yardim");
}

static bool sendCmd(uint8_t type, uint8_t arg, uint32_t reqId, const char *text) {
  NetCmd c;
  memset(&c, 0, sizeof(c));
  c.type = type;
  c.arg = arg;
  c.reqId = reqId;
  c.m = (int16_t)lroundf(gLastM);
  c.e = (int16_t)lroundf(gLastE);
  // S, H, I soru basladigi andaki deger (M/E ile ayni an)
  int s = (int)lroundf(gLastS);
  if (s < 0) s = 0;
  if (s > 10) s = 10;
  c.s = (int16_t)s;
  float h = gLastH;
  if (h < 0.0f) h = 0.0f;
  if (h > 2.0f) h = 2.0f;
  c.h = h;
  int idle = (int)lroundf(gLastI);
  if (idle < 0) idle = 0;
  if (idle > 120) idle = 120;
  c.i = (int16_t)idle;
  float t = currentTempC();
  c.tempC = isnan(t) ? -999 : (int16_t)lroundf(t);
  if (text) metinKopya(c.text, sizeof(c.text), text);
  if (!qCmd) return false;
  // SFX, kuyruk yarisindan fazlaysa birakilir (REC/ASK/SOYLE/SELAM yer bulsun).
  // SFX_ERROR bu kuralin disinda: kayit kuyruga giremezse bip duyulsun.
  if (type == CMD_SFX && arg != SFX_ERROR
      && uxQueueMessagesWaiting(qCmd) > (UBaseType_t)(QCMD_LEN / 2)) {
    return false;
  }
  return xQueueSend(qCmd, &c, 0) == pdTRUE;
}

static void drawSelfTest() {
  if (!gOledOk) return;
  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 0);
  display.printf("OLED ok MPU %s", gMpuOk ? "ok" : "yok");
  display.setCursor(0, 14);
  display.printf("PSRAM %dMB", (int)(ESP.getPsramSize() / (1024 * 1024)));
  display.setCursor(0, 28);
  display.printf("WiFi %s Kopru %s", (WiFi.status() == WL_CONNECTED) ? "ok" : "yok", gBridgeOk ? "ok" : "yok");
  display.setCursor(0, 42);
  display.printf("Mik %s Amfi %s", gMicOk ? "ok" : "yok", gAmpOk ? "ok" : "yok");
  display.display();
}

static bool uzakKomutIzinli(const char *line) {
  if (!line || line[0] != '/') return false;
  static const char *const izinliler[] = {
    "/baglan", "/sor", "/soyle", "/nefes", "/ses", "/cevrimdisi", "/cevrimici",
    "/bulanik", "/sicaklik", "/mimik", "/yuz", "/uyku", "/hmm", "/yazi", "/hareket",
    "/sohbet", "/alkis", "/canli", "/gece", "/unut", "/sayac", "/demo"
  };
  for (size_t k = 0; k < sizeof(izinliler) / sizeof(izinliler[0]); k++) {
    size_t n = strlen(izinliler[k]);
    if (strncmp(line, izinliler[k], n) == 0 && (line[n] == ' ' || line[n] == '\0')) return true;
  }
  return false;
}

// Robot kullaniciyi dinlerken (bas-konus ya da butonsuz) bu uzak komutlar kaydi keserdi:
// istek kimligini degistirir ya da durumu zorla degistirir. Dinleme bitince yeniden gonderilir.
static bool uzakDinlemeyiBozar(const char *line) {
  static const char *const bozanlar[] = { "/sor", "/soyle", "/nefes", "/yuz", "/demo" };
  for (size_t k = 0; k < sizeof(bozanlar) / sizeof(bozanlar[0]); k++) {
    size_t n = strlen(bozanlar[k]);
    if (strncmp(line, bozanlar[k], n) == 0 && (line[n] == ' ' || line[n] == '\0')) return true;
  }
  return false;
}

static void printStatus(uint32_t now) {
  const char *mode = (!gForceOffline && WiFi.status() == WL_CONNECTED && bridgeConfigured() && gBridgeOk)
                         ? "CEVRIMICI" : "CEVRIMDISI";
  char rBuf[48];
  formatFiredRules(gFiredMask, rBuf, sizeof(rBuf));
  Serial.printf("[Durum] %s | M=%.2f E=%.2f S=%.0f H=%.5f I=%.3f | Kurallar: %s | T=%.1f C | Mod=%s%s\r\n",
                stateName(gState), gLastM, gLastE, gLastS, gLastH, gLastI, rBuf, currentTempC(), mode,
                gForceOffline ? " (zorunlu)" : "");
  Serial.printf("[Durum] surum=%s WiFi=%s IP=%s RSSI=%d | Kopru=%s openai=%s | ses=%d uyku=%d sn mik_shift=%d hmm=%s yazi=%s alkis=%s canli=%s | Uptime=%lu sn\r\n",
                YAZILIM_SURUMU, (WiFi.status() == WL_CONNECTED) ? "OK" : "YOK",
                (WiFi.status() == WL_CONNECTED) ? WiFi.localIP().toString().c_str() : "-",
                (WiFi.status() == WL_CONNECTED) ? WiFi.RSSI() : 0,
                gBridgeOk ? "OK" : "YOK", gBridgeOpenai ? "var" : "yok", gSes, gUykuSn, gMicShift,
                gHmmAcik ? "acik" : "kapali", gKonusmaYazi ? "acik" : "kapali",
                gAlkisAcik ? "acik" : "kapali", gCanliAcik ? "acik" : "kapali",
                (unsigned long)(now / 1000));
  Serial.printf("[Durum] OLED=%s MPU=%s Mik=%s Amfi=%s | PSRAM boy=%u bos=%u | Heap bos=%u (min %u)\r\n",
                gOledOk ? "ok" : "yok", gMpuOk ? "ok" : "yok", gMicOk ? "ok" : "yok", gAmpOk ? "ok" : "yok",
                (unsigned)ESP.getPsramSize(), (unsigned)ESP.getFreePsram(),
                (unsigned)ESP.getFreeHeap(), (unsigned)ESP.getMinFreeHeap());
  Serial.printf("[Durum] Yigin min bos (bayt): UI=%u Ag=%u Hmm=%u\r\n",
                gUiTask ? (unsigned)uxTaskGetStackHighWaterMark(gUiTask) : 0u,
                gNetTask ? (unsigned)uxTaskGetStackHighWaterMark(gNetTask) : 0u,
                gHmmTask ? (unsigned)uxTaskGetStackHighWaterMark(gHmmTask) : 0u);
}

static void uiTask(void *pv) {
  (void)pv;

  // Acilis: gozler acilir, bir kez kirpar, isim belirir (en az 2,4 sn).
  // Ag gorevinin Wi-Fi/ping isi bitene kadar (en fazla 14 sn) bekle; animasyon son karede durur.
  {
    uint32_t w0 = millis();
    for (;;) {
      uint32_t gecen = millis() - w0;
      if (gOledOk) yuzAcilis(display, (float)gecen / 2400.0f);
      if ((!gOledOk || gecen >= 2400u) && gBootNetDone) break;   // ekran yoksa animasyon beklenmez
      if (gecen >= 14000u) break;
      vTaskDelay(pdMS_TO_TICKS(40));
    }
  }
  Serial.printf("[Test] OLED %s | MPU %s | PSRAM %dMB | WiFi %s | Kopru %s | Mik %s | Amfi %s\r\n",
                gOledOk ? "ok" : "yok", gMpuOk ? "ok" : "yok", (int)(ESP.getPsramSize() / (1024 * 1024)),
                (WiFi.status() == WL_CONNECTED) ? "ok" : "yok", gBridgeOk ? "ok" : "yok",
                gMicOk ? "ok" : "yok", gAmpOk ? "ok" : "yok");
  drawSelfTest();
  bool selam = !gForceOffline && (WiFi.status() == WL_CONNECTED) && gBridgeOk;
  if (selam) {
    vTaskDelay(pdMS_TO_TICKS(1500));
  }

  if (gOledOk) {
    roboEyes.begin(SCREEN_W, SCREEN_H, 25);
    roboEyes.setWidth(36, 36);
    roboEyes.setHeight(36, 36);
    roboEyes.setBorderradius(8, 8);
    roboEyes.setSpacebetween(10);
    roboEyes.setAutoblinker(ON, 3, 2);
  }
  if (selam) {
    gActiveReqId = gActiveReqId + 1;
    gSessizReq = gActiveReqId;
    gSelamReq = gActiveReqId;
    if (!sendCmd(CMD_SELAM, 0, gActiveReqId, NULL)) {
      gSessizReq = 0;
      gSelamReq = 0;
      if (!sendCmd(CMD_OPENING, 0, gActiveReqId, NULL)) {
        Serial.println("Pitircik hazir");
        logStateTransition(ST_IDLE, 50.0f, 50.0f);
      } else {
        Serial.println("Pitircik hazir");
        logStateTransition(ST_THINKING, 50.0f, 50.0f);
      }
    } else {
      Serial.println("Pitircik hazir");
      logStateTransition(ST_THINKING, 50.0f, 50.0f);
    }
  } else {
    gActiveReqId = gActiveReqId + 1;
    if (!sendCmd(CMD_OPENING, 0, gActiveReqId, NULL)) {
      Serial.println("Pitircik hazir");
      logStateTransition(ST_IDLE, 50.0f, 50.0f);
    } else {
      Serial.println("Pitircik hazir");
      logStateTransition(ST_THINKING, 50.0f, 50.0f);   // TALK_START konusma yuzunu acar
    }
  }
  printHelp();

  unsigned long petTimes[10] = {0};
  int petHead = 0;

  float hBuckets[10] = {0};
  int hBucketIdx = 0;
  uint32_t lastBucketSwitchMs = millis();
  float curBucketMax = 0.0f;
  SallamaAlgilayici sallama;
  float oyunTepe = 0.0f;
  uint32_t oyunSonHareketMs = 0;

  bool stableTouch = false, stablePtt = true, stableMod = true;

  uint32_t lastInteractMs = millis();
  uint32_t stateEnterMs = millis();
  uint32_t happyHoldMs = HAPPY_TOUCH_MS;
  uint32_t surpHoldMs = EMOTION_HOLD_MS;
  DuyguTipi pendingEmotion = DUYGU_NOTR;

  bool modOverlay = false;
  uint32_t modStartMs = 0;
  bool remindOn = false;
  uint32_t remindStartMs = 0;

  uint32_t lastFuzzyMs = millis();
  uint32_t lastFrameMs = millis();
  char talkScreenCopy[160] = "";

  // Ozel yuzler (RoboEyes yerine cizilir) ve ritueller
  enum : uint8_t { OY_YOK = 0, OY_KALP, OY_ESNEME, OY_NEFES, OY_SOZ, OY_OYUN, OY_JEST,
                   OY_TITRE, OY_ERIME, OY_DANS, OY_ALKIS, OY_TANIT, OY_ALARM, OY_MESGUL };
  uint8_t ozel = OY_YOK;
  uint32_t ozelBas = 0, ozelSure = 0;
  uint8_t ozelJest = JEST_YOK;                 // OY_JEST: hangi jest
  uint32_t otoZaman = 0;                       // != 0: bu anda butonsuz dinle (sohbet modu)
  uint32_t otoIcin = 0;                        // planlandigi andaki lastInteractMs
  uint8_t otoSayac = 0;                        // ust uste butonsuz dinleme
  uint8_t bekleyenHo = HO_YOK;                 // mesgulken kacan yan yatma / ters donme
  uint32_t bekleyenHoMs = 0;
  uint32_t dokunusZaman[3] = {0, 0, 0};       // son 3 dokunus (gidiklanma)
  int dokunusIdx = 0;
  uint32_t kikirSon = 0;
  uint32_t esnemeIcin = 0xFFFFFFFFu;           // bu bosta donemde esnendi mi (lastInteractMs ile)
  uint32_t spontSon = 0;                       // son kendiliginden replik
  uint32_t pomoYariBitis = 0;                  // bu calisma fazinin bitis ani
  bool pomoYariOldu = false;
  uint32_t sallaSon = 0;
  uint32_t sevgiSon = 0;
  uint32_t modSonBasis = 0;                    // Buton 2 cift tik
  uint32_t modTekBas = 0;                      // tek tik: MOD bu andan 350 ms sonra
  uint32_t tersSon = 0;
  bool tepkiCizildi = false;
  bool sayacCizildi = false;
  bool yanUyku = false;                        // yan yatinca uyudu (dogrulunca uyanir)
  float dinleSeviye = 0.0f;
  uint32_t canliSonraki = millis() + 25000u;   // bosta irkilip bakma
  uint32_t canliBitis = 0;
  uint8_t canliSayac = 0;
  uint32_t yuzOnizleReq = 0;                   // /yuz listening|thinking: bu istek degismediyse 3 sn sonra IDLE
  uint32_t sonAlkisUiMs = 0;
  uint32_t sonIrkilmeUiMs = 0;
  uint32_t ciftKirpSonraki = millis() + 18000u;
  uint32_t ciftKirpIkinci = 0;
  // Kalici alarm: ag gorevi zamani gelince haber verir; UI zili tekrarlar, susunca mesaji soyletir.
  bool alarmBekliyor = false;                  // olay geldi, robot bosalinca calacak
  bool alarmCaliyor = false;
  bool alarmSustur = false;                    // Buton 1 / MOD / dokunus (yeni is baslatmaz)
  bool alarmMesaj = false;                     // zil bitti, mesaj robot bosalinca soylenecek
  uint32_t alarmBasMs = 0, alarmZilMs = 0, alarmMesajMs = 0;
  char alarmEkran[48] = "";
  hareketBaslat(gHar);

  // MOD ekrani icin son TAMAMLANMIS bulanik olcum (tusa basma, olcumu bozmasin).
  {
    float m0 = 50.0f, e0 = 50.0f;
    uint16_t mask0 = 0;
    evalFuzzy(0.0f, 0.0f, 0.0f, &m0, &e0, &mask0);
    portENTER_CRITICAL(&gOlcumMux);
    gLastS = 0.0f;
    gLastH = 0.0f;
    gLastI = 0.0f;
    gLastM = m0;
    gLastE = e0;
    gFiredMask = mask0;
    portEXIT_CRITICAL(&gOlcumMux);
  }
  struct ModOlcum {
    float m, e, s, h, i;
    uint16_t mask;
  };
  ModOlcum modSnap = { gLastM, gLastE, gLastS, gLastH, gLastI, gFiredMask };

  char serBuf[300];
  size_t serLen = 0;
  girdiBasla(gDokunma, stableTouch);
  girdiBasla(gButon1, stablePtt);
  girdiBasla(gButon2, stableMod);

  for (;;) {
    uint32_t now = millis();
    gBostaYuz = (gState == ST_IDLE && !modOverlay && !remindOn && ozel == OY_YOK) ? 1 : 0;

    // 1) Dokunma (HIGH = dokunuldu), IDLE/HAPPY/SLEEPY disinda yok sayilir
    if (!gGirdiTask) girdileriOrnekle();              // ornekleyici acilamadiysa burada
    if (girdiDegisti(gDokunma, stableTouch)) {
      otoZaman = 0;                                     // dokunus: planli dinleme yok
      if (stableTouch && alarmCaliyor) {
        alarmSustur = true;                             // calan alarmi yalniz susturur
      } else if (stableTouch && gState == ST_LISTENING && gOtoDinle) {
        // Butonsuz dinlerken dokunus: vazgec
        gActiveReqId = gActiveReqId + 1;
        gOtoDinle = false;
        otoSayac = 0;
        lastInteractMs = now;
        stateEnterMs = now;
        Serial.println("[Sohbet] dokunus -> dinleme iptal");
        logStateTransition(ST_IDLE, gLastM, gLastE);
      } else if (stableTouch && !gPttHeld && (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY)) {
        bool uykudan = (gState == ST_SLEEPY);
        bool ozledim = uykudan && (uint32_t)(now - gUykuBasMs) >= OZLEDIM_MS;
        gOyunDokun++;
        petTimes[petHead] = now;
        petHead = (petHead + 1) % 10;
        dokunusZaman[dokunusIdx] = now;
        dokunusIdx = (dokunusIdx + 1) % 3;             // simdi en eski dokunusu gosterir
        bool kikir = !uykudan && dokunusZaman[dokunusIdx] != 0
                     && (uint32_t)(now - dokunusZaman[dokunusIdx]) <= KIKIR_PENCERE_MS
                     && (uint32_t)(now - kikirSon) >= KIKIR_BEKLE_MS;
        int sNow = 0;                                   // bu dokunus dahil son 1 dk
        for (int k = 0; k < 10; k++) {
          if (petTimes[k] != 0 && (now - petTimes[k]) <= 60000UL) sNow++;
        }
        lastInteractMs = now;
        stateEnterMs = now;
        happyHoldMs = HAPPY_TOUCH_MS;
        modOverlay = false;
        modTekBas = 0;
        yanUyku = false;
        ozel = OY_YOK;
        logStateTransition(ST_HAPPY, gLastM, gLastE);

        int32_t gunKod = 0;
        int yilGunu = 0;
        if (yerelTarih(&gunKod, &yilGunu) && gunKod != gSozGun) {
          // Gunun ilk dokunusu: gunun sozu (4 sn). Sabah 5-11: SABAH klibi.
          gSozGun = gunKod;
          prefs.putInt("soz_gun", gSozGun);
          ozel = OY_SOZ;
          ozelBas = now;
          ozelSure = SOZ_MS;
          happyHoldMs = SOZ_MS;
          if (gOledOk) drawTalkScreen(gununSozu(yilGunu));
          int sa = 0;
          bool sabah = yerelSaat(&sa, NULL) && sa >= 5 && sa <= 11;
          if (!(sabah && tatliSesIste(KLIP_SABAH))) sendCmd(CMD_SFX, SFX_NOTA, 0, NULL);
          Serial.printf("[Soz] gunun sozu (%ld)\r\n", (long)gunKod);
        } else if (ozledim) {
          // Uzun uykudan uyandi: iri sevincli gozler + OZLE klibi
          happyHoldMs = 2500;
          if (gOledOk) {
            roboEyes.setWidth(40, 40);
            roboEyes.setHeight(44, 44);
          }
          if (!tatliSesIste(KLIP_OZLE)) sendCmd(CMD_SFX, SFX_OZLEDIM, 0, NULL);
          Serial.println("[Ozledim] uzun uykudan uyandi");
        } else if (uykudan) {
          // Kisa uykudan dokunus: yarida UYAN klibi, yoksa dokunus sesi
          if (!((esp_random() % 2U) == 0 && tatliSesIste(KLIP_UYAN))) {
            sendCmd(CMD_SFX, SFX_TOUCH, 0, NULL);
          }
        } else if (kikir) {
          // 1,5 sn'de 3 dokunus: gidiklandi
          kikirSon = now;
          happyHoldMs = 2500;
          if (gOledOk) roboEyes.anim_laugh();
          if (!tatliSesIste(KLIP_KIKIR)) sendCmd(CMD_SFX, SFX_TOUCH, 0, NULL);
          Serial.println("[Kikir] gidiklandi");
        } else {
          bool kalp = sNow >= 3 && gLastM >= 60.0f;
          if (kalp) {                                   // cok sevildi: kalp gozler
            ozel = OY_KALP;
            ozelBas = now;
            ozelSure = happyHoldMs;
          }
          bool sevgiCd = sevgiSon != 0 && (uint32_t)(now - sevgiSon) < SEVGI_BEKLE_MS;
          if (kalp && !sevgiCd && tatliSesIste(KLIP_SEVGI)) sevgiSon = now;
          else sendCmd(CMD_SFX, SFX_TOUCH, 0, NULL);
        }
      }
    }

    // 2) Buton 1: bas-konus
    if (girdiDegisti(gButon1, stablePtt)) {
      if (!stablePtt && alarmCaliyor) {       // alarm caliyorsa yalniz susturur, kayit baslamaz
        alarmSustur = true;
      } else if (!stablePtt) {                // basildi (LOW)
        if (gState == ST_THINKING) {
          // Ag yaniti beklenirken mevcut istegi iptal etme ve sahte dinleme yuzu acma.
          modOverlay = false;
          modTekBas = 0;
          if (ozel != OY_OYUN) {
            ozel = OY_MESGUL;
            ozelBas = now;
            ozelSure = MESGUL_EKRAN_MS;
          }
          Serial.println("[Kayit] ag yaniti bekleniyor (mesgul)");
        } else {
          bool uygun = gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SAD
                    || gState == ST_SURPRISED || gState == ST_DIZZY || gState == ST_SLEEPY
                    || gState == ST_TALKING
                    || (gState == ST_LISTENING && gOtoDinle);
          if (uygun) {
            const uint32_t onceki = gActiveReqId;
            const bool eskiHeld = gPttHeld;
            uint32_t yeni = onceki + 1;
            gActiveReqId = yeni;
            gPttHeld = true;                 // sendCmd'den once: diger cekirdek hemen okuyabilir
            if (!sendCmd(CMD_REC, 0, yeni, NULL)) {
              gPttHeld = eskiHeld;
              gActiveReqId = onceki;
              sendCmd(CMD_SFX, SFX_ERROR, 0, NULL);
            } else {
              otoZaman = 0;
              otoSayac = 0;
              lastInteractMs = now;
              modOverlay = false;
              modTekBas = 0;
              remindOn = false;
              // Calisan sesi ya da butonsuz dinlemeyi hemen kes ve IDLE'a don; dinleme yuzu
              // kayit gercekten baslayinca (EVT_REC_START) acilir.
              if (gState == ST_TALKING || (gState == ST_LISTENING && gOtoDinle)) {
                gOtoDinle = false;
                ozel = OY_YOK;
                stateEnterMs = now;
                logStateTransition(ST_IDLE, gLastM, gLastE);
              } else if (ozel == OY_DANS || ozel == OY_MESGUL) {
                ozel = OY_YOK;
              }
            }
          }
        }
      } else {                                // birakildi
        gPttHeld = false;
      }
    }

    // 3) Buton 2: MOD ekrani
    if (girdiDegisti(gButon2, stableMod)) {
      if (!stableMod && alarmCaliyor) {      // alarm caliyorsa yalniz susturur
        alarmSustur = true;
      } else if (!stableMod) {
        bool cift = modSonBasis != 0 && (uint32_t)(now - modSonBasis) <= CIFT_TIK_MS;
        if (!cift) {
          // Panel, tusa basmadan hemen onceki TAMAMLANMIS olcumu gostersin.
          modSnap = { gLastM, gLastE, gLastS, gLastH, gLastI, gFiredMask };
        }
        lastInteractMs = now;
        otoZaman = 0;
        if (gState == ST_LISTENING && gOtoDinle) {
          gActiveReqId = gActiveReqId + 1;
          gOtoDinle = false;
          otoSayac = 0;
          stateEnterMs = now;
          Serial.println("[Sohbet] buton 2 -> dinleme iptal");
          logStateTransition(ST_IDLE, gLastM, gLastE);
        }
        modSonBasis = now;
        if (gState == ST_SLEEPY) {
          stateEnterMs = now;
          yanUyku = false;
          logStateTransition(ST_IDLE, gLastM, gLastE);
        }
        if (cift && (gState == ST_IDLE || gState == ST_HAPPY)) {
          // Cift tik: birlikte nefes. MOD paneli hic acilmaz.
          modOverlay = false;
          modTekBas = 0;
          modSonBasis = 0;
          if (gState != ST_IDLE) {
            stateEnterMs = now;
            logStateTransition(ST_IDLE, gLastM, gLastE);
          }
          ozel = OY_NEFES;
          ozelBas = now;
          ozelSure = NEFES_TUR * NEFES_FAZ_MS * 2u;
          if (!tatliSesIste(KLIP_NEFESBAS)) sendCmd(CMD_SFX, SFX_NOTA, 0, NULL);
          Serial.println("[Nefes] 3 tur basladi");
        } else {
          modTekBas = now;                   // 350 ms dolunca MOD; cift tik iptal eder
        }
      }
    }

    // 4) MPU6050 ve sallanma (yalnizca IDLE/HAPPY/SLEEPY'de DIZZY)
    if (gMpuOk) {
      float ax, ay, az;
      if (readMpuAccelG(&ax, &ay, &az)) {
        float mag = sqrtf(ax * ax + ay * ay + az * az);
        float dyn = fabsf(mag - 1.0f);
        if (dyn > 2.0f) dyn = 2.0f;
        // Oyun icin her hareketi 150 ms durgunluktan sonra bir kez say.
        // Sert sarsintinin basini/sonunu hafif hareket sanma. H penceresi aynen kalir.
        if (dyn >= 0.30f || (oyunTepe > 0.0f && dyn >= 0.20f)) {
          oyunSonHareketMs = now;
          if (dyn > oyunTepe) oyunTepe = dyn;
        } else if (oyunTepe > 0.0f && (uint32_t)(now - oyunSonHareketMs) >= 150) {
          if (oyunTepe <= 0.80f) gOyunHareket++;
          oyunTepe = 0.0f;
        }
        if (dyn > curBucketMax) curBucketMax = dyn;

        if ((now - lastBucketSwitchMs) >= 200) {
          hBuckets[hBucketIdx] = curBucketMax;
          hBucketIdx = (hBucketIdx + 1) % 10;
          curBucketMax = dyn;
          lastBucketSwitchMs = now;
        }

        const bool sallaSerbest = !gPttHeld &&
            (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY);
        if (sallama.guncelle(ax, ay, az, dyn, now, sallaSerbest)) {
          lastInteractMs = now;
          stateEnterMs = now;
          modOverlay = false;
          modTekBas = 0;
          ozel = OY_YOK;
          yanUyku = false;
          logStateTransition(ST_DIZZY, gLastM, gLastE);
          bool sallaCd = sallaSon != 0 && (uint32_t)(now - sallaSon) < SALLA_BEKLE_MS;
          if (!sallaCd && tatliSesIste(KLIP_SALLA)) sallaSon = now;
          else sendCmd(CMD_SFX, SFX_DIZZY, 0, NULL);
        }

        // Durus: yan yatinca uyu, dogrulunca uyan, ters cevrilince sasir
        if (gHareketAcik) {
          HareketOlay ho = hareketGuncelle(gHar, ax, ay, az, now);
          bool serbest = !gPttHeld && !modOverlay && ozel != OY_NEFES && ozel != OY_JEST
                         && (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY
                             || gState == ST_SURPRISED || gState == ST_DIZZY);
          // Konusurken / dusunurken yan yatirildi ya da ters cevrildi: olay kaybolmasin.
          // Robot bosalinca, durus hala ayniysa ve son 3 sn'de etkilesim yoksa bir kez uygulanir.
          if ((ho == HO_YAN_YATTI || ho == HO_TERS_DONDU) && !serbest) {
            bekleyenHo = (uint8_t)ho;
            bekleyenHoMs = now;
          } else if (ho != HO_YOK) {
            bekleyenHo = HO_YOK;
          }
          if (ho == HO_YOK && bekleyenHo != HO_YOK && serbest) {
            uint8_t gerek = (bekleyenHo == HO_YAN_YATTI) ? HD_YAN : HD_TERS;
            if (gHar.durus != gerek || (uint32_t)(now - bekleyenHoMs) > 60000u) {
              bekleyenHo = HO_YOK;
            } else if ((uint32_t)(now - lastInteractMs) >= 3000u) {
              ho = (HareketOlay)bekleyenHo;
              bekleyenHo = HO_YOK;
              Serial.println("[Hareket] bekleyen durus uygulandi");
            }
          }
          if (ho == HO_YAN_YATTI && serbest && gState != ST_SLEEPY && pomodoroFaz() != 0) {
            ozel = OY_YOK;
            yanUyku = true;
            stateEnterMs = now;
            Serial.println("[Hareket] yan yatti -> uyku");
            logStateTransition(ST_SLEEPY, gLastM, gLastE);
          } else if (ho == HO_DOGRULDU && gState == ST_SLEEPY && yanUyku) {
            bool ozl = (uint32_t)(now - gUykuBasMs) >= OZLEDIM_MS;
            yanUyku = false;
            lastInteractMs = now;
            stateEnterMs = now;
            Serial.println("[Hareket] dogruldu -> uyandi");
            if (ozl) {
              happyHoldMs = 2500;
              logStateTransition(ST_HAPPY, gLastM, gLastE);
              if (gOledOk) { roboEyes.setWidth(40, 40); roboEyes.setHeight(44, 44); }
              if (!tatliSesIste(KLIP_OZLE)) sendCmd(CMD_SFX, SFX_OZLEDIM, 0, NULL);
            } else {
              logStateTransition(ST_IDLE, gLastM, gLastE);
            }
          } else if (ho == HO_TERS_DONDU && serbest && (uint32_t)(now - tersSon) >= TERS_BEKLE_MS) {
            tersSon = now;
            ozel = OY_YOK;
            yanUyku = false;
            surpHoldMs = EMOTION_HOLD_MS;
            lastInteractMs = now;
            stateEnterMs = now;
            Serial.println("[Hareket] ters -> sasirdi");
            logStateTransition(ST_SURPRISED, gLastM, gLastE);
            if (!tatliSesIste(KLIP_TERS)) sendCmd(CMD_SFX, SFX_HOP, 0, NULL);
          }
        }
      }
    }

    // 5) Seri port ve uygulama komutlari ayni dogrulama ve durum makinesinden gecer.
    auto satirIsle = [&](char *line, bool uzak) -> bool {
      if (uzak) {
        if (!uzakKomutIzinli(line)) {
          Serial.println("[Uzak] komut izin listesi disinda, reddedildi");
          return false;
        }
        if ((gState == ST_LISTENING || gPttHeld) && uzakDinlemeyiBozar(line)) {
          Serial.println("[Uzak] robot dinliyor; kaydi kesmemek icin komut reddedildi");
          return false;
        }
        Serial.println("[Uzak] izinli komut uygulaniyor");
      }
      while (*line == ' ') line++;
      size_t lineLen = strlen(line);
      while (lineLen > 0 && line[lineLen - 1] == ' ') line[--lineLen] = '\0';
      if (line[0] == '/') {
        if (strncmp(line, "/ssid", 5) == 0 && (line[5] == ' ' || line[5] == '\0')) {
          const char *arg = line + 5;
          while (*arg == ' ') arg++;
          if (*arg) {
            xSemaphoreTake(xTextMutex, portMAX_DELAY);
            strncpy(gSsid, arg, sizeof(gSsid) - 1); gSsid[sizeof(gSsid) - 1] = '\0';
            xSemaphoreGive(xTextMutex);
            prefs.putString("ssid", gSsid);
            Serial.println("SSID kaydedildi.");
          } else Serial.println("Kullanim: /ssid <wifi adi>");
        } else if (strncmp(line, "/sifre", 6) == 0 && (line[6] == ' ' || line[6] == '\0')) {
          const char *arg = line + 6;
          while (*arg == ' ') arg++;
          xSemaphoreTake(xTextMutex, portMAX_DELAY);
          strncpy(gPass, arg, sizeof(gPass) - 1); gPass[sizeof(gPass) - 1] = '\0';
          xSemaphoreGive(xTextMutex);
          prefs.putString("pass", gPass);
          gWifiReconfig = true;
          Serial.println("Sifre kaydedildi.");           // asla geri yazdirilmaz
        } else if (!uzak && strncmp(line, "/robotanahtar ", 14) == 0) {
          const char *arg = line + 14;
          bool sil = strcmp(arg, "sil") == 0;
          if (!sil && (strlen(arg) != 64 || strspn(arg, "0123456789abcdef") != 64)) {
            Serial.println("Robot anahtari bicimi gecersiz.");
            return false;
          }
          if ((!sil && !prefs.putString("robot_key", arg)) ||
              (sil && prefs.isKey("robot_key") && !prefs.remove("robot_key"))) {
            Serial.println("Robot anahtari kaydi basarisiz.");
            return false;
          }
          xSemaphoreTake(xTextMutex, portMAX_DELAY);
          metinKopya(gRobotAnahtari, sizeof(gRobotAnahtari), sil ? "" : arg);
          xSemaphoreGive(xTextMutex);
          erkenNabizIste();
          Serial.println(sil ? "Robot anahtari silindi." : "Robot anahtari kaydedildi.");
        } else if (!uzak && strcmp(line, "/tanit") == 0) {
          if (gState != ST_IDLE && gState != ST_HAPPY) return false;
          logStateTransition(ST_IDLE, gLastM, gLastE);
          ozel = OY_TANIT;
          ozelBas = now;
          ozelSure = 15000;
          otoZaman = 0;
          modOverlay = false;
          lastInteractMs = now;
          sendCmd(CMD_SFX, SFX_NOTA, 0, NULL);
        } else if (strncmp(line, "/kopru", 6) == 0 && (line[6] == ' ' || line[6] == '\0')) {
          const char *arg = line + 6;
          while (*arg == ' ') arg++;
          if (*arg) {
            xSemaphoreTake(xTextMutex, portMAX_DELAY);
            strncpy(gKopruIp, arg, sizeof(gKopruIp) - 1); gKopruIp[sizeof(gKopruIp) - 1] = '\0';
            xSemaphoreGive(xTextMutex);
            prefs.putString("kopru_ip", gKopruIp);
            gBridgeOk = false;
            Serial.printf("Kopru adresi: %s:%u (kaydedildi). /baglan ile dene.\r\n", gKopruIp, (unsigned)gKopruPort);
          } else Serial.println("Kullanim: /kopru 192.168.x.x");
        } else if (strcmp(line, "/baglan") == 0) {
          if (!sendCmd(CMD_RECONNECT, 0, 0, NULL)) return false;
          Serial.println("Baglaniliyor (Wi-Fi + /ping)...");
        } else if (strncmp(line, "/sor", 4) == 0 && (line[4] == ' ' || line[4] == '\0')) {
          const char *arg = line + 4;
          while (*arg == ' ') arg++;
          if (!*arg) {
            Serial.println("Kullanim: /sor <soru>");
            return false;
          } else if (gState != ST_THINKING && gState != ST_TALKING && !gPttHeld) {
            const uint32_t onceki = gActiveReqId;
            gActiveReqId = onceki + 1;
            if (!sendCmd(CMD_ASK_TEXT, uzak ? 1 : 0, gActiveReqId, arg)) {   // 1: telefondan (onay hemen gitsin)
              gActiveReqId = onceki;
              Serial.println("Komut kuyrugu dolu; biraz bekle.");
              return false;
            }
            lastInteractMs = now;
            modOverlay = false;
            modTekBas = 0;
            gPttHeld = false;
            stateEnterMs = now;
            logStateTransition(ST_THINKING, gLastM, gLastE);
          } else {
            Serial.println("Pitircik su an mesgul (dusunuyor/konusuyor); biraz bekle.");
            return false;
          }
        } else if (strncmp(line, "/soyle", 6) == 0 && (line[6] == ' ' || line[6] == '\0')) {
          const char *arg = line + 6;
          while (*arg == ' ') arg++;
          if (!*arg) {
            Serial.println("Kullanim: /soyle <metin>");
            return false;
          } else if (gState != ST_THINKING && gState != ST_TALKING && !gPttHeld) {
            lastInteractMs = now;
            modOverlay = false;
            modTekBas = 0;
            gPttHeld = false;
            const uint32_t onceki = gActiveReqId;
            const uint32_t eskiSessiz = gSessizReq;
            uint32_t yeni = onceki + 1;
            gActiveReqId = yeni;                 // DEMO DUZELTMESI: gonderimden once (bkz. bas-konus)
            gSessizReq = yeni;
            if (sendCmd(CMD_SOYLE, uzak ? 2 : 0, yeni, arg)) {   // 2: telefondan; 1: sayac/alarm anonsu
              xSemaphoreTake(xTextMutex, portMAX_DELAY);
              metinKopya(gAnonsMetin, sizeof(gAnonsMetin), arg);   // ses alinamazsa ekranda bu metin gorunsun
              xSemaphoreGive(xTextMutex);
              stateEnterMs = now;
              logStateTransition(ST_THINKING, gLastM, gLastE);
            } else {
              gActiveReqId = onceki;
              gSessizReq = eskiSessiz;
              Serial.println("Komut kuyrugu dolu; biraz bekle.");
              return false;
            }
          } else {
            Serial.println("Pitircik su an mesgul; soyletmek icin bosta olmali.");
            return false;
          }
        } else if (strcmp(line, "/nefes") == 0) {
          if (gState != ST_THINKING && gState != ST_TALKING) {
            lastInteractMs = now;
            modOverlay = false;
            modTekBas = 0;
            modSonBasis = 0;
            if (gState == ST_LISTENING) {
              gPttHeld = false;
              gActiveReqId = gActiveReqId + 1;
            }
            if (gState != ST_IDLE) {
              stateEnterMs = now;
              logStateTransition(ST_IDLE, gLastM, gLastE);
            }
            ozel = OY_NEFES;
            ozelBas = now;
            ozelSure = NEFES_TUR * NEFES_FAZ_MS * 2u;
            if (!tatliSesIste(KLIP_NEFESBAS)) sendCmd(CMD_SFX, SFX_NOTA, 0, NULL);
            Serial.println("[Nefes] 3 tur basladi");
          } else {
            Serial.println("[Nefes] konusurken veya dusunurken baslamaz");
            return false;
          }
        } else if (strncmp(line, "/ses", 4) == 0 && (line[4] == ' ' || line[4] == '\0')) {
          int v = -1;
          if (sscanf(line + 4, "%d", &v) == 1 && v >= 0 && v <= 100) {
            gSes = v;
            prefs.putInt("ses", gSes);
            Serial.printf("Ses seviyesi: %d\r\n", gSes);
            sendCmd(CMD_SFX, SFX_SHORT_BEEP, 0, NULL);
          } else Serial.println("Kullanim: /ses 0-100");
        } else if (strcmp(line, "/cevrimdisi") == 0) {
          gForceOffline = true;
          Serial.println("[Mod] Zorunlu cevrimdisi mod aktif.");
        } else if (strcmp(line, "/cevrimici") == 0) {
          gForceOffline = false;
          Serial.println("[Mod] Cevrimici mod aktif (Wi-Fi ve kopru varsa).");
        } else if (strcmp(line, "/durum") == 0) {
          printStatus(now);
        } else if (strncmp(line, "/tx", 3) == 0 && (line[3] == ' ' || line[3] == '\0')) {
          int p = 0;
          if (sscanf(line + 3, "%d", &p) == 1) {
            if (p <= 5) gTxPower = WIFI_POWER_5dBm;
            else if (p <= 8) gTxPower = WIFI_POWER_8_5dBm;
            else if (p <= 11) gTxPower = WIFI_POWER_11dBm;
            else if (p <= 13) gTxPower = WIFI_POWER_13dBm;
            else if (p <= 15) gTxPower = WIFI_POWER_15dBm;
            else if (p <= 17) gTxPower = WIFI_POWER_17dBm;
            else gTxPower = WIFI_POWER_19_5dBm;
            WiFi.setTxPower(gTxPower);
            Serial.printf("Wi-Fi TX gucu ayarlandi (enum=%d)\r\n", (int)gTxPower);
          } else Serial.println("Kullanim: /tx <5|8|11|13|15|17|19>");
        } else if (strncmp(line, "/proto", 6) == 0 && (line[6] == ' ' || line[6] == '\0')) {
          const char *arg = line + 6;
          while (*arg == ' ') arg++;
          if (strcmp(arg, "bg") == 0) gWifiBgOnly = true;
          else if (strcmp(arg, "bgn") == 0) gWifiBgOnly = false;
          else { Serial.println("Kullanim: /proto <bg|bgn>"); arg = NULL; }
          if (arg) {
            gWifiReconfig = true;          // Wi-Fi yalniz ag gorevinde
            Serial.printf("Wi-Fi protokolu: %s (ag gorevi yeniden baglanacak)\r\n", gWifiBgOnly ? "802.11b/g" : "802.11b/g/n");
          }
        } else if (strncmp(line, "/sicaklik", 9) == 0) {
          const char *arg = line + 9;
          while (*arg == ' ') arg++;
          float tv = NAN;
          if (*arg == '\0') {
            float s = gMpuTempC, o = gTempOverrideC;
            if (isnan(o)) Serial.printf("[Sicaklik] Sensor ham: %.1f C | ofset %+.1f -> %.1f C | Demo degeri: kapali\r\n",
                                        s, gSicOfset, s + gSicOfset);
            else Serial.printf("[Sicaklik] Sensor ham: %.1f C | ofset %+.1f | Demo degeri: %.1f C\r\n", s, gSicOfset, o);
          } else if (strncmp(arg, "ofset", 5) == 0 && (arg[5] == ' ' || arg[5] == '\0')) {
            const char *v = arg + 5;
            while (*v == ' ') v++;
            float of = NAN;
            if (*v == '\0') {
              Serial.printf("[Sicaklik] Ofset: %+.1f C (sensor ham %.1f C -> %.1f C)\r\n",
                            gSicOfset, gMpuTempC, gMpuTempC + gSicOfset);
            } else if (sscanf(v, "%f", &of) == 1 && of >= -15.0f && of <= 15.0f) {
              gSicOfset = of;
              prefs.putFloat("sic_ofset", of);
              gSicaklikSonMs = 0;
              Serial.printf("[Sicaklik] Ofset kaydedildi: %+.1f C (sensor ham %.1f C -> %.1f C)\r\n",
                            of, gMpuTempC, gMpuTempC + of);
            } else {
              Serial.println("Kullanim: /sicaklik ofset -4.5  (oda sicakligi - sensor ham; -15..15)");
              return false;
            }
          } else if (strcmp(arg, "sensor") == 0) {
            gTempOverrideC = NAN;
            Serial.println("[Sicaklik] Demo degeri kapatildi, sensor kullaniliyor.");
          } else if (sscanf(arg, "%f", &tv) == 1 && tv > -40.0f && tv < 85.0f) {
            gTempOverrideC = tv;
            gSicaklikSonMs = 0;
            Serial.printf("[Sicaklik] Demo degeri: %.1f C\r\n", tv);
          } else {
            Serial.println("Kullanim: /sicaklik 34 | /sicaklik sensor | /sicaklik ofset -4.5 | /sicaklik");
          }
        } else if (strncmp(line, "/bulanik", 8) == 0) {
          float tS = 0, tH = 0, tI = 0;
          if (sscanf(line + 8, "%f %f %f", &tS, &tH, &tI) == 3) {
            float mOut = 0, eOut = 0;
            uint16_t maskOut = 0;
            evalFuzzy(tS, tH, tI, &mOut, &eOut, &maskOut);
            char rBuf[48];
            formatFiredRules(maskOut, rBuf, sizeof(rBuf));
            Serial.printf("[Bulanik Test] S=%.1f H=%.5f I=%.3f -> M=%.2f E=%.2f | %s\r\n",
                          tS, tH, tI, mOut, eOut, rBuf);
          } else {
            Serial.println("Kullanim: /bulanik S H I  (orn: /bulanik 3 0.6 25)");
          }
        } else if (strncmp(line, "/mimik ", 7) == 0) {
          // Nabiz ile teslim arasinda durum degisebilir. Manuel /yuz gibi
          // gActiveReqId, lastInteractMs veya bas-konus durumuna dokunma.
          if (!gCanliAcik || !gOledOk || gState != ST_IDLE || gPttHeld || modOverlay ||
              remindOn || ozel != OY_YOK || otoZaman || alarmBekliyor || alarmCaliyor ||
              alarmMesaj || gTepkiCal || modTekBas || gOyunVar || gForceOffline) return false;
          for (int j = 0; j < SAYAC_MAX; ++j) if (gSayac[j].tur) return false;
          const char *arg = line + 7;
          if (strcmp(arg, "happy") == 0) ozelJest = JEST_KALP;
          else if (strcmp(arg, "surprised") == 0) ozelJest = JEST_MERAK;
          else if (strcmp(arg, "sad") == 0) ozelJest = JEST_UTANMA;
          else if (strcmp(arg, "sleepy") == 0) ozelJest = JEST_UYKULU;
          else return false;
          ozel = OY_JEST;
          ozelBas = now;
          ozelSure = JEST_MS;
          return true;
        } else if (strncmp(line, "/yuz", 4) == 0 && (line[4] == ' ' || line[4] == '\0')) {
          const char *arg = line + 4;
          while (*arg == ' ') arg++;
          PitircikState target = ST_IDLE;
          bool valid = true;
          if (strcmp(arg, "happy") == 0) { target = ST_HAPPY; happyHoldMs = EMOTION_HOLD_MS; }
          else if (strcmp(arg, "sad") == 0) target = ST_SAD;
          else if (strcmp(arg, "surprised") == 0) { target = ST_SURPRISED; surpHoldMs = EMOTION_HOLD_MS; }
          else if (strcmp(arg, "dizzy") == 0) target = ST_DIZZY;
          else if (strcmp(arg, "listening") == 0) target = ST_LISTENING;
          else if (strcmp(arg, "thinking") == 0) target = ST_THINKING;
          else if (strcmp(arg, "sleepy") == 0) target = ST_SLEEPY;
          else if (strcmp(arg, "idle") == 0) target = ST_IDLE;
          else valid = false;
          if (valid) {
            modOverlay = false;
            modTekBas = 0;
            gPttHeld = false;
            if (target == ST_IDLE || target == ST_HAPPY || target == ST_SAD || target == ST_SURPRISED ||
                target == ST_DIZZY || target == ST_SLEEPY) {
              gActiveReqId = gActiveReqId + 1;   // bekleyen net sonucunu gecersiz kil
            } else if (gState != ST_LISTENING && gState != ST_THINKING) {
              gActiveReqId = gActiveReqId + 1;   // surmekte olan konusmayi keser; arkasinda is yok, 40 sn'lik siniri bekletme
              yuzOnizleReq = gActiveReqId;
            }
            lastInteractMs = now;
            stateEnterMs = now;
            logStateTransition(target, gLastM, gLastE);
          } else {
            Serial.println("Kullanim: /yuz happy|sad|surprised|dizzy|listening|thinking|sleepy|idle");
          }
        } else if (strncmp(line, "/uyku", 5) == 0 && (line[5] == ' ' || line[5] == '\0')) {
          int v = 0;
          if (sscanf(line + 5, "%d", &v) == 1 && v >= 3 && v <= 3600) {
            gUykuSn = v;
            prefs.putInt("uyku_sn", gUykuSn);
            Serial.printf("Uyku suresi: %d sn\r\n", gUykuSn);
          } else Serial.println("Kullanim: /uyku <3-3600 sn>");
        } else if (strncmp(line, "/mikolc", 7) == 0 && (line[7] == ' ' || line[7] == '\0')) {
          int v = 0;
          if (sscanf(line + 7, "%d", &v) == 1 && v >= 1 && v <= 6) {
            if (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY) {
              sendCmd(CMD_MIC_OLC, (uint8_t)v, 0, NULL);
            } else {
              Serial.println("simdi olmaz");
            }
          } else {
            Serial.println("Kullanim: /mikolc <1-6>");
          }
        } else if (strncmp(line, "/mik", 4) == 0 && (line[4] == ' ' || line[4] == '\0')) {
          int v = 0;
          if (sscanf(line + 4, "%d", &v) == 1 && v >= 8 && v <= 20) {
            gMicShift = v;
            prefs.putInt("mik_shift", gMicShift);
            Serial.printf("Mikrofon azami kazanc: >> %d (kucuk sayi = daha yuksek tavan; kayit otomatik seviyelendirilir)\r\n", gMicShift);
          } else Serial.println("Kullanim: /mik <8-20> (azami kazanc; kayit otomatik seviyelendirilir)");
        } else if (strncmp(line, "/hareket", 8) == 0 && (line[8] == ' ' || line[8] == '\0')) {
          const char *arg = line + 8;
          while (*arg == ' ') arg++;
          if (strcmp(arg, "ac") == 0) {
            gHareketAcik = true;
            prefs.putBool("hareket", true);
            Serial.println("Hareket: acik");
          } else if (strcmp(arg, "kapa") == 0) {
            gHareketAcik = false;
            gEgikAktif = false;
            prefs.putBool("hareket", false);
            Serial.println("Hareket: kapali");
          } else if (strcmp(arg, "kalibre") == 0) {
            hareketKalibreEt(gHar);
            Serial.println("Hareket: robot dik dururken yeniden kalibre ediliyor");
          } else {
            Serial.println("Kullanim: /hareket <ac|kapa|kalibre>");
          }
        } else if (strncmp(line, "/sohbet", 7) == 0 && (line[7] == ' ' || line[7] == '\0')) {
          const char *arg = line + 7;
          while (*arg == ' ') arg++;
          if (strcmp(arg, "ac") == 0) {
            gSohbetAcik = true;
            prefs.putBool("sohbet", true);
            Serial.println("Sohbet modu: acik (soru sorunca butonsuz dinler)");
          } else if (strcmp(arg, "kapa") == 0) {
            gSohbetAcik = false;
            otoZaman = 0;
            prefs.putBool("sohbet", false);
            Serial.println("Sohbet modu: kapali (yalniz bas-konus)");
          } else {
            Serial.printf("Sohbet modu: %s. Kullanim: /sohbet <ac|kapa>\r\n", gSohbetAcik ? "acik" : "kapali");
          }
        } else if (strncmp(line, "/hmm", 4) == 0 && (line[4] == ' ' || line[4] == '\0')) {
          const char *arg = line + 4;
          while (*arg == ' ') arg++;
          if (strcmp(arg, "ac") == 0) {
            gHmmAcik = true;
            prefs.putBool("hmm", true);
            Serial.printf("Hmm: acik\r\n");
          } else if (strcmp(arg, "kapa") == 0) {
            gHmmAcik = false;
            prefs.putBool("hmm", false);
            Serial.printf("Hmm: kapali\r\n");
          } else {
            Serial.printf("Kullanim: /hmm <ac|kapa>\r\n");
          }
        } else if (strncmp(line, "/yazi", 5) == 0 && (line[5] == ' ' || line[5] == '\0')) {
          const char *arg = line + 5;
          while (*arg == ' ') arg++;
          if (strcmp(arg, "ac") == 0) {
            gKonusmaYazi = true;
            prefs.putBool("yazi", true);
            Serial.printf("Konusma yazisi: acik\r\n");
            if (gState == ST_TALKING && !modOverlay) drawTalkScreen(talkScreenCopy);
          } else if (strcmp(arg, "kapa") == 0) {
            gKonusmaYazi = false;
            prefs.putBool("yazi", false);
            Serial.printf("Konusma yazisi: kapali\r\n");
            if (gState == ST_TALKING && !modOverlay) {
              talkFaceReset();
              drawTalkFace(pendingEmotion, now);
            }
          } else {
            Serial.printf("Kullanim: /yazi <ac|kapa>\r\n");
          }
        } else if (strncmp(line, "/alkis", 6) == 0 && (line[6] == ' ' || line[6] == '\0')) {
          const char *arg = line + 6;
          while (*arg == ' ') arg++;
          if (strcmp(arg, "ac") == 0) {
            gAlkisAcik = true;
            prefs.putBool("alkis", true);
            Serial.println("Alkisla cagirma: acik");
          } else if (strcmp(arg, "kapa") == 0) {
            gAlkisAcik = false;
            prefs.putBool("alkis", false);
            Serial.println("Alkisla cagirma: kapali");
          } else {
            Serial.printf("Alkisla cagirma: %s. Kullanim: /alkis <ac|kapa>\r\n", gAlkisAcik ? "acik" : "kapali");
          }
        } else if (strncmp(line, "/gece", 5) == 0 && (line[5] == ' ' || line[5] == '\0')) {
          const char *arg = line + 5;
          while (*arg == ' ') arg++;
          if (strcmp(arg, "ac") == 0) {
            gGeceAcik = true;
            prefs.putBool("gece", true);
            Serial.println("Gece modu: acik (23:00-07:00 kisik ekran, yari ses; alarmlar tam ses)");
          } else if (strcmp(arg, "kapa") == 0) {
            gGeceAcik = false;
            prefs.putBool("gece", false);
            Serial.println("Gece modu: kapali");
          } else {
            Serial.printf("Gece modu: %s%s. Kullanim: /gece <ac|kapa>\r\n", gGeceAcik ? "acik" : "kapali",
                          gGeceKis ? " (su an gece)" : "");
          }
        } else if (strncmp(line, "/canli", 6) == 0 && (line[6] == ' ' || line[6] == '\0')) {
          const char *arg = line + 6;
          while (*arg == ' ') arg++;
          if (strcmp(arg, "ac") == 0) {
            gCanliAcik = true;
            prefs.putBool("canli", true);
            Serial.println("Canli yuz gecisleri: acik");
          } else if (strcmp(arg, "kapa") == 0) {
            gCanliAcik = false;
            gYumusakGecis = 0;
            gUyanKirpMs = 0;
            prefs.putBool("canli", false);
            Serial.println("Canli yuz gecisleri: kapali");
          } else {
            Serial.printf("Canli yuz gecisleri: %s. Kullanim: /canli <ac|kapa>\r\n", gCanliAcik ? "acik" : "kapali");
          }
        } else if (strcmp(line, "/demo") == 0) {
          if (gPttHeld || gState == ST_LISTENING || gState == ST_THINKING || gState == ST_TALKING) {
            Serial.println("[Demo] Robot bosalinca /demo komutunu yeniden girin.");
            return false;
          }
          if (gSes != 85) prefs.putInt("ses", 85);
          if (gUykuSn != 60) prefs.putInt("uyku_sn", 60);
          if (!gSohbetAcik) prefs.putBool("sohbet", true);
          if (!gHmmAcik) prefs.putBool("hmm", true);
          if (gKonusmaYazi) prefs.putBool("yazi", false);
          gSes = 85;
          gUykuSn = 60;
          gSohbetAcik = true;
          gHmmAcik = true;
          gKonusmaYazi = false;
          gForceOffline = false;
          char id[9];
          oturumUret(id);
          oturumYaz(id);
          sayacTemizle();
          zamanHdrGuncelle(now);
          ozel = OY_YOK;
          modOverlay = false;
          modTekBas = 0;
          remindOn = false;
          otoZaman = 0;
          otoSayac = 0;
          lastInteractMs = now;
          stateEnterMs = now;
          logStateTransition(ST_IDLE, gLastM, gLastE);
          Serial.printf("[Demo] Wi-Fi=%s Kopru=%s OpenAI=%s Amfi=%s Mik=%s OLED=%s\r\n",
                        WiFi.status() == WL_CONNECTED ? "ok" : "yok",
                        gBridgeOk ? "ok" : "yok", gBridgeOpenai ? "ok" : "yok",
                        gAmpOk ? "ok" : "yok", gMicOk ? "ok" : "yok", gOledOk ? "ok" : "yok");
        } else if (strcmp(line, "/unut") == 0) {
          char id[9];
          oturumUret(id);
          oturumYaz(id);
          Serial.printf("[Hafiza] yeni oturum %s (konusma hafizasi sifirlandi)\r\n", id);
        } else if (strncmp(line, "/sayac", 6) == 0 && (line[6] == ' ' || line[6] == '\0')) {
          const char *arg = line + 6;
          while (*arg == ' ') arg++;
          if (*arg == '\0') {
            sayacListele(now);
          } else if (strcmp(arg, "iptal") == 0) {
            sayacTemizle();
            zamanHdrGuncelle(now);
            Serial.printf("[Sayac] hepsi iptal\r\n");
          } else {
            Serial.printf("Kullanim: /sayac | /sayac iptal\r\n");
          }
        } else if (strcmp(line, "/yardim") == 0) {
          printHelp();
        } else {
          Serial.println("Bilinmeyen komut. /yardim yazin.");
          return false;
        }
      } else if (line[0] != '\0') {
        Serial.println("Soru sormak icin /sor <metin> yazin (ya da Buton 1'e basili tutup konusun).");
        return false;
      }
      return true;
    };

    int satirSay = 0;
    auto serKarIsle = [&](char c) {
      if (c == '\r') return;
      if (c != '\n') {
        if (serLen + 1 < sizeof(serBuf)) serBuf[serLen++] = c;
        return;
      }
      serBuf[serLen] = '\0';
      satirIsle(serBuf, false);
      memset(serBuf, 0, sizeof(serBuf));
      serLen = 0;
      satirSay++;
    };
#if SOC_USB_SERIAL_JTAG_SUPPORTED
    {
      // Sikisan USB RX FIFO kurtarici: kesme 40 ms bosaltamadiysa FIFO elle bosaltilir.
      static uint32_t rxStuckBas = 0;
      static uint8_t rxKurtarBuf[256];
      if (!usb_serial_jtag_ll_rxfifo_data_available()) {
        rxStuckBas = 0;
      } else if (rxStuckBas == 0) {
        rxStuckBas = now;
      } else if ((uint32_t)(now - rxStuckBas) >= 40u) {
        uint32_t kurtarLen = 0;
        portENTER_CRITICAL(&gUsbRxMux);
        while (kurtarLen < sizeof(rxKurtarBuf) && usb_serial_jtag_ll_rxfifo_data_available()) {
          uint32_t n = usb_serial_jtag_ll_read_rxfifo(rxKurtarBuf + kurtarLen, sizeof(rxKurtarBuf) - kurtarLen);
          if (n == 0) break;
          kurtarLen += n;
        }
        usb_serial_jtag_ll_clr_intsts_mask(USB_SERIAL_JTAG_INTR_SERIAL_OUT_RECV_PKT);
        if ((usb_serial_jtag_ll_get_intr_ena_status() & USB_SERIAL_JTAG_INTR_SERIAL_OUT_RECV_PKT) == 0) {
          usb_serial_jtag_ll_ena_intr_mask(USB_SERIAL_JTAG_INTR_SERIAL_OUT_RECV_PKT);
        }
        portEXIT_CRITICAL(&gUsbRxMux);
        rxStuckBas = 0;
        if (kurtarLen > 0) {
          gUsbRxKurtar++;
          Serial.printf("[Seri] USB RX FIFO kurtarildi (%u bayt, toplam=%lu)\r\n",
                        (unsigned)kurtarLen, (unsigned long)gUsbRxKurtar);
          for (uint32_t k = 0; k < kurtarLen; k++) serKarIsle((char)rxKurtarBuf[k]);
        }
      }
    }
#endif
    int okunan = 0;
    while (Serial.available() > 0 && okunan < 512 && satirSay < 4) {
      serKarIsle((char)Serial.read());
      okunan++;
    }

    static UzakCmd uzakSatir;
    for (int n = 0; n < 4 && qUzak && xQueueReceive(qUzak, &uzakSatir, 0) == pdTRUE; n++) {
      const bool uygulandi = satirIsle(uzakSatir.text, true);
      teslimOnayla(uzakSatir.teslimId, uygulandi);
      memset(&uzakSatir, 0, sizeof(uzakSatir));
    }

    // 5b) Sayaclar. Kuyruk doluysa ag gorevi birakti; burada beklenmez.
    sayacKuyrukAl(now);
    if (gMelodiVar) {
      gMelodiVar = false;
      lastInteractMs = now;                  // sarkiyi beklerken uykuya dalmasin
      if (gState == ST_SLEEPY) {             // oyun ve soru gibi melodi de uyandirir
        stateEnterMs = now;
        logStateTransition(ST_IDLE, gLastM, gLastE);
      }
    }
    if (gOyunVar) {
      gOyunVar = false;
      bool konusurken = gState == ST_THINKING || gState == ST_TALKING;
      // Konusma surerken sonuc ekranda kalir. Diger durumlarda once uyan, sonra oyna.
      if (!konusurken && gState != ST_IDLE && gState != ST_HAPPY) {
        lastInteractMs = now;
        stateEnterMs = now;
        gPttHeld = false;
        gActiveReqId = gActiveReqId + 1;
        logStateTransition(ST_IDLE, gLastM, gLastE);
      }
      ozel = OY_OYUN;
      ozelBas = now;
      ozelSure = OYUN_ANIM_MS + (konusurken ? 15000UL : 2800UL);
      modOverlay = false;
      modTekBas = 0;
      lastInteractMs = now;
      Serial.printf("[Oyun] animasyon (%u)\r\n", (unsigned)gOyunMsg.hedef);
    }
    // Kalici alarm: zil 1,5 sn'de bir tekrarlanir. Buton 1, MOD ya da dokunus susturur (yeni is baslatmaz);
    // susturulmazsa ALARM_ZIL_MS sonra durur. Ardindan mesaj (ornegin "Saat 08:00. Gunaydin...") soylenir.
    bool robotBos = gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY
                    || gState == ST_SAD || gState == ST_SURPRISED;
    if (alarmBekliyor && !alarmCaliyor && robotBos && !gPttHeld) {
      alarmBekliyor = false;
      alarmMesaj = false;
      alarmCaliyor = true;
      alarmSustur = false;
      alarmBasMs = now;
      alarmZilMs = 0;
      xSemaphoreTake(xTextMutex, portMAX_DELAY);
      snprintf(alarmEkran, sizeof(alarmEkran), "ALARM %s\nSusturmak: BUTON 1", gAlarmSaat);
      xSemaphoreGive(xTextMutex);
      if (gState != ST_IDLE) logStateTransition(ST_IDLE, gLastM, gLastE);
      ozel = OY_ALARM;
      ozelBas = now;
      ozelSure = 0;                          // zil bitene kadar ekranda
      modOverlay = false;
      modTekBas = 0;
      remindOn = false;
      yanUyku = false;
      otoZaman = 0;
      otoSayac = 0;
      lastInteractMs = now;
      stateEnterMs = now;
      if (gOledOk) display.dim(false);       // gece modunda da parlak
      Serial.println("[Alarm] caliyor (Buton 1 / MOD / dokunus susturur)");
    }
    if (alarmCaliyor) {
      bool doldu = (uint32_t)(now - alarmBasMs) >= ALARM_ZIL_MS;
      bool baskaIs = gState != ST_IDLE;      // telefon komutu, sallama vb. zili keser
      if (alarmSustur || doldu || baskaIs) {
        Serial.printf("[Alarm] %s\r\n", alarmSustur ? "susturuldu" : doldu ? "zil suresi doldu" : "baska is basladi");
        alarmCaliyor = false;
        alarmSustur = false;
        alarmMesaj = true;
        alarmMesajMs = now;
        if (ozel == OY_ALARM) ozel = OY_YOK;
        if (gOledOk) display.dim(gGeceKis);
        lastInteractMs = now;
        stateEnterMs = now;
      } else if (alarmZilMs == 0 || (uint32_t)(now - alarmZilMs) >= ALARM_ZIL_ARA_MS) {
        alarmZilMs = now;
        lastInteractMs = now;                // zil calarken uykuya gecmesin
        sendCmd(CMD_ALARM_ZIL, 0, gActiveReqId, NULL);
      }
    }
    if (alarmMesaj && (uint32_t)(now - alarmMesajMs) >= 120000UL) alarmMesaj = false;   // 2 dk bosalmadi
    if (alarmMesaj && otoZaman == 0 && !alarmCaliyor && robotBos && !gPttHeld && !modOverlay && !remindOn
        && uxQueueMessagesWaiting(qCmd) == 0) {
      alarmMesaj = false;
      xSemaphoreTake(xTextMutex, portMAX_DELAY);
      metinKopya(gAnonsMetin, sizeof(gAnonsMetin), gAlarmMetin);
      xSemaphoreGive(xTextMutex);
      if (anonsBaslat()) {
        lastInteractMs = now;
        stateEnterMs = now;
        ozel = OY_YOK;
        logStateTransition(ST_THINKING, gLastM, gLastE);
      }
    }

    sayacSureleri(now);
    if ((gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY)
        && !modOverlay && !remindOn && !alarmCaliyor
        && !gPttHeld && otoZaman == 0 && uxQueueMessagesWaiting(qCmd) == 0) {
      if (sayacAnonsDene(now)) {
        lastInteractMs = now;
        stateEnterMs = now;
        modOverlay = false;
        modTekBas = 0;
        remindOn = false;
        logStateTransition(ST_THINKING, gLastM, gLastE);
      }
    }

    // 6) Ag gorevinden gelen olaylar
    NetEvt ev;
    while (xQueueReceive(qEvt, &ev, 0) == pdTRUE) {
      if (ev.type == EVT_ALKIS) {
        if (gAlkisAcik && gMicOk && !gPttHeld && !modOverlay && !remindOn && ozel != OY_NEFES
            && (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY)
            && (sonAlkisUiMs == 0 || (uint32_t)(now - sonAlkisUiMs) >= ALKIS_UI_BEKLE_MS)) {
          sonAlkisUiMs = now;
          lastInteractMs = now;
          stateEnterMs = now;
          yanUyku = false;
          modOverlay = false;
          modTekBas = 0;
          if (gState != ST_IDLE) logStateTransition(ST_IDLE, gLastM, gLastE);
          ozel = OY_ALKIS;
          ozelBas = now;
          ozelSure = JEST_MS;
          sendCmd(CMD_SFX, SFX_NOTA, 0, NULL);
          Serial.println("[Alkis] cift alkis -> merak tepkisi");
        }
        continue;
      }
      if (ev.type == EVT_DANS) {
        if (ev.reqId == gActiveReqId && !modOverlay && !remindOn
            && (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SAD || gState == ST_SURPRISED)) {
          ozel = OY_DANS;
          ozelBas = now;
          ozelSure = melodiSureMs(ev.duygu) + 300u;
          otoZaman = 0;                      // melodi sirasinda butonsuz dinleme baslamasin
          otoSayac = 0;
          lastInteractMs = now;
          Serial.println("[Dans] melodi + dans yuzu");
        }
        continue;
      }
      if (ev.type == EVT_KALICI_ALARM) {
        alarmBekliyor = true;                // robot bosalinca (cogu zaman hemen) zil baslar
        continue;
      }
      if (ev.type == EVT_IRKILME) {
        if (gAlkisAcik && !gPttHeld && gState == ST_IDLE && !modOverlay && !remindOn && ozel == OY_YOK
            && (sonIrkilmeUiMs == 0 || (uint32_t)(now - sonIrkilmeUiMs) >= IRKILME_ARA_MS)) {
          sonIrkilmeUiMs = now;
          lastInteractMs = now;
          stateEnterMs = now;
          surpHoldMs = IRKILME_MS;
          Serial.println("[Irkilme] ani yuksek ses -> SURPRISED (1.5 sn)");
          logStateTransition(ST_SURPRISED, gLastM, gLastE);
        }
        continue;
      }
      if (ev.reqId != gActiveReqId) continue;
      if (ev.type == EVT_REC_START) {
        if (gOtoHazirlik) {
          gOtoHazirlik = false;
          if (gOledOk) applyFaceForState(ST_LISTENING, gLastM, gLastE);
          Serial.printf("[Sohbet] butonsuz dinliyorum (%u/%d)\r\n", (unsigned)otoSayac, (int)OTO_DINLE_MAX);
          continue;
        }
        gOtoDinle = false;
        otoZaman = 0;
        otoSayac = 0;
        yanUyku = false;
        ozel = OY_YOK;
        modOverlay = false;
        modTekBas = 0;
        remindOn = false;
        lastInteractMs = now;
        stateEnterMs = now;
        logStateTransition(ST_LISTENING, gLastM, gLastE);
      } else if (ev.type == EVT_THINKING && gState == ST_LISTENING) {
        gOtoDinle = false;
        stateEnterMs = now;
        lastInteractMs = now;
        logStateTransition(ST_THINKING, gLastM, gLastE);
      } else if (ev.type == EVT_REC_SHORT && gState == ST_LISTENING) {
        if (gOtoDinle) otoSayac = 0;                   // konusma gelmedi: zincir biter
        gOtoDinle = false;
        stateEnterMs = now;
        logStateTransition(ST_IDLE, gLastM, gLastE);
      } else if (ev.type == EVT_TALK_START &&
                 (gState == ST_THINKING || gState == ST_TALKING ||
                  gState == ST_LISTENING || gState == ST_IDLE)) {
        xSemaphoreTake(xTextMutex, portMAX_DELAY);
        if (gSharedEkran[0]) {
          strncpy(talkScreenCopy, gSharedEkran, sizeof(talkScreenCopy) - 1);
          talkScreenCopy[sizeof(talkScreenCopy) - 1] = '\0';
        }
        xSemaphoreGive(xTextMutex);
        pendingEmotion = (DuyguTipi)ev.duygu;
        lastInteractMs = now;
        stateEnterMs = now;
        modOverlay = false;
        modTekBas = 0;
        remindOn = false;
        if (ozel == OY_MESGUL) ozel = OY_YOK;
        if (ev.reqId == gAnonsReq) gAnonsReq = 0;
        if (ev.reqId == gSelamReq) gSelamReq = 0;
        if (gState != ST_TALKING) logStateTransition(ST_TALKING, gLastM, gLastE);
        showTalk(talkScreenCopy, pendingEmotion, now, true);
      } else if (ev.type == EVT_ANONS_YOK && (gState == ST_THINKING || gState == ST_TALKING || gState == ST_IDLE)) {
        anonsMetinAscii(talkScreenCopy, sizeof(talkScreenCopy));
        remindOn = true;
        remindStartMs = now;
        stateEnterMs = now;
        lastInteractMs = now;
        modOverlay = false;
        modTekBas = 0;
        if (ozel == OY_MESGUL) ozel = OY_YOK;
        gAnonsReq = 0;
        if (gState != ST_IDLE) logStateTransition(ST_IDLE, gLastM, gLastE);
        if (gOledOk) drawTalkScreen(talkScreenCopy);
      } else if (ev.type == EVT_KUTLAMA) {
        // Liste zaferi: kalp gozlerle mutlu
        stateEnterMs = now;
        lastInteractMs = now;
        happyHoldMs = 2500;
        if (gState != ST_HAPPY) logStateTransition(ST_HAPPY, gLastM, gLastE);
        ozel = OY_KALP;
        ozelBas = now;
        ozelSure = 2500;
        if (otoZaman != 0) {                 // cevap soruyla bittiyse once kutla, sonra dinle
          otoZaman = now + ozelSure;
          if (otoZaman == 0) otoZaman = 1;
          otoIcin = now;
        }
      } else if (ev.type == EVT_SESSIZ && gState == ST_THINKING) {
        otoSayac = 0;
        if (ozel == OY_MESGUL) ozel = OY_YOK;
        stateEnterMs = now;
        Serial.println("[Sohbet] konusma yokmus -> bosta");
        logStateTransition(ST_IDLE, gLastM, gLastE);
      } else if (ev.type == EVT_SELAM_OLMADI && gState == ST_THINKING) {
        if (ozel == OY_MESGUL) ozel = OY_YOK;
        stateEnterMs = now;
        lastInteractMs = now;
        gSelamReq = 0;
        gSessizReq = 0;
        logStateTransition(ST_IDLE, gLastM, gLastE);
      } else if (ev.type == EVT_TALK_DONE && gState == ST_TALKING) {
        gSonKonusmaBitis = now;
        stateEnterMs = now;
        lastInteractMs = now;
        if (pendingEmotion == DUYGU_MUTLU) {
          happyHoldMs = EMOTION_HOLD_MS;
          logStateTransition(ST_HAPPY, gLastM, gLastE);
        } else if (pendingEmotion == DUYGU_UZGUN) {
          logStateTransition(ST_SAD, gLastM, gLastE);
        } else if (pendingEmotion == DUYGU_SASKIN) {
          surpHoldMs = EMOTION_HOLD_MS;
          logStateTransition(ST_SURPRISED, gLastM, gLastE);
        } else {
          logStateTransition(ST_IDLE, gLastM, gLastE);
        }
        bool devam = ev.devam && gSohbetAcik && gMicOk && otoSayac < OTO_DINLE_MAX;
        if (devam) {
          // Soruyla bitti: kisa bir an sonra butonsuz dinle (jest yok, dinleyen gozler)
          otoSayac++;
          otoZaman = now + OTO_DINLE_GECIKME_MS;
          if (otoZaman == 0) otoZaman = 1;
          otoIcin = lastInteractMs;
        } else {
          otoSayac = 0;
          otoZaman = 0;
          if (ev.jest != JEST_YOK) {
            ozel = OY_JEST;
            ozelJest = ev.jest;
            ozelBas = now;
            ozelSure = JEST_MS;
            if (gState == ST_HAPPY && happyHoldMs < JEST_MS) happyHoldMs = JEST_MS;
            Serial.printf("[Jest] %u\r\n", (unsigned)ev.jest);
          }
        }
      } else if (ev.type == EVT_TALK_KESILDI && gState == ST_TALKING) {
        gSonKonusmaBitis = now;
        otoSayac = 0;
        otoZaman = 0;
        if (ozel == OY_JEST || ozel == OY_OYUN) ozel = OY_YOK;
        pendingEmotion = DUYGU_NOTR;
        stateEnterMs = now;
        lastInteractMs = now;
        logStateTransition(ST_IDLE, gLastM, gLastE);
      }
    }

    // 6b) Sohbet modu: planlanan butonsuz dinleme
    if (otoZaman != 0 && (int32_t)(now - otoZaman) >= 0) {
      otoZaman = 0;
      bool bos = !gPttHeld && (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SAD || gState == ST_SURPRISED)
                 && !modOverlay && !remindOn && lastInteractMs == otoIcin;
      if (bos) {
        const uint32_t onceki = gActiveReqId;
        uint32_t yeni = onceki + 1;
        gActiveReqId = yeni;                 // DEMO DUZELTMESI: gonderimden once (bkz. bas-konus)
        if (sendCmd(CMD_REC_OTO, 0, yeni, NULL)) {
          gOtoDinle = true;
          gOtoHazirlik = true;  // iptal ve zaman asimi hemen etkin, dinleme yuzu EVT_REC_START ile
          ozel = OY_YOK;
          lastInteractMs = now;
          stateEnterMs = now;
          logStateTransition(ST_LISTENING, gLastM, gLastE);
        } else {
          gActiveReqId = onceki;
          otoSayac = 0;
        }
      } else {
        otoSayac = 0;
      }
    }

    // 7) Durum zamanlayicilari
    if (remindOn && gState != ST_IDLE) remindOn = false;
    if (remindOn && (uint32_t)(now - remindStartMs) >= ANONS_EKRAN_MS) {
      remindOn = false;
      if (gOledOk && !modOverlay) applyFaceForState(gState, gLastM, gLastE);
    }

    if (modTekBas != 0 && (uint32_t)(now - modTekBas) >= MOD_TEK_GECIKME_MS) {
      modTekBas = 0;
      modOverlay = true;
      modStartMs = now;
      drawModScreen(modSnap.m, modSnap.e, modSnap.s, modSnap.h, modSnap.i, modSnap.mask);
    }

    if (modOverlay && (now - modStartMs >= MOD_INFO_MS)) {
      modOverlay = false;
      modTekBas = 0;
      if (remindOn) {
        if (gOledOk) drawTalkScreen(talkScreenCopy);
      } else if (gState == ST_TALKING) showTalk(talkScreenCopy, pendingEmotion, now, false);
      else if (gOledOk) applyFaceForState(gState, gLastM, gLastE);
    }

    // Pomodoro calisma fazinin yarisi, robot bosta ise bir POMO repligi (faz basina bir).
    for (int pi = 0; pi < SAYAC_MAX; pi++) {
      SayacKaydi *ps = &gSayac[pi];
      if (ps->tur != EYLEM_POMO || ps->faz != 0 || ps->bekliyor || ps->calismaSn <= 0) continue;
      if (ps->bitisMs != pomoYariBitis) {
        pomoYariBitis = ps->bitisMs;
        pomoYariOldu = false;
      }
      if (pomoYariOldu) break;
      uint32_t toplamMs = (uint32_t)ps->calismaSn * 1000UL;
      uint32_t bas = ps->basMs;
      if ((int32_t)(now - bas) < 0) break;
      if ((uint32_t)(now - bas) < toplamMs / 2u) break;
      bool bosta = !gPttHeld && gState == ST_IDLE && !remindOn && !modOverlay && ozel == OY_YOK && !gTepkiCal;
      if (!bosta) break;
      bool aralik = spontSon != 0 && (uint32_t)(now - spontSon) < SPONT_ARA_MS;
      if (aralik) pomoYariOldu = true;
      else if (tatliSesIste(KLIP_POMO)) {
        pomoYariOldu = true;
        spontSon = now;
      }
      break;
    }

    // Uykudan ~4 sn once, bu bosta donemde bir kez. Yarisinda replik (esnemek yerine).
    // Pomodoro calismasinda ne esneme ne uyku.
    if (!gPttHeld && gState == ST_IDLE && !remindOn && !modOverlay && ozel == OY_YOK && esnemeIcin != lastInteractMs
        && gUykuSn >= 10 && pomodoroFaz() != 0
        && (uint32_t)(now - lastInteractMs) + ESNEME_ONCE_MS >= (uint32_t)gUykuSn * 1000UL) {
      esnemeIcin = lastInteractMs;
      bool aralik = spontSon != 0 && (uint32_t)(now - spontSon) < SPONT_ARA_MS;
      bool soyle = !aralik && (esp_random() % 2U) == 0;
      int sa = 0;
      uint8_t tur = KLIP_BOSTA;
      if (yerelSaat(&sa, NULL) && (sa >= 22 || sa < 5)) tur = KLIP_GECE;
      if (soyle && tatliSesIste(tur)) {
        spontSon = now;
        Serial.println(tur == KLIP_GECE ? "[Gece] kendiliginden" : "[Bosta] kendiliginden");
      } else {
        ozel = OY_ESNEME;
        ozelBas = now;
        ozelSure = esnemeSureMs();
        tatliSesIste(KLIP_ESNEME);
        Serial.println("[Esneme] uykum geldi");
      }
    }

    if (yuzOnizleReq != 0 && (yuzOnizleReq != gActiveReqId || (gState != ST_LISTENING && gState != ST_THINKING))) {
      yuzOnizleReq = 0;
    } else if (yuzOnizleReq != 0 && (uint32_t)(now - stateEnterMs) >= EMOTION_HOLD_MS) {
      yuzOnizleReq = 0;
      stateEnterMs = now;
      logStateTransition(ST_IDLE, gLastM, gLastE);
    }

    uint32_t dinleSinir = gOtoDinle ? (VAD_BEKLE_MS + VAD_EN_UZUN_MS + 3000UL) : LISTEN_SAFETY_MS;
    if (gState != ST_LISTENING) gOtoDinle = false;
    if (gState == ST_LISTENING && (now - stateEnterMs >= dinleSinir)) {
      gOtoDinle = false;
      otoSayac = 0;
      gPttHeld = false;
      gActiveReqId = gActiveReqId + 1;
      stateEnterMs = now;
      Serial.println("  [UI] LISTENING emniyet siniri -> IDLE");
      logStateTransition(ST_IDLE, gLastM, gLastE);
    } else if (gState == ST_THINKING && (now - stateEnterMs >= THINKING_SAFETY_MS)) {
      // 40 sn son care. Cevrimdisi cumle karari ag gorevinde (bridgeAsk -> makeOffline).
      // Burada ikinci bir klip/indirme baslatilmaz.
      if (gSelamReq != 0 && gActiveReqId == gSelamReq) {
        gActiveReqId = gActiveReqId + 1;
        gSelamReq = 0;
        gSessizReq = 0;
        stateEnterMs = now;
        lastInteractMs = now;
        Serial.printf("[Selam] 40 sn, acilis cumlesi\r\n");
        if (!sendCmd(CMD_OPENING, 0, gActiveReqId, NULL)) {
          logStateTransition(ST_IDLE, gLastM, gLastE);
        } else {
          logStateTransition(ST_THINKING, gLastM, gLastE);
        }
      } else if (gAnonsReq != 0 && gActiveReqId == gAnonsReq) {
        gActiveReqId = gActiveReqId + 1;
        gAnonsReq = 0;
        gSessizReq = 0;
        Serial.printf("[Sayac] anons 40 sn, ekranda goster\r\n");
        anonsMetinAscii(talkScreenCopy, sizeof(talkScreenCopy));
        remindOn = true;
        remindStartMs = now;
        stateEnterMs = now;
        lastInteractMs = now;
        modOverlay = false;
        modTekBas = 0;
        logStateTransition(ST_IDLE, gLastM, gLastE);
        if (gOledOk) drawTalkScreen(talkScreenCopy);
      } else {
        gActiveReqId = gActiveReqId + 1;
        lastInteractMs = now;
        stateEnterMs = now;
        modOverlay = false;
        modTekBas = 0;
        Serial.println("  [UI] THINKING 40 sn emniyet siniri -> IDLE");
        logStateTransition(ST_IDLE, gLastM, gLastE);
      }
    } else if (gState == ST_TALKING && (now - stateEnterMs >= TALK_SAFETY_MS)) {
      gActiveReqId = gActiveReqId + 1;       // eski ses bir dilimde susar
      gPttHeld = false;
      stateEnterMs = now;
      Serial.println("  [UI] TALKING emniyet siniri -> IDLE");
      logStateTransition(ST_IDLE, gLastM, gLastE);
    } else if (gState == ST_HAPPY && (now - stateEnterMs >= happyHoldMs)) {
      stateEnterMs = now;
      logStateTransition(ST_IDLE, gLastM, gLastE);
    } else if (gState == ST_DIZZY && (now - stateEnterMs >= DIZZY_MS)) {
      stateEnterMs = now;
      logStateTransition(ST_IDLE, gLastM, gLastE);
    } else if ((gState == ST_SAD && (now - stateEnterMs >= EMOTION_HOLD_MS))
               || (gState == ST_SURPRISED && (now - stateEnterMs >= surpHoldMs))) {
      stateEnterMs = now;
      logStateTransition(ST_IDLE, gLastM, gLastE);
    } else if (!gPttHeld && gState == ST_IDLE && !remindOn && pomodoroFaz() != 0
               && ((now - lastInteractMs) >= ((uint32_t)gUykuSn * 1000UL))) {
      stateEnterMs = now;
      logStateTransition(ST_SLEEPY, gLastM, gLastE);
    }

    // 8) Saniyede bir bulanik mantik
    if ((now - lastFuzzyMs) >= 1000) {
      lastFuzzyMs = now;

      int sCount = 0;
      for (int k = 0; k < 10; k++) {
        if (petTimes[k] != 0 && (now - petTimes[k]) <= 60000UL) sCount++;
      }
      float hPeak = curBucketMax;
      for (int k = 0; k < 10; k++) {
        if (hBuckets[k] > hPeak) hPeak = hBuckets[k];
      }
      float iSec = (float)(now - lastInteractMs) / 1000.0f;
      if (iSec > 120.0f) iSec = 120.0f;

      float mOut = 50.0f, eOut = 50.0f;
      uint16_t maskOut = 0;
      evalFuzzy((float)sCount, hPeak, iSec, &mOut, &eOut, &maskOut);

      portENTER_CRITICAL(&gOlcumMux);
      gLastS = (float)sCount;
      gLastH = hPeak;
      gLastI = iSec;
      gLastM = mOut;
      gLastE = eOut;
      gFiredMask = maskOut;
      portEXIT_CRITICAL(&gOlcumMux);

      if (gState == ST_IDLE && !modOverlay && !remindOn && gOledOk) applyIdleMood(mOut, eOut);
      {
        int saGece = 0;
        bool gece = gGeceAcik && yerelSaat(&saGece, NULL) && (saGece >= 23 || saGece < 7);
        if (gece != gGeceKis) {
          gGeceKis = gece;
          if (gOledOk) display.dim(gece);
          Serial.printf("[Gece] %s (ekran %s, ses %s)\r\n", gece ? "basladi" : "bitti",
                        gece ? "kisik" : "normal", gece ? "yari" : "normal");
        }
      }
      zamanHdrGuncelle(now);
    }

    // Sicaklik tepkisi: IDLE'da < 18 C titreme, > 30 C erime (saatte en fazla bir, ses yok)
    if (gCanliAcik && !gPttHeld && gState == ST_IDLE && !modOverlay && !remindOn && ozel == OY_YOK
        && !gTepkiCal && pomodoroFaz() != 0) {
      float tSic = currentTempC();
      if (!isnan(tSic) && (gSicaklikSonMs == 0 || (uint32_t)(now - gSicaklikSonMs) >= SICAKLIK_ARA_MS)) {
        if (tSic < SICAKLIK_SOGUK_C) {
          ozel = OY_TITRE;
          ozelBas = now;
          ozelSure = TITREME_MS;
          gSicaklikSonMs = now;
          Serial.printf("[Sicaklik] soguk (%.1f C) -> titreme\r\n", tSic);
        } else if (tSic > SICAKLIK_SICAK_C) {
          ozel = OY_ERIME;
          ozelBas = now;
          ozelSure = ERIME_MS;
          gSicaklikSonMs = now;
          Serial.printf("[Sicaklik] sicak (%.1f C) -> erime\r\n", tSic);
        }
      }
    }

    // Hmm: bu istekte bir kez, THINKING 1800 ms surduyse
    if (gState == ST_THINKING) maybeQueueHmm(now, stateEnterMs);

    // 9) Ekran (~25 FPS). TALKING + yazi kapali: konusma yuzu.
    //    yazi acik: metin durur, RoboEyes cizmez. MOD varken cizim yok.
    // Ozel yuzun suresi doldu ya da durum degisti: RoboEyes'a geri ver
    if (ozel != OY_YOK) {
      bool uygun = (ozel == OY_KALP) ? (gState == ST_HAPPY)
                 : (ozel == OY_SOZ) ? (gState == ST_HAPPY || gState == ST_IDLE)
                 : (ozel == OY_OYUN) ? (gState == ST_THINKING || gState == ST_TALKING
                                       || gState == ST_IDLE || gState == ST_HAPPY)
                 : (ozel == OY_JEST || ozel == OY_DANS) ? (gState == ST_IDLE || gState == ST_HAPPY
                                        || gState == ST_SAD || gState == ST_SURPRISED)
                 : (ozel == OY_MESGUL) ? (gState == ST_THINKING)
                 : (gState == ST_IDLE);
      bool bitti = ozelSure != 0 && (uint32_t)(now - ozelBas) >= ozelSure;
      if (!uygun || bitti) {
        bool nefesTamam = (ozel == OY_NEFES) && uygun && bitti;
        ozel = OY_YOK;
        if (nefesTamam) {
          if (!tatliSesIste(KLIP_NEFESSON)) sendCmd(CMD_SFX, SFX_NOTA, 0, NULL);
          lastInteractMs = now;
          stateEnterMs = now;
          happyHoldMs = 2500;
          Serial.println("[Nefes] tamam");
          logStateTransition(ST_HAPPY, gLastM, gLastE);
        } else if (gOledOk && !modOverlay && !remindOn) {
          applyFaceForState(gState, gLastM, gLastE);
        }
      }
    }
    if (gState != ST_IDLE) gEgikAktif = false;

    // 9) Ekran (~25 FPS). Ozel yuzler ve uyku RoboEyes yerine kendi cizilir.
    if (ozel == OY_NEFES) lastInteractMs = now;     // replik yuzu nefes sayacini durdurmasin
    const SayacKaydi *aktifSayac = sayacEkranSec(now);
    if (gState == ST_LISTENING) aktifSayac = nullptr;
    if (gOledOk && !modOverlay && !remindOn && (now - lastFrameMs) >= 40) {
      lastFrameMs = now;
      // Tepki klibi: konusma agzi. Gunun sozu yazisi, esneme ve kalp gozler ekranda kalir.
      bool tepkiYuz = gTepkiCal && ozel != OY_SOZ && ozel != OY_ESNEME && ozel != OY_KALP
          && gState != ST_LISTENING && gState != ST_THINKING && gState != ST_TALKING;
      if (ozel == OY_TANIT) {
        uint32_t sayfa = (now - ozelBas) / 5000u;
        drawTalkScreen(sayfa == 0 ? "PITIRCIK\nBTS421" :
                       sayfa == 1 ? "Dokunma ve hareket\nMPU6050" : "Bulanik mantik\nRuh hali ekranda");
      } else if (ozel == OY_ALARM) {
        drawTalkScreen(alarmEkran[0] ? alarmEkran : "ALARM\nSusturmak: BUTON 1");
      } else if (ozel == OY_ALKIS) {
        drawTalkScreen("Konusmak icin\nBUTON 1");
      } else if (ozel == OY_MESGUL) {
        drawTalkScreen("Mesgul...\nYanit bekleniyor");
      } else if (aktifSayac) {
        sayacEkraniCiz(*aktifSayac, now);
      } else if (tepkiYuz) {
        if (!tepkiCizildi) talkFaceReset();
        drawTalkFace((DuyguTipi)gTepkiDuygu, now);
      } else if (ozel == OY_OYUN) {
        // Dusunurken animasyon, konusurken sonuc ekranda kalir
        float t = (float)(now - ozelBas) / (float)OYUN_ANIM_MS;
        if (gOyunMsg.hedef == OYUN_ZAR) yuzZar(display, gOyunMsg.veri, (int)gOyunMsg.sn, t);
        else if (gOyunMsg.hedef == OYUN_YAZITURA) yuzYaziTura(display, gOyunMsg.veri[0] != 0, t);
        else yuzTasKagitMakas(display, gOyunMsg.veri[0], gOyunMsg.veri[1], gOyunMsg.veri[2], t);
      } else if (gState == ST_TALKING) {
        if (!gKonusmaYazi) drawTalkFace(pendingEmotion, now);
        else if (sayacCizildi) drawTalkScreen(talkScreenCopy);
      } else if (ozel == OY_KALP) {
        yuzKalpGoz(display, now);
      } else if (ozel == OY_ESNEME) {
        yuzEsneme(display, ozelSure ? (float)(now - ozelBas) / (float)ozelSure : 1.0f);
      } else if (ozel == OY_NEFES) {
        uint32_t gecen = now - ozelBas;
        int tur = (int)(gecen / (2u * NEFES_FAZ_MS)) + 1;
        if (tur > (int)NEFES_TUR) tur = (int)NEFES_TUR;
        uint32_t icinde = gecen % (2u * NEFES_FAZ_MS);
        int faz = (icinde < NEFES_FAZ_MS) ? 0 : 1;
        float t = (float)(icinde % NEFES_FAZ_MS) / (float)NEFES_FAZ_MS;
        yuzNefes(display, faz, t, tur, (int)NEFES_TUR);
        lastInteractMs = now;                           // egzersizde uyumasin
      } else if (ozel == OY_SOZ) {
        // gunun sozu ekranda duruyor
        int yilGunu = 0;
        if (sayacCizildi && yerelTarih(nullptr, &yilGunu)) drawTalkScreen(gununSozu(yilGunu));
      } else if (ozel == OY_DANS) {
        yuzDans(display, now);
        lastInteractMs = now;                           // dans ederken uyumasin
      } else if (ozel == OY_TITRE) {
        yuzTitreme(display, (float)(now - ozelBas) / (float)TITREME_MS);
      } else if (ozel == OY_ERIME) {
        yuzErime(display, (float)(now - ozelBas) / (float)ERIME_MS);
      } else if (ozel == OY_JEST) {
        uint32_t g = now - ozelBas;
        switch (ozelJest) {
          case JEST_GOZ_KIRP:     yuzGozKirp(display, (float)g / 900.0f); break;
          case JEST_KALP:         yuzKalpGoz(display, now); break;
          case JEST_YILDIZ:       yuzYildizGoz(display, now); break;
          case JEST_UTANMA:       yuzUtanma(display, now); break;
          case JEST_GULME:        yuzGulme(display, now); break;
          case JEST_DUSUNME:      yuzDusunme(display, now); break;
          case JEST_SASKIN_ZIPLA: yuzSaskinZipla(display, (float)g / 1200.0f); break;
          case JEST_UYKULU:       yuzEsneme(display, (float)g / (float)JEST_MS); break;
          case JEST_MERAK:        yuzMerak(display, now); break;
          default:                ozelSure = 1; break;
        }
      } else if (gState == ST_SLEEPY) {
        uint32_t uykuGecen = now - gUykuBasMs;
        if (gCanliAcik && uykuGecen < UYKU_KAPANIS_MS) {
          yuzUykuGecis(display, (float)uykuGecen / (float)UYKU_KAPANIS_MS);
        } else {
          yuzUyku(display, now);
        }
      } else {
        if (gState == ST_THINKING) thinkingFaceTick(now, stateEnterMs);
        if (gState == ST_LISTENING && !gOtoHazirlik) {
          // Dinlerken gozler sese tepki verir
          float hedef = gMikSeviye;
          dinleSeviye += (hedef - dinleSeviye) * (hedef > dinleSeviye ? 0.5f : 0.2f);
          int ek = (int)lroundf(8.0f * dinleSeviye);
          roboEyes.setWidth(42 + ek, 42 + ek);
          roboEyes.setHeight(50 + ek, 50 + ek);
        } else {
          dinleSeviye = 0.0f;
        }
        if (gState == ST_IDLE) {
          // Egik bakis: robot egilince gozler o yone
          bool egik = gHareketAcik && hareketEgik(gHar);
          if (egik) {
            if (!gEgikAktif) {
              gEgikAktif = true;
              roboEyes.setIdleMode(OFF);
            }
            roboEyes.setPosition(hareketBakis(gHar));
          } else if (gEgikAktif) {
            gEgikAktif = false;
            applyIdleMood(gLastM, gLastE);
          }
          // Canli bosta: ara sira bir koseye irkilip bakar
          if (!gEgikAktif && canliBitis == 0 && (int32_t)(now - canliSonraki) >= 0) {
            canliSonraki = now + 20000u + (esp_random() % 20001u);
            if (gLastE >= 35.0f && pomodoroFaz() != 0 && (uint32_t)(now - lastInteractMs) >= 10000u) {
              static const uint8_t koseler[4] = { NE, SE, SW, NW };
              roboEyes.setIdleMode(OFF);
              roboEyes.setPosition(koseler[esp_random() % 4u]);
              roboEyes.setWidth(40, 40);
              roboEyes.setHeight(40, 40);
              canliBitis = now + 600u;
              canliSayac++;
              if (canliSayac % 3 == 0) sendCmd(CMD_SFX, SFX_CIVIL, 0, NULL);
            }
          }
        }
        if (canliBitis != 0 && (int32_t)(now - canliBitis) >= 0) {
          canliBitis = 0;
          if (gState == ST_IDLE && !gEgikAktif) applyIdleMood(gLastM, gLastE);
        }
        if (gCanliAcik) {
          if (gUyanKirpMs != 0 && (int32_t)(now - gUyanKirpMs) >= 0) {
            gUyanKirpMs = 0;
            if (gState == ST_IDLE || gState == ST_HAPPY) roboEyes.blink();
          }
          if (gState == ST_IDLE && !gEgikAktif && canliBitis == 0 && pomodoroFaz() != 0) {
            if (ciftKirpIkinci != 0 && (int32_t)(now - ciftKirpIkinci) >= 0) {
              ciftKirpIkinci = 0;
              roboEyes.blink();
            } else if (ciftKirpIkinci == 0 && (int32_t)(now - ciftKirpSonraki) >= 0) {
              ciftKirpSonraki = now + 15000u + (esp_random() % 15001u);
              roboEyes.blink();
              ciftKirpIkinci = now + CIFT_KIRP_ARA_MS;
              roboEyes.blinktimer = now + 3500u;
            }
          } else {
            ciftKirpIkinci = 0;
          }
          if (gState == ST_IDLE && gYumusakGecis != 0) {
            uint32_t gecenY = now - gYumusakBasMs;
            if (gecenY >= YUMUSAK_GECIS_MS) {
              gYumusakGecis = 0;
            } else {
              float rem = 1.0f - cizYumusat((float)gecenY / (float)YUMUSAK_GECIS_MS);
              if (gYumusakGecis == 1) roboEyes.eyelidsHappyBottomOffset = (byte)lroundf(rem * 36.0f);
              else roboEyes.eyelidsTiredHeight = (byte)lroundf(rem * 36.0f);
            }
          }
        }
        roboEyes.update();
      }
      sayacCizildi = aktifSayac != nullptr;
      tepkiCizildi = !sayacCizildi && tepkiYuz;
    }
    if (gState != ST_THINKING) thinkingAnimClear();
    gBostaYuz = (gState == ST_IDLE && !modOverlay && !remindOn && ozel == OY_YOK) ? 1 : 0;

    vTaskDelay(pdMS_TO_TICKS(20));
  }
}

// --------------------------- SETUP VE LOOP ----------------------------------
static void haltPsram() {
  Serial.println("PSRAM yok: Araclar > PSRAM = OPI PSRAM olmali");
  if (gOledOk) {
    display.clearDisplay();
    display.setTextSize(1);
    display.setTextColor(SSD1306_WHITE);
    display.setCursor(0, 8);
    display.println("PSRAM yok:");
    display.println("Araclar > PSRAM =");
    display.println("OPI PSRAM olmali");
    display.display();
  }
  for (;;) delay(1000);
}

void setup() {
  pinMode(PIN_BTN_PTT, INPUT_PULLUP);
  pinMode(PIN_BTN_MOD, INPUT_PULLUP);
  pinMode(PIN_TOUCH, INPUT);                 // TTP223B: HIGH = dokunuldu (ek direnc yok)

  Serial.setRxBufferSize(1024);
  Serial.setTxBufferSize(4096);
  Serial.begin(115200);
  Serial.setTxTimeoutMs(1);             // host okumuyorsa log bloklamasin; 4 KB tampon /durum'u keser
#if SOC_USB_SERIAL_JTAG_SUPPORTED
  {
    // HWCDC::begin() RX FIFO'yu bosaltmadan kesme bayragini siler: artik bayt PC yazmalarini kilitler.
    uint8_t artik[64];
    int koruma = 0;
    while (usb_serial_jtag_ll_rxfifo_data_available() && koruma++ < 16) {
      gUsbRxBootDrain += usb_serial_jtag_ll_read_rxfifo(artik, sizeof(artik));
    }
    usb_serial_jtag_ll_clr_intsts_mask(USB_SERIAL_JTAG_INTR_SERIAL_OUT_RECV_PKT);
    usb_serial_jtag_ll_ena_intr_mask(USB_SERIAL_JTAG_INTR_SERIAL_OUT_RECV_PKT);
  }
#endif
  uint32_t t0 = millis();
  while (!Serial && (millis() - t0) < 2000) delay(10);
  Serial.println();
  Serial.printf("Pitircik aciliyor (%s)...\r\n", YAZILIM_SURUMU);
#if SOC_USB_SERIAL_JTAG_SUPPORTED
  if (gUsbRxBootDrain > 0) Serial.printf("[Seri] acilis RX FIFO temizlendi (%lu bayt)\r\n", (unsigned long)gUsbRxBootDrain);
#endif
  {
    char id[9];
    oturumUret(id);
    oturumYaz(id);
    Serial.printf("[Hafiza] oturum %s\r\n", id);
  }

  xTextMutex = xSemaphoreCreateMutex();
  xFuzzyMutex = xSemaphoreCreateMutex();
  xAmpMutex = xSemaphoreCreateMutex();
  qCmd = xQueueCreate(QCMD_LEN, sizeof(NetCmd));
  qEvt = xQueueCreate(8, sizeof(NetEvt));
  qHmm = xQueueCreate(3, sizeof(SesIstek));
  qEylem = xQueueCreate(6, sizeof(EylemMsg));
  qUzak = xQueueCreate(QUZAK_LEN, sizeof(UzakCmd));
  if (!xTextMutex || !xFuzzyMutex || !xAmpMutex || !qCmd || !qEvt || !qHmm) {
    Serial.println("[Baslatma] Temel kuyruk veya kilit icin bellek yetersiz. Gorevler baslatilmadi.");
    return;
  }
  if (!qEylem) Serial.printf("[Sayac] kuyruk kurulamadi\r\n");
  if (!qUzak) Serial.printf("[Uzak] kuyruk kurulamadi\r\n");

  // Kalici ayarlar
  prefs.begin("pitircik", false);
  prefs.getString("ssid", "").toCharArray(gSsid, sizeof(gSsid));
  prefs.getString("pass", "").toCharArray(gPass, sizeof(gPass));
  prefs.getString("kopru_ip", "").toCharArray(gKopruIp, sizeof(gKopruIp));
  gKopruPort = (uint16_t)prefs.getInt("kopru_port", 5000);
  gSes = constrain(prefs.getInt("ses", 50), 0, 100);
  gHmmAcik = prefs.getBool("hmm", true);
  gKonusmaYazi = prefs.getBool("yazi", false);
  gHareketAcik = prefs.getBool("hareket", true);
  gSohbetAcik = prefs.getBool("sohbet", false);
  gAlkisAcik = prefs.getBool("alkis", true);
  gCanliAcik = prefs.getBool("canli", true);
  gGeceAcik = prefs.getBool("gece", true);
  prefs.getString("robot_key", gRobotAnahtari, sizeof(gRobotAnahtari));
  Preferences alarmPrefs;
  if (alarmPrefs.begin("alarm", true)) {
    alarmPrefs.getString("son", gAlarmDenendi, sizeof(gAlarmDenendi));
    alarmPrefs.end();
  }
  gSicOfset = constrain(prefs.getFloat("sic_ofset", 0.0f), -15.0f, 15.0f);
  gSozGun = prefs.getInt("soz_gun", 0);
  gUykuSn = constrain(prefs.getInt("uyku_sn", 60), 3, 3600);
  gMicShift = constrain(prefs.getInt("mik_shift", 14), 8, 20);

  // I2C: yalnizca uiTask'tan sonra dokunulur; burada oz-test icin ilk kurulum
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(400000);
  if (display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) gOledOk = true;
  else if (display.begin(SSD1306_SWITCHCAPVCC, 0x3D)) gOledOk = true;
  else Serial.println("[UI] OLED bulunamadi (0x3C/0x3D)!");
  if (gOledOk) { display.clearDisplay(); display.display(); }
  gMpuOk = initMpuRaw();
  if (!gMpuOk) Serial.println("[UI] MPU6050 bulunamadi (0x68) -> sallama kapali");

  // PSRAM tamponlari (bir kez). gRecRaw basarisizsa eski kirpan yol kalir.
  gRecBuf = (int16_t *)ps_malloc(REC_MAX_BYTES);
  gPlayBuf = (int16_t *)ps_malloc(PLAY_MAX_BYTES);
  if (!gRecBuf || !gPlayBuf) haltPsram();
  if (PARCA_ONDEN_INDIR) {
    gPlayBuf2 = (int16_t *)ps_malloc(PLAY_MAX_BYTES);
    if (!gPlayBuf2) Serial.println("[Ses] ikinci ses tamponu ayrilamadi (512 KB) -> parcalar sirali iner");
  }
  gRecRaw = (float *)ps_malloc((size_t)REC_MAX_SAMPLES * sizeof(float));
  if (!gRecRaw) Serial.println("[Kayit] gRecRaw ayrilamadi (384 KB) -> eski kirpan yol");

  // I2S: once mikrofon, sonra amfi (mic_test / ses_test'te dogrulanan ayarlar)
  micI2S.setTimeout(200);
  micI2S.setPins(PIN_MIC_SCK, PIN_MIC_WS, -1, PIN_MIC_SD);
  gMicOk = micI2S.begin(I2S_MODE_STD, AUDIO_RATE, I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO, I2S_STD_SLOT_LEFT);
  if (!gMicOk) Serial.println("MIKROFON BASLATILAMADI");
  ampI2S.setPins(PIN_AMP_BCLK, PIN_AMP_LRC, PIN_AMP_DIN, -1);
  gAmpOk = ampI2S.begin(I2S_MODE_STD, AUDIO_RATE, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_STEREO);
  if (!gAmpOk) Serial.println("AMFI BASLATILAMADI");

  initFuzzy();

  // UI'nin (2) ustunde: ekran cizilirken de ornekler. Acilamazsa UI kendisi ornekler.
  if (xTaskCreatePinnedToCore(girdiTask, "girdiTask", 2048, NULL, 3, &gGirdiTask, 1) != pdPASS) {
    gGirdiTask = NULL;
    gGirdiElek = 2;
    Serial.println("[Baslatma] Girdi gorevi baslatilamadi; butonlar UI dongusunde ornekleniyor.");
  }
  if (xTaskCreatePinnedToCore(uiTask, "uiTask", 8192, NULL, 2, &gUiTask, 1) != pdPASS) {
    Serial.println("[Baslatma] UI gorevi baslatilamadi.");
    return;
  }
  if (xTaskCreatePinnedToCore(netTask, "netTask", 16384, NULL, 1, &gNetTask, 0) != pdPASS) {
    Serial.println("[Baslatma] Ag ve ses gorevi baslatilamadi.");
    return;
  }
  // UI (2) altinda. Net HTTP'de blokluyken klip calar.
  if (xTaskCreatePinnedToCore(hmmTask, "hmmTask", 4096, NULL, 1, &gHmmTask, 0) != pdPASS) {
    gHmmAcik = false;
    Serial.println("[Baslatma] Hmm gorevi baslatilamadi.");
  }
}

void loop() {
  vTaskDelay(portMAX_DELAY);
}
