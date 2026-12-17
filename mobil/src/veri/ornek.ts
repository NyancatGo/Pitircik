import { bulanikHesap } from '@/src/bulanik/motor';
import type { DurumCevabi, Istatistik, Robot, RobotDurumu, SohbetCevabi, YapilacakMadde } from '@/src/types/robot';
import { ROBOT_DURUMLARI } from '@/src/types/robot';

export const ORNEK_DURUM: DurumCevabi = {
  robot: {
    cevrimici: true,
    son_gorulme_sn: 0.4,
    durum: 'IDLE',
    m: Math.round(bulanikHesap(6, 0.2, 12).m),
    e: Math.round(bulanikHesap(6, 0.2, 12).e),
    sicaklik: 26.7,
    ses: 85,
    sohbet: true,
    hmm: true,
    yazi: false,
    hareket: true,
    alkis: true,
    canli: true,
    uyku_sn: 60,
    cevrimdisi: false,
    sayaclar: [
      { tur: 'pomodoro', evre: 'calisma', kalan_sn: 754, tur_no: 2, tur_sayisi: 4 },
      { tur: 'zamanlayici', kalan_sn: 96 },
    ],
    s: 6,
    h: 0.2,
    i: 12,
    kurallar: bulanikHesap(6, 0.2, 12).maske,
    rssi: -46,
    heap: 186000,
    uptime_sn: 1400,
    ip: '192.168.137.42',
    surum: '2.3',
  },
  kopru: { surum: '1.0.0', openai: true, gunluk_istek: 7, gunluk_sinir: 300 },
  sohbet_surum: 3,
};

export function ornekDurum(adim: number): DurumCevabi {
  const durum: RobotDurumu = ROBOT_DURUMLARI[adim % ROBOT_DURUMLARI.length];
  const s = Math.round(sinirOrnek(4 + Math.sin(adim / 2) * 4, 0, 10));
  const h = Math.round(sinirOrnek(0.15 + (adim % 5) * 0.35, 0, 2) * 100) / 100;
  const i = Math.round(sinirOrnek(adim * 11, 0, 120));
  const sonuc = bulanikHesap(s, h, i);
  const robot: Robot = {
    ...ORNEK_DURUM.robot,
    durum,
    s,
    h,
    i,
    m: Math.round(sonuc.m),
    e: Math.round(sonuc.e),
    kurallar: sonuc.maske,
    uptime_sn: 1400 + adim * 15,
  };
  return { ...ORNEK_DURUM, robot };
}

function sinirOrnek(deger: number, alt: number, ust: number): number {
  return Math.min(ust, Math.max(alt, deger));
}

export const ORNEK_SOHBET: SohbetCevabi = {
  sohbet_surum: 3,
  turlar: [
    {
      zaman: new Date(Date.now() - 180000).toISOString(),
      duyulan: 'Bugün nasılsın?',
      cevap: 'Harikayım! Seninle çalışmaya hazırım.',
      duygu: 'mutlu', jest: 'goz_kirp', sureler: {},
    },
  ],
};

export const ORNEK_YAPILACAKLAR: YapilacakMadde[] = [
  { no: 1, metin: 'Ders notlarını gözden geçir', tarih: new Date().toISOString().slice(0, 10) },
  { no: 2, metin: 'Bir bardak su iç', tarih: new Date().toISOString().slice(0, 10) },
];

export const ORNEK_ISTATISTIK: Istatistik = {
  bugun_soru: 7,
  gunluk_sinir: 300,
  ortalama_ilk_ses_sn: 3.4,
  ortalama_toplam_sn: 7.1,
  duygular: { mutlu: 5, notr: 1, saskin: 1 },
  ruh_gecmisi: Array.from({ length: 12 }, (_, n) => ({
    sn: (11 - n) * 300, m: 45 + n * 3, e: 70 + (n % 4) * 5,
    durum: (n % 3 === 0 ? 'HAPPY' : 'IDLE') as RobotDurumu,
  })),
};

export function sayacKalanSaniye(kalanSn: number, gecenMs: number): number {
  return Math.max(0, Math.ceil(kalanSn - gecenMs / 1000));
}

export function sayacYazisi(kalanSn: number): string {
  const dakika = Math.floor(kalanSn / 60);
  const saniye = kalanSn % 60;
  return `${String(dakika).padStart(2, '0')}:${String(saniye).padStart(2, '0')}`;
}
