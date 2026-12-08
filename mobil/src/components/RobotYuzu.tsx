import { StyleSheet, Text, View } from 'react-native';

import { yuzModeli } from './yuzModel';
import type { RobotDurumu } from '@/src/types/robot';
import { renkler } from '@/src/tema/renkler';

interface Props {
  durum?: RobotDurumu;
  cevrimici: boolean;
  koyu: boolean;
}

function Goz({ model, x, renk, zemin }: { model: ReturnType<typeof yuzModeli>; x: number; renk: string; zemin: string }) {
  return (
    <View style={[styles.gozKapsayici, { left: x, top: model.gozY }]}>
      {model.spiral ? (
        <svg width={model.gozGenislik} height={model.gozYukseklik} viewBox="0 0 60 80" aria-hidden="true">
          <path d="M30 40 C30 22 6 24 8 42 C10 62 46 62 48 38 C50 12 12 6 4 28" fill="none" stroke={renk} strokeWidth={8} strokeLinecap="round" />
        </svg>
      ) : (
        <View style={{ width: model.gozGenislik, height: model.gozYukseklik, borderRadius: model.gozAci, backgroundColor: renk }}>
          {model.mutluYay ? <View style={[styles.yayKesme, { backgroundColor: zemin }]} /> : null}
          {model.uzgunKapak ? <View style={[styles.uzgunKesme, { backgroundColor: zemin }]} /> : null}
        </View>
      )}
    </View>
  );
}

export default function RobotYuzu({ durum, cevrimici, koyu }: Props) {
  const model = yuzModeli(durum, cevrimici);
  const tema = koyu ? renkler.koyu : renkler.acik;
  return (
    <View
      style={[styles.yuz, { backgroundColor: tema.yuzZemin, borderColor: tema.kenar }]}
      accessibilityLabel={`Pıtırcık yüzü: ${model.stil}`}
      accessibilityRole="image"
      testID={`yuz-${model.stil}`}>
      <Goz model={model} x={64} renk={tema.goz} zemin={tema.yuzZemin} />
      <Goz model={model} x={184} renk={tema.goz} zemin={tema.yuzZemin} />
      {model.stil === 'talking' ? <View style={[styles.agiz, { backgroundColor: tema.goz }]} /> : null}
      {model.stil === 'surprised' ? <View style={[styles.saskinAgiz, { borderColor: tema.goz }]} /> : null}
      {model.uyku ? <Text style={[styles.uykuYazi, { color: tema.ikincilMetin }]}>z z Z</Text> : null}
      {!cevrimici ? <Text style={[styles.cizgi, { color: tema.ikincilMetin }]}>—</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  yuz: { width: 300, height: 244, borderRadius: 36, borderWidth: 1, overflow: 'hidden', alignSelf: 'center' },
  gozKapsayici: { position: 'absolute', width: 62, height: 100, alignItems: 'center' },
  yayKesme: { position: 'absolute', left: -3, right: -3, top: 42, height: 40, borderRadius: 18 },
  uzgunKesme: { position: 'absolute', left: -3, top: -3, width: 28, height: 28, transform: [{ rotate: '45deg' }] },
  agiz: { position: 'absolute', width: 38, height: 20, borderRadius: 9, left: 131, top: 190 },
  saskinAgiz: { position: 'absolute', width: 20, height: 28, borderRadius: 12, borderWidth: 5, left: 140, top: 184 },
  uykuYazi: { position: 'absolute', right: 34, top: 30, fontSize: 24, fontWeight: '700', letterSpacing: 4 },
  cizgi: { position: 'absolute', left: 131, top: 178, fontSize: 32 },
});
