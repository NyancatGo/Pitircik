// ===========================================================
// vad.h (butonsuz dinleme) ve hareket.h (egme, yan yatma, ters cevirme) cevrimdisi C++ testleri
// Derleme: g++ -std=c++17 -o test_vad_hareket araclar/test_vad_hareket.cpp
// ===========================================================
#include <cstdio>
#include <cmath>
#include "../firmware/pitircik_ana/vad.h"
#include "../firmware/pitircik_ana/hareket.h"

static int gGecen = 0, gToplam = 0;
static void kontrol(const char *ad, bool kosul) {
  gToplam++;
  if (kosul) gGecen++;
  std::printf("  [%s] %s\n", kosul ? "PASS" : "FAIL", ad);
}

// 16 ms'lik parcalar; dinleme basindan karara kadar gecen sure (ms). karar: son karar.
struct Dinleme {
  Vad v;
  uint32_t t = 5000u;
  VadKarar karar = VAD_BEKLIYOR;
  Dinleme() { vadBaslat(v, t); }
  void besle(float db, uint32_t ms) {
    for (uint32_t son = t + ms; t < son && karar != VAD_BITTI && karar != VAD_VAZGEC;) { t += 16u; karar = vadGuncelle(v, db, t); }
  }
  uint32_t sure() const { return t - 5000u; }
};

struct Durus {
  Hareket h;
  uint32_t t = 1000u;
  int yan = 0, ters = 0, dogru = 0;
  Durus(float x, float y, float z) { hareketBaslat(h); ver(x, y, z, 2000u); }
  void ver(float x, float y, float z, uint32_t ms) {
    for (uint32_t son = t + ms; t < son; t += 20u) {
      HareketOlay o = hareketGuncelle(h, x, y, z, t);
      yan += o == HO_YAN_YATTI; ters += o == HO_TERS_DONDU; dogru += o == HO_DOGRULDU;
    }
  }
};

int main() {
  std::printf("== vad.h ==\n");
  { Dinleme d; d.besle(-60, 20000); kontrol("kimse konusmazsa 4,5 sn'de vazgecer", d.karar == VAD_VAZGEC && d.sure() >= 4500 && d.sure() < 4600); }
  { Dinleme d; d.besle(-60, 800); d.besle(-25, 1500); kontrol("konusma basladi", d.karar == VAD_KONUSUYOR); d.besle(-60, 5000);
    kontrol("sustuktan 0,9 sn sonra biter", d.karar == VAD_BITTI && d.sure() >= 3180 && d.sure() < 3300); }
  { Dinleme d; d.besle(-60, 800); d.besle(-25, 700); d.besle(-60, 600); d.besle(-25, 700); d.besle(-60, 100); kontrol("cumle ici 0,6 sn'lik ara konusmayi bitirmez", d.karar == VAD_KONUSUYOR); }
  { Dinleme d; d.besle(-60, 800); for (int i = 0; i < 6; i++) { d.besle(-15, 48); d.besle(-60, 400); } kontrol("kisa tiklar konusma sayilmaz", d.karar == VAD_BEKLIYOR); }
  { Dinleme d; d.besle(-60, 500); d.besle(-20, 220); d.besle(-60, 9000); kontrol("0,22 sn'lik ses gonderilmez, sessizce vazgecilir", d.karar == VAD_VAZGEC); }
  { Dinleme d; d.besle(-60, 500); d.besle(-20, 9000); kontrol("susmayan ses 6 sn'de kesilir", d.karar == VAD_BITTI && d.sure() < 6800); }
  { Dinleme d; d.besle(-28, 20000); kontrol("surekli yuksek gurultu konusma sanilmaz", d.karar == VAD_VAZGEC); }

  std::printf("== hareket.h ==\n");
  { Durus r(0, 0, 1); kontrol("dik dururken kalibre olur, olay yok", r.h.kalibre && !r.yan && !r.ters && hareketBakis(r.h) == HB_MERKEZ); }
  { Durus r(0, 0, 1); r.ver(1, 0, 0.05f, 1200); int erken = r.yan; r.ver(1, 0, 0.05f, 1500); kontrol("yan yatma 1,5 sn sonra bir kez", !erken && r.yan == 1);
    r.ver(0, 0, 1, 3000); kontrol("diklesince uyanma olayi bir kez", r.dogru == 1 && r.h.durus == HD_DIK); }
  { Durus r(0, 0, 1); r.ver(0, 0.05f, -1, 1500); kontrol("ters cevirme bir kez", r.ters == 1 && !r.yan); }
  { Durus r(0, 0, 1); r.ver(0.42f, 0, 0.9f, 1500); uint8_t a = hareketBakis(r.h); r.ver(-0.42f, 0, 0.9f, 1500); uint8_t b = hareketBakis(r.h);
    kontrol("saga ve sola egince bakis iki ayri yone kayar", a != HB_MERKEZ && b != HB_MERKEZ && a != b); r.ver(0, 0, 1, 1500); kontrol("diklesince bakis ortalanir", hareketBakis(r.h) == HB_MERKEZ); }
  { Durus r(0.02f, 0.99f, 0.1f); r.ver(0.02f, 0.1f, 0.99f, 3000); kontrol("sensor baska yone takiliysa da yan yatmayi anlar", r.yan == 1); }
  { Durus r(0, 0, 1); for (int i = 0; i < 40; i++) r.ver(i % 2 ? 1.9f : -1.9f, 0, 0.6f, 60); kontrol("sallarken durus degismez", !r.yan && !r.ters); }

  std::printf("\nSONUC: %d/%d PASS\n", gGecen, gToplam);
  return gGecen == gToplam ? 0 : 1;
}
