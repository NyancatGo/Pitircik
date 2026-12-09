import { AppState } from 'react-native';
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';

import { PitircikApi } from '@/src/api/istemci';
import { NABIZ_ARALIK_MS, nabizAdimi, nabizIstegiAcik, yuzDilimi, type YuzDilim } from './nabiz';
import { baglantiKaydet, baglantiOku, baglantiSil } from './depo';
import { ornekDurum, ORNEK_ISTATISTIK, ORNEK_SOHBET, ORNEK_YAPILACAKLAR } from '@/src/veri/ornek';
import type { BaglantiBilgisi, DurumCevabi, Istatistik, Robot, RobotDurumu, SohbetCevabi, YapilacakMadde } from '@/src/types/robot';

const YUZ_DURUM: Record<string, RobotDurumu> = {
  happy: 'HAPPY', sad: 'SAD', surprised: 'SURPRISED', dizzy: 'DIZZY',
  listening: 'LISTENING', thinking: 'THINKING', sleepy: 'SLEEPY', idle: 'IDLE',
};

/** Köprüye giden ayarı ekrana aynı adla yansıt. `yuz` durum olur, `uyku` uyku_sn. */
function komutYansit(robot: Robot, ad: string, deger: unknown): Robot {
  if (ad === 'ses' && typeof deger === 'number') return { ...robot, ses: deger };
  if (ad === 'uyku' && typeof deger === 'number') return { ...robot, uyku_sn: deger };
  if (ad === 'cevrimdisi' && typeof deger === 'boolean') return { ...robot, cevrimdisi: deger };
  if ((ad === 'sohbet' || ad === 'hmm' || ad === 'yazi' || ad === 'hareket') && typeof deger === 'boolean') {
    return { ...robot, [ad]: deger };
  }
  if (ad === 'yuz' && typeof deger === 'string' && YUZ_DURUM[deger]) {
    return { ...robot, durum: YUZ_DURUM[deger] };
  }
  return robot;
}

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
  sohbetYenile: () => Promise<void>;
  sorGonder: (metin: string) => Promise<void>;
  soyleGonder: (metin: string) => Promise<void>;
  komutGonder: (ad: string, veri?: Record<string, unknown>) => Promise<void>;
  yapilacaklar: YapilacakMadde[];
  yapilacakYenile: () => Promise<void>;
  yapilacakEkle: (metin: string) => Promise<void>;
  yapilacakSil: (no: number) => Promise<void>;
  istatistik: Istatistik | null;
  istatistikYenile: () => Promise<void>;
}

const BaglantiContext = createContext<BaglantiDeger | null>(null);

export function BaglantiSaglayici({ children }: { children: React.ReactNode }) {
  const [baglanti, setBaglanti] = useState<BaglantiBilgisi | null>(null);
  const [durum, setDurum] = useState<DurumCevabi | null>(null);
  const [yuz, setYuz] = useState<YuzDilim | null>(null);
  const [ornekMod, setOrnekMod] = useState(false);
  const [ornekAdim, setOrnekAdim] = useState(0);
  const [hata, setHata] = useState<string | null>(null);
  const [sohbet, setSohbet] = useState<SohbetCevabi>(ORNEK_SOHBET);
  const [yapilacaklar, setYapilacaklar] = useState<YapilacakMadde[]>(ORNEK_YAPILACAKLAR);
  const [istatistik, setIstatistik] = useState<Istatistik | null>(ORNEK_ISTATISTIK);
  const [kuyruk, setKuyruk] = useState(Promise.resolve());
  const [uygulamaAktif, setUygulamaAktif] = useState(AppState.currentState === 'active');
  const api = useMemo(() => (baglanti ? new PitircikApi(baglanti) : null), [baglanti]);
  const canli = useRef(true);
  const durumRef = useRef<DurumCevabi | null>(null);
  const yuzRef = useRef<YuzDilim | null>(null);
  const suruyor = useRef(false);
  useEffect(() => {
    durumRef.current = durum;
    yuzRef.current = yuz;
  }, [durum, yuz]);

  const sonNabizMs = useRef(0);
  const yenile = useCallback(async () => {
    const simdi = Date.now();
    if (suruyor.current || simdi - sonNabizMs.current < 900) return;
    sonNabizMs.current = simdi;
    suruyor.current = true;
    try {
      const sonuc = await nabizAdimi(
        { durum: durumRef.current, yuz: yuzRef.current },
        {
          eslestirilmis: api !== null,
          onPlan: uygulamaAktif && AppState.currentState === 'active',
          ornekMod,
        },
        () => api ? api.durum() : Promise.reject(new Error('eslesme yok')),
      );
      if (!sonuc.istendi || !canli.current) return;
      setDurum(sonuc.durum);
      setYuz(sonuc.yuz);
      setHata(sonuc.hata);
    } finally {
      suruyor.current = false;
    }
  }, [api, ornekMod, uygulamaAktif]);

  useEffect(() => {
    const abone = AppState.addEventListener('change', (yeni) => {
      setUygulamaAktif(yeni === 'active');
    });
    return () => abone.remove();
  }, []);

  useEffect(() => {
    canli.current = true;
    baglantiOku()
      .then((kayit) => {
        if (kayit && canli.current) setBaglanti(kayit);
      })
      .catch(() => {
        if (canli.current) setHata('Kayıtlı bağlantı okunamadı.');
      });
    return () => {
      canli.current = false;
    };
  }, []);

  useEffect(() => {
    if (!nabizIstegiAcik({ eslestirilmis: api !== null, onPlan: uygulamaAktif, ornekMod })) return;
    const zaman = setInterval(() => { void yenile(); }, NABIZ_ARALIK_MS);
    const ilkIstek = setTimeout(() => { void yenile(); }, 0);
    return () => {
      clearTimeout(ilkIstek);
      clearInterval(zaman);
    };
  }, [api, ornekMod, uygulamaAktif, yenile]);

  const eslestir = useCallback(async (bilgi: BaglantiBilgisi) => {
    const apiYeni = new PitircikApi(bilgi);
    const yeni = await apiYeni.durum();
    await baglantiKaydet(bilgi);
    setOrnekMod(false);
    setBaglanti(bilgi);
    setDurum(yeni);
    setYuz(yuzDilimi(yeni.robot.durum, Boolean(yeni.robot.cevrimici)));
    setHata(null);
  }, []);

  const baglantiyiKes = useCallback(async () => {
    await baglantiSil();
    setBaglanti(null);
    setDurum(null);
    setYuz(null);
    setHata(null);
  }, []);

  const sohbetYenile = useCallback(async () => {
    if (!api || ornekMod) return;
    setSohbet(await api.sohbet());
  }, [api, ornekMod]);

  const yapilacakYenile = useCallback(async () => {
    if (!api || ornekMod) return;
    const cevap = await api.yapilacaklar();
    setYapilacaklar(cevap.maddeler);
  }, [api, ornekMod]);

  const istatistikYenile = useCallback(async () => {
    if (!api || ornekMod) return;
    setIstatistik(await api.istatistik());
  }, [api, ornekMod]);

  const sorGonder = useCallback(async (metin: string) => {
    if (ornekMod || !api) {
      setSohbet((onceki) => ({
        sohbet_surum: onceki.sohbet_surum + 1,
        turlar: [...onceki.turlar, {
          zaman: new Date().toISOString(), duyulan: metin,
          cevap: 'Bunu örnek modda yanıtlıyorum. Gerçek bağlantıda mevcut soru yolu kullanılır.',
          duygu: 'mutlu', jest: 'yok', sureler: {},
        }],
      }));
      return;
    }
    await api.sor(metin);
    await sohbetYenile();
  }, [api, ornekMod, sohbetYenile]);

  const soyleGonder = useCallback(async (metin: string) => {
    if (!ornekMod && api) await api.soyle(metin);
  }, [api, ornekMod]);

  const komutGonder = useCallback(async (ad: string, veri: Record<string, unknown> = {}) => {
    if (ornekMod || !api) return;
    const onceki = durum;
    const islem = kuyruk.then(async () => {
      try {
        await api.komut(ad, veri);
        if (canli.current) {
          setDurum((suAnki) => suAnki ? { ...suAnki, robot: komutYansit(suAnki.robot, ad, veri.deger) } : suAnki);
        }
      } catch (e) {
        if (canli.current) setDurum(onceki);
        throw e;
      }
    });
    setKuyruk(islem.catch(() => undefined));
    await islem;
  }, [api, durum, kuyruk, ornekMod]);

  const yapilacakEkle = useCallback(async (metin: string) => {
    if (ornekMod || !api) {
      setYapilacaklar((onceki) => [...onceki, {
        no: Math.max(0, ...onceki.map((m) => m.no)) + 1,
        metin, tarih: new Date().toISOString().slice(0, 10),
      }]);
      return;
    }
    await api.yapilacakEkle(metin);
    await yapilacakYenile();
  }, [api, ornekMod, yapilacakYenile]);

  const yapilacakSil = useCallback(async (no: number) => {
    if (ornekMod || !api) {
      setYapilacaklar((onceki) => onceki.filter((m) => m.no !== no));
      return;
    }
    await api.yapilacakSil(no);
    await yapilacakYenile();
  }, [api, ornekMod, yapilacakYenile]);

  const deger = useMemo<BaglantiDeger>(() => ({
    api,
    durum: ornekMod ? ornekDurum(ornekAdim) : durum,
    yuz,
    baglanti,
    ornekMod,
    hata,
    ornekDegistir: () => setOrnekAdim((n) => n + 1),
    ornekSec: setOrnekMod,
    eslestir,
    baglantiyiKes,
    yenile,
    sohbet: ornekMod ? sohbet : sohbet,
    sohbetYenile,
    sorGonder,
    soyleGonder,
    komutGonder,
    yapilacaklar,
    yapilacakYenile,
    yapilacakEkle,
    yapilacakSil,
    istatistik,
    istatistikYenile,
  }), [api, baglanti, baglantiyiKes, durum, eslestir, hata, istatistik, istatistikYenile, komutGonder, ornekAdim, ornekMod, sohbet, sohbetYenile, sorGonder, soyleGonder, yapilacakEkle, yapilacakSil, yapilacakYenile, yapilacaklar, yenile, yuz]);

  return <BaglantiContext.Provider value={deger}>{children}</BaglantiContext.Provider>;
}

export function useBaglanti() {
  const deger = useContext(BaglantiContext);
  if (!deger) throw new Error('useBaglanti, BaglantiSaglayici içinde kullanılmalı.');
  return deger;
}
