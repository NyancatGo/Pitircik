import { useCallback, useEffect, useRef, useState } from 'react';
import { FlatList, KeyboardAvoidingView, Platform, StyleSheet, Text, TextInput, View } from 'react-native';
import { useFocusEffect } from 'expo-router';

import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { hataYazisi } from '@/src/api/istemci';
import { Tus } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';
import type { Tema } from '@/src/tema/renkler';
import type { SohbetTuru } from '@/src/types/robot';

function Mesaj({ tur, tema }: { tur: SohbetTuru; tema: Tema }) {
  const saat = tur.zaman.includes('T') ? tur.zaman.slice(11, 16) : tur.zaman.slice(-8, -3);
  return (
    <View style={styles.tur}>
      <View style={[styles.balon, styles.kullanici, { backgroundColor: tema.vurgu }]}>
        <Text style={styles.kullaniciMetin}>{tur.duyulan}</Text>
        <Text style={styles.saat}>{saat}</Text>
      </View>
      <View style={[styles.balon, { backgroundColor: tema.yuzey, borderColor: tema.kenar }]}>
        <Text style={[styles.robotMetin, { color: tema.metin }]}>{tur.cevap}</Text>
        <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>Pıtırcık · {tur.duygu}{tur.jest !== 'yok' ? ` · ${tur.jest}` : ''}</Text>
      </View>
    </View>
  );
}

export default function SohbetEkrani() {
  const { durum, sohbet, sorGonder, sohbetYenile, ornekMod } = useBaglanti();
  const [metin, setMetin] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const [yenilemeHatasi, setYenilemeHatasi] = useState<string | null>(null);
  const liste = useRef<FlatList<SohbetTuru>>(null);
  const insets = useSafeAreaInsets();
  const tema = useTema();
  const robot = durum?.robot;
  const kopru = durum?.kopru;
  const sohbetSurumu = durum?.sohbet_surum;
  const cevrimdisi = !ornekMod && !robot?.cevrimici;
  const mesgul = !ornekMod && ['THINKING', 'TALKING'].includes(robot?.durum ?? '');
  const gunlukDoldu = !ornekMod && Boolean(kopru && kopru.gunluk_istek >= kopru.gunluk_sinir);

  useFocusEffect(useCallback(() => {
    if (ornekMod || sohbetSurumu === undefined) return;
    const denetleyici = new AbortController();
    sohbetYenile(denetleyici.signal)
      .then(() => { if (!denetleyici.signal.aborted) setYenilemeHatasi(null); })
      .catch((e) => { if (!denetleyici.signal.aborted) setYenilemeHatasi(hataYazisi(e)); });
    return () => denetleyici.abort();
  }, [ornekMod, sohbetSurumu, sohbetYenile]));

  useEffect(() => {
    const zaman = setTimeout(() => liste.current?.scrollToEnd({ animated: true }), 100);
    return () => clearTimeout(zaman);
  }, [sohbet.turlar.length]);

  async function gonder() {
    const soru = metin.trim();
    if (!soru || gonderiliyor || cevrimdisi || mesgul || gunlukDoldu) return;
    setGonderiliyor(true);
    setHata(null);
    setMetin('');
    try {
      await sorGonder(soru);
    } catch (e) {
      setMetin(soru);
      setHata(hataYazisi(e));
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <KeyboardAvoidingView style={[styles.ekran, { backgroundColor: tema.zemin, paddingTop: insets.top + 8, paddingBottom: insets.bottom }]} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
      <View style={styles.ust}>
        <View>
          <Text style={[styles.kucukBaslik, { color: tema.vurgu }]}>SOHBET</Text>
          <Text style={[styles.baslik, { color: tema.metin }]}>Pıtırcık’la konuş</Text>
        </View>
        <Text style={[styles.gunluk, { color: gunlukDoldu ? tema.hata : tema.ikincilMetin }]}>
          {kopru ? `${kopru.gunluk_istek}/${kopru.gunluk_sinir}` : ''}
        </Text>
      </View>
      <Text style={[styles.durum, { color: tema.ikincilMetin }]}>
        {ornekMod ? 'Örnek sohbet modu' : cevrimdisi ? 'Pıtırcık çevrimdışı.' : mesgul ? 'Pıtırcık şu an meşgul…' : 'Sorun robotta sesli yanıtlanır.'}
      </Text>
      {hata ? <Text style={[styles.hata, { color: tema.hata }]}>{hata}</Text> : null}
      {yenilemeHatasi && !ornekMod ? <Text style={[styles.hata, { color: tema.hata }]}>{yenilemeHatasi}</Text> : null}
      <FlatList
        ref={liste}
        data={sohbet.turlar}
        keyExtractor={(tur, n) => `${tur.zaman}-${n}`}
        renderItem={({ item }) => <Mesaj tur={item} tema={tema} />}
        contentContainerStyle={styles.liste}
        ListEmptyComponent={<Text style={[styles.bos, { color: tema.ikincilMetin }]}>İlk sorunu yaz, Pıtırcık sesli cevaplasın.</Text>}
      />
      <View style={[styles.yazma, { backgroundColor: tema.yuzey, borderColor: tema.kenar }]}>
        <TextInput
          value={metin}
          onChangeText={setMetin}
          onSubmitEditing={gonder}
          placeholder={gunlukDoldu ? 'Günlük soru sınırı doldu' : cevrimdisi ? 'Robot çevrimdışı' : mesgul ? 'Pıtırcık meşgul…' : 'Bir soru yaz…'}
          placeholderTextColor={tema.ikincilMetin}
          style={[styles.girdi, { color: tema.metin, borderColor: tema.kenar, backgroundColor: tema.zemin }]}
          maxLength={200}
          editable={!gonderiliyor && !cevrimdisi && !mesgul && !gunlukDoldu}
          accessibilityLabel="Pıtırcık’a soru"
        />
        <Tus ad={gonderiliyor ? 'Gönderiliyor…' : 'Gönder'} tema={tema} onPress={gonder} disabled={gonderiliyor || cevrimdisi || mesgul || gunlukDoldu || !metin.trim()} />
      </View>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  ekran: { flex: 1, padding: 18 },
  ust: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  kucukBaslik: { fontSize: 13, fontWeight: '800', letterSpacing: 2 },
  baslik: { fontSize: 28, fontWeight: '800', marginTop: 3 },
  gunluk: { fontSize: 14, fontWeight: '600' },
  durum: { fontSize: 14, marginTop: 8 },
  hata: { fontSize: 14, marginTop: 8 },
  liste: { gap: 18, paddingVertical: 20, flexGrow: 1 },
  tur: { gap: 8 },
  balon: { maxWidth: '88%', borderRadius: 18, padding: 13, borderWidth: 1, borderColor: 'transparent' },
  kullanici: { alignSelf: 'flex-end', borderBottomRightRadius: 5 },
  kullaniciMetin: { color: '#181818', fontSize: 16, lineHeight: 22 },
  robotMetin: { fontSize: 16, lineHeight: 23 },
  saat: { color: '#4A4A4A', fontSize: 11, alignSelf: 'flex-end', marginTop: 4 },
  kucuk: { fontSize: 12, marginTop: 6 },
  bos: { textAlign: 'center', marginTop: 80, fontSize: 16, lineHeight: 24 },
  yazma: { borderRadius: 18, borderWidth: 1, padding: 10, gap: 9 },
  girdi: { minHeight: 48, borderWidth: 1, borderRadius: 12, paddingHorizontal: 12, fontSize: 16 },
});
