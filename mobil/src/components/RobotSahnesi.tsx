import * as Haptics from 'expo-haptics';
import { memo, useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import Animated, {
  interpolateColor, useAnimatedStyle, useSharedValue, withSequence, withSpring, withTiming, type SharedValue,
} from 'react-native-reanimated';

import { dalga, salla, useCanli, useSaat } from '@/src/bilesen/useCanli';
import { renkler, sahne } from '@/src/tema/renkler';
import type { RobotDurumu, YuzStili } from '@/src/types/robot';
import { Kalp, YuzCizimi } from './RobotYuzu';
import { gorunenYuz, YUZ_H, YUZ_W } from './yuzModel';

interface Tavir {
  /** Işığın ve dalgaların gücü, 0..1. */
  isik: number;
  /** RENKLER içindeki sıra. */
  renk: number;
  kulakY: number;
  kulakAci: number;
  /** Havada süzülme payı, piksel. */
  yuzme: number;
  /** Dalga sayısı, dakikada. */
  hiz: number;
}

const RENKLER = [sahne.dalga, sahne.dinleme, sahne.dusunme, sahne.konusma, renkler.koyu.kalp];
const TAVIR: Record<YuzStili, Tavir> = {
  idle: { isik: 0.4, renk: 0, kulakY: 0, kulakAci: 0, yuzme: 3, hiz: 12 },
  happy: { isik: 0.6, renk: 3, kulakY: -6, kulakAci: 6, yuzme: 4, hiz: 14 },
  love: { isik: 0.9, renk: 4, kulakY: -8, kulakAci: 9, yuzme: 4, hiz: 20 },
  listening: { isik: 1, renk: 1, kulakY: -12, kulakAci: 11, yuzme: 1.5, hiz: 32 },
  thinking: { isik: 0.8, renk: 2, kulakY: -3, kulakAci: 2, yuzme: 2.5, hiz: 22 },
  talking: { isik: 1, renk: 3, kulakY: -5, kulakAci: 5, yuzme: 2.5, hiz: 34 },
  surprised: { isik: 1, renk: 3, kulakY: -16, kulakAci: 14, yuzme: 2, hiz: 26 },
  dizzy: { isik: 0.7, renk: 2, kulakY: 4, kulakAci: -8, yuzme: 3, hiz: 20 },
  sad: { isik: 0.25, renk: 0, kulakY: 9, kulakAci: -9, yuzme: 1.5, hiz: 9 },
  sleepy: { isik: 0.2, renk: 2, kulakY: 8, kulakAci: -6, yuzme: 2.5, hiz: 8 },
  offline: { isik: 0, renk: 0, kulakY: 11, kulakAci: -10, yuzme: 0, hiz: 8 },
};

/** Ana ekrandaki robot: ışığı, dalgaları, yıldızları, kulakları ve gölgesiyle birlikte. */
export default function RobotSahnesi({ durum, cevrimici, mutluluk, enerji, sevilme, olcek, uyan }: {
  durum?: RobotDurumu; cevrimici: boolean; mutluluk?: number; enerji?: number; sevilme?: number; olcek: number; uyan?: 'bekle' | 'basla';
}) {
  return <Sahne stil={gorunenYuz(durum, cevrimici, mutluluk, enerji, sevilme).stil} aglar={durum === 'SAD'} olcek={olcek} uyan={uyan} />;
}

/** Ölçümler saniyede bir gelir; yüz aynı kaldıkça sahne yeniden çizilmez. */
const Sahne = memo(function Sahne({ stil, aglar, olcek, uyan }: { stil: YuzStili; aglar: boolean; olcek: number; uyan?: 'bekle' | 'basla' }) {
  const canli = useCanli();
  // Çevrimdışı robot durur: ışık söner, dalga ve kulak kıpırdamaz.
  const saat = useSaat(canli && stil !== 'offline');
  const tavir = TAVIR[stil];
  const isik = useSharedValue(tavir.isik);
  const renk = useSharedValue(tavir.renk);
  const kulakY = useSharedValue(tavir.kulakY);
  const kulakAci = useSharedValue(tavir.kulakAci);
  const yuzme = useSharedValue(tavir.yuzme);
  const ezilme = useSharedValue(0);
  const [durtme, setDurtme] = useState(0);

  useEffect(() => {
    const t = TAVIR[stil];
    const git = (deger: SharedValue<number>, hedef: number, yay: boolean) => {
      deger.set(!canli ? hedef : yay ? withSpring(hedef, { duration: 420, dampingRatio: 0.45 }) : withTiming(hedef, { duration: 480 }));
    };
    git(isik, t.isik, false);
    git(yuzme, t.yuzme, false);
    git(kulakY, t.kulakY, true);
    git(kulakAci, t.kulakAci, true);
    renk.set(canli ? withTiming(t.renk, { duration: 420 }) : t.renk);
  }, [stil, canli, isik, yuzme, kulakY, kulakAci, renk]);

  const govde = useAnimatedStyle(() => ({
    transform: [
      { translateY: yuzme.value * salla(saat.value, 17) },
      { rotate: `${0.35 * yuzme.value * salla(saat.value, 11)}deg` },
      { scaleX: olcek * (1 + 0.07 * ezilme.value) },
      { scaleY: olcek * (1 - 0.1 * ezilme.value) },
    ],
  }));
  const golge = useAnimatedStyle(() => ({
    opacity: 0.6 - 0.05 * yuzme.value * salla(saat.value, 17),
    transform: [{ scaleX: 1 + 0.02 * yuzme.value * salla(saat.value, 17) }],
  }));

  function durt() {
    void Haptics.selectionAsync().catch(() => undefined);
    if (!canli) return;
    setDurtme((n) => n + 1);
    ezilme.set(withSequence(withTiming(1, { duration: 80 }), withSpring(0, { duration: 420, dampingRatio: 0.32 })));
  }

  return (
    <View style={styles.sahne}>
      <View pointerEvents="none" style={styles.arka}>
        {[0, 1, 2].map((n) => <Isik key={'i' + n} n={n} saat={saat} isik={isik} renk={renk} konusuyor={stil === 'talking'} />)}
        {[0, 1, 2].map((n) => <Dalga key={'d' + n} n={n} saat={saat} isik={isik} renk={renk} hiz={tavir.hiz} iceri={stil === 'listening'} />)}
      </View>
      <Yildiz saat={saat} n={0} style={{ left: 1, top: 22 }} boyut={20} renk={sahne.yildiz} />
      <Yildiz saat={saat} n={1} style={{ right: 1, top: 84 }} boyut={20} renk={sahne.yildizNane} />
      <Yildiz saat={saat} n={2} style={{ left: 20, top: 104 }} boyut={12} renk={sahne.yildizNane} />
      <Yildiz saat={saat} n={3} style={{ right: 20, top: 12 }} boyut={12} renk={sahne.yildiz} />
      {stil === 'love' ? <View pointerEvents="none" style={styles.arka}>{[0, 1, 2, 3, 4, 5, 6].map((n) => <UcanKalp key={n} n={n} saat={saat} />)}</View> : null}
      <Animated.View pointerEvents="none" style={[styles.golge, golge]} />
      <Animated.View style={[styles.govde, govde]}>
        <Kulak yan={-1} saat={saat} y={kulakY} aci={kulakAci} titrer={stil === 'talking' || stil === 'dizzy'} />
        <Kulak yan={1} saat={saat} y={kulakY} aci={kulakAci} titrer={stil === 'talking' || stil === 'dizzy'} />
        <Pressable accessible={false} onPressIn={durt} style={styles.ekran}>
          <YuzCizimi stil={stil} aglar={aglar} koyu uyan={uyan} durtme={durtme} />
        </Pressable>
      </Animated.View>
    </View>
  );
});

/** Üst üste saydam daireler: bulanıklık istemeyen yumuşak ışık. */
function Isik({ n, saat, isik, renk, konusuyor }: {
  n: number; saat: SharedValue<number>; isik: SharedValue<number>; renk: SharedValue<number>; konusuyor: boolean;
}) {
  const boy = 176 + n * 58;
  const stil = useAnimatedStyle(() => {
    // Konuşurken ışık, ses düzeyi gibi düzensiz oynar.
    const ses = konusuyor ? 0.05 * (salla(saat.value, 190, n * 0.2) + salla(saat.value, 113)) : 0;
    return {
      opacity: isik.value * (0.17 - n * 0.035),
      backgroundColor: interpolateColor(renk.value, [0, 1, 2, 3, 4], RENKLER),
      transform: [{ scale: 0.9 + 0.1 * isik.value + 0.03 * salla(saat.value, 15, n * 0.1) + ses }],
    };
  });
  return <Animated.View style={[styles.daire, { width: boy, height: boy, borderRadius: boy / 2 }, stil]} />;
}

function Dalga({ n, saat, isik, renk, hiz, iceri }: {
  n: number; saat: SharedValue<number>; isik: SharedValue<number>; renk: SharedValue<number>; hiz: number; iceri: boolean;
}) {
  const stil = useAnimatedStyle(() => {
    const p = dalga(saat.value, hiz, n / 3);
    return {
      opacity: Math.sin(Math.PI * p) * (0.2 + 0.38 * isik.value),
      borderColor: interpolateColor(renk.value, [0, 1, 2, 3, 4], RENKLER),
      transform: [{ scale: 0.62 + 1.15 * (iceri ? 1 - p : p) }],
    };
  });
  return <Animated.View style={[styles.daire, styles.dalga, stil]} />;
}

function Yildiz({ saat, n, boyut, renk, style }: { saat: SharedValue<number>; n: number; boyut: number; renk: string; style: object }) {
  const stil = useAnimatedStyle(() => {
    const p = salla(saat.value, 13 + n * 3, n * 0.27);
    return { opacity: 0.72 + 0.28 * p, transform: [{ translateY: 2 * salla(saat.value, 9 + n, n * 0.4) }, { scale: 1 + 0.2 * p }, { rotate: `${14 * p}deg` }] };
  });
  return (
    <Animated.View pointerEvents="none" style={[styles.yildiz, style, stil]}>
      <Text accessible={false} allowFontScaling={false} style={{ color: renk, fontSize: boyut, lineHeight: boyut * 1.25 }}>✦</Text>
    </Animated.View>
  );
}

function Kulak({ yan, saat, y, aci, titrer }: {
  yan: -1 | 1; saat: SharedValue<number>; y: SharedValue<number>; aci: SharedValue<number>; titrer: boolean;
}) {
  const stil = useAnimatedStyle(() => {
    // Boşta arada bir kulak oynatır: sinüsün yalnız tepesi kalır, 6-7 sn'de bir kısa bir seğirme olur.
    const segir = Math.pow(Math.max(0, salla(saat.value, 9, yan === 1 ? 0.35 : 0)), 26);
    const titre = titrer ? 2.4 * salla(saat.value, 150, yan === 1 ? 0.5 : 0) : 0;
    return { transform: [{ translateY: y.value - 9 * segir + titre }, { rotate: `${yan * (aci.value + 10 * segir)}deg` }] };
  });
  return <Animated.View style={[styles.kulak, yan === -1 ? { left: -15 } : { right: -15 }, stil]} />;
}

/** Robotun arkasından iki yana ve yukarıya süzülen kalpler. */
function UcanKalp({ n, saat }: { n: number; saat: SharedValue<number> }) {
  const x = [-138, -116, -84, -30, 44, 98, 136][n];
  const stil = useAnimatedStyle(() => {
    const p = dalga(saat.value, 21, (n * 0.37) % 1);
    return {
      opacity: Math.min(1, p * 5) * Math.min(1, (1 - p) * 2.2),
      transform: [{ translateX: x + 9 * Math.sin(p * 7 + n) }, { translateY: 52 - 128 * p }, { scale: 0.5 + 0.6 * p }, { rotate: `${12 * Math.sin(p * 5 + n)}deg` }],
    };
  });
  return <Animated.View needsOffscreenAlphaCompositing style={[styles.ucanKalp, stil]}><Kalp boyut={n % 2 ? 15 : 20} renk={renkler.koyu.kalp} /></Animated.View>;
}

const styles = StyleSheet.create({
  sahne: { height: 135, alignItems: 'center', justifyContent: 'center' },
  arka: { ...StyleSheet.absoluteFill, alignItems: 'center', justifyContent: 'center' },
  daire: { position: 'absolute' },
  dalga: { width: 236, height: 236, borderRadius: 118, borderWidth: 1.5 },
  yildiz: { position: 'absolute' },
  golge: { position: 'absolute', bottom: -4, width: 178, height: 12, borderRadius: '50%', backgroundColor: sahne.golge },
  govde: { position: 'absolute', width: YUZ_W + 10, height: YUZ_H + 10 },
  ekran: { borderWidth: 5, borderRadius: 33, borderColor: sahne.govde, backgroundColor: sahne.govdeIci },
  kulak: { position: 'absolute', top: 53, width: 14, height: 56, backgroundColor: sahne.kulak, borderRadius: 8 },
  ucanKalp: { position: 'absolute' },
});
