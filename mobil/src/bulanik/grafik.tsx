import { memo, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import type { Tema } from '@/src/tema/renkler';
import type { RuhNoktasi } from '@/src/types/robot';
import { sinir, uyelik, type Yamuk } from './motor';

const H = 54;

type GrafikProps = {
  kumeler: readonly Yamuk[];
  ust: number;
  deger: number;
  tema: Tema;
};

// Her yamuğun kendi doğrularını çiz. Kesişimlerde iki üyelik de görünür.
const Egriler = memo(function Egriler({ kumeler, ust, tema, genislik }: Omit<GrafikProps, 'deger'> & { genislik: number }) {
  const renkler = palet(tema);
  return <>
    {[0, 0.5, 1].map((y) => <View key={y} style={{ position: 'absolute', top: H * y, width: '100%', height: 1, backgroundColor: tema.kenar }} />)}
    {kumeler.map(({ ad, koseler }, i) => {
      const y = [H, 0, 0, H];
      return koseler.slice(0, 3).map((x, n) => {
        const sol = x * genislik / ust;
        const dx = (koseler[n + 1] - x) * genislik / ust;
        const dy = y[n + 1] - y[n];
        if (!dx) return null;
        const boy = Math.hypot(dx, dy);
        return <View key={ad + n} style={{
          position: 'absolute', height: 3, borderRadius: 2, width: boy + 1,
          backgroundColor: renkler[i], left: sol + (dx - boy - 1) / 2, top: y[n] + dy / 2 - 1.5,
          transform: [{ rotate: Math.atan2(dy, dx) + 'rad' }],
        }} />;
      });
    })}
  </>;
});

function palet(tema: Tema) {
  return [tema.vurgu, tema.basari, tema.zemin === '#141217' ? '#E6B4F5' : '#875098'];
}

export function UyelikGrafigi({ kumeler, ust, deger, tema }: GrafikProps) {
  const [genislik, setGenislik] = useState(0);
  const renkler = palet(tema);
  const x = sinir(deger, 0, ust);
  const sol = genislik * x / ust;
  const dereceler = kumeler.map((k) => uyelik(x, k.koseler));
  return (
    <View accessible accessibilityLabel={kumeler.map((k, i) => k.ad + ' ' + dereceler[i].toFixed(2)).join(', ')} style={{ gap: 4 }}>
      <View style={styles.satir}>
        <View style={{ height: H + 14, justifyContent: 'space-between' }}>
          {['1', '½', '0'].map((n) => <Text key={n} style={[styles.eksen, { color: tema.ikincilMetin }]}>{n}</Text>)}
        </View>
        <View style={{ flex: 1, marginHorizontal: 6, height: H }} onLayout={(e) => setGenislik(e.nativeEvent.layout.width)}>
          <Egriler kumeler={kumeler} ust={ust} tema={tema} genislik={genislik} />
          <View style={{ position: 'absolute', height: H + 8, top: -4, width: 2, left: sol - 1, backgroundColor: tema.metin }} />
          {dereceler.map((u, i) => u > 0 ? (
            <View key={i} style={[styles.nokta, { top: (1 - u) * H - 5, left: sol - 5, backgroundColor: renkler[i], borderColor: tema.yuzey }]} />
          ) : null)}
        </View>
      </View>
      <View style={[styles.satir, { marginLeft: 16 }]}>
        {[0, 0.25, 0.5, 0.75, 1].map((n) => <Text key={n} style={[styles.eksen, { color: tema.ikincilMetin }]}>{n * ust}</Text>)}
      </View>
      <View style={[styles.satir, { flexWrap: 'wrap', gap: 4, marginTop: 3 }]}>
        {kumeler.map((k, i) => <Text key={k.ad} style={{ fontSize: 12, color: renkler[i], fontWeight: dereceler[i] > 0 ? '800' : '500' }}>
          {k.ad} {dereceler[i].toFixed(2)}
        </Text>)}
      </View>
    </View>
  );
}

function zaman(sn: number) {
  if (sn >= 3600) return Math.floor(sn / 3600) + " sa önce";
  return sn >= 60 ? Math.floor(sn / 60) + ' dk önce' : sn + ' sn önce';
}

export function RuhGecmisi({ noktalar, tema }: { noktalar: RuhNoktasi[]; tema: Tema }) {
  const son = noktalar.slice(-24);
  if (!son.length) return null;
  return <View style={{ gap: 8 }}>
    <View style={styles.satir}>
      <Text style={{ color: tema.vurgu, fontWeight: '700' }}>Mutluluk</Text>
      <Text style={{ color: tema.basari, fontWeight: '700' }}>Enerji</Text>
    </View>
    <View style={styles.cubuklar}>
      {son.map((n, i) => <View key={i} style={[styles.cubuklar, { flex: 1, gap: 1 }]}
        accessible accessibilityLabel={zaman(n.sn) + ', mutluluk ' + n.m + ', enerji ' + n.e}>
        <View style={{ flex: 1, height: sinir(n.m, 0, 100) / 2, backgroundColor: tema.vurgu, borderRadius: 2 }} />
        <View style={{ flex: 1, height: sinir(n.e, 0, 100) / 2, backgroundColor: tema.basari, borderRadius: 2 }} />
      </View>)}
    </View>
    <View style={styles.satir}>
      <Text style={{ color: tema.ikincilMetin }}>{zaman(son[0].sn)}</Text>
      {son.length > 1 && <Text style={{ color: tema.ikincilMetin }}>{zaman(son[son.length - 1].sn)}</Text>}
    </View>
  </View>;
}

const styles = StyleSheet.create({
  satir: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  nokta: { position: 'absolute', width: 10, height: 10, borderRadius: 5, borderWidth: 1.5 },
  eksen: { fontSize: 11, lineHeight: 14, fontVariant: ['tabular-nums'] },
  cubuklar: { height: 50, flexDirection: 'row', alignItems: 'flex-end', gap: 3 },
});
