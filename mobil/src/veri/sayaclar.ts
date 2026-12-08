import type { Sayac } from '@/src/types/robot';

/** Nabızdaki X-Zamanlayici biçimini ayrıştırır: P=calisma,1200,1,4;Z=300;H=60. */
export function sayaclariAyristir(ham: string | undefined): Sayac[] {
  if (!ham) return [];
  const sonuc: Sayac[] = [];
  for (const parca of ham.split(';').slice(0, 6)) {
    const [tur, deger] = parca.split('=');
    const alanlar = deger?.split(',') ?? [];
    if (tur === 'P' && alanlar.length === 4 && ['calisma', 'mola'].includes(alanlar[0])) {
      const [kalan, turNo, toplam] = alanlar.slice(1).map(Number);
      if ([kalan, turNo, toplam].every(Number.isInteger) && kalan >= 0 && turNo >= 1 && toplam >= turNo) {
        sonuc.push({ tur: 'pomodoro', evre: alanlar[0] as 'calisma' | 'mola', kalan_sn: kalan, tur_no: turNo, tur_sayisi: toplam });
      }
    } else if (['Z', 'H'].includes(tur) && alanlar.length === 1) {
      const kalan = Number(alanlar[0]);
      if (Number.isInteger(kalan) && kalan >= 0) {
        sonuc.push({ tur: tur === 'Z' ? 'zamanlayici' : 'hatirlatma', kalan_sn: kalan });
      }
    }
  }
  return sonuc;
}
