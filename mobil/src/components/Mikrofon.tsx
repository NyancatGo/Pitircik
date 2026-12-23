import { useEffect, useState } from 'react';
import { Pressable, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import Animated, {
  Easing, useAnimatedStyle, useSharedValue, withSpring, withTiming, type SharedValue,
} from 'react-native-reanimated';

import { EN_COK_SN, type SesEvresi } from '@/src/bilesen/useSesliSoru';
import { salla, useCanli, useSaat } from '@/src/bilesen/useCanli';
import type { Tema } from '@/src/tema/renkler';
import { UcNokta } from './Hareketli';
import { Isaret } from './Ortak';

/** Parmak kayarken kaydı bırakmasın: yazma çubuğunun çok ötesine kadar basılı sayılır. */
const TUTMA_PAYI = { top: 260, bottom: 160, left: 420, right: 160 };

/** Basılı tutulan mikrofon. Kayıtta büyür, halkası sesle açılır. */
export function MikrofonTusu({ evre, duzey, kapali, tema, onBas, onBirak }: {
  evre: SesEvresi; duzey: SharedValue<number>; kapali: boolean; tema: Tema; onBas: () => void; onBirak: () => void;
}) {
  const canli = useCanli();
  const kayitta = evre === 'kayit';
  const acik = useSharedValue(0);
  useEffect(() => { acik.set(canli ? withSpring(kayitta ? 1 : 0, { duration: 320, dampingRatio: 0.5 }) : kayitta ? 1 : 0); }, [acik, canli, kayitta]);
  const tus = useAnimatedStyle(() => ({ transform: [{ scale: 1 + 0.16 * acik.value }] }));
  const halka = useAnimatedStyle(() => ({
    opacity: 0.32 * Math.min(1, acik.value),
    transform: [{ scale: 0.9 + acik.value * (0.25 + 0.75 * duzey.value) }],
  }));
  return (
    <View style={styles.yer}>
      <Animated.View pointerEvents="none" style={[styles.halka, { backgroundColor: tema.vurgu }, halka]} />
      <Animated.View style={tus}>
        <Pressable accessibilityRole="button" accessibilityLabel="Basılı tutup konuş"
          accessibilityHint="Bırakınca söylediğin yazıya çevrilip Pıtırcık'a sorulur"
          accessibilityState={{ disabled: kapali, busy: evre !== 'bos' }} disabled={kapali}
          onPressIn={onBas} onPressOut={onBirak} pressRetentionOffset={TUTMA_PAYI} hitSlop={6}
          style={[styles.tus, { backgroundColor: tema.anaEylem, opacity: kapali ? 0.45 : 1 }]}>
          <Isaret ad="mikrofon" renk={tema.eylemMetin} boyut={23} />
        </Pressable>
      </Animated.View>
    </View>
  );
}

/** Kayıt ve çeviri sürerken yazı kutusunun üstünü kaplar. */
export function KayitSeridi({ evre, duzey, tema }: { evre: SesEvresi; duzey: SharedValue<number>; tema: Tema }) {
  if (evre === 'bos') return null;
  return (
    <View pointerEvents="none" style={[styles.serit, { backgroundColor: tema.yuzey }]} accessibilityLiveRegion="polite">
      {evre === 'kayit' ? <Kayit duzey={duzey} tema={tema} /> : (
        <>
          <Text style={[styles.yazi, { color: tema.ikincilMetin }]}>{evre === 'ceviri' ? 'Yazıya çevriliyor' : 'Mikrofon açılıyor'}</Text>
          <UcNokta renk={tema.vurgu} />
        </>
      )}
    </View>
  );
}

function Kayit({ duzey, tema }: { duzey: SharedValue<number>; tema: Tema }) {
  const saat = useSaat(useCanli());
  const { width, fontScale } = useWindowDimensions();
  const [sn, setSn] = useState(0);
  const dolu = useSharedValue(0);
  useEffect(() => {
    const bas = Date.now();
    dolu.set(withTiming(1, { duration: EN_COK_SN * 1000, easing: Easing.linear }));
    const zaman = setInterval(() => setSn(Math.min(EN_COK_SN, Math.floor((Date.now() - bas) / 1000))), 200);
    return () => clearInterval(zaman);
  }, [dolu]);
  const nokta = useAnimatedStyle(() => ({ opacity: 0.65 + 0.35 * salla(saat.value, 60) }));
  const sure = useAnimatedStyle(() => ({ width: `${dolu.value * 100}%` }));
  return (
    <>
      <Animated.View style={[styles.nokta, { backgroundColor: tema.hata }, nokta]} />
      <Text style={[styles.sayac, { color: tema.metin }]}>0:0{sn}</Text>
      <View style={styles.cubuklar}>
        {[0, 1, 2, 3, 4, 5, 6, 7, 8].map((n) => <SesCubugu key={n} n={n} saat={saat} duzey={duzey} renk={tema.vurgu} />)}
      </View>
      {width / fontScale > 300 ? <Text numberOfLines={1} style={[styles.yazi, styles.esnek, { color: tema.ikincilMetin }]}>Bırakınca gider</Text> : null}
      <View style={[styles.sureIzi, { backgroundColor: tema.yuzey2 }]}>
        <Animated.View style={[styles.sureDolu, { backgroundColor: tema.vurgu }, sure]} />
      </View>
    </>
  );
}

function SesCubugu({ n, saat, duzey, renk }: { n: number; saat: SharedValue<number>; duzey: SharedValue<number>; renk: string }) {
  const stil = useAnimatedStyle(() => {
    const orta = 1 - Math.abs(n - 4) / 7;
    return { transform: [{ scaleY: 0.16 + duzey.value * orta * (0.62 + 0.38 * salla(saat.value, 170 + n * 23, n * 0.17)) }] };
  });
  return <Animated.View style={[styles.cubuk, { backgroundColor: renk }, stil]} />;
}

const styles = StyleSheet.create({
  yer: { width: 46, height: 46, alignItems: 'center', justifyContent: 'center' },
  halka: { position: 'absolute', width: 46, height: 46, borderRadius: 23 },
  tus: { width: 46, height: 46, borderRadius: 15, alignItems: 'center', justifyContent: 'center' },
  serit: { position: 'absolute', left: 6, right: 56, top: 6, bottom: 6, borderRadius: 15, flexDirection: 'row', alignItems: 'center', gap: 8, paddingHorizontal: 10, overflow: 'hidden' },
  nokta: { width: 9, height: 9, borderRadius: 5 },
  sayac: { fontSize: 15, lineHeight: 20, fontWeight: '800', fontVariant: ['tabular-nums'] },
  cubuklar: { flexDirection: 'row', alignItems: 'center', gap: 3 },
  cubuk: { width: 3, height: 28, borderRadius: 2 },
  yazi: { fontSize: 14, lineHeight: 20 },
  esnek: { flex: 1, textAlign: 'right' },
  sureIzi: { position: 'absolute', left: 10, right: 10, bottom: 0, height: 3, borderRadius: 2 },
  sureDolu: { height: 3, borderRadius: 2 },
});
