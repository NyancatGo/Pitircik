// ===========================================================
// Pitircik - IMA/DVI ADPCM (4 bit) cozucu: ek sesler flash'ta 4 kat az yer kaplar
// Kodlayici: araclar/adpcm.py (ayni tablolar). Tek akis, tahmin=0 indeks=0 ile baslar,
// her bayt iki ornek: once dusuk dortlu.
// ===========================================================
#pragma once
#include <Arduino.h>

typedef struct {
  const uint8_t *data;     // ADPCM baytlari (PROGMEM/flash)
  uint32_t ornek;          // ornek sayisi (16 kHz)
} AdpcmSes;

static const int16_t ADPCM_ADIM[89] = {
  7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 19, 21, 23, 25, 28, 31, 34, 37, 41, 45, 50, 55, 60, 66,
  73, 80, 88, 97, 107, 118, 130, 143, 157, 173, 190, 209, 230, 253, 279, 307, 337, 371, 408, 449,
  494, 544, 598, 658, 724, 796, 876, 963, 1060, 1166, 1282, 1411, 1552, 1707, 1878, 2066, 2272,
  2499, 2749, 3024, 3327, 3660, 4026, 4428, 4871, 5358, 5894, 6484, 7132, 7845, 8630, 9493, 10442,
  11487, 12635, 13899, 15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767
};
static const int8_t ADPCM_INDEKS[16] = { -1, -1, -1, -1, 2, 4, 6, 8, -1, -1, -1, -1, 2, 4, 6, 8 };

typedef struct {
  int32_t tahmin;
  int16_t indeks;
  uint32_t konum;          // siradaki ornek
} AdpcmCozucu;

static inline void adpcmBaslat(AdpcmCozucu &c) {
  c.tahmin = 0;
  c.indeks = 0;
  c.konum = 0;
}

static inline int16_t adpcmDortlu(AdpcmCozucu &c, uint8_t n) {
  int32_t adim = ADPCM_ADIM[c.indeks];
  int32_t delta = adim >> 3;
  if (n & 4) delta += adim;
  if (n & 2) delta += adim >> 1;
  if (n & 1) delta += adim >> 2;
  c.tahmin += (n & 8) ? -delta : delta;
  if (c.tahmin > 32767) c.tahmin = 32767;
  if (c.tahmin < -32768) c.tahmin = -32768;
  c.indeks += ADPCM_INDEKS[n & 0x0F];
  if (c.indeks < 0) c.indeks = 0;
  if (c.indeks > 88) c.indeks = 88;
  return (int16_t)c.tahmin;
}

// Sesi sirayla coz: en fazla 'adet' ornegi 'cikis'a yazar, yazilan sayiyi doner (0 = bitti).
static inline size_t adpcmCoz(AdpcmCozucu &c, const AdpcmSes &s, int16_t *cikis, size_t adet) {
  size_t k = 0;
  while (k < adet && c.konum < s.ornek) {
    uint8_t b = s.data[c.konum >> 1];
    uint8_t n = (c.konum & 1) ? (uint8_t)(b >> 4) : (uint8_t)(b & 0x0F);
    cikis[k++] = adpcmDortlu(c, n);
    c.konum++;
  }
  return k;
}
