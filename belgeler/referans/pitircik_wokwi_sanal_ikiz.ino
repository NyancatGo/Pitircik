// Pitircik — Wokwi Sanal Ikizi (BTS421 Robotik Programlama)
// ESP32-S3 N16R8 + OLED SSD1306 + MPU6050 + Butonlar + Bulanik Mantik (eFLL) + DeepSeek
// Not: Wokwi I2S simule etmedigi icin mikrofon ve amfi ozel cip yer tutucusudur.

#include <Arduino.h>
#include <Wire.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <HTTPClient.h>
#include <ArduinoJson.h>
#include <Fuzzy.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>
#include <FluxGarage_RoboEyes.h>
#include <math.h>
#include <string.h>

// --------------------------- SABITLER ve PINLER -----------------------------
#define PIN_MIC_WS        4
#define PIN_MIC_SCK       5
#define PIN_MIC_SD        6
#define PIN_AMP_DIN       7
#define PIN_AMP_BCLK      15
#define PIN_AMP_LRC       16
#define PIN_AMP_SD        17

#define PIN_BTN_MOD       39
#define PIN_BTN_PTT       40
#define PIN_I2C_SDA       41
#define PIN_I2C_SCL       42
#define PIN_TOUCH         47

#define SCREEN_W          128
#define SCREEN_H          64
#define MPU_ADDR          0x68

// Demo ayari: sahnede 20 sn (gercek cihazda 60 sn)
#define UYKU_SN           20

#define DEBOUNCE_MS        40
#define HAPPY_TOUCH_MS     2000
#define EMOTION_HOLD_MS    3000
#define DIZZY_MS           2500
#define MOD_INFO_MS        4000
#define KEY_PROMPT_MS      30000
#define YZ_TOPLAM_MS       15000UL
#define THINKING_SAFETY_MS 18000UL

static const char *WIFI_SSID = "Wokwi-GUEST";
static const char *WIFI_PASS = "";

// DeepSeek API uclari (Wokwi sanal ikizi: DeepSeek -> cevrimdisi)
static const char *DEEPSEEK_MODELS_URL =
  "https://api.deepseek.com/models";
static const char *DEEPSEEK_CHAT_URL =
  "https://api.deepseek.com/chat/completions";
static const char *DEEPSEEK_MODEL_ID = "deepseek-flash";

// Cevrimdisi mod icin ASCII hazir cumleler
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

// --------------------------- DURUMLAR VE KUYRUKLAR --------------------------
enum PitircikState {
  ST_IDLE = 0,
  ST_LISTENING,
  ST_THINKING,
  ST_TALKING,
  ST_HAPPY,
  ST_SAD,
  ST_SURPRISED,
  ST_DIZZY,
  ST_SLEEPY
};

enum DuyguTipi {
  DUYGU_NOTR = 0,
  DUYGU_MUTLU,
  DUYGU_UZGUN,
  DUYGU_SASKIN
};

struct UiToNetMsg {
  uint32_t reqId;
  char soru[256];
  float sicaklikC; // NAN = bilinmiyor
};

struct NetToUiMsg {
  uint32_t reqId;
  DuyguTipi duygu;
  bool gercekCevap;
};

static QueueHandle_t qUiToNet = NULL;
static QueueHandle_t qNetToUi = NULL;
static SemaphoreHandle_t xTextMutex = NULL;
static SemaphoreHandle_t xFuzzyMutex = NULL;

// Paylasilan cevap metni (xTextMutex ile korunur)
static char gSharedEkran[160] = "";

// API anahtari yalnizca RAM'de tutulur; seri porta veya loga yazilmaz.
static char gDeepseekKey[128] = "";
static volatile bool gDeepseekOk = false;
static volatile bool gForceOffline = false;
static volatile bool gWifiConnected = false;
static volatile bool gAwaitingKey = true;
static volatile bool gNeedKeyCheck = false;
static volatile uint32_t gActiveReqId = 0;
static volatile uint32_t gKeyPromptStartMs = 0;
static volatile uint32_t gKeyPromptTimeoutMs = KEY_PROMPT_MS;
static volatile int gOfflineIdx = 0;

// Canli durum ozeti (/durum komutu icin)
static volatile PitircikState gState = ST_IDLE;
static volatile float gLastM = 50.0f;
static volatile float gLastE = 50.0f;
static volatile float gLastS = 0.0f;
static volatile float gLastH = 0.0f;
static volatile float gLastI = 0.0f;
// MPU6050 ic sicaklik sensoru: cipin kendi sicakligi, oda sicakligindan birkac derece yuksek olabilir
static volatile float gMpuTempC = NAN;      // sensorden son okunan deger
static volatile float gTempOverrideC = NAN; // /sicaklik ile demo icin elle verilen deger (NAN = kapali)
static float currentTempC(); // asagida tanimli
static volatile uint16_t gFiredMask = 0;

// --------------------------- EKRAN VE ROBOEYES ------------------------------
Adafruit_SSD1306 display(SCREEN_W, SCREEN_H, &Wire, -1);
RoboEyes<Adafruit_SSD1306> roboEyes(display);
static bool gOledOk = false;
static bool gMpuOk = false;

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

static void initFuzzy() {
  gFuzzy = new Fuzzy();

  // Girdi 1: S (sevilme sikligi, 0..10)
  FuzzyInput *inS = new FuzzyInput(1);
  FuzzySet *sAz   = new FuzzySet(0, 0, 1, 3);
  FuzzySet *sOrta = new FuzzySet(1, 3.5, 3.5, 6);
  FuzzySet *sCok  = new FuzzySet(4, 7, 10, 10);
  inS->addFuzzySet(sAz);
  inS->addFuzzySet(sOrta);
  inS->addFuzzySet(sCok);
  gFuzzy->addFuzzyInput(inS);

  // Girdi 2: H (sallanma siddeti, 0..2 g)
  FuzzyInput *inH = new FuzzyInput(2);
  FuzzySet *hSakin = new FuzzySet(0, 0, 0.2, 0.5);
  FuzzySet *hHafif = new FuzzySet(0.3, 0.7, 0.7, 1.1);
  FuzzySet *hSert  = new FuzzySet(0.9, 1.3, 2, 2);
  inH->addFuzzySet(hSakin);
  inH->addFuzzySet(hHafif);
  inH->addFuzzySet(hSert);
  gFuzzy->addFuzzyInput(inH);

  // Girdi 3: I (ilgisizlik suresi, 0..120 sn)
  FuzzyInput *inI = new FuzzyInput(3);
  FuzzySet *iYeni  = new FuzzySet(0, 0, 10, 30);
  FuzzySet *iBiraz = new FuzzySet(15, 40, 40, 70);
  FuzzySet *iUzun  = new FuzzySet(50, 80, 120, 120);
  inI->addFuzzySet(iYeni);
  inI->addFuzzySet(iBiraz);
  inI->addFuzzySet(iUzun);
  gFuzzy->addFuzzyInput(inI);

  // Cikti 1: M (mutluluk, 0..100)
  FuzzyOutput *outM = new FuzzyOutput(1);
  FuzzySet *mUzgun  = new FuzzySet(0, 0, 20, 40);
  FuzzySet *mNormal = new FuzzySet(30, 50, 50, 70);
  FuzzySet *mMutlu  = new FuzzySet(60, 80, 100, 100);
  outM->addFuzzySet(mUzgun);
  outM->addFuzzySet(mNormal);
  outM->addFuzzySet(mMutlu);
  gFuzzy->addFuzzyOutput(outM);

  // Cikti 2: E (enerji, 0..100)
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
    if (gFuzzy->isFiredRule(r)) {
      mask |= (uint16_t)(1u << r);
    }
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

// --------------------------- METIN ve ASCII YARDIMCILARI --------------------
// UTF-8 Turkce harfleri SSD1306 ASCII fontu icin temizler; satir basina en fazla 21 karakter, 4 satir.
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
      if (c2 == 0x87) rep = 'C';       // Ç
      else if (c2 == 0xA7) rep = 'c';  // ç
      else if (c2 == 0x96) rep = 'O';  // Ö
      else if (c2 == 0xB6) rep = 'o';  // ö
      else if (c2 == 0x9C) rep = 'U';  // Ü
      else if (c2 == 0xBC) rep = 'u';  // ü
      dst[o++] = rep;
      i += 2;
    } else if (c == 0xC4 && src[i + 1] != '\0') {
      uint8_t c2 = (uint8_t)src[i + 1];
      char rep = '?';
      if (c2 == 0x9E) rep = 'G';       // Ğ
      else if (c2 == 0x9F) rep = 'g';  // ğ
      else if (c2 == 0xB0) rep = 'I';  // İ
      else if (c2 == 0xB1) rep = 'i';  // ı
      dst[o++] = rep;
      i += 2;
    } else if (c == 0xC5 && src[i + 1] != '\0') {
      uint8_t c2 = (uint8_t)src[i + 1];
      char rep = '?';
      if (c2 == 0x9E) rep = 'S';       // Ş
      else if (c2 == 0x9F) rep = 's';  // ş
      dst[o++] = rep;
      i += 2;
    } else {
      // Diger cok baytli UTF-8 dizisini atla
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
    // Sonraki kelimeyi olc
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

static void drawModScreen(float valM, float valE, float valS, float valH, float valI, uint16_t mask) {
  if (!gOledOk) return;
  char rulesBuf[32];
  formatFiredRules(mask, rulesBuf, sizeof(rulesBuf));

  display.clearDisplay();
  display.setTextSize(1);
  display.setTextColor(SSD1306_WHITE);
  display.setCursor(0, 4);
  display.printf("M:%d  E:%d", (int)lroundf(valM), (int)lroundf(valE));
  display.setCursor(0, 18);
  display.printf("S:%d H:%.1f I:%d", (int)lroundf(valS), valH, (int)lroundf(valI));
  display.setCursor(0, 34);
  display.print("Kurallar:");
  display.setCursor(0, 46);
  // 21 karakterlik ilk satiri sigdir
  char rLine[22];
  strncpy(rLine, rulesBuf, 21);
  rLine[21] = '\0';
  display.print(rLine);
  float tc = currentTempC();
  if (!isnan(tc)) {
    display.setCursor(0, 56);
    display.printf("Sicaklik: %d C", (int)lroundf(tc));
  }
  display.display();
}

// --------------------------- MPU6050 HAM WIRE -------------------------------
static bool initMpuRaw() {
  Wire.beginTransmission(MPU_ADDR);
  Wire.write(0x6B); // PWR_MGMT_1
  Wire.write(0x00); // Uyandir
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
  // TEMP_OUT (0x41-0x42): C = ham / 340 + 36.53 (MPU-6050 register haritasi)
  int16_t rt = (int16_t)((b[6] << 8) | b[7]);
  gMpuTempC = (float)rt / 340.0f + 36.53f;
  return true;
}

// Yapay zekaya giden sicaklik: demo degeri verilmisse o, yoksa sensor
static float currentTempC() {
  float o = gTempOverrideC;
  if (!isnan(o)) return o;
  return gMpuTempC;
}

// --------------------------- ROBOEYES YARDIMCILARI --------------------------
static void applyIdleMood(float valM, float valE) {
  // Normal goz boyutuna don
  roboEyes.setWidth(36, 36);
  roboEyes.setHeight(36, 36);
  roboEyes.setBorderradius(8, 8);
  roboEyes.setSpacebetween(10);
  roboEyes.setHFlicker(OFF, 0);
  roboEyes.setCuriosity(OFF);
  roboEyes.setSweat(OFF);
  roboEyes.setAutoblinker(ON, 3, 2);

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

static void logStateTransition(PitircikState nextSt, float valM, float valE) {
  gState = nextSt;
  Serial.printf("[%7lu ms] Durum -> %s\r\n", (unsigned long)millis(), stateName(nextSt));
  digitalWrite(PIN_AMP_SD, (nextSt == ST_TALKING) ? HIGH : LOW);
  applyFaceForState(nextSt, valM, valE);
}

// --------------------------- DEEPSEEK HTTPS (CORE 0) ------------------------
static DuyguTipi parseDuygu(const char *s) {
  if (!s) return DUYGU_NOTR;
  if (strcmp(s, "mutlu") == 0) return DUYGU_MUTLU;
  if (strcmp(s, "uzgun") == 0) return DUYGU_UZGUN;
  if (strcmp(s, "saskin") == 0) return DUYGU_SASKIN;
  return DUYGU_NOTR;
}

static bool hasNonWhitespace(const char *s) {
  if (!s) return false;
  for (size_t i = 0; s[i] != '\0'; i++) {
    char c = s[i];
    if (c != ' ' && c != '\t' && c != '\r' && c != '\n') return true;
  }
  return false;
}

static bool callDeepseekEndpoint(const char *soru, float sicaklikC, uint32_t budgetMs,
                                 char *outCevapTr, size_t cevapLen,
                                 char *outEkranAscii, size_t ekranLen,
                                 DuyguTipi *outDuygu, uint32_t *elapsedMs, int *outHttpCode) {
  if (budgetMs < 1000UL) budgetMs = 1000UL;
  uint32_t budgetSec = (budgetMs + 999UL) / 1000UL;
  if (budgetSec < 2UL) budgetSec = 2UL;

  WiFiClientSecure client;
  client.setInsecure(); // yalnizca demo (Wokwi sertifika depolamadan baglanti)
  client.setHandshakeTimeout(budgetSec);
  client.setTimeout(budgetSec);

  HTTPClient http;
  http.setReuse(false);
  http.setConnectTimeout((int32_t)budgetMs);
  http.setTimeout((uint16_t)((budgetMs > 65000UL) ? 65000UL : budgetMs));
  if (!http.begin(client, DEEPSEEK_CHAT_URL)) {
    Serial.println("  [DeepSeek] http.begin basarisiz");
    *outHttpCode = -1;
    return false;
  }

  String authHdr = "Bearer ";
  authHdr += gDeepseekKey;
  http.addHeader("Content-Type", "application/json");
  http.addHeader("Authorization", authHdr);

  JsonDocument reqDoc;
  reqDoc["model"] = DEEPSEEK_MODEL_ID;
  reqDoc["thinking"]["type"] = "disabled";
  reqDoc["response_format"]["type"] = "json_object";
  reqDoc["max_tokens"] = 300;
  reqDoc["stream"] = false;

  JsonArray msgs = reqDoc["messages"].to<JsonArray>();
  JsonObject sysMsg = msgs.add<JsonObject>();
  sysMsg["role"] = "system";
  String sysText =
    "Sen Pitircik adli masada duran sevimli bir yapay zeka masa arkadasisin. "
    "Kullaniciya Turkce, sicak ve ogrenci dostu bir dille cevap ver. "
    "En fazla 2 kisa cumle (~25 kelime) yaz. "
    "Yanitini yalnizca gecerli bir json nesnesi olarak ver; json sema ornegi: "
    "{\"cevap\":\"...\",\"duygu\":\"mutlu|uzgun|saskin|notr\",\"ekran\":\"...\"}. "
    "duygu alani yalnizca mutlu, uzgun, saskin veya notr olmali. "
    "ekran alaninda Turkce karakterleri ASCII'ye cevir (g,s,i,I,o,u,c) ve en fazla 4 satir x 21 karakter yaz.";
  if (!isnan(sicaklikC)) {
    char tbuf[400];
    snprintf(tbuf, sizeof(tbuf),
      " Baglam: Pitircik'in ic sicaklik sensoru yaklasik %d C gosteriyor. "
      "Bu cipin kendi sicakligi, oda sicakligindan birkac derece yuksek olabilir. "
      "Soru sicaklik, hava ya da nasil oldugunla ilgiliyse sicakliga kisaca ve esprili degin; "
      "ilgisiz sorularda hic bahsetme; bunu kesin oda sicakligi diye sunma.",
      (int)lroundf(sicaklikC));
    sysText += tbuf;
  }
  sysMsg["content"] = sysText;

  JsonObject usrMsg = msgs.add<JsonObject>();
  usrMsg["role"] = "user";
  usrMsg["content"] = soru;

  String payload;
  serializeJson(reqDoc, payload);

  uint32_t t0 = millis();
  int code = http.POST(payload);
  *elapsedMs = millis() - t0;
  *outHttpCode = code;

  if (code != 200) {
    Serial.printf("  [DeepSeek] HTTP %d (%s) (%lu ms)\r\n",
                  code, http.errorToString(code).c_str(), (unsigned long)(*elapsedMs));
    http.end();
    return false;
  }

  String body = http.getString();
  http.end();

  JsonDocument respDoc;
  DeserializationError err = deserializeJson(respDoc, body);
  if (err) {
    Serial.printf("  [DeepSeek] Yanit JSON hatasi: %s\r\n", err.c_str());
    return false;
  }

  const char *contentStr = respDoc["choices"][0]["message"]["content"];
  if (!hasNonWhitespace(contentStr)) {
    Serial.println("  [DeepSeek] Bos veya yalnizca bosluk iceren yanit dondu.");
    return false;
  }

  JsonDocument innerDoc;
  err = deserializeJson(innerDoc, contentStr);
  if (err) {
    Serial.printf("  [DeepSeek] Ic JSON hatasi: %s\r\n", err.c_str());
    return false;
  }

  const char *cevapStr = innerDoc["cevap"] | "";
  const char *duyguStr = innerDoc["duygu"] | "notr";
  const char *ekranStr = innerDoc["ekran"] | "";

  strncpy(outCevapTr, cevapStr, cevapLen - 1);
  outCevapTr[cevapLen - 1] = '\0';

  const char *srcForScreen = hasNonWhitespace(ekranStr) ? ekranStr : cevapStr;
  turkishToAscii(srcForScreen, outEkranAscii, ekranLen);
  *outDuygu = parseDuygu(duyguStr);
  return hasNonWhitespace(outEkranAscii);
}

// --------------------------- NET TASK (CORE 0) ------------------------------
static void runAiChecks() {
  if (gDeepseekKey[0] == '\0') {
    gDeepseekOk = false;
    Serial.println("[YZ] Kontrol: DeepSeek ulasilamiyor (anahtar yok)");
    return;
  }
  if (WiFi.status() != WL_CONNECTED) {
    gDeepseekOk = false;
    Serial.println("[YZ] Kontrol: DeepSeek ulasilamiyor (Wi-Fi yok)");
    return;
  }

  WiFiClientSecure client;
  client.setInsecure(); // yalnizca demo (Wokwi sertifika depolamadan baglanti)
  client.setHandshakeTimeout(8);
  client.setTimeout(8);

  HTTPClient http;
  http.setReuse(false);
  http.setConnectTimeout(8000);
  http.setTimeout(8000);
  if (!http.begin(client, DEEPSEEK_MODELS_URL)) {
    gDeepseekOk = false;
    Serial.println("[YZ] Kontrol: DeepSeek ulasilamiyor (HTTP -1)");
    return;
  }
  String authHdr = "Bearer ";
  authHdr += gDeepseekKey;
  http.addHeader("Authorization", authHdr);
  uint32_t t0 = millis();
  int code = http.GET();
  uint32_t ms = millis() - t0;
  http.end();
  if (code == 200) {
    gDeepseekOk = true;
    Serial.printf("[YZ] Kontrol: DeepSeek HAZIR (HTTP 200, %lu ms)\r\n", (unsigned long)ms);
  } else {
    gDeepseekOk = false;
    Serial.printf("[YZ] Kontrol: DeepSeek ulasilamiyor (HTTP %d)\r\n", code);
  }
}

static void netTask(void *pv) {
  (void)pv;
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASS, 6);

  uint32_t t0 = millis();
  while (WiFi.status() != WL_CONNECTED && (millis() - t0) < 10000) {
    vTaskDelay(pdMS_TO_TICKS(250));
  }
  gWifiConnected = (WiFi.status() == WL_CONNECTED);
  if (gWifiConnected) {
    Serial.printf("[Ag] Wi-Fi baglandi (%s)\r\n", WiFi.localIP().toString().c_str());
  } else {
    Serial.println("[Ag] Wi-Fi baglanamadi -> cevrimdisi mod yedegi hazir.");
  }

  UiToNetMsg req;
  for (;;) {
    if (gNeedKeyCheck && !gAwaitingKey) {
      if (WiFi.status() != WL_CONNECTED && gDeepseekKey[0] != '\0') {
        uint32_t wStart = millis();
        while (WiFi.status() != WL_CONNECTED && (millis() - wStart) < 8000UL) {
          vTaskDelay(pdMS_TO_TICKS(200));
        }
      }
      gNeedKeyCheck = false;
      runAiChecks();
    }

    if (xQueueReceive(qUiToNet, &req, pdMS_TO_TICKS(200)) == pdTRUE) {
      char cevapTr[256] = "";
      char ekranAscii[160] = "";
      DuyguTipi duygu = DUYGU_NOTR;
      bool gotReal = false;
      int usedHttp = 0;
      uint32_t usedMs = 0;

      if (!gForceOffline && WiFi.status() == WL_CONNECTED && gDeepseekKey[0] != '\0') {
        gotReal = callDeepseekEndpoint(req.soru, req.sicaklikC, YZ_TOPLAM_MS,
                                       cevapTr, sizeof(cevapTr),
                                       ekranAscii, sizeof(ekranAscii),
                                       &duygu, &usedMs, &usedHttp);
      }

      if (gotReal) {
        Serial.printf("[YZ] Cevap veren: DeepSeek (HTTP %d, %lu ms)\r\n",
                      usedHttp, (unsigned long)usedMs);
        Serial.printf("  Cevap (TR): %s\r\n", cevapTr);
      } else {
        Serial.println("[YZ] Cevap veren: Cevrimdisi");
        vTaskDelay(pdMS_TO_TICKS(600)); // THINKING animasyonu gorunsun
        int idx = gOfflineIdx % OFFLINE_COUNT;
        gOfflineIdx++;
        strncpy(ekranAscii, OFFLINE_EKRAN[idx], sizeof(ekranAscii) - 1);
        ekranAscii[sizeof(ekranAscii) - 1] = '\0';
        duygu = DUYGU_NOTR;
        Serial.printf("  [Cevrimdisi] %s\r\n", ekranAscii);
      }

      // Gec kalan cevap UI emniyet zaman asimiyla iptal edildiyse paylasilan metni ezme
      if (req.reqId == gActiveReqId) {
        xSemaphoreTake(xTextMutex, portMAX_DELAY);
        strncpy(gSharedEkran, ekranAscii, sizeof(gSharedEkran) - 1);
        gSharedEkran[sizeof(gSharedEkran) - 1] = '\0';
        xSemaphoreGive(xTextMutex);

        NetToUiMsg resp;
        resp.reqId = req.reqId;
        resp.duygu = duygu;
        resp.gercekCevap = gotReal;
        xQueueSend(qNetToUi, &resp, portMAX_DELAY);
      } else {
        Serial.println("  [YZ] Gec gelen yanit yok sayildi (18 sn emniyet siniri asilmisti).");
      }
    }
  }
}

// --------------------------- UI TASK (CORE 1) -------------------------------
static void printHelp() {
  Serial.println("Komutlar: /cevrimdisi | /cevrimici | /anahtar | /durum | /bulanik S H I | /sicaklik [C|sensor] | /yuz <ad> | /yardim");
}

static void uiTask(void *pv) {
  (void)pv;

  // Wire'a yalnizca uiTask dokunur
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(400000);

  if (display.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    gOledOk = true;
  } else if (display.begin(SSD1306_SWITCHCAPVCC, 0x3D)) {
    gOledOk = true;
  } else {
    gOledOk = false;
    Serial.println("[UI] OLED bulunamadi (0x3C/0x3D)!");
  }

  gMpuOk = initMpuRaw();
  if (!gMpuOk) {
    Serial.println("[UI] MPU6050 bulunamadi (0x68)!");
  }

  if (gOledOk) {
    display.clearDisplay();
    display.display();
    roboEyes.begin(SCREEN_W, SCREEN_H, 25);
    roboEyes.setWidth(36, 36);
    roboEyes.setHeight(36, 36);
    roboEyes.setBorderradius(8, 8);
    roboEyes.setSpacebetween(10);
    roboEyes.setAutoblinker(ON, 3, 2);
  }

  Serial.println("Pitircik hazir");
  logStateTransition(ST_IDLE, 50.0f, 50.0f);

  gAwaitingKey = true;
  gKeyPromptStartMs = millis();
  gKeyPromptTimeoutMs = KEY_PROMPT_MS;
  Serial.println("DeepSeek anahtari (bos Enter = cevrimdisi, 30 sn):");

  // Dokunma penceresi (son 60 sn)
  unsigned long petTimes[10] = {0};
  int petHead = 0;

  // 2 sn tepe sallanma penceresi (10 x 200 ms)
  float hBuckets[10] = {0};
  int hBucketIdx = 0;
  uint32_t lastBucketSwitchMs = millis();
  float curBucketMax = 0.0f;
  bool shakeArmed = true;

  // Buton debounce durumlari
  bool lastTouchRaw = false, stableTouch = false;
  uint32_t touchChgMs = 0;
  bool lastPttRaw = true, stablePtt = true;
  uint32_t pttChgMs = 0;
  bool lastModRaw = true, stableMod = true;
  uint32_t modChgMs = 0;

  uint32_t lastInteractMs = millis();
  uint32_t stateEnterMs = millis();
  uint32_t talkingDurationMs = 4000;
  uint32_t happyHoldMs = HAPPY_TOUCH_MS;
  DuyguTipi pendingEmotion = DUYGU_NOTR;

  bool modOverlay = false;
  uint32_t modStartMs = 0;

  uint32_t lastFuzzyMs = millis();
  uint32_t lastFrameMs = millis();
  char talkScreenCopy[160] = "";

  // Seri giris tamponu
  char serBuf[256];
  size_t serLen = 0;

  for (;;) {
    uint32_t now = millis();

    // 1) Ilk anahtar istemi zaman asimi kontrolu (DeepSeek)
    if (gAwaitingKey && (now - gKeyPromptStartMs >= gKeyPromptTimeoutMs)) {
      gAwaitingKey = false;
      gDeepseekKey[0] = '\0';
      gDeepseekOk = false;
      Serial.println("Anahtar suresi doldu -> cevrimdisi mod.");
      printHelp();
    }

    // 2) Buton ve dokunma okuma (20 ms dongu + 40 ms debounce)
    bool tRaw = (digitalRead(PIN_TOUCH) == HIGH);
    if (tRaw != lastTouchRaw) { lastTouchRaw = tRaw; touchChgMs = now; }
    if ((now - touchChgMs) >= DEBOUNCE_MS && tRaw != stableTouch) {
      stableTouch = tRaw;
      if (stableTouch) {
        // Dokunma yukselis kenari
        petTimes[petHead] = now;
        petHead = (petHead + 1) % 10;
        lastInteractMs = now;
        if (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY) {
          stateEnterMs = now;
          happyHoldMs = HAPPY_TOUCH_MS; // dokunus HAPPY'si 2 sn
          logStateTransition(ST_HAPPY, gLastM, gLastE);
        }
      }
    }

    bool pRaw = (digitalRead(PIN_BTN_PTT) == HIGH);
    if (pRaw != lastPttRaw) { lastPttRaw = pRaw; pttChgMs = now; }
    if ((now - pttChgMs) >= DEBOUNCE_MS && pRaw != stablePtt) {
      stablePtt = pRaw;
      if (!stablePtt) { // BAS-KONUS tiklandi (LOW)
        lastInteractMs = now;
        if (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY) {
          modOverlay = false;
          stateEnterMs = now;
          logStateTransition(ST_LISTENING, gLastM, gLastE);
          Serial.println("Sorunu yaz ve Enter'a bas:");
        }
      }
    }

    bool mRaw = (digitalRead(PIN_BTN_MOD) == HIGH);
    if (mRaw != lastModRaw) { lastModRaw = mRaw; modChgMs = now; }
    if ((now - modChgMs) >= DEBOUNCE_MS && mRaw != stableMod) {
      stableMod = mRaw;
      if (!stableMod) { // MOD tiklandi (LOW)
        lastInteractMs = now;
        modOverlay = true;
        modStartMs = now;
        drawModScreen(gLastM, gLastE, gLastS, gLastH, gLastI, gFiredMask);
      }
    }

    // 3) MPU6050 okuma ve sallanma kontrolu
    if (gMpuOk) {
      float ax, ay, az;
      if (readMpuAccelG(&ax, &ay, &az)) {
        float mag = sqrtf(ax * ax + ay * ay + az * az);
        float dyn = fabsf(mag - 1.0f);
        if (dyn > 2.0f) dyn = 2.0f;
        if (dyn > curBucketMax) curBucketMax = dyn;
        if (dyn < 0.45f) shakeArmed = true;

        if ((now - lastBucketSwitchMs) >= 200) {
          hBuckets[hBucketIdx] = curBucketMax;
          hBucketIdx = (hBucketIdx + 1) % 10;
          curBucketMax = dyn;
          lastBucketSwitchMs = now;
        }

        // Anlik sallama > 0.8 g: yalnizca IDLE, HAPPY, SLEEPY durumlarinda DIZZY
        if (dyn > 0.8f && shakeArmed) {
          if (gState == ST_IDLE || gState == ST_HAPPY || gState == ST_SLEEPY) {
            shakeArmed = false;
            lastInteractMs = now;
            stateEnterMs = now;
            logStateTransition(ST_DIZZY, gLastM, gLastE);
          }
        }
      }
    }

    // 4) Bloklamayan seri port okuyucu
    while (Serial.available() > 0) {
      char c = (char)Serial.read();
      if (c == '\r') continue;
      if (c == '\n') {
        serBuf[serLen] = '\0';
        // Sag bosluklari temizle
        while (serLen > 0 && serBuf[serLen - 1] == ' ') {
          serBuf[--serLen] = '\0';
        }
        // Sol bosluklari atla
        char *line = serBuf;
        while (*line == ' ') line++;

        if (gAwaitingKey) {
          gAwaitingKey = false;
          if (line[0] == '\0') {
            gDeepseekKey[0] = '\0';
            gDeepseekOk = false;
            gNeedKeyCheck = false;
            Serial.println("Anahtar bos -> cevrimdisi mod.");
          } else {
            strncpy(gDeepseekKey, line, sizeof(gDeepseekKey) - 1);
            gDeepseekKey[sizeof(gDeepseekKey) - 1] = '\0';
            gForceOffline = false;
            gNeedKeyCheck = true;
            Serial.printf("Anahtar alindi (%u karakter). Cevrimici kontrol basliyor.\r\n",
                          (unsigned)strlen(gDeepseekKey));
          }
          memset(serBuf, 0, sizeof(serBuf));
          printHelp();
        } else if (strncmp(line, "sk-", 3) == 0 && strlen(line) >= 20 && strchr(line, ' ') == NULL) {
          // Sure dolduktan sonra veya herhangi bir anda sk- anahtari yapistirilirsa otomatik kabul et
          strncpy(gDeepseekKey, line, sizeof(gDeepseekKey) - 1);
          gDeepseekKey[sizeof(gDeepseekKey) - 1] = '\0';
          memset(serBuf, 0, sizeof(serBuf));
          gAwaitingKey = false;
          gForceOffline = false;
          gDeepseekOk = false;
          gNeedKeyCheck = true;
          if (gState == ST_LISTENING) {
            stateEnterMs = now;
            logStateTransition(ST_IDLE, gLastM, gLastE);
          }
          Serial.printf("Anahtar alindi (%u karakter). Cevrimici kontrol basliyor.\r\n",
                        (unsigned)strlen(gDeepseekKey));
        } else if (line[0] == '/') {
          // Seri komutlar
          if (strcmp(line, "/cevrimdisi") == 0) {
            gForceOffline = true;
            Serial.println("[Mod] Zorunlu cevrimdisi mod aktif.");
          } else if (strcmp(line, "/cevrimici") == 0) {
            gForceOffline = false;
            Serial.println("[Mod] Cevrimici mod aktif (anahtar ve Wi-Fi varsa).");
          } else if (strcmp(line, "/anahtar") == 0) {
            gAwaitingKey = true;
            gNeedKeyCheck = false;
            gDeepseekOk = false;
            gKeyPromptStartMs = now;
            gKeyPromptTimeoutMs = 3600000UL; // /anahtar ile 60 dk bekle
            Serial.println("DeepSeek anahtari (bos Enter = cevrimdisi):");
          } else if (strcmp(line, "/durum") == 0) {
            const char *dsSt = (gDeepseekKey[0] == '\0') ? "YOK" : (gDeepseekOk ? "HAZIR" : "ULASILAMIYOR");
            bool anyOnline = (!gForceOffline) && (WiFi.status() == WL_CONNECTED) && (gDeepseekKey[0] != '\0');
            Serial.printf("[Durum] %s | M=%.1f E=%.1f | T=%.1f C | WiFi=%s | DeepSeek=%s | Mod=%s | Uptime=%lu sn\r\n",
                          stateName(gState), gLastM, gLastE, currentTempC(),
                          (WiFi.status() == WL_CONNECTED) ? "OK" : "YOK",
                          dsSt,
                          anyOnline ? "CEVRIMICI" : "CEVRIMDISI",
                          (unsigned long)(now / 1000));
          } else if (strncmp(line, "/sicaklik", 9) == 0) {
            const char *arg = line + 9;
            while (*arg == ' ') arg++;
            float tv = NAN;
            if (*arg == '\0') {
              float s = gMpuTempC, o = gTempOverrideC;
              if (isnan(o)) Serial.printf("[Sicaklik] Sensor: %.1f C | Demo degeri: kapali\r\n", s);
              else Serial.printf("[Sicaklik] Sensor: %.1f C | Demo degeri: %.1f C\r\n", s, o);
            } else if (strcmp(arg, "sensor") == 0) {
              gTempOverrideC = NAN;
              Serial.println("[Sicaklik] Demo degeri kapatildi, sensor kullaniliyor.");
            } else if (sscanf(arg, "%f", &tv) == 1 && tv > -40.0f && tv < 85.0f) {
              gTempOverrideC = tv;
              Serial.printf("[Sicaklik] Demo degeri: %.1f C (Wokwi'de elle verildi)\r\n", tv);
            } else {
              Serial.println("Kullanim: /sicaklik 34 | /sicaklik sensor | /sicaklik");
            }
          } else if (strncmp(line, "/bulanik", 8) == 0) {
            float tS = 0, tH = 0, tI = 0;
            if (sscanf(line + 8, "%f %f %f", &tS, &tH, &tI) == 3) {
              float mOut = 0, eOut = 0;
              uint16_t maskOut = 0;
              evalFuzzy(tS, tH, tI, &mOut, &eOut, &maskOut);
              char rBuf[48];
              formatFiredRules(maskOut, rBuf, sizeof(rBuf));
              Serial.printf("[Bulanik Test] S=%.1f H=%.2f I=%.0f -> M=%.1f E=%.1f | %s\r\n",
                            tS, tH, tI, mOut, eOut, rBuf);
            } else {
              Serial.println("Kullanim: /bulanik S H I  (orn: /bulanik 3 0.6 25)");
            }
          } else if (strncmp(line, "/yuz", 4) == 0) {
            const char *arg = line + 4;
            while (*arg == ' ') arg++;
            PitircikState target = ST_IDLE;
            bool valid = true;
            if (strcmp(arg, "happy") == 0) { target = ST_HAPPY; happyHoldMs = EMOTION_HOLD_MS; }
            else if (strcmp(arg, "sad") == 0) target = ST_SAD;
            else if (strcmp(arg, "surprised") == 0) target = ST_SURPRISED;
            else if (strcmp(arg, "dizzy") == 0) target = ST_DIZZY;
            else if (strcmp(arg, "listening") == 0) target = ST_LISTENING;
            else if (strcmp(arg, "thinking") == 0) target = ST_THINKING;
            else if (strcmp(arg, "sleepy") == 0) target = ST_SLEEPY;
            else if (strcmp(arg, "idle") == 0) target = ST_IDLE;
            else valid = false;
            if (valid) {
              modOverlay = false;
              lastInteractMs = now;
              stateEnterMs = now;
              logStateTransition(target, gLastM, gLastE);
            } else {
              Serial.println("Kullanim: /yuz happy|sad|surprised|dizzy|listening|thinking|sleepy|idle");
            }
          } else if (strcmp(line, "/yardim") == 0) {
            printHelp();
          } else {
            Serial.println("Bilinmeyen komut. /yardim yazin.");
          }
        } else if (line[0] != '\0') {
          if (gState == ST_LISTENING) {
            lastInteractMs = now;
            gActiveReqId++;
            UiToNetMsg qMsg;
            qMsg.reqId = gActiveReqId;
            strncpy(qMsg.soru, line, sizeof(qMsg.soru) - 1);
            qMsg.soru[sizeof(qMsg.soru) - 1] = '\0';
            qMsg.sicaklikC = currentTempC();
            xQueueSend(qUiToNet, &qMsg, portMAX_DELAY);
            stateEnterMs = now;
            logStateTransition(ST_THINKING, gLastM, gLastE);
          } else {
            Serial.println("Soru sormak icin once BAS-KONUS butonuna tiklayin (veya /yardim).");
          }
        }
        serLen = 0;
      } else {
        if (serLen + 1 < sizeof(serBuf)) {
          serBuf[serLen++] = c;
        }
      }
    }

    // 5) Agdan gelen cevap kontrolu
    NetToUiMsg netMsg;
    if (xQueueReceive(qNetToUi, &netMsg, 0) == pdTRUE) {
      if (gState == ST_THINKING && netMsg.reqId == gActiveReqId) {
        xSemaphoreTake(xTextMutex, portMAX_DELAY);
        strncpy(talkScreenCopy, gSharedEkran, sizeof(talkScreenCopy) - 1);
        talkScreenCopy[sizeof(talkScreenCopy) - 1] = '\0';
        xSemaphoreGive(xTextMutex);

        pendingEmotion = netMsg.duygu;
        int charCount = (int)strlen(talkScreenCopy);
        talkingDurationMs = (uint32_t)constrain(charCount * 60, 3000, 8000);
        lastInteractMs = now;
        stateEnterMs = now;
        modOverlay = false;
        logStateTransition(ST_TALKING, gLastM, gLastE);
        drawTalkScreen(talkScreenCopy);
      }
    }

    // 6) Durum zamanlayicilari
    if (modOverlay && (now - modStartMs >= MOD_INFO_MS)) {
      modOverlay = false;
      if (gState == ST_TALKING) {
        drawTalkScreen(talkScreenCopy);
      } else {
        applyFaceForState(gState, gLastM, gLastE);
      }
    }

    if (gState == ST_THINKING && (now - stateEnterMs >= THINKING_SAFETY_MS)) {
      // 18 sn emniyet siniri: netTask'i beklemeden cevrimdisi cevaba gec
      gActiveReqId++;
      int idx = gOfflineIdx % OFFLINE_COUNT;
      gOfflineIdx++;
      strncpy(talkScreenCopy, OFFLINE_EKRAN[idx], sizeof(talkScreenCopy) - 1);
      talkScreenCopy[sizeof(talkScreenCopy) - 1] = '\0';
      pendingEmotion = DUYGU_NOTR;
      talkingDurationMs = (uint32_t)constrain((int)strlen(talkScreenCopy) * 60, 3000, 8000);
      lastInteractMs = now;
      stateEnterMs = now;
      modOverlay = false;
      Serial.println("  [UI] THINKING 18 sn emniyet siniri -> cevrimdisi cevap.");
      logStateTransition(ST_TALKING, gLastM, gLastE);
      drawTalkScreen(talkScreenCopy);
    } else if (gState == ST_HAPPY && (now - stateEnterMs >= happyHoldMs)) {
      stateEnterMs = now;
      logStateTransition(ST_IDLE, gLastM, gLastE);
    } else if (gState == ST_DIZZY && (now - stateEnterMs >= DIZZY_MS)) {
      stateEnterMs = now;
      logStateTransition(ST_IDLE, gLastM, gLastE);
    } else if (gState == ST_TALKING && (now - stateEnterMs >= talkingDurationMs)) {
      stateEnterMs = now;
      if (pendingEmotion == DUYGU_MUTLU) {
        happyHoldMs = EMOTION_HOLD_MS; // TALKING sonrasi HAPPY 3 sn
        logStateTransition(ST_HAPPY, gLastM, gLastE);
      } else if (pendingEmotion == DUYGU_UZGUN) {
        logStateTransition(ST_SAD, gLastM, gLastE);
      } else if (pendingEmotion == DUYGU_SASKIN) {
        logStateTransition(ST_SURPRISED, gLastM, gLastE);
      } else {
        logStateTransition(ST_IDLE, gLastM, gLastE);
      }
    } else if ((gState == ST_SAD || gState == ST_SURPRISED) && (now - stateEnterMs >= EMOTION_HOLD_MS)) {
      stateEnterMs = now;
      logStateTransition(ST_IDLE, gLastM, gLastE);
    } else if (gState == ST_IDLE && ((now - lastInteractMs) >= ((uint32_t)UYKU_SN * 1000UL))) {
      stateEnterMs = now;
      logStateTransition(ST_SLEEPY, gLastM, gLastE);
    }

    // 7) Saniyede bir bulanik mantik hesabi
    if ((now - lastFuzzyMs) >= 1000) {
      lastFuzzyMs = now;

      int sCount = 0;
      for (int k = 0; k < 10; k++) {
        if (petTimes[k] != 0 && (now - petTimes[k]) <= 60000UL) {
          sCount++;
        }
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

      gLastS = (float)sCount;
      gLastH = hPeak;
      gLastI = iSec;
      gLastM = mOut;
      gLastE = eOut;
      gFiredMask = maskOut;

      if (!gAwaitingKey) {
        char rBuf[48];
        formatFiredRules(maskOut, rBuf, sizeof(rBuf));
        Serial.printf("[Bulanik] S=%d H=%.1f I=%d -> M=%d E=%d | %s\r\n",
                      sCount, hPeak, (int)lroundf(iSec),
                      (int)lroundf(mOut), (int)lroundf(eOut), rBuf);
      }

      if (gState == ST_IDLE && !modOverlay) {
        applyIdleMood(mOut, eOut);
      }
    }

    // 8) Ekran kare guncellemesi (~25 FPS)
    if (gOledOk && !modOverlay && gState != ST_TALKING && (now - lastFrameMs) >= 40) {
      lastFrameMs = now;
      roboEyes.update();
    }

    vTaskDelay(pdMS_TO_TICKS(20));
  }
}

// --------------------------- SETUP VE LOOP ----------------------------------
void setup() {
  // Ilk satirda amfi susturulur
  pinMode(PIN_AMP_SD, OUTPUT);
  digitalWrite(PIN_AMP_SD, LOW);

  pinMode(PIN_BTN_PTT, INPUT_PULLUP);
  pinMode(PIN_BTN_MOD, INPUT_PULLUP);
  pinMode(PIN_TOUCH, INPUT_PULLDOWN);

  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && (millis() - t0) < 2000) {
    delay(10);
  }

  xTextMutex = xSemaphoreCreateMutex();
  xFuzzyMutex = xSemaphoreCreateMutex();
  qUiToNet = xQueueCreate(4, sizeof(UiToNetMsg));
  qNetToUi = xQueueCreate(4, sizeof(NetToUiMsg));

  initFuzzy();

  xTaskCreatePinnedToCore(uiTask, "uiTask", 8192, NULL, 2, NULL, 1);
  xTaskCreatePinnedToCore(netTask, "netTask", 16384, NULL, 1, NULL, 0);
}

void loop() {
  vTaskDelay(portMAX_DELAY);
}
