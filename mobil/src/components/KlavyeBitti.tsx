import { useEffect, useState } from 'react';
import { Keyboard, Platform, Pressable, StyleSheet, Text, View } from 'react-native';

import { useTema } from '@/src/tema/useTema';

/**
 * iOS'ta sayı klavyesinde (number-pad) Enter/Bitti tuşu yoktur; Android'deki geri tuşu da yoktur,
 * bu yüzden klavye kapatılamaz. Sayı girdilerine `{...sayiKlavyesi}` ver: odaktayken klavyenin
 * üstünde "Bitti" çubuğu çıkar. (React Native'in InputAccessoryView'u kullanımdan kaldırıldı ve
 * yeni mimaride görünmüyor.) Android ve web'de boş nesnedir, hiçbir şey değişmez.
 */
const dinleyiciler = new Set<(odak: boolean) => void>();
const yay = (odak: boolean) => dinleyiciler.forEach((d) => d(odak));

export const sayiKlavyesi: { onFocus?: () => void; onBlur?: () => void } =
  Platform.OS === 'ios' ? { onFocus: () => yay(true), onBlur: () => yay(false) } : {};

/** Uygulamada bir kez (kök düzende, Stack'ten sonra) çizilir. */
export function KlavyeBittiCubugu() {
  const tema = useTema();
  const [odak, setOdak] = useState(false);
  const [yukseklik, setYukseklik] = useState(0);

  useEffect(() => {
    if (Platform.OS !== 'ios') return;
    dinleyiciler.add(setOdak);
    const goster = Keyboard.addListener('keyboardWillChangeFrame', (e) => setYukseklik(e.endCoordinates.height));
    const gizle = Keyboard.addListener('keyboardWillHide', () => setYukseklik(0));
    return () => {
      dinleyiciler.delete(setOdak);
      goster.remove();
      gizle.remove();
    };
  }, []);

  if (Platform.OS !== 'ios' || !odak || yukseklik === 0) return null;
  return (
    <View style={[styles.cubuk, { bottom: yukseklik, backgroundColor: tema.yuzey, borderTopColor: tema.kenar }]}>
      <Pressable accessibilityRole="button" accessibilityLabel="Klavyeyi kapat" hitSlop={8}
        onPress={() => Keyboard.dismiss()} style={styles.tus}>
        <Text style={[styles.yazi, { color: tema.vurgu }]}>Bitti</Text>
      </Pressable>
    </View>
  );
}

const styles = StyleSheet.create({
  cubuk: {
    position: 'absolute', left: 0, right: 0, flexDirection: 'row', justifyContent: 'flex-end',
    borderTopWidth: StyleSheet.hairlineWidth, paddingHorizontal: 8,
  },
  tus: { minHeight: 44, justifyContent: 'center', paddingHorizontal: 12 },
  yazi: { fontSize: 17, fontWeight: '600' },
});
