import { useState } from 'react';
import { KeyboardAvoidingView, Platform, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import { adresiNormalizeEt } from '@/src/api/istasyon';
import { hataYazisi } from '@/src/api/istemci';
import { Kart, SayfaBasligi, Tus } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';

export default function BaglantiEkrani() {
  const { baglanti, ornekMod, eslestir, baglantiyiKes, ornekSec, yenile } = useBaglanti();
  const [adres, setAdres] = useState(baglanti?.adres ?? '');
  const [anahtar, setAnahtar] = useState(baglanti?.anahtar ?? '');
  const [hata, setHata] = useState<string | null>(null);
  const [calisiyor, setCalisiyor] = useState(false);
  const tema = useTema();
  const insets = useSafeAreaInsets();

  async function elleEslestir() {
    setCalisiyor(true);
    setHata(null);
    try {
      await eslestir({ adres: adresiNormalizeEt(adres), anahtar: anahtar.trim() });
    } catch (e) {
      setHata(hataYazisi(e));
    } finally {
      setCalisiyor(false);
    }
  }

  return (
    <KeyboardAvoidingView style={styles.esnek} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <ScrollView style={[styles.ekran, { backgroundColor: tema.zemin }]} contentContainerStyle={[styles.icerik, { paddingTop: insets.top + 16, paddingBottom: insets.bottom + 30 }]} keyboardShouldPersistTaps="handled">
        <View style={styles.geriSatiri}>
          <Tus ad="Geri" tema={tema} ikincil onPress={() => router.canGoBack() ? router.back() : router.replace('/')} />
        </View>
        <SayfaBasligi ad="Bağlantı" aciklama={baglanti ? 'Eşleştirme kayıtlı.' : 'Pıtırcık’ı laptop köprüsüyle eşleştir.'} tema={tema} />

        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>QR ile eşleştir</Text>
          <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>Laptoptaki eşleştirme sayfasındaki QR kodu telefonunla okut.</Text>
          <Tus ad="QR kodu okut" simge="baglanti" tema={tema} onPress={() => router.push('/eslestir')} />
        </Kart>

        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Elle bağlan</Text>
          <Text style={[styles.etiket, { color: tema.ikincilMetin }]}>Köprü adresi</Text>
          <TextInput
            value={adres}
            onChangeText={setAdres}
            placeholder="192.168.137.1:5000"
            placeholderTextColor={tema.ikincilMetin}
            autoCapitalize="none"
            autoCorrect={false}
            keyboardType="url"
            style={[styles.girdi, { color: tema.metin, borderColor: tema.kenar, backgroundColor: tema.zemin }]}
            accessibilityLabel="Köprü adresi"
          />
          <Text style={[styles.etiket, { color: tema.ikincilMetin }]}>Eşleştirme anahtarı</Text>
          <TextInput
            value={anahtar}
            onChangeText={setAnahtar}
            placeholder="Eşleştirme anahtarı"
            placeholderTextColor={tema.ikincilMetin}
            autoCapitalize="none"
            autoCorrect={false}
            secureTextEntry
            style={[styles.girdi, { color: tema.metin, borderColor: tema.kenar, backgroundColor: tema.zemin }]}
            accessibilityLabel="Eşleştirme anahtarı"
          />
          {hata ? <Text style={[styles.hata, { color: tema.hata }]}>{hata}</Text> : null}
          <Tus ad={calisiyor ? 'Deneniyor…' : 'Bağlantıyı dene ve kaydet'} tema={tema} onPress={elleEslestir} disabled={calisiyor} />
        </Kart>

        <View style={styles.ikiTus}>
          <View style={styles.esnek}><Tus ad={ornekMod ? 'Örnek modu kapat' : 'Örnek mod'} tema={tema} ikincil onPress={() => { ornekSec(!ornekMod); router.replace('/'); }} /></View>
          <View style={styles.esnek}><Tus ad="Yenile" tema={tema} ikincil onPress={yenile} /></View>
        </View>
        {baglanti ? <Tus ad="Bağlantıyı kes" tema={tema} ikincil onPress={baglantiyiKes} /> : null}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  esnek: { flex: 1 },
  ekran: { flex: 1 },
  icerik: { padding: 20, paddingTop: 60, paddingBottom: 40, gap: 16, maxWidth: 620, width: '100%', alignSelf: 'center' },
  geriSatiri: { alignItems: 'flex-start' },
  aciklama: { fontSize: 15, lineHeight: 22 },
  kartBaslik: { fontSize: 18, fontWeight: '700' },
  etiket: { fontSize: 14, fontWeight: '600' },
  girdi: { minHeight: 48, borderWidth: 1, borderRadius: 13, paddingHorizontal: 13, fontSize: 16 },
  hata: { fontSize: 14, lineHeight: 20 },
  ikiTus: { flexDirection: 'row', gap: 10 },
});
