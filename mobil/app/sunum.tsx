import { useState } from 'react';
import { Alert, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useRobotKomut } from '@/src/bilesen/useRobotKomut';
import { Isaret, Kart, Tus, type IsaretAdi } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';

export default function SunumEkrani() {
  const komut = useRobotKomut();
  const tema = useTema();
  const insets = useSafeAreaInsets();
  const [ayrinti, setAyrinti] = useState(false);
  const { canli, kopruBagli, alindiMs } = komut.olcum;
  const ornek = komut.ornekMod;
  const robot = canli || ornek ? komut.olcum.robot : undefined;
  const kopru = kopruBagli || ornek ? komut.durum?.kopru : undefined;
  const kilit = komut.calisiyor || komut.mesgul || !(canli || ornek);
  const durumlar = [
    ['Köprü', kopruBagli ? 'Bağlı' : !komut.baglanti ? 'Eşleşmedi' : komut.hata || alindiMs ? 'Kesildi' : 'Bekleniyor', kopruBagli],
    ['Robot', canli ? 'Bağlı' : kopruBagli ? 'Çevrimdışı' : '—', canli],
    ['OpenAI', !kopru ? '—' : kopru.openai ? 'Hazır' : 'Kapalı', kopru?.openai],
  ] as const;
  const detaylar = [
    ['Son köprü yanıtı', alindiMs ? new Date(alindiMs).toLocaleTimeString('tr-TR') : '—'],
    ['Wi-Fi', robot?.rssi != null ? robot.rssi + ' dBm' : '—'],
    ['Ses', robot?.ses ?? '—'],
    ['Yazılım', robot?.surum ?? '—'],
    ['Sohbet', robot?.sohbet == null ? '—' : robot.sohbet ? 'Açık' : 'Kapalı'],
    ['Son yanıt', robot?.ilk_yanit_ms != null ? (robot.ilk_yanit_ms / 1000).toFixed(2) + ' sn' : '—'],
    ['Sıcaklık', robot?.sicaklik != null ? Math.round(robot.sicaklik) + ' °C' : '—'],
    ['Boş bellek', robot?.heap != null ? Math.round(robot.heap / 1024) + ' KB' : '—'],
  ] as const;

  function demo() {
    Alert.alert('Sunum profilini uygula?', 'Konuşma hafızası ve sayaçlar silinecek. Ses 85, uyku 60 sn olacak. Sohbet açılacak, çevrimdışı mod kapanacak.', [
      { text: 'Vazgeç', style: 'cancel' },
      { text: 'Uygula', style: 'destructive', onPress: () => { void komut.calistir(() => komut.komutGonder('demo'), 'Sunum profili onaylandı.'); } },
    ]);
  }

  function tus(ad: string, simge: IsaretAdi, is: () => Promise<void>, mesaj: string, engel = false) {
    const kapali = kilit || engel;
    return <Pressable accessibilityRole="button" accessibilityLabel={ad} accessibilityState={{ disabled: kapali }}
      disabled={kapali} onPress={() => void komut.calistir(is, mesaj, ad + ' · Örnek modda robota gönderilmedi.')}
      style={({ pressed }) => [st.tus, { backgroundColor: pressed ? tema.vurguYumusak : tema.yuzey,
        opacity: kapali ? 0.5 : 1, borderColor: tema.kenar }]}>
      <Isaret ad={simge} renk={tema.vurgu} boyut={23} />
      <Text style={{ color: tema.metin, fontWeight: '700', flexShrink: 1 }}>{ad}</Text>
    </Pressable>;
  }

  return (
    <ScrollView style={{ backgroundColor: tema.zemin }} contentContainerStyle={[st.icerik, { paddingTop: insets.top + 6, paddingBottom: insets.bottom + 28 }]}>
      <View style={st.satir}>
        <Pressable accessibilityRole="button" style={st.link} onPress={() => router.back()}><Text style={{ color: tema.vurgu, fontWeight: '700' }}>Geri</Text></Pressable>
        <Pressable accessibilityRole="button" style={st.link} onPress={() => router.push('/beyin')}>
          <Text style={{ color: tema.vurgu, fontWeight: '700' }}>Beyin paneli</Text><Isaret ad="ok" renk={tema.vurgu} boyut={18} />
        </Pressable>
      </View>
      <Text accessibilityRole="header" style={[st.baslik, { color: tema.metin }]}>Sunum</Text>
      <View style={[st.satir, st.panel, { backgroundColor: tema.yuzZemin }]}>
        {durumlar.map(([ad, deger, iyi]) => <View key={ad} style={{ flex: 1, gap: 5, alignItems: 'center' }}>
          <Text style={{ color: '#DCCFDE', fontSize: 13 }}>{ad}</Text>
          <Text style={{ textAlign: 'center', fontWeight: '700', fontSize: 13, color: ornek ? '#FFD298' : iyi ? '#97E2C7' : '#FFBBB6' }}>{ornek ? 'Örnek' : deger}</Text>
        </View>)}
      </View>
      <Text accessibilityLiveRegion="polite" style={{ color: komut.komutHatasi || komut.hata ? tema.hata : tema.ikincilMetin, lineHeight: 19 }}>
        {komut.komutHatasi ?? (!ornek && !canli ? (komut.hata ?? 'Robot bağlantısı bekleniyor.') : komut.mesgul ? 'Pıtırcık meşgul. Konuşma bitince devam edebilirsin.'
          : komut.mesaj ?? (ornek ? 'Örnek mod · Tuşlar robota komut göndermez.' : 'Pıtırcık hazır. Bir eylem seç.'))}
      </Text>
      <View style={st.satir}>
        {tus('Selam', 'sohbet', () => komut.soyleGonder('Merhaba, ben Pıtırcık!'), 'Selam iletildi.')}
        {tus('Neşeli melodi', 'ses', async () => { await komut.api?.melodi('neseli'); }, 'Melodi iletildi.', robot?.uzak_melodi === false)}
      </View>
      <View style={st.satir}>
        {tus('Mutlu yüz', 'yuz', () => komut.komutGonder('yuz', { deger: 'happy' }), 'Mutlu yüz onaylandı.')}
        {tus('Şaşkın yüz', 'yuz', () => komut.komutGonder('yuz', { deger: 'surprised' }), 'Şaşkın yüz onaylandı.')}
      </View>
      <View style={st.satir}>
        {tus('İki zar at', 'zar', async () => { await komut.api?.oyun({ tur: 'zar', adet: 2 }); }, 'Zarlar atıldı.')}
        {tus('Taş kâğıt makas', 'oyun', async () => { await komut.api?.oyun({ tur: 'tkm', oyuncu: 'tas' }); }, 'Taş seçildi.')}
      </View>
      <View style={st.satir}>
        {tus('Nefes', 'nefes', () => komut.komutGonder('nefes'), 'Nefes egzersizi başladı.')}
        {tus(robot?.cevrimdisi ? 'Çevrimiçi ol' : 'Çevrimdışı ol', 'baglanti', () => komut.komutGonder('cevrimdisi', { deger: !robot?.cevrimdisi }), 'Mod doğrulandı.', ornek)}
      </View>
      <Pressable style={[st.satir, { minHeight: 44 }]} accessibilityRole="button" accessibilityState={{ expanded: ayrinti }} onPress={() => setAyrinti(!ayrinti)}>
        <Text style={{ color: tema.vurgu, fontWeight: '700' }}>Teknik ayrıntılar</Text>
        <Text style={{ color: tema.vurgu, fontSize: 22 }}>{ayrinti ? '−' : '+'}</Text>
      </Pressable>
      {ayrinti && <Kart tema={tema}>{detaylar.map(([ad, v]) => <View style={st.satir} key={ad}>
        <Text style={{ color: tema.ikincilMetin }}>{ad}</Text><Text style={{ color: tema.metin, fontWeight: '700' }}>{v}</Text>
      </View>)}</Kart>}
      <Kart tema={tema}>
        <Text style={{ color: tema.metin, fontWeight: '800', fontSize: 17 }}>Sunum profili</Text>
        <Text style={{ color: tema.ikincilMetin, lineHeight: 19 }}>Konuşma hafızasını ve sayaçları sıfırlar. Ses 85, uyku 60 saniye olur.</Text>
        <Tus ad="Profili uygula" ikincil tema={tema} disabled={kilit || ornek} onPress={demo} />
      </Kart>
    </ScrollView>
  );
}

const st = StyleSheet.create({
  icerik: { paddingHorizontal: 18, gap: 10, width: '100%', maxWidth: 660, alignSelf: 'center' },
  baslik: { fontSize: 34, fontWeight: '800', letterSpacing: -1.2 },
  satir: { flexDirection: 'row', justifyContent: 'space-between', gap: 10, alignItems: 'center' },
  link: { flexDirection: 'row', alignItems: 'center', gap: 6, minHeight: 44 },
  panel: { borderRadius: 22, paddingHorizontal: 8, paddingVertical: 16 },
  tus: { flex: 1, flexDirection: 'row', alignItems: 'center', alignSelf: 'stretch', gap: 9, borderWidth: 1, borderRadius: 17, minHeight: 62, padding: 12 },
});
