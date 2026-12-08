// ===========================================================
// Pitircik - ivme olcer ile durus algilama: egik bakis, yan yatma, ters cevirme
// Acilista robot dik dururken yercekimi yonu kalibre edilir; sensor nasil takilmis olursa olsun calisir.
// Not: RoboEyes N/E/S/W/ON/OFF/DEFAULT makrolarini tanimlar; burada o adlar KULLANILMAZ.
// ===========================================================
#pragma once
#include <math.h>
#include <stdint.h>

// Egik bakis ekranda ters yone giderse bu sabitleri degistir.
#ifndef HAREKET_EKSEN_TAKAS
#define HAREKET_EKSEN_TAKAS 0     // 1: yatay ve dikey eksenleri yer degistir
#endif
#ifndef HAREKET_X_ISARET
#define HAREKET_X_ISARET    1     // -1: sag/sol ters
#endif
#ifndef HAREKET_Y_ISARET
#define HAREKET_Y_ISARET    1     // -1: yukari/asagi ters
#endif

// Esikler (g birimi / cos aci)
#define HAREKET_DIK_COS      0.85f   // dik sayilir (~32 dereceden az egim)
#define HAREKET_YAN_COS      0.50f   // altinda yan yatmis (~60 dereceden fazla)
#define HAREKET_TERS_COS    -0.70f   // altinda ters
#define HAREKET_YAN_MS       1500u
#define HAREKET_TERS_MS       400u
#define HAREKET_DIK_MS       1000u
#define HAREKET_BAKIS_ACIK   0.20f   // egik bakis baslar (~12 derece)
#define HAREKET_BAKIS_KAPA   0.10f   // egik bakis biter (histerezis)
#define HAREKET_SARSINTI     0.35f   // |ivme|-1 bundan buyukse durus sayaci ilerlemez (sallaniyor)
#define HAREKET_KALIBRE_ORNEK  60

// RoboEyes konum kodlari (N=1 ... NW=8, DEFAULT=0) - makro adlari kullanmadan
#define HB_MERKEZ 0
#define HB_K      1
#define HB_KD     2
#define HB_D      3
#define HB_GD     4
#define HB_G      5
#define HB_GB     6
#define HB_B      7
#define HB_KB     8

enum HareketOlay : uint8_t { HO_YOK = 0, HO_YAN_YATTI, HO_TERS_DONDU, HO_DOGRULDU };
enum HareketDurus : uint8_t { HD_DIK = 0, HD_YAN, HD_TERS };

struct Hareket {
  bool kalibre;
  float gx, gy, gz;          // dik durustaki yercekimi (birim vektor)
  float ux, uy, uz;          // ekran yatay ekseni (g'ye dik)
  float vx, vy, vz;          // ekran dikey ekseni (g x u)
  float sx, sy, sz;          // kalibrasyon toplami
  int kn;
  bool filtreHazir;
  float fx, fy, fz;          // suzulmus ivme
  uint8_t durus;             // HareketDurus
  uint8_t aday;
  uint32_t adayBas;
  int8_t bakX, bakY;         // -1, 0, 1
};

static inline void hareketBaslat(Hareket &h) {
  h.kalibre = false;
  h.gx = 0.0f; h.gy = 0.0f; h.gz = 1.0f;
  h.ux = 1.0f; h.uy = 0.0f; h.uz = 0.0f;
  h.vx = 0.0f; h.vy = 1.0f; h.vz = 0.0f;
  h.sx = h.sy = h.sz = 0.0f;
  h.kn = 0;
  h.filtreHazir = false;
  h.fx = h.fy = 0.0f; h.fz = 1.0f;
  h.durus = HD_DIK;
  h.aday = HD_DIK;
  h.adayBas = 0;
  h.bakX = h.bakY = 0;
}

// Yeniden kalibrasyon iste (robot dik dururken cagir)
static inline void hareketKalibreEt(Hareket &h) {
  hareketBaslat(h);
}

static inline void hareketEksenKur(Hareket &h) {
  // g'ye en az hizali sensor eksenini sec, g'ye dik hale getir -> u; v = g x u
  float ax = fabsf(h.gx), ay = fabsf(h.gy), az = fabsf(h.gz);
  float ex = 0.0f, ey = 0.0f, ez = 0.0f;
  if (ax <= ay && ax <= az) ex = 1.0f;
  else if (ay <= ax && ay <= az) ey = 1.0f;
  else ez = 1.0f;
  float d = ex * h.gx + ey * h.gy + ez * h.gz;
  float ux = ex - d * h.gx, uy = ey - d * h.gy, uz = ez - d * h.gz;
  float n = sqrtf(ux * ux + uy * uy + uz * uz);
  if (n < 1e-4f) n = 1.0f;
  h.ux = ux / n; h.uy = uy / n; h.uz = uz / n;
  h.vx = h.gy * h.uz - h.gz * h.uy;
  h.vy = h.gz * h.ux - h.gx * h.uz;
  h.vz = h.gx * h.uy - h.gy * h.ux;
}

// Her ivme okumasinda cagir (g birimi). Durus degistigi anda bir kez olay dondurur.
static HareketOlay hareketGuncelle(Hareket &h, float ax, float ay, float az, uint32_t now) {
  float mag = sqrtf(ax * ax + ay * ay + az * az);
  bool sarsinti = fabsf(mag - 1.0f) > HAREKET_SARSINTI;

  // 1) Kalibrasyon: sakin ornekleri ortala
  if (!h.kalibre) {
    if (!sarsinti && mag > 0.5f) {
      h.sx += ax; h.sy += ay; h.sz += az;
      h.kn++;
      if (h.kn >= HAREKET_KALIBRE_ORNEK) {
        float n = sqrtf(h.sx * h.sx + h.sy * h.sy + h.sz * h.sz);
        if (n > 1e-3f) {
          h.gx = h.sx / n; h.gy = h.sy / n; h.gz = h.sz / n;
          hareketEksenKur(h);
          h.kalibre = true;
          h.fx = ax; h.fy = ay; h.fz = az;
          h.filtreHazir = true;
        } else {
          h.sx = h.sy = h.sz = 0.0f;
          h.kn = 0;
        }
      }
    } else {
      h.sx = h.sy = h.sz = 0.0f;                  // hareket varsa bastan topla
      h.kn = 0;
    }
    return HO_YOK;
  }

  // 2) Alcak geciren suzgec
  if (!h.filtreHazir) { h.fx = ax; h.fy = ay; h.fz = az; h.filtreHazir = true; }
  const float k = 0.15f;
  h.fx += (ax - h.fx) * k;
  h.fy += (ay - h.fy) * k;
  h.fz += (az - h.fz) * k;
  float fn = sqrtf(h.fx * h.fx + h.fy * h.fy + h.fz * h.fz);
  if (fn < 0.3f) return HO_YOK;                   // serbest dusus vb.: karar verme
  float cosA = (h.fx * h.gx + h.fy * h.gy + h.fz * h.gz) / fn;

  // 3) Durus adayi (histerezis bandinda mevcut durus korunur)
  uint8_t yeni = h.durus;
  if (cosA > HAREKET_DIK_COS) yeni = HD_DIK;
  else if (cosA < HAREKET_TERS_COS) yeni = HD_TERS;
  else if (cosA < HAREKET_YAN_COS) yeni = HD_YAN;

  HareketOlay olay = HO_YOK;
  if (yeni == h.durus || sarsinti) {
    h.aday = h.durus;
    h.adayBas = now;
  } else {
    if (yeni != h.aday) { h.aday = yeni; h.adayBas = now; }
    uint32_t gerek = (yeni == HD_YAN) ? HAREKET_YAN_MS : (yeni == HD_TERS) ? HAREKET_TERS_MS : HAREKET_DIK_MS;
    if ((now - h.adayBas) >= gerek) {
      h.durus = yeni;
      olay = (yeni == HD_YAN) ? HO_YAN_YATTI : (yeni == HD_TERS) ? HO_TERS_DONDU : HO_DOGRULDU;
    }
  }

  // 4) Egik bakis (yalniz dik durusta)
  if (h.durus == HD_DIK) {
    float px = (h.fx * h.ux + h.fy * h.uy + h.fz * h.uz) / fn;
    float py = (h.fx * h.vx + h.fy * h.vy + h.fz * h.vz) / fn;
#if HAREKET_EKSEN_TAKAS
    float t = px; px = py; py = t;
#endif
    px *= (float)HAREKET_X_ISARET;
    py *= (float)HAREKET_Y_ISARET;
    if (px > HAREKET_BAKIS_ACIK) h.bakX = 1;
    else if (px < -HAREKET_BAKIS_ACIK) h.bakX = -1;
    else if (fabsf(px) < HAREKET_BAKIS_KAPA) h.bakX = 0;
    if (py > HAREKET_BAKIS_ACIK) h.bakY = 1;
    else if (py < -HAREKET_BAKIS_ACIK) h.bakY = -1;
    else if (fabsf(py) < HAREKET_BAKIS_KAPA) h.bakY = 0;
  } else {
    h.bakX = h.bakY = 0;
  }
  return olay;
}

static inline bool hareketEgik(const Hareket &h) {
  return h.kalibre && h.durus == HD_DIK && (h.bakX != 0 || h.bakY != 0);
}

// RoboEyes setPosition() icin konum kodu (bakY +1 = asagi)
static inline uint8_t hareketBakis(const Hareket &h) {
  if (!hareketEgik(h)) return HB_MERKEZ;
  if (h.bakY < 0) return h.bakX < 0 ? HB_KB : (h.bakX > 0 ? HB_KD : HB_K);
  if (h.bakY > 0) return h.bakX < 0 ? HB_GB : (h.bakX > 0 ? HB_GD : HB_G);
  return h.bakX < 0 ? HB_B : HB_D;
}
