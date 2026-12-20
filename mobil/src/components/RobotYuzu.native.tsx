import { useEffect, useState } from 'react';
import { AppState, StyleSheet, Text, View } from 'react-native';
import Animated, {
  cancelAnimation,
  Easing,
  useAnimatedStyle,
  useReducedMotion,
  useSharedValue,
  withRepeat,
  withSequence,
  withTiming,
} from 'react-native-reanimated';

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
  const kirpma = useSharedValue(1);
  const bakma = useSharedValue(0);
  const agiz = useSharedValue(0);
  const sallanma = useSharedValue(0.5);
  const tema = koyu ? renkler.koyu : renkler.acik;
  // Uygulama arka plandan dönünce animasyonlar yeniden başlasın diye ön plan bilgisi efektin bağımlılığında.
  const [onPlan, setOnPlan] = useState(AppState.currentState === 'active');

  useEffect(() => {
    const abone = AppState.addEventListener('change', (yeni) => setOnPlan(yeni === 'active'));
    return () => abone.remove();
  }, []);

  useEffect(() => {
    if (azalt || !onPlan) {
      cancelAnimation(kirpma);
      cancelAnimation(bakma);
      cancelAnimation(agiz);
      cancelAnimation(sallanma);
      kirpma.value = 1;
      bakma.value = 0;
      agiz.value = 0;
      sallanma.value = 0.5;
      return;
    }
    kirpma.value = withRepeat(
      withSequence(
        withTiming(1, { duration: 2400 }),
        withTiming(0.08, { duration: 85 }),
        withTiming(1, { duration: 110 }),
        withTiming(1, { duration: 150 }),
      ),
      -1,
      false,
    );
    bakma.value = withRepeat(
      withTiming(1, { duration: model.stil === 'thinking' ? 800 : 1800, easing: Easing.inOut(Easing.quad) }),
      -1,
      true,
    );
    agiz.value = model.konusuyor
      ? withRepeat(withTiming(1, { duration: 180 }), -1, true)
      : withTiming(0, { duration: 160 });
    sallanma.value = model.stil === 'dizzy'
      ? withRepeat(withTiming(1, { duration: 180 }), -1, true)
      : withTiming(0.5, { duration: 160 });
  }, [azalt, agiz, bakma, kirpma, model.konusuyor, model.stil, onPlan, sallanma]);

  const kapakStili = useAnimatedStyle(() => ({ transform: [{ scaleY: kirpma.value }] }));
  const bakisStili = useAnimatedStyle(() => ({
    transform: [{ translateX: model.gozXKayma * bakma.value }],
  }));
  const agizStili = useAnimatedStyle(() => ({
    height: 6 + agiz.value * 22,
    borderRadius: 4 + agiz.value * 8,
  }));
  const yuzStili = useAnimatedStyle(() => ({
    transform: [
      { rotate: `${(sallanma.value - 0.5) * (model.stil === 'dizzy' ? 16 : 0)}deg` },
      { scale: model.stil === 'listening' ? 1 + bakma.value * 0.04 : 1 },
    ],
  }));

  const goz = (x: number, testID: string) => (
    <View key={testID} testID={testID} style={[styles.gozKapsayici, { left: x, top: yer.ust, width: yer.w, height: yer.h }]}>
      <Animated.View style={[styles.goz, { width: yer.w, height: yer.h, borderRadius: yer.r, backgroundColor: tema.goz }, kapakStili]}>
        {model.mutluYay ? <View style={[styles.yayKesme, { backgroundColor: tema.yuzZemin }]} /> : null}
        {model.uzgunKapak ? <View style={[styles.uzgunKesme, { backgroundColor: tema.yuzZemin }]} /> : null}
      </Animated.View>
    </View>
  );

  return (
    <View
      style={[styles.yuz, { backgroundColor: tema.yuzZemin, borderColor: tema.kenar }]}
      accessibilityLabel={`Pıtırcık yüzü: ${model.stil}`}
      accessibilityRole="image"
      testID={`yuz-${model.stil}`}>
      <Animated.View style={[styles.icYuz, bakisStili, yuzStili]}>
        {goz(yer.sol, 'sol-goz')}
        {goz(yer.sag, 'sag-goz')}
        {model.konusuyor ? (
          <Animated.View style={[styles.agiz, { backgroundColor: tema.goz, top: yuzPx(46) }, agizStili]} />
        ) : null}
        {model.stil === 'surprised' ? (
          <View style={[styles.saskinAgiz, { borderColor: tema.goz, top: yuzPx(46) }]} />
        ) : null}
        {model.uyku ? <Text style={[styles.uykuYazi, { color: tema.goz }]}>z z</Text> : null}
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  yuz: {
    width: YUZ_W,
    height: YUZ_H,
    borderRadius: 28,
    borderWidth: 1,
    overflow: 'hidden',
    alignSelf: 'center',
  },
  icYuz: { flex: 1 },
  gozKapsayici: { position: 'absolute' },
  goz: { overflow: 'hidden' },
  yayKesme: { position: 'absolute', left: -4, right: -4, top: '48%', bottom: -8, borderTopLeftRadius: 40, borderTopRightRadius: 40 },
  uzgunKesme: { position: 'absolute', left: 0, right: 0, top: 0, height: '42%' },
  agiz: { position: 'absolute', width: yuzPx(32), left: (YUZ_W - yuzPx(32)) / 2 },
  saskinAgiz: {
    position: 'absolute',
    width: yuzPx(14),
    height: yuzPx(14),
    borderRadius: yuzPx(7),
    borderWidth: 4,
    left: (YUZ_W - yuzPx(14)) / 2,
  },
  uykuYazi: { position: 'absolute', right: 28, top: 18, fontSize: 22, fontWeight: '700', letterSpacing: 3 },
});
