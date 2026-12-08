// ===========================================================
// Pitircik - konusma algilayici (VAD) — sohbet modu icin
// Robot bir soruyla cevabini bitirince butonsuz dinler: konusma baslarsa kaydeder,
// sustugunda biter; hic konusma gelmezse vazgecer. Saf mantik: mikrofon parcasinin
// seviyesini (dBFS, eski /mik olcegi) alir, karar dondurur. Kesme/dongu icermez.
// ===========================================================
#pragma once
#include <stdint.h>

#define VAD_TABAN_MS       250u     // ilk 250 ms: ortam gurultusu tabani olculur
#define VAD_ACIK_DB        14.0f    // konusma: tabanin bu kadar ustu...
#define VAD_MUTLAK_DB      -44.0f   // ...ve bu seviyenin ustu
#define VAD_KAPA_DB        6.0f     // sessizlik: tabanin bu kadar ustunun alti
#define VAD_BASLA_MS       150u     // bu kadar surekli ses = konusma basladi (tik/tak sayilmaz)
#define VAD_EN_AZ_SES_MS   350u     // toplam sesli sure bundan azsa konusma sayilmaz
#define VAD_SUS_MS         900u     // konusmadan sonra bu kadar sessizlik = bitti
#define VAD_BEKLE_MS       4500u    // bu surede konusma baslamazsa vazgec
#define VAD_EN_UZUN_MS     6000u    // konusma basindan en uzun sure (6 sn siniri ile ayni)

enum VadKarar : uint8_t {
  VAD_BEKLIYOR = 0,   // henuz konusma yok (dinlemeye devam)
  VAD_KONUSUYOR,      // konusma suruyor (kayda devam)
  VAD_BITTI,          // konusma bitti: kaydi gonder
  VAD_VAZGEC          // hic konusma gelmedi: kaydi at, bosa don
};

struct Vad {
  uint32_t basMs;      // dinleme basladi
  float taban;         // gurultu tabani (dBFS)
  bool tabanHazir;
  bool konustu;        // konusma basladi mi
  uint32_t sesBas;     // surekli sesin basladigi an (0 = yok)
  uint32_t sonSes;     // son konusma parcasi
  uint32_t konusBas;   // konusmanin basladigi an
  uint32_t onceki;     // onceki parcanin ani
  uint32_t sesliMs;    // konusma basindan beri sesli parcalarin toplami
};

static inline void vadBaslat(Vad &v, uint32_t now) {
  v.basMs = now;
  v.taban = 0.0f;
  v.tabanHazir = false;
  v.konustu = false;
  v.sesBas = 0;
  v.sonSes = now;
  v.konusBas = now;
  v.onceki = now;
  v.sesliMs = 0;
}

// Her mikrofon parcasinda cagir (seviyeDb: parcanin RMS'i dBFS, ornegin -60..0)
static inline VadKarar vadGuncelle(Vad &v, float seviyeDb, uint32_t now) {
  uint32_t gecen = now - v.basMs;
  if (!v.tabanHazir) {
    // ilk parcalar: en sessiz parcayi taban kabul et (hoparlor yankisi sondu sayilir)
    if (v.taban == 0.0f || seviyeDb < v.taban) v.taban = seviyeDb;
    if (gecen >= VAD_TABAN_MS) {
      if (v.taban < -75.0f) v.taban = -75.0f;
      if (v.taban > -30.0f) v.taban = -30.0f;   // gurultulu ortam: esik yine makul kalsin
      v.tabanHazir = true;
    }
    return VAD_BEKLIYOR;
  }
  uint32_t dt = now - v.onceki;
  v.onceki = now;
  if (dt > 100u) dt = 100u;
  float acik = v.taban + VAD_ACIK_DB;
  if (acik < VAD_MUTLAK_DB) acik = VAD_MUTLAK_DB;
  float kapa = v.taban + VAD_KAPA_DB;
  bool ses = seviyeDb >= acik;
  bool sessiz = seviyeDb < kapa;

  if (!v.konustu) {
    if (ses) {
      if (v.sesBas == 0) v.sesBas = now;
      if (now - v.sesBas >= VAD_BASLA_MS) {
        v.konustu = true;
        v.sonSes = now;
        v.konusBas = now;
        v.sesliMs = now - v.sesBas;
        return VAD_KONUSUYOR;
      }
    } else {
      v.sesBas = 0;
    }
    return (gecen >= VAD_BEKLE_MS) ? VAD_VAZGEC : VAD_BEKLIYOR;
  }
  if (!sessiz) v.sonSes = now;
  if (ses) v.sesliMs += dt;
  if (now - v.konusBas >= VAD_EN_UZUN_MS) return VAD_BITTI;
  if (now - v.sonSes >= VAD_SUS_MS) {
    // Kisa bir tik, kapi sesi vb.: konusma sayilma, beklemeye don (sure dolduysa vazgec)
    if (v.sesliMs < VAD_EN_AZ_SES_MS) {
      v.konustu = false;
      v.sesBas = 0;
      v.sesliMs = 0;
      return (gecen >= VAD_BEKLE_MS) ? VAD_VAZGEC : VAD_BEKLIYOR;
    }
    return VAD_BITTI;
  }
  return VAD_KONUSUYOR;
}
