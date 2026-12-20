import type { Karakter, Profil } from '../types/robot';
import type { Girdi } from './deney';
import { bulanikHesap } from './motor';

// Köprüsüz sunum için karakter.cikar ile aynı üyelikler.
export function onizle(g: Girdi, p: Profil, gece: boolean): Karakter {
  const { m, e } = bulanikHesap(g.s, g.h, g.i);
  const uzun = Math.min(100, g.i * 100 / 60);
  const ilgi = Math.min(100, g.s * 15);
  const sert = Math.min(100, Math.max(0, (g.h - .5) * 125));
  const stres = Math.max(sert, Math.min(100 - m, 100 - p.guven));
  const merak = Math.min(e, 100 - stres, Math.max(uzun, ilgi));
  const bag = Math.max(Math.min(p.sevgi, p.guven), Math.min(m, ilgi));
  const istek = Math.min(e, 100 - stres, Math.max(bag, p.sosyal));
  const uyku = Math.min(uzun, Math.max(100 - e, gece ? 90 : 0));
  const ifade = stres >= 65 ? 'Tedirgin' : uyku >= 65 ? 'Uykulu' : istek >= 65 ? 'Sevecen' : merak >= 55 ? 'Meraklı' : 'Sakin';
  return { sevgi: p.sevgi, guven: p.guven, sosyal: p.sosyal, ifade, stres: Math.round(stres),
    merak: Math.round(merak), bag: Math.round(bag), istek: Math.round(istek), uyku: Math.round(uyku) };
}
