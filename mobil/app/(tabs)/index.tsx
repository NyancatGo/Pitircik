import { useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { router } from 'expo-router';

import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import Halka from '@/src/components/Halka';
import RobotYuzu from '@/src/components/RobotYuzu';
import { Kart, Rozet, Tus } from '@/src/components/Ortak';
import { sayacKalanSaniye, sayacYazisi } from '@/src/veri/ornek';
import { durumYazisi } from '@/src/types/robot';
import { hataYazisi } from '@/src/api/istemci';
import { renkler } from '@/src/tema/renkler';
import { useTema } from '@/src/tema/useTema';

export default function AnaEkran() {
  const { durum, yuz, baglanti, ornekMod, hata, ornekDegistir, ornekSec, yenile, soyleGonder, komutGonder, api } = useBaglanti();
  const [gecen, setGecen] = useState(0);
  const [hizliMesaj, setHizliMesaj] = useState<string | null>(null);
  const [hizliHata, setHizliHata] = useState<string | null>(null);
  const tema = useTema();
  const koyu = tema === renkler.koyu;
  const insets = useSafeAreaInsets();
  const robot = durum?.robot;
  const kopru = durum?.kopru;

  useEffect(() => {
    const zaman = setInterval(() => setGecen((n) => n + 1), 1000);
    return () => clearInterval(zaman);
  }, []);

  async function hizliEylem(islem: () => Promise<unknown>, mesaj: string) {
    setHizliHata(null);
    setHizliMesaj(null);
    try {
      const sonuc = await islem();
      setHizliMesaj(typeof sonuc === 'string' && sonuc ? sonuc : mesaj);
    } catch (e) {
      setHizliHata(hataYazisi(e));
    }
  }

  return (
    <ScrollView style={[styles.ekran, { backgroundColor: tema.zemin }]} contentContainerStyle={[styles.icerik, { paddingTop: insets.top + 16, paddingBottom: insets.bottom + 30 }]}>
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

      <RobotYuzu durum={robot?.durum} cevrimici={ornekMod ? Boolean(robot?.cevrimici) : Boolean(yuz?.cevrimici)} koyu={koyu} mutluluk={robot?.m} enerji={robot?.e} />
      <Text style={[styles.durumYazisi, { color: tema.metin }]}>{robot ? durumYazisi(robot) : 'Bağlantı bekleniyor…'}</Text>
      {hata ? (
        <Kart tema={tema}>
          <Text style={[styles.hata, { color: tema.hata }]}>{hata}</Text>
          <Text style={[styles.aciklama, { color: tema.ikincilMetin }]}>Telefonun laptopun etkin noktasına bağlı mı? Köprünün açık olduğundan emin ol.</Text>
          <Tus ad="Tekrar dene" tema={tema} ikincil onPress={yenile} />
        </Kart>
      ) : null}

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

      <Kart tema={tema}>
        <Text style={[styles.kartBaslik, { color: tema.metin }]}>Hızlı eylemler</Text>
        <View style={styles.ikiTus}>
          <View style={styles.esnek}><Tus ad="Soru sor" tema={tema} onPress={() => router.push('/sohbet')} /></View>
          <View style={styles.esnek}><Tus ad="Merhaba söylet" tema={tema} ikincil onPress={() => hizliEylem(() => soyleGonder('Merhaba, ben Pıtırcık!'), 'Pıtırcık konuşmaya başladı.')} /></View>
        </View>
        <View style={styles.ikiTus}>
          <View style={styles.esnek}><Tus ad="Zar at" tema={tema} ikincil onPress={() => hizliEylem(async () => {
            if (!api || ornekMod) return 'Örnek modda zar atıldı.';
            const cevap = await api.oyun({ tur: 'zar', adet: 2 });
            const gelen = cevap.sonuc?.sonuclar;
            return Array.isArray(gelen) ? `Zarlar: ${gelen.join(' ve ')}` : 'Zarlar atıldı.';
          }, 'Zarlar atıldı.')} /></View>
          <View style={styles.esnek}><Tus ad="Yazı-tura" tema={tema} ikincil onPress={() => hizliEylem(async () => {
            if (!api || ornekMod) return 'Örnek modda yazı-tura atıldı.';
            const cevap = await api.oyun({ tur: 'yazitura' });
            const yuz = cevap.sonuc?.sonuc;
            return yuz === 'tura' ? 'Tura' : yuz === 'yazi' ? 'Yazı' : 'Yazı-tura atıldı.';
          }, 'Yazı-tura atıldı.')} /></View>
        </View>
        <View style={styles.ikiTus}>
          <View style={styles.esnek}><Tus ad="Taş-kâğıt-makas" tema={tema} ikincil onPress={() => hizliEylem(async () => {
            if (!api || ornekMod) return 'Örnek modda oyun başladı.';
            const cevap = await api.oyun({ tur: 'tkm', oyuncu: 'tas' });
            const sn = cevap.sonuc?.sonuc;
            return sn === 'kazandin' ? 'Taşın yendi' : sn === 'kaybettin' ? 'Taşın yenildi' : 'Berabere';
          }, 'Oyun başlatıldı.')} /></View>
          <View style={styles.esnek}><Tus ad="Nefes" tema={tema} ikincil onPress={() => hizliEylem(() => komutGonder('nefes'), 'Nefes egzersizi başladı.')} /></View>
        </View>
        {hizliMesaj ? <Text style={[styles.aciklama, { color: tema.basari }]}>{hizliMesaj}</Text> : null}
        {hizliHata ? <Text style={[styles.hata, { color: tema.hata }]}>{hizliHata}</Text> : null}
      </Kart>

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
