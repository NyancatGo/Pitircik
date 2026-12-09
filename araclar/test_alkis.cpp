// ===========================================================
// alkis.h cevrimdisi C++ birim testleri
// Sentetik 16 ms ses kareleriyle alkis, gurultu eleme ve irkilme sinanir.
// ===========================================================
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <cmath>
#include "../firmware/pitircik_ana/alkis.h"

static int gGecen = 0;
static int gToplam = 0;

static void kontrol(const char *ad, bool kosul) {
  gToplam++;
  if (kosul) {
    gGecen++;
    std::printf("  [PASS] %s\n", ad);
  } else {
    std::printf("  [FAIL] %s\n", ad);
  }
}

struct Kare {
  float tepeDb;
  float rmsDb;
  float sivri;
};

static Kare odaGurultusu(int adim) {
  // Gercek /mikolc 2 tabanina yakin: -46..-44 dBFS RMS, -33..-30 dBFS tepe
  float d = (float)((adim % 5) - 2) * 0.4f;
  return { -31.5f + d, -45.5f + d, 2.5f };
}

static Kare alkisKaresi(float tepeDb) {
  // Sivri darbe: crest factor ~4.0 (+12 dB tepe-RMS farki)
  return { tepeDb, tepeDb - 12.0f, 4.0f };
}

static void adimBesle(AlkisDet &d, Kare k, uint32_t &now, bool irkilmeIzin,
                      int &alkisSay, int &irkilmeSay) {
  AlkisOlay o = alkisGuncelle(d, k.tepeDb, k.rmsDb, k.sivri, now, irkilmeIzin);
  if (o == ALKIS_CIFT) alkisSay++;
  if (o == ALKIS_IRKILME) irkilmeSay++;
  now += 16u;
}

static void gurultuKosu(AlkisDet &d, uint32_t sureMs, uint32_t &now, bool irkilmeIzin,
                        int &alkisSay, int &irkilmeSay) {
  int n = (int)(sureMs / 16u);
  for (int i = 0; i < n; i++) {
    adimBesle(d, odaGurultusu(i), now, irkilmeIzin, alkisSay, irkilmeSay);
  }
}

int main() {
  std::printf("== alkis.h DSP testleri ==\n");

  // 1) 10 farkli cift alkis (180..750 ms aralik) -> 10/10 tetik, 0 irkilme
  {
    int araliklar[10] = { 180, 220, 280, 340, 400, 460, 520, 600, 680, 750 };
    int tetik = 0, irkilme = 0;
    for (int i = 0; i < 10; i++) {
      AlkisDet d;
      uint32_t now = 1000u;
      alkisTamSifirla(d, now);
      int a = 0, irk = 0;
      gurultuKosu(d, 400u, now, true, a, irk);
      // 1. alkis (2 kare = 32 ms darbe + sonum)
      adimBesle(d, alkisKaresi(-10.0f), now, true, a, irk);
      adimBesle(d, alkisKaresi(-18.0f), now, true, a, irk);
      gurultuKosu(d, (uint32_t)araliklar[i] - 32u, now, true, a, irk);
      // 2. alkis
      adimBesle(d, alkisKaresi(-11.0f), now, true, a, irk);
      adimBesle(d, alkisKaresi(-18.0f), now, true, a, irk);
      gurultuKosu(d, 160u, now, true, a, irk);
      if (a == 1) tetik++;
      irkilme += irk;
    }
    kontrol("10 farkli cift alkis (180-750 ms) -> 10/10 tetik", tetik == 10 && irkilme == 0);
  }

  // 2) Cok hizli (80 ms yankisi) ve cok yavas (1100 ms) -> 0 tetik
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, true, a, irk);
    adimBesle(d, alkisKaresi(-10.0f), now, true, a, irk);
    gurultuKosu(d, 64u, now, true, a, irk);   // ~80 ms sonra (yanki)
    adimBesle(d, alkisKaresi(-11.0f), now, true, a, irk);
    gurultuKosu(d, 1100u, now, true, a, irk); // 1100 ms sonra ikinci
    adimBesle(d, alkisKaresi(-10.0f), now, true, a, irk);
    gurultuKosu(d, 160u, now, true, a, irk);
    kontrol("cok hizli (80 ms) ve cok yavas (1100 ms) -> 0 tetik", a == 0);
  }

  // 3) 5 sn bekleme korumasi
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, true, a, irk);
    // ilk cift
    adimBesle(d, alkisKaresi(-10.0f), now, true, a, irk);
    gurultuKosu(d, 350u, now, true, a, irk);
    adimBesle(d, alkisKaresi(-10.0f), now, true, a, irk);
    gurultuKosu(d, 120u, now, true, a, irk);
    // 2 sn sonra ikinci cift (bekleme icinde -> yok sayilmali)
    gurultuKosu(d, 1800u, now, true, a, irk);
    adimBesle(d, alkisKaresi(-10.0f), now, true, a, irk);
    gurultuKosu(d, 350u, now, true, a, irk);
    adimBesle(d, alkisKaresi(-10.0f), now, true, a, irk);
    gurultuKosu(d, 120u, now, true, a, irk);
    // 4 sn daha gecsin (toplam > 5 sn) -> yeniden tetiklemeli
    gurultuKosu(d, 4000u, now, true, a, irk);
    adimBesle(d, alkisKaresi(-10.0f), now, true, a, irk);
    gurultuKosu(d, 350u, now, true, a, irk);
    adimBesle(d, alkisKaresi(-10.0f), now, true, a, irk);
    gurultuKosu(d, 120u, now, true, a, irk);
    kontrol("5 sn bekleme korumasi -> toplam 2 tetik", a == 2);
  }

  // 4) 2 dk surekli konusma -> 0 yanlis tetik
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, true, a, irk);
    int n = (120000 / 16);
    for (int i = 0; i < n; i++) {
      // Heceler: 240 ms sesli (-16..-13 dBFS tepe, -22 dBFS RMS, sivri ~2.2), 120 ms ara
      int faz = i % 22;
      Kare k = (faz < 15) ? Kare{ -14.5f, -21.5f, 2.2f } : odaGurultusu(i);
      adimBesle(d, k, now, true, a, irk);
    }
    kontrol("2 dk surekli konusma -> 0 yanlis tetik", a == 0 && irk == 0);
  }

  // 5) 2 dk muzik -> 0 yanlis tetik
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, true, a, irk);
    int n = (120000 / 16);
    for (int i = 0; i < n; i++) {
      // Surekli ritim: yuksek RMS (-17 dBFS) + vurmalilar (-10 dBFS, uzun sonum)
      Kare k = (i % 30 < 10) ? Kare{ -10.0f, -16.5f, 2.1f } : Kare{ -15.0f, -20.0f, 1.8f };
      adimBesle(d, k, now, true, a, irk);
    }
    kontrol("2 dk muzik -> 0 yanlis tetik", a == 0 && irk == 0);
  }

  // 6) 2 dk klavye tiklamasi -> 0 yanlis tetik
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, true, a, irk);
    int n = (120000 / 16);
    for (int i = 0; i < n; i++) {
      // Klavye tiki: tepe -24..-21 dBFS (alkis esiginin altinda)
      Kare k = (i % 12 == 0) ? Kare{ -21.5f, -33.0f, 3.8f } : odaGurultusu(i);
      adimBesle(d, k, now, true, a, irk);
    }
    kontrol("2 dk klavye tiklamasi -> 0 yanlis tetik", a == 0 && irk == 0);
  }

  // 7) Yuksek siddetli ama kisa cift alkis -> irkilme degil cift alkis
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, true, a, irk);
    adimBesle(d, Kare{ -4.5f, -15.5f, 3.6f }, now, true, a, irk);   // kisa 16 ms alkis
    gurultuKosu(d, 350u, now, true, a, irk);
    adimBesle(d, Kare{ -4.5f, -15.5f, 3.6f }, now, true, a, irk);
    gurultuKosu(d, 160u, now, true, a, irk);
    kontrol("guclu cift alkis -> irkilme degil cift alkis", a == 1 && irk == 0);
  }

  // 8) IDLE'da kapi carpmasi (4 kare = 64 ms) -> irkilme + 60 sn bekleme korumasi
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, true, a, irk);
    auto carpma = [&]() {
      adimBesle(d, Kare{ -2.0f, -10.0f, 2.5f }, now, true, a, irk);
      adimBesle(d, Kare{ -2.5f, -10.5f, 2.5f }, now, true, a, irk);
      adimBesle(d, Kare{ -2.5f, -11.0f, 2.4f }, now, true, a, irk);
      adimBesle(d, Kare{ -3.0f, -11.5f, 2.4f }, now, true, a, irk);
    };
    carpma();
    // 20 sn sonra bir carpmada 60 sn korumasi
    gurultuKosu(d, 20000u, now, true, a, irk);
    carpma();
    // 45 sn daha sonra (toplam > 60 sn) -> yeniden irkilmeli
    gurultuKosu(d, 45000u, now, true, a, irk);
    carpma();
    kontrol("IDLE kapi carpmasi -> irkilme + 60 sn koruma", irk == 2);
  }

  // 9) IDLE disinda kapi carpmasi -> 0 irkilme
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, false, a, irk);
    adimBesle(d, Kare{ -2.0f, -10.0f, 2.5f }, now, false, a, irk);
    adimBesle(d, Kare{ -2.5f, -10.5f, 2.5f }, now, false, a, irk);
    adimBesle(d, Kare{ -2.5f, -11.0f, 2.4f }, now, false, a, irk);
    adimBesle(d, Kare{ -3.0f, -11.5f, 2.4f }, now, false, a, irk);
    kontrol("IDLE disinda kapi carpmasi -> 0 irkilme", irk == 0);
  }

  // 10) Yakin ve cok guclu cift alkis + yankili yurt odasi kuyrugu -> irkilme degil cift alkis
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, true, a, irk);
    auto yakinAlkis = [&]() {
      adimBesle(d, Kare{  3.0f,  -8.0f, 3.5f }, now, true, a, irk);
      adimBesle(d, Kare{  1.0f,  -9.5f, 3.3f }, now, true, a, irk);
      adimBesle(d, Kare{ -9.0f, -19.0f, 3.1f }, now, true, a, irk);
      adimBesle(d, Kare{ -16.0f, -26.0f, 2.8f }, now, true, a, irk);
      adimBesle(d, Kare{ -22.0f, -31.0f, 2.6f }, now, true, a, irk);
    };
    yakinAlkis();
    gurultuKosu(d, 350u, now, true, a, irk);
    yakinAlkis();
    gurultuKosu(d, 160u, now, true, a, irk);
    kontrol("yakin guclu cift alkis + yanki -> irkilme degil cift alkis", a == 1 && irk == 0);
  }

  // 11) Keskin unsuzlu yuksek konusma (2 dk) -> 0 yanlis tetik
  {
    AlkisDet d;
    uint32_t now = 1000u;
    alkisTamSifirla(d, now);
    int a = 0, irk = 0;
    gurultuKosu(d, 400u, now, true, a, irk);
    int n = (120000 / 16);
    for (int i = 0; i < n; i++) {
      // 20 kare (320 ms) dongu: 1 kare keskin unsuz + 11 kare (176 ms) sabit unlu + 8 kare (128 ms) ara
      int faz = i % 20;
      Kare k = odaGurultusu(i);
      if (faz == 0) k = Kare{ -14.0f, -23.5f, 3.0f };
      else if (faz < 12) k = Kare{ -15.0f, -21.5f, 2.1f };
      adimBesle(d, k, now, true, a, irk);
    }
    kontrol("keskin unsuzlu yuksek konusma (2 dk) -> 0 yanlis tetik", a == 0 && irk == 0);
  }

  std::printf("\nSONUC: %d/%d PASS\n", gGecen, gToplam);
  return (gGecen == gToplam) ? 0 : 1;
}
