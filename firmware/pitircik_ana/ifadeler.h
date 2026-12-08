// ===========================================================
// Pitircik - Yuz 2.0: kirpma, yildiz goz, utanma, gulme, merak,
// saskin ziplama, dusunme, zar, yazi-tura, tas-kagit-makas, acilis.
// YALNIZ UI gorevinden cagrilir. Her yuz* fonksiyonu ekrani temizler, cizer ve display() yapar.
// Bu dosya cizimler.h hemen ardindan dahil edilir (CIZ_SOL_X/SAG_X/GOZ_Y, cizYumusat).
// Gozler ~30x30, merkezler cizimler.h ile ayni. Agiz bolgesi y 40..60.
// ===========================================================
#pragma once
#include <Arduino.h>
#include <Adafruit_SSD1306.h>
#include <math.h>

static float ifadeSinir(float t) {
  if (t < 0.0f) return 0.0f;
  if (t > 1.0f) return 1.0f;
  return t;
}

// Metni yatayda ortalar. boyut: Adafruit yazi olcegi (1 = 6x8, 2 = 12x16).
static void ifadeMetinOrtala(Adafruit_SSD1306 &d, const char *s, int y, int boyut) {
  if (!s || boyut < 1) return;
  int nch = (int)strlen(s);
  int w = 6 * boyut * nch;
  int x = (128 - w) / 2;
  if (x < 0) x = 0;
  if (y < 0) y = 0;
  d.setTextSize(boyut);
  d.setTextColor(SSD1306_WHITE);
  d.setCursor(x, y);
  d.print(s);
}

// Kalin yay. parca bitleri: 1 sol-ust, 2 sag-ust, 4 sag-alt, 8 sol-alt.
static void ifadeYay(Adafruit_SSD1306 &d, int cx, int cy, int r, uint8_t parca, int kalinlik) {
  if (kalinlik < 1) kalinlik = 1;
  for (int i = 0; i < kalinlik; i++) {
    int rr = r - i;
    if (rr > 1) d.drawCircleHelper(cx, cy, rr, parca, SSD1306_WHITE);
  }
}

// Yuvarlak kose goz. w/h ~30, rad en fazla 10. bx/by gozbebegi kaymasi.
static void ifadeGoz(Adafruit_SSD1306 &d, int cx, int cy, int w, int h,
                     int bx, int by, int pr) {
  if (w < 4) w = 4;
  if (h < 2) h = 2;
  int rad = h / 2;
  if (rad > w / 2) rad = w / 2;
  if (rad > 10) rad = 10;
  d.fillRoundRect(cx - w / 2, cy - h / 2, w, h, rad, SSD1306_WHITE);
  if (pr > 0 && h >= 10 && w >= 10) {
    int limx = w / 2 - pr - 2;
    int limy = h / 2 - pr - 2;
    if (limx < 0) limx = 0;
    if (limy < 0) limy = 0;
    if (bx > limx) bx = limx;
    if (bx < -limx) bx = -limx;
    if (by > limy) by = limy;
    if (by < -limy) by = -limy;
    d.fillCircle(cx + bx, cy + by, pr, SSD1306_BLACK);
    int hx = cx + bx - pr / 2;
    int hy = cy + by - pr / 2;
    d.drawPixel(hx, hy, SSD1306_WHITE);
    if (pr >= 4) d.drawPixel(hx + 1, hy, SSD1306_WHITE);
  }
}

// Dolu elips (zar atisi ve saskin ezilme). rx==ry iken de ayni yol, sicrama olmasin.
static void ifadeElipsDolu(Adafruit_SSD1306 &d, int cx, int cy, int rx, int ry, uint16_t renk) {
  if (rx < 1) rx = 1;
  if (ry < 1) ry = 1;
  int ry2 = ry * ry;
  for (int y = -ry; y <= ry; y++) {
    int k = ry2 - y * y;
    if (k < 0) k = 0;
    int x = (int)lroundf((float)rx * sqrtf((float)k) / (float)ry);
    d.drawFastHLine(cx - x, cy + y, x * 2 + 1, renk);
  }
}

// Genis acik agiz: duz ust, yuvarlak alt (yan yatmis D). Yalniz kendi kutusuna cizer.
static void ifadeDAgiz(Adafruit_SSD1306 &d, int cx, int ust, int rx, int ry, int kenar) {
  if (rx < 6) rx = 6;
  if (ry < 6) ry = 6;
  if (kenar < 2) kenar = 2;
  if (ust < 0) ust = 0;
  if (ust + ry > 63) ry = 63 - ust;
  if (ry < 6) return;
  for (int y = 0; y <= ry; y++) {
    float ny = (float)y / (float)ry;
    float k = 1.0f - ny * ny;
    if (k < 0.0f) k = 0.0f;
    int xw = (int)lroundf((float)rx * sqrtf(k));
    int yy = ust + y;
    d.drawFastHLine(cx - xw, yy, xw * 2 + 1, SSD1306_WHITE);
    if (y >= kenar) {
      int xi = xw - kenar;
      if (xi > 1) d.drawFastHLine(cx - xi, yy, xi * 2 + 1, SSD1306_BLACK);
    }
  }
}

// 5 kose yildiz, birim * 256, ekran y asagi. Dis, ic, dis, ic...
static const int16_t IFD_YILDIZ[10][2] = {
  {   0, -256}, { 150, -207}, { 243,  -79}, { 243,   79}, { 150,  207},
  {   0,  256}, {-150,  207}, {-243,   79}, {-243,  -79}, {-150, -207},
};

static void ifadeYildiz(Adafruit_SSD1306 &d, int cx, int cy, int rDis) {
  if (rDis < 4) rDis = 4;
  int rIc = (rDis * 2) / 5;
  if (rIc < 2) rIc = 2;
  int xs[10], ys[10];
  for (int i = 0; i < 10; i++) {
    int rr = (i & 1) ? rIc : rDis;
    xs[i] = cx + (int)IFD_YILDIZ[i][0] * rr / 256;
    ys[i] = cy + (int)IFD_YILDIZ[i][1] * rr / 256;
  }
  for (int i = 0; i < 10; i++) {
    int j = (i + 1) % 10;
    d.fillTriangle(cx, cy, xs[i], ys[i], xs[j], ys[j], SSD1306_WHITE);
  }
}

// Yildiz ucuna yakin ufak parilti; biri sirayla soner.
static void ifadeParilti(Adafruit_SSD1306 &d, int cx, int cy, int rDis, uint32_t now, int faz) {
  static const uint8_t uc[3] = {0, 2, 8}; // ust, sag-ust, sol-ust
  uint32_t soluk = (now / 150u + (uint32_t)faz) % 3u;
  int dist = rDis + 6;
  for (uint32_t i = 0; i < 3u; i++) {
    if (i == soluk) continue;
    int k = uc[i];
    int x = cx + (int)IFD_YILDIZ[k][0] * dist / 256;
    int y = cy + (int)IFD_YILDIZ[k][1] * dist / 256;
    d.fillRect(x - 1, y - 1, 2, 2, SSD1306_WHITE);
  }
}

// Sirali titresim: esik buyudukce daha cok piksel kalir (0 = yok, 1 = tam).
static void ifadeDither(Adafruit_SSD1306 &d, int x, int y, int w, int h, float gorunur) {
  if (gorunur >= 0.99f || w <= 0 || h <= 0) return;
  if (gorunur <= 0.0f) {
    d.fillRect(x, y, w, h, SSD1306_BLACK);
    return;
  }
  static const uint8_t bayer[4][4] = {
    { 0,  8,  2, 10},
    {12,  4, 14,  6},
    { 3, 11,  1,  9},
    {15,  7, 13,  5},
  };
  int esik = (int)lroundf(gorunur * 16.0f);
  if (esik < 0) esik = 0;
  if (esik > 16) esik = 16;
  for (int py = 0; py < h; py++) {
    for (int px = 0; px < w; px++) {
      if ((int)bayer[py & 3][px & 3] >= esik)
        d.drawPixel(x + px, y + py, SSD1306_BLACK);
    }
  }
}

static void ifadeGlif(Adafruit_SSD1306 &d, char ch, int x, int y) {
  d.setTextSize(2);
  d.setTextColor(SSD1306_WHITE);
  d.setCursor(x, y);
  d.print(ch);
  d.setCursor(x + 1, y);
  d.print(ch);
}

// Acilis: 0..1, tepe ~1.13, sonra 1.00'a oturur.
static float ifadeAsim(float t) {
  if (t <= 0.0f) return 0.0f;
  if (t >= 1.0f) return 1.0f;
  if (t < 0.70f) return 1.13f * cizYumusat(t / 0.70f);
  return 1.13f - 0.13f * cizYumusat((t - 0.70f) / 0.30f);
}

static void ifadeDalga(Adafruit_SSD1306 &d, int cx, int cy) {
  static const int8_t dx[5] = {-12, -6, 0, 6, 12};
  static const int8_t dy[5] = {1, -2, 1, -2, 1};
  for (int i = 0; i < 4; i++) {
    int x0 = cx + dx[i], y0 = cy + dy[i];
    int x1 = cx + dx[i + 1], y1 = cy + dy[i + 1];
    d.drawLine(x0, y0, x1, y1, SSD1306_WHITE);
    d.drawLine(x0, y0 + 1, x1, y1 + 1, SSD1306_WHITE);
  }
}

static void ifadeAllik(Adafruit_SSD1306 &d, int cx, int y0) {
  for (int i = 0; i < 3; i++) {
    int x0 = cx - 7 + i * 6;
    d.drawLine(x0, y0, x0 + 4, y0 + 4, SSD1306_WHITE);
    d.drawLine(x0, y0 + 1, x0 + 4, y0 + 5, SSD1306_WHITE);
  }
}

// ---- zar ----
// 27x27 (~26), tek piksel: pip merkezi tam oturur. r kose 6.
static void ifadeZarGovde(Adafruit_SSD1306 &d, int cx, int cy, float aci) {
  const int yari = 13;
  const int kose = 6;
  if (fabsf(aci) < 0.02f) {
    d.fillRoundRect(cx - yari, cy - yari, yari * 2 + 1, yari * 2 + 1, kose, SSD1306_WHITE);
    return;
  }
  float sn = sinf(aci), cs = cosf(aci);
  const int ic = yari - kose;
  const int kose2 = kose * kose;
  for (int py = -18; py <= 18; py++) {
    for (int px = -18; px <= 18; px++) {
      float xr = (float)px * cs + (float)py * sn;
      float yr = -(float)px * sn + (float)py * cs;
      float ax = fabsf(xr), ay = fabsf(yr);
      if (ax > (float)yari || ay > (float)yari) continue;
      if (ax > (float)ic && ay > (float)ic) {
        float dx = ax - (float)ic, dy = ay - (float)ic;
        if (dx * dx + dy * dy > (float)kose2) continue;
      }
      d.drawPixel(cx + px, cy + py, SSD1306_WHITE);
    }
  }
}

static uint8_t ifadeZarAnlik(uint32_t kare, int i) {
  uint32_t h = kare * 2246822519u ^ (uint32_t)(i * 3266489917u + 0x9E3779B9u);
  h ^= h >> 16;
  h *= 0x7FEB352Du;
  h ^= h >> 15;
  return (uint8_t)(1u + (h % 6u));
}

static void ifadeZarPip(Adafruit_SSD1306 &d, int cx, int cy, uint8_t yuz, float aci) {
  static const int8_t hucre[3] = {-8, 0, 8};
  // 3x3 bit: 0 sol-ust ... 8 sag-alt. 6 = iki sutun.
  static const uint16_t maske[7] = {
    0,
    (uint16_t)(1u << 4),
    (uint16_t)((1u << 0) | (1u << 8)),
    (uint16_t)((1u << 0) | (1u << 4) | (1u << 8)),
    (uint16_t)((1u << 0) | (1u << 2) | (1u << 6) | (1u << 8)),
    (uint16_t)((1u << 0) | (1u << 2) | (1u << 4) | (1u << 6) | (1u << 8)),
    (uint16_t)((1u << 0) | (1u << 2) | (1u << 3) | (1u << 5) | (1u << 6) | (1u << 8)),
  };
  if (yuz < 1 || yuz > 6) yuz = 1;
  uint16_t m = maske[yuz];
  float sn = sinf(aci), cs = cosf(aci);
  for (int i = 0; i < 9; i++) {
    if ((m & (uint16_t)(1u << i)) == 0) continue;
    int lx = hucre[i % 3];
    int ly = hucre[i / 3];
    int x = cx + (int)lroundf((float)lx * cs - (float)ly * sn);
    int y = cy + (int)lroundf((float)lx * sn + (float)ly * cs);
    d.fillCircle(x, y, 2, SSD1306_BLACK);
  }
}

// ---- tas / kagit / makas ikonlari (kutu ~22 px) ----
static void ifadeTas(Adafruit_SSD1306 &d, int cx, int cy) {
  d.fillCircle(cx, cy + 1, 9, SSD1306_WHITE);
  d.fillCircle(cx - 5, cy - 3, 5, SSD1306_WHITE);
  d.fillCircle(cx + 5, cy - 2, 4, SSD1306_WHITE);
  d.fillCircle(cx + 1, cy + 5, 4, SSD1306_WHITE);
}

static void ifadeKagit(Adafruit_SSD1306 &d, int cx, int cy) {
  d.fillRoundRect(cx - 8, cy - 10, 16, 20, 2, SSD1306_WHITE);
  d.drawFastHLine(cx - 5, cy - 5, 10, SSD1306_BLACK);
  d.drawFastHLine(cx - 5, cy - 1, 10, SSD1306_BLACK);
  d.drawFastHLine(cx - 5, cy + 3, 10, SSD1306_BLACK);
  d.drawFastHLine(cx - 5, cy + 7, 7, SSD1306_BLACK);
}

static void ifadeMakas(Adafruit_SSD1306 &d, int cx, int cy) {
  d.fillCircle(cx - 4, cy + 6, 4, SSD1306_WHITE);
  d.fillCircle(cx + 4, cy + 6, 4, SSD1306_WHITE);
  d.fillCircle(cx - 4, cy + 6, 2, SSD1306_BLACK);
  d.fillCircle(cx + 4, cy + 6, 2, SSD1306_BLACK);
  d.drawLine(cx - 10, cy - 10, cx + 5, cy + 2, SSD1306_WHITE);
  d.drawLine(cx - 9, cy - 10, cx + 6, cy + 2, SSD1306_WHITE);
  d.drawLine(cx + 10, cy - 10, cx - 5, cy + 2, SSD1306_WHITE);
  d.drawLine(cx + 9, cy - 10, cx - 6, cy + 2, SSD1306_WHITE);
}

static void ifadeTkm(Adafruit_SSD1306 &d, uint8_t tur, int cx, int cy) {
  if (tur == 1) ifadeKagit(d, cx, cy);
  else if (tur == 2) ifadeMakas(d, cx, cy);
  else ifadeTas(d, cx, cy);
}

// Sag goz asagi yaya kapanip acilir; sol goz acik daire (kapak alt yay birakir), kucuk gulus.
static void yuzGozKirp(Adafruit_SSD1306 &d, float t01) {
  float t = ifadeSinir(t01);
  float kap;
  if (t < 0.34f) kap = cizYumusat(t / 0.34f);
  else if (t < 0.58f) kap = 1.0f;
  else kap = 1.0f - cizYumusat((t - 0.58f) / 0.42f);

  d.clearDisplay();
  const int r = 15;
  d.fillCircle(CIZ_SOL_X, CIZ_GOZ_Y, r, SSD1306_WHITE);
  d.fillCircle(CIZ_SOL_X, CIZ_GOZ_Y, 5, SSD1306_BLACK);
  d.drawPixel(CIZ_SOL_X - 2, CIZ_GOZ_Y - 2, SSD1306_WHITE);
  d.drawPixel(CIZ_SOL_X - 1, CIZ_GOZ_Y - 2, SSD1306_WHITE);

  d.fillCircle(CIZ_SAG_X, CIZ_GOZ_Y, r, SSD1306_WHITE);
  d.fillCircle(CIZ_SAG_X, CIZ_GOZ_Y, 5, SSD1306_BLACK);
  d.drawPixel(CIZ_SAG_X - 2, CIZ_GOZ_Y - 2, SSD1306_WHITE);
  d.drawPixel(CIZ_SAG_X - 1, CIZ_GOZ_Y - 2, SSD1306_WHITE);

  int gor = 30 - (int)lroundf(cizYumusat(kap) * 24.0f); // 30 acik .. 6 yay
  if (gor < 6) gor = 6;
  int silBas = CIZ_GOZ_Y - r - 1;
  int silBit = (CIZ_GOZ_Y + r) - gor;
  if (silBit > silBas)
    d.fillRect(CIZ_SAG_X - r - 1, silBas, r * 2 + 3, silBit - silBas, SSD1306_BLACK);

  ifadeYay(d, 64, 46, 9, 0x4 | 0x8, 2);             // kucuk mutlu agiz
  d.display();
}

// Heyecan: 5 kose yildiz gozler +-2 px, cevrede parilti, genis acik gulus.
static void yuzYildizGoz(Adafruit_SSD1306 &d, uint32_t now) {
  float faz = (float)(now % 400u) / 400.0f * 6.2832f;
  int rSol = 13 + (int)lroundf(2.0f * sinf(faz));
  int rSag = 13 + (int)lroundf(2.0f * sinf(faz + 1.9f));
  d.clearDisplay();
  ifadeYildiz(d, CIZ_SOL_X, CIZ_GOZ_Y, rSol);
  ifadeYildiz(d, CIZ_SAG_X, CIZ_GOZ_Y, rSag);
  ifadeParilti(d, CIZ_SOL_X, CIZ_GOZ_Y, rSol, now, 0);
  ifadeParilti(d, CIZ_SAG_X, CIZ_GOZ_Y, rSag, now, 1);
  ifadeDAgiz(d, 64, 46, 18, 14, 3);
  d.display();
}

// Utangac: biraz kucuk goz, asagi-yan bakis, capraz allik, dalgali agiz, 1 px sallanma.
static void yuzUtanma(Adafruit_SSD1306 &d, uint32_t now) {
  float faz = (float)(now % 1600u) / 1600.0f * 6.2832f;
  int sal = (int)lroundf(sinf(faz));               // -1, 0, 1
  d.clearDisplay();
  ifadeGoz(d, CIZ_SOL_X + sal, CIZ_GOZ_Y, 24, 22, 5, 4, 4);
  ifadeGoz(d, CIZ_SAG_X + sal, CIZ_GOZ_Y, 24, 22, 5, 4, 4);
  ifadeAllik(d, CIZ_SOL_X + sal, 37);
  ifadeAllik(d, CIZ_SAG_X + sal, 37);
  ifadeDalga(d, 64 + sal, 53);
  d.display();
}

// Kahkaha: kalin yukari yay gozler (^ ^), ~4 Hz, +-2 px; genis D agiz.
static void yuzGulme(Adafruit_SSD1306 &d, uint32_t now) {
  float faz = (float)(now % 250u) / 250.0f * 6.2832f;
  int zipla = (int)lroundf(2.0f * sinf(faz));
  int gy = CIZ_GOZ_Y + 6 + zipla;
  d.clearDisplay();
  ifadeYay(d, CIZ_SOL_X, gy, 14, 0x1 | 0x2, 3);
  ifadeYay(d, CIZ_SAG_X, gy, 14, 0x1 | 0x2, 3);
  ifadeDAgiz(d, 64, 44 + zipla, 22, 15, 3);
  d.display();
}

// Merak: gozlerden biri buyuk, ikisi sag-uste bakar, sag ustte ziplayan "?".
static void yuzMerak(Adafruit_SSD1306 &d, uint32_t now) {
  float faz = (float)(now % 700u) / 700.0f * 6.2832f;
  int bob = (int)lroundf(3.0f * sinf(faz));
  int gy = 1 + bob;
  if (gy < 0) gy = 0;
  d.clearDisplay();
  ifadeGoz(d, CIZ_SOL_X, CIZ_GOZ_Y, 34, 34, 5, -5, 6);   // buyuk
  ifadeGoz(d, CIZ_SAG_X, CIZ_GOZ_Y, 22, 22, 4, -4, 4);   // kucuk, ? icin yer
  ifadeYay(d, 68, 50, 7, 0x4 | 0x8, 2);
  ifadeGlif(d, '?', 106, gy);
  d.setTextSize(1);
  d.display();
}

// Saskin ziplama: iri yuvarlak goz, kucuk bebeker, parabola, "!", kucuk "o".
static void yuzSaskinZipla(Adafruit_SSD1306 &d, float t01) {
  float t = ifadeSinir(t01);
  float p = 4.0f * t * (1.0f - t);                // 0..1..0
  int dy = -(int)lroundf(8.0f * p);
  int rx = 15, ry = 15;
  if (t > 0.90f) {
    float q = sinf((t - 0.90f) / 0.10f * 3.1416f);
    rx = 15 + (int)lroundf(2.0f * q);
    ry = 15 - (int)lroundf(3.0f * q);
    if (ry < 11) ry = 11;
  }
  int cy = CIZ_GOZ_Y + dy;
  d.clearDisplay();
  ifadeElipsDolu(d, CIZ_SOL_X, cy, rx, ry, SSD1306_WHITE);
  ifadeElipsDolu(d, CIZ_SAG_X, cy, rx, ry, SSD1306_WHITE);
  d.fillCircle(CIZ_SOL_X, cy, 3, SSD1306_BLACK);
  d.fillCircle(CIZ_SAG_X, cy, 3, SSD1306_BLACK);
  d.drawPixel(CIZ_SOL_X - 1, cy - 1, SSD1306_WHITE);
  d.drawPixel(CIZ_SAG_X - 1, cy - 1, SSD1306_WHITE);
  int my = 51 + dy;
  d.drawCircle(64, my, 4, SSD1306_WHITE);
  d.drawCircle(64, my, 3, SSD1306_WHITE);
  ifadeGlif(d, '!', 112, 2 + dy);
  d.setTextSize(1);
  d.display();
}

// Dusunme: gozler sol-uste, hafif dar; sag ustte "..." sirayla.
static void yuzDusunme(Adafruit_SSD1306 &d, uint32_t now) {
  int kac = (int)((now / 450u) % 3u) + 1;          // 1, 2, 3, tekrar
  d.clearDisplay();
  ifadeGoz(d, CIZ_SOL_X, CIZ_GOZ_Y, 30, 20, -5, -4, 4);
  ifadeGoz(d, CIZ_SAG_X, CIZ_GOZ_Y, 30, 20, -5, -4, 4);
  for (int i = 0; i < kac; i++)
    d.fillCircle(104 + i * 8, 6, 2, SSD1306_WHITE);
  d.fillRoundRect(56, 52, 16, 3, 1, SSD1306_WHITE);
  d.display();
}

// 1..3 zar ortada. t01<0.7 yuvarlanir (pip ~80 ms, millis), sonra sonuc + minik ziplama.
static void yuzZar(Adafruit_SSD1306 &d, const uint8_t *sonuclar, int adet, float t01) {
  float t = ifadeSinir(t01);
  int n = adet;
  if (n < 0) n = 0;
  if (n > 3) n = 3;
  bool oturdu = t >= 0.7f;
  float don = 1.0f;
  int zipla = 0;
  if (oturdu) {
    float u = (t - 0.7f) / 0.3f;
    don = (u < 0.40f) ? (1.0f - u / 0.40f) : 0.0f;
    if (u < 0.70f) zipla = -(int)lroundf(3.0f * sinf((u / 0.70f) * 3.1416f));
  }
  uint32_t ms = millis();
  uint32_t kare = ms / 80u;
  d.clearDisplay();
  if (n > 0) {
    const int aralik = 36;
    int ilk = 64 - ((n - 1) * aralik) / 2;
    for (int i = 0; i < n; i++) {
      float faz = (float)(ms % 420u) / 420.0f * 6.2832f + (float)i * 1.4f;
      float aci = don * 0.20f * sinf(faz);
      int ox = (int)lroundf(don * 2.0f * sinf(faz * 0.8f + 0.6f));
      int oy = (int)lroundf(don * 2.0f * cosf(faz * 0.9f)) + zipla;
      int cx = ilk + i * aralik + ox;
      int cy = 32 + oy;
      uint8_t yuz = ifadeZarAnlik(kare, i);
      if (oturdu) {
        yuz = 1;
        if (sonuclar) {
          uint8_t v = sonuclar[i];
          if (v >= 1 && v <= 6) yuz = v;
        }
      }
      ifadeZarGovde(d, cx, cy, aci);
      ifadeZarPip(d, cx, cy, yuz, aci);
    }
  }
  d.display();
}

// Yazi-tura: elips genisligi doner, yukari cikip iner. Son yuz daire + YAZI/TURA.
// tura true ise TURA, degilse YAZI.
static void yuzYaziTura(Adafruit_SSD1306 &d, bool tura, float t01) {
  float t = ifadeSinir(t01);
  float donT = (t < 0.80f) ? (t / 0.80f) : 1.0f;
  float genis = fabsf(cosf(donT * 3.0f * 6.2832f));
  if (t >= 0.80f) genis = 1.0f;
  int ry = 18;
  int rx = (int)lroundf((float)ry * genis);
  if (rx < 1) rx = 1;
  float yuk = 4.0f * t * (1.0f - t);
  int cy = 32 - (int)lroundf(10.0f * yuk);
  d.clearDisplay();
  ifadeElipsDolu(d, 64, cy, rx, ry, SSD1306_WHITE);
  if (rx >= 5) {
    int irx = rx - 3;
    int iry = ry - 3;
    if (irx < 1) irx = 1;
    ifadeElipsDolu(d, 64, cy, irx, iry, SSD1306_BLACK);
  }
  if (t >= 0.82f && rx >= 14) {
    float g = cizYumusat((t - 0.82f) / 0.18f);
    const char *yazi = tura ? "TURA" : "YAZI";
    int ty = cy - 4;
    ifadeMetinOrtala(d, yazi, ty, 1);
    ifadeDither(d, (128 - 24) / 2, ty, 24, 8, g);
  }
  d.setTextSize(1);
  d.display();
}

// Ilk yari: TAS.. / KAGIT.. / MAKAS!  Ikinci yari: SEN (oyuncu, sol) ve BEN (robot, sag).
// sonuc 0 berabere, 1 oyuncu kazandi, 2 robot kazandi.
static void yuzTasKagitMakas(Adafruit_SSD1306 &d, uint8_t robot, uint8_t oyuncu,
                            uint8_t sonuc, float t01) {
  float t = ifadeSinir(t01);
  d.clearDisplay();
  if (t < 0.5f) {
    float dilim = 0.5f / 3.0f;
    int adim = (int)(t / dilim);
    if (adim > 2) adim = 2;
    const char *satir = "TAS..";
    if (adim == 1) satir = "KAGIT..";
    else if (adim == 2) satir = "MAKAS!";
    float yerel = (t - (float)adim * dilim) / dilim;
    if (yerel < 0.0f) yerel = 0.0f;
    if (yerel > 1.0f) yerel = 1.0f;
    int ty = 24 + (int)lroundf((1.0f - cizYumusat(yerel)) * 3.0f);
    ifadeMetinOrtala(d, satir, ty, 2);
  } else {
    float u = cizYumusat((t - 0.5f) / 0.22f);
    if (u > 1.0f) u = 1.0f;
    int dy = (int)lroundf((u - 1.0f) * 3.0f);     // ustten yerine oturur
    ifadeTkm(d, oyuncu, 38, 13 + dy);
    ifadeTkm(d, robot, 90, 13 + dy);
    d.setTextSize(2);
    d.setTextColor(SSD1306_WHITE);
    d.setCursor(38 - 18, 28);
    d.print("SEN");
    d.setCursor(90 - 18, 28);
    d.print("BEN");
    const char *son = "BERABERE";
    if (sonuc == 1) son = "KAZANDIN!";
    else if (sonuc == 2) son = "KAZANDIM!";
    ifadeMetinOrtala(d, son, 46, 2);
  }
  d.setTextSize(1);
  d.display();
}

// Acilis ~ t01 0..1 (cagiran ~2 sn yayar): ince cizgi, asimli acilis, bir kirpma, "Pitircik" belirir.
static void yuzAcilis(Adafruit_SSD1306 &d, float t01) {
  float t = ifadeSinir(t01);
  float ac = 1.0f;
  if (t < 0.40f) ac = ifadeAsim(t / 0.40f);
  if (t >= 0.52f && t < 0.74f) {
    float b = (t - 0.52f) / 0.22f;
    float kap = (b < 0.45f) ? cizYumusat(b / 0.45f)
                            : cizYumusat((1.0f - b) / 0.55f);
    ac *= (1.0f - kap);
  }
  int h = 2 + (int)lroundf(28.0f * ac);
  if (h < 2) h = 2;
  if (h > 36) h = 36;
  int pr = (h >= 12) ? 5 : 0;
  d.clearDisplay();
  ifadeGoz(d, CIZ_SOL_X, CIZ_GOZ_Y, 30, h, 0, 0, pr);
  ifadeGoz(d, CIZ_SAG_X, CIZ_GOZ_Y, 30, h, 0, 0, pr);
  if (t > 0.72f) {
    float g = cizYumusat((t - 0.72f) / 0.28f);
    if (g > 0.02f) {
      const char *ad = "Pitircik";
      int ty = 46;
      int boyut = 2;
      ifadeMetinOrtala(d, ad, ty, boyut);
      int nch = (int)strlen(ad);
      int tw = 6 * boyut * nch;
      int tx = (128 - tw) / 2;
      if (tx < 0) tx = 0;
      ifadeDither(d, tx, ty, tw, 8 * boyut, g);
    }
  }
  d.setTextSize(1);
  d.display();
}
