import { useEffect } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { RuhGecmisi } from '@/src/bulanik/grafik';
import { useBaglanti, useOlcum } from '@/src/baglanti/BaglantiContext';
import { Kart } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';
import type { Tema } from '@/src/tema/renkler';

export default function TeknikEkran() {
  const { durum, istatistik, istatistikYenile, ornekMod, hata } = useBaglanti();
  const tema = useTema();
  const insets = useSafeAreaInsets();
  const { robot, canli, kopruBagli, sonGorulme: gorulme, alindiMs } = useOlcum();
  const kopru = (ornekMod || kopruBagli) ? durum?.kopru : null;
  useEffect(() => {
    if (!ornekMod) void istatistikYenile().catch(() => undefined);
  }, [istatistikYenile, ornekMod]);

  const veri = ornekMod || canli ? robot : undefined;
  const { rssi, heap, uptime_sn: uptime } = veri ?? {};
  const son = alindiMs ? new Date(alindiMs).toLocaleTimeString('tr-TR') : null;

  return (
    <ScrollView style={{ backgroundColor: tema.zemin }} contentContainerStyle={[styles.icerik, { paddingTop: insets.top + 12, paddingBottom: insets.bottom + 28 }]}>
      <Pressable accessibilityRole="button" onPress={() => router.back()}><Text style={[styles.geri, { color: tema.vurgu }]}>Geri</Text></Pressable>
      <Text accessibilityRole="header" style={[styles.baslik, { color: tema.metin }]}>Durum</Text>
      <Text style={[styles.alt, { color: tema.ikincilMetin }]}>
        {ornekMod ? 'Örnek mod. Bu sayılar canlı ölçüm değildir.' : son ? 'Köprüden son yanıt · ' + son : 'Köprüden veri bekleniyor.'}
      </Text>
      {hata ? <Text style={{ color: tema.hata }}>{hata}</Text> : null}

      <Kart tema={tema}>
        <Satir ad="Sinyal" deger={rssi != null ? rssiYazi(rssi) : 'Yok'} tema={tema} />
        <Satir ad="Çalışma süresi" deger={uptime != null ? sureYazi(uptime) : 'Yok'} tema={tema} />
        <Satir ad="Boş bellek" deger={heap != null ? `${Math.round(heap / 1024)} KB` : 'Yok'} tema={tema} />
        <Satir ad="Robot yazılımı" deger={veri?.surum ?? 'Yok'} tema={tema} />
        <Satir ad="Köprü" deger={kopru ? `${kopru.surum} · ${kopru.openai ? 'OpenAI hazır' : 'OpenAI yok'}` : 'Yok'} tema={tema} />
        <Satir ad="Son görülme" deger={gorulme != null ? `${gorulme.toFixed(1)} sn önce` : 'Yok'} tema={tema} />
        <Satir ad="Robot adresi" deger={veri?.ip || 'Yok'} tema={tema} />
      </Kart>

      <Kart tema={tema}>
        <Text style={[styles.kart, { color: tema.metin }]}>Bugün</Text>
        {istatistik ? (
          <>
            <Satir ad="Soru" deger={`${istatistik.bugun_soru} / ${istatistik.gunluk_sinir}`} tema={tema} />
            <Satir ad="Ortalama ilk ses" deger={istatistik.ortalama_ilk_ses_sn != null ? `${istatistik.ortalama_ilk_ses_sn} sn` : 'Ölçüm yok'} tema={tema} />
            <Satir ad="Ortalama toplam" deger={istatistik.ortalama_toplam_sn != null ? `${istatistik.ortalama_toplam_sn} sn` : 'Ölçüm yok'} tema={tema} />
            <Satir ad="Medyan ilk ses" deger={istatistik.medyan_ilk_ses_sn != null ? `${istatistik.medyan_ilk_ses_sn} sn` : 'Ölçüm yok'} tema={tema} />
            <Satir ad="p90 ilk ses" deger={istatistik.p90_ilk_ses_sn != null ? `${istatistik.p90_ilk_ses_sn} sn · ${istatistik.ilk_ses_ornek ?? 0} örnek` : 'Ölçüm yok'} tema={tema} />
            {veri?.ilk_yanit_ms != null ? <Satir ad="Robotun son sesi" deger={`${(veri.ilk_yanit_ms / 1000).toFixed(2)} sn`} tema={tema} /> : null}
            {istatistik.llm_kullanimi && istatistik.llm_kullanimi.olculen_tur > 0 ? (
              <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>
                Model {istatistik.llm_kullanimi.cagri} çağrı, {istatistik.llm_kullanimi.girdi} giriş, {istatistik.llm_kullanimi.cikti} çıkış
                {istatistik.llm_kullanimi.tahmini_usd != null ? `, yaklaşık ${istatistik.llm_kullanimi.tahmini_usd.toFixed(4)} USD` : ''}.
                Ayrı STT, LLM ve TTS süreleri bu uçta yok.
              </Text>
            ) : <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>Ayrı STT, LLM ve TTS süreleri bu uçta gelmiyor.</Text>}
            <Text style={[styles.kucuk, { color: tema.metin }]}>
              {Object.keys(istatistik.duygular).length
                ? Object.entries(istatistik.duygular).map(([ad, n]) => `${ad} ${n}`).join(' · ')
                : 'Duygu kaydı yok.'}
            </Text>
            {istatistik.ruh_gecmisi.length ? (
              <RuhGecmisi noktalar={istatistik.ruh_gecmisi} tema={tema} />
            ) : <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>Ruh hâli geçmişi yok.</Text>}
          </>
        ) : <Text style={[styles.kucuk, { color: tema.ikincilMetin }]}>İstatistik henüz gelmedi.</Text>}
      </Kart>
    </ScrollView>
  );
}

function rssiYazi(rssi: number): string {
  const kalite = rssi >= -55 ? 'güçlü' : rssi >= -70 ? 'orta' : 'zayıf';
  return `${rssi} dBm · ${kalite}`;
}

function sureYazi(sn: number): string {
  const saat = Math.floor(sn / 3600);
  const dakika = Math.floor((sn % 3600) / 60);
  const saniye = sn % 60;
  if (saat > 0) return `${saat} sa ${dakika} dk`;
  return `${dakika} dk ${String(saniye).padStart(2, '0')} sn`;
}

function Satir({ ad, deger, tema }: { ad: string; deger: string; tema: Tema }) {
  return (
    <View style={styles.satir}>
      <Text style={{ color: tema.ikincilMetin }}>{ad}</Text>
      <Text style={{ color: tema.metin, fontWeight: '700', flexShrink: 1, textAlign: 'right' }}>{deger}</Text>
    </View>
  );
}

const styles = StyleSheet.create({
  icerik: { paddingHorizontal: 20, gap: 12, width: '100%', maxWidth: 680, alignSelf: 'center' },
  geri: { fontWeight: '700', fontSize: 16, minHeight: 36 },
  baslik: { fontSize: 34, fontWeight: '800', letterSpacing: -1.2 },
  alt: { fontSize: 14, lineHeight: 20, marginTop: -4 },
  kart: { fontSize: 18, fontWeight: '800' },
  satir: { flexDirection: 'row', justifyContent: 'space-between', gap: 12, minHeight: 28, alignItems: 'center' },
  kucuk: { fontSize: 13, lineHeight: 18 },
});
