// ===========================================================
// Pitircik - ozel yuz cizimleri: kalp goz, esneme, uyku (Zzz), nefes egzersizi
// YALNIZ UI gorevinden cagrilir. Her yuz* fonksiyonu ekrani temizler, cizer ve display() yapar.
// ===========================================================
#pragma once
#include <Arduino.h>
#include <Adafruit_SSD1306.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

// 128x64 ekranda goz merkezleri (RoboEyes ve konusma yuzuyle ayni hizada)
#define CIZ_SOL_X  37
#define CIZ_SAG_X  91
#define CIZ_GOZ_Y  24

static inline float cizYumusat(float t) {           // 0..1 -> 0..1, yumusak gecis
  if (t < 0.0f) t = 0.0f;
  if (t > 1.0f) t = 1.0f;
  return t * t * (3.0f - 2.0f * t);
}

// Sayacin kalan suresi buyuk rakamlarla, gecen kismi alttaki cubukla gosterilir.
static void yuzSayac(Adafruit_SSD1306 &d, const char *etiket, uint32_t kalan, uint32_t toplam) {
  char sure[16];
  unsigned uzun = kalan >= 3600u ? 2u : 3u;
  if (kalan >= 3600u) {
    snprintf(sure, sizeof(sure), "%lu:%02lu:%02lu", (unsigned long)(kalan / 3600u),
             (unsigned long)((kalan / 60u) % 60u), (unsigned long)(kalan % 60u));
  } else {
    snprintf(sure, sizeof(sure), "%02lu:%02lu", (unsigned long)(kalan / 60u),
             (unsigned long)(kalan % 60u));
  }

  d.clearDisplay();
  d.setTextColor(SSD1306_WHITE);
  d.setTextSize(1);
  d.setCursor((128 - 6 * (int)strlen(etiket)) / 2, 6);
  d.print(etiket);
  d.setTextSize(uzun);
  d.setCursor((128 - 6 * (int)uzun * (int)strlen(sure)) / 2, 21);
  d.print(sure);

  const int cubukGenisligi = 112;
  d.drawRect(8, 51, cubukGenisligi, 8, SSD1306_WHITE);
  if (kalan < toplam) {
    unsigned gosterilecek = (toplam - kalan) * (cubukGenisligi - 4u) / toplam;
    if (gosterilecek) d.fillRect(10, 53, gosterilecek, 4, SSD1306_WHITE);
  }
  d.setTextSize(1);
  d.display();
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
  // z Z Z: sabit uc konumda sirayla belirir (cizgi roman gibi), sonra kisa ara; harfler cakismaz
  static const int8_t zx[3] = { 100, 107, 114 };
  static const int8_t zy[3] = { 17, 9, 0 };
  static const uint8_t zb[3] = { 1, 1, 2 };     // kucuk z, Z, buyuk Z
  uint32_t faz = now % 3200u;                     // 0.8 sn'de bir harf, 0.8 sn ara
  int adet = (int)(faz / 800u) + 1;
  if (adet > 3) adet = 0;
  int sallan = (int)lroundf(sinf((float)(now % 1600u) / 1600.0f * 6.2832f));   // +-1 px yuzer
  for (int i = 0; i < adet; i++) {
    d.setTextSize(zb[i]);
    d.setCursor(zx[i], zy[i] + (i == 2 ? 0 : sallan));
    d.print(i == 0 ? 'z' : 'Z');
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

// Uykuya dalis (~1 sn): gozler yavasca kapanip uyku yayina doner (Zzz henuz yok).
static void yuzUykuGecis(Adafruit_SSD1306 &d, float t01) {
  float s = cizYumusat(t01);
  d.clearDisplay();
  if (s < 0.75f) {
    float u = cizYumusat(s / 0.75f);
    int h = 36 - (int)lroundf(32.0f * u);
    if (h < 4) h = 4;
    int r = (h / 2 < 8) ? (h / 2) : 8;
    int cy = CIZ_GOZ_Y + (int)lroundf(4.0f * u);
    d.fillRoundRect(CIZ_SOL_X - 18, cy - h / 2, 36, h, r, SSD1306_WHITE);
    d.fillRoundRect(CIZ_SAG_X - 18, cy - h / 2, 36, h, r, SSD1306_WHITE);
  } else {
    for (int k = 0; k < 2; k++) {
      d.drawCircleHelper(CIZ_SOL_X, CIZ_GOZ_Y + 2 + k, 10, 0x4 | 0x8, SSD1306_WHITE);
      d.drawCircleHelper(CIZ_SAG_X, CIZ_GOZ_Y + 2 + k, 10, 0x4 | 0x8, SSD1306_WHITE);
    }
    d.drawCircle(64, 48, 3, SSD1306_WHITE);
  }
  d.display();
}

// Soguk (< 18 C) titreme animasyonu (~2,8 sn, ses yok).
static void yuzTitreme(Adafruit_SSD1306 &d, float t01) {
  float t = t01 < 0.0f ? 0.0f : (t01 > 1.0f ? 1.0f : t01);
  float env = sinf(t * 3.14159f);
  int dx = (int)lroundf(3.0f * env * sinf(t * 34.0f * 6.2832f));
  int dy = (int)lroundf(1.0f * env * cosf(t * 28.0f * 6.2832f));
  d.clearDisplay();
  d.fillRoundRect(CIZ_SOL_X + 3 - 14 + dx, CIZ_GOZ_Y - 13, 28, 26, 7, SSD1306_WHITE);
  d.fillRoundRect(CIZ_SAG_X - 3 - 14 + dx, CIZ_GOZ_Y - 13, 28, 26, 7, SSD1306_WHITE);
  // Titreyen kucuk zikzak agiz
  for (int i = 0; i < 4; i++) {
    int x0 = 52 + i * 6 + dx;
    int y0 = 48 + dy + ((i & 1) ? -2 : 2);
    int x1 = 52 + (i + 1) * 6 + dx;
    int y1 = 48 + dy + (((i + 1) & 1) ? -2 : 2);
    d.drawLine(x0, y0, x1, y1, SSD1306_WHITE);
    d.drawLine(x0, y0 + 1, x1, y1 + 1, SSD1306_WHITE);
  }
  if (env > 0.35f) {
    d.drawFastHLine(10, 8, 5, SSD1306_WHITE);
    d.drawFastVLine(12, 6, 5, SSD1306_WHITE);
    d.drawFastHLine(112, 8, 5, SSD1306_WHITE);
    d.drawFastVLine(114, 6, 5, SSD1306_WHITE);
  }
  d.display();
}

// Sicak (> 30 C) eriyen goz animasyonu (~3,5 sn, ses yok).
static void yuzErime(Adafruit_SSD1306 &d, float t01) {
  float t = t01 < 0.0f ? 0.0f : (t01 > 1.0f ? 1.0f : t01);
  float erime = 0.0f;
  if (t < 0.22f) erime = cizYumusat(t / 0.22f) * 0.4f;
  else if (t < 0.80f) erime = 0.4f + 0.6f * sinf(((t - 0.22f) / 0.58f) * 3.14159f * 0.5f);
  else erime = 1.0f - cizYumusat((t - 0.80f) / 0.20f);

  int w = 34 + (int)lroundf(6.0f * erime);
  int h = 32 - (int)lroundf(14.0f * erime);
  if (h < 16) h = 16;
  int r = (h / 2 < 8) ? (h / 2) : 8;
  int gy = CIZ_GOZ_Y + (int)lroundf(6.0f * erime);

  d.clearDisplay();
  d.fillRoundRect(CIZ_SOL_X - w / 2, gy - h / 2, w, h, r, SSD1306_WHITE);
  d.fillRoundRect(CIZ_SAG_X - w / 2, gy - h / 2, w, h, r, SSD1306_WHITE);

  if (erime > 0.25f) {
    int damla = (int)lroundf(11.0f * ((erime - 0.25f) / 0.75f));
    int altY = gy + h / 2 - 2;
    d.fillTriangle(CIZ_SOL_X - 7, altY, CIZ_SOL_X - 1, altY, CIZ_SOL_X - 4, altY + damla, SSD1306_WHITE);
    d.fillCircle(CIZ_SOL_X - 4, altY + damla, 2, SSD1306_WHITE);
    d.fillTriangle(CIZ_SAG_X + 1, altY, CIZ_SAG_X + 7, altY, CIZ_SAG_X + 4, altY + damla, SSD1306_WHITE);
    d.fillCircle(CIZ_SAG_X + 4, altY + damla, 2, SSD1306_WHITE);
    // Alinda minik ter damlasi
    d.fillCircle(104, 8 + (damla / 3), 2, SSD1306_WHITE);
  }
  d.drawCircleHelper(64, 52, 7, 0x1 | 0x2, SSD1306_WHITE);   // bunalmis agiz
  d.display();
}
