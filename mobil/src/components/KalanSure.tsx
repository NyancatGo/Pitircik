import { useEffect, useState } from 'react';
import { Text, type StyleProp, type TextStyle } from 'react-native';

import { sayacYazisi } from '@/src/veri/ornek';

/**
 * Robotun gönderdiği kalan süre nabızla (yaklaşık saniyede bir) gelir; iki nabız arası hep aynı
 * saniyeye denk gelmediği için sayaç bazen bir saniye takılıp sonra iki saniye atlıyordu.
 * Yeni değer gelene kadar telefon saatiyle geri sayar; her yeni değerde robota yeniden eşitlenir.
 */
export function kalanGoster(kalanSn: number, alindiMs: number, simdiMs: number): number {
  const gecen = Math.floor(Math.max(0, simdiMs - alindiMs) / 1000);
  return Math.max(0, kalanSn - gecen);
}

export default function KalanSure({ kalanSn, style }: { kalanSn: number; style?: StyleProp<TextStyle> }) {
  const [tik, setTik] = useState<{ kalanSn: number; deger: number } | null>(null);
  useEffect(() => {
    const alindi = Date.now();
    const zaman = setInterval(() => {
      const deger = kalanGoster(kalanSn, alindi, Date.now());
      // Saniye değişmediyse aynı nesne: yeniden çizim yok.
      setTik((onceki) => (onceki && onceki.kalanSn === kalanSn && onceki.deger === deger ? onceki : { kalanSn, deger }));
    }, 250);
    return () => clearInterval(zaman);
  }, [kalanSn]);
  // Yeni değer gelince ilk tike kadar robotun gönderdiği değer olduğu gibi görünür.
  const gosterilen = tik && tik.kalanSn === kalanSn ? tik.deger : kalanSn;
  return <Text style={style}>{sayacYazisi(gosterilen)}</Text>;
}
