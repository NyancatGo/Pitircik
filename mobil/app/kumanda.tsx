import { useEffect, useRef, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, TextInput, useWindowDimensions, View } from 'react-native';
import { useReducedMotion } from 'react-native-reanimated';
import Slider from '@react-native-community/slider';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { soruOlc } from '@/src/api/soru';
import { useRobotKomut } from '@/src/bilesen/useRobotKomut';
import { YUZ_W, YUZ_H } from '@/src/components/yuzModel';
import OyunSahnesi, { type OynananOyun } from '@/src/components/OyunSahnesi';
import RobotYuzu from '@/src/components/RobotYuzu';
import { GeriTusu, Kart, Tus } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';
import type { RobotDurumu } from '@/src/types/robot';
import { ornekOyun, oyunAyristir, type OyunTuru } from '@/src/veri/oyun';

const YUZLER = [
  { ad: 'Boşta', deger: 'IDLE' },
  { ad: 'Mutlu', deger: 'HAPPY' },
  { ad: 'Üzgün', deger: 'SAD' },
  { ad: 'Şaşkın', deger: 'SURPRISED' },
  { ad: 'Baş döndü', deger: 'DIZZY' },
  { ad: 'Uykulu', deger: 'SLEEPY' },
] as const;

// Bu iki durum robotun sesli sohbetini yönetir. /yuz komutu olarak gönderilmez.
const ONIZLEMELER = [
  { ad: 'Dinliyor', deger: 'LISTENING' },
  { ad: 'Düşünüyor', deger: 'THINKING' },
] as const;

const MELODI = [
  ['Neşeli', 'neseli'],
  ['Doğum günü', 'dogum_gunu'],
  ['Küçük yıldız', 'kucuk_yildiz'],
  ['Ninni', 'ninni'],
] as const;

export default function KumandaEkrani() {
  const { width } = useWindowDimensions();
  const scale = Math.min(1, (width - 72) / YUZ_W);
  const komut = useRobotKomut();
  const tema = useTema();
  const insets = useSafeAreaInsets();
  const robot = komut.ornekMod || komut.olcum.canli ? komut.olcum.robot : undefined;
  const [onizleme, setOnizleme] = useState<{ ad: string; deger: RobotDurumu } | null>(null);
  useEffect(() => {
    if (!onizleme) return;
    const zaman = setTimeout(() => setOnizleme(null), 2200);
    return () => clearTimeout(zaman);
  }, [onizleme]);
  const [metin, setMetin] = useState('');
  const [soru, setSoru] = useState('');
  const soyle = soruOlc(metin, 'soyle');
  const sor = soruOlc(soru);
  const sayac = (olcum: ReturnType<typeof soruOlc>) => (
    <Text accessibilityLiveRegion="polite" style={{ color: olcum.uzun ? tema.hata : tema.ikincilMetin }}>
      {olcum.uzun ? 'Metni kısalt · ' : ''}{olcum.karakter}/200 karakter · {olcum.bayt}/{olcum.sinir} bayt
    </Text>
  );
  const [ses, setSes] = useState<number | null>(null);
  const [oyun, setOyun] = useState<OynananOyun | null>(null);
  const liste = useRef<React.ComponentRef<typeof ScrollView>>(null);
  const azalt = useReducedMotion();
  // Oyun sahnesi son kartın altında açılır; tuşa basan görsün diye oraya kayar.
  useEffect(() => {
    if (!oyun) return;
    const zaman = setTimeout(() => liste.current?.scrollToEnd({ animated: !azalt }), 60);
    return () => clearTimeout(zaman);
  }, [oyun, azalt]);
  const oyunNo = useRef(0);
  const sesDeger = ses ?? robot?.ses ?? 85;
  const kilitli = komut.calisiyor || (!komut.ornekMod && !komut.olcum.canli);
  const cakismaz = kilitli || komut.mesgul;
  const melodiKilit = cakismaz || robot?.uzak_melodi === false || (!komut.ornekMod && !komut.api);
  const onizlenen = komut.mesgul ? null : onizleme;

  function oyna(tur: OyunTuru, tamam: string) {
    if (komut.ornekMod) setOyun({ ...ornekOyun(tur), no: ++oyunNo.current, ornek: true });
    void komut.calistir(async () => {
      try {
        const { sonuc } = await komut.api!.oyun({ tur, adet: tur === 'zar' ? 2 : undefined, oyuncu: tur === 'tkm' ? 'tas' : undefined });
        const oynanan = oyunAyristir(tur, sonuc);
        if (oynanan) setOyun({ ...oynanan, no: ++oyunNo.current, ornek: false });
      } catch (e) {
        setOyun(null);                     // başarısız oyunun yerinde öncekinin sonucu durmasın
        throw e;
      }
    }, tamam);
  }

  return (
    <View style={{ flex: 1, backgroundColor: tema.zemin }}>
      <ScrollView ref={liste} contentContainerStyle={[styles.icerik, { paddingTop: insets.top + 12, paddingBottom: insets.bottom + 28 }]} keyboardShouldPersistTaps="handled">
        <GeriTusu tema={tema} />
        <Text accessibilityRole="header" style={[styles.baslik, { color: tema.metin }]}>Kumanda</Text>
        <Text style={[styles.alt, { color: tema.ikincilMetin }]}>
          {komut.ornekMod ? 'Örnek mod · Komutlar telefonda kalır.' : komut.mesgul ? 'Pıtırcık meşgul. Konuşma bitince devam edebilirsin.'
            : komut.olcum.canli ? 'Robot bağlı' : komut.hata ?? 'Robot bağlantısı bekleniyor.'}
        </Text>
        <View style={[styles.sahne, { backgroundColor: tema.yuzZemin }]}>
          <View style={{ height: YUZ_H * scale, justifyContent: 'center' }}>
            <View style={{ transform: [{ scale }] }}>
              <RobotYuzu durum={onizlenen?.deger ?? robot?.durum} cevrimici={Boolean(onizlenen || komut.ornekMod || komut.olcum.canli)} koyu mutluluk={robot?.m} enerji={robot?.e} sevilme={onizlenen ? 0 : robot?.s} />
            </View>
          </View>
          {onizlenen ? <Text style={{ color: tema.goz, lineHeight: 19 }}>Önizleme · {onizlenen.ad}</Text> : <View style={{ height: 19 }} />}
        </View>

        <Kart tema={tema}>
          <Text style={[styles.kart, { color: tema.metin }]}>Yüz</Text>
          <View style={styles.izgara}>
            {YUZLER.map((yuz) => (
              <Pressable key={yuz.deger} accessibilityRole="button" disabled={cakismaz}
                onPress={() => {
                  setOnizleme(komut.ornekMod ? { ...yuz } : null);
                  void komut.calistir(
                    () => komut.komutGonder('yuz', { deger: yuz.deger.toLowerCase() }),
                    `${yuz.ad} yüzü robotta onaylandı.`,
                  );
                }}
                style={({ pressed }) => [styles.yuzTus, { borderColor: tema.kenar, backgroundColor: pressed || (komut.olcum.canli && robot?.durum === yuz.deger) ? tema.vurguYumusak : tema.yuzey, opacity: cakismaz ? 0.45 : 1 }]}>
                <Text style={{ color: tema.metin, fontWeight: '700' }}>{yuz.ad}</Text>
              </Pressable>
            ))}
          </View>
          <Text style={{ color: tema.ikincilMetin }}>Yalnızca telefonda önizle</Text>
          <View style={styles.izgara}>
            {ONIZLEMELER.map((yuz) => (
              <Pressable key={yuz.deger} accessibilityRole="button" accessibilityLabel={yuz.ad + ' önizlemesi'}
                disabled={komut.mesgul || komut.calisiyor} onPress={() => setOnizleme({ ...yuz })}
                style={[styles.yuzTus, { borderColor: tema.kenar, backgroundColor: tema.yuzey2, opacity: komut.mesgul || komut.calisiyor ? 0.5 : 1 }]}>
                <Text style={{ color: tema.metin, fontWeight: '600' }}>{yuz.ad}</Text>
              </Pressable>
            ))}
          </View>
        </Kart>

        <Kart tema={tema}>
          <Text style={[styles.kart, { color: tema.metin }]}>Söyle ve sor</Text>
          <TextInput value={metin} onChangeText={setMetin} placeholder="Söylenecek cümle" placeholderTextColor={tema.ikincilMetin}
            style={[styles.girdi, { color: tema.metin, borderColor: tema.kenar }]} accessibilityLabel="Söylenecek cümle" />
          {sayac(soyle)}
          <Tus ad="Bunu söylet" tema={tema} disabled={cakismaz || !soyle.soru || soyle.uzun} onPress={() => {
            const cumle = soyle.soru;
            void komut.calistir(() => komut.soyleGonder(cumle), 'Cümle robota iletildi.');
          }} />
          <TextInput value={soru} onChangeText={setSoru} placeholder="Sorulacak soru" placeholderTextColor={tema.ikincilMetin}
            style={[styles.girdi, { color: tema.metin, borderColor: tema.kenar }]} accessibilityLabel="Sorulacak soru" />
          {sayac(sor)}
          <Tus ad="Bunu sor" tema={tema} ikincil disabled={cakismaz || !sor.soru || sor.uzun} onPress={() => {
            const cumle = sor.soru;
            void komut.calistir(() => komut.sorGonder(cumle), 'Soru robota iletildi.');
          }} />
        </Kart>

        <Kart tema={tema}>
          <View style={styles.satir}>
            <Text style={[styles.kart, { color: tema.metin }]}>Ses</Text>
            <Text style={{ color: tema.vurgu, fontWeight: '800' }}>{Math.round(sesDeger)}</Text>
          </View>
          <Slider value={sesDeger} minimumValue={0} maximumValue={100} step={1}
            onValueChange={setSes} minimumTrackTintColor={tema.vurgu} maximumTrackTintColor={tema.kenar} thumbTintColor={tema.vurgu}
            onSlidingComplete={(v) => {
              setSes(null);
              void komut.calistir(() => komut.komutGonder('ses', { deger: Math.round(v) }), `Ses ${Math.round(v)} olarak doğrulandı.`);
            }}
            accessibilityLabel="Ses seviyesi" disabled={cakismaz} />
          <Tus ad="Nefes egzersizi" tema={tema} ikincil disabled={cakismaz} onPress={() => { void komut.calistir(() => komut.komutGonder('nefes'), 'Nefes egzersizi başladı.'); }} />
          <Tus ad={robot?.cevrimdisi ? 'Çevrimiçi moda al' : 'Çevrimdışı moda al'} tema={tema} ikincil disabled={cakismaz || komut.ornekMod}
            onPress={() => { void komut.calistir(() => komut.komutGonder('cevrimdisi', { deger: !robot?.cevrimdisi }), 'Çalışma modu doğrulandı.'); }} />
        </Kart>

        <Kart tema={tema}>
          <Text style={[styles.kart, { color: tema.metin }]}>Melodi ve oyun</Text>
          {robot?.uzak_melodi === false ? <Text style={{ color: tema.ikincilMetin }}>Bu yazılım melodiyi uzaktan çalmıyor.</Text> : null}
          <View style={styles.izgara}>
            {MELODI.map(([ad, kimlik]) => (
              <Pressable key={kimlik} accessibilityRole="button" disabled={melodiKilit}
                onPress={() => { void komut.calistir(async () => { await komut.api?.melodi(kimlik); }, `${ad} çalınıyor.`); }}
                style={[styles.yuzTus, { borderColor: tema.kenar, opacity: melodiKilit ? 0.45 : 1 }]}>
                <Text style={{ color: tema.metin, fontWeight: '700' }}>{ad}</Text>
              </Pressable>
            ))}
          </View>
          <Tus ad="İki zar at" tema={tema} ikincil disabled={cakismaz || (!komut.api && !komut.ornekMod)} onPress={() => oyna('zar', 'Zarlar atıldı.')} />
          <Tus ad="Yazı-tura" tema={tema} ikincil disabled={cakismaz || (!komut.api && !komut.ornekMod)} onPress={() => oyna('yazitura', 'Para atıldı.')} />
          <Tus ad="Taşla oyna" tema={tema} ikincil disabled={cakismaz || (!komut.api && !komut.ornekMod)} onPress={() => oyna('tkm', 'Oyun oynandı.')} />
          {oyun && oyun.ornek === komut.ornekMod ? <OyunSahnesi oyun={oyun} tema={tema} /> : null}
        </Kart>
      </ScrollView>
      {komut.komutHatasi || komut.mesaj ? (
        <Text accessibilityLiveRegion="polite" style={{ color: komut.komutHatasi ? tema.hata : tema.metin, textAlign: 'center',
          backgroundColor: tema.yuzey, padding: 12, paddingBottom: insets.bottom + 12 }}>
          {komut.komutHatasi ?? komut.mesaj}
        </Text>
      ) : null}
    </View>
  );
}

const styles = StyleSheet.create({
  icerik: { paddingHorizontal: 20, gap: 12, width: '100%', maxWidth: 680, alignSelf: 'center' },
  baslik: { fontSize: 34, fontWeight: '800', letterSpacing: -1.2 },
  alt: { fontSize: 14, lineHeight: 20, marginTop: -4 },
  sahne: { borderRadius: 28, paddingVertical: 18, alignItems: 'center' },
  kart: { fontSize: 18, fontWeight: '800' },
  izgara: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: 8 },
  yuzTus: { width: '48%', alignItems: 'center', borderWidth: 1, borderRadius: 14, paddingHorizontal: 12, minHeight: 44, justifyContent: 'center' },
  girdi: { borderWidth: 1, borderRadius: 14, minHeight: 48, paddingHorizontal: 12, fontSize: 16 },
  satir: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
});
