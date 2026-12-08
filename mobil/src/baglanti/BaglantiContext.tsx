import { AppState } from 'react-native';
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';

import { PitircikApi, hataYazisi } from '@/src/api/istemci';
import { baglantiKaydet, baglantiOku, baglantiSil } from './depo';
import { ornekDurum } from '@/src/veri/ornek';
import type { BaglantiBilgisi, DurumCevabi } from '@/src/types/robot';

interface BaglantiDeger {
  durum: DurumCevabi | null;
  baglanti: BaglantiBilgisi | null;
  ornekMod: boolean;
  hata: string | null;
  ornekDegistir: () => void;
  ornekSec: (acik: boolean) => void;
  eslestir: (bilgi: BaglantiBilgisi) => Promise<void>;
  baglantiyiKes: () => Promise<void>;
  yenile: () => Promise<void>;
}

const BaglantiContext = createContext<BaglantiDeger | null>(null);

export function BaglantiSaglayici({ children }: { children: React.ReactNode }) {
  const [baglanti, setBaglanti] = useState<BaglantiBilgisi | null>(null);
  const [durum, setDurum] = useState<DurumCevabi | null>(null);
  const [ornekMod, setOrnekMod] = useState(false);
  const [ornekAdim, setOrnekAdim] = useState(0);
  const [hata, setHata] = useState<string | null>(null);
  const api = useMemo(() => (baglanti ? new PitircikApi(baglanti) : null), [baglanti]);
  const canli = useRef(true);

  const yenile = useCallback(async () => {
    if (!api || AppState.currentState !== 'active') return;
    try {
      const yeni = await api.durum();
      if (canli.current) {
        setDurum(yeni);
        setHata(null);
      }
    } catch (e) {
      if (canli.current) setHata(hataYazisi(e));
    } finally {
      // Bir sonraki nabız bir saniye sonra yenilenir.
    }
  }, [api]);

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
    if (!api || ornekMod) return;
    const zaman = setInterval(yenile, 1000);
    const ilkIstek = setTimeout(yenile, 0);
    const abone = AppState.addEventListener('change', (yeni) => {
      if (yeni === 'active') yenile();
    });
    return () => {
      clearTimeout(ilkIstek);
      clearInterval(zaman);
      abone.remove();
    };
  }, [api, ornekMod, yenile]);

  const eslestir = useCallback(async (bilgi: BaglantiBilgisi) => {
    const apiYeni = new PitircikApi(bilgi);
    const yeni = await apiYeni.durum();
    await baglantiKaydet(bilgi);
    setOrnekMod(false);
    setBaglanti(bilgi);
    setDurum(yeni);
    setHata(null);
  }, []);

  const baglantiyiKes = useCallback(async () => {
    await baglantiSil();
    setBaglanti(null);
    setDurum(null);
    setHata(null);
  }, []);

  const deger = useMemo<BaglantiDeger>(() => ({
    durum: ornekMod ? ornekDurum(ornekAdim) : durum,
    baglanti,
    ornekMod,
    hata,
    ornekDegistir: () => setOrnekAdim((n) => n + 1),
    ornekSec: setOrnekMod,
    eslestir,
    baglantiyiKes,
    yenile,
  }), [baglanti, baglantiyiKes, durum, eslestir, hata, ornekAdim, ornekMod, yenile]);

  return <BaglantiContext.Provider value={deger}>{children}</BaglantiContext.Provider>;
}

export function useBaglanti() {
  const deger = useContext(BaglantiContext);
  if (!deger) throw new Error('useBaglanti, BaglantiSaglayici içinde kullanılmalı.');
  return deger;
}
