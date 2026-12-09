import type { RobotDurumu, YuzStili } from '@/src/types/robot';

export interface YuzModel {
  stil: YuzStili;
  gozYukseklik: number;
  gozGenislik: number;
  gozAci: number;
  gozY: number;
  gozXKayma: number;
  mutluYay: boolean;
  uzgunKapak: boolean;
  spiral: boolean;
  uyku: boolean;
  konusuyor: boolean;
}

export function yuzModeli(durum: RobotDurumu | undefined, cevrimici: boolean): YuzModel {
  const taban: YuzModel = {
    stil: 'idle',
    gozYukseklik: 72,
    gozGenislik: 52,
    gozAci: 16,
    gozY: 82,
    gozXKayma: 0,
    mutluYay: false,
    uzgunKapak: false,
    spiral: false,
    uyku: false,
    konusuyor: false,
  };
  if (!cevrimici) return { ...taban, stil: 'offline', gozYukseklik: 8, gozY: 114, gozAci: 4 };
  switch (durum) {
    case 'LISTENING':
      return { ...taban, stil: 'listening', gozYukseklik: 90, gozGenislik: 58, gozAci: 23, gozY: 72 };
    case 'THINKING':
      return { ...taban, stil: 'thinking', gozXKayma: 14, gozYukseklik: 62, gozY: 86 };
    case 'TALKING':
      return { ...taban, stil: 'talking', konusuyor: true };
    case 'HAPPY':
      return { ...taban, stil: 'happy', mutluYay: true };
    case 'SAD':
      return { ...taban, stil: 'sad', uzgunKapak: true, gozY: 94 };
    case 'SURPRISED':
      return { ...taban, stil: 'surprised', gozYukseklik: 88, gozGenislik: 58, gozAci: 25, gozY: 74 };
    case 'DIZZY':
      return { ...taban, stil: 'dizzy', spiral: true };
    case 'SLEEPY':
      return { ...taban, stil: 'sleepy', gozYukseklik: 8, gozY: 114, gozAci: 4, uyku: true };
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

/** Robot OLED'i 128x64. Telefon yüzü aynı oranı genişliğe sığdırır. */
export const YUZ_W = 300;
export const YUZ_H = 156;
const YUZ_OLCEK = YUZ_W / 128;

export function yuzPx(piksel: number): number {
  return Math.round(piksel * YUZ_OLCEK);
}

/** RoboEyes ölçüleri, ekran pikseli. Boşta 36x36, köşe 8, ara 10. */
export function oledYerlesim(model: YuzModel): {
  w: number;
  h: number;
  r: number;
  sol: number;
  sag: number;
  ust: number;
} {
  let w = 36;
  let h = 36;
  let r = 8;
  let gap = 10;
  let dy = 0;
  let dx = 0;
  switch (model.stil) {
    case 'listening':
      w = 42; h = 50; r = 16; gap = 8; dy = -8;
      break;
    case 'thinking':
      h = 30; dx = 8; dy = -4;
      break;
    case 'surprised':
      w = 42; h = 48; r = 14; gap = 8;
      break;
    case 'sad':
      h = 26; dy = 8;
      break;
    case 'sleepy':
    case 'offline':
      h = 8; r = 3; dy = 10;
      break;
    case 'dizzy':
      w = 34; h = 28;
      break;
    default:
      break;
  }
  const gw = yuzPx(w);
  const gh = yuzPx(h);
  const aralik = yuzPx(gap);
  const ekranUst = Math.round((YUZ_H - yuzPx(64)) / 2);
  const ust = ekranUst + yuzPx(32 + dy) - Math.round(gh / 2);
  const sol = Math.round((YUZ_W - (gw * 2 + aralik)) / 2) + yuzPx(dx);
  return { w: gw, h: gh, r: yuzPx(r), sol, sag: sol + gw + aralik, ust };
}
