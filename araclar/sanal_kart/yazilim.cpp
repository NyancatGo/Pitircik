// Denenecek .ino, sanal kart basliklariyla ve degismeden derlenir. Yollar derleme satirindan gelir.
#include "kart.h"
#define time(p) sanalTime(p)
#define settimeofday(tv, tz) sanalSaatKur(tv)
#define gmtime_r(t, s) sanalGmtime(t, s)
#include INO_YOLU
#undef time
#undef settimeofday
#undef gmtime_r

#ifdef DURUM_YOLU
#include DURUM_YOLU                 // sanalYazilimDurumu(): denemelerin okuyacagi ic degiskenler
#else
std::string sanalYazilimDurumu() { return "\"durum\":\"\""; }
#endif
