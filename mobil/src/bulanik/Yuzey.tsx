import { useEffect, useMemo, useState } from 'react';
import { Text, View } from 'react-native';
import { useTema } from '../tema/useTema';
import { bulanikHesap } from './motor';
import type { Cikti } from './deney';

export default function Yuzey({ h, c, ters }: { h: number; c: Cikti; ters: boolean }) {
  const t = useTema();
  const [w, boyut] = useState(0);
  const [ag, ata] = useState<number[][]>([]);
  useEffect(() => {
    const satirlar: number[][] = [];
    let id: ReturnType<typeof setTimeout>;
    function satir() {
      const i = satirlar.length * 12;
      satirlar.push(Array.from({ length: 11 }, (_, s) => bulanikHesap(s, h, i)[c]));
      if (i < 120) id = setTimeout(satir, 0);
      else ata(satirlar);
    }
    id = setTimeout(satir, 0);
    return () => clearTimeout(id);
  }, [h, c]);

  const cizgiler = useMemo(() => {
    const nokta = (x: number, y: number) => {
      const z = ag[y][ters ? 10 - x : x];
      return [w * (.5 + .045 * (x - y)), 116 + 4.6 * (x + y) - z, z];
    };
    return ag.flatMap((satir, y) => satir.flatMap((_, x) => {
      const [a, b, z] = nokta(x, y);
      return [[x + 1, y], [x, y + 1]].filter(([i, j]) => i <= 10 && j <= 10).map(([i, j]) => {
        const [u, v] = nokta(i, j);
        const d = Math.hypot(u - a, v - b);
        return <View key={[x,y,i,j].join('-')} style={{ position: 'absolute', width: d + 1, height: 2,
          left: (a + u - d) / 2, top: (b + v) / 2, backgroundColor: z >= 65 ? '#91E1C1' : z < 35 ? '#FF999D' : '#FFCB84',
          transform: [{ rotate: Math.atan2(v - b, u - a) + 'rad' }] }} />;
      });
    }));
  }, [w, ag, ters]);
  return <View onLayout={e => boyut(e.nativeEvent.layout.width)} style={{ height: 238, backgroundColor: t.yuzZemin, borderRadius: 18 }}
    accessible accessibilityLabel="Üç boyutlu kontrol yüzeyi. Yükseklik çıktı değeridir.">
    {w > 0 && cizgiler}
    <Text style={{ position: 'absolute', bottom: 12, left: 12, color: '#FFF0DA' }}>↙ İlgi yok 0–120 sn</Text>
    <Text style={{ position: 'absolute', bottom: 12, right: 12, color: '#FFF0DA' }}>Sevgi {ters ? '10–0' : '0–10'} ↘</Text>
  </View>;
}
