import { memo, useEffect, useMemo, useRef, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import Animated, {
  Easing, interpolate, useAnimatedStyle, useSharedValue, withDelay, withRepeat, withSequence, withSpring, withTiming,
  type SharedValue,
} from 'react-native-reanimated';

import { dalga, salla, useCanli, useSaat } from '@/src/bilesen/useCanli';
import { AGIZ_Y, gorunenYuz, oledYerlesim, stilModeli, YUZ_H, YUZ_W, type Yerlesim, type YuzModel } from './yuzModel';
import type { RobotDurumu, YuzStili } from '@/src/types/robot';
import { renkler } from '@/src/tema/renkler';

interface Props {
  durum?: RobotDurumu;
  cevrimici: boolean;
  koyu: boolean;
  mutluluk?: number;
  enerji?: number;
  sevilme?: number;
}

interface CizimProps {
  stil: YuzStili;
  koyu: boolean;
  /** Üzgün yüzde gözyaşı. Boşta yorgun yüz ağlamaz. */
  aglar?: boolean;
  /** Uygulama açılırken gözler kapalı bekler; açılış ekranı kalkınca ('basla') robot uyanır. */
  uyan?: 'bekle' | 'basla';
  /** Her artışında robot dürtülmüş gibi gözünü kırpar. */
  durtme?: number;
}

const KAPALI = 0.05;
const YAY = { duration: 340, dampingRatio: 0.62 } as const;
// Konuşma ritmi: hece gibi düzensiz açıklıklar. Aynı desen 1,2 sn'de bir döner.
const HECELER = [0.85, 0.25, 0.65, 0.1, 1, 0.4, 0.75, 0.2, 0.55, 0.05] as const;

export default function RobotYuzu({ durum, cevrimici, koyu, mutluluk, enerji, sevilme }: Props) {
  return <YuzCizimi stil={gorunenYuz(durum, cevrimici, mutluluk, enerji, sevilme).stil} aglar={durum === 'SAD'} koyu={koyu} />;
}

/** Ölçümler saniyede bir gelir; yüz aynı kaldıkça bu bileşen yeniden çizilmez. */
export const YuzCizimi = memo(function YuzCizimi({ stil, koyu, aglar = false, uyan, durtme = 0 }: CizimProps) {
  const canli = useCanli();
  const tema = koyu ? renkler.koyu : renkler.acik;
  // Çizilen yüz, gözler kapalıyken değişir: robot bir yüzden ötekine göz kırparak geçer.
  const [cizilen, setCizilen] = useState<YuzStili>(stil);
  const yer = oledYerlesim({ stil: cizilen });
  const model = stilModeli(cizilen);
  const saat = useSaat(canli && cizilen !== 'offline');

  const kapak = useSharedValue(uyan && canli ? KAPALI : 1);
  const bakX = useSharedValue(0);
  const bakY = useSharedValue(0);
  const agiz = useSharedValue(0);
  const sol = useSharedValue(yer.sol);
  const sag = useSharedValue(yer.sag);
  const ust = useSharedValue(yer.ust);
  const en = useSharedValue(yer.w);
  const boy = useSharedValue(yer.h);
  const kose = useSharedValue(yer.r);
  const mutlu = useSharedValue(model.mutluYay ? 1 : 0);
  const uzgun = useSharedValue(model.uzgunKapak ? 1 : 0);
  const sonuk = useSharedValue(cizilen === 'offline' ? 0.5 : 1);

  const gecis = useRef(false);
  const uyaniyor = useRef(uyan !== undefined);
  useEffect(() => {
    if (stil === cizilen) {
      // Yeni yüz çizildi (ya da gözler kapanırken eskisine dönüldü): kapak açılır.
      if (gecis.current && canli && !uyaniyor.current) kapak.set(withSpring(1, YAY));
      gecis.current = false;
      return;
    }
    gecis.current = true;
    if (canli) kapak.set(withTiming(KAPALI, { duration: 80, easing: Easing.in(Easing.quad) }));
    const zaman = setTimeout(() => setCizilen(stil), canli ? 85 : 0);
    return () => clearTimeout(zaman);
  }, [stil, cizilen, canli, kapak]);

  // Yeni yüzün ölçüleri. Yalnız çizilen yüz değişince çalışır, nabızda çalışmaz.
  useEffect(() => {
    const y = oledYerlesim({ stil: cizilen });
    const git = (deger: SharedValue<number>, hedef: number) => { deger.set(canli ? withSpring(hedef, YAY) : hedef); };
    git(sol, y.sol);
    git(sag, y.sag);
    git(ust, y.ust);
    git(en, y.w);
    git(boy, y.h);
    git(kose, y.r);
    const m = stilModeli(cizilen);
    git(mutlu, m.mutluYay ? 1 : 0);
    git(uzgun, m.uzgunKapak ? 1 : 0);
    sonuk.set(canli ? withTiming(cizilen === 'offline' ? 0.5 : 1, { duration: 260 }) : cizilen === 'offline' ? 0.5 : 1);
  }, [cizilen, canli, sol, sag, ust, en, boy, kose, mutlu, uzgun, sonuk]);

  // Uyanış yalnız ilk açılışta.
  useEffect(() => {
    if (!canli) {
      kapak.set(1);
      return;
    }
    // İlk durumla birlikte yüz de değişiyorsa önce o otursun; yoksa yüz değişimi uyanışı yarıda keser.
    if (!uyaniyor.current || uyan === 'bekle' || gecis.current) return;
    uyaniyor.current = false;
    kapak.set(withSequence(
      withDelay(420, withTiming(0.45, { duration: 260 })),
      withTiming(KAPALI, { duration: 160 }),
      withDelay(180, withSpring(1, YAY)),
    ));
  }, [cizilen, canli, uyan, kapak]);

  // Göz kırpma ve bakış: düzenli bir döngü değil, rastgele aralıklar. Uyurken ve özel gözlerde kapalı.
  useEffect(() => {
    if (!canli || !['idle', 'happy', 'sad', 'talking', 'listening', 'thinking'].includes(cizilen)) return;
    let kirpma: ReturnType<typeof setTimeout>;
    let bakis: ReturnType<typeof setTimeout>;
    const kirp = () => {
      const kapan = withTiming(KAPALI, { duration: 75, easing: Easing.in(Easing.quad) });
      const ac = withTiming(1, { duration: 140, easing: Easing.out(Easing.quad) });
      kapak.set(Math.random() < 0.22 ? withSequence(kapan, ac, kapan, ac) : withSequence(kapan, ac));
      kirpma = setTimeout(kirp, 1900 + Math.random() * 3300);
    };
    const bak = () => {
      const dusunur = cizilen === 'thinking';
      const genis = dusunur ? 15 : cizilen === 'talking' ? 5 : 11;
      const yon = Math.random() < 0.5 ? -1 : 1;
      const bekle = dusunur ? 520 + Math.random() * 500 : 700 + Math.random() * 900;
      const kay = (hedef: number) => withSequence(
        withTiming(hedef, { duration: 170, easing: Easing.out(Easing.cubic) }),
        withDelay(bekle, withTiming(0, { duration: 240, easing: Easing.inOut(Easing.quad) })),
      );
      bakX.set(kay(yon * genis * (0.6 + Math.random() * 0.4)));
      bakY.set(kay(dusunur ? -9 - Math.random() * 4 : (Math.random() - 0.5) * 9));
      bakis = setTimeout(bak, bekle + (dusunur ? 500 : 1700 + Math.random() * 2600));
    };
    kirpma = setTimeout(kirp, 1500 + Math.random() * 1500);
    bakis = setTimeout(bak, cizilen === 'thinking' ? 250 : 1200 + Math.random() * 1200);
    return () => {
      clearTimeout(kirpma);
      clearTimeout(bakis);
      bakX.set(withTiming(0, { duration: 200 }));
      bakY.set(withTiming(0, { duration: 200 }));
    };
  }, [cizilen, canli, kapak, bakX, bakY]);

  useEffect(() => {
    if (model.konusuyor && canli) {
      agiz.set(withRepeat(withSequence(...HECELER.map((h, n) => withTiming(h, { duration: 95 + (n % 3) * 30, easing: Easing.inOut(Easing.quad) }))), -1, false));
    } else {
      const hedef = model.konusuyor ? 0.4 : 0;
      agiz.set(canli ? withTiming(hedef, { duration: 140 }) : hedef);
    }
  }, [model.konusuyor, canli, agiz]);

  useEffect(() => {
    if (!durtme || !canli) return;
    kapak.set(withSequence(withTiming(KAPALI, { duration: 60 }), withDelay(110, withSpring(1, YAY))));
  }, [durtme, canli, kapak]);

  const govde = useAnimatedStyle(() => ({
    opacity: sonuk.value,
    transform: [
      { translateX: bakX.value },
      { translateY: bakY.value },
      { rotate: `${cizilen === 'dizzy' ? 5 * salla(saat.value, 70) : cizilen === 'listening' ? 1.6 * salla(saat.value, 22) : 0}deg` },
      { scale: cizilen === 'listening' ? 1 + 0.018 * salla(saat.value, 44) : cizilen === 'love' ? 1 + 0.02 * salla(saat.value, 60) : 1 },
    ],
  }));

  const olcu = useMemo(() => ({ sol, sag, ust, en, boy, kose, kapak, mutlu, uzgun }), [sol, sag, ust, en, boy, kose, kapak, mutlu, uzgun]);
  const blok = !(model.kalp || model.spiral || model.uyku);
  const gulen = model.mutluYay || model.kalp;

  return (
    <View
      style={[styles.yuz, { backgroundColor: tema.yuzZemin, borderColor: tema.kenar }]}
      accessibilityLabel={`Pıtırcık yüzü: ${stil}`}
      accessibilityRole="image"
      testID={`yuz-${stil}`}>
      <Animated.View style={[styles.icYuz, govde]}>
        {blok ? (
          <>
            <Goz yan={0} olcu={olcu} renk={tema.goz} zemin={tema.yuzZemin} />
            <Goz yan={1} olcu={olcu} renk={tema.goz} zemin={tema.yuzZemin} />
          </>
        ) : (
          <>
            <OzelGoz model={model} yer={yer} yan={0} kapak={kapak} saat={saat} renk={model.kalp ? tema.kalp : tema.goz} />
            <OzelGoz model={model} yer={yer} yan={1} kapak={kapak} saat={saat} renk={model.kalp ? tema.kalp : tema.goz} />
          </>
        )}
        {gulen ? (
          <Beliren canli={canli}>
            <View style={[styles.yanak, { left: 26, backgroundColor: tema.yanak }]} />
            <View style={[styles.yanak, { right: 26, backgroundColor: tema.yanak }]} />
            <Yay genis={46} boy={15} cap={62} kalin={6} yon="alt" renk={tema.goz} style={{ left: (YUZ_W - 46) / 2, top: AGIZ_Y - 4 }} />
          </Beliren>
        ) : null}
        {model.uzgunKapak ? (
          <Beliren canli={canli}>
            <Yay genis={40} boy={13} cap={54} kalin={6} yon="ust" renk={tema.goz} style={{ left: (YUZ_W - 40) / 2, top: AGIZ_Y - 2 }} />
            {aglar ? <Gozyasi saat={saat} sol={yer.sol + 10} ust={yer.ust + yer.h - 4} renk={tema.gozyasi} /> : null}
          </Beliren>
        ) : null}
        {model.konusuyor ? <Agiz acik={agiz} renk={tema.goz} /> : null}
        {cizilen === 'surprised' || model.spiral || model.uyku ? (
          <Beliren canli={canli} orta={AGIZ_Y}>
            <Halka boyut={model.uyku ? 18 : model.spiral ? 30 : 40} kalin={model.uyku ? 4 : 7} saat={saat} nefes={model.uyku} renk={tema.goz} />
          </Beliren>
        ) : null}
        {cizilen === 'thinking' ? <Dusunce saat={saat} renk={tema.goz} /> : null}
        {model.uyku ? <Uyku saat={saat} renk={tema.goz} /> : null}
      </Animated.View>
    </View>
  );
});

interface Olcu {
  sol: SharedValue<number>;
  sag: SharedValue<number>;
  ust: SharedValue<number>;
  en: SharedValue<number>;
  boy: SharedValue<number>;
  kose: SharedValue<number>;
  kapak: SharedValue<number>;
  mutlu: SharedValue<number>;
  uzgun: SharedValue<number>;
}

/** Robotun düz blok gözü. Kapaklar zemin renginde ve gözden taşar, kenarda ince çizgi kalmaz. */
function Goz({ yan, olcu, renk, zemin }: { yan: 0 | 1; olcu: Olcu; renk: string; zemin: string }) {
  const { sol, sag, ust, en, boy, kose, kapak, mutlu, uzgun } = olcu;
  const goz = useAnimatedStyle(() => ({
    width: en.value,
    height: boy.value,
    borderRadius: Math.max(0, kose.value),
    transform: [
      { translateX: yan === 0 ? sol.value : sag.value },
      { translateY: ust.value },
      { scaleY: kapak.value },
      { scaleX: 1 + 0.1 * (1 - Math.min(1, kapak.value)) },
    ],
  }));
  const gulen = useAnimatedStyle(() => ({ opacity: mutlu.value > 0.02 ? 1 : 0, transform: [{ translateY: (1 - mutlu.value) * boy.value * 0.6 }] }));
  const dusen = useAnimatedStyle(() => ({
    opacity: uzgun.value > 0.02 ? 1 : 0,
    transform: [{ translateY: (uzgun.value - 1) * boy.value * 0.5 }, { rotate: yan === 0 ? '-17deg' : '17deg' }],
  }));
  return (
    <Animated.View testID={yan === 0 ? 'sol-goz' : 'sag-goz'} style={[styles.goz, { backgroundColor: renk }, goz]}>
      <Animated.View style={[styles.mutluKesme, { backgroundColor: zemin }, gulen]} />
      <Animated.View style={[styles.uzgunKesme, { backgroundColor: zemin }, dusen]} />
    </Animated.View>
  );
}

/** Blok olmayan gözler: kalp, sarmal ve uyku yayı. */
function OzelGoz({ model: { kalp, spiral }, yer, yan, kapak, saat, renk }: {
  model: YuzModel; yer: Yerlesim; yan: 0 | 1; kapak: SharedValue<number>; saat: SharedValue<number>; renk: string;
}) {
  const hareket = useAnimatedStyle(() => {
    if (kalp) {
      // Kalp atışı: iki kısa vuruş, sonra ara.
      const p = dalga(saat.value, 55);
      const vurus = interpolate(p, [0, 0.1, 0.22, 0.34, 0.5, 1], [1, 1.17, 1, 1.12, 1, 1]);
      return { transform: [{ scale: vurus }, { scaleY: kapak.value }] };
    }
    if (spiral) return { transform: [{ scaleY: kapak.value }, { rotate: `${360 * dalga(saat.value, 46)}deg` }] };
    return { transform: [{ translateY: 3 * salla(saat.value, 15) }] };
  });
  return (
    <Animated.View testID={yan === 0 ? 'sol-goz' : 'sag-goz'}
      style={[styles.ozel, { left: yan === 0 ? yer.sol : yer.sag, top: yer.ust, width: yer.w, height: yer.h }, hareket]}>
      {kalp ? <Kalp boyut={yer.w * 0.92} renk={renk} /> : spiral ? <Sarmal boyut={yer.w} renk={renk} />
        : <Yay genis={yer.w * 0.78} boy={yer.w * 0.24} cap={yer.w * 0.94} kalin={7} yon="alt" renk={renk} />}
    </Animated.View>
  );
}

/** İki daire ve bir kare. Yazı tipi kalbi telefonda emojiye dönüşebildiği için çizilir. */
export function Kalp({ boyut, renk }: { boyut: number; renk: string }) {
  const a = boyut / 1.707;
  const orta = boyut / 2;
  const y = a * 0.854;
  const daire = { position: 'absolute' as const, width: a, height: a, borderRadius: a / 2, backgroundColor: renk, top: y - 0.854 * a };
  return (
    <View testID="kalp" style={{ width: boyut, height: a * 1.561 }}>
      <View style={[daire, { left: orta - 0.854 * a }]} />
      <View style={[daire, { left: orta - 0.146 * a }]} />
      <View style={{ position: 'absolute', left: orta - a / 2, top: y - a / 2, width: a, height: a, backgroundColor: renk, borderRadius: a * 0.06, transform: [{ rotate: '45deg' }] }} />
    </View>
  );
}

/** Tam halkanın bir dilimi. Kenarlık yerine kırpma kullanır, her cihazda aynı çizilir. */
function Yay({ genis, boy, cap, kalin, yon, renk, style }: {
  genis: number; boy: number; cap: number; kalin: number; yon: 'alt' | 'ust'; renk: string; style?: { left: number; top: number };
}) {
  return (
    <View style={[{ width: genis, height: boy, overflow: 'hidden' }, style && [styles.goz, style]]}>
      <View style={{ position: 'absolute', left: (genis - cap) / 2, top: yon === 'alt' ? boy - cap : 0, width: cap, height: cap, borderRadius: cap / 2, borderWidth: kalin, borderColor: renk }} />
    </View>
  );
}

/** Yarım halkalar uç uca: her yarım tur bir adım büyür. */
function Sarmal({ boyut, renk }: { boyut: number; renk: string }) {
  const kalin = boyut * 0.085;
  const adim = boyut * 0.078;
  const orta = boyut / 2 + adim / 2;
  return (
    <View testID="sarmal" style={{ width: boyut, height: boyut }}>
      {[1, 2, 3, 4, 5, 6].map((n) => {
        const r = adim * n + kalin / 2;
        const ustte = n % 2 === 1;
        const cx = ustte ? orta : orta - adim;
        return (
          <Yay key={n} genis={r * 2} boy={r} cap={r * 2} kalin={kalin} yon={ustte ? 'ust' : 'alt'} renk={renk}
            style={{ left: cx - r, top: ustte ? boyut / 2 - r : boyut / 2 }} />
        );
      })}
    </View>
  );
}

/** Ağız, yanak gibi parçalar yerinde büyüyerek belirir. */
function Beliren({ canli, orta = YUZ_H / 2, children }: { canli: boolean; orta?: number; children: React.ReactNode }) {
  const p = useSharedValue(canli ? 0 : 1);
  useEffect(() => { p.set(canli ? withSpring(1, { duration: 300, dampingRatio: 0.55 }) : 1); }, [canli, p]);
  const stil = useAnimatedStyle(() => ({
    opacity: Math.min(1, p.value * 1.6),
    transform: [{ translateY: (1 - p.value) * (orta - YUZ_H / 2) }, { scale: 0.5 + 0.5 * p.value }],
  }));
  return <Animated.View pointerEvents="none" style={[StyleSheet.absoluteFill, stil]}>{children}</Animated.View>;
}

function Agiz({ acik, renk }: { acik: SharedValue<number>; renk: string }) {
  const stil = useAnimatedStyle(() => {
    const h = 8 + acik.value * 30;
    const w = 74 - acik.value * 8;
    return { height: h, width: w, left: (YUZ_W - w) / 2, top: AGIZ_Y - h / 2, borderRadius: Math.min(h / 2, 15) };
  });
  return <Animated.View testID="agiz" style={[styles.goz, { backgroundColor: renk }, stil]} />;
}

function Halka({ boyut, kalin, saat, nefes, renk }: { boyut: number; kalin: number; saat: SharedValue<number>; nefes: boolean; renk: string }) {
  const stil = useAnimatedStyle(() => ({ transform: [{ scale: nefes ? 1 + 0.22 * salla(saat.value, 15) : 1 + 0.06 * salla(saat.value, 60) }] }));
  return (
    <Animated.View style={[{ position: 'absolute', left: (YUZ_W - boyut) / 2, top: AGIZ_Y - boyut / 2, width: boyut, height: boyut,
      borderRadius: boyut / 2, borderWidth: kalin, borderColor: renk }, stil]} />
  );
}

function Gozyasi({ saat, sol, ust, renk }: { saat: SharedValue<number>; sol: number; ust: number; renk: string }) {
  const stil = useAnimatedStyle(() => {
    const p = dalga(saat.value, 20);
    return {
      opacity: interpolate(p, [0, 0.12, 0.62, 0.78, 1], [0, 1, 1, 0, 0]),
      transform: [
        { translateY: interpolate(p, [0, 0.3, 0.78, 1], [0, 4, 46, 46]) },
        { scale: interpolate(p, [0, 0.25, 1], [0.3, 1, 1]) },
        { rotate: '45deg' },
      ],
    };
  });
  return <Animated.View style={[styles.damla, { left: sol, top: ust, backgroundColor: renk }, stil]} />;
}

function Dusunce({ saat, renk }: { saat: SharedValue<number>; renk: string }) {
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      {[0, 1, 2].map((n) => <DusunceNoktasi key={n} n={n} saat={saat} renk={renk} />)}
    </View>
  );
}

function DusunceNoktasi({ n, saat, renk }: { n: number; saat: SharedValue<number>; renk: string }) {
  const stil = useAnimatedStyle(() => {
    const p = Math.max(0, salla(saat.value, 50, -n * 0.16));
    return { opacity: 0.35 + 0.65 * p, transform: [{ translateY: -7 * p }, { scale: 0.85 + 0.25 * p }] };
  });
  return <Animated.View style={[styles.nokta, { left: YUZ_W / 2 - 28 + n * 22, backgroundColor: renk }, stil]} />;
}

function Uyku({ saat, renk }: { saat: SharedValue<number>; renk: string }) {
  return (
    <View pointerEvents="none" style={StyleSheet.absoluteFill}>
      {[0, 1, 2].map((n) => <UykuHarfi key={n} n={n} saat={saat} renk={renk} />)}
    </View>
  );
}

function UykuHarfi({ n, saat, renk }: { n: number; saat: SharedValue<number>; renk: string }) {
  const stil = useAnimatedStyle(() => {
    const p = dalga(saat.value, 17, n / 3);
    return {
      opacity: saat.value === 0 ? 0.8 : Math.sin(p * Math.PI) * 0.95,
      transform: [{ translateX: p * 30 + 3 * Math.sin(p * 9) }, { translateY: 22 - p * 48 }, { scale: 0.6 + p * 0.75 }],
    };
  });
  return <Animated.Text allowFontScaling={false} style={[styles.uykuYazi, { left: YUZ_W - 78, color: renk }, stil]}>z</Animated.Text>;
}

const styles = StyleSheet.create({
  yuz: { width: YUZ_W, height: YUZ_H, borderRadius: 28, borderWidth: 1, overflow: 'hidden', alignSelf: 'center' },
  icYuz: { width: YUZ_W, height: YUZ_H },
  goz: { position: 'absolute', left: 0, top: 0 },
  ozel: { position: 'absolute', alignItems: 'center', justifyContent: 'center' },
  mutluKesme: { position: 'absolute', left: -6, right: -6, top: '47%', height: '75%', borderTopLeftRadius: 44, borderTopRightRadius: 44 },
  uzgunKesme: { position: 'absolute', left: '-25%', right: '-25%', top: '-34%', height: '56%' },
  yanak: { position: 'absolute', top: AGIZ_Y - 21, width: 36, height: 19, borderRadius: '50%', opacity: 0.72 },
  damla: { position: 'absolute', width: 12, height: 12, borderRadius: 6, borderTopLeftRadius: 0 },
  nokta: { position: 'absolute', top: AGIZ_Y - 4, width: 12, height: 12, borderRadius: 6 },
  uykuYazi: { position: 'absolute', top: 14, fontSize: 24, fontWeight: '800' },
});
