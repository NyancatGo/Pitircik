import { useState } from 'react';
import { ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import { adresiNormalizeEt } from '@/src/api/istasyon';
import { hataYazisi } from '@/src/api/istemci';
import { KlavyeKacin } from '@/src/components/KlavyeKacin';
import { BaglantiKes, GeriTusu, Kart, SayfaBasligi, Tus } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';

export default function BaglantiEkrani() {
  const { baglanti, ornekMod, eslestir, baglantiyiKes, ornekSec, yenile } = useBaglanti();
  const [kaydedildi, kaydet] = useState(false);
  const [adres, setAdres] = useState(baglanti?.adres ?? '');
  const [anahtar, setAnahtar] = useState(baglanti?.anahtar ?? '');
  const [hata, setHata] = useState<string | null>(null);
  const [calisiyor, setCalisiyor] = useState(false);
  const tema = useTema();
  const insets = useSafeAreaInsets();

  async function elleEslestir() {
    if (calisiyor || !adres.trim() || !anahtar.trim()) return;
    kaydet(false);
    setCalisiyor(true);
    setHata(null);
    try {
      await eslestir({ adres: adresiNormalizeEt(adres), anahtar: anahtar.trim() });
      kaydet(true);
    } catch (e) {
      setHata(hataYazisi(e));
    } finally {
      setCalisiyor(false);
    }
  }

  return (
    <KlavyeKacin>
      <ScrollView style={[styles.ekran, { backgroundColor: tema.zemin }]} contentContainerStyle={[styles.icerik, { paddingTop: insets.top + 16, paddingBottom: insets.bottom + 30 }]} keyboardShouldPersistTaps="handled">
        <GeriTusu tema={tema} />
        <SayfaBasligi ad="Bağlantı" aciklama={baglanti ? 'Eşleştirme kayıtlı.' : 'Pıtırcık’ı bilgisayardaki köprüyle eşleştir.'} tema={tema} />

        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>QR ile eşleştir</Text>
          <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>Telefonunu bilgisayarla aynı ağa bağla. Köprü sayfasındaki QR kodu okut.</Text>
          <Tus ad="QR kodu okut" simge="qr" disabled={calisiyor} tema={tema} onPress={() => router.push('/eslestir')} />
        </Kart>

        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Elle bağlan</Text>
          <Text style={[styles.etiket, { color: tema.ikincilMetin }]}>Köprü adresi</Text>
          <TextInput
            value={adres}
            editable={!calisiyor}
            onChangeText={v => { setAdres(v); kaydet(false); setHata(null); }}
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
            editable={!calisiyor}
            onChangeText={v => { setAnahtar(v); kaydet(false); setHata(null); }}
            placeholder="Eşleştirme anahtarı"
            placeholderTextColor={tema.ikincilMetin}
            autoCapitalize="none"
            autoCorrect={false}
            returnKeyType="go" onSubmitEditing={elleEslestir}
            secureTextEntry
            style={[styles.girdi, { color: tema.metin, borderColor: tema.kenar, backgroundColor: tema.zemin }]}
            accessibilityLabel="Eşleştirme anahtarı"
          />
          {kaydedildi ? <Text accessibilityLiveRegion="polite" style={{ color: tema.basari }}>Köprüye bağlanıldı. Eşleştirme kaydedildi.</Text> : null}
          {hata ? <Text accessibilityLiveRegion="polite" style={[styles.hata, { color: tema.hata }]}>{hata}</Text> : null}
          <Tus ad={calisiyor ? 'Deneniyor…' : 'Bağlantıyı dene ve kaydet'} tema={tema} onPress={elleEslestir} disabled={calisiyor || !adres.trim() || !anahtar.trim()} />
        </Kart>

        <View style={styles.ikiTus}>
          <View style={styles.esnek}><Tus ad={ornekMod ? 'Örnek modu kapat' : 'Örnek mod'} tema={tema} ikincil disabled={calisiyor} onPress={() => { ornekSec(!ornekMod); router.replace('/'); }} /></View>
          {baglanti && !ornekMod ? <View style={styles.esnek}><Tus ad="Yenile" tema={tema} ikincil disabled={calisiyor} onPress={yenile} /></View> : null}
        </View>
        {baglanti && !calisiyor ? <BaglantiKes tema={tema} onay={async () => {
          await baglantiyiKes();
          setAdres(''); setAnahtar(''); kaydet(false); setHata(null);
        }} /> : null}
      </ScrollView>
    </KlavyeKacin>
  );
}

const styles = StyleSheet.create({
  esnek: { flex: 1 },
  ekran: { flex: 1 },
  icerik: { padding: 20, paddingTop: 60, paddingBottom: 40, gap: 16, maxWidth: 620, width: '100%', alignSelf: 'center' },
  aciklama: { fontSize: 15, lineHeight: 22 },
  kartBaslik: { fontSize: 18, fontWeight: '700' },
  etiket: { fontSize: 14, fontWeight: '600' },
  girdi: { minHeight: 48, borderWidth: 1, borderRadius: 13, paddingHorizontal: 13, fontSize: 16 },
  hata: { fontSize: 14, lineHeight: 20 },
  ikiTus: { flexDirection: 'row', gap: 10 },
});
