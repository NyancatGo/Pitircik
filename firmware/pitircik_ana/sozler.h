// ===========================================================
// Pitircik - gunun sozu (gunun ilk dokunusunda ekranda ~4 sn)
// ASCII, en fazla 4 satir x 21 karakter, satirlar \n ile.
// ===========================================================
#pragma once

static const char *const GUNUN_SOZLERI[] = {
  "Bugun de\nharika olacak!",
  "Kucuk adimlar,\nbuyuk basarilar.",
  "Bir pomodoro ile\nbaslayalim mi?",
  "Su icmeyi\nunutma!",
  "Sen yaparsin,\nben buradayim!",
  "Merak et,\nsor, ogren!",
  "Hata yapmak\nogrenmenin\nparcasi.",
  "Bugunun hedefi:\nbir konu bitir!",
  "Mola da\ncalismanin\nparcasi.",
  "Gulumse,\nzor kisim\nbaslamakti!",
  "Odaklan,\nnefes al,\ndevam et.",
  "Her gun biraz\ndaha iyi!",
  "Dun bitti,\nbugun yeni\nbir sayfa.",
  "Yapilacaklarini\nbirlikte\nduzenleyelim mi?",
  "Kendine iyi\nbak bugun!",
  "Bilgi paylastikca\nbuyur.",
  "Zor sorular\nguclu beyinler\nyapar.",
  "Biraz ilerle,\nsonra kutla!",
  "Pitircik\nseninle gurur\nduyuyor!",
  "Bugun bir\nseyi bitir,\ngerisi kolay.",
};

#define GUNUN_SOZ_SAYISI ((int)(sizeof(GUNUN_SOZLERI) / sizeof(GUNUN_SOZLERI[0])))

// gunNo: yilin gunu (0..365) ya da herhangi bir gun sayaci
static inline const char *gununSozu(int gunNo) {
  if (gunNo < 0) gunNo = -gunNo;
  return GUNUN_SOZLERI[gunNo % GUNUN_SOZ_SAYISI];
}
