import { useCallback, useState } from 'react';
import { Alert, Platform, ScrollView, StyleSheet, Switch, Text, TextInput, View } from 'react-native';
import Slider from '@react-native-community/slider';
import Constants from 'expo-constants';
import { router, useFocusEffect } from 'expo-router';

import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { hataYazisi } from '@/src/api/istemci';
import { BaglantiKes, Kart, SayfaBasligi, Tus } from '@/src/components/Ortak';
import { KlavyeKacin } from '@/src/components/KlavyeKacin';
import { sayiKlavyesi } from '@/src/components/KlavyeBitti';
import { useTema } from '@/src/tema/useTema';
import { duyguYazisi } from '@/src/types/robot';
import { ruhCubuklari } from '@/src/veri/ruh';
import { surumYazisi } from '@/src/veri/surum';

export default function AyarlarEkrani() {
  const { baglanti, durum, ornekMod, komutGonder, istatistik, istatistikYenile, baglantiyiKes, yenile } = useBaglanti();
  const robot = durum?.robot;
  const kopru = durum?.kopru;
  const [sesGirdi, setSesGirdi] = useState<number | null>(null);
  const ses = sesGirdi ?? robot?.ses ?? 85;
  const [uykuGirdi, setUykuGirdi] = useState<string | null>(null);
  const uyku = uykuGirdi ?? String(robot?.uyku_sn ?? 60);
  const [hata, setHata] = useState<string | null>(null);
  const [bilgi, setBilgi] = useState<string | null>(null);
  const [calisiyor, setCalisiyor] = useState(false);
  const komutKapali = calisiyor || ornekMod || !robot?.cevrimici;
  const insets = useSafeAreaInsets();
  const tema = useTema();

  // Sekme açık kaldığı için her gelişte tazele: sesle sorulan sorular da sayılsın.
  useFocusEffect(useCallback(() => {
    const zaman = setTimeout(() => istatistikYenile().catch((e) => setHata(hataYazisi(e))), 0);
    return () => clearTimeout(zaman);
  }, [istatistikYenile]));

  async function islem(fn: () => Promise<void>, mesaj: string) {
    setCalisiyor(true);
    setHata(null);
    setBilgi(null);
    try {
      await fn();
      setBilgi(mesaj);
    } catch (e) {
      setHata(hataYazisi(e));
    } finally {
      setCalisiyor(false);
    }
  }

  async function sesKaydet(deger: number) {
    setSesGirdi(deger);
    if (ornekMod) return;
    await islem(() => komutGonder('ses', { deger }), `Ses seviyesi ${deger} olarak doğrulandı.`);
    setSesGirdi(null);
  }

  function anahtar(ad: 'sohbet' | 'hmm' | 'yazi' | 'hareket' | 'alkis' | 'canli' | 'gece', deger: boolean) {
    if (!ornekMod) islem(() => komutGonder(ad, { deger }), 'Ayar robotta doğrulandı.');
  }

  const istatistikSatir = istatistik
    ? `${istatistik.bugun_soru}/${istatistik.gunluk_sinir} soru · ${istatistik.ortalama_ilk_ses_sn != null ? `${istatistik.ortalama_ilk_ses_sn} sn ilk ses` : 'ilk ses ölçümü yok'}`
    : 'İstatistik bekleniyor…';
  const ayarlar = [
    ['Sohbet modu', 'sohbet', robot?.sohbet],
    ['Düşünme sesi', 'hmm', robot?.hmm],
    ['Konuşma yazısı', 'yazi', robot?.yazi],
    ['Hareketler', 'hareket', robot?.hareket],
    ['Alkış tepkisi', 'alkis', robot?.alkis],
    ['Canlı yüz geçişleri', 'canli', robot?.canli],
    [robot?.gece_kisik ? 'Gece modu (etkin)' : 'Gece modu', 'gece', robot?.gece],
  ] as const;

  return (
    <KlavyeKacin>
      <ScrollView style={[styles.ekran, { backgroundColor: tema.zemin }]} contentContainerStyle={[styles.icerik, { paddingTop: insets.top + 16, paddingBottom: insets.bottom + 30 }]} keyboardShouldPersistTaps="handled">
        <SayfaBasligi ad="Ayarlar" tema={tema} aciklama={ornekMod ? 'Örnek mod · Robot ayarları salt okunur.' : undefined} />
        {!ornekMod && !robot?.cevrimici ? <Tus ad={baglanti ? 'Bağlantıyı kontrol et' : 'Pıtırcık’ı eşleştir'}
          simge="baglanti" tema={tema} onPress={() => router.navigate('/baglanti')} /> : null}
        {hata ? <Text style={[styles.hata, { color: tema.hata }]}>{hata}</Text> : null}
        {bilgi ? <Text style={[styles.bilgi, { color: tema.basari }]}>{bilgi}</Text> : null}
        {calisiyor ? <Text style={[styles.bilgi, { color: tema.ikincilMetin }]}>Robotun yanıtı bekleniyor…</Text> : null}

        <Kart tema={tema}>
          <View style={styles.satir}>
            <Text style={[styles.kartBaslik, { color: tema.metin }]}>Ses seviyesi</Text>
            <Text style={[styles.deger, { color: tema.vurgu }]}>{ses}</Text>
          </View>
          <Slider
            value={ses}
            onValueChange={setSesGirdi}
            onSlidingComplete={(v) => sesKaydet(Math.round(v))}
            minimumValue={0}
            maximumValue={100}
            step={1}
            minimumTrackTintColor={tema.vurgu}
            maximumTrackTintColor={tema.kenar}
            thumbTintColor={tema.vurgu}
            accessibilityLabel="Ses seviyesi"
            disabled={komutKapali}
          />
          <View style={styles.satir}>
            <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>0</Text>
            <Text style={[styles.kucuk, { color: tema.vurgu }]}>85 önerilen</Text>
            <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>100</Text>
          </View>
          {ayarlar.filter(([, , deger]) => deger !== undefined).map(([ad, anahtarAdi, deger]) => (
            <View style={styles.satir} key={anahtarAdi}>
              <Text style={[styles.metin, { color: tema.metin }]}>{ad}</Text>
              <Switch value={Boolean(deger)} disabled={komutKapali} onValueChange={(v) => anahtar(anahtarAdi, v)} trackColor={{ false: tema.kenar, true: tema.vurgu }} thumbColor={Platform.OS === 'android' ? tema.metin : undefined} accessibilityLabel={ad} />
            </View>
          ))}
          <View style={styles.satir}>
            <Text style={[styles.metin, { color: tema.metin }]}>Çevrimdışı mod</Text>
            <Switch value={Boolean(robot?.cevrimdisi)} disabled={komutKapali} onValueChange={(v) => { if (!ornekMod) islem(() => komutGonder('cevrimdisi', { deger: v }), 'Çalışma modu robotta doğrulandı.'); }} trackColor={{ false: tema.kenar, true: tema.vurgu }} thumbColor={Platform.OS === 'android' ? tema.metin : undefined} accessibilityLabel="Çevrimdışı mod" />
          </View>
          <Text style={[styles.metin, { color: tema.metin }]}>Uykuya geçiş (sn)</Text>
          <View style={styles.uykuSatir}>
            <TextInput value={uyku} onChangeText={setUykuGirdi} editable={!komutKapali} keyboardType="number-pad" {...sayiKlavyesi} maxLength={4} style={[styles.uykuGirdi, { color: tema.metin, borderColor: tema.kenar, backgroundColor: tema.zemin }]} accessibilityLabel="Uykuya geçiş süresi" />
            <Tus ad="Kaydet" tema={tema} ikincil disabled={komutKapali} onPress={() => {
              const n = Number(uyku);
              if (!Number.isInteger(n) || n < 10 || n > 3600) setHata('Uyku süresi 10–3600 saniye olmalı.');
              else if (!ornekMod) void islem(() => komutGonder('uyku', { deger: n }), 'Uyku süresi robotta doğrulandı.')
                .finally(() => setUykuGirdi(null));
            }} />
          </View>
        </Kart>

        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Robot ve bağlantı</Text>
          <Tus ad="Bağlantı ayarları" simge="baglanti" tema={tema} ikincil onPress={() => router.push('/baglanti')} />
          <Tus ad="Nefes egzersizi" tema={tema} ikincil disabled={komutKapali} onPress={() => { if (!ornekMod) islem(() => komutGonder('nefes'), 'Nefes egzersizi komutu gönderildi.'); }} />
          <Tus ad="Mutlu yüzü göster" tema={tema} ikincil disabled={komutKapali} onPress={() => { if (!ornekMod) islem(() => komutGonder('yuz', { deger: 'happy' }), 'Yüz önizlemesi gönderildi.'); }} />
          <Tus ad="Bağlantıyı yenile" tema={tema} ikincil onPress={yenile} />
          <Tus ad="Hafızayı sıfırla" tema={tema} ikincil disabled={komutKapali} onPress={() => Alert.alert('Hafıza sıfırlansın mı?', 'Konuşma hafızası yeni bir oturumla başlar.', [
            { text: 'Vazgeç', style: 'cancel' },
            { text: 'Sıfırla', style: 'destructive', onPress: () => { if (!ornekMod) islem(() => komutGonder('unut'), 'Hafızayı sıfırlama komutu gönderildi.'); } },
          ])} />
          {baglanti && !ornekMod ? <BaglantiKes tema={tema} onay={baglantiyiKes} /> : null}
        </Kart>

        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Bugünkü istatistik</Text>
          <Text style={[styles.metin, { color: tema.metin }]}>{istatistikSatir}</Text>
          <Text style={[styles.metin, { color: tema.ikincilMetin }]}>Günlük sınır: {kopru?.gunluk_sinir ?? istatistik?.gunluk_sinir ?? 300}</Text>
          {istatistik?.medyan_ilk_ses_sn != null && istatistik.p90_ilk_ses_sn != null ? (
            <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>
              Köprü ilk sesi · medyan {istatistik.medyan_ilk_ses_sn} sn · p90 {istatistik.p90_ilk_ses_sn} sn ({istatistik.ilk_ses_ornek ?? 0})
            </Text>
          ) : null}
          {robot?.cevrimici && robot.ilk_yanit_ms != null ? (
            <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>Robotun son sesli yanıtı · {(robot.ilk_yanit_ms / 1000).toFixed(2)} sn</Text>
          ) : null}
          {istatistik?.llm_kullanimi && istatistik.llm_kullanimi.olculen_tur > 0 ? (
            <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>
              Model · {istatistik.llm_kullanimi.cagri} çağrı · {istatistik.llm_kullanimi.girdi} giriş · {istatistik.llm_kullanimi.onbellek} önbellek · {istatistik.llm_kullanimi.cikti} çıkış
              {istatistik.llm_kullanimi.tahmini_usd != null
                ? ' · Tahmini ' + istatistik.llm_kullanimi.tahmini_usd.toFixed(4) + ' USD (ölçülen metin çağrıları)'
                : ''}
            </Text>
          ) : null}
          {istatistik?.ruh_gecmisi.length ? <RuhGrafigi noktalar={istatistik.ruh_gecmisi} renk={tema.vurgu} /> : null}
          {istatistik ? <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>Duygular: {Object.entries(istatistik.duygular).map(([ad, n]) => `${duyguYazisi(ad) || ad} ${n}`).join(' · ') || 'Henüz kayıt yok'}</Text> : null}
        </Kart>

        <Text style={[styles.kucuk, styles.surum, { color: tema.ikincilMetin }]}>
          Uygulama sürümü {surumYazisi(Constants.expoConfig)}
          {robot?.surum ? ` · Robot yazılımı ${robot.surum}` : ''}
        </Text>
      </ScrollView>
    </KlavyeKacin>
  );
}

function RuhGrafigi({ noktalar, renk }: { noktalar: { sn: number; m: number; e: number }[]; renk: string }) {
  const cubuklar = ruhCubuklari(noktalar);
  const enFazla = Math.max(1, ...cubuklar);
  return (
    <View style={styles.grafik} accessibilityLabel="Son 24 saatin mutluluk grafiği">
      {cubuklar.map((m, i) => (
        <View key={i} style={[styles.cubuk, { height: Math.max(4, (m / enFazla) * 80), backgroundColor: renk }]} />
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  surum: { textAlign: 'center', marginTop: 4 },
  ekran: { flex: 1 },
  icerik: { padding: 20, paddingTop: 56, paddingBottom: 40, gap: 16, maxWidth: 620, width: '100%', alignSelf: 'center' },
  hata: { fontSize: 14, lineHeight: 20 },
  bilgi: { fontSize: 14, lineHeight: 20 },
  kartBaslik: { fontSize: 19, fontWeight: '700' },
  satir: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', minHeight: 44 },
  deger: { fontSize: 24, fontWeight: '700' },
  metin: { flexShrink: 1, fontSize: 15, lineHeight: 22 },
  kucuk: { fontSize: 12 },
  uykuSatir: { flexDirection: 'row', alignItems: 'center', gap: 10, marginTop: 6 },
  uykuGirdi: { minWidth: 0, flex: 1, minHeight: 46, borderWidth: 1, borderRadius: 12, paddingHorizontal: 10, fontSize: 16 },
  grafik: { height: 90, flexDirection: 'row', alignItems: 'flex-end', gap: 4 },
  cubuk: { flex: 1, borderRadius: 3, minWidth: 3 },
});
