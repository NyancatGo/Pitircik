import { useEffect, useState } from 'react';
import { StyleSheet, Text, View, type StyleProp, type TextStyle, type ViewStyle } from 'react-native';
import Animated, {
  Easing, useAnimatedStyle, useReducedMotion, useSharedValue, withDelay, withSpring, withTiming, type SharedValue,
} from 'react-native-reanimated';

import { salla, useCanli, useSaat } from '@/src/bilesen/useCanli';

/** İçerik aşağıdan yumuşakça gelir. `basla` false iken bekler; hareket azaltma açıksa doğrudan görünür. */
export function Belir({ sira = 0, basla = true, style, children }: {
  sira?: number; basla?: boolean; style?: StyleProp<ViewStyle>; children: React.ReactNode;
}) {
  const azalt = useReducedMotion();
  const p = useSharedValue(azalt ? 1 : 0);
  useEffect(() => {
    if (basla) p.set(azalt ? 1 : withDelay(sira * 60, withTiming(1, { duration: 430, easing: Easing.out(Easing.cubic) })));
  }, [azalt, basla, p, sira]);
  const stil = useAnimatedStyle(() => ({ opacity: p.value, transform: [{ translateY: (1 - p.value) * 18 }] }));
  return <Animated.View style={[style, stil]}>{children}</Animated.View>;
}

/** Yazı değişince eskisi kaybolmadan yenisi yerine kayar. Aynı yazıyla yeniden çizilince oynamaz. */
export function YumusakYazi({ yazi, style }: { yazi: string; style?: StyleProp<TextStyle> }) {
  const azalt = useReducedMotion();
  const p = useSharedValue(1);
  const [ilk] = useState(yazi);
  useEffect(() => {
    if (azalt || yazi === ilk) return;
    p.set(0);
    p.set(withTiming(1, { duration: 300, easing: Easing.out(Easing.cubic) }));
  }, [azalt, ilk, p, yazi]);
  const stil = useAnimatedStyle(() => ({ opacity: 0.15 + 0.85 * p.value, transform: [{ translateY: (1 - p.value) * 9 }] }));
  return <Animated.View style={stil}><Text style={style}>{yazi}</Text></Animated.View>;
}

/** Yeni değere akan çubuk. `oran` 0..1. İlk görünüşte boştan dolar. */
export function Cubuk({ oran, renk, zemin, kalin = 4, style }: {
  oran: number; renk: string; zemin: string; kalin?: number; style?: StyleProp<ViewStyle>;
}) {
  const azalt = useReducedMotion();
  const hedef = Math.max(0, Math.min(1, Number.isFinite(oran) ? oran : 0));
  const p = useSharedValue(azalt ? hedef : 0);
  useEffect(() => {
    p.set(azalt ? hedef : withTiming(hedef, { duration: 650, easing: Easing.out(Easing.cubic) }));
  }, [azalt, hedef, p]);
  const stil = useAnimatedStyle(() => ({ width: `${p.value * 100}%` }));
  return (
    <View style={[{ height: kalin, borderRadius: kalin, backgroundColor: zemin, overflow: 'hidden' }, style]}>
      <Animated.View style={[{ height: kalin, borderRadius: kalin, backgroundColor: renk }, stil]} />
    </View>
  );
}

/** Büyük değişimde rakamı sayarak götürür (dokununca 50 → 84). Bir iki puanlık değişim doğrudan yazılır. */
export function SayanSayi({ deger, ek = '', style }: { deger: number; ek?: string; style?: StyleProp<TextStyle> }) {
  const azalt = useReducedMotion();
  const [ara, setAra] = useState({ hedef: deger, yazi: deger });
  useEffect(() => {
    if (ara.hedef === deger && ara.yazi === deger) return;      // sayım yarıdayken eski değere dönülmüş olabilir
    const ilk = ara.yazi;
    const fark = deger - ilk;
    if (azalt || Math.abs(fark) < 3) {
      const z = setTimeout(() => setAra({ hedef: deger, yazi: deger }), 0);
      return () => clearTimeout(z);
    }
    const bas = Date.now();
    const zaman = setInterval(() => {
      const t = Math.min(1, (Date.now() - bas) / 520);
      const yazi = Math.round(ilk + fark * (1 - (1 - t) ** 3));
      setAra((o) => (t >= 1 ? { hedef: deger, yazi: deger } : o.yazi === yazi ? o : { hedef: o.hedef, yazi }));
      if (t >= 1) clearInterval(zaman);
    }, 33);
    return () => clearInterval(zaman);
    // ara yalnız başlangıç değeri için okunur; her adımda yeniden kurulmasın.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [azalt, deger]);
  return <Text style={style}>{ara.yazi}{ek}</Text>;
}

/** Yeni sohbet balonu kendi köşesinden büyüyerek gelir. `oyna` yalnız ilk çizimde okunur, sonradan değişmesi oynatmaz. */
export function BalonGirisi({ oyna, yan, style, children }: {
  oyna: boolean; yan: 'sol' | 'sag'; style?: StyleProp<ViewStyle>; children: React.ReactNode;
}) {
  const azalt = useReducedMotion();
  const [canlansin] = useState(oyna && !azalt);
  const p = useSharedValue(canlansin ? 0 : 1);
  useEffect(() => { if (canlansin) p.set(withSpring(1, { duration: 420, dampingRatio: 0.68 })); }, [canlansin, p]);
  const stil = useAnimatedStyle(() => ({
    opacity: Math.min(1, p.value * 1.8),
    transform: [{ translateX: (yan === 'sag' ? 34 : -34) * (1 - p.value) }, { translateY: 20 * (1 - p.value) }, { scale: 0.7 + 0.3 * p.value }],
  }));
  return <Animated.View style={[style, stil]}>{children}</Animated.View>;
}

/** Basınca hafifçe küçülür. Yalnız görünüştür, dokunuşu bekletmez. */
export function useBasma() {
  const azalt = useReducedMotion();
  const p = useSharedValue(0);
  const stil = useAnimatedStyle(() => ({ transform: [{ scale: 1 - 0.035 * p.value }] }));
  return {
    stil,
    onPressIn: () => { if (!azalt) p.set(withTiming(1, { duration: 70 })); },
    onPressOut: () => { p.set(withSpring(0, { duration: 260, dampingRatio: 0.5 })); },
  };
}

/** Düşünme göstergesi: sırayla zıplayan üç nokta. */
export function UcNokta({ renk, boyut = 7 }: { renk: string; boyut?: number }) {
  const saat = useSaat(useCanli());
  return (
    <View style={styles.noktalar} accessible={false}>
      {[0, 1, 2].map((n) => <Nokta key={n} n={n} saat={saat} renk={renk} boyut={boyut} />)}
    </View>
  );
}

function Nokta({ n, saat, renk, boyut }: { n: number; saat: SharedValue<number>; renk: string; boyut: number }) {
  const stil = useAnimatedStyle(() => {
    const p = Math.max(0, salla(saat.value, 58, -n * 0.15));
    return { opacity: 0.4 + 0.6 * p, transform: [{ translateY: -boyut * 0.8 * p }] };
  });
  return <Animated.View style={[{ width: boyut, height: boyut, borderRadius: boyut / 2, backgroundColor: renk }, stil]} />;
}

const styles = StyleSheet.create({
  noktalar: { flexDirection: 'row', alignItems: 'center', gap: 5, minHeight: 22, paddingHorizontal: 2 },
});
