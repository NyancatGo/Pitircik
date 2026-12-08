import { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { router } from 'expo-router';

import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import Halka from '@/src/components/Halka';
import RobotYuzu from '@/src/components/RobotYuzu';
import { Kart, Rozet, Tus } from '@/src/components/Ortak';
import { sayacKalanSaniye, sayacYazisi } from '@/src/veri/ornek';
import { durumYazisi } from '@/src/types/robot';
import { renkler } from '@/src/tema/renkler';

export default function AnaEkran() {
  const { durum, baglanti, ornekMod, hata, ornekDegistir, ornekSec, yenile } = useBaglanti();
  const [gecen, setGecen] = useState(0);
  const koyu = true;
  const tema = renkler[koyu ? 'koyu' : 'acik'];
  const robot = durum?.robot;
  const kopru = durum?.kopru;

  useEffect(() => {
    const zaman = setInterval(() => setGecen((n) => n + 1), 1000);
    return () => clearInterval(zaman);
  }, []);

  return (
    <ScrollView style={[styles.ekran, { backgroundColor: tema.zemin }]} contentContainerStyle={styles.icerik}>
      <View style={styles.ust}>
        <View>
          <Text style={[styles.kucukBaslik, { color: tema.vurgu }]}>PITIRCIK</Text>
          <Text style={[styles.baslik, { color: tema.metin }]}>Merhaba!</Text>
        </View>
        <Pressable onPress={() => router.push('/baglanti')} accessibilityRole="button" accessibilityLabel="Bağlantı ayarları">
          <Text style={[styles.baglantiTusu, { color: tema.vurgu }]}>{baglanti || ornekMod ? 'Ayarlar' : 'Eşleştir'}</Text>
        </Pressable>
      </View>

      <View style={styles.rozetler}>
        <Rozet ad="Robot" aktif={Boolean(robot?.cevrimici)} tema={tema} />
        <Rozet ad="Köprü" aktif={Boolean(kopru)} tema={tema} />
        <Rozet ad="OpenAI" aktif={Boolean(kopru?.openai)} tema={tema} />
      </View>

      <RobotYuzu durum={robot?.durum} cevrimici={Boolean(robot?.cevrimici)} koyu={koyu} />
      <Text style={[styles.durumYazisi, { color: tema.metin }]}>{robot ? durumYazisi(robot) : 'Bağlantı bekleniyor…'}</Text>
      {hata ? <Text style={[styles.hata, { color: tema.hata }]}>{hata}</Text> : null}

      {!baglanti && !ornekMod ? (
        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Pıtırcık’a bağlan</Text>
          <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>Köprüyle eşleştir veya ekranları örnek verilerle dene.</Text>
          <View style={styles.ikiTus}>
            <View style={styles.esnek}><Tus ad="Eşleştir" tema={tema} onPress={() => router.push('/baglanti')} /></View>
            <View style={styles.esnek}><Tus ad="Örnek mod" tema={tema} ikincil onPress={() => ornekSec(true)} /></View>
          </View>
        </Kart>
      ) : null}

      <View style={styles.halkalar}>
        <Halka ad="Mutluluk" deger={robot?.m ?? 0} renk={tema.vurgu} tema={tema} />
        <Halka ad="Enerji" deger={robot?.e ?? 0} renk={tema.basari} tema={tema} />
        <View style={styles.sicaklikKart}>
          <Text style={[styles.sicaklikDeger, { color: tema.metin }]}>{robot?.sicaklik != null ? `${Math.round(robot.sicaklik)}°` : '—'}</Text>
          <Text style={[styles.sicaklikAd, { color: tema.ikincilMetin }]}>Sıcaklık</Text>
        </View>
      </View>

      {robot?.sayaclar?.length ? (
        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Açık sayaçlar</Text>
          {robot.sayaclar.map((sayac, n) => {
            const kalan = sayacKalanSaniye(sayac.kalan_sn, gecen * 1000);
            return (
              <View style={styles.sayacSatir} key={`${sayac.tur}-${n}`}>
                <Text style={[styles.sayacAd, { color: tema.ikincilMetin }]}>
                  {sayac.tur === 'pomodoro' ? `Pomodoro ${sayac.tur_no}/${sayac.tur_sayisi}` : sayac.tur === 'hatirlatma' ? 'Hatırlatma' : 'Zamanlayıcı'}
                </Text>
                <Text style={[styles.sayacSure, { color: tema.vurgu }]}>{sayacYazisi(kalan)}</Text>
              </View>
            );
          })}
        </Kart>
      ) : null}

      {ornekMod ? (
        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Yüz önizlemesi</Text>
          <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>Tüm robot durumlarını sırayla dene.</Text>
          <Tus ad="Sonraki yüz" tema={tema} ikincil onPress={ornekDegistir} />
          <Tus ad="Örnek modu kapat" tema={tema} ikincil onPress={() => ornekSec(false)} />
        </Kart>
      ) : null}

      <Tus ad="Durumu yenile" tema={tema} ikincil onPress={yenile} />
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  ekran: { flex: 1 },
  icerik: { padding: 22, paddingTop: 60, paddingBottom: 40, gap: 20 },
  ust: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  kucukBaslik: { fontSize: 13, fontWeight: '800', letterSpacing: 2 },
  baslik: { fontSize: 32, fontWeight: '800', marginTop: 3 },
  baglantiTusu: { fontSize: 16, fontWeight: '700', padding: 10 },
  rozetler: { flexDirection: 'row', gap: 8, flexWrap: 'wrap' },
  durumYazisi: { fontSize: 20, fontWeight: '600', textAlign: 'center', marginTop: -6 },
  hata: { fontSize: 14, textAlign: 'center' },
  kartBaslik: { fontSize: 18, fontWeight: '700' },
  aciklama: { fontSize: 15, lineHeight: 22 },
  ikiTus: { flexDirection: 'row', gap: 10 },
  esnek: { flex: 1 },
  halkalar: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-around' },
  sicaklikKart: { width: 92, alignItems: 'center' },
  sicaklikDeger: { fontSize: 30, fontWeight: '700', height: 78, textAlignVertical: 'center' },
  sicaklikAd: { fontSize: 13, marginTop: 3 },
  sayacSatir: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  sayacAd: { fontSize: 15 },
  sayacSure: { fontSize: 24, fontWeight: '700', fontVariant: ['tabular-nums'] },
});
