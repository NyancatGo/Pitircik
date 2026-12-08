import { Pressable, StyleSheet, Text, View } from 'react-native';
import * as Haptics from 'expo-haptics';
import type { Tema } from '@/src/tema/renkler';

export function Rozet({ ad, aktif, renk, tema }: { ad: string; aktif: boolean; renk?: string; tema: Tema }) {
  return (
    <View style={[styles.rozet, { backgroundColor: tema.yuzey, borderColor: tema.kenar }]} accessibilityLabel={`${ad}: ${aktif ? 'bağlı' : 'bağlı değil'}`}>
      <View style={[styles.nokta, { backgroundColor: aktif ? (renk ?? tema.basari) : tema.hata }]} />
      <Text style={[styles.rozetMetin, { color: tema.metin }]}>{ad}</Text>
    </View>
  );
}

export function Tus({ ad, onPress, tema, ikincil = false, disabled = false, accessibilityHint }: {
  ad: string;
  onPress: () => void;
  tema: Tema;
  ikincil?: boolean;
  disabled?: boolean;
  accessibilityHint?: string;
}) {
  return (
    <Pressable
      onPress={() => {
        Haptics.selectionAsync().catch(() => undefined);
        onPress();
      }}
      disabled={disabled}
      accessibilityRole="button"
      accessibilityLabel={ad}
      accessibilityHint={accessibilityHint}
      style={({ pressed }) => [
        styles.tus,
        { backgroundColor: ikincil ? tema.yuzey : tema.vurgu, borderColor: tema.kenar, opacity: disabled ? 0.45 : pressed ? 0.75 : 1 },
      ]}>
      <Text style={[styles.tusMetin, { color: ikincil ? tema.metin : '#181818' }]}>{ad}</Text>
    </Pressable>
  );
}

export function Kart({ children, tema }: { children: React.ReactNode; tema: Tema }) {
  return <View style={[styles.kart, { backgroundColor: tema.yuzey, borderColor: tema.kenar }]}>{children}</View>;
}

const styles = StyleSheet.create({
  rozet: { flexDirection: 'row', alignItems: 'center', gap: 6, borderWidth: 1, borderRadius: 20, paddingHorizontal: 11, paddingVertical: 7 },
  nokta: { width: 7, height: 7, borderRadius: 4 },
  rozetMetin: { fontSize: 13, fontWeight: '600' },
  tus: { minHeight: 48, borderRadius: 15, borderWidth: 1, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 16, paddingVertical: 11 },
  tusMetin: { fontSize: 15, fontWeight: '700' },
  kart: { borderRadius: 20, borderWidth: 1, padding: 16, gap: 10 },
});
