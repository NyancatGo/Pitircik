export type Secim = 'tas' | 'kagit' | 'makas';
export type OyunTuru = 'zar' | 'yazitura' | 'tkm';
export type OyunSonucu =
  | { tur: 'zar'; sonuclar: number[] }
  | { tur: 'yazitura'; sonuc: 'yazi' | 'tura' }
  | { tur: 'tkm'; oyuncu: Secim; robot: Secim; sonuc: 'kazandin' | 'kaybettin' | 'berabere' };

const SECIMLER: readonly Secim[] = ['tas', 'kagit', 'makas'];
const YENER: Record<Secim, Secim> = { tas: 'makas', kagit: 'tas', makas: 'kagit' };
const secimMi = (x: unknown): x is Secim => SECIMLER.includes(x as Secim);

/** Köprünün cevabı. Eksik ya da tanınmayan sonuçta null döner, ekran yalnız yazı gösterir. */
export function oyunAyristir(tur: OyunTuru, sonuc: Record<string, unknown> | undefined): OyunSonucu | null {
  if (!sonuc) return null;
  if (tur === 'zar') {
    const s = sonuc.sonuclar;
    return Array.isArray(s) && s.length > 0 && s.every((n) => Number.isInteger(n) && n >= 1 && n <= 6)
      ? { tur, sonuclar: s as number[] } : null;
  }
  if (tur === 'yazitura') return sonuc.sonuc === 'yazi' || sonuc.sonuc === 'tura' ? { tur, sonuc: sonuc.sonuc } : null;
  const { oyuncu, robot } = sonuc;
  return secimMi(oyuncu) && secimMi(robot) ? { tur, oyuncu, robot, sonuc: tkmSonucu(oyuncu, robot) } : null;
}

export function tkmSonucu(oyuncu: Secim, robot: Secim) {
  return oyuncu === robot ? 'berabere' as const : YENER[oyuncu] === robot ? 'kazandin' as const : 'kaybettin' as const;
}

/** Örnek modda robot yok; sonucu telefon üretir. */
export function ornekOyun(tur: OyunTuru, oyuncu: Secim = 'tas', rastgele: () => number = Math.random): OyunSonucu {
  const sec = (n: number) => Math.min(n - 1, Math.floor(rastgele() * n));
  if (tur === 'zar') return { tur, sonuclar: [sec(6) + 1, sec(6) + 1] };
  if (tur === 'yazitura') return { tur, sonuc: sec(2) ? 'tura' : 'yazi' };
  const robot = SECIMLER[sec(3)];
  return { tur, oyuncu, robot, sonuc: tkmSonucu(oyuncu, robot) };
}

export function oyunYazisi(oyun: OyunSonucu): string {
  if (oyun.tur === 'zar') return 'Zarlar: ' + oyun.sonuclar.join(' ve ');
  if (oyun.tur === 'yazitura') return oyun.sonuc === 'tura' ? 'Tura geldi.' : 'Yazı geldi.';
  return oyun.sonuc === 'kazandin' ? 'Kazandın.' : oyun.sonuc === 'kaybettin' ? 'Pıtırcık kazandı.' : 'Berabere.';
}
