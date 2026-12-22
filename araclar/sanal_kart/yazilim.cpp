// Gercek pitircik_ana.ino, sanal kart basliklariyla derlenir. INO_YOLU derleme satirindan gelir.
#include "kart.h"
#define time(p) sanalTime(p)
#define settimeofday(tv, tz) sanalSaatKur(tv)
#define gmtime_r(t, s) sanalGmtime(t, s)
#include INO_YOLU
#undef time
#undef settimeofday
#undef gmtime_r

// Denemelerin okuyacagi ic durum. Yalniz okur.
std::string sanalYazilimDurumu() {
  int sayac = 0;
  for (int i = 0; i < SAYAC_MAX; i++) sayac += gSayac[i].tur != 0;
  char b[900];
  snprintf(b, sizeof(b),
           "\"durum\":\"%s\",\"istek\":%u,\"ptt\":%d,\"zorla_cevrimdisi\":%d,\"kopru\":%d,\"openai\":%d,"
           "\"saat_kuruldu\":%d,\"gece\":%d,\"ses\":%d,\"sohbet\":%d,\"oto_dinle\":%d,\"tepki\":%d,"
           "\"m\":%.2f,\"e\":%.2f,\"s\":%.0f,\"h\":%.3f,\"i\":%.1f,\"kurallar\":%u,\"kuyruk\":%u,"
           "\"sayac\":%d,\"sayac_ekrani\":%d,\"alarm\":\"%s\",\"durus\":%d,\"bak\":[%d,%d],\"ilk_yanit_ms\":%u,"
           "\"onde\":%d,\"dokun\":%u,\"hareket\":%u,\"surum\":\"%s\"",
           stateName(gState), (unsigned)gActiveReqId, gPttHeld ? 1 : 0, gForceOffline ? 1 : 0, gBridgeOk ? 1 : 0,
           gBridgeOpenai ? 1 : 0, gSaatKuruldu ? 1 : 0, gGeceKis ? 1 : 0, gSes, gSohbetAcik ? 1 : 0,
           gOtoDinle ? 1 : 0, (int)gTepkiCal, gLastM, gLastE, gLastS, gLastH, gLastI, (unsigned)gFiredMask,
           qCmd ? (unsigned)uxQueueMessagesWaiting(qCmd) : 0u, sayac, (int)gSayacEkranModu, gAlarm.olay,
           (int)gHar.durus, (int)gHar.bakX, (int)gHar.bakY, (unsigned)gIlkYanitMs, gOnIndirAcik ? 1 : 0,
           (unsigned)gOyunDokun, (unsigned)gOyunHareket, YAZILIM_SURUMU);
  return b;
}
