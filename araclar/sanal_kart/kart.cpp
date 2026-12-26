// ===========================================================
// Pitircik - sanal kart: kart.h'deki donanim katmaninin bilgisayar karsiligi ve kontrol kapisi.
// Kontrol: 127.0.0.1 uzerinde satir satir komut, her komuta tek satir JSON yanit (bkz. sanal_kart.py).
// Ayni dosya tarayici icin de derlenir (__EMSCRIPTEN__): orada gorevler ve saat tarayici.h'den gelir.
// ===========================================================
#ifdef __EMSCRIPTEN__
// Soket yok: istekler sayfadaki kopruye gider (WiFiClient::gonder).
#elif defined(_WIN32)
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <winsock2.h>
#include <ws2tcpip.h>
#include <windows.h>
#include <mmsystem.h>
typedef SOCKET soket_t;
#define SOKET_KAPAT closesocket
static bool soketBekliyor() { int e = WSAGetLastError(); return e == WSAEWOULDBLOCK || e == WSAEINPROGRESS; }
static void soketAski(soket_t s, bool a) { u_long v = a ? 1 : 0; ioctlsocket(s, FIONBIO, &v); }
#else
#include <arpa/inet.h>
#include <errno.h>
#include <fcntl.h>
#include <netinet/in.h>
#include <netinet/tcp.h>
#include <sys/select.h>
#include <sys/socket.h>
#include <unistd.h>
typedef int soket_t;
#define SOKET_KAPAT close
#define INVALID_SOCKET (-1)
static bool soketBekliyor() { return errno == EWOULDBLOCK || errno == EINPROGRESS || errno == EAGAIN; }
static void soketAski(soket_t s, bool a) {
  int f = fcntl(s, F_GETFL, 0);
  fcntl(s, F_SETFL, a ? (f | O_NONBLOCK) : (f & ~O_NONBLOCK));
}
#endif
#include <algorithm>
#include <atomic>
#ifndef __EMSCRIPTEN__
#include <chrono>
#include <condition_variable>
#include <thread>
#endif
#include <deque>
#include <fstream>
#include <iostream>
#include <map>
#include <mutex>
#include <random>
#include <sstream>
#include "kart.h"
static std::atomic<int> gGorevHata{0};         // kalan "gorev acilamadi" sayisi (parcaIndir)
#ifdef __EMSCRIPTEN__
#include "tarayici.h"
#endif

using Kilit = std::unique_lock<std::mutex>;

// --------------------------- Ayarlar ----------------------------------------
static uint32_t gBasMs = 0;                    // millis() baslangici (tasma denemesi)
static std::string gTercihYolu, gGunlukYolu;
static std::vector<int> gPsramHata;            // kacinci ps_malloc NULL donsun (1'den baslar)

#ifdef __EMSCRIPTEN__
static double sanalMs() { return gSimdi; }
#else
using Saat = std::chrono::steady_clock;
static double gHiz = 1.0;                      // 1 gercek sn = gHiz sanal sn
static Saat::time_point gT0 = Saat::now();
static double sanalMs() { return std::chrono::duration<double, std::milli>(Saat::now() - gT0).count() * gHiz; }
static std::chrono::duration<double, std::milli> gercek(double ms) { return std::chrono::duration<double, std::milli>(ms / gHiz); }
static void uyu(double ms) { std::this_thread::sleep_for(gercek(ms)); }
#endif
uint32_t millis() { return (uint32_t)((uint64_t)sanalMs() + gBasMs); }
uint32_t micros() { return (uint32_t)(uint64_t)(sanalMs() * 1000.0); }
void delay(uint32_t ms) { uyu(ms); }
void yield() { uyu(0); }

static std::mutex gRasMx;
static std::mt19937 gRas(12345);
uint32_t esp_random() { std::lock_guard<std::mutex> k(gRasMx); return gRas(); }
long random(long ust) { return ust <= 0 ? 0 : (long)(esp_random() % (uint32_t)ust); }
long random(long alt, long ust) { return ust <= alt ? alt : alt + random(ust - alt); }

static std::atomic<int64_t> gSaatOfset{0};     // kart saati (sn) = uptime + ofset
static std::atomic<int64_t> gSaatKaydir{0};    // deneme: gece modu, gun degisimi
time_t sanalTime(time_t *p) {
  time_t t = (time_t)(gSaatOfset + gSaatKaydir + (int64_t)(sanalMs() / 1000.0));
  if (p) *p = t;
  return t;
}
int sanalSaatKur(const struct timeval *tv) { gSaatOfset = (int64_t)tv->tv_sec - (int64_t)(sanalMs() / 1000.0); return 0; }
struct tm *sanalGmtime(const time_t *t, struct tm *s) {
#ifdef _WIN32
  __time64_t v = (__time64_t)*t;
  return _gmtime64_s(s, &v) == 0 ? s : nullptr;
#else
  return gmtime_r(t, s);
#endif
}
void *ps_malloc(size_t n) {
  static std::atomic<int> sira{0};
  int no = ++sira;
  if (std::find(gPsramHata.begin(), gPsramHata.end(), no) != gPsramHata.end()) return nullptr;
  return calloc(1, n);
}

// --------------------------- GPIO -------------------------------------------
static std::atomic<int> gPin[64];                 // giris: denemenin verdigi ya da bostaki seviye
static std::atomic<bool> gPinSurulu[64];          // deneme bu pine bir deger verdi: pinMode bozmasin
static std::atomic<int> gCikis[64];
struct Kesme { void (*isr)(); int kenar; };
static std::atomic<Kesme *> gKesme[64];
void pinMode(int p, int mod) { if (!gPinSurulu[p & 63]) gPin[p & 63] = mod == INPUT_PULLUP ? HIGH : LOW; }
int digitalRead(int p) { return gPin[p & 63]; }
int analogRead(int p) { return gPin[p & 63]; }
void digitalWrite(int p, int v) { gCikis[p & 63] = v; }
void analogWrite(int p, int v) { gCikis[p & 63] = v; }
void attachInterrupt(int p, void (*isr)(), int kenar) { gKesme[p & 63] = new Kesme{isr, kenar}; }
void detachInterrupt(int p) { gKesme[p & 63] = nullptr; }
static void pinSur(int p, int v) {
  p &= 63;
  gPinSurulu[p] = true;
  int eski = gPin[p].exchange(v);
  Kesme *k = gKesme[p];
  if (k && (eski != 0) != (v != 0) && (k->kenar == CHANGE || k->kenar == (v ? RISING : FALLING))) k->isr();
}

// --------------------------- Seri port --------------------------------------
HWCDC Serial;
EspClass ESP;
static std::mutex gSeriMx;
static std::deque<char> gSeriGiris;
static std::string gSeriYarim;
struct GunlukSatiri { double t; std::string metin; };
static std::vector<GunlukSatiri> gGunluk;
static std::ofstream gGunlukDosya;
int HWCDC::available() { std::lock_guard<std::mutex> k(gSeriMx); return (int)gSeriGiris.size(); }
int HWCDC::read() {
  std::lock_guard<std::mutex> k(gSeriMx);
  if (gSeriGiris.empty()) return -1;
  int c = (uint8_t)gSeriGiris.front();
  gSeriGiris.pop_front();
  return c;
}
size_t HWCDC::write(const uint8_t *b, size_t n) {
  std::lock_guard<std::mutex> k(gSeriMx);
  for (size_t i = 0; i < n; i++) {
    char c = (char)b[i];
    if (c == '\r') continue;
    if (c != '\n') { gSeriYarim += c; continue; }
    double t = sanalMs();
    gGunluk.push_back({t, gSeriYarim});
    if (gGunlukDosya.is_open()) {
      char z[32];
      snprintf(z, sizeof(z), "%9.3f ", t / 1000.0);
      gGunlukDosya << z << gSeriYarim << "\n" << std::flush;
    }
    gSeriYarim.clear();
  }
  return n;
}

// --------------------------- FreeRTOS ---------------------------------------
#ifndef __EMSCRIPTEN__                          // tarayicidaki karsiligi: tarayici.h
struct SanalGorev { std::mutex m; std::condition_variable cv; uint32_t bildirim = 0; std::string ad; };
struct SanalKuyruk { std::mutex m; std::condition_variable cv; std::deque<std::vector<uint8_t>> d; size_t adet, boyut; };
struct SanalKilit { std::mutex m; std::condition_variable cv; bool dolu = false; };
struct GorevBitti {};
static thread_local SanalGorev *tBen = nullptr;
static std::recursive_mutex gKritik;
void sanalKritikGir() { gKritik.lock(); }
void sanalKritikCik() { gKritik.unlock(); }

BaseType_t xTaskCreatePinnedToCore(void (*f)(void *), const char *ad, uint32_t, void *arg, UBaseType_t,
                                   TaskHandle_t *h, BaseType_t) {
  if (std::string(ad) == "parcaIndir" && gGorevHata > 0) { gGorevHata--; return 0; }
  SanalGorev *g = new SanalGorev;              // gorev bitse de tutamac gecerli kalir
  g->ad = ad;
  if (h) *h = g;
  std::thread([f, arg, g] {
    tBen = g;
    try { f(arg); } catch (const GorevBitti &) {}
  }).detach();
  return pdPASS;
}
void vTaskDelay(TickType_t t) {
  if (t == portMAX_DELAY) for (;;) std::this_thread::sleep_for(std::chrono::hours(1));
  delay(t);
}
void vTaskDelete(TaskHandle_t t) { if (!t || t == tBen) throw GorevBitti(); }
TaskHandle_t xTaskGetCurrentTaskHandle() { if (!tBen) tBen = new SanalGorev; return tBen; }
UBaseType_t uxTaskGetStackHighWaterMark(TaskHandle_t) { return 4096; }
void xTaskNotifyGive(TaskHandle_t t) { { std::lock_guard<std::mutex> k(t->m); t->bildirim++; } t->cv.notify_all(); }
template <typename K> static bool bekle(std::condition_variable &cv, Kilit &k, TickType_t t, K kosul) {
  if (kosul()) return true;
  if (t == 0) return false;
  if (t == portMAX_DELAY) { cv.wait(k, kosul); return true; }
  return cv.wait_for(k, gercek(t), kosul);
}
uint32_t ulTaskNotifyTake(BaseType_t sifirla, TickType_t t) {
  SanalGorev *g = xTaskGetCurrentTaskHandle();
  Kilit k(g->m);
  if (!bekle(g->cv, k, t, [&] { return g->bildirim > 0; })) return 0;
  uint32_t v = g->bildirim;
  g->bildirim = sifirla ? 0 : v - 1;
  return v;
}
QueueHandle_t xQueueCreate(UBaseType_t adet, UBaseType_t boyut) {
  SanalKuyruk *q = new SanalKuyruk;
  q->adet = adet;
  q->boyut = boyut;
  return q;
}
BaseType_t xQueueSend(QueueHandle_t q, const void *oge, TickType_t t) {
  Kilit k(q->m);
  if (!bekle(q->cv, k, t, [&] { return q->d.size() < q->adet; })) return pdFALSE;
  const uint8_t *b = (const uint8_t *)oge;
  q->d.emplace_back(b, b + q->boyut);
  k.unlock();
  q->cv.notify_all();
  return pdTRUE;
}
BaseType_t xQueueReceive(QueueHandle_t q, void *oge, TickType_t t) {
  Kilit k(q->m);
  if (!bekle(q->cv, k, t, [&] { return !q->d.empty(); })) return pdFALSE;
  memcpy(oge, q->d.front().data(), q->boyut);
  q->d.pop_front();
  k.unlock();
  q->cv.notify_all();
  return pdTRUE;
}
UBaseType_t uxQueueMessagesWaiting(QueueHandle_t q) { Kilit k(q->m); return (UBaseType_t)q->d.size(); }
BaseType_t xSemaphoreTake(SemaphoreHandle_t s, TickType_t t) {
  Kilit k(s->m);
  if (!bekle(s->cv, k, t, [&] { return !s->dolu; })) return pdFALSE;
  s->dolu = true;
  return pdTRUE;
}
BaseType_t xSemaphoreGive(SemaphoreHandle_t s) { { Kilit k(s->m); s->dolu = false; } s->cv.notify_one(); return pdTRUE; }
#endif
SemaphoreHandle_t xSemaphoreCreateMutex() { return new SanalKilit; }
SemaphoreHandle_t xSemaphoreCreateBinary() { SanalKilit *s = new SanalKilit; s->dolu = true; return s; }

// --------------------------- MPU6050 ----------------------------------------
TwoWire Wire;
struct Ivme { float x, y, z; };
struct Salla { double bas = -1, sure = 0; float hz = 3, g = 1.3f; Ivme eksen{1, 0, 0}; };
struct Don { double bas = -1, sure = 0; Ivme ilk{0, 0, 1}, son{0, 0, 1}; };
static std::mutex gIvmeMx;
static Ivme gDis{0, 0, 0};                        // disaridan eklenen ivme (telefonun kendi algilayicisi)
static Salla gSalla;
static Don gDon;
static std::atomic<float> gSicaklik{27.0f};
static std::atomic<bool> gMpuVar{true};
static Ivme ivmeSimdi() {
  std::lock_guard<std::mutex> k(gIvmeMx);
  double t = sanalMs();
  Ivme v = gDon.son;
  if (gDon.bas >= 0 && t < gDon.bas + gDon.sure) {
    // yercekimi yonu ilk durustan sona dogru, |g| = 1 kalarak doner
    float o = (float)((t - gDon.bas) / gDon.sure);
    float d = gDon.ilk.x * gDon.son.x + gDon.ilk.y * gDon.son.y + gDon.ilk.z * gDon.son.z;
    float aci = acosf(std::max(-1.0f, std::min(1.0f, d)));
    Ivme dik{gDon.son.x - d * gDon.ilk.x, gDon.son.y - d * gDon.ilk.y, gDon.son.z - d * gDon.ilk.z};
    float n = sqrtf(dik.x * dik.x + dik.y * dik.y + dik.z * dik.z);
    if (n < 1e-3f) { dik = {1, 0, 0}; if (fabsf(gDon.ilk.x) > 0.9f) dik = {0, 1, 0}; n = 1; }
    float c = cosf(aci * o), s = sinf(aci * o) / n;
    v = {gDon.ilk.x * c + dik.x * s, gDon.ilk.y * c + dik.y * s, gDon.ilk.z * c + dik.z * s};
  }
  if (gSalla.bas >= 0 && t >= gSalla.bas && t < gSalla.bas + gSalla.sure) {
    float s = gSalla.g * sinf(2.0f * (float)PI * gSalla.hz * (float)((t - gSalla.bas) / 1000.0));
    v.x += s * gSalla.eksen.x; v.y += s * gSalla.eksen.y; v.z += s * gSalla.eksen.z;
  }
  v.x += gDis.x; v.y += gDis.y; v.z += gDis.z;
  return v;
}
uint8_t TwoWire::endTransmission(bool) { return gMpuVar ? 0 : 2; }
uint8_t TwoWire::requestFrom(uint8_t, uint8_t adet) {
  if (!gMpuVar) return 0;
  Ivme v = ivmeSimdi();
  auto ham = [](float f) { return (int16_t)std::max(-32768.0f, std::min(32767.0f, f * 16384.0f)); };
  int16_t d[4] = {ham(v.x), ham(v.y), ham(v.z), (int16_t)((gSicaklik - 36.53f) * 340.0f)};
  for (int i = 0; i < 4; i++) { tampon_[i * 2] = (uint8_t)(d[i] >> 8); tampon_[i * 2 + 1] = (uint8_t)d[i]; }
  n_ = adet;
  i_ = 0;
  delay(1);
  return adet;
}
int TwoWire::read() { return i_ < n_ ? tampon_[i_++] : -1; }

// --------------------------- Preferences ------------------------------------
static std::mutex gTercihMx;
static std::map<std::string, std::string> gTercih;   // "alan/anahtar" -> metin
static void tercihYaz() {
  if (gTercihYolu.empty()) return;
  std::ofstream f(gTercihYolu, std::ios::binary | std::ios::trunc);
  for (auto &t : gTercih) f << t.first << "=" << t.second << "\n";
}
static void tercihOku() {
  std::ifstream f(gTercihYolu, std::ios::binary);
  std::string s;
  while (std::getline(f, s)) {
    size_t i = s.find('=');
    if (i != std::string::npos) gTercih[s.substr(0, i)] = s.substr(i + 1);
  }
}
bool Preferences::begin(const char *ad, bool) { ad_ = std::string(ad) + "/"; return true; }
bool Preferences::isKey(const char *k) { std::lock_guard<std::mutex> g(gTercihMx); return gTercih.count(ad_ + k) > 0; }
bool Preferences::remove(const char *k) {
  std::lock_guard<std::mutex> g(gTercihMx);
  bool v = gTercih.erase(ad_ + k) > 0;
  tercihYaz();
  return v;
}
size_t Preferences::putString(const char *k, const char *v) {
  std::lock_guard<std::mutex> g(gTercihMx);
  gTercih[ad_ + k] = v ? v : "";
  tercihYaz();
  return strlen(v ? v : "");
}
size_t Preferences::putInt(const char *k, int32_t v) { putString(k, std::to_string(v).c_str()); return 4; }
size_t Preferences::putBool(const char *k, bool v) { putString(k, v ? "1" : "0"); return 1; }
size_t Preferences::putFloat(const char *k, float v) { putString(k, std::to_string(v).c_str()); return 4; }
String Preferences::getString(const char *k, const char *yok) {
  std::lock_guard<std::mutex> g(gTercihMx);
  auto i = gTercih.find(ad_ + k);
  return i == gTercih.end() ? String(yok) : String(i->second);
}
size_t Preferences::getString(const char *k, char *b, size_t n) {
  if (!isKey(k)) return 0;
  String s = getString(k);
  s.toCharArray(b, n);
  return strlen(b) + 1;
}
int32_t Preferences::getInt(const char *k, int32_t yok) { return isKey(k) ? atoi(getString(k).c_str()) : yok; }
bool Preferences::getBool(const char *k, bool yok) { return isKey(k) ? getString(k) == "1" : yok; }
float Preferences::getFloat(const char *k, float yok) { return isKey(k) ? (float)atof(getString(k).c_str()) : yok; }

// --------------------------- I2S: mikrofon ve amfi --------------------------
// DMA: 6 x 240 cerceve = 90 ms. Mikrofon okunmazsa eskisi ezilir; amfi dolunca yazan bekler.
static const double KARE_MS = 1000.0 / 16000.0;
static const int64_t DMA_KARE = 1440;
static std::mutex gSesMx;
struct MikParca { int64_t bas; std::vector<int16_t> s; };
static std::vector<MikParca> gMikParca;
static double gMikBas = -1;
static int64_t gMikOkunan = 0;
static std::atomic<float> gMikGurultu{90.0f};     // ortam gurultusu (16 bit olcekte RMS); 90 ~ -51 dBFS
static std::atomic<bool> gMikVar{true}, gAmpVar{true};
struct AmpDilim { double t; float rms; uint32_t kare; };
static std::vector<AmpDilim> gAmpDilim;
static std::vector<int16_t> gAmpSes;              // calinan ses (mono), ses_yaz ile dosyaya
static double gAmpBitis = 0;
bool I2SClass::begin(i2s_mode_t, uint32_t, i2s_data_bit_width_t, i2s_slot_mode_t, int) {
  if (mikrofon_) { gMikBas = sanalMs(); return gMikVar; }
  return gAmpVar;
}
size_t I2SClass::readBytes(char *b, size_t n) {
  int64_t kare = (int64_t)(n / 4);
  int32_t *h = (int32_t *)b;
  Kilit k(gSesMx);
  int64_t uretilen = (int64_t)((sanalMs() - gMikBas) / KARE_MS);
  if (uretilen - gMikOkunan > DMA_KARE) gMikOkunan = uretilen - DMA_KARE;
  int64_t bas = gMikOkunan;
  double bekleMs = (double)(bas + kare - uretilen) * KARE_MS;
  gMikOkunan += kare;
  k.unlock();
  if (bekleMs > 0) uyu(bekleMs);
  k.lock();
  static uint32_t r = 2463534242u;
  float gur = gMikGurultu;
  for (int64_t i = 0; i < kare; i++) {
    r ^= r << 13; r ^= r >> 17; r ^= r << 5;
    float v = ((float)(r & 0xFFFF) / 32768.0f - 1.0f) * gur * 1.732f;
    for (auto &p : gMikParca) {
      int64_t j = bas + i - p.bas;
      if (j >= 0 && j < (int64_t)p.s.size()) v += p.s[(size_t)j];
    }
    v = std::max(-32768.0f, std::min(32767.0f, v));
    h[i] = (int32_t)(v * 16384.0f);                // firmware >> 14 ile 16 bit olcege iner
  }
  gMikParca.erase(std::remove_if(gMikParca.begin(), gMikParca.end(),
                                 [&](const MikParca &p) { return p.bas + (int64_t)p.s.size() < bas; }), gMikParca.end());
  return n;
}
size_t I2SClass::write(const uint8_t *b, size_t n) {
  size_t kare = n / 4;
  const int16_t *s = (const int16_t *)b;
  double sq = 0, t;
  {
    std::lock_guard<std::mutex> k(gSesMx);
    double simdi = sanalMs();
    if (gAmpBitis < simdi) gAmpBitis = simdi;
    t = gAmpBitis;
    for (size_t i = 0; i < kare; i++) { sq += (double)s[2 * i] * s[2 * i]; gAmpSes.push_back(s[2 * i]); }
    gAmpDilim.push_back({t, (float)sqrt(sq / (kare ? kare : 1)), (uint32_t)kare});
    gAmpBitis += (double)kare * KARE_MS;
    t = gAmpBitis - simdi - (double)DMA_KARE * KARE_MS;
  }
  if (t > 0) uyu(t);
  return n;
}

// --------------------------- Wi-Fi ------------------------------------------
WiFiClass WiFi;
static std::atomic<bool> gAgVar{true};            // erisim noktasi acik mi
static std::atomic<int> gAgGecikme{0};            // her istege ek gecikme (ms)
static std::atomic<bool> gAgKara{false};          // paketler kaybolur: baglanti reddedilmez, zaman asar
static std::atomic<double> gWifiHazir{-1};        // bu andan sonra bagli (-1: begin cagrilmadi)
static const double WIFI_BAGLANMA_MS = 1500;
struct Erisim { std::string ad, sifre, ip; bool kopru; };   // kopru: bu agdan kopruye ulasilir mi
static std::mutex gErisimMx;
static std::vector<Erisim> gErisim;               // bos: her ad ve sifre baglanir
static std::string gAd, gSifre, gIp = "127.0.0.1";
static std::atomic<bool> gKopruGorunur{true};
static void wifiDene() {
  std::lock_guard<std::mutex> k(gErisimMx);
  gWifiHazir = 1e15;                               // yanlis ad ya da sifre: hic baglanmaz
  for (auto &e : gErisim) {
    if (e.ad != gAd || e.sifre != gSifre) continue;
    gIp = e.ip;
    gKopruGorunur = e.kopru;
    gWifiHazir = sanalMs() + WIFI_BAGLANMA_MS;
  }
  if (gErisim.empty()) gWifiHazir = sanalMs() + WIFI_BAGLANMA_MS;
}
wl_status_t WiFiClass::status() {
  if (gWifiHazir < 0) return WL_DISCONNECTED;
  if (!gAgVar) return WL_CONNECTION_LOST;
  return sanalMs() >= gWifiHazir ? WL_CONNECTED : WL_DISCONNECTED;
}
void WiFiClass::begin(const char *ad, const char *sifre) {
  { std::lock_guard<std::mutex> k(gErisimMx); gAd = ad; gSifre = sifre ? sifre : ""; }
  wifiDene();
}
void WiFiClass::disconnect(bool) { gWifiHazir = -1; }
void WiFiClass::reconnect() { wifiDene(); }
IPAddress WiFiClass::localIP() { std::lock_guard<std::mutex> k(gErisimMx); return {gIp}; }

WiFiClient::~WiFiClient() { stop(); }
#ifdef __EMSCRIPTEN__
// Sayfa Module.kopru(istek: Uint8Array) => {govde: Uint8Array, ms, hiz} verirse istek ona gider, vermezse kopru yok sayilir.
// ms: ilk baytin gelmesi, hiz: ms basina bayt (0: hepsi birden). null: gonderilemedi.
EM_JS(int, kopruVar, (), { return Module.kopru ? 1 : 0; });
EM_JS(char *, kopruSor, (const char *istek, int n, int *boy, double *ms, double *hiz), {
  const y = Module.kopru(HEAPU8.slice(istek, istek + n));
  if (!y) return 0;
  const p = _malloc(y.govde.length || 1);
  HEAPU8.set(y.govde, p);
  HEAP32[boy >> 2] = y.govde.length;
  HEAPF64[ms >> 3] = y.ms || 0;
  HEAPF64[hiz >> 3] = y.hiz || 0;
  return p;
});
void WiFiClient::stop() { s_ = -1; gelen_.clear(); yolda_.clear(); alinan_ = 0; }
bool WiFiClient::baglan(const std::string &, int, uint32_t ms) {
  stop();
  kapandi_ = false;
  if (gAgGecikme > 0) delay((uint32_t)gAgGecikme);
  if (WiFi.status() != WL_CONNECTED) return false;
  if (gAgKara || !gKopruGorunur) { delay(ms); return false; }
  if (!kopruVar()) return false;
  s_ = 1;
  return true;
}
void WiFiClient::topla() {
  if (s_ == -1 || kapandi_ || !gAgVar || gAgKara || gSimdi < varis_) return;
  size_t n = hizi_ > 0 ? std::min(yolda_.size(), (size_t)((gSimdi - varis_) * hizi_)) : yolda_.size();
  if (n > alinan_) { gelen_.append(yolda_, alinan_, n - alinan_); alinan_ = n; }
  if (alinan_ >= yolda_.size()) kapandi_ = true;   // tek istek, tek yanit
}
bool WiFiClient::gonder(const char *b, size_t n, uint32_t) {
  int boy = 0;
  double ms = 0;
  char *y = kopruSor(b, (int)n, &boy, &ms, &hizi_);
  if (!y) return false;
  yolda_.assign(y, (size_t)boy);
  free(y);
  alinan_ = 0;
  varis_ = gSimdi + ms;
  return true;
}
#else
void WiFiClient::stop() {
  if (s_ != -1) SOKET_KAPAT((soket_t)s_);
  s_ = -1;
  gelen_.clear();
}
bool WiFiClient::baglan(const std::string &sunucu, int port, uint32_t ms) {
  stop();
  kapandi_ = false;
  if (gAgGecikme > 0) delay((uint32_t)gAgGecikme);
  if (WiFi.status() != WL_CONNECTED) return false;
  if (gAgKara || !gKopruGorunur) { delay(ms); return false; }
  soket_t s = socket(AF_INET, SOCK_STREAM, 0);
  if (s == INVALID_SOCKET) return false;
  sockaddr_in a{};
  a.sin_family = AF_INET;
  a.sin_port = htons((uint16_t)port);
  if (inet_pton(AF_INET, sunucu.c_str(), &a.sin_addr) != 1) { SOKET_KAPAT(s); return false; }
  int bir = 1;
  setsockopt(s, IPPROTO_TCP, TCP_NODELAY, (const char *)&bir, sizeof(bir));
  soketAski(s, true);
  if (::connect(s, (sockaddr *)&a, sizeof(a)) != 0) {
    if (!soketBekliyor()) { SOKET_KAPAT(s); return false; }
    fd_set y, h;
    FD_ZERO(&y); FD_SET(s, &y);
    FD_ZERO(&h); FD_SET(s, &h);
    double us = (double)ms * 1000.0 / gHiz;
    timeval tv{(long)(us / 1e6), (long)fmod(us, 1e6)};
    if (select((int)s + 1, nullptr, &y, &h, &tv) <= 0 || FD_ISSET(s, &h)) { SOKET_KAPAT(s); return false; }
  }
  s_ = (intptr_t)s;
  return true;
}
void WiFiClient::topla() {
  if (s_ == -1 || kapandi_ || !gAgVar || gAgKara) return;   // ag yokken veri gelmez, baglanti acik gorunur
  char b[4096];
  for (;;) {
    int n = (int)recv((soket_t)s_, b, sizeof(b), 0);
    if (n > 0) { gelen_.append(b, (size_t)n); if (gelen_.size() > 65536) return; continue; }
    if (n == 0 || !soketBekliyor()) kapandi_ = true;
    return;
  }
}
bool WiFiClient::gonder(const char *b, size_t n, uint32_t ms) {
  double son = sanalMs() + ms;
  size_t k = 0;
  while (k < n) {
    if (!gAgVar || gAgKara) { delay(20); if (sanalMs() > son) return false; continue; }
    int r = (int)send((soket_t)s_, b + k, (int)std::min<size_t>(n - k, 16384), 0);
    if (r > 0) { k += (size_t)r; continue; }
    if (!soketBekliyor() || sanalMs() > son) return false;
    delay(2);
  }
  return true;
}
#endif
size_t WiFiClient::available() { if (gelen_.empty()) topla(); return gelen_.size(); }
bool WiFiClient::connected() { topla(); return s_ != -1 && (!kapandi_ || !gelen_.empty()); }
size_t WiFiClient::readBytes(char *b, size_t n) {
  if (gelen_.size() < n) topla();
  size_t k = std::min(n, gelen_.size());
  memcpy(b, gelen_.data(), k);
  gelen_.erase(0, k);
  return k;
}

bool HTTPClient::begin(WiFiClient &c, const char *url) {
  std::string u(url);
  if (u.rfind("http://", 0) != 0) return false;
  u = u.substr(7);
  size_t i = u.find('/');
  std::string ev = u.substr(0, i);
  yol_ = i == std::string::npos ? "/" : u.substr(i);
  size_t p = ev.find(':');
  sunucu_ = ev.substr(0, p);
  port_ = p == std::string::npos ? 80 : atoi(ev.c_str() + p + 1);
  c_ = &c;
  basliklar_.clear();
  boyut_ = -1;
  return !sunucu_.empty();
}
void HTTPClient::end() { if (c_) c_->stop(); c_ = nullptr; }
void HTTPClient::addHeader(const char *ad, const char *d) { basliklar_ += std::string(ad) + ": " + d + "\r\n"; }
String HTTPClient::header(const char *ad) {
  for (auto &b : gelenBaslik_) if (b.first == ad) return String(b.second);
  return String();
}
bool HTTPClient::satirOku(std::string &satir, int &hata) {
  satir.clear();
  double son = sanalMs();
  for (;;) {
    if (c_->available()) {
      char ch;
      c_->readBytes(&ch, 1);
      son = sanalMs();
      if (ch == '\n') { if (!satir.empty() && satir.back() == '\r') satir.pop_back(); return true; }
      satir += ch;
      continue;
    }
    if (!c_->connected()) { hata = HTTPC_ERROR_CONNECTION_LOST; return false; }
    if (sanalMs() - son > okuMs_) { hata = HTTPC_ERROR_READ_TIMEOUT; return false; }
    delay(2);
  }
}
int HTTPClient::istek(const char *yontem, const char *govde, size_t n) {
  if (!c_ || !c_->baglan(sunucu_, port_, baglanMs_)) return HTTPC_ERROR_CONNECTION_REFUSED;
  std::string b = std::string(yontem) + " " + yol_ + " HTTP/1.1\r\nHost: " + sunucu_ +
                  "\r\nUser-Agent: ESP32HTTPClient\r\nConnection: close\r\n" + basliklar_;
  if (govde) b += "Content-Length: " + std::to_string(n) + "\r\n";
  b += "\r\n";
  if (govde) b.append(govde, n);
  if (!c_->gonder(b.data(), b.size(), okuMs_)) { c_->stop(); return HTTPC_ERROR_SEND_PAYLOAD_FAILED; }
  std::string s;
  int hata = 0;
  if (!satirOku(s, hata)) { c_->stop(); return hata; }
  int kod = s.size() > 9 ? atoi(s.c_str() + 9) : 0;
  gelenBaslik_.clear();
  boyut_ = -1;
  for (;;) {
    if (!satirOku(s, hata)) { c_->stop(); return hata; }
    if (s.empty()) return kod;
    size_t i = s.find(':');
    if (i == std::string::npos) continue;
    std::string ad = s.substr(0, i), d = s.substr(s.find_first_not_of(' ', i + 1) == std::string::npos ? s.size() : s.find_first_not_of(' ', i + 1));
    std::string kucuk = ad;
    std::transform(kucuk.begin(), kucuk.end(), kucuk.begin(), ::tolower);
    if (kucuk == "content-length") boyut_ = atoi(d.c_str());
    for (auto &t : topla_) {
      std::string tk = t;
      std::transform(tk.begin(), tk.end(), tk.begin(), ::tolower);
      if (tk == kucuk) gelenBaslik_.push_back({t, d});
    }
  }
}
String HTTPClient::getString() {
  std::string s;
  double son = sanalMs();
  while (boyut_ < 0 || s.size() < (size_t)boyut_) {
    size_t n = c_ ? c_->available() : 0;
    if (n) {
      if (boyut_ >= 0) n = std::min(n, (size_t)boyut_ - s.size());
      std::string p(n, '\0');
      c_->readBytes(&p[0], n);
      s += p;
      son = sanalMs();
      continue;
    }
    if (!c_ || !c_->connected() || sanalMs() - son > okuMs_) break;
    delay(2);
  }
  return String(s);
}
String HTTPClient::errorToString(int k) {
  return k == -1 ? "connection refused" : k == -3 ? "send payload failed" : k == -5 ? "connection lost"
         : k == -11 ? "read Timeout" : "error";
}

// --------------------------- Ekran ------------------------------------------
static std::mutex gKareMx;
static uint8_t gKare[1024];
static std::string gKareYazi;
static uint64_t gKareSayisi = 0;
static bool gKisik = false;
void sanalKareYayinla(const uint8_t *t, const std::string &yazi) {
  {
    std::lock_guard<std::mutex> k(gKareMx);
    memcpy(gKare, t, sizeof(gKare));
    gKareYazi = yazi;
    gKareSayisi++;
  }
  delay(24);                                       // 1 KB, 400 kHz I2C
}
void sanalEkranKis(bool k) { std::lock_guard<std::mutex> g(gKareMx); gKisik = k; }

// --------------------------- Kontrol kapisi ---------------------------------
static std::string jsonMetin(const std::string &s) {
  std::string o = "\"";
  for (unsigned char c : s) {
    if (c == '"' || c == '\\') { o += '\\'; o += (char)c; }
    else if (c < 0x20) { char b[8]; snprintf(b, sizeof(b), "\\u%04x", c); o += b; }
    else o += (char)c;
  }
  return o + "\"";
}
static std::string komut(const std::string &satir) {
  std::istringstream g(satir);
  std::string ad;
  g >> ad;
  std::ostringstream o;
  if (ad == "pin") { int p, v; g >> p >> v; pinSur(p, v); return "{\"ok\":true}"; }
  if (ad == "cikis") { int p; g >> p; return "{\"ok\":true,\"deger\":" + std::to_string(gCikis[p & 63]) + "}"; }
  if (ad == "seri") {
    std::string m = satir.size() > 5 ? satir.substr(5) : "";
    std::lock_guard<std::mutex> k(gSeriMx);
    for (char c : m) gSeriGiris.push_back(c);
    gSeriGiris.push_back('\n');
    return "{\"ok\":true}";
  }
  if (ad == "durum") {
    std::string y = sanalYazilimDurumu();
    std::lock_guard<std::mutex> k(gKareMx);
    o << "{\"ok\":true,\"t\":" << (int64_t)sanalMs() << ",\"kare\":" << gKareSayisi << ",\"kisik\":" << (gKisik ? "true" : "false")
      << ",\"yazi\":" << jsonMetin(gKareYazi) << "," << y << "}";
    return o.str();
  }
  if (ad == "ekran") {
    static const char *h = "0123456789abcdef";
    std::lock_guard<std::mutex> k(gKareMx);
    std::string s;
    for (uint8_t b : gKare) { s += h[b >> 4]; s += h[b & 15]; }
    o << "{\"ok\":true,\"t\":" << (int64_t)sanalMs() << ",\"yazi\":" << jsonMetin(gKareYazi) << ",\"bit\":\"" << s << "\"}";
    return o.str();
  }
  if (ad == "gunluk") {                            // gunluk <kacinci satirdan itibaren>
    size_t i = 0;
    g >> i;
    std::lock_guard<std::mutex> k(gSeriMx);
    o << "{\"ok\":true,\"son\":" << gGunluk.size() << ",\"satirlar\":[";
    for (size_t j = i; j < gGunluk.size(); j++) o << (j > i ? "," : "") << "[" << (int64_t)gGunluk[j].t << "," << jsonMetin(gGunluk[j].metin) << "]";
    o << "]}";
    return o.str();
  }
  if (ad == "don") {                               // don x y z ms: durusu yumusak degistir
    Don d;
    g >> d.son.x >> d.son.y >> d.son.z >> d.sure;
    std::lock_guard<std::mutex> k(gIvmeMx);
    d.ilk = gDon.son;
    d.bas = sanalMs();
    gDon = d;
    return "{\"ok\":true}";
  }
  if (ad == "salla") {                             // salla ms hz g x y z
    Salla s;
    g >> s.sure >> s.hz >> s.g >> s.eksen.x >> s.eksen.y >> s.eksen.z;
    s.bas = sanalMs();
    std::lock_guard<std::mutex> k(gIvmeMx);
    gSalla = s;
    return "{\"ok\":true}";
  }
  if (ad == "sicaklik") { float v; g >> v; gSicaklik = v; return "{\"ok\":true}"; }
  if (ad == "mik") {                               // mik <gecikme ms> <16 kHz s16le dosya>
    int ms;
    std::string yol;
    g >> ms;
    std::getline(g >> std::ws, yol);
    std::ifstream f(yol, std::ios::binary);
    std::string b((std::istreambuf_iterator<char>(f)), std::istreambuf_iterator<char>());
    MikParca p;
    p.s.resize(b.size() / 2);
    memcpy(p.s.data(), b.data(), p.s.size() * 2);
    std::lock_guard<std::mutex> k(gSesMx);
    p.bas = (int64_t)((sanalMs() + ms - gMikBas) / KARE_MS);
    gMikParca.push_back(std::move(p));
    return "{\"ok\":true}";
  }
  if (ad == "gurultu") { float v; g >> v; gMikGurultu = v; return "{\"ok\":true}"; }
  if (ad == "ses") {                               // ses <t0 ms>: o andan beri calinan sesin 16 ms'lik ozeti
    double t0 = 0;
    g >> t0;
    std::lock_guard<std::mutex> k(gSesMx);
    o << "{\"ok\":true,\"dilim\":[";
    bool ilk = true;
    for (auto &d : gAmpDilim) {
      if (d.t < t0) continue;
      o << (ilk ? "" : ",") << "[" << (int64_t)d.t << "," << (int)d.rms << "," << d.kare << "]";
      ilk = false;
    }
    o << "]}";
    return o.str();
  }
  if (ad == "ses_yaz") {
    std::string yol;
    std::getline(g >> std::ws, yol);
    std::lock_guard<std::mutex> k(gSesMx);
    std::ofstream f(yol, std::ios::binary);
    f.write((const char *)gAmpSes.data(), (std::streamsize)(gAmpSes.size() * 2));
    return "{\"ok\":true}";
  }
  if (ad == "ag") { int v; g >> v; gAgVar = v != 0; if (v) WiFi.reconnect(); return "{\"ok\":true}"; }
  if (ad == "erisim") {                            // erisim <kopru gorunur mu> <robotun ip'si> <ag adi>|<sifre>
    Erisim e;
    std::string kalan;
    g >> e.kopru >> e.ip;
    std::getline(g >> std::ws, kalan);
    size_t i = kalan.rfind('|');
    e.ad = kalan.substr(0, i);
    e.sifre = i == std::string::npos ? "" : kalan.substr(i + 1);
    std::lock_guard<std::mutex> k(gErisimMx);
    gErisim.push_back(e);
    return "{\"ok\":true}";
  }
  if (ad == "kara") { int v; g >> v; gAgKara = v != 0; return "{\"ok\":true}"; }
  if (ad == "gecikme") { int v; g >> v; gAgGecikme = v; return "{\"ok\":true}"; }
  if (ad == "saat_kaydir") { int64_t v; g >> v; gSaatKaydir = v; return "{\"ok\":true}"; }
  if (ad == "gorev_hata") { int v; g >> v; gGorevHata = v; return "{\"ok\":true}"; }
  if (ad == "kapat") { fflush(nullptr); _Exit(0); }
  return "{\"ok\":false,\"hata\":\"bilinmeyen komut\"}";
}

void setup();
void loop();
#ifdef __EMSCRIPTEN__
// --------------------------- Sayfaya acilan islevler ------------------------
extern "C" {
EMSCRIPTEN_KEEPALIVE void kart_tercih(const char *anahtar, const char *deger) { gTercih[std::string("pitircik/") + anahtar] = deger; }
EMSCRIPTEN_KEEPALIVE void kart_ac(uint32_t tohum, uint32_t basMs) {
  gRas.seed(tohum);
  gBasMs = basMs;
  emscripten_fiber_init_from_current_context(&gAnaFiber, gAnaAsync, sizeof(gAnaAsync));
  gorevAc([](void *) { setup(); for (;;) loop(); }, nullptr, "loopTask", 1);
}
EMSCRIPTEN_KEEPALIVE void kart_ilerle(double ms) { ilerle(ms); }
EMSCRIPTEN_KEEPALIVE const char *kart_komut(const char *satir) { static std::string y; y = komut(satir); return y.c_str(); }
EMSCRIPTEN_KEEPALIVE const uint8_t *kart_ekran() { return gKare; }
EMSCRIPTEN_KEEPALIVE double kart_kare() { return (double)gKareSayisi; }
EMSCRIPTEN_KEEPALIVE const int16_t *kart_ses() { return gAmpSes.data(); }
EMSCRIPTEN_KEEPALIVE int kart_ses_adet() { return (int)gAmpSes.size(); }
EMSCRIPTEN_KEEPALIVE void kart_ses_bosalt() { gAmpSes.clear(); gAmpDilim.clear(); }
EMSCRIPTEN_KEEPALIVE void kart_ivme(float x, float y, float z) { gDis = {x, y, z}; }
EMSCRIPTEN_KEEPALIVE void kart_mik(const int16_t *s, int n, double gecikmeMs) {
  gMikParca.push_back({(int64_t)((sanalMs() + gecikmeMs - gMikBas) / KARE_MS), std::vector<int16_t>(s, s + n)});
}
}
#else
static void kontrolDinle(int port) {
  soket_t s = socket(AF_INET, SOCK_STREAM, 0);
  sockaddr_in a{};
  a.sin_family = AF_INET;
  a.sin_port = htons((uint16_t)port);
  a.sin_addr.s_addr = htonl(INADDR_LOOPBACK);
  if (bind(s, (sockaddr *)&a, sizeof(a)) != 0 || listen(s, 4) != 0) { fprintf(stderr, "kontrol portu acilamadi\n"); _Exit(3); }
  for (;;) {
    soket_t c = accept(s, nullptr, nullptr);
    if (c == INVALID_SOCKET) continue;
    std::thread([c] {
      int bir = 1;
      setsockopt(c, IPPROTO_TCP, TCP_NODELAY, (const char *)&bir, sizeof(bir));
      std::string t;
      char b[4096];
      for (;;) {
        int n = (int)recv(c, b, sizeof(b), 0);
        if (n <= 0) break;
        t.append(b, (size_t)n);
        size_t i;
        while ((i = t.find('\n')) != std::string::npos) {
          std::string y = komut(t.substr(0, i)) + "\n";
          t.erase(0, i + 1);
          size_t k = 0;
          while (k < y.size()) {
            int r = (int)send(c, y.data() + k, (int)(y.size() - k), 0);
            if (r <= 0) break;
            k += (size_t)r;
          }
        }
      }
      fflush(nullptr);
      _Exit(0);                                    // kumandayi tutan surec kapandi: arkada kart kalmasin
    }).detach();
  }
}

// sanal_kart.py ASCII disi harfleri %XX yollar (Windows komut satiri UTF-8 tasimaz).
static std::string yuzdeCoz(const std::string &s) {
  std::string c;
  for (size_t i = 0; i < s.size(); i++) {
    if (s[i] == '%' && i + 2 < s.size()) { c += (char)strtoul(s.substr(i + 1, 2).c_str(), nullptr, 16); i += 2; }
    else c += s[i];
  }
  return c;
}

int main(int argc, char **argv) {
#ifdef _WIN32
  WSADATA w;
  WSAStartup(MAKEWORD(2, 2), &w);
  timeBeginPeriod(1);
  // Windows 11 arka plandaki surecin 1 ms istegini bir sure sonra yok sayar; ornekleme araligi bozulmasin.
  PROCESS_POWER_THROTTLING_STATE guc{};
  guc.Version = PROCESS_POWER_THROTTLING_CURRENT_VERSION;
  guc.ControlMask = 0x4 | PROCESS_POWER_THROTTLING_EXECUTION_SPEED;   // 0x4: IGNORE_TIMER_RESOLUTION
  SetProcessInformation(GetCurrentProcess(), ProcessPowerThrottling, &guc, sizeof(guc));
#endif
  int port = 0;
  std::vector<std::string> tercih;
  for (int i = 1; i + 1 < argc; i += 2) {
    std::string a = argv[i], d = argv[i + 1];
    if (a == "--kontrol") port = atoi(d.c_str());
    else if (a == "--hiz") gHiz = atof(d.c_str());
    else if (a == "--bas-ms") gBasMs = (uint32_t)strtoul(d.c_str(), nullptr, 10);
    else if (a == "--tercih-dosyasi") gTercihYolu = d;
    else if (a == "--tercih") tercih.push_back(yuzdeCoz(d));
    else if (a == "--gunluk") gGunlukYolu = d;
    else if (a == "--tohum") gRas.seed((uint32_t)strtoul(d.c_str(), nullptr, 10));
    else if (a == "--psram-hata") gPsramHata.push_back(atoi(d.c_str()));
    else if (a == "--ag") gAgVar = d != "0";
    else if (a == "--erisim") komut("erisim " + yuzdeCoz(d));
    else if (a == "--mik") gMikVar = d != "0";
    else if (a == "--amfi") gAmpVar = d != "0";
  }
  if (!gGunlukYolu.empty()) gGunlukDosya.open(gGunlukYolu, std::ios::binary | std::ios::trunc);
  tercihOku();
  for (auto &t : tercih) {                         // "anahtar=deger" ya da "alan/anahtar=deger"
    size_t i = t.find('=');
    std::string k = t.substr(0, i);
    gTercih[(k.find('/') == std::string::npos ? "pitircik/" : "") + k] = t.substr(i + 1);
  }
  gT0 = Saat::now();
  std::thread(kontrolDinle, port).detach();
  setup();
  for (;;) loop();
}
#endif
