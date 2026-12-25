// ===========================================================
// Pitircik - alkisla cagirma ve ani yuksek ses (irkilme) algilayici
// Saf DSP mantigi: netTask'in bos anlarinda 16 ms'lik mikrofon karelerini
// isler; donanim/kesme icermez, PC'de de test edilebilir.
// ===========================================================
#pragma once
#include <stdint.h>
#include <math.h>

#define ALKIS_ISINMA_MS        300u     // baslatma/devam sonrasi taban ogrenme
#define ALKIS_ARA_MIN_MS       150u     // iki alkis arasi en kisa sure
#define ALKIS_ARA_MAX_MS       800u     // iki alkis arasi en uzun sure
#define ALKIS_EN_UZUN_MS       120u     // tek darbenin sonum suresi (< 120 ms)
#define ALKIS_BEKLE_MS         5000u    // cift alkis tetiginden sonra bekleme

#define ALKIS_MUTLAK_TEPE_DB  -19.0f    // en dusuk alkis tepe seviyesi (klavye tikini eler)
#define ALKIS_TABAN_USTU_DB    11.0f    // taban tepe ustu en az fark
#define ALKIS_ONCESI_SICRAMA_DB 17.0f   // darbe oncesi ~80 ms ortalama RMS'ten sicrama
#define ALKIS_SIVRILIK_MIN     2.6f     // tepe / RMS orani (sivri darbe)
#define ALKIS_SONUM_DUSUS_DB   12.0f    // yankili odada kendi tepe RMS'inden dusus esigi
// Konusmadaki p, t, k de sivri patlar. Alkisi ayiran: enerjisi ilk 32 ms'de tepe yapar (hecede tepe arkadan
// gelen unludedir) ve oncesi, arasi, sonrasi sessizdir. Olcum: araclar/test_alkis.cpp ve son kontrol raporu.
#define ALKIS_TEPE_KARE_MAX    1u       // en yuksek RMS ilk iki karede olmali
#define ALKIS_ONCE_KARE        10u      // ilk darbeden onceki 160 ms...
#define ALKIS_ONCE_FARK_DB     4.0f     // ...darbenin en az bu kadar altinda
#define ALKIS_ARA_SES_MAX      2u       // iki darbe arasinda en fazla bu kadar sesli kare
#define ALKIS_SONRA_KARE       6u       // ikinci darbeden sonraki 96 ms'de...
#define ALKIS_SONRA_SES_MAX    2u       // ...en fazla bu kadar sesli kare

#define IRKILME_TEPE_DB       -3.0f     // ani cok yuksek ses tepe esigi
#define IRKILME_RMS_DB        -12.0f    // govdeli ses (kisa alkisi irkilme sanmaz)
#define IRKILME_SICRAMA_DB     24.0f    // onceki RMS'ten tepe sicramasi
#define IRKILME_RMS_SICRAMA_DB 20.0f    // onceki RMS'ten govdeli RMS sicramasi
#define IRKILME_KARE_MIN       4u       // en az 4 ardisik 16 ms kare (~64 ms)
#define IRKILME_BEKLE_MS       60000u   // en fazla 60 sn'de bir irkilme

enum AlkisOlay : uint8_t {
  ALKIS_YOK = 0,
  ALKIS_CIFT,
  ALKIS_IRKILME
};

struct AlkisDet {
  float px, py;
  bool ilkOrnek;
  uint32_t basMs;
  float tabanRmsDb;
  float tabanTepeDb;
  bool tabanHazir;
  float gecmisRms[6];
  uint8_t gecmisIdx;
  uint8_t gecmisSay;
  bool darbeAktif;
  uint32_t darbeBasMs;
  float darbeOncesiRms;
  float darbeMaxRms;
  uint8_t irkilmeKare;
  float irkilmeBasRms;
  uint32_t ilkDarbeMs;
  uint32_t alkisBekleBitis;
  uint32_t sonIrkilmeMs;
  float onceRms[ALKIS_ONCE_KARE];
  uint8_t onceIdx;
  float darbeOnceTepe;              // darbe baslarken son 160 ms'nin en yuksek RMS'i
  uint8_t darbeKare, darbeTepeKare; // darbenin kacinci karesindeyiz, en yuksek RMS hangisindeydi
  float sonDarbeRms;                // biten darbenin en yuksek RMS'i
  uint8_t araSes;                   // ilk darbeden beri sesli kare
  uint8_t onayKalan, onaySes;       // ikinci darbe bitti: kalan onay karesi (0 = yok) ve sesli kare
};

static inline void alkisGecmisEkle(AlkisDet &d, float rmsDb) {
  d.onceRms[d.onceIdx] = rmsDb;
  d.onceIdx = (uint8_t)((d.onceIdx + 1u) % ALKIS_ONCE_KARE);
  d.gecmisRms[d.gecmisIdx] = rmsDb;
  d.gecmisIdx = (uint8_t)((d.gecmisIdx + 1u) % 6u);
  if (d.gecmisSay < 6u) d.gecmisSay++;
}

static inline float alkisOncekiRms(const AlkisDet &d) {
  if (d.gecmisSay == 0) return d.tabanRmsDb;
  float top = 0.0f;
  for (uint8_t i = 0; i < d.gecmisSay; i++) top += d.gecmisRms[i];
  return top / (float)d.gecmisSay;
}

static inline float alkisOnceTepe(const AlkisDet &d) {
  float t = d.onceRms[0];
  for (uint8_t i = 1; i < ALKIS_ONCE_KARE; i++) if (d.onceRms[i] > t) t = d.onceRms[i];
  return t;
}

static inline float alkisSinirDb(float v, float alt, float ust) {
  if (v < alt) return alt;
  if (v > ust) return ust;
  return v;
}

// Acilista bir kez: bekleme sureleri dahil tum durumu sifirlar.
static inline void alkisTamSifirla(AlkisDet &d, uint32_t now) {
  d.px = 0.0f;
  d.py = 0.0f;
  d.ilkOrnek = true;
  d.basMs = now;
  d.tabanRmsDb = -48.0f;
  d.tabanTepeDb = -33.0f;
  d.tabanHazir = false;
  for (uint8_t i = 0; i < 6u; i++) d.gecmisRms[i] = -48.0f;
  d.gecmisIdx = 0;
  d.gecmisSay = 0;
  d.darbeAktif = false;
  d.darbeBasMs = 0;
  d.darbeOncesiRms = -48.0f;
  d.darbeMaxRms = -48.0f;
  d.irkilmeKare = 0;
  d.irkilmeBasRms = -48.0f;
  d.ilkDarbeMs = 0;
  for (uint8_t i = 0; i < ALKIS_ONCE_KARE; i++) d.onceRms[i] = -48.0f;
  d.onceIdx = 0;
  d.darbeOnceTepe = -48.0f;
  d.darbeKare = d.darbeTepeKare = 0;
  d.sonDarbeRms = -48.0f;
  d.araSes = 0;
  d.onayKalan = d.onaySes = 0;
  d.alkisBekleBitis = 0;
  d.sonIrkilmeMs = 0;
}

// Dinlemeye yeniden baslarken: sonIrkilmeMs ve alkisBekleBitis korunur.
static inline void alkisDevamBaslat(AlkisDet &d, uint32_t now) {
  d.px = 0.0f;
  d.py = 0.0f;
  d.ilkOrnek = true;
  d.basMs = now;
  d.tabanRmsDb = -48.0f;
  d.tabanTepeDb = -33.0f;
  d.tabanHazir = false;
  for (uint8_t i = 0; i < 6u; i++) d.gecmisRms[i] = -48.0f;
  d.gecmisIdx = 0;
  d.gecmisSay = 0;
  d.darbeAktif = false;
  d.darbeBasMs = 0;
  d.darbeOncesiRms = -48.0f;
  d.darbeMaxRms = -48.0f;
  d.irkilmeKare = 0;
  d.irkilmeBasRms = -48.0f;
  d.ilkDarbeMs = 0;
  for (uint8_t i = 0; i < ALKIS_ONCE_KARE; i++) d.onceRms[i] = -48.0f;
  d.onceIdx = 0;
  d.darbeOnceTepe = -48.0f;
  d.darbeKare = d.darbeTepeKare = 0;
  d.sonDarbeRms = -48.0f;
  d.araSes = 0;
  d.onayKalan = d.onaySes = 0;
}

static inline bool alkisIkinciBekliyor(const AlkisDet &d, uint32_t now) {
  return d.ilkDarbeMs != 0u && (uint32_t)(now - d.ilkDarbeMs) <= ALKIS_ARA_MAX_MS;
}

static inline void alkisTabanGuncelle(AlkisDet &d, float tepeDb, float rmsDb) {
  if (!d.tabanHazir) {
    d.tabanRmsDb = alkisSinirDb(rmsDb, -65.0f, -18.0f);
    d.tabanTepeDb = alkisSinirDb(tepeDb, -65.0f, -18.0f);
    d.tabanHazir = true;
    return;
  }
  float hiz = (rmsDb <= d.tabanRmsDb + 4.0f) ? 0.04f : 0.015f;
  d.tabanRmsDb = alkisSinirDb(d.tabanRmsDb + (rmsDb - d.tabanRmsDb) * hiz, -65.0f, -18.0f);
  d.tabanTepeDb = alkisSinirDb(d.tabanTepeDb + (tepeDb - d.tabanTepeDb) * hiz, -65.0f, -18.0f);
}

// Her ~16 ms mikrofon karesi icin cagir.
static inline AlkisOlay alkisGuncelle(AlkisDet &d, float tepeDb, float rmsDb, float sivri,
                                      uint32_t now, bool irkilmeIzin) {
  float oncekiRms = alkisOncekiRms(d);

  if ((uint32_t)(now - d.basMs) < ALKIS_ISINMA_MS) {
    alkisTabanGuncelle(d, tepeDb, rmsDb);
    alkisGecmisEkle(d, rmsDb);
    return ALKIS_YOK;
  }

  if (d.alkisBekleBitis != 0u) {
    if ((int32_t)(now - d.alkisBekleBitis) < 0) {
      alkisTabanGuncelle(d, tepeDb, rmsDb);
      alkisGecmisEkle(d, rmsDb);
      return ALKIS_YOK;
    }
    d.alkisBekleBitis = 0u;            // kalirsa 24,8 gun sonra isaret tasar, algilama susar
  }

  if (d.ilkDarbeMs != 0u && (uint32_t)(now - d.ilkDarbeMs) > ALKIS_ARA_MAX_MS) {
    d.ilkDarbeMs = 0u;
  }

  // Irkilme: IDLE'da ani, cok yuksek ve govdeli (~64 ms) ses (60 sn'de en fazla bir kez)
  bool irkilmeHazir = irkilmeIzin && (d.sonIrkilmeMs == 0u || (uint32_t)(now - d.sonIrkilmeMs) >= IRKILME_BEKLE_MS);
  if (irkilmeHazir) {
    float basRms = (d.irkilmeKare == 0u) ? oncekiRms : d.irkilmeBasRms;
    bool devSes = (tepeDb >= IRKILME_TEPE_DB && rmsDb >= IRKILME_RMS_DB
                   && (tepeDb - basRms) >= IRKILME_SICRAMA_DB
                   && (rmsDb - basRms) >= IRKILME_RMS_SICRAMA_DB);
    if (devSes) {
      if (d.irkilmeKare == 0u) d.irkilmeBasRms = oncekiRms;
      if (d.irkilmeKare < 255u) d.irkilmeKare++;
    } else {
      d.irkilmeKare = 0u;
    }
    if (d.irkilmeKare >= IRKILME_KARE_MIN) {
      d.sonIrkilmeMs = now;
      d.ilkDarbeMs = 0u;
      d.darbeAktif = false;
      d.irkilmeKare = 0u;
      d.alkisBekleBitis = now + 2000u;
      alkisGecmisEkle(d, rmsDb);
      return ALKIS_IRKILME;
    }
  } else {
    d.irkilmeKare = 0u;
  }

  // Alkis darbe izleme
  float sessizUst = d.sonDarbeRms - ALKIS_SONUM_DUSUS_DB;
  if (sessizUst < d.tabanRmsDb + 10.0f) sessizUst = d.tabanRmsDb + 10.0f;
  const bool sesli = rmsDb > sessizUst;
  if (d.onayKalan != 0u) {                    // ikinci darbe bitti: arkasi da sessizse cift alkistir
    if (sesli && ++d.onaySes > ALKIS_SONRA_SES_MAX) {
      d.onayKalan = 0u;                       // konusma suruyor
      d.ilkDarbeMs = 0u;
    } else if (--d.onayKalan == 0u) {
      d.ilkDarbeMs = 0u;
      d.alkisBekleBitis = now + ALKIS_BEKLE_MS;
      alkisGecmisEkle(d, rmsDb);
      return ALKIS_CIFT;
    }
  }
  if (!d.darbeAktif) {
    bool saldiri = (tepeDb >= ALKIS_MUTLAK_TEPE_DB)
                   && (tepeDb >= d.tabanTepeDb + ALKIS_TABAN_USTU_DB)
                   && (tepeDb >= oncekiRms + ALKIS_ONCESI_SICRAMA_DB)
                   && (sivri >= ALKIS_SIVRILIK_MIN);
    if (saldiri) {
      d.darbeAktif = true;
      d.darbeBasMs = now;
      d.darbeOncesiRms = oncekiRms;
      d.darbeOnceTepe = alkisOnceTepe(d);
      d.darbeMaxRms = rmsDb;
      d.darbeKare = d.darbeTepeKare = 0u;
    } else if (d.ilkDarbeMs != 0u && d.onayKalan == 0u && sesli && ++d.araSes > ALKIS_ARA_SES_MAX) {
      d.ilkDarbeMs = 0u;                      // arada ses var: konusma ya da muzik
    }
  } else {
    uint32_t sure = now - d.darbeBasMs;
    d.darbeKare++;
    if (rmsDb > d.darbeMaxRms) { d.darbeMaxRms = rmsDb; d.darbeTepeKare = d.darbeKare; }
    bool sondu = (rmsDb <= d.darbeMaxRms - ALKIS_SONUM_DUSUS_DB)
                 || (rmsDb < d.darbeOncesiRms + 9.0f)
                 || (rmsDb < d.tabanRmsDb + 10.0f);
    if (sure > ALKIS_EN_UZUN_MS) {
      d.darbeAktif = false;                   // cok uzun: konusma / muzik
    } else if (sondu) {
      d.darbeAktif = false;
      d.sonDarbeRms = d.darbeMaxRms;
      const uint32_t ara = d.darbeBasMs - d.ilkDarbeMs;
      if (d.darbeTepeKare > ALKIS_TEPE_KARE_MAX) {
        d.ilkDarbeMs = 0u;                    // sonradan yukseldi: hece
      } else if (d.ilkDarbeMs == 0u || ara > ALKIS_ARA_MAX_MS) {
        const bool oncesiSessiz = d.darbeOnceTepe <= d.darbeMaxRms - ALKIS_ONCE_FARK_DB;
        d.ilkDarbeMs = !oncesiSessiz ? 0u : (d.darbeBasMs != 0u) ? d.darbeBasMs : 1u;
        d.araSes = 0u;
      } else if (ara >= ALKIS_ARA_MIN_MS) {
        d.onayKalan = ALKIS_SONRA_KARE;
        d.onaySes = 0u;
      }
    }
  }

  if (!d.darbeAktif) {
    alkisTabanGuncelle(d, tepeDb, rmsDb);
  }
  alkisGecmisEkle(d, rmsDb);
  return ALKIS_YOK;
}
