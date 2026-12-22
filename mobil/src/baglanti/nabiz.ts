import { ApiHatasi, hataYazisi } from '@/src/api/istemci';
import { yuzModeli } from '@/src/components/yuzModel';
import type { DurumCevabi, RobotDurumu, Sayac } from '@/src/types/robot';

/** Eşleşmiş uygulama ön plandayken durum sorgusu. Yaklaşık bir saniye. */
export const NABIZ_ARALIK_MS = 1000;
const AYAR_ONAY_MS = 3000;
const AYAR_SORGU_MS = 250;

export type AyarDegisikligi =
  | { alan: 'ses' | 'uyku_sn'; deger: number }
  | { alan: 'sohbet' | 'hmm' | 'yazi' | 'hareket' | 'cevrimdisi' | 'alkis' | 'canli' | 'gece'; deger: boolean };

export function komutAyari(ad: string, deger: unknown): AyarDegisikligi | null {
  if (ad === 'ses' && typeof deger === 'number') return { alan: 'ses', deger };
  if (ad === 'uyku' && typeof deger === 'number') return { alan: 'uyku_sn', deger };
  if ((ad === 'sohbet' || ad === 'hmm' || ad === 'yazi' || ad === 'hareket' || ad === 'cevrimdisi' || ad === 'alkis' || ad === 'canli' || ad === 'gece')
    && typeof deger === 'boolean') return { alan: ad, deger };
  return null;
}

export async function ayarOnayiBekle(
  getir: (sinyal: AbortSignal) => Promise<DurumCevabi>,
  ayar: AyarDegisikligi,
  oncekiNabiz: number | undefined,
  oturum: AbortSignal,
): Promise<DurumCevabi> {
  const denetleyici = new AbortController();
  const iptal = () => denetleyici.abort();
  oturum.addEventListener('abort', iptal, { once: true });
  if (oturum.aborted) iptal();
  const zaman = setTimeout(iptal, AYAR_ONAY_MS);
  try {
    while (!denetleyici.signal.aborted) {
      try {
        const cevap = await getir(denetleyici.signal);
        const robot = cevap.robot;
        const yeni = oncekiNabiz === undefined || (robot.nabiz_sira ?? 0) > oncekiNabiz;
        if (!denetleyici.signal.aborted && yeni && robot.cevrimici && robot[ayar.alan] === ayar.deger) {
          return cevap;
        }
      } catch (hata) {
        if (!denetleyici.signal.aborted && (!(hata instanceof ApiHatasi)
          || hata.tur === 'anahtar' || hata.tur === 'gecersiz')) throw hata;
      }
      if (!denetleyici.signal.aborted) await new Promise((resolve) => setTimeout(resolve, AYAR_SORGU_MS));
    }
    throw new ApiHatasi('gecersiz', oturum.aborted
      ? 'Bağlantı değişti, ayar doğrulanamadı.'
      : 'Pıtırcık ayarı 3 saniye içinde doğrulamadı.');
  } finally {
    clearTimeout(zaman);
    oturum.removeEventListener('abort', iptal);
  }
}

export interface NabizKapisi {
  eslestirilmis: boolean;
  onPlan: boolean;
  ornekMod: boolean;
}

/** Yüz bileşeninin okuduğu dilim. Stil ve çevrimiçi aynıysa aynı nesne kalır. */
export interface YuzDilim {
  durum?: RobotDurumu;
  cevrimici: boolean;
}

/** Her nabızda değişen telemetri. Durum nesnesini her saniye yenilemeden teknik ekrana gider. */
export interface CanliOlcum {
  robot: DurumCevabi['robot'];
  alindiMs: number;
  kopruBagli: boolean;
}

export function olcumAl(robot: DurumCevabi['robot']): CanliOlcum {
  return { robot, alindiMs: Date.now(), kopruBagli: true };
}

/** Köprüyle son temas ve robotun köprüye ulaşması farklı zamanlardır. */
export function olcumDurumu(olcum: CanliOlcum | null, simdi: number) {
  const gecen = olcum ? Math.max(0, (simdi - olcum.alindiMs) / 1000) : 0;
  const kopruBagli = Boolean(olcum?.kopruBagli && gecen < 6);
  const yas = olcum?.robot.son_gorulme_sn;
  return {
    kopruBagli,
    canli: kopruBagli && Boolean(olcum?.robot.cevrimici),
    sonGorulme: yas == null ? null : yas + gecen,
    olcumMs: olcum ? olcum.alindiMs - (yas ?? 0) * 1000 : null,
  };
}

export interface NabizBellek {
  durum: DurumCevabi | null;
  yuz: YuzDilim | null;
  olcum?: CanliOlcum | null;
  /** Arka arkaya kaç nabız isteği zaman aşımına uğradı ya da köprüye ulaşamadı. */
  hataSayisi?: number;
}

/**
 * Tek bir takılan istek (hotspot bir an duraksadığında) robotu çevrimdışı göstermesin.
 * Daha önce sağlıklı bir durum varken, ancak bu kadar ardışık ağ hatasından sonra çevrimdışına düşülür.
 */
export const CEVRIMDISI_ESIK = 3;

export function nabizIstegiAcik(kapi: NabizKapisi): boolean {
  return kapi.eslestirilmis && kapi.onPlan && !kapi.ornekMod;
}

export function yuzDilimi(durum: RobotDurumu | undefined, cevrimici: boolean): YuzDilim {
  return { durum, cevrimici: Boolean(cevrimici) };
}

export function anlikSec(onceki: YuzDilim | null, gelen: YuzDilim): YuzDilim {
  if (!onceki) return gelen;
  const eski = yuzModeli(onceki.durum, onceki.cevrimici);
  const yeni = yuzModeli(gelen.durum, gelen.cevrimici);
  if (eski.stil === yeni.stil && onceki.cevrimici === gelen.cevrimici) return onceki;
  return gelen;
}

function sayacAnahtari(sayaclar: Sayac[] | undefined): string {
  if (!sayaclar || sayaclar.length === 0) return '';
  return sayaclar
    .map((s) => `${s.tur}:${s.evre ?? ''}:${s.kalan_sn}:${s.tur_no ?? ''}:${s.tur_sayisi ?? ''}`)
    .join(';');
}

function bayrak(deger: boolean | undefined): '1' | '0' {
  return deger ? '1' : '0';
}

/**
 * Köprü m, e ve sıcaklığı iki ondalıkla gönderiyor; ekranda tam sayı görünüyor.
 * Ham değerle karşılaştırınca neredeyse her nabız "yeni" sayılıp bütün sekmeler her saniye yeniden çiziliyordu.
 */
function yuvarla(deger: number | null | undefined): number | null | undefined {
  if (typeof deger !== 'number' || !Number.isFinite(deger)) return deger;
  return Math.round(deger);
}

/** Sallanma 0–2 g. Yüzde birlik fark ekranı yeniler, küsurat titremesi yenilemez. */
function yuvarlaYuzde(deger: number | null | undefined): number | null | undefined {
  if (typeof deger !== 'number' || !Number.isFinite(deger)) return deger;
  return Math.round(deger * 100) / 100;
}

/** Ekranın okuduğu alanlar. Yığın gibi görünmeyen alanlar yüzü veya halkaları etkilemez. */
export function durumSec(onceki: DurumCevabi | null, gelen: DurumCevabi): DurumCevabi {
  if (!onceki) return gelen;
  const x = onceki.robot;
  const y = gelen.robot;
  const ayni = x.durum === y.durum
    && onceki.sohbet_surum === gelen.sohbet_surum
    && Boolean(x.cevrimici) === Boolean(y.cevrimici)
    && yuvarla(x.m) === yuvarla(y.m)
    && yuvarla(x.e) === yuvarla(y.e)
    && yuvarla(x.s) === yuvarla(y.s)
    && yuvarlaYuzde(x.h) === yuvarlaYuzde(y.h)
    // İlgisizlik saniyesi her nabızda artar. Bu nesneyi okuyan hiçbir ekran onu göstermez
    // (Beyin, Deney ve Durum canlı ölçümü useOlcum'dan alır), tek başına bütün sekmeleri çizdirmesin.
    && (x.kurallar ?? null) === (y.kurallar ?? null)
    && (x.surum ?? '') === (y.surum ?? '')
    && yuvarla(x.sicaklik) === yuvarla(y.sicaklik)
    && x.ses === y.ses
    && bayrak(x.sohbet) === bayrak(y.sohbet)
    && bayrak(x.hmm) === bayrak(y.hmm)
    && bayrak(x.yazi) === bayrak(y.yazi)
    && bayrak(x.hareket) === bayrak(y.hareket)
    && x.alkis === y.alkis
    && x.canli === y.canli
    && x.gece === y.gece
    && x.gece_kisik === y.gece_kisik
    && x.kalici_alarm === y.kalici_alarm
    && x.uzak_melodi === y.uzak_melodi
    && x.ilk_yanit_ms === y.ilk_yanit_ms
    && x.kopru_durum === y.kopru_durum
    && bayrak(x.cevrimdisi) === bayrak(y.cevrimdisi)
    && x.uyku_sn === y.uyku_sn
    && onceki.kopru?.surum === gelen.kopru?.surum
    && bayrak(onceki.kopru?.openai) === bayrak(gelen.kopru?.openai)
    && onceki.kopru?.gunluk_istek === gelen.kopru?.gunluk_istek
    && onceki.kopru?.gunluk_sinir === gelen.kopru?.gunluk_sinir
    && sayacAnahtari(x.sayaclar) === sayacAnahtari(y.sayaclar);
  return ayni ? onceki : gelen;
}

function yuzuDusur(hata: unknown): boolean {
  return hata instanceof ApiHatasi
    && (hata.tur === 'zaman_asimi' || hata.tur === 'baglanti' || hata.tur === 'cevrimdisi' || hata.tur === 'anahtar');
}

function cevrimdisiYap(onceki: DurumCevabi | null): DurumCevabi | null {
  if (!onceki) return null;
  if (!onceki.robot.cevrimici) return onceki;
  return { ...onceki, robot: { ...onceki.robot, cevrimici: false } };
}

export function nabizBirlestir(
  onceki: NabizBellek,
  gelen: { ok: true; durum: DurumCevabi } | { ok: false; hata: unknown },
): NabizBellek & { hata: string | null } {
  if (!gelen.ok) {
    const agHatasi = gelen.hata instanceof ApiHatasi
      && (gelen.hata.tur === 'zaman_asimi' || gelen.hata.tur === 'baglanti');
    const hataSayisi = agHatasi ? (onceki.hataSayisi ?? 0) + 1 : 0;
    if (agHatasi && onceki.durum?.robot.cevrimici && hataSayisi < CEVRIMDISI_ESIK) {
      // Tek takılma: son sağlıklı durumu ve ölçümü koru, kırmızı yazı da gösterme.
      return { durum: onceki.durum, yuz: onceki.yuz, olcum: onceki.olcum ?? null, hata: null, hataSayisi };
    }
    const durum = yuzuDusur(gelen.hata) ? cevrimdisiYap(onceki.durum) : onceki.durum;
    const yuz = anlikSec(onceki.yuz, yuzDilimi(durum?.robot.durum, Boolean(durum?.robot.cevrimici)));
    return { durum, yuz, olcum: onceki.olcum ? { ...onceki.olcum, kopruBagli: false } : null, hata: hataYazisi(gelen.hata), hataSayisi };
  }
  const durum = durumSec(onceki.durum, gelen.durum);
  const yuz = anlikSec(onceki.yuz, yuzDilimi(gelen.durum.robot.durum, Boolean(gelen.durum.robot.cevrimici)));
  const hata = gelen.durum.robot.cevrimici ? null : hataYazisi(new ApiHatasi('cevrimdisi', ''));
  return { durum, yuz, olcum: olcumAl(gelen.durum.robot), hata, hataSayisi: 0 };
}

export async function nabizAdimi(
  onceki: NabizBellek,
  kapi: NabizKapisi,
  getir: () => Promise<DurumCevabi>,
): Promise<NabizBellek & { hata: string | null; istendi: boolean }> {
  if (!nabizIstegiAcik(kapi)) return { ...onceki, hata: null, istendi: false };
  try {
    const durum = await getir();
    return { ...nabizBirlestir(onceki, { ok: true, durum }), istendi: true };
  } catch (hata) {
    return { ...nabizBirlestir(onceki, { ok: false, hata }), istendi: true };
  }
}
