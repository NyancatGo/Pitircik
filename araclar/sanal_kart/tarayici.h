// ===========================================================
// Pitircik - sanal kartin tarayici (WebAssembly) tarafi: gorevler, saat, disa acilan islevler.
// Tarayicida is parcacigi yok: her FreeRTOS gorevi bir fiber'dir ve yalniz beklerken sirayi birakir.
// Zaman sanaldir; sayfa kart_ilerle(ms) dedikce akar. Bu yuzden ayni tohum hep ayni sonucu verir ve
// saatlerce suren bir deneme saniyeler icinde kosulabilir.
// Yalniz kart.cpp icinden, __EMSCRIPTEN__ varken alinir.
// ===========================================================
#pragma once
#include <emscripten.h>
#include <emscripten/fiber.h>
#include <functional>
#include <memory>

static const size_t FIBER_YIGIN = 256 * 1024, FIBER_ASYNC = 128 * 1024;
struct SanalGorev {
  std::string ad;
  void (*f)(void *) = nullptr;
  void *arg = nullptr;
  int oncelik = 0;
  uint32_t bildirim = 0;
  uint64_t sira = 0;                   // en son ne zaman calisti: esit oncelikte en cok bekleyen once
  double uyan = 0;                     // bu anda hazir (ms)
  const std::function<bool()> *kosul = nullptr;   // bu dogru olunca beklemeden hazir
  bool bitti = false;
  std::unique_ptr<char[]> yigin, async;
  emscripten_fiber_t fiber;
};
static std::vector<SanalGorev *> gGorevler;
static SanalGorev *gCalisan = nullptr;
static emscripten_fiber_t gAnaFiber;
alignas(16) static char gAnaAsync[64 * 1024];
static double gSimdi = 0;

static void sirayiBirak() { emscripten_fiber_swap(&gCalisan->fiber, &gAnaFiber); }
static void uyu(double ms) {
  if (!gCalisan) return;
  gCalisan->uyan = gSimdi + std::max(ms, 0.02);    // delay(0) da saati oynatir: sonsuz dongu olmasin
  sirayiBirak();
}
// Kosul dogru olana ya da sure dolana kadar bekler (ms < 0: suresiz).
static bool kosulBekle(double ms, const std::function<bool()> &kosul) {
  if (kosul()) return true;
  if (ms == 0 || !gCalisan) return false;
  double son = ms < 0 ? INFINITY : gSimdi + ms;
  while (gSimdi < son) {
    gCalisan->uyan = son;
    gCalisan->kosul = &kosul;
    sirayiBirak();
    gCalisan->kosul = nullptr;
    if (kosul()) return true;
  }
  return false;
}
static void fiberGiris(void *p) {
  SanalGorev *g = (SanalGorev *)p;
  g->f(g->arg);
  g->bitti = true;
  sirayiBirak();                       // geri donulmez
}
static SanalGorev *gorevAc(void (*f)(void *), void *arg, const char *ad, int oncelik) {
  SanalGorev *g = new SanalGorev;      // gorev bitse de tutamac gecerli kalir
  g->ad = ad;
  g->f = f;
  g->arg = arg;
  g->oncelik = oncelik;
  g->yigin = std::make_unique<char[]>(FIBER_YIGIN);
  g->async = std::make_unique<char[]>(FIBER_ASYNC);
  emscripten_fiber_init(&g->fiber, fiberGiris, g, g->yigin.get(), FIBER_YIGIN, g->async.get(), FIBER_ASYNC);
  gGorevler.push_back(g);
  return g;
}
static void gorevBitir() {
  gCalisan->bitti = true;
  sirayiBirak();
}
// Sanal saati ilerletir: her an, hazir gorevlerden onceligi en yuksek olan calisir.
static void ilerle(double ms) {
  if (!(ms > 0)) return;
  double hedef = gSimdi + ms;
  static uint64_t sayac = 0;
  for (;;) {
    SanalGorev *sec = nullptr;
    double yakin = INFINITY;
    for (SanalGorev *g : gGorevler) {
      if (g->uyan <= gSimdi || (g->kosul && (*g->kosul)())) {
        if (!sec || g->oncelik > sec->oncelik || (g->oncelik == sec->oncelik && g->sira < sec->sira)) sec = g;
      } else {
        yakin = std::min(yakin, g->uyan);
      }
    }
    if (sec) {
      sec->sira = ++sayac;
      sec->uyan = INFINITY;
      gCalisan = sec;
      emscripten_fiber_swap(&gAnaFiber, &sec->fiber);
      gCalisan = nullptr;
      if (sec->bitti) {
        gGorevler.erase(std::find(gGorevler.begin(), gGorevler.end(), sec));
        sec->yigin.reset();
        sec->async.reset();
      }
      continue;
    }
    if (yakin > hedef) { gSimdi = hedef; return; }
    gSimdi = yakin;
  }
}

// --------------------------- FreeRTOS ---------------------------------------
struct SanalKuyruk { std::deque<std::vector<uint8_t>> d; size_t adet, boyut; };
struct SanalKilit { bool dolu = false; };
static double tikMs(TickType_t t) { return t == portMAX_DELAY ? -1.0 : (double)t; }
void sanalKritikGir() {}
void sanalKritikCik() {}
BaseType_t xTaskCreatePinnedToCore(void (*f)(void *), const char *ad, uint32_t, void *arg, UBaseType_t oncelik,
                                   TaskHandle_t *h, BaseType_t) {
  if (std::string(ad) == "parcaIndir" && gGorevHata > 0) { gGorevHata--; return 0; }
  SanalGorev *g = gorevAc(f, arg, ad, (int)oncelik);
  if (h) *h = g;
  return pdPASS;
}
void vTaskDelay(TickType_t t) { uyu(t == portMAX_DELAY ? INFINITY : (double)t); }
void vTaskDelete(TaskHandle_t t) {
  if (!t || t == gCalisan) gorevBitir();
  else { t->bitti = true; gGorevler.erase(std::remove(gGorevler.begin(), gGorevler.end(), t), gGorevler.end()); }
}
TaskHandle_t xTaskGetCurrentTaskHandle() { return gCalisan; }
UBaseType_t uxTaskGetStackHighWaterMark(TaskHandle_t) { return 4096; }
void xTaskNotifyGive(TaskHandle_t t) { if (t) t->bildirim++; }
uint32_t ulTaskNotifyTake(BaseType_t sifirla, TickType_t t) {
  SanalGorev *g = gCalisan;
  if (!kosulBekle(tikMs(t), [g] { return g->bildirim > 0; })) return 0;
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
  if (!kosulBekle(tikMs(t), [q] { return q->d.size() < q->adet; })) return pdFALSE;
  const uint8_t *b = (const uint8_t *)oge;
  q->d.emplace_back(b, b + q->boyut);
  return pdTRUE;
}
BaseType_t xQueueReceive(QueueHandle_t q, void *oge, TickType_t t) {
  if (!kosulBekle(tikMs(t), [q] { return !q->d.empty(); })) return pdFALSE;
  memcpy(oge, q->d.front().data(), q->boyut);
  q->d.pop_front();
  return pdTRUE;
}
UBaseType_t uxQueueMessagesWaiting(QueueHandle_t q) { return (UBaseType_t)q->d.size(); }
BaseType_t xSemaphoreTake(SemaphoreHandle_t s, TickType_t t) {
  if (!kosulBekle(tikMs(t), [s] { return !s->dolu; })) return pdFALSE;
  s->dolu = true;
  return pdTRUE;
}
BaseType_t xSemaphoreGive(SemaphoreHandle_t s) { s->dolu = false; return pdTRUE; }
