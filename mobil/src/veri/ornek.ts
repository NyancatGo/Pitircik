import type { DurumCevabi, Robot, RobotDurumu } from '@/src/types/robot';
import { ROBOT_DURUMLARI } from '@/src/types/robot';

export const ORNEK_DURUM: DurumCevabi = {
  robot: {
    cevrimici: true,
    son_gorulme_sn: 0.4,
    durum: 'IDLE',
    m: 72,
    e: 84,
    sicaklik: 26.7,
    ses: 85,
    sohbet: true,
    hmm: true,
    yazi: false,
    hareket: true,
    uyku_sn: 60,
    cevrimdisi: false,
    sayaclar: [
      { tur: 'pomodoro', evre: 'calisma', kalan_sn: 754, tur_no: 2, tur_sayisi: 4 },
      { tur: 'zamanlayici', kalan_sn: 96 },
    ],
    surum: '2.0',
  },
  kopru: { surum: '1.0.0', openai: true, gunluk_istek: 7, gunluk_sinir: 300 },
  sohbet_surum: 3,
};

export function ornekDurum(adim: number): DurumCevabi {
  const durum: RobotDurumu = ROBOT_DURUMLARI[adim % ROBOT_DURUMLARI.length];
  const robot: Robot = {
    ...ORNEK_DURUM.robot,
    durum,
    m: Math.round(60 + Math.sin(adim / 2) * 22),
    e: Math.round(78 + Math.cos(adim / 3) * 16),
  };
  return { ...ORNEK_DURUM, robot };
}

export function sayacKalanSaniye(kalanSn: number, gecenMs: number): number {
  return Math.max(0, Math.ceil(kalanSn - gecenMs / 1000));
}

export function sayacYazisi(kalanSn: number): string {
  const dakika = Math.floor(kalanSn / 60);
  const saniye = kalanSn % 60;
  return `${String(dakika).padStart(2, '0')}:${String(saniye).padStart(2, '0')}`;
}
