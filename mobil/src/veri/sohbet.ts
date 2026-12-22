import type { SohbetTuru } from '@/src/types/robot';

export interface SohbetSatiri {
  anahtar: string;
  tur: SohbetTuru;
}

/**
 * Ters listede (inverted) ilk satır ekranın altındaki en yeni turdur; uzun geçmişte de sohbet sondan açılır.
 * Anahtar sıra numarasına bağlı değil: köprü son 50 turu gönderir, pencere kayınca eski satırlar yeniden kurulmaz.
 */
export function sohbetSatirlari(turlar: SohbetTuru[]): SohbetSatiri[] {
  const gorulen = new Map<string, number>();
  return turlar.map((tur) => {
    const n = gorulen.get(tur.zaman) ?? 0;
    gorulen.set(tur.zaman, n + 1);
    return { anahtar: n ? `${tur.zaman}#${n}` : tur.zaman, tur };
  }).reverse();
}

/** Her çekişte bütün nesneler yenilenir; içeriği aynı olan tur yeniden çizilmesin. */
export function ayniTur(a: SohbetTuru, b: SohbetTuru): boolean {
  return a === b || (a.zaman === b.zaman && a.duyulan === b.duyulan && a.cevap === b.cevap && a.duygu === b.duygu);
}
