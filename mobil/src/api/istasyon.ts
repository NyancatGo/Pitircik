export function adresiNormalizeEt(girdi: string): string {
  let adres = girdi.trim().replace(/\/+$/, '');
  if (!adres) throw new Error('Köprü adresi boş olamaz.');
  if (!/^https?:\/\//i.test(adres)) adres = `http://${adres}`;
  const eslesme = adres.match(/^(https?):\/\/([^/?#]+)$/i);
  if (!eslesme || !eslesme[2]) throw new Error('Köprü adresi geçersiz.');
  return `${eslesme[1].toLowerCase()}://${eslesme[2]}`;
}

export function eslestirmeCoz(veri: string): { adres: string; anahtar: string } {
  let url: URL;
  try {
    url = new URL(veri.trim());
  } catch {
    throw new Error('QR kod Pıtırcık eşleştirmesi değil.');
  }
  if (url.protocol !== 'pitircik:' || url.hostname !== 'eslestir') {
    throw new Error('QR kod Pıtırcık eşleştirmesi değil.');
  }
  const adres = url.searchParams.get('adres') ?? '';
  const anahtar = url.searchParams.get('anahtar') ?? '';
  if (!adres || !/^[A-Za-z0-9_-]{20,128}$/.test(anahtar)) {
    throw new Error('Eşleştirme bilgileri eksik veya geçersiz.');
  }
  return { adres: adresiNormalizeEt(adres), anahtar };
}
