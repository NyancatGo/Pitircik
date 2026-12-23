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

export interface Profil {
  revizyon?: string;
  ad: string;
  favori: string;
  otonom: boolean;
  uyku: boolean;
  sevgi: number;
  guven: number;
  sosyal: number;
}

export interface Karakter {
  ifade: string;
  stres: number;
  merak: number;
  bag: number;
  istek: number;
  uyku: number;
  sevgi: number;
  guven: number;
  sosyal: number;
}

export interface Robot {
  karakter?: Karakter;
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
  gece?: boolean;
  gece_kisik?: boolean;
  kalici_alarm?: boolean;
  uzak_melodi?: boolean;
  ilk_yanit_ms?: number;
  kopru_durum?: 'hazir' | 'wifi_yok' | 'kopru_yok' | 'cevrimdisi' | 'kimlik';
  uyku_sn?: number;
  cevrimdisi?: boolean;
  sayaclar?: Sayac[];
  sayaclar_ham?: string;
  rssi?: number;
  ip?: string;
  uptime_sn?: number;
  oyun_dokun?: number;
  oyun_hareket?: number;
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
  id?: string;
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
  medyan_ilk_ses_sn?: number | null;
  p90_ilk_ses_sn?: number | null;
  ilk_ses_ornek?: number;
  llm_kullanimi?: {
    girdi: number; onbellek: number; cikti: number; cagri: number;
    olculen_tur: number; fiyatlanan_tur: number; tahmini_usd: number | null;
  };
  duygular: Record<string, number>;
  ruh_gecmisi: RuhNoktasi[];
}

export type AlarmDurumu = 'bekliyor' | 'gonderildi' | 'kuruldu' | 'caldi' | 'kacirildi'
  | 'belirsiz' | 'iptal_bekliyor' | 'iptal';

export interface Alarm {
  id: number;
  saat: string;
  her_gun: boolean;
  hedef: number;
  durum: AlarmDurumu;
  son_durum: AlarmDurumu | null;
  son_hedef: number | null;
}

export type KomutVerisi = Record<string, unknown>;

export type YuzStili =
  | 'idle'
  | 'listening'
  | 'thinking'
  | 'talking'
  | 'happy'
  | 'love'
  | 'sad'
  | 'surprised'
  | 'dizzy'
  | 'sleepy'
  | 'offline';

const DUYGULAR: Record<string, string> = {
  mutlu: 'Mutlu', uzgun: 'Üzgün', saskin: 'Şaşkın', notr: 'Sakin',
};

export function duyguYazisi(duygu: string): string {
  return DUYGULAR[duygu] ?? '';
}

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
      return 'Pıtırcık’ın başı döndü!';
    case 'SLEEPY':
      return 'Pıtırcık uyukluyor…';
    default:
      if (robot.kopru_durum === 'cevrimdisi') return 'Pıtırcık yerel modda.';
      if (robot.kopru_durum === 'kopru_yok') return 'Pıtırcık köprü bağlantısını bekliyor.';
      if (robot.kopru_durum === 'kimlik') return 'Robot ile köprü eşleştirmesini kontrol et.';
      return 'Pıtırcık yanında.';
  }
}
