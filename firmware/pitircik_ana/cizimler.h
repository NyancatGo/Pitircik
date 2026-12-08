// ===========================================================
// Pitircik - ozel yuz cizimleri: kalp goz, esneme, uyku (Zzz), nefes egzersizi
// YALNIZ UI gorevinden cagrilir. Her yuz* fonksiyonu ekrani temizler, cizer ve display() yapar.
// ===========================================================
#pragma once
#include <Arduino.h>
#include <Adafruit_SSD1306.h>
#include <math.h>

// 128x64 ekranda goz merkezleri (RoboEyes ve konusma yuzuyle ayni hizada)
#define CIZ_SOL_X  37
#define CIZ_SAG_X  91
#define CIZ_GOZ_Y  24

static inline float cizYumusat(float t) {           // 0..1 -> 0..1, yumusak gecis
  if (t < 0.0f) t = 0.0f;
  if (t > 1.0f) t = 1.0f;
  return t * t * (3.0f - 2.0f * t);
}

// Kalp: (cx, cy) merkez; s ~ yari genislik (genislik ~ 2s)
static void cizKalp(Adafruit_SSD1306 &d, int cx, int cy, int s) {
  if (s < 4) s = 4;
  int r = (s + 1) / 2;                 // ust iki daire
  int ust = cy - s / 3;                // dairelerin merkez hizasi
  int kenar = 2 * r - 1;               // dairelerin en dis noktasi
  d.fillCircle(cx - r + 1, ust, r, SSD1306_WHITE);
  d.fillCircle(cx + r - 1, ust, r, SSD1306_WHITE);
  d.fillTriangle(cx - kenar, ust, cx + kenar, ust, cx, cy + s, SSD1306_WHITE);
}

// Kalp gozler: ~3 Hz nabiz + kucuk gulumseme
static void yuzKalpGoz(Adafruit_SSD1306 &d, uint32_t now) {
  float faz = (float)(now % 333u) / 333.0f;
  int nabiz = (int)lroundf(2.0f * sinf(faz * 6.2832f));
  int s = 11 + nabiz;
  d.clearDisplay();
  cizKalp(d, CIZ_SOL_X, CIZ_GOZ_Y - 2, s);
  cizKalp(d, CIZ_SAG_X, CIZ_GOZ_Y - 2, s);
  d.drawCircleHelper(64, 43, 9, 0x4 | 0x8, SSD1306_WHITE);   // alt yarim daire = gulus
  d.drawCircleHelper(64, 44, 9, 0x4 | 0x8, SSD1306_WHITE);
  d.display();
}

// Esneme: t 0..1 (klip suresi boyunca). Gozler sikica kapali "> <", agiz acilip kapanan oval.
static void yuzEsneme(Adafruit_SSD1306 &d, float t) {
  if (t < 0.0f) t = 0.0f;
  if (t > 1.0f) t = 1.0f;
  float o;
  if (t < 0.15f) o = t / 0.15f;                  // acilir
  else if (t < 0.65f) o = 1.0f;                  // genis acik
  else o = 1.0f - (t - 0.65f) / 0.35f;           // kapanir
  o = cizYumusat(o);

  d.clearDisplay();
  for (int k = 0; k < 2; k++) {                  // kalin cizgi
    d.drawLine(CIZ_SOL_X - 9, CIZ_GOZ_Y - 6 + k, CIZ_SOL_X + 7, CIZ_GOZ_Y + k, SSD1306_WHITE);
    d.drawLine(CIZ_SOL_X + 7, CIZ_GOZ_Y + k, CIZ_SOL_X - 9, CIZ_GOZ_Y + 6 + k, SSD1306_WHITE);
    d.drawLine(CIZ_SAG_X + 9, CIZ_GOZ_Y - 6 + k, CIZ_SAG_X - 7, CIZ_GOZ_Y + k, SSD1306_WHITE);
    d.drawLine(CIZ_SAG_X - 7, CIZ_GOZ_Y + k, CIZ_SAG_X + 9, CIZ_GOZ_Y + 6 + k, SSD1306_WHITE);
  }
  int h = 4 + (int)lroundf(22.0f * o);
  int w = 16 + (int)lroundf(8.0f * o);
  int my = 47;
  if (my + h / 2 > 63) my = 63 - h / 2;
  int r = (w < h ? w : h) / 2;
  d.fillRoundRect(64 - w / 2, my - h / 2, w, h, r, SSD1306_WHITE);
  if (h > 10) {                                  // acik agiz: ici bos halka
    int iw = w - 6, ih = h - 6;
    d.fillRoundRect(64 - iw / 2, my - ih / 2, iw, ih, (iw < ih ? iw : ih) / 2, SSD1306_BLACK);
  }
  d.display();
}

// Uyku: kapali gozler (asagi kivrik yaylar) ~4 sn'de bir nefes alir; sag ustte yukselen z Z Z.
static void yuzUyku(Adafruit_SSD1306 &d, uint32_t now) {
  float nefes = sinf((float)(now % 4000u) / 4000.0f * 6.2832f);
  int dy = (int)lroundf(1.5f * nefes);
  d.clearDisplay();
  for (int k = 0; k < 2; k++) {
    d.drawCircleHelper(CIZ_SOL_X, CIZ_GOZ_Y + dy + k, 10, 0x4 | 0x8, SSD1306_WHITE);
    d.drawCircleHelper(CIZ_SAG_X, CIZ_GOZ_Y + dy + k, 10, 0x4 | 0x8, SSD1306_WHITE);
  }
  d.drawCircle(64, 47 + dy, 3, SSD1306_WHITE);   // kucuk "o" agiz
  d.setTextColor(SSD1306_WHITE);
  for (int i = 0; i < 3; i++) {                  // her harf 3 sn'lik dongu, 1 sn arayla
    uint32_t p = (now + (uint32_t)i * 1000u) % 3000u;
    float f = (float)p / 3000.0f;                // 0 = dogar, 1 = tepede
    if (f > 0.9f) continue;                      // tepede kaybolur
    int x = 104 + (int)(f * 10.0f);
    int y = 18 - (int)(f * 18.0f);
    d.setTextSize(f < 0.7f ? 1 : 2);
    d.setCursor(x, y);
    d.print(f < 0.45f ? 'z' : 'Z');
  }
  d.setTextSize(1);
  d.display();
}

// Nefes egzersizi: faz 0 = nefes al (gozler buyur), 1 = nefes ver (kuculur); t 0..1; tur 1..turSayisi
static void yuzNefes(Adafruit_SSD1306 &d, int faz, float t, int tur, int turSayisi) {
  float e = cizYumusat(t);
  float o = (faz == 0) ? e : 1.0f - e;
  int h = 6 + (int)lroundf(30.0f * o);
  int w = 26 + (int)lroundf(6.0f * o);
  int r = (w < h ? w : h) / 2;
  if (r > 10) r = 10;
  d.clearDisplay();
  d.fillRoundRect(CIZ_SOL_X - w / 2, CIZ_GOZ_Y - h / 2, w, h, r, SSD1306_WHITE);
  d.fillRoundRect(CIZ_SAG_X - w / 2, CIZ_GOZ_Y - h / 2, w, h, r, SSD1306_WHITE);
  const char *yazi = (faz == 0) ? "Nefes al" : "Nefes ver";
  d.setTextSize(1);
  d.setTextColor(SSD1306_WHITE);
  d.setCursor((128 - 6 * (int)strlen(yazi)) / 2, 54);
  d.print(yazi);
  d.setCursor(110, 54);
  d.print(tur);
  d.print('/');
  d.print(turSayisi);
  d.display();
}
