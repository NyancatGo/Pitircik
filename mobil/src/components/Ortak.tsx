import { useState } from 'react';
import { router } from 'expo-router';
import { Pressable, StyleSheet, Text, View, type StyleProp, type ViewStyle } from 'react-native';
import { SymbolView } from 'expo-symbols';
import * as Haptics from 'expo-haptics';
import Animated from 'react-native-reanimated';
import { useBasma } from './Hareketli';
import { piti, type Tema } from '@/src/tema/renkler';

const isaretler = {
  geri: { ios: 'chevron.left', android: 'chevron_left', web: 'chevron_left' },
  beyin: { ios: 'brain', android: 'psychology', web: 'psychology' },
  sunum: { ios: 'play.rectangle', android: 'slideshow', web: 'slideshow' },
  sinyal: { ios: 'waveform.path.ecg', android: 'monitor_heart', web: 'monitor_heart' },
  deney: { ios: 'flask', android: 'science', web: 'science' },
  qr: { ios: 'qrcode.viewfinder', android: 'qr_code_scanner', web: 'qr_code_scanner' },
  sohbet: { ios: 'bubble.left', android: 'chat', web: 'chat' },
  baglanti: { ios: 'link', android: 'link', web: 'link' },
  yenile: { ios: 'arrow.clockwise', android: 'refresh', web: 'refresh' },
  ok: { ios: 'arrow.right', android: 'arrow_forward', web: 'arrow_forward' },
  gonder: { ios: 'arrow.up', android: 'arrow_upward', web: 'arrow_upward' },
  mikrofon: { ios: 'mic.fill', android: 'mic', web: 'mic' },
  zar: { ios: 'die.face.5', android: 'casino', web: 'casino' },
  para: { ios: 'circle.lefthalf.filled', android: 'toll', web: 'toll' },
  nefes: { ios: 'wind', android: 'air', web: 'air' },
  ses: { ios: 'speaker.wave.2', android: 'volume_up', web: 'volume_up' },
  oyun: { ios: 'gamecontroller', android: 'sports_esports', web: 'sports_esports' },
  makas: { ios: 'scissors', android: 'content_cut', web: 'content_cut' },
  saat: { ios: 'timer', android: 'timer', web: 'timer' },
  liste: { ios: 'checklist', android: 'checklist', web: 'checklist' },
  yuz: { ios: 'face.smiling', android: 'sentiment_satisfied', web: 'sentiment_satisfied' },
  ayar: { ios: 'gearshape', android: 'settings', web: 'settings' },
} as const;

export type IsaretAdi = keyof typeof isaretler;

export function Isaret({ ad, renk, boyut = 21 }: { ad: IsaretAdi; renk: string; boyut?: number }) {
  return <SymbolView name={isaretler[ad]} size={boyut} tintColor={renk} />;
}

export function PitiSimge({ boyut = 42 }: { boyut?: number }) {
  return (
    <View style={[styles.piti, { width: boyut, height: boyut, borderRadius: boyut * 0.33, gap: boyut * 0.12 }]} accessible={false}>
      <View style={[styles.goz, { width: boyut * 0.16, height: boyut * 0.28 }]} />
      <View style={[styles.goz, { width: boyut * 0.16, height: boyut * 0.28 }]} />
    </View>
  );
}

export function GeriTusu({ tema }: { tema: Tema }) {
  return (
    <Pressable accessibilityRole="button" accessibilityLabel="Geri"
      onPress={() => router.canGoBack() ? router.back() : router.replace('/')}
      style={({ pressed }) => [styles.geri, { backgroundColor: pressed ? tema.vurguYumusak : tema.yuzey, borderColor: tema.kenar }]}>
      <Isaret ad="geri" renk={tema.vurgu} boyut={20} />
      <Text style={{ color: tema.metin, fontWeight: '700' }}>Geri</Text>
    </Pressable>
  );
}

export function SayfaBasligi({ ad, aciklama, tema }: { ad: string; aciklama?: string; tema: Tema }) {
  return (
    <View style={styles.sayfaBasligi}>
      <Text accessibilityRole="header" style={[styles.sayfaAdi, { color: tema.metin }]}>{ad}</Text>
      {aciklama ? <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>{aciklama}</Text> : null}
    </View>
  );
}

export function Rozet({ ad, aktif, renk, tema }: { ad: string; aktif: boolean; renk?: string; tema: Tema }) {
  return (
    <View style={[styles.rozet, { backgroundColor: tema.yuzey, borderColor: tema.kenar }]} accessibilityLabel={`${ad}: ${aktif ? 'bağlı' : 'bağlı değil'}`}>
      <View style={[styles.nokta, { backgroundColor: aktif ? (renk ?? tema.basari) : tema.hata }]} />
      <Text style={[styles.rozetMetin, { color: tema.metin }]}>{ad}</Text>
    </View>
  );
}

export function Tus({ ad, onPress, tema, ikincil = false, disabled = false, accessibilityHint, simge }: {
  ad: string;
  onPress: () => void;
  tema: Tema;
  ikincil?: boolean;
  disabled?: boolean;
  accessibilityHint?: string;
  simge?: IsaretAdi;
}) {
  const metin = ikincil ? tema.metin : tema.eylemMetin;
  const { stil, ...basma } = useBasma();
  return (
    <Animated.View style={stil}>
      <Pressable
        {...basma}
        onPress={() => {
          Haptics.selectionAsync().catch(() => undefined);
          onPress();
        }}
        disabled={disabled}
        accessibilityRole="button"
        accessibilityLabel={ad}
        accessibilityState={{ disabled }}
        accessibilityHint={accessibilityHint}
        style={({ pressed }) => [
          styles.tus,
          { backgroundColor: ikincil ? tema.yuzey : tema.anaEylem, borderColor: ikincil ? tema.kenar : tema.anaEylem,
            opacity: disabled ? 0.45 : pressed ? 0.78 : 1 },
        ]}>
        {simge ? <Isaret ad={simge} renk={metin} boyut={19} /> : null}
        <Text style={[styles.tusMetin, { color: metin }]}>{ad}</Text>
      </Pressable>
    </Animated.View>
  );
}

export function BaglantiKes({ tema, onay }: { tema: Tema; onay: () => Promise<void> }) {
  const [sor, setSor] = useState(false);
  const [bekle, setBekle] = useState(false);
  const [hata, setHata] = useState(false);
  if (!sor) return <Tus ad="Bağlantıyı kes" tema={tema} ikincil onPress={() => setSor(true)} />;
  return (
    <View style={{ gap: 8 }}>
      <Text accessibilityLiveRegion="polite" style={{ color: hata ? tema.hata : tema.metin }}>
        {hata ? 'Eşleştirme kaldırılamadı. Tekrar dene.' : 'Kayıtlı eşleştirme bu cihazdan silinecek. Devam edilsin mi?'}
      </Text>
      <Tus ad="Vazgeç" tema={tema} disabled={bekle} onPress={() => { setSor(false); setHata(false); }} />
      <Tus ad="Eşleştirmeyi kaldır" tema={tema} ikincil disabled={bekle} onPress={async () => {
        setBekle(true);
        try { await onay(); } catch { setHata(true); } finally { setBekle(false); }
      }} />
    </View>
  );
}

export function Kart({ children, tema, style }: { children: React.ReactNode; tema: Tema; style?: StyleProp<ViewStyle> }) {
  return <View style={[styles.kart, { backgroundColor: tema.yuzey, borderColor: tema.kenar }, style]}>{children}</View>;
}

const styles = StyleSheet.create({
  geri: { minHeight: 44, flexDirection: 'row', alignSelf: 'flex-start', alignItems: 'center', paddingLeft: 7, paddingRight: 14, borderRadius: 22, borderWidth: 1 },
  rozet: { flexDirection: 'row', alignItems: 'center', gap: 6, borderWidth: 1, borderRadius: 20, paddingHorizontal: 11, paddingVertical: 7 },
  nokta: { width: 7, height: 7, borderRadius: 4 },
  rozetMetin: { fontSize: 13, fontWeight: '600' },
  tus: { minHeight: 50, borderRadius: 16, borderWidth: 1, flexDirection: 'row', gap: 8, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 14, paddingVertical: 11 },
  tusMetin: { fontSize: 15, fontWeight: '700', flexShrink: 1, textAlign: 'center' },
  kart: { borderRadius: 20, borderWidth: 1, padding: 16, gap: 12 },
  piti: { backgroundColor: piti.zemin, flexDirection: 'row', alignItems: 'center', justifyContent: 'center' },
  goz: { backgroundColor: piti.goz, borderRadius: 20 },
  sayfaBasligi: { gap: 7 },
  sayfaAdi: { fontSize: 34, lineHeight: 41, fontWeight: '800', letterSpacing: -1.1 },
  aciklama: { fontSize: 15, lineHeight: 21 },
});
