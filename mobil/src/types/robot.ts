export const ROBOT_DURUMLARI = [
  'IDLE',
  'LISTENING',
  'THINKING',
  'TALKING',
  'HAPPY',
  'SAD',
  'SURPRISED',
  'DIZZY',
  'SLEEPY',
] as const;

export type RobotDurumu = (typeof ROBOT_DURUMLARI)[number];

export interface Sayac {
  tur: 'pomodoro' | 'zamanlayici' | 'hatirlatma';
  kalan_sn: number;
  evre?: 'calisma' | 'mola';
  tur_no?: number;
  tur_sayisi?: number;
}

export interface Robot {
  cevrimici: boolean;
  son_gorulme_sn: number | null;
  nabiz_sira?: number;
  durum?: RobotDurumu;
  m?: number;
  e?: number;
  s?: number;
  h?: number;
  i?: number;
  kurallar?: number;
  sicaklik?: number | null;
  ses?: number;
  sohbet?: boolean;
  hmm?: boolean;
  yazi?: boolean;
  hareket?: boolean;
  alkis?: boolean;
  canli?: boolean;
  uyku_sn?: number;
  cevrimdisi?: boolean;
  sayaclar?: Sayac[];
  sayaclar_ham?: string;
  rssi?: number;
  ip?: string;
  uptime_sn?: number;
  heap?: number;
  surum?: string;
}

export interface Kopru {
  surum: string;
  openai: boolean;
  gunluk_istek: number;
  gunluk_sinir: number;
}

export interface DurumCevabi {
  robot: Robot;
  kopru: Kopru;
  sohbet_surum: number;
}

export interface BaglantiBilgisi {
  adres: string;
  anahtar: string;
}

export interface SohbetTuru {
  zaman: string;
  duyulan: string;
  cevap: string;
  duygu: string;
  jest: string;
  sureler: Record<string, number>;
}

export interface SohbetCevabi {
  turlar: SohbetTuru[];
  sohbet_surum: number;
}

export interface YapilacakMadde {
  no: number;
  metin: string;
  tarih: string;
}

export interface RuhNoktasi {
  sn: number;
  m: number;
  e: number;
  durum: RobotDurumu;
}

export interface Istatistik {
  bugun_soru: number;
  gunluk_sinir: number;
  ortalama_ilk_ses_sn: number | null;
  ortalama_toplam_sn: number | null;
  duygular: Record<string, number>;
  ruh_gecmisi: RuhNoktasi[];
}

export type KomutVerisi = Record<string, unknown>;

export type YuzStili =
  | 'idle'
  | 'listening'
  | 'thinking'
  | 'talking'
  | 'happy'
  | 'sad'
  | 'surprised'
  | 'dizzy'
  | 'sleepy'
  | 'offline';

export function durumYazisi(robot: Robot): string {
  if (!robot.cevrimici) return "Pıtırcık'a ulaşamıyorum.";
  switch (robot.durum) {
    case 'LISTENING':
      return 'Pıtırcık seni dinliyor…';
    case 'THINKING':
      return 'Biraz düşünüyorum…';
    case 'TALKING':
      return 'Pıtırcık konuşuyor…';
    case 'HAPPY':
      return 'Pıtırcık çok mutlu!';
    case 'SAD':
      return 'Pıtırcık biraz üzgün.';
    case 'SURPRISED':
      return 'Pıtırcık şaşırdı!';
    case 'DIZZY':
      return 'Pıtırcığın başı döndü!';
    case 'SLEEPY':
      return 'Pıtırcık uyukluyor…';
    default:
      return 'Pıtırcık yanında.';
  }
}
