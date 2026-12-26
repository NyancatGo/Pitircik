// ===========================================================
// Pitircik - sanal kart: bir ESP32 .ino'sunu DEGISTIRMEDEN bilgisayarda calistirmak icin
// ince donanim katmani (Arduino, FreeRTOS, Wi-Fi, HTTP, I2S, OLED, MPU6050, Preferences).
// Bulanik mantik, gozler, JSON ve cizimler GERCEK kitapliklardir; yalniz donanim sahtedir.
// Kullanim: araclar/sanal_kart.py derler ve surer. Karta yuklenmez.
// ===========================================================
#pragma once
#include <ctype.h>
#include <inttypes.h>
#include <math.h>
#include <stdarg.h>
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <sys/time.h>
#include <string>
#include <utility>
#include <vector>

#ifndef ARDUINO
#define ARDUINO 10819
#endif
#define ARDUINOJSON_ENABLE_ARDUINO_STRING 1
#define ARDUINOJSON_ENABLE_ARDUINO_STREAM 0
#define ARDUINOJSON_ENABLE_ARDUINO_PRINT 0
#define ARDUINOJSON_ENABLE_PROGMEM 0

typedef uint8_t byte;
typedef bool boolean;

#define HIGH 1
#define LOW 0
#undef INPUT
#define INPUT 1
#define INPUT_PULLUP 5
#define PROGMEM
#define PI 3.1415926535897932384626433832795
#define DEC 10
#define HEX 16
#define F(x) (x)
#define radians(d) ((d) * 0.017453292519943295)
#define degrees(r) ((r) * 57.29577951308232)
#define PSTR(x) (x)
#define constrain(amt, low, high) ((amt) < (low) ? (low) : ((amt) > (high) ? (high) : (amt)))
#define pgm_read_byte(a) (*(const uint8_t *)(a))
#define pgm_read_word(a) (*(const uint16_t *)(a))
#define pgm_read_dword(a) (*(const uint32_t *)(a))
#define pgm_read_pointer(a) (*(void *const *)(a))

class __FlashStringHelper;

// --------------------------- Zaman ve rastgele ------------------------------
uint32_t millis();
uint32_t micros();
void delay(uint32_t ms);
void yield();
uint32_t esp_random();
long random(long ust);
long random(long alt, long ust);
time_t sanalTime(time_t *p);                 // kartin saati: acilista 1970, /ping ile kurulur
int sanalSaatKur(const struct timeval *tv);
struct tm *sanalGmtime(const time_t *t, struct tm *sonuc);
void *ps_malloc(size_t n);

// --------------------------- GPIO -------------------------------------------
#define OUTPUT 3
#define RISING 1
#define FALLING 2
#define CHANGE 3
#define IRAM_ATTR
void pinMode(int pin, int mod);
int digitalRead(int pin);
void digitalWrite(int pin, int deger);
int analogRead(int pin);                     // deneme "pin <no> <deger>" ile verir
void analogWrite(int pin, int deger);
void attachInterrupt(int pin, void (*isr)(), int kenar);
void detachInterrupt(int pin);
#define digitalPinToInterrupt(p) (p)
inline long map(long x, long a, long b, long c, long d) { return (x - a) * (d - c) / (b - a) + c; }

// --------------------------- String (firmware'in kullandigi kadar) ----------
class String {
 public:
  String() {}
  String(const char *s) : v_(s ? s : "") {}
  String(const std::string &s) : v_(s) {}
  explicit String(char c) : v_(1, c) {}
  explicit String(int v, int taban = DEC) : v_(sayi(v, taban)) {}
  explicit String(unsigned v, int taban = DEC) : v_(sayi(v, taban)) {}
  explicit String(long v, int taban = DEC) : v_(sayi(v, taban)) {}
  explicit String(unsigned long v, int taban = DEC) : v_(sayi((long long)v, taban)) {}
  explicit String(double v, int basamak = 2) { char b[64]; snprintf(b, sizeof(b), "%.*f", basamak, v); v_ = b; }
  static std::string sayi(long long v, int taban) {
    if (taban == DEC || taban < 2) return std::to_string(v);
    unsigned long long u = v < 0 ? (unsigned long long)(uint32_t)v : (unsigned long long)v;
    std::string s;
    do { s.insert(s.begin(), "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[u % (unsigned)taban]); u /= (unsigned)taban; } while (u);
    return s;
  }
  String(const String &) = default;
  String &operator=(const String &) = default;
  String &operator=(const char *s) { v_ = s ? s : ""; return *this; }
  const char *c_str() const { return v_.c_str(); }
  size_t length() const { return v_.size(); }
  bool isEmpty() const { return v_.empty(); }
  char operator[](size_t i) const { return i < v_.size() ? v_[i] : '\0'; }
  bool concat(const char *s) { if (s) v_ += s; return true; }
  bool concat(const char *s, size_t n) { v_.append(s, n); return true; }
  String &operator+=(const char *s) { concat(s); return *this; }
  String &operator+=(const String &s) { v_ += s.v_; return *this; }
  String &operator+=(char c) { v_ += c; return *this; }
  String &operator+=(int v) { v_ += std::to_string(v); return *this; }
  friend String operator+(const String &a, const String &b) { return String(a.v_ + b.v_); }
  char charAt(size_t i) const { return (*this)[i]; }
  int indexOf(const char *s, size_t bas = 0) const { size_t i = v_.find(s, bas); return i == std::string::npos ? -1 : (int)i; }
  int indexOf(char c, size_t bas = 0) const { size_t i = v_.find(c, bas); return i == std::string::npos ? -1 : (int)i; }
  String substring(size_t a, size_t b = std::string::npos) const {
    return a >= v_.size() || b <= a ? String() : String(v_.substr(a, b == std::string::npos ? b : b - a));
  }
  bool startsWith(const char *s) const { return v_.rfind(s, 0) == 0; }
  bool endsWith(const char *s) const { size_t n = strlen(s); return v_.size() >= n && v_.compare(v_.size() - n, n, s) == 0; }
  bool equals(const char *s) const { return *this == s; }
  bool operator!=(const char *s) const { return !(*this == s); }
  bool operator!=(const String &s) const { return v_ != s.v_; }
  long toInt() const { return atol(v_.c_str()); }
  float toFloat() const { return (float)atof(v_.c_str()); }
  void trim() {
    size_t a = v_.find_first_not_of(" \t\r\n"), b = v_.find_last_not_of(" \t\r\n");
    v_ = a == std::string::npos ? "" : v_.substr(a, b - a + 1);
  }
  bool operator==(const char *s) const { return v_ == (s ? s : ""); }
  bool operator==(const String &s) const { return v_ == s.v_; }
  void toCharArray(char *b, size_t n) const {
    if (!n) return;
    size_t k = v_.size() < n - 1 ? v_.size() : n - 1;
    memcpy(b, v_.data(), k);
    b[k] = '\0';
  }
 private:
  std::string v_;
};

// --------------------------- Print ------------------------------------------
class Print {
 public:
  virtual ~Print() {}
  virtual size_t write(uint8_t c) = 0;
  virtual size_t write(const uint8_t *b, size_t n) {
    size_t k = 0;
    while (k < n && write(b[k])) k++;
    return k;
  }
  size_t write(const char *s) { return s ? write((const uint8_t *)s, strlen(s)) : 0; }
  size_t print(const char *s) { return write(s); }
  size_t print(const String &s) { return write(s.c_str()); }
  size_t print(const __FlashStringHelper *s) { return write((const char *)s); }
  size_t print(char c) { return write((uint8_t)c); }
  size_t print(unsigned char v, int taban = DEC) { return print(String((unsigned)v, taban)); }
  size_t print(int v, int taban = DEC) { return print(String(v, taban)); }
  size_t print(unsigned int v, int taban = DEC) { return print(String(v, taban)); }
  size_t print(long v, int taban = DEC) { return print(String(v, taban)); }
  size_t print(unsigned long v, int taban = DEC) { return print(String(v, taban)); }
  size_t print(double v, int b = 2) { return yaz("%.*f", b, v); }
  size_t println() { return write("\r\n"); }
  template <typename T> size_t println(const T &v) { return write((std::string(metin(v)) + "\r\n").c_str()); }
  size_t println(double v, int b = 2) { return write((String(v, b) + "\r\n").c_str()); }
  size_t println(float v, int b = 2) { return println((double)v, b); }
  size_t println(int v, int taban) { return write((String(v, taban) + "\r\n").c_str()); }
  size_t println(unsigned v, int taban) { return write((String(v, taban) + "\r\n").c_str()); }
  size_t printf(const char *bicim, ...) __attribute__((format(printf, 2, 3))) {
    va_list a;
    va_start(a, bicim);
    std::string s = bicimle(bicim, a);
    va_end(a);
    return write((const uint8_t *)s.data(), s.size());
  }
 private:
  static std::string metin(const char *s) { return s ? s : ""; }
  static std::string metin(const String &s) { return s.c_str(); }
  static std::string metin(char c) { return std::string(1, c); }
  static std::string metin(int v) { return std::to_string(v); }
  static std::string metin(unsigned v) { return std::to_string(v); }
  static std::string metin(long v) { return std::to_string(v); }
  static std::string metin(unsigned long v) { return std::to_string(v); }
  static std::string bicimle(const char *bicim, va_list a) {
    va_list b;
    va_copy(b, a);
    int n = vsnprintf(nullptr, 0, bicim, b);
    va_end(b);
    if (n <= 0) return "";
    std::string s((size_t)n + 1, '\0');
    vsnprintf(&s[0], s.size(), bicim, a);
    s.resize((size_t)n);
    return s;
  }
  size_t yaz(const char *bicim, ...) {
    va_list a;
    va_start(a, bicim);
    std::string s = bicimle(bicim, a);
    va_end(a);
    return write((const uint8_t *)s.data(), s.size());
  }
};

class HWCDC : public Print {
 public:
  void begin(unsigned long) {}
  void setRxBufferSize(size_t) {}
  void setTxBufferSize(size_t) {}
  void setTxTimeoutMs(uint32_t) {}
  void flush() {}
  int available();
  int read();
  String readStringUntil(char son) {
    String s;
    for (int c; available() > 0 && (c = read()) != son;) s += (char)c;
    return s;
  }
  size_t write(uint8_t c) override { return write(&c, 1); }
  size_t write(const uint8_t *b, size_t n) override;
  using Print::write;
  operator bool() const { return true; }
};
extern HWCDC Serial;

class EspClass {
 public:
  uint32_t getPsramSize() { return 8u * 1024u * 1024u; }
  uint32_t getFreePsram() { return 6u * 1024u * 1024u; }
  uint32_t getFreeHeap() { return 210000u; }
  uint32_t getMinFreeHeap() { return 180000u; }
};
extern EspClass ESP;

// --------------------------- FreeRTOS ---------------------------------------
typedef int BaseType_t;
typedef unsigned int UBaseType_t;
typedef uint32_t TickType_t;
#define pdTRUE 1
#define pdFALSE 0
#define pdPASS 1
#define portMAX_DELAY 0xFFFFFFFFu
#define pdMS_TO_TICKS(ms) ((TickType_t)(ms))
struct SanalGorev;
struct SanalKuyruk;
struct SanalKilit;
typedef SanalGorev *TaskHandle_t;
typedef SanalKuyruk *QueueHandle_t;
typedef SanalKilit *SemaphoreHandle_t;
#define configTICK_RATE_HZ 1000
#define portTICK_PERIOD_MS 1
#define tskNO_AFFINITY 0
#define portYIELD_FROM_ISR(...) ((void)0)
struct portMUX_TYPE { int bos; };
#define portMUX_INITIALIZER_UNLOCKED {0}
void sanalKritikGir();
void sanalKritikCik();
#define portENTER_CRITICAL(m) ((void)(m), sanalKritikGir())
#define portEXIT_CRITICAL(m) ((void)(m), sanalKritikCik())

BaseType_t xTaskCreatePinnedToCore(void (*f)(void *), const char *ad, uint32_t yigin, void *arg,
                                   UBaseType_t oncelik, TaskHandle_t *tutamac, BaseType_t cekirdek);
inline BaseType_t xTaskCreate(void (*f)(void *), const char *ad, uint32_t yigin, void *arg, UBaseType_t oncelik, TaskHandle_t *tutamac) {
  return xTaskCreatePinnedToCore(f, ad, yigin, arg, oncelik, tutamac, 0);
}
inline TickType_t xTaskGetTickCount() { return millis(); }
void vTaskDelay(TickType_t t);
inline void vTaskDelayUntil(TickType_t *son, TickType_t aralik) {
  *son += aralik;
  int32_t kalan = (int32_t)(*son - millis());
  if (kalan > 0) vTaskDelay((TickType_t)kalan);
}
void vTaskDelete(TaskHandle_t t);
TaskHandle_t xTaskGetCurrentTaskHandle();
UBaseType_t uxTaskGetStackHighWaterMark(TaskHandle_t t);
void xTaskNotifyGive(TaskHandle_t t);
uint32_t ulTaskNotifyTake(BaseType_t sifirla, TickType_t t);
QueueHandle_t xQueueCreate(UBaseType_t adet, UBaseType_t boyut);
BaseType_t xQueueSend(QueueHandle_t q, const void *oge, TickType_t t);
BaseType_t xQueueReceive(QueueHandle_t q, void *oge, TickType_t t);
UBaseType_t uxQueueMessagesWaiting(QueueHandle_t q);
inline BaseType_t xQueueSendFromISR(QueueHandle_t q, const void *oge, BaseType_t *) { return xQueueSend(q, oge, 0); }
SemaphoreHandle_t xSemaphoreCreateMutex();
SemaphoreHandle_t xSemaphoreCreateBinary();       // bos dogar: once biri vermeli
BaseType_t xSemaphoreTake(SemaphoreHandle_t k, TickType_t t);
BaseType_t xSemaphoreGive(SemaphoreHandle_t k);
inline BaseType_t xSemaphoreGiveFromISR(SemaphoreHandle_t k, BaseType_t *) { return xSemaphoreGive(k); }
inline void vTaskNotifyGiveFromISR(TaskHandle_t t, BaseType_t *) { xTaskNotifyGive(t); }

// --------------------------- I2C (MPU6050) ----------------------------------
class TwoWire {
 public:
  bool begin(int, int) { return true; }
  void setClock(uint32_t) {}
  void beginTransmission(uint8_t) {}
  size_t write(uint8_t) { return 1; }
  uint8_t endTransmission(bool = true);
  uint8_t requestFrom(uint8_t adres, uint8_t adet);
  int read();
 private:
  uint8_t tampon_[32];
  int n_ = 0, i_ = 0;
};
extern TwoWire Wire;

// --------------------------- Preferences ------------------------------------
class Preferences {
 public:
  bool begin(const char *ad, bool salt = false);
  void end() {}
  bool isKey(const char *k);
  bool remove(const char *k);
  size_t putString(const char *k, const char *v);
  size_t putInt(const char *k, int32_t v);
  size_t putBool(const char *k, bool v);
  size_t putFloat(const char *k, float v);
  String getString(const char *k, const char *yok = "");
  size_t getString(const char *k, char *b, size_t n);
  int32_t getInt(const char *k, int32_t yok = 0);
  bool getBool(const char *k, bool yok = false);
  float getFloat(const char *k, float yok = 0);
 private:
  std::string ad_;
};

// --------------------------- I2S --------------------------------------------
enum i2s_mode_t { I2S_MODE_STD };
enum i2s_data_bit_width_t { I2S_DATA_BIT_WIDTH_16BIT = 16, I2S_DATA_BIT_WIDTH_32BIT = 32 };
enum i2s_slot_mode_t { I2S_SLOT_MODE_MONO = 1, I2S_SLOT_MODE_STEREO = 2 };
#define I2S_STD_SLOT_LEFT 1
class I2SClass {
 public:
  void setTimeout(uint32_t) {}
  void setPins(int, int, int dout, int din = -1, int = -1) { mikrofon_ = dout < 0 && din >= 0; }
  bool begin(i2s_mode_t, uint32_t, i2s_data_bit_width_t, i2s_slot_mode_t, int = 0);
  size_t readBytes(char *b, size_t n);
  size_t write(const uint8_t *b, size_t n);
 private:
  bool mikrofon_ = false;
};

// --------------------------- Wi-Fi ve HTTP ----------------------------------
enum wl_status_t { WL_IDLE_STATUS = 0, WL_NO_SSID_AVAIL, WL_SCAN_COMPLETED, WL_CONNECTED,
                   WL_CONNECT_FAILED, WL_CONNECTION_LOST, WL_DISCONNECTED };
enum wifi_power_t { WIFI_POWER_5dBm = 20, WIFI_POWER_8_5dBm = 34, WIFI_POWER_11dBm = 44, WIFI_POWER_13dBm = 52,
                    WIFI_POWER_15dBm = 60, WIFI_POWER_17dBm = 68, WIFI_POWER_19_5dBm = 78 };
#define WIFI_STA 1
#define WIFI_IF_STA 0
#define WIFI_PS_NONE 0
#define WIFI_PROTOCOL_11B 1
#define WIFI_PROTOCOL_11G 2
#define WIFI_PROTOCOL_11N 4
inline int esp_wifi_set_protocol(int, int) { return 0; }
inline int esp_wifi_set_ps(int) { return 0; }
struct IPAddress { std::string ip; String toString() const { return String(ip); } };
class WiFiClass {
 public:
  wl_status_t status();
  void mode(int) {}
  void setSleep(bool) {}
  void setAutoReconnect(bool) {}
  void setTxPower(wifi_power_t) {}
  void begin(const char *ssid, const char *sifre);
  void disconnect(bool = false);
  void reconnect();
  int RSSI() { return -52; }
  IPAddress localIP();
};
extern WiFiClass WiFi;

class WiFiClient {
 public:
  WiFiClient() {}
  ~WiFiClient();
  WiFiClient(const WiFiClient &) = delete;
  size_t available();
  size_t readBytes(char *b, size_t n);
  bool connected();
  bool baglan(const std::string &sunucu, int port, uint32_t ms);
  bool gonder(const char *b, size_t n, uint32_t ms);
  void stop();
 private:
  void topla();
  intptr_t s_ = -1;
  bool kapandi_ = false;
  std::string gelen_;
#ifdef __EMSCRIPTEN__
  std::string yolda_;                     // sayfadaki koprunun yaniti: varis_ aninda gelmeye baslar
  double varis_ = 0, hizi_ = 0;           // hizi_: ms basina bayt, 0: hepsi birden
  size_t alinan_ = 0;
#endif
};

#define HTTP_CODE_OK 200
#define HTTPC_ERROR_CONNECTION_REFUSED (-1)
#define HTTPC_ERROR_SEND_PAYLOAD_FAILED (-3)
#define HTTPC_ERROR_CONNECTION_LOST (-5)
#define HTTPC_ERROR_READ_TIMEOUT (-11)
class HTTPClient {
 public:
  ~HTTPClient() { end(); }
  bool begin(WiFiClient &c, const char *url);
  void end();
  void setReuse(bool) {}
  void setConnectTimeout(int32_t ms) { baglanMs_ = (uint32_t)ms; }
  void setTimeout(uint32_t ms) { okuMs_ = ms; }
  void addHeader(const char *ad, const char *deger);
  void addHeader(const char *ad, const String &deger) { addHeader(ad, deger.c_str()); }
  void collectHeaders(const char *adlar[], size_t n) { topla_.assign(adlar, adlar + n); }
  String header(const char *ad);
  int GET() { return istek("GET", nullptr, 0); }
  int POST(const String &g) { return istek("POST", g.c_str(), g.length()); }
  int POST(uint8_t *b, size_t n) { return istek("POST", (const char *)b, n); }
  int getSize() { return boyut_; }
  String getString();
  WiFiClient *getStreamPtr() { return c_; }
  bool connected() { return c_ && (c_->available() > 0 || c_->connected()); }
  static String errorToString(int kod);
 private:
  int istek(const char *yontem, const char *govde, size_t n);
  bool satirOku(std::string &satir, int &hata);
  WiFiClient *c_ = nullptr;
  std::string sunucu_, yol_, basliklar_;
  int port_ = 80, boyut_ = -1;
  uint32_t baglanMs_ = 5000, okuMs_ = 5000;
  std::vector<std::string> topla_;
  std::vector<std::pair<std::string, std::string>> gelenBaslik_;
};

// --------------------------- psa/crypto.h (imzasiz robot) -------------------
typedef int psa_status_t;
typedef int psa_algorithm_t;
typedef int mbedtls_svc_key_id_t;
struct psa_key_attributes_t { int bos; };
struct psa_mac_operation_t { int bos; };
#define PSA_SUCCESS 0
#define PSA_ALG_SHA_256 1
#define PSA_ALG_HMAC(x) (x)
#define PSA_KEY_ATTRIBUTES_INIT {0}
#define PSA_KEY_TYPE_HMAC 1
#define PSA_KEY_USAGE_SIGN_MESSAGE 1
#define MBEDTLS_SVC_KEY_ID_INIT 0
#define PSA_MAC_OPERATION_INIT {0}
inline psa_status_t psa_crypto_init() { return -1; }
inline void psa_set_key_type(psa_key_attributes_t *, int) {}
inline void psa_set_key_bits(psa_key_attributes_t *, size_t) {}
inline void psa_set_key_algorithm(psa_key_attributes_t *, psa_algorithm_t) {}
inline void psa_set_key_usage_flags(psa_key_attributes_t *, int) {}
inline psa_status_t psa_import_key(const psa_key_attributes_t *, const uint8_t *, size_t, int *) { return -1; }
inline psa_status_t psa_mac_sign_setup(psa_mac_operation_t *, int, psa_algorithm_t) { return -1; }
inline psa_status_t psa_mac_update(psa_mac_operation_t *, const uint8_t *, size_t) { return -1; }
inline psa_status_t psa_mac_sign_finish(psa_mac_operation_t *, uint8_t *, size_t, size_t *) { return -1; }
inline psa_status_t psa_mac_abort(psa_mac_operation_t *) { return 0; }
inline psa_status_t psa_destroy_key(int) { return 0; }

// --------------------------- Surucu ile firmware arasindaki kopru -----------
void sanalKareYayinla(const uint8_t *tampon, const std::string &yazi);   // display() her cagrildiginda
void sanalEkranKis(bool kisik);
std::string sanalYazilimDurumu();              // yazilim.cpp: firmware'in kendi degiskenlerinden JSON
