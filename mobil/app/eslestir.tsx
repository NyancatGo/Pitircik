import { useRef, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from 'react-native';
import { CameraView, useCameraPermissions } from 'expo-camera';
import { router } from 'expo-router';
import * as Haptics from 'expo-haptics';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import { eslestirmeCoz } from '@/src/api/istasyon';
import { hataYazisi } from '@/src/api/istemci';
import { Tus } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';

export default function EslestirmeEkrani() {
  const [izin, izinIste] = useCameraPermissions();
  // Kamera aynı QR'ı saniyede birkaç kez bildirir; state yerine ref, ilk render'dan önceki ikinci okumayı da durdurur.
  const okundu = useRef(false);
  const [baglaniyor, setBaglaniyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const { eslestir } = useBaglanti();
  const tema = useTema();
  const { width, height } = useWindowDimensions();
  const insets = useSafeAreaInsets();

  function kapat() {
    // QR derin bağlantısıyla soğuk açıldıysa geri gidecek ekran yok.
    if (router.canGoBack()) router.back();
    else router.replace('/');
  }

  async function kodOku(data: string) {
    if (okundu.current) return;
    okundu.current = true;
    setBaglaniyor(true);
    setHata(null);
    void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium).catch(() => undefined);
    try {
      await eslestir(eslestirmeCoz(data));
      void Haptics.notificationAsync(Haptics.NotificationFeedbackType.Success).catch(() => undefined);
      router.replace('/');
    } catch (e) {
      setHata(hataYazisi(e));
      okundu.current = false;
    } finally {
      setBaglaniyor(false);
    }
  }

  return (
    <ScrollView style={{ backgroundColor: tema.zemin }} contentContainerStyle={[styles.ekran, { paddingTop: insets.top + 16, paddingBottom: insets.bottom + 20 }]}>
      <View style={styles.ust}>
        <Text style={[styles.baslik, { color: tema.metin }]}>QR ile eşleştir</Text>
        <Pressable onPress={kapat} accessibilityRole="button" accessibilityLabel="Kapat">
          <Text style={[styles.kapat, { color: tema.vurgu }]}>Kapat</Text>
        </Pressable>
      </View>
      {!izin ? <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>Kamera izni kontrol ediliyor…</Text> : null}
      {izin && !izin.granted ? (
        <View style={styles.izinKarti}>
          <Text style={[styles.aciklama, { color: tema.metin }]}>Eşleştirme QR kodunu okutmak için kamera izni gerekiyor.</Text>
          {izin.canAskAgain ? <Tus ad="Kamera izni ver" tema={tema} onPress={izinIste} /> :
            <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>Kamera iznini cihaz ayarlarından açabilirsin.</Text>}
          <Tus ad="Elle bağlan" tema={tema} ikincil onPress={() => router.dismissTo('/baglanti')} />
        </View>
      ) : null}
      {izin?.granted ? (
        <View style={[styles.kamera, { height: Math.min(380, Math.max(240, height * 0.5), width - 44) }]}>
          <CameraView
            style={StyleSheet.absoluteFill}
            facing="back"
            barcodeScannerSettings={{ barcodeTypes: ['qr'] }}
            onBarcodeScanned={baglaniyor ? undefined : ({ data }) => { void kodOku(data); }}
          />
          <View style={styles.cerceveKutu} pointerEvents="none">
            <View style={[styles.cerceve, { borderColor: tema.vurgu }]} />
          </View>
        </View>
      ) : null}
      {izin?.granted ? <Text accessibilityLiveRegion="polite" style={[styles.aciklama, { color: baglaniyor ? tema.metin : tema.ikincilMetin }]}>
        {baglaniyor ? 'QR okundu, Pıtırcık’a bağlanıyor…' : 'Bilgisayardaki QR kodu çerçeveye getir.'}
      </Text> : null}
      {hata ? <Text style={[styles.hata, { color: tema.hata }]}>{hata}</Text> : null}
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  ekran: { width: '100%', maxWidth: 620, alignSelf: 'center', padding: 22, gap: 18 },
  ust: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  baslik: { flexShrink: 1, fontSize: 26, fontWeight: '800' },
  kapat: { fontSize: 16, fontWeight: '700', padding: 10 },
  aciklama: { fontSize: 15, lineHeight: 22, textAlign: 'center' },
  izinKarti: { gap: 20, marginTop: 50 },
  kamera: { borderRadius: 24, overflow: 'hidden' },
  cerceveKutu: { position: 'absolute', top: 0, left: 0, right: 0, bottom: 0, alignItems: 'center', justifyContent: 'center' },
  cerceve: { width: 220, height: 220, borderWidth: 3, borderRadius: 22 },
  hata: { fontSize: 15, lineHeight: 22, textAlign: 'center' },
});
