import { useEffect, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';
import Animated, {
  Easing, interpolate, useAnimatedStyle, useReducedMotion, useSharedValue, withSequence, withSpring, withTiming,
  type SharedValue,
} from 'react-native-reanimated';

import { Isaret } from './Ortak';
import type { Tema } from '@/src/tema/renkler';
import { oyunYazisi, type OyunSonucu, type Secim } from '@/src/veri/oyun';

/**
 * `no` her oyunda artar: aynı sonuç üst üste gelse de sahne yeniden oynar.
 * `ornek`: sonucu robot değil telefon üretti. Örnek moddan çıkılınca gerçek sonuçmuş gibi kalmasın diye sonuçla taşınır.
 */
export type OynananOyun = OyunSonucu & { no: number; ornek: boolean };

// Robotun ekranındaki oyun 2,2 sn sürüyor; telefon onay beklediği için biraz daha kısa oynar.
const SURE = { zar: 1150, yazitura: 1300, tkm: 1200 } as const;
const HENUZ = { zar: 'Zarlar yuvarlanıyor…', yazitura: 'Para havada…', tkm: '' } as const;
const TKM_SAYIM = ['Taş…', 'Kâğıt…', 'Makas!'] as const;

export default function OyunSahnesi({ oyun, tema }: { oyun: OynananOyun; tema: Tema }) {
  return <Oyun key={oyun.no} oyun={oyun} tema={tema} ornek={oyun.ornek} />;
}

function Oyun({ oyun, tema, ornek }: { oyun: OyunSonucu; tema: Tema; ornek: boolean }) {
  const azalt = useReducedMotion();
  const [bitti, setBitti] = useState(azalt);
  const [adim, setAdim] = useState(0);
  const p = useSharedValue(azalt ? 1 : 0);
  const sonuc = useSharedValue(azalt ? 1 : 0);

  useEffect(() => {
    if (azalt) return;
    p.set(withTiming(1, { duration: SURE[oyun.tur], easing: Easing.linear }));
    const zaman = setInterval(() => setAdim((n) => n + 1), oyun.tur === 'tkm' ? SURE.tkm / 3 : 80);
    const son = setTimeout(() => {
      clearInterval(zaman);
      setBitti(true);
      sonuc.set(withSpring(1, { duration: 380, dampingRatio: 0.45 }));
    }, SURE[oyun.tur]);
    return () => { clearInterval(zaman); clearTimeout(son); };
  }, [azalt, oyun.tur, p, sonuc]);

  const yaziStili = useAnimatedStyle(() => ({ transform: [{ scale: 0.92 + 0.08 * sonuc.value }] }));
  const ara = oyun.tur === 'tkm' ? TKM_SAYIM[Math.min(adim, 2)] : HENUZ[oyun.tur];

  return (
    <View style={[styles.kutu, { backgroundColor: tema.yuzey2, borderColor: tema.kenar }]}>
      <View style={styles.alan} pointerEvents="none">
        {oyun.tur === 'zar' ? oyun.sonuclar.map((n, i) => (
          <Zar key={i} i={i} adet={oyun.sonuclar.length} yuz={bitti ? n : (adim * (i + 2) + i * 3) % 6 + 1} p={p} sonuc={sonuc} tema={tema} />
        )) : oyun.tur === 'yazitura' ? <Para tura={oyun.sonuc === 'tura'} p={p} sonuc={sonuc} tema={tema} />
          : <Tkm oyuncu={oyun.oyuncu} robot={oyun.robot} sonucAdi={oyun.sonuc} bitti={bitti} p={p} sonuc={sonuc} tema={tema} />}
      </View>
      <Animated.View style={yaziStili} accessibilityLiveRegion="polite">
        <Text style={[styles.yazi, { color: bitti ? tema.metin : tema.ikincilMetin }]}>{bitti ? oyunYazisi(oyun) : ara}</Text>
      </Animated.View>
      {ornek ? <Text style={[styles.ornek, { color: tema.ikincilMetin }]}>Örnek mod · sonucu telefon seçti</Text> : null}
    </View>
  );
}

const PIP: Record<number, readonly (readonly [number, number])[]> = {
  1: [[1, 1]],
  2: [[0, 0], [2, 2]],
  3: [[0, 0], [1, 1], [2, 2]],
  4: [[0, 0], [0, 2], [2, 0], [2, 2]],
  5: [[0, 0], [0, 2], [1, 1], [2, 0], [2, 2]],
  6: [[0, 0], [0, 1], [0, 2], [2, 0], [2, 1], [2, 2]],
};

/** Zar iki yandan seke seke gelir, sonuçta küçük bir sıçrama yapar. */
function Zar({ i, adet, yuz, p, sonuc, tema }: {
  i: number; adet: number; yuz: number; p: SharedValue<number>; sonuc: SharedValue<number>; tema: Tema;
}) {
  const yon = i % 2 ? 1 : -1;
  const x = (i - (adet - 1) / 2) * 78;
  const stil = useAnimatedStyle(() => {
    const kalan = Math.pow(1 - p.value, 2);
    const sekme = Math.abs(Math.sin(p.value * Math.PI * 3 + i * 0.35)) * (1 - p.value) * 46;
    return {
      transform: [
        { translateX: x + yon * 150 * kalan },
        { translateY: -sekme },
        { rotate: `${yon * (620 * kalan) + (i % 2 ? 5 : -6) * p.value}deg` },
        { scale: 1 + 0.12 * Math.sin(Math.min(1, sonuc.value) * Math.PI) },
      ],
    };
  });
  return (
    <Animated.View style={[styles.zar, { backgroundColor: tema.anaEylem }, stil]}>
      {PIP[yuz].map(([a, b]) => <View key={a + '-' + b} style={[styles.pip, { left: 10 + a * 13, top: 10 + b * 13, backgroundColor: tema.eylemMetin }]} />)}
    </Animated.View>
  );
}

/** Para havaya atılır: genişliği değil boyu daralıp açılır, yüzü tam yarım turda değişir. */
function Para({ tura, p, sonuc, tema }: { tura: boolean; p: SharedValue<number>; sonuc: SharedValue<number>; tema: Tema }) {
  const donus = tura ? 9 : 8;
  const para = useAnimatedStyle(() => {
    const aci = Math.PI * donus * (1 - Math.pow(1 - p.value, 1.6));
    return { transform: [{ translateY: 6 - 56 * Math.sin(Math.PI * p.value) }, { scaleY: Math.max(0.06, Math.abs(Math.cos(aci))) }, { scale: 1 + 0.1 * Math.sin(Math.min(1, sonuc.value) * Math.PI) }] };
  });
  const onu = useAnimatedStyle(() => ({ opacity: Math.cos(Math.PI * donus * (1 - Math.pow(1 - p.value, 1.6))) >= 0 ? 1 : 0 }));
  const arka = useAnimatedStyle(() => ({ opacity: Math.cos(Math.PI * donus * (1 - Math.pow(1 - p.value, 1.6))) >= 0 ? 0 : 1 }));
  const golge = useAnimatedStyle(() => ({ opacity: 0.5 - 0.35 * Math.sin(Math.PI * p.value), transform: [{ scaleX: 1 - 0.4 * Math.sin(Math.PI * p.value) }] }));
  return (
    <>
      <Animated.View style={[styles.golge, { backgroundColor: tema.ikincilMetin }, golge]} />
      <Animated.View style={[styles.para, { backgroundColor: tema.anaEylem, borderColor: tema.vurgu }, para]}>
        {([['YAZI', onu], ['TURA', arka]] as const).map(([ad, stil]) => (
          <Animated.View key={ad} testID={'para-' + ad} style={[styles.paraYuz, { borderColor: tema.eylemMetin }, stil]}>
            <Text allowFontScaling={false} style={[styles.paraSus, { color: tema.eylemMetin }]}>{ad === 'TURA' ? '✦' : '✦ ✦'}</Text>
            <Text allowFontScaling={false} style={[styles.paraYazi, { color: tema.eylemMetin }]}>{ad}</Text>
          </Animated.View>
        ))}
      </Animated.View>
    </>
  );
}

function Tkm({ oyuncu, robot, sonucAdi, bitti, p, sonuc, tema }: {
  oyuncu: Secim; robot: Secim; sonucAdi: 'kazandin' | 'kaybettin' | 'berabere'; bitti: boolean;
  p: SharedValue<number>; sonuc: SharedValue<number>; tema: Tema;
}) {
  return (
    <>
      <TkmKarti ad="Sen" yan={-1} secim={oyuncu} bitti={bitti} durum={sonucAdi === 'berabere' ? 0 : sonucAdi === 'kazandin' ? 1 : -1} p={p} sonuc={sonuc} tema={tema} />
      <TkmKarti ad="Pıtırcık" yan={1} secim={robot} bitti={bitti} durum={sonucAdi === 'berabere' ? 0 : sonucAdi === 'kazandin' ? -1 : 1} p={p} sonuc={sonuc} tema={tema} />
    </>
  );
}

/** `durum` 1 kazanan, -1 kaybeden, 0 berabere. Sayım boyunca kartlar üç kez iner kalkar. */
function TkmKarti({ ad, yan, secim, bitti, durum, p, sonuc, tema }: {
  ad: string; yan: -1 | 1; secim: Secim; bitti: boolean; durum: -1 | 0 | 1; p: SharedValue<number>; sonuc: SharedValue<number>; tema: Tema;
}) {
  const stil = useAnimatedStyle(() => ({
    opacity: durum === -1 ? 1 - 0.45 * Math.min(1, sonuc.value) : 1,
    transform: [
      { translateX: yan * 62 },
      { translateY: -13 * Math.abs(Math.sin(p.value * Math.PI * 3)) * (p.value < 1 ? 1 : 0) },
      { rotate: `${yan * interpolate(Math.abs(Math.sin(p.value * Math.PI * 3)), [0, 1], [0, p.value < 1 ? 7 : 0])}deg` },
      { scale: 1 + (durum === 1 ? 0.09 : durum === -1 ? -0.07 : 0) * sonuc.value },
    ],
  }));
  return (
    <Animated.View testID={yan === -1 ? 'tkm-sen' : 'tkm-robot'} needsOffscreenAlphaCompositing style={[styles.tkm, { backgroundColor: tema.yuzey, borderColor: bitti && durum === 1 ? tema.basari : tema.kenar }, stil]}>
      <View style={styles.tkmSimge}>
        {bitti ? <Beliren><SecimSimgesi secim={secim} tema={tema} /></Beliren> : <Text allowFontScaling={false} style={[styles.soru, { color: tema.vurgu }]}>?</Text>}
      </View>
      <Text allowFontScaling={false} style={[styles.tkmAd, { color: tema.ikincilMetin }]}>{ad}</Text>
    </Animated.View>
  );
}

function Beliren({ children }: { children: React.ReactNode }) {
  const azalt = useReducedMotion();
  const p = useSharedValue(azalt ? 1 : 0);
  useEffect(() => { if (!azalt) p.set(withSequence(withTiming(1.22, { duration: 130 }), withSpring(1, { duration: 300, dampingRatio: 0.5 }))); }, [azalt, p]);
  const stil = useAnimatedStyle(() => ({ opacity: Math.min(1, p.value), transform: [{ scale: p.value }] }));
  return <Animated.View style={stil}>{children}</Animated.View>;
}

function SecimSimgesi({ secim, tema }: { secim: Secim; tema: Tema }) {
  if (secim === 'makas') return <View testID="secim-makas"><Isaret ad="makas" renk={tema.vurgu} boyut={44} /></View>;
  if (secim === 'kagit') {
    return (
      <View testID="secim-kagit" style={[styles.kagit, { backgroundColor: tema.goz, borderColor: tema.ikincilMetin }]}>
        {[22, 26, 16].map((w, n) => <View key={n} style={{ width: w, height: 3, borderRadius: 2, backgroundColor: tema.yanak }} />)}
      </View>
    );
  }
  return (
    <View testID="secim-tas" style={[styles.tas, { backgroundColor: tema.ikincilMetin }]}>
      <View style={[styles.tasIsik, { backgroundColor: tema.yuzey }]} />
    </View>
  );
}

const styles = StyleSheet.create({
  kutu: { borderWidth: 1, borderRadius: 18, paddingTop: 10, paddingBottom: 13, paddingHorizontal: 12, alignItems: 'center', gap: 4, overflow: 'hidden' },
  alan: { height: 112, alignSelf: 'stretch', alignItems: 'center', justifyContent: 'center' },
  yazi: { fontSize: 17, lineHeight: 23, fontWeight: '800', textAlign: 'center' },
  ornek: { fontSize: 12, lineHeight: 17, textAlign: 'center' },
  zar: { position: 'absolute', width: 56, height: 56, borderRadius: 15 },
  pip: { position: 'absolute', width: 10, height: 10, borderRadius: 5 },
  golge: { position: 'absolute', bottom: 6, width: 64, height: 8, borderRadius: 4 },
  para: { position: 'absolute', width: 78, height: 78, borderRadius: 39, borderWidth: 4, alignItems: 'center', justifyContent: 'center' },
  paraYuz: { position: 'absolute', width: 60, height: 60, borderRadius: 30, borderWidth: 1.5, borderStyle: 'dashed', alignItems: 'center', justifyContent: 'center' },
  paraSus: { fontSize: 9, lineHeight: 11 },
  paraYazi: { fontSize: 15, lineHeight: 19, fontWeight: '900', letterSpacing: 0.4 },
  tkm: { position: 'absolute', width: 100, height: 100, borderRadius: 20, borderWidth: 2, alignItems: 'center', justifyContent: 'center', gap: 3 },
  tkmSimge: { height: 56, alignItems: 'center', justifyContent: 'center' },
  tkmAd: { fontSize: 12, lineHeight: 16, fontWeight: '700' },
  soru: { fontSize: 36, lineHeight: 44, fontWeight: '900' },
  kagit: { width: 40, height: 50, borderRadius: 6, borderWidth: 1, alignItems: 'flex-start', justifyContent: 'center', gap: 6, paddingLeft: 6 },
  tas: { width: 56, height: 42, borderTopLeftRadius: 28, borderTopRightRadius: 15, borderBottomLeftRadius: 12, borderBottomRightRadius: 17, transform: [{ rotate: '-6deg' }] },
  tasIsik: { position: 'absolute', left: 14, top: 9, width: 13, height: 5, borderRadius: 3, opacity: 0.45, transform: [{ rotate: '-28deg' }] },
});
