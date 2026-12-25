/** Dar telefonda (320 dp) bile kartın içine sığan çubuk sayısı. */
export const CUBUK_EN_FAZLA = 36;

/** Köprü 24 saatte 1440 nokta yollayabilir. Komşu noktaların ortalamasıyla en fazla CUBUK_EN_FAZLA çubuğa indirir. */
export function ruhCubuklari(noktalar: readonly { m: number }[]): number[] {
  const adet = Math.min(noktalar.length, CUBUK_EN_FAZLA);
  return Array.from({ length: adet }, (_, i) => {
    const dilim = noktalar.slice(Math.floor((i * noktalar.length) / adet), Math.floor(((i + 1) * noktalar.length) / adet));
    return dilim.reduce((toplam, n) => toplam + n.m, 0) / dilim.length;
  });
}
