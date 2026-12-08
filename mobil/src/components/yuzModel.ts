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
  };
  if (!cevrimici) return { ...taban, stil: 'offline', gozYukseklik: 8, gozY: 114, gozAci: 4 };
  switch (durum) {
    case 'LISTENING':
      return { ...taban, stil: 'listening', gozYukseklik: 90, gozGenislik: 58, gozAci: 23, gozY: 72 };
    case 'THINKING':
      return { ...taban, stil: 'thinking', gozXKayma: 14, gozYukseklik: 62, gozY: 86 };
    case 'TALKING':
      return { ...taban, stil: 'talking' };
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
