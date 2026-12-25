import { adresiNormalizeEt, GirdiHatasi } from './istasyon';
import type {
  Alarm,
  BaglantiBilgisi,
  DurumCevabi,
  Istatistik,
  KomutVerisi,
  Profil,
  SohbetCevabi,
  YapilacakMadde,
} from '@/src/types/robot';

export type ApiHataTuru = 'profil_degisti' | 'baglanti' | 'zaman_asimi' | 'anahtar' | 'mesgul' | 'cevrimdisi' | 'sunucu' | 'gecersiz';

export class ApiHatasi extends Error {
  constructor(
    public readonly tur: ApiHataTuru,
    mesaj: string,
    public readonly kod?: number,
    /** İstek köprüye ulaşmış olabilir ama sonucu bilinmiyor; aynı soruyu tekrar göndermek çift cevaba yol açar. */
    public readonly belirsiz = false,
  ) {
    super(mesaj);
    this.name = 'ApiHatasi';
  }
}

interface IstekSecenekleri {
  method?: 'GET' | 'POST' | 'DELETE';
  govde?: unknown;
  /** Ham ses; JSON yerine olduğu gibi gider. */
  ses?: ArrayBuffer;
  zamanAsimiMs?: number;
  deneme?: number;
  sinyal?: AbortSignal;
}

interface TeslimCevabi {
  ok: boolean;
  teslim_id?: string;
}

export type TeslimDurumu = 'bekliyor' | 'uygulandi' | 'reddedildi' | 'zaman_asimi';
type TeslimBildirimi = (durum: TeslimDurumu) => void;

export class PitircikApi {
  readonly adres: string;
  private readonly anahtar: string;
  private oturumSinyali?: AbortSignal;

  constructor(baglanti: BaglantiBilgisi) {
    this.adres = adresiNormalizeEt(baglanti.adres);
    this.anahtar = baglanti.anahtar;
  }

  oturumSinyaliniAyarla(sinyal: AbortSignal) {
    this.oturumSinyali = sinyal;
  }

  private async teslimliIstek<T extends TeslimCevabi>(
    yol: string, govde: unknown, sinyal = this.oturumSinyali, bildir?: TeslimBildirimi,
  ) {
    let cevap: T;
    try {
      cevap = await this.istek<T>(yol, { method: 'POST', govde, deneme: 0, sinyal });
    } catch (hata) {
      // Zaman aşımında istek köprüye varmış olabilir.
      if (hata instanceof ApiHatasi && hata.tur === 'zaman_asimi' && !sinyal?.aborted) {
        throw new ApiHatasi('zaman_asimi', 'Köprü zamanında cevap vermedi.', hata.kod, true);
      }
      throw hata;
    }
    const kimlik = cevap.teslim_id;
    if (kimlik === undefined) return cevap; // Eski köprü ve firmware.
    if (!/^[0-9a-f]{16}$/.test(kimlik)) throw new ApiHatasi('gecersiz', 'Köprü geçersiz komut kimliği döndürdü.');
    bildir?.('bekliyor');
    const denetleyici = new AbortController();
    const iptal = () => denetleyici.abort();
    const zaman = setTimeout(iptal, 32_000);
    sinyal?.addEventListener('abort', iptal, { once: true });
    if (sinyal?.aborted) iptal();
    try {
      while (!denetleyici.signal.aborted) {
        try {
          const sonuc = await this.istek<{ durum: string }>(`/uygulama/teslim/${kimlik}`, {
            deneme: 0, sinyal: denetleyici.signal,
          });
          if (denetleyici.signal.aborted) break;
          if (sonuc.durum === 'uygulandi') {
            bildir?.('uygulandi');
            return cevap;
          }
          if (sonuc.durum === 'reddedildi') {
            bildir?.('reddedildi');
            throw new ApiHatasi('gecersiz', 'Pıtırcık komutu uygulayamadı.');
          }
          if (sonuc.durum !== 'bekliyor') break;
        } catch (hata) {
          if (!(hata instanceof ApiHatasi) || !['baglanti', 'zaman_asimi', 'sunucu'].includes(hata.tur)) throw hata;
          if (hata.kod === 404) break;
        }
        if (!denetleyici.signal.aborted) await new Promise((resolve) => setTimeout(resolve, 500));
      }
      if (!sinyal?.aborted) bildir?.('zaman_asimi');
      throw new ApiHatasi('gecersiz', sinyal?.aborted
        ? 'Bağlantı değişti, komutun sonucu doğrulanamadı.'
        : 'Komut için Pıtırcık’tan onay alınamadı.', undefined, true);
    } finally {
      clearTimeout(zaman);
      sinyal?.removeEventListener('abort', iptal);
    }
  }

  async istek<T>(yol: string, secenek: IstekSecenekleri = {}): Promise<T> {
    const deneme = secenek.deneme ?? 1;
    let sonHata: unknown;
    for (let n = 0; n <= deneme; n++) {
      const denetleyici = new AbortController();
      const disSinyal = secenek.sinyal;
      const iptal = () => denetleyici.abort();
      disSinyal?.addEventListener('abort', iptal, { once: true });
      const zaman = setTimeout(
        () => denetleyici.abort(),
        secenek.zamanAsimiMs ?? 4000,
      );
      try {
        if (disSinyal?.aborted) throw new ApiHatasi('zaman_asimi', 'İstek iptal edildi.');
        const yanit = await fetch(`${this.adres}${yol}`, {
          method: secenek.method ?? 'GET',
          headers: {
            Accept: 'application/json',
            'X-Uygulama-Anahtari': this.anahtar,
            ...(secenek.ses ? { 'Content-Type': 'application/octet-stream' } : secenek.govde === undefined ? {} : { 'Content-Type': 'application/json' }),
          },
          body: secenek.ses ?? (secenek.govde === undefined ? undefined : JSON.stringify(secenek.govde)),
          signal: denetleyici.signal,
        });
        const metin = await yanit.text();
        let veri: Record<string, unknown> = {};
        if (metin) {
          try {
            veri = JSON.parse(metin) as Record<string, unknown>;
          } catch {
            throw new ApiHatasi('gecersiz', 'Köprüden geçersiz cevap geldi.', yanit.status);
          }
        }
        if (!yanit.ok) {
          const mesaj = typeof veri.hata === 'string' ? veri.hata : `HTTP ${yanit.status}`;
          if (yol.startsWith('/uygulama/karakter')) {
            if (yanit.status === 409) throw new ApiHatasi('profil_degisti', 'Profil başka bir cihazda değişti veya silindi.', 409);
            if (yanit.status === 503) throw new ApiHatasi('sunucu', 'Köprü profil dosyasına erişemiyor.', 503);
          }
          const tur: ApiHataTuru = yanit.status === 401
            ? 'anahtar'
            : yanit.status === 409
              ? 'mesgul'
              : yanit.status === 503
                ? 'cevrimdisi'
                : yanit.status === 400
                  ? 'gecersiz'
                  : 'sunucu';
          throw new ApiHatasi(tur, mesaj, yanit.status);
        }
        return veri as T;
      } catch (hata) {
        sonHata = hata;
        if (hata instanceof ApiHatasi) {
          if (hata.tur !== 'baglanti' && hata.tur !== 'zaman_asimi' && hata.tur !== 'sunucu') break;
        } else if (denetleyici.signal.aborted) {
          sonHata = new ApiHatasi('zaman_asimi', 'Köprü zamanında cevap vermedi.');
        } else {
          sonHata = new ApiHatasi('baglanti', 'Köprüye ulaşılamadı.');
        }
        if (n < deneme) await new Promise((resolve) => setTimeout(resolve, 250 * (n + 1)));
      } finally {
        clearTimeout(zaman);
        disSinyal?.removeEventListener('abort', iptal);
      }
    }
    throw sonHata;
  }

  durum(sinyal?: AbortSignal) {
    // Nabız her saniye tekrarlandığı için takılan bir isteği uzun beklemek yerine bir sonrakine geçilir.
    return this.istek<DurumCevabi>('/uygulama/durum', { sinyal, deneme: 0, zamanAsimiMs: 2500 });
  }

  sohbet(sinyal?: AbortSignal) {
    return this.istek<SohbetCevabi>('/uygulama/sohbet?limit=50', { sinyal, deneme: 0 });
  }

  sor(metin: string) {
    return this.teslimliIstek<TeslimCevabi>('/uygulama/sor', { metin });
  }

  /** Telefonda söylenen sesi köprüde yazıya çevirtir. Yeniden denenmez: her istek günlük kotadan düşer. */
  async duy(ses: ArrayBuffer, sinyal = this.oturumSinyali): Promise<string> {
    try {
      const { metin } = await this.istek<{ metin?: unknown }>('/uygulama/duy', { method: 'POST', ses, deneme: 0, zamanAsimiMs: 20_000, sinyal });
      if (typeof metin === 'string') return metin;
    } catch (hata) {
      if (sinyal?.aborted) throw new ApiHatasi('gecersiz', 'Bağlantı değişti, soru gönderilmedi.');
      if (hata instanceof ApiHatasi && hata.kod === 404) throw new ApiHatasi('gecersiz', 'Bu köprü sesi yazıya çeviremiyor. Köprüyü güncelle.', 404);
      throw hata;
    }
    throw new ApiHatasi('gecersiz', 'Köprüden geçersiz cevap geldi.');
  }

  soyle(metin: string) {
    return this.teslimliIstek<TeslimCevabi>('/uygulama/soyle', { metin });
  }

  komut(ad: string, veri: KomutVerisi = {}, sinyal?: AbortSignal) {
    return this.teslimliIstek<TeslimCevabi & { nabiz_sira?: number }>('/uygulama/komut', { ...veri, ad }, sinyal);
  }

  sayac(veri: KomutVerisi, bildir?: TeslimBildirimi) {
    return this.teslimliIstek<TeslimCevabi & { eylem?: unknown }>('/uygulama/sayac', veri, undefined, bildir);
  }

  oyun(veri: KomutVerisi, bildir?: TeslimBildirimi) {
    return this.teslimliIstek<TeslimCevabi & { sonuc: Record<string, unknown> }>('/uygulama/oyun', veri, undefined, bildir);
  }

  melodi(ad: 'neseli' | 'dogum_gunu' | 'kucuk_yildiz' | 'ninni', bildir?: TeslimBildirimi) {
    return this.teslimliIstek<TeslimCevabi>('/uygulama/melodi', { ad }, undefined, bildir);
  }

  alarmlar(sinyal = this.oturumSinyali) {
    return this.istek<{ alarmlar: Alarm[] }>('/uygulama/alarmlar', { deneme: 0, sinyal });
  }

  alarmKur(saat: string, herGun: boolean) {
    return this.istek<{ alarm: Alarm }>('/uygulama/alarmlar', {
      method: 'POST', govde: { saat, her_gun: herGun }, deneme: 0, sinyal: this.oturumSinyali,
    });
  }

  alarmIptal(id: number) {
    return this.istek<{ alarm: Alarm }>('/uygulama/alarmlar/' + id, {
      method: 'DELETE', deneme: 0, sinyal: this.oturumSinyali,
    });
  }

  yapilacaklar(sinyal = this.oturumSinyali) {
    return this.istek<{ maddeler: YapilacakMadde[]; sayi: number }>('/uygulama/yapilacaklar', { deneme: 0, sinyal });
  }

  yapilacakEkle(metin: string, sinyal = this.oturumSinyali) {
    return this.istek<{ ok: boolean; sayi: number }>('/uygulama/yapilacaklar', {
      method: 'POST', govde: { metin }, deneme: 0, sinyal,
    });
  }

  yapilacakSil(no: number, sinyal = this.oturumSinyali, id?: string) {
    return this.istek<{ ok: boolean; kalan: number }>(`/uygulama/yapilacaklar?${id ? 'id=' + encodeURIComponent(id) : 'no=' + no}`, {
      method: 'DELETE', deneme: 0, sinyal,
    });
  }

  async profil(method: 'GET' | 'POST' | 'DELETE', govde?: Profil) {
    if (method === 'DELETE' && !govde?.revizyon) {
      throw new ApiHatasi('gecersiz', 'Silmek için köprüyü güncelleyip profili yeniden yükle.');
    }
    const ek = method === 'DELETE' ? '?revizyon=' + encodeURIComponent(govde!.revizyon!) : '';
    const sonuc = await this.istek<{ profil: Profil | null }>('/uygulama/karakter' + ek, {
      method, govde: method === 'POST' ? govde : undefined, deneme: 0, sinyal: this.oturumSinyali,
    });
    const p = sonuc?.profil;
    if ((p === null && method !== 'POST') || (method !== 'DELETE' && p && typeof p.ad === 'string'
      && typeof p.favori === 'string' && typeof p.uyku === 'boolean' && typeof p.otonom === 'boolean'
      && (p.revizyon === undefined || typeof p.revizyon === 'string'))) return sonuc;
    throw new ApiHatasi('gecersiz', 'Köprüden geçerli bir profil yanıtı alınamadı.');
  }

  istatistik(sinyal = this.oturumSinyali) {
    return this.istek<Istatistik>('/uygulama/istatistik', { deneme: 0, sinyal });
  }
}

export function hataYazisi(hata: unknown): string {
  if (hata instanceof ApiHatasi) {
    if (hata.tur === 'anahtar') return 'Eşleştirme anahtarı geçersiz. Yeniden eşleştir.';
    if (hata.tur === 'mesgul') return 'Pıtırcık şu an meşgul. Biraz bekle.';
    if (hata.tur === 'cevrimdisi') return 'Pıtırcık çevrimdışı.';
    if (hata.tur === 'zaman_asimi') return 'Köprü zamanında cevap vermedi.';
    if (hata.tur === 'baglanti') return 'Köprüye ulaşılamadı.';
    return hata.message;
  }
  if (hata instanceof GirdiHatasi) return hata.message;
  return 'Beklenmeyen bir hata oluştu.';
}
