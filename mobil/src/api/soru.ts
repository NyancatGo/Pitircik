/** Köprünün tek satırlık UTF-8 komut sınırları. */
export function soruOlc(metin: string, komut: 'sor' | 'soyle' = 'sor') {
  const sinir = 255 - ('/' + komut + ' ').length;
  const soru = metin.trim().replace(/\s+/g, ' ');
  let karakter = 0;
  let bayt = 0;
  for (const harf of soru) {
    const kod = harf.codePointAt(0) ?? 0;
    karakter++;
    bayt += kod < 128 ? 1 : kod < 2048 ? 2 : kod < 65536 ? 3 : 4;
  }
  return { soru, karakter, bayt, sinir, uzun: karakter > 200 || bayt > sinir };
}
