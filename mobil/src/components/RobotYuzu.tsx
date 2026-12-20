import { useReducedMotion } from 'react-native-reanimated';
import { useEffect, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { boslukYuzu, oledYerlesim, YUZ_H, YUZ_W, yuzModeli, yuzPx } from './yuzModel';
import type { RobotDurumu } from '@/src/types/robot';
import { renkler } from '@/src/tema/renkler';

interface Props {
  durum?: RobotDurumu;
  cevrimici: boolean;
  koyu: boolean;
  mutluluk?: number;
  enerji?: number;
}

export default function RobotYuzu({ durum, cevrimici, koyu, mutluluk, enerji }: Props) {
  const azalt = useReducedMotion();
  const temel = yuzModeli(durum, cevrimici);
  const model = durum === 'IDLE' && cevrimici ? (boslukYuzu(mutluluk, enerji) ?? temel) : temel;
  const yer = oledYerlesim(model);
  const tema = koyu ? renkler.koyu : renkler.acik;
  const [kapali, setKapali] = useState(false);
  useEffect(() => {
    if (azalt) return;
    let iptal = false;
    let zaman: ReturnType<typeof setTimeout>;
    const bekle = () => {
      zaman = setTimeout(() => {
        if (iptal) return;
        setKapali(true);
        zaman = setTimeout(() => {
          if (iptal) return;
          setKapali(false);
          bekle();
        }, 120);
      }, model.uyku ? 4200 : 2600);
    };
    bekle();
    return () => {
      iptal = true;
      clearTimeout(zaman);
    };
  }, [azalt, model.uyku]);
  const goz = (x: number) => (
    <View key={x} style={[styles.gozKapsayici, { left: x, top: yer.ust, width: yer.w, height: yer.h }]}>
      <View style={{ width: yer.w, height: kapali ? Math.max(4, yer.h * 0.12) : yer.h, borderRadius: yer.r, backgroundColor: tema.goz, overflow: 'hidden' }}>
        {model.mutluYay ? <View style={[styles.yayKesme, { backgroundColor: tema.yuzZemin }]} /> : null}
        {model.uzgunKapak ? <View style={[styles.uzgunKesme, { backgroundColor: tema.yuzZemin }]} /> : null}
      </View>
    </View>
  );
  return (
    <View
      style={[styles.yuz, { backgroundColor: tema.yuzZemin, borderColor: tema.kenar }]}
      accessibilityLabel={`Pıtırcık yüzü: ${model.stil}`}
      accessibilityRole="image"
      testID={`yuz-${model.stil}`}>
      {goz(yer.sol)}
      {goz(yer.sag)}
      {model.konusuyor ? <View style={[styles.agiz, { backgroundColor: tema.goz, top: yuzPx(46) }]} /> : null}
      {model.stil === 'surprised' ? <View style={[styles.saskinAgiz, { borderColor: tema.goz, top: yuzPx(46) }]} /> : null}
      {model.uyku ? <Text style={[styles.uykuYazi, { color: tema.goz }]}>z z</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  yuz: { width: YUZ_W, height: YUZ_H, borderRadius: 28, borderWidth: 1, overflow: 'hidden', alignSelf: 'center' },
  gozKapsayici: { position: 'absolute' },
  yayKesme: { position: 'absolute', left: -4, right: -4, top: '48%', bottom: -8, borderTopLeftRadius: 40, borderTopRightRadius: 40 },
  uzgunKesme: { position: 'absolute', left: 0, right: 0, top: 0, height: '42%' },
  agiz: { position: 'absolute', width: yuzPx(32), height: yuzPx(6), borderRadius: 4, left: (YUZ_W - yuzPx(32)) / 2 },
  saskinAgiz: { position: 'absolute', width: yuzPx(14), height: yuzPx(14), borderRadius: yuzPx(7), borderWidth: 4, left: (YUZ_W - yuzPx(14)) / 2 },
  uykuYazi: { position: 'absolute', right: 28, top: 18, fontSize: 22, fontWeight: '700', letterSpacing: 3 },
});
