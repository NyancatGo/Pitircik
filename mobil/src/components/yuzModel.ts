import type { RobotDurumu, YuzStili } from '@/src/types/robot';

export interface YuzModel {
  stil: YuzStili;
  mutluYay: boolean;
  uzgunKapak: boolean;
  kalp: boolean;
  spiral: boolean;
  uyku: boolean;
  konusuyor: boolean;
}

export function yuzModeli(durum: RobotDurumu | undefined, cevrimici: boolean): YuzModel {
  const taban: YuzModel = {
    stil: 'idle',
    mutluYay: false,
    uzgunKapak: false,
    kalp: false,
    spiral: false,
    uyku: false,
    konusuyor: false,
  };
  if (!cevrimici) return { ...taban, stil: 'offline' };
  switch (durum) {
    case 'LISTENING':
      return { ...taban, stil: 'listening' };
    case 'THINKING':
      return { ...taban, stil: 'thinking' };
    case 'TALKING':
      return { ...taban, stil: 'talking', konusuyor: true };
    case 'HAPPY':
      return { ...taban, stil: 'happy', mutluYay: true };
    case 'SAD':
      return { ...taban, stil: 'sad', uzgunKapak: true };
    case 'SURPRISED':
      return { ...taban, stil: 'surprised' };
    case 'DIZZY':
      return { ...taban, stil: 'dizzy', spiral: true };
    case 'SLEEPY':
      return { ...taban, stil: 'sleepy', uyku: true };
    default:
      return taban;
  }
}

/** Boşta yüz. Firmware applyIdleMood ile aynı eşik: M>65 mutlu, M<35 veya E<35 yorgun. */
export function boslukYuzu(m?: number, e?: number): YuzModel | null {
  if (m != null && m > 65) return yuzModeli('HAPPY', true);
  if ((m != null && m < 35) || (e != null && e < 35)) return yuzModeli('SAD', true);
  return null;
}

/** Ekranda görünecek yüz. Kalp göz, firmware'deki kuralla aynı: son dakikada 3+ dokunuş ve mutluluk 60+. */
export function gorunenYuz(durum: RobotDurumu | undefined, cevrimici: boolean, m?: number, e?: number, s?: number): YuzModel {
  const temel = yuzModeli(durum, cevrimici);
  if (!cevrimici) return temel;
  if (durum === 'HAPPY' && (s ?? 0) >= 3 && (m ?? 0) >= 60) return { ...temel, stil: 'love', mutluYay: false, kalp: true };
  return durum === 'IDLE' ? boslukYuzu(m, e) ?? temel : temel;
}

/** Robot OLED'i 128x64. Telefon yüzü aynı oranı genişliğe sığdırır. */
export const YUZ_W = 300;
export const YUZ_H = 156;
const YUZ_OLCEK = YUZ_W / 128;
const EKRAN_UST = Math.round((YUZ_H - 64 * YUZ_OLCEK) / 2);

export function yuzPx(piksel: number): number {
  return Math.round(piksel * YUZ_OLCEK);
}

/** Ağzın merkezi. Firmware konuşma yüzünde de y = 47. */
export const AGIZ_Y = EKRAN_UST + yuzPx(48);

export interface Yerlesim {
  w: number;
  h: number;
  r: number;
  sol: number;
  sag: number;
  ust: number;
}

/** RoboEyes ölçüleri, ekran pikseli. Boşta 36x36, köşe 8, ara 10. Ağızlı yüzlerde gözler ağza değmez. */
export function oledYerlesim({ stil }: Pick<YuzModel, 'stil'>): Yerlesim {
  let w = 36;
  let h = 36;
  let r = 8;
  let gap = 10;
  let dy = 0;
  let dx = 0;
  switch (stil) {
    case 'listening':
      w = 40; h = 46; r = 15; gap = 10; dy = -1;
      break;
    case 'thinking':
      w = 34; h = 28; dx = -3; dy = -3;
      break;
    case 'talking':
      w = 30; h = 22; r = 7; gap = 24; dy = -15;
      break;
    case 'happy':
    case 'love':
      gap = 18; dy = -6;
      break;
    case 'surprised':
      w = 32; h = 36; r = 14; gap = 22; dy = -10;
      break;
    case 'sad':
      w = 34; h = 26; gap = 16; dy = -2;
      break;
    case 'dizzy':
      w = 34; h = 34; r = 17; gap = 20; dy = -8;
      break;
    case 'sleepy':
      w = 30; h = 30; r = 15; gap = 24; dy = -12;
      break;
    case 'offline':
      h = 7; r = 3; dy = 4;
      break;
    default:
      break;
  }
  const gw = yuzPx(w);
  const gh = yuzPx(h);
  const aralik = yuzPx(gap);
  const ust = EKRAN_UST + yuzPx(32 + dy) - Math.round(gh / 2);
  const sol = Math.round((YUZ_W - (gw * 2 + aralik)) / 2) + yuzPx(dx);
  return { w: gw, h: gh, r: yuzPx(r), sol, sag: sol + gw + aralik, ust };
}
