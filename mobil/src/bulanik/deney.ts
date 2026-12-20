import { bulanikHesap, KURALLAR } from './motor';

import type { Robot } from '../types/robot';

export type Girdi = { s: number; h: number; i: number };
export type Cikti = 'm' | 'e';

// Karşılaştırma için açıkça tanımlanmış, keskin eşikli referans.
export function klasik({ s, h, i }: Girdi) {
  const m = h >= 1.1 || (s < 2 && i >= 60) ? 15 : s >= 5 || (s >= 2 && i < 20) ? 85 : 50;
  const e = h >= 1.1 ? 15 : s >= 5 || i < 20 || h >= .5 ? 85 : i >= 60 ? 15 : 50;
  return { m, e };
}

export function acikla(g: Girdi, c: Cikti) {
  const sonuc = bulanikHesap(g.s, g.h, g.i);
  const kurallar = KURALLAR.map((k, n) => ({ ...k, guc: sonuc.guc[n] }))
    .filter(k => k.cikti === c && k.guc > 0).sort((a, b) => b.guc - a.guc);
  return { kurallar, bulanik: sonuc[c], klasik: klasik(g)[c] };
}

export function senaryo(n: number): Girdi {
  const x = (n % 100) / 99;
  if (n < 100) return { s: 10 * x, h: .2, i: 35 };
  if (n < 200) return { s: 4, h: 2 * x, i: 20 };
  return { s: 1, h: .2, i: 120 * x };
}

export function deneySatiri(n: number) {
  const g = senaryo(n);
  const b = bulanikHesap(g.s, g.h, g.i);
  const k = klasik(g);
  return [Math.floor(n / 100) + 1, g.s, g.h, g.i, k.m, b.m, k.e, b.e, b.maske];
}

export function sicrama(veri: number[][], sutun: number) {
  return veri.reduce((max, satir, n) => n && veri[n - 1][0] === satir[0]
    ? Math.max(max, Math.abs(satir[sutun] - veri[n - 1][sutun])) : max, 0);
}

export function csv(veri: number[][]) {
  return ['seri,s,h,i,klasik_m,bulanik_m,klasik_e,bulanik_e,maske',
    ...veri.map(s => s.map(v => +v.toFixed(5)).join(','))].join('\r\n');
}

export function girdiYaz(k: keyof Girdi, v: number) {
  return String(Number(v.toFixed(k === 'h' ? 5 : k === 'i' ? 3 : 0)));
}

export type OyunOlcumu = Girdi & Pick<Robot, 'oyun_dokun' | 'oyun_hareket' | 'uptime_sn'>;

export function oyunAdimi(hedef: 'dokun' | 'eg', once: OyunOlcumu, yeni: OyunOlcumu) {
  if (once.uptime_sn != null && yeni.uptime_sn != null && yeni.uptime_sn < once.uptime_sn) return false;
  const alan = hedef === 'dokun' ? 'oyun_dokun' : 'oyun_hareket';
  const eski = once[alan], son = yeni[alan];
  // Yeni sayaç ilk geldiğinde sadece başlangıç değerini al. Eski kartlar S/H ile oynar.
  if (eski != null || son != null) return eski != null && son != null && son > eski;
  return hedef === 'dokun' ? yeni.s > once.s : once.h < .3 && yeni.h >= .3 && yeni.h < .9;
}
