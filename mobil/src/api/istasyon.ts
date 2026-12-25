/** Kullanıcının yazdığı ya da okuttuğu bilgi hatalı; mesajı olduğu gibi gösterilir. */
export class GirdiHatasi extends Error {}

export function adresiNormalizeEt(girdi: string): string {
  let adres = girdi.trim().replace(/\/+$/, '');
  if (!adres) throw new GirdiHatasi('Köprü adresi boş olamaz.');
  if (!/^https?:\/\//i.test(adres)) adres = `http://${adres}`;
  if (!/^https?:\/\/[^/?#@\\\s]+$/i.test(adres)) throw new GirdiHatasi('Köprü adresi geçersiz.');
  try {
    const url = new URL(adres);
    if (url.hostname && url.port !== '0') return url.origin;
  } catch {
    // Adres ayrıştırıcısının hatasını kullanıcı diline çevir.
  }
  throw new GirdiHatasi('Köprü adresi geçersiz.');
}

function sorguDegeri(sorgu: string, ad: string): string {
  for (const parca of sorgu.split('&')) {
    const esit = parca.indexOf('=');
    const anahtar = esit < 0 ? parca : parca.slice(0, esit);
    if (anahtar !== ad) continue;
    try {
      return decodeURIComponent((esit < 0 ? '' : parca.slice(esit + 1)).replace(/\+/g, ' '));
    } catch {
      return '';
    }
  }
  return '';
}

/**
 * pitircik://eslestir?adres=...&anahtar=... biçimindeki QR'ı çözer.
 * URL nesnesine güvenmeden düz metinle ayrıştırılır; telefondaki URL uygulaması
 * özel şemalarda (pitircik://) hostname ve pathname'i farklı verebiliyor.
 */
export function eslestirmeCoz(veri: string): { adres: string; anahtar: string } {
  const eslesme = /^pitircik:\/\/eslestir\/?\?([^#\s]*)$/i.exec(veri.trim());
  if (!eslesme) throw new GirdiHatasi('QR kod Pıtırcık eşleştirmesi değil.');
  const adres = sorguDegeri(eslesme[1], 'adres');
  const anahtar = sorguDegeri(eslesme[1], 'anahtar');
  if (!adres || !/^[A-Za-z0-9_-]{20,128}$/.test(anahtar)) {
    throw new GirdiHatasi('Eşleştirme bilgileri eksik veya geçersiz.');
  }
  return { adres: adresiNormalizeEt(adres), anahtar };
}
