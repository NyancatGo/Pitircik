#pragma once
#include <math.h>
#include <stdint.h>

// Yalnizca DIZZY tepkisi. Durus, oyun ve bulanik mantik ham ivmeyi kullanir.
struct SallamaAlgilayici {
  bool hazir = false, kilitli = false;
  uint32_t son = 0, hareketSon = 0, bas = 0, yonBas = 0;
  float gx = 0, gy = 0, gz = 0;  // yavas degisen yercekimi tahmini
  float ux = 0, uy = 0, uz = 0;  // ilk guclu ivmenin birim yonu
  uint8_t yonler = 0, guclu = 0, sapma = 0;

  bool guncelle(float x, float y, float z, float dyn, uint32_t now, bool serbest) {
    const uint32_t dt = now - son;
    son = now;
    if (!hazir || dt > 125) {
      hazir = true;
      gx = x; gy = y; gz = z;
      yonler = 0;
      hareketSon = now;
      return false;
    }

    // OLED cizimi ornek araligini degistirebilir. Zaman sabiti 220 ms.
    const float k = dt / (220.0f + dt);
    gx += k * (x - gx); gy += k * (y - gy); gz += k * (z - gz);
    const float dx = x - gx, dy = y - gy, dz = z - gz;
    const float a2 = dx*dx + dy*dy + dz*dz;
    if (kilitli) {
      if (a2 > 0.22f * 0.22f) hareketSon = now;
      if (now - hareketSon >= 650) kilitli = false;
      return false;
    }
    if (!serbest) {
      yonler = 0;
      return false;
    }

    // Tek carpma, masaya koyma ve yavas tasima ayri olaylar olarak kalir.
    constexpr float esik = 0.65f;
    if (yonler && (now - yonBas > 310 || now - bas > 950)) yonler = 0;
    if (!yonler) {
      if (a2 < esik * esik) return false;
      const float boy = sqrtf(a2);
      ux = dx / boy; uy = dy / boy; uz = dz / boy;
      bas = yonBas = now;
      yonler = 1;
      guclu = sapma = 0;
    }
    const float izd = dx*ux + dy*uy + dz*uz;
    const float ayniYon = (yonler & 1) ? izd : -izd;
    if (ayniYon <= -esik) {
      if (now - yonBas < 60) {
        yonler = 0;  // hizli titresim veya darbe yankisi
        return false;
      }
      yonBas = now;
      ++yonler;
    }
    if (fabsf(izd) < 0.50f) return false;
    ++guclu;
    if (dyn >= 0.20f) ++sapma;  // saf egilmede |a| yaklasik 1 g kalir
    if (yonler < 4 || now - bas < 280 || guclu < 6 || sapma < 2) return false;

    // Tek uzun sallamada tek tepki. Yeniden saymak icin durulmayi bekle.
    kilitli = true;
    hareketSon = now;
    yonler = 0;
    return true;
  }
};
