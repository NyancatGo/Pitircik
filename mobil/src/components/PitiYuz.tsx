import { useEffect } from 'react';
import { StyleSheet } from 'react-native';
import Animated, { useAnimatedStyle, useSharedValue, withSequence, withSpring, withTiming } from 'react-native-reanimated';

import { salla, useCanli, useSaat } from '@/src/bilesen/useCanli';
import { piti } from '@/src/tema/renkler';
import type { RobotDurumu } from '@/src/types/robot';

/** Sohbetteki küçük robot yüzü. Duran PitiSimge ile aynı çizim; bakar, kırpar, dinler ve konuşur. */
export function PitiYuz({ boyut = 42, durum }: { boyut?: number; durum?: RobotDurumu }) {
  const canli = useCanli();
  const saat = useSaat(canli);
  const kapak = useSharedValue(1);
  const ilgi = useSharedValue(0);
  const tur = durum === 'LISTENING' ? 1 : durum === 'THINKING' ? 2 : durum === 'TALKING' ? 3 : 0;

  useEffect(() => { ilgi.set(canli ? withSpring(tur ? 1 : 0, { duration: 420, dampingRatio: 0.5 }) : 0); }, [canli, ilgi, tur]);
  useEffect(() => {
    if (!canli) return;
    let zaman: ReturnType<typeof setTimeout>;
    const kirp = () => {
      kapak.set(withSequence(withTiming(0.12, { duration: 75 }), withTiming(1, { duration: 130 })));
      zaman = setTimeout(kirp, 2200 + Math.random() * 3200);
    };
    zaman = setTimeout(kirp, 1200 + Math.random() * 1800);
    return () => clearTimeout(zaman);
  }, [canli, kapak]);

  const kutu = useAnimatedStyle(() => ({ transform: [{ scale: 1 + 0.05 * ilgi.value }] }));
  const gozler = useAnimatedStyle(() => ({
    transform: [
      { translateX: tur === 2 ? boyut * 0.1 * salla(saat.value, 26) : boyut * 0.03 * salla(saat.value, 9) },
      { translateY: tur === 2 ? -boyut * 0.06 : tur === 3 ? boyut * 0.045 * salla(saat.value, 170) : 0 },
      { scaleY: kapak.value * (tur === 1 ? 1 + 0.28 * ilgi.value : tur === 3 ? 0.88 + 0.12 * salla(saat.value, 113) : 1) },
    ],
  }));
  const goz = { width: boyut * 0.16, height: boyut * 0.28 };
  return (
    <Animated.View accessible={false} style={[styles.kutu, { width: boyut, height: boyut, borderRadius: boyut * 0.33 }, kutu]}>
      <Animated.View style={[styles.gozler, { gap: boyut * 0.12 }, gozler]}>
        <Animated.View style={[styles.goz, goz]} />
        <Animated.View style={[styles.goz, goz]} />
      </Animated.View>
    </Animated.View>
  );
}

const styles = StyleSheet.create({
  kutu: { backgroundColor: piti.zemin, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' },
  gozler: { flexDirection: 'row', alignItems: 'center', justifyContent: 'center' },
  goz: { backgroundColor: piti.goz, borderRadius: 20 },
});
