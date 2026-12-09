export function adresiNormalizeEt(girdi: string): string {
  let adres = girdi.trim().replace(/\/+$/, '');
  if (!adres) throw new Error('Köprü adresi boş olamaz.');
  if (!/^https?:\/\//i.test(adres)) adres = `http://${adres}`;
  if (!/^https?:\/\/[^/?#@\\\s]+$/i.test(adres)) throw new Error('Köprü adresi geçersiz.');
  try {
    const url = new URL(adres);
    if (url.hostname && url.port !== '0') return url.origin;
  } catch {
    // Adres ayrıştırıcısının hatasını kullanıcı diline çevir.
  }
  throw new Error('Köprü adresi geçersiz.');
}

export function eslestirmeCoz(veri: string): { adres: string; anahtar: string } {
  let url: URL;
  try {
    url = new URL(veri.trim());
  } catch {
    throw new Error('QR kod Pıtırcık eşleştirmesi değil.');
  }
  if (url.protocol !== 'pitircik:' || url.hostname !== 'eslestir'
    || (url.pathname !== '' && url.pathname !== '/') || url.username || url.password || url.hash) {
    throw new Error('QR kod Pıtırcık eşleştirmesi değil.');
  }
  const adres = url.searchParams.get('adres') ?? '';
  const anahtar = url.searchParams.get('anahtar') ?? '';
  if (!adres || !/^[A-Za-z0-9_-]{20,128}$/.test(anahtar)) {
    throw new Error('Eşleştirme bilgileri eksik veya geçersiz.');
  }
  return { adres: adresiNormalizeEt(adres), anahtar };
}
