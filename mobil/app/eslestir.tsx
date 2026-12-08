import { useState } from 'react';
import { Pressable, StyleSheet, Text, View } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import { eslestirmeCoz } from '@/src/api/istasyon';
import { hataYazisi } from '@/src/api/istemci';
import { Tus } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';

export default function EslestirmeEkrani() {
  const [izin, izinIste] = useCameraPermissions();
  const [okundu, setOkundu] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const { eslestir } = useBaglanti();
  const tema = useTema();
  const insets = useSafeAreaInsets();

  async function kodOku(data: string) {
    if (okundu) return;
    setOkundu(true);
    setHata(null);
    try {
      await eslestir(eslestirmeCoz(data));
      router.back();
    } catch (e) {
      setHata(hataYazisi(e));
      setOkundu(false);
    }
  }

  return (
    <View style={[styles.ekran, { backgroundColor: tema.zemin, paddingTop: insets.top + 16, paddingBottom: insets.bottom + 20 }]}>
      <View style={styles.ust}>
        <Text style={[styles.baslik, { color: tema.metin }]}>QR ile eşleştir</Text>
        <Pressable onPress={() => router.back()} accessibilityRole="button" accessibilityLabel="Kapat">
          <Text style={[styles.kapat, { color: tema.vurgu }]}>Kapat</Text>
        </Pressable>
      </View>
      {!izin ? <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>Kamera izni kontrol ediliyor…</Text> : null}
      {izin && !izin.granted ? (
        <View style={styles.izinKarti}>
          <Text style={[styles.aciklama, { color: tema.metin }]}>Eşleştirme QR kodunu okutmak için kamera izni gerekiyor.</Text>
          <Tus ad="Kamera izni ver" tema={tema} onPress={izinIste} />
        </View>
      ) : null}
      {izin?.granted ? (
        <CameraView
          style={styles.kamera}
          facing="back"
          barcodeScannerSettings={{ barcodeTypes: ['qr'] }}
          onBarcodeScanned={({ data }) => kodOku(data)}
        />
      ) : null}
      <View style={[styles.cerceve, { borderColor: tema.vurgu }]} pointerEvents="none" />
      <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>Laptoptaki Pıtırcık eşleştirme QR kodunu çerçeveye getir.</Text>
      {hata ? <Text style={[styles.hata, { color: tema.hata }]}>{hata}</Text> : null}
    </View>
  );
}

const styles = StyleSheet.create({
  ekran: { flex: 1, padding: 22, gap: 18 },
  ust: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  baslik: { fontSize: 28, fontWeight: '800' },
  kapat: { fontSize: 16, fontWeight: '700', padding: 10 },
  aciklama: { fontSize: 15, lineHeight: 22, textAlign: 'center' },
  izinKarti: { gap: 20, marginTop: 50 },
  kamera: { height: 380, borderRadius: 24, overflow: 'hidden' },
  cerceve: { position: 'absolute', top: 175, alignSelf: 'center', width: 220, height: 220, borderWidth: 3, borderRadius: 22 },
  hata: { fontSize: 15, lineHeight: 22, textAlign: 'center' },
});
