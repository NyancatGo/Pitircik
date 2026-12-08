import { StyleSheet, Text, View } from 'react-native';
import Svg, { Circle } from 'react-native-svg';
import type { Tema } from '@/src/tema/renkler';

export default function Halka({ ad, deger, renk, tema }: { ad: string; deger: number; renk: string; tema: Tema }) {
  const yari = 31;
  const cevre = 2 * Math.PI * yari;
  const gecerli = Math.max(0, Math.min(100, deger));
  return (
    <View style={styles.kapsayici} accessibilityLabel={`${ad}: yüzde ${gecerli}`}>
      <Svg width={78} height={78} viewBox="0 0 78 78">
        <Circle cx={39} cy={39} r={yari} stroke={tema.kenar} strokeWidth={6} fill="none" />
        <Circle
          cx={39}
          cy={39}
          r={yari}
          stroke={renk}
          strokeWidth={6}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={`${cevre} ${cevre}`}
          strokeDashoffset={cevre * (1 - gecerli / 100)}
          transform="rotate(-90 39 39)"
        />
      </Svg>
      <Text style={[styles.deger, { color: tema.metin }]}>{Math.round(gecerli)}</Text>
      <Text style={[styles.ad, { color: tema.ikincilMetin }]}>{ad}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  kapsayici: { width: 92, alignItems: 'center' },
  deger: { position: 'absolute', top: 25, fontSize: 22, fontWeight: '700' },
  ad: { fontSize: 13, marginTop: 3 },
});
