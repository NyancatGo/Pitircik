/**
 * Pıtırcık bulanık çıkarımı.
 * Üyelik köşeleri ve 12 kural firmware/pitircik_ana/pitircik_ana.ino initFuzzy ile aynıdır.
 * Ve = min, veya = max, Mamdani kırpma, birleşim = max, durulaştırma = alan merkezi.
 * Kural maskesi bit 1–12: R12 = 4096, hepsi = 8190.
 */

export interface Yamuk {
  ad: string;
  koseler: readonly [number, number, number, number];
}

export interface Kural {
  no: number;
  cikti: 'm' | 'e';
  kumesi: string;
  metin: string;
}

export interface BulanikSonuc {
  m: number;
  e: number;
  maske: number;
  guc: number[];
}

const S_AZ: Yamuk = { ad: 'az', koseler: [0, 0, 1, 3] };
const S_ORTA: Yamuk = { ad: 'orta', koseler: [1, 3.5, 3.5, 6] };
const S_COK: Yamuk = { ad: 'çok', koseler: [4, 7, 10, 10] };
const H_SAKIN: Yamuk = { ad: 'sakin', koseler: [0, 0, 0.2, 0.5] };
const H_HAFIF: Yamuk = { ad: 'hafif', koseler: [0.3, 0.7, 0.7, 1.1] };
const H_SERT: Yamuk = { ad: 'sert', koseler: [0.9, 1.3, 2, 2] };
const I_YENI: Yamuk = { ad: 'yeni', koseler: [0, 0, 10, 30] };
const I_BIRAZ: Yamuk = { ad: 'biraz', koseler: [15, 40, 40, 70] };
const I_UZUN: Yamuk = { ad: 'uzun', koseler: [50, 80, 120, 120] };

const M_UZGUN: Yamuk = { ad: 'üzgün', koseler: [0, 0, 20, 40] };
const M_NORMAL: Yamuk = { ad: 'normal', koseler: [30, 50, 50, 70] };
const M_MUTLU: Yamuk = { ad: 'mutlu', koseler: [60, 80, 100, 100] };
const E_YORGUN: Yamuk = { ad: 'yorgun', koseler: [0, 0, 20, 40] };
const E_ORTA: Yamuk = { ad: 'orta', koseler: [30, 50, 50, 70] };
const E_CANLI: Yamuk = { ad: 'canlı', koseler: [60, 80, 100, 100] };

export const GIRDILER = {
  s: { ad: 'Sevilme', birim: '0–10', alt: 0, ust: 10, kumeler: [S_AZ, S_ORTA, S_COK] },
  h: { ad: 'Sallanma', birim: '0–2 g', alt: 0, ust: 2, kumeler: [H_SAKIN, H_HAFIF, H_SERT] },
  i: { ad: 'İlgisizlik', birim: '0–120 sn', alt: 0, ust: 120, kumeler: [I_YENI, I_BIRAZ, I_UZUN] },
} as const;

export const CIKTILAR = {
  m: { ad: 'Mutluluk', kumeler: [M_UZGUN, M_NORMAL, M_MUTLU] },
  e: { ad: 'Enerji', kumeler: [E_YORGUN, E_ORTA, E_CANLI] },
} as const;

export const KURALLAR: Kural[] = [
  { no: 1, cikti: 'm', kumesi: 'mutlu', metin: 'Sevilme çoksa mutluluk yükselir.' },
  { no: 2, cikti: 'm', kumesi: 'mutlu', metin: 'Sevilme orta ve ilgi yeniyse mutluluk yükselir.' },
  { no: 3, cikti: 'm', kumesi: 'normal', metin: 'Sevilme orta, ilgi biraz veya uzunsa mutluluk normal kalır.' },
  { no: 4, cikti: 'm', kumesi: 'normal', metin: 'Sevilme az, ilgi yeni veya birazsa mutluluk normal kalır.' },
  { no: 5, cikti: 'm', kumesi: 'üzgün', metin: 'Sevilme az ve ilgi uzunsa mutluluk düşer.' },
  { no: 6, cikti: 'm', kumesi: 'üzgün', metin: 'Sert sallanma mutluluğu düşürür.' },
  { no: 7, cikti: 'e', kumesi: 'canlı', metin: 'Yeni ilgi enerjiyi yükseltir.' },
  { no: 8, cikti: 'e', kumesi: 'orta', metin: 'Biraz ilgisizlik enerjiyi ortaya çeker.' },
  { no: 9, cikti: 'e', kumesi: 'yorgun', metin: 'Uzun ilgisizlik enerjiyi düşürür.' },
  { no: 10, cikti: 'e', kumesi: 'canlı', metin: 'Çok sevilme enerjiyi yükseltir.' },
  { no: 11, cikti: 'e', kumesi: 'canlı', metin: 'Hafif sallama enerjiyi yükseltir.' },
  { no: 12, cikti: 'e', kumesi: 'yorgun', metin: 'Sert sallanma enerjiyi düşürür.' },
];

export function sinir(deger: number, alt: number, ust: number): number {
  if (!Number.isFinite(deger)) return alt;
  return Math.min(ust, Math.max(alt, deger));
}

/** Yamuk üyelik. Sol ve sağ omuz (a=b veya c=d) firmware FuzzySet ile aynı kenarda 1'dir. */
export function uyelik(x: number, koseler: readonly [number, number, number, number]): number {
  const [a, b, c, d] = koseler;
  if (x < a || x > d) return 0;
  if (x < b) return a === b ? 1 : (x - a) / (b - a);
  if (x <= c) return 1;
  return c === d ? 1 : (d - x) / (d - c);
}

function min(a: number, b: number): number {
  return a < b ? a : b;
}

function max(a: number, b: number): number {
  return a > b ? a : b;
}

function gucHesap(s: number, h: number, i: number): number[] {
  const sAz = uyelik(s, S_AZ.koseler);
  const sOrta = uyelik(s, S_ORTA.koseler);
  const sCok = uyelik(s, S_COK.koseler);
  const hHafif = uyelik(h, H_HAFIF.koseler);
  const hSert = uyelik(h, H_SERT.koseler);
  const iYeni = uyelik(i, I_YENI.koseler);
  const iBiraz = uyelik(i, I_BIRAZ.koseler);
  const iUzun = uyelik(i, I_UZUN.koseler);
  return [
    sCok,
    min(sOrta, iYeni),
    min(sOrta, max(iBiraz, iUzun)),
    min(sAz, max(iYeni, iBiraz)),
    min(sAz, iUzun),
    hSert,
    iYeni,
    iBiraz,
    iUzun,
    sCok,
    hHafif,
    hSert,
  ];
}

const CIKTI_YAMUK: Record<string, readonly [number, number, number, number]> = {
  üzgün: M_UZGUN.koseler,
  normal: M_NORMAL.koseler,
  mutlu: M_MUTLU.koseler,
  yorgun: E_YORGUN.koseler,
  orta: E_ORTA.koseler,
  canlı: E_CANLI.koseler,
};

function mu(x: number, cikti: 'm' | 'e', gucler: number[]): number {
  let tepe = 0;
  for (let n = 0; n < KURALLAR.length; n++) {
    const kural = KURALLAR[n];
    const guc = gucler[n];
    if (kural.cikti !== cikti || guc <= 0) continue;
    const yukseklik = min(guc, uyelik(x, CIKTI_YAMUK[kural.kumesi]));
    if (yukseklik > tepe) tepe = yukseklik;
  }
  return tepe;
}

/** Parçalı doğrusal alan merkezi. Adım 0,05; tek yamukta geometrik merkezle 0,05 içinde kalır. */
function merkez(cikti: 'm' | 'e', gucler: number[]): number {
  // Tamsayı indis, 100 sınırının ötesinde fazladan bir dilim oluşmasını önler.
  const dilim = 2000;
  const adim = 100 / dilim;
  let alan = 0;
  let moment = 0;
  let sol = mu(0, cikti, gucler);
  for (let n = 0; n < dilim; n++) {
    const sag = mu((n + 1) * adim, cikti, gucler);
    const parca = adim * (sol + sag) / 2;
    alan += parca;
    moment += n * adim * parca + adim * adim * (sol + 2 * sag) / 6;
    sol = sag;
  }
  if (alan <= 1e-9) return 50;
  return moment / alan;
}

export function bulanikHesap(sHam: number, hHam: number, iHam: number): BulanikSonuc {
  const s = sinir(sHam, 0, 10);
  const h = sinir(hHam, 0, 2);
  const i = sinir(iHam, 0, 120);
  const guc = gucHesap(s, h, i);
  let maske = 0;
  for (let n = 0; n < guc.length; n++) {
    if (guc[n] > 0) maske |= 1 << (n + 1);
  }
  return { m: merkez('m', guc), e: merkez('e', guc), maske, guc };
}

export function kuralAcik(maske: number | undefined, no: number): boolean {
  if (maske == null || no < 1 || no > 12) return false;
  return (maske & (1 << no)) !== 0;
}
