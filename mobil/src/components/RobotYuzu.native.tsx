import { useEffect } from 'react';
import { AppState, StyleSheet, Text, View } from 'react-native';
import Svg, { Path, Rect } from 'react-native-svg';
import Animated, {
  Easing,
  useAnimatedStyle,
  useSharedValue,
  withRepeat,
  withSequence,
  withTiming,
} from 'react-native-reanimated';

import { yuzModeli } from './yuzModel';
import type { RobotDurumu } from '@/src/types/robot';
import { renkler } from '@/src/tema/renkler';

interface Props {
  durum?: RobotDurumu;
  cevrimici: boolean;
  koyu: boolean;
}

export default function RobotYuzu({ durum, cevrimici, koyu }: Props) {
  const model = yuzModeli(durum, cevrimici);
  const kirpma = useSharedValue(1);
  const bakma = useSharedValue(0);
  const agiz = useSharedValue(0);
  const sallanma = useSharedValue(0);
  const tema = koyu ? renkler.koyu : renkler.acik;

  useEffect(() => {
    if (AppState.currentState !== 'active') return;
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
    agiz.value = model.stil === 'talking'
      ? withRepeat(withTiming(1, { duration: 180 }), -1, true)
      : withTiming(0, { duration: 160 });
    sallanma.value = model.stil === 'dizzy'
      ? withRepeat(withTiming(1, { duration: 180 }), -1, true)
      : withTiming(0, { duration: 160 });
    const abone = AppState.addEventListener('change', (yeni) => {
      if (yeni !== 'active') {
        kirpma.value = 1;
        bakma.value = 0;
        agiz.value = 0;
        sallanma.value = 0;
      }
    });
    return () => abone.remove();
  }, [agiz, bakma, kirpma, model.stil, sallanma]);

  const kapakStili = useAnimatedStyle(() => ({ transform: [{ scaleY: kirpma.value }] }));
  const bakisStili = useAnimatedStyle(() => ({
    transform: [{ translateX: model.gozXKayma * bakma.value }],
  }));
  const agizStili = useAnimatedStyle(() => ({
    height: 6 + agiz.value * 22,
    borderRadius: 4 + agiz.value * 8,
  }));
  const yuzStili = useAnimatedStyle(() => ({
    transform: [{ rotate: `${(sallanma.value - 0.5) * 12}deg` }],
  }));

  const goz = (x: number, testID: string) => (
    <View key={testID} testID={testID} style={[styles.gozKapsayici, { left: x, top: model.gozY }]}>
      <Animated.View style={[styles.kapak, kapakStili]}>
        {model.spiral ? (
          <Svg width={model.gozGenislik} height={model.gozYukseklik} viewBox="0 0 60 80">
            <Path
              d="M30 40 C30 22 6 24 8 42 C10 62 46 62 48 38 C50 12 12 6 4 28"
              fill="none"
              stroke={tema.goz}
              strokeWidth={8}
              strokeLinecap="round"
            />
          </Svg>
        ) : (
          <Rect
            x={0}
            y={0}
            width={model.gozGenislik}
            height={model.gozYukseklik}
            rx={model.gozAci}
            fill={tema.goz}
          />
        )}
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
        {goz(64, 'sol-goz')}
        {goz(184, 'sag-goz')}
        {model.stil === 'talking' ? (
          <Animated.View style={[styles.agiz, { backgroundColor: tema.goz }, agizStili]} />
        ) : null}
        {model.stil === 'surprised' ? <View style={[styles.saskinAgiz, { borderColor: tema.goz }]} /> : null}
        {model.uyku ? <Text style={[styles.uykuYazi, { color: tema.ikincilMetin }]}>z z Z</Text> : null}
        {!cevrimici ? <Text style={[styles.cizgi, { color: tema.ikincilMetin }]}>—</Text> : null}
      </Animated.View>
    </View>
  );
}

const styles = StyleSheet.create({
  yuz: {
    width: 300,
    height: 244,
    borderRadius: 36,
    borderWidth: 1,
    overflow: 'hidden',
    alignSelf: 'center',
  },
  icYuz: { flex: 1 },
  gozKapsayici: { position: 'absolute', width: 62, height: 100, alignItems: 'center' },
  kapak: { alignItems: 'center', justifyContent: 'center', width: '100%' },
  yayKesme: { position: 'absolute', left: -3, right: -3, top: 42, height: 40, borderRadius: 18 },
  uzgunKesme: { position: 'absolute', left: -3, top: -3, width: 28, height: 28, transform: [{ rotate: '45deg' }] },
  agiz: { position: 'absolute', width: 38, left: 131, top: 190 },
  saskinAgiz: { position: 'absolute', width: 20, height: 28, borderRadius: 12, borderWidth: 5, left: 140, top: 184 },
  uykuYazi: { position: 'absolute', right: 34, top: 30, fontSize: 24, fontWeight: '700', letterSpacing: 4 },
  cizgi: { position: 'absolute', left: 131, top: 178, fontSize: 32 },
});
