import { AppState } from 'react-native';
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';

import { ApiHatasi, PitircikApi } from '@/src/api/istemci';
import { NABIZ_ARALIK_MS, ayarOnayiBekle, komutAyari, nabizAdimi, nabizIstegiAcik, olcumAl, olcumDurumu, yuzDilimi, type AyarDegisikligi, type CanliOlcum, type YuzDilim } from './nabiz';
import { baglantiKaydet, baglantiOku, baglantiSil } from './depo';
import { ornekDurum, ORNEK_ISTATISTIK, ORNEK_SOHBET, ORNEK_YAPILACAKLAR } from '@/src/veri/ornek';
import type { BaglantiBilgisi, DurumCevabi, Istatistik, SohbetCevabi, YapilacakMadde } from '@/src/types/robot';

interface BaglantiDeger {
  api: PitircikApi | null;
  durum: DurumCevabi | null;
  yuz: YuzDilim | null;
  baglanti: BaglantiBilgisi | null;
  ornekMod: boolean;
  hata: string | null;
  ornekDegistir: () => void;
  ornekSec: (acik: boolean) => void;
  eslestir: (bilgi: BaglantiBilgisi) => Promise<void>;
  baglantiyiKes: () => Promise<void>;
  yenile: () => Promise<void>;
  sohbet: SohbetCevabi;
  sohbetYenile: (sinyal: AbortSignal) => Promise<void>;
  sorGonder: (metin: string) => Promise<void>;
  soyleGonder: (metin: string) => Promise<void>;
  sesiYaz: (ses: ArrayBuffer) => Promise<string>;
  komutGonder: (ad: string, veri?: Record<string, unknown>) => Promise<void>;
  yapilacaklar: YapilacakMadde[];
  yapilacakYenile: () => Promise<void>;
  yapilacakEkle: (metin: string) => Promise<void>;
  yapilacakSil: (no: number, id?: string) => Promise<void>;
  istatistik: Istatistik | null;
  istatistikYenile: () => Promise<void>;
  /** Kayıtlı eşleşme okundu ve (eşleşme varsa) ilk durum geldi ya da süre doldu: açılış ekranı kapanabilir. */
  acilisHazir: boolean;
}

// Açılış ekranı ilk durumu en fazla bu kadar bekler; köprü yoksa uygulama yine açılır.
const ACILIS_BEKLEME_MS = 1500;

const BaglantiContext = createContext<BaglantiDeger | null>(null);
const OlcumContext = createContext<CanliOlcum | null>(null);

export function useOlcum() {
  const olcum = useContext(OlcumContext);
  const { durum, ornekMod } = useBaglanti();
  const [simdi, setSimdi] = useState(Date.now);
  useEffect(() => {
    if (ornekMod) return;
    const zaman = setInterval(() => setSimdi(Date.now()), NABIZ_ARALIK_MS);
    return () => clearInterval(zaman);
  }, [ornekMod]);
  const guncel = olcumDurumu(olcum, simdi);
  return ornekMod
    ? { robot: durum?.robot, kopruBagli: false, canli: false, olcumMs: null, sonGorulme: durum?.robot.son_gorulme_sn, alindiMs: null }
    : { ...guncel, robot: olcum?.robot, alindiMs: olcum?.alindiMs };
}

const BOS_SOHBET: SohbetCevabi = { sohbet_surum: 0, turlar: [] };

export function BaglantiSaglayici({ children }: { children: React.ReactNode }) {
  const [baglanti, setBaglanti] = useState<BaglantiBilgisi | null>(null);
  const [durum, setDurum] = useState<DurumCevabi | null>(null);
  const [yuz, setYuz] = useState<YuzDilim | null>(null);
  const [olcum, setOlcum] = useState<CanliOlcum | null>(null);
  const [ornekMod, setOrnekMod] = useState(false);
  const [ornekAdim, setOrnekAdim] = useState(0);
  const [hata, setHata] = useState<string | null>(null);
  const [sohbet, setSohbet] = useState<SohbetCevabi>(BOS_SOHBET);
  const [ornekSohbet, setOrnekSohbet] = useState<SohbetCevabi>(ORNEK_SOHBET);
  const [yapilacaklar, setYapilacaklar] = useState<YapilacakMadde[]>([]);
  const [ornekYapilacaklar, setOrnekYapilacaklar] = useState(ORNEK_YAPILACAKLAR);
  const [istatistik, setIstatistik] = useState<Istatistik | null>(null);
  const [bekleyenAyar, setBekleyenAyar] = useState<AyarDegisikligi | null>(null);
  const [uygulamaAktif, setUygulamaAktif] = useState(AppState.currentState === 'active');
  const [kayitOkundu, setKayitOkundu] = useState(false);
  const [acilisSuresiDoldu, setAcilisSuresiDoldu] = useState(false);
  const canli = useRef(true);
  const durumRef = useRef<DurumCevabi | null>(null);
  const yuzRef = useRef<YuzDilim | null>(null);
  const olcumRef = useRef<CanliOlcum | null>(null);
  const olcumGuncelle = useCallback((yeni: CanliOlcum | null) => {
    olcumRef.current = yeni;
    setOlcum(yeni);
  }, []);
  const nabizHataSayisi = useRef(0);
  const nabizSinyali = useRef<AbortSignal | null>(null);
  const sonNabizMs = useRef(0);
  const kuyruk = useRef(Promise.resolve());
  const oturum = useRef<AbortController | null>(null);
  const api = useMemo(() => (baglanti ? new PitircikApi(baglanti) : null), [baglanti]);
  const durumNesli = useRef(0);
  const baglantiNesli = useRef(0);
  const baglantiYazmaKuyrugu = useRef(Promise.resolve());

  // Oturum yalnız bağlantı ya da örnek mod değişince yenilenir. Uygulama bir an arka plana gidince
  // (bildirim çekmesi, ekran kilidi) uçuştaki soru ve komutlar iptal edilmez; yalnız nabız durur.
  // Eskiden burada iptal edilen soru yazma kutusuna geri konuyor, tekrar gönderilince robot iki kez cevap veriyordu.
  useEffect(() => {
    const denetleyici = new AbortController();
    oturum.current = denetleyici;
    sonNabizMs.current = 0;
    nabizHataSayisi.current = 0;
    api?.oturumSinyaliniAyarla(denetleyici.signal);
    return () => denetleyici.abort();
  }, [api, ornekMod]);

  useEffect(() => {
    durumRef.current = durum;
    yuzRef.current = yuz;
  }, [durum, yuz]);

  const yenile = useCallback(async () => {
    const sinyal = oturum.current?.signal;
    const simdi = Date.now();
    if (!api || !sinyal || sinyal.aborted || nabizSinyali.current === sinyal || simdi - sonNabizMs.current < 900) return;
    const nesil = durumNesli.current;
    sonNabizMs.current = simdi;
    nabizSinyali.current = sinyal;
    try {
      const sonuc = await nabizAdimi(
        { durum: durumRef.current, yuz: yuzRef.current, olcum: olcumRef.current, hataSayisi: nabizHataSayisi.current },
        {
          eslestirilmis: api !== null,
          onPlan: uygulamaAktif && AppState.currentState === 'active',
          ornekMod,
        },
        () => api.durum(sinyal),
      );
      if (!sonuc.istendi || !canli.current || sinyal.aborted || nesil !== durumNesli.current) return;
      nabizHataSayisi.current = sonuc.hataSayisi ?? 0;
      setDurum(sonuc.durum);
      setYuz(sonuc.yuz);
      olcumGuncelle(sonuc.olcum ?? null);
      setHata(sonuc.hata);
    } finally {
      if (nabizSinyali.current === sinyal) nabizSinyali.current = null;
    }
  }, [api, ornekMod, uygulamaAktif, olcumGuncelle]);

  useEffect(() => {
    const abone = AppState.addEventListener('change', (yeni) => {
      setUygulamaAktif(yeni === 'active');
    });
    // Soğuk açılışta ilk çizim 'background' okuyup dinleyici kurulmadan 'active' olmuş olabilir;
    // eşitlenmezse nabız hiç başlamaz ve ekran "Robot çevrimdışı"da kalır.
    const esitle = setTimeout(() => setUygulamaAktif(AppState.currentState === 'active'), 0);
    return () => {
      abone.remove();
      clearTimeout(esitle);
    };
  }, []);

  useEffect(() => {
    canli.current = true;
    const nesil = baglantiNesli.current;
    baglantiOku()
      .then((kayit) => {
        if (kayit && canli.current && nesil === baglantiNesli.current) setBaglanti(kayit);
      })
      .catch(() => {
        if (canli.current && nesil === baglantiNesli.current) setHata('Kayıtlı bağlantı okunamadı.');
      })
      .finally(() => {
        if (canli.current) setKayitOkundu(true);
      });
    const sure = setTimeout(() => setAcilisSuresiDoldu(true), ACILIS_BEKLEME_MS);
    return () => {
      canli.current = false;
      clearTimeout(sure);
    };
  }, []);

  useEffect(() => {
    if (!nabizIstegiAcik({ eslestirilmis: api !== null, onPlan: uygulamaAktif, ornekMod })) return;
    // Ön plana dönüşte ilk nabız beklemeden gitsin.
    sonNabizMs.current = 0;
    const zaman = setInterval(() => { void yenile(); }, NABIZ_ARALIK_MS);
    const ilkIstek = setTimeout(() => { void yenile(); }, 0);
    return () => {
      clearTimeout(ilkIstek);
      clearInterval(zaman);
    };
  }, [api, ornekMod, uygulamaAktif, yenile]);

  const baglantiyiUygula = useCallback((nesil: number, bilgi: BaglantiBilgisi | null, yeni: DurumCevabi | null) => {
    const guncel = () => canli.current && nesil === baglantiNesli.current;
    const islem = baglantiYazmaKuyrugu.current.then(async () => {
      if (!guncel()) throw new ApiHatasi('gecersiz', 'Başka bir eşleştirme işlemi başlatıldı.');
      if (bilgi) await baglantiKaydet(bilgi);
      else await baglantiSil();
      // Depoya yazılan bağlantı, sonraki işlem başarısız olsa da etkin kalır.
      if (!canli.current) return;
      oturum.current?.abort();
      if (bilgi) setOrnekMod(false);
      setBaglanti(bilgi);
      setDurum(yeni);
      olcumGuncelle(yeni ? olcumAl(yeni.robot) : null);
      setYuz(yeni ? yuzDilimi(yeni.robot.durum, yeni.robot.cevrimici) : null);
      setSohbet(BOS_SOHBET);
      setYapilacaklar([]);
      setIstatistik(null);
      setBekleyenAyar(null);
      setHata(null);
    });
    baglantiYazmaKuyrugu.current = islem.catch(() => undefined);
    return islem;
  }, [olcumGuncelle]);

  const eslestir = useCallback(async (bilgi: BaglantiBilgisi) => {
    const nesil = ++baglantiNesli.current;
    const yeni = await new PitircikApi(bilgi).durum();
    await baglantiyiUygula(nesil, { ...bilgi }, yeni);
  }, [baglantiyiUygula]);

  const baglantiyiKes = useCallback(() => (
    baglantiyiUygula(++baglantiNesli.current, null, null)
  ), [baglantiyiUygula]);

  const sohbetYenile = useCallback(async (sinyal: AbortSignal) => {
    const baglantiSinyali = oturum.current?.signal;
    if (!api || ornekMod || !uygulamaAktif || !baglantiSinyali || baglantiSinyali.aborted || sinyal.aborted) return;
    const guncel = await api.sohbet(sinyal);
    if (canli.current && !sinyal.aborted && !baglantiSinyali.aborted) setSohbet(guncel);
  }, [api, ornekMod, uygulamaAktif]);

  const yapilacakYenile = useCallback(async () => {
    const sinyal = oturum.current?.signal;
    if (!api || ornekMod || !uygulamaAktif || !sinyal || sinyal.aborted) return;
    try {
      const cevap = await api.yapilacaklar(sinyal);
      if (!sinyal.aborted) setYapilacaklar(cevap.maddeler);
    } catch (e) {
      if (!sinyal.aborted) throw e;
    }
  }, [api, ornekMod, uygulamaAktif]);

  const istatistikYenile = useCallback(async () => {
    const sinyal = oturum.current?.signal;
    if (!api || ornekMod || !uygulamaAktif || !sinyal || sinyal.aborted) return;
    try {
      const cevap = await api.istatistik(sinyal);
      if (!sinyal.aborted) setIstatistik(cevap);
    } catch (e) {
      if (!sinyal.aborted) throw e;
    }
  }, [api, ornekMod, uygulamaAktif]);

  const sorGonder = useCallback(async (metin: string) => {
    if (ornekMod) {
      setOrnekSohbet((onceki) => ({
        sohbet_surum: onceki.sohbet_surum + 1,
        turlar: [...onceki.turlar, {
          zaman: new Date().toISOString(), duyulan: metin,
          cevap: 'Bunu örnek modda yanıtlıyorum. Gerçek bağlantıda mevcut soru yolu kullanılır.',
          duygu: 'mutlu', jest: 'yok', sureler: {},
        }],
      }));
      return;
    }
    if (!api) throw new ApiHatasi('baglanti', 'Köprüye ulaşılamadı.');
    await api.sor(metin);
  }, [api, ornekMod]);

  const soyleGonder = useCallback(async (metin: string) => {
    if (ornekMod) return;
    if (!api) throw new ApiHatasi('baglanti', 'Köprüye ulaşılamadı.');
    await api.soyle(metin);
  }, [api, ornekMod]);

  const sesiYaz = useCallback(async (ses: ArrayBuffer) => {
    if (!api) throw new ApiHatasi('baglanti', 'Köprüye ulaşılamadı.');
    return api.duy(ses);
  }, [api]);

  const komutGonder = useCallback(async (ad: string, veri: Record<string, unknown> = {}) => {
    if (ornekMod) return;
    const sinyal = oturum.current?.signal;
    if (!api || !sinyal) throw new ApiHatasi('baglanti', 'Köprüye ulaşılamadı.');
    const ayar = komutAyari(ad, veri.deger);
    const islem = kuyruk.current.then(async () => {
      if (sinyal.aborted) throw new ApiHatasi('gecersiz', 'Bağlantı değişti, komut gönderilmedi.');
      if (ayar) setBekleyenAyar(ayar);
      try {
        const cevap = await api.komut(ad, veri, sinyal);
        if (ayar) {
          const onay = await ayarOnayiBekle((s) => api.durum(s), ayar, cevap.nabiz_sira, sinyal);
          if (canli.current && !sinyal.aborted) {
            durumNesli.current += 1;
            setDurum(onay);
            olcumGuncelle(olcumAl(onay.robot));
            setHata(null);
            nabizHataSayisi.current = 0;
            setYuz(yuzDilimi(onay.robot.durum, onay.robot.cevrimici));
          }
        }
      } finally {
        if (ayar && canli.current) setBekleyenAyar((bekleyen) => bekleyen === ayar ? null : bekleyen);
      }
    });
    kuyruk.current = islem.catch(() => undefined);
    await islem;
  }, [api, ornekMod, olcumGuncelle]);

  const yapilacakEkle = useCallback(async (metin: string) => {
    if (ornekMod) {
      setOrnekYapilacaklar((onceki) => [...onceki, {
        no: Math.max(0, ...onceki.map((m) => m.no)) + 1,
        metin, tarih: new Date().toISOString().slice(0, 10),
      }]);
      return;
    }
    const sinyal = oturum.current?.signal;
    if (!api || !sinyal || sinyal.aborted) throw new ApiHatasi('baglanti', 'Köprüye ulaşılamadı.');
    await api.yapilacakEkle(metin, sinyal);
    if (!sinyal.aborted) await yapilacakYenile();
  }, [api, ornekMod, yapilacakYenile]);

  const yapilacakSil = useCallback(async (no: number, id?: string) => {
    if (ornekMod) {
      setOrnekYapilacaklar((onceki) => onceki.filter((m) => m.no !== no));
      return;
    }
    const sinyal = oturum.current?.signal;
    if (!api || !sinyal || sinyal.aborted) throw new ApiHatasi('baglanti', 'Köprüye ulaşılamadı.');
    await api.yapilacakSil(no, sinyal, id);
    if (!sinyal.aborted) await yapilacakYenile();
  }, [api, ornekMod, yapilacakYenile]);

  // Açılış ekranı "eşleştirme bekleniyor" / "çevrimdışı" yazısı bir an görünmesin diye ilk durumu bekler.
  const acilisHazir = acilisSuresiDoldu || (kayitOkundu && (!baglanti || durum !== null || hata !== null));

  const deger = useMemo<BaglantiDeger>(() => ({
    api,
    durum: ornekMod ? ornekDurum(ornekAdim) : durum && bekleyenAyar
      ? { ...durum, robot: { ...durum.robot, [bekleyenAyar.alan]: bekleyenAyar.deger } }
      : durum,
    yuz,
    baglanti,
    ornekMod,
    hata: ornekMod ? null : hata,
    ornekDegistir: () => setOrnekAdim((n) => n + 1),
    ornekSec: setOrnekMod,
    eslestir,
    baglantiyiKes,
    yenile,
    sohbet: ornekMod ? ornekSohbet : sohbet,
    sohbetYenile,
    sorGonder,
    soyleGonder,
    sesiYaz,
    komutGonder,
    yapilacaklar: ornekMod ? ornekYapilacaklar : yapilacaklar,
    yapilacakYenile,
    yapilacakEkle,
    yapilacakSil,
    istatistik: ornekMod ? ORNEK_ISTATISTIK : istatistik,
    istatistikYenile,
    acilisHazir,
  }), [acilisHazir, api, baglanti, baglantiyiKes, bekleyenAyar, durum, eslestir, hata, istatistik, istatistikYenile, komutGonder, ornekAdim, ornekMod, ornekSohbet, ornekYapilacaklar, sesiYaz, sohbet, sohbetYenile, sorGonder, soyleGonder, yapilacakEkle, yapilacakSil, yapilacakYenile, yapilacaklar, yenile, yuz]);

  return (
    <BaglantiContext.Provider value={deger}>
      <OlcumContext.Provider value={ornekMod ? null : olcum}>{children}</OlcumContext.Provider>
    </BaglantiContext.Provider>
  );
}

export function useBaglanti() {
  const deger = useContext(BaglantiContext);
  if (!deger) throw new Error('useBaglanti, BaglantiSaglayici içinde kullanılmalı.');
  return deger;
}
