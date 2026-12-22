import { useReducedMotion } from 'react-native-reanimated';
import { soruOlc } from '@/src/api/soru';
import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { ActivityIndicator, FlatList, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';
import { router, useFocusEffect } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import { ApiHatasi, hataYazisi } from '@/src/api/istemci';
import { KlavyeKacin } from '@/src/components/KlavyeKacin';
import { Isaret, PitiSimge, Tus } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';
import type { Tema } from '@/src/tema/renkler';
import { duyguYazisi, type SohbetTuru } from '@/src/types/robot';
import { ayniTur, sohbetSatirlari, type SohbetSatiri } from '@/src/veri/sohbet';

const ornekSorular = ['Kendini tanıtır mısın?', 'PWM nedir?', 'İki zar at'];

/** Cevap gelmeden robotun ne yaptığını gösteren balon metni. */
function canliYazi(durum: string | undefined, bekliyor: boolean): string | null {
  if (durum === 'LISTENING') return 'Dinliyor';
  if (durum === 'THINKING') return 'Düşünüyor';
  if (durum === 'TALKING') return 'Konuşuyor';
  return bekliyor ? 'Soruyu alıyor' : null;
}

/** Gönderilen ama henüz sohbet kaydına düşmemiş soru. */
interface BekleyenSoru {
  metin: string;
  saat: string;
  surum: number;
  basladi: number;
}

const BEKLEYEN_EN_FAZLA_MS = 60_000;

function sureYazi(sureler: Record<string, number>): string {
  const ilk = typeof sureler.ilk_ses === 'number' ? `ilk ses ${sureler.ilk_ses.toFixed(1)} sn` : '';
  const parcalar = [
    typeof sureler.stt === 'number' ? `STT ${sureler.stt.toFixed(1)}` : '',
    typeof sureler.llm === 'number' ? `LLM ${sureler.llm.toFixed(1)}` : '',
    typeof sureler.tts === 'number' ? `TTS ${sureler.tts.toFixed(1)}` : '',
  ].filter(Boolean);
  return [ilk, parcalar.join(' · ')].filter(Boolean).join(' · ');
}

function simdiSaat(): string {
  const t = new Date();
  return String(t.getHours()).padStart(2, '0') + ':' + String(t.getMinutes()).padStart(2, '0');
}

/** Yalnız kendisi yeniden çizilen üç nokta; sohbet listesini her 400 ms'de çizdirmez. */
function Noktalar({ renk }: { renk: string }) {
  const azalt = useReducedMotion();
  const [n, setN] = useState(1);
  useEffect(() => {
    if (azalt) return;
    const zaman = setInterval(() => setN((x) => (x % 3) + 1), 400);
    return () => clearInterval(zaman);
  }, [azalt]);
  return <Text style={[styles.mesaj, { color: renk }]}>{'.'.repeat(azalt ? 3 : n)}</Text>;
}

function CanliBalon({ bekleyen, yazi, tema }: { bekleyen: BekleyenSoru | null; yazi: string | null; tema: Tema }) {
  if (!bekleyen && !yazi) return null;
  return (
    <View style={[styles.tur, styles.canliTur]}>
      {bekleyen ? (
        <View style={[styles.balon, styles.kullanici, { backgroundColor: tema.anaEylem }]}>
          <Text selectable style={[styles.mesaj, { color: tema.eylemMetin }]}>{bekleyen.metin}</Text>
          <Text style={[styles.saat, { color: tema.eylemMetin }]}>{bekleyen.saat}</Text>
        </View>
      ) : null}
      {yazi ? (
        <View style={styles.robotSatiri} accessibilityLiveRegion="polite" accessibilityLabel={'Pıtırcık ' + yazi.toLowerCase()}>
          <PitiSimge boyut={29} />
          <View style={styles.robotGovde}>
            <Text style={[styles.mesajSahibi, { color: tema.ikincilMetin }]}>Pıtırcık</Text>
            <View style={[styles.balon, styles.robotBalonu, styles.canliBalon, { backgroundColor: tema.yuzey, borderColor: tema.kenar }]}>
              <Text style={[styles.mesaj, { color: tema.ikincilMetin }]}>{yazi}</Text>
              <Noktalar renk={tema.ikincilMetin} />
            </View>
          </View>
        </View>
      ) : null}
    </View>
  );
}

const Mesaj = memo(function Mesaj({ tur, tema }: { tur: SohbetTuru; tema: Tema }) {
  const saat = tur.zaman.includes('T') ? tur.zaman.slice(11, 16) : tur.zaman.slice(-8, -3);
  return (
    <View style={styles.tur}>
      {tur.duyulan ? (
        <View style={[styles.balon, styles.kullanici, { backgroundColor: tema.anaEylem }]}>
          <Text selectable style={[styles.mesaj, { color: tema.eylemMetin }]}>{tur.duyulan}</Text>
          {saat ? <Text style={[styles.saat, { color: tema.eylemMetin }]}>{saat}</Text> : null}
        </View>
      ) : null}
      <View style={styles.robotSatiri}>
        <PitiSimge boyut={29} />
        <View style={styles.robotGovde}>
          <Text style={[styles.mesajSahibi, { color: tema.ikincilMetin }]}>Pıtırcık</Text>
          <View style={[styles.balon, styles.robotBalonu, { backgroundColor: tema.yuzey, borderColor: tema.kenar }]}>
            <Text selectable style={[styles.mesaj, { color: tema.metin }]}>{tur.cevap}</Text>
            <Text style={[styles.saat, { color: tema.ikincilMetin }]}>
              {[duyguYazisi(tur.duygu), sureYazi(tur.sureler)].filter(Boolean).join(' · ')}
            </Text>
          </View>
        </View>
      </View>
    </View>
  );
}, (once, simdi) => once.tema === simdi.tema && ayniTur(once.tur, simdi.tur));

export default function SohbetEkrani() {
  const { durum, sohbet, sorGonder, sohbetYenile, ornekMod, baglanti } = useBaglanti();
  const azalt = useReducedMotion();
  const [odakta, odakla] = useState(false);
  const [metin, setMetin] = useState('');
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const [yenilemeHatasi, setYenilemeHatasi] = useState<string | null>(null);
  const [bekleyen, setBekleyen] = useState<BekleyenSoru | null>(null);
  const [ilkCekimBitti, setIlkCekimBitti] = useState(false);
  const oncekiUzunluk = useRef(0);
  const liste = useRef<FlatList<SohbetSatiri>>(null);
  const girdi = useRef<React.ComponentRef<typeof TextInput>>(null);
  const gonderKilit = useRef(false);
  const insets = useSafeAreaInsets();
  const tema = useTema();
  const robot = durum?.robot;
  const kopru = durum?.kopru;
  const sohbetSurumu = durum?.sohbet_surum;
  const cevrimdisi = !ornekMod && !robot?.cevrimici;
  const mesgul = !ornekMod && ['LISTENING', 'THINKING', 'TALKING'].includes(robot?.durum ?? '');
  const gunlukDoldu = !ornekMod && Boolean(kopru && kopru.gunluk_istek >= kopru.gunluk_sinir);
  const engelli = gonderiliyor || cevrimdisi || mesgul || gunlukDoldu;
  // Gönderilen soru, köprüde yeni bir sohbet turu oluşunca (cevap gelince) gerçek balonla yer değiştirir.
  const cevapDustu = Boolean(bekleyen && sohbet.sohbet_surum > bekleyen.surum
    && sohbet.turlar.some((tur) => tur.duyulan.trim() === bekleyen.metin.trim()));
  const gorunenSoru = bekleyen && !cevapDustu ? bekleyen : null;
  const canli = ornekMod || !robot?.cevrimici ? null : canliYazi(robot.durum, gorunenSoru !== null);
  const canliVar = gorunenSoru !== null || canli !== null;

  useEffect(() => {
    if (!bekleyen) return;
    const kalan = BEKLEYEN_EN_FAZLA_MS - (Date.now() - bekleyen.basladi);
    const zaman = setTimeout(() => setBekleyen(null), Math.max(0, kalan));
    return () => clearTimeout(zaman);
  }, [bekleyen]);

  const satirlar = useMemo(() => sohbetSatirlari(sohbet.turlar), [sohbet.turlar]);
  const renderItem = useCallback(({ item }: { item: SohbetSatiri }) => <Mesaj tur={item.tur} tema={tema} />, [tema]);

  useFocusEffect(useCallback(() => {
    if (ornekMod || sohbetSurumu === undefined) return;
    const denetleyici = new AbortController();
    sohbetYenile(denetleyici.signal)
      .then(() => { if (!denetleyici.signal.aborted) setYenilemeHatasi(null); })
      .catch((e) => { if (!denetleyici.signal.aborted) setYenilemeHatasi(hataYazisi(e)); })
      .finally(() => { if (!denetleyici.signal.aborted) setIlkCekimBitti(true); });
    return () => denetleyici.abort();
  }, [ornekMod, sohbetSurumu, sohbetYenile]));

  useEffect(() => {
    const uzunluk = sohbet.turlar.length;
    // Liste ters çevrili: en yeni satır ofset 0'dadır. Sohbet ilk kez dolunca kaymadan orada açılır.
    const animasyonlu = !azalt && oncekiUzunluk.current > 0;
    oncekiUzunluk.current = uzunluk;
    if (uzunluk === 0 && !canliVar) return;
    const zaman = setTimeout(() => liste.current?.scrollToOffset({ offset: 0, animated: animasyonlu }), animasyonlu ? 100 : 0);
    return () => clearTimeout(zaman);
  }, [sohbet.turlar.length, sohbet.sohbet_surum, canliVar, azalt]);

  const { soru, uzun, karakter, bayt } = soruOlc(metin);
  const gonderilemez = engelli || !soru || uzun;
  async function gonder() {
    if (gonderilemez || gonderKilit.current) return;
    gonderKilit.current = true;
    setGonderiliyor(true);
    setHata(null);
    setMetin('');
    // Soru balonu cevabı beklemeden hemen görünsün.
    if (!ornekMod) setBekleyen({ metin: soru, saat: simdiSaat(), surum: sohbet.sohbet_surum, basladi: Date.now() });
    try {
      await sorGonder(soru);
    } catch (e) {
      if (e instanceof ApiHatasi && e.belirsiz) {
        // Soru robota ulaşmış olabilir: kutuya geri koyup ikinci kez gönderdirme (çift cevap olur).
        setHata('Soru robota ulaşmış olabilir. Cevap gelmezse biraz sonra yeniden sor.');
      } else {
        setBekleyen(null);
        setMetin(soru);
        setHata(hataYazisi(e));
      }
    } finally {
      gonderKilit.current = false;
      setGonderiliyor(false);
    }
  }

  const altBaslik = ornekMod ? 'Örnek mod' : cevrimdisi ? (baglanti ? 'Robot çevrimdışı' : 'Henüz eşleşmedi')
    : mesgul ? 'Robot meşgul' : 'Yanıtı robot seslendirir';
  const ipucu = gunlukDoldu ? 'Günlük soru sınırı doldu' : cevrimdisi ? 'Robot çevrimdışı' : mesgul ? 'Pıtırcık meşgul…' : 'Bir soru yaz…';

  return (
    <KlavyeKacin style={[styles.ekran, { backgroundColor: tema.zemin }]}>
      <View style={[styles.icerik, { paddingTop: insets.top + 10 }]}>
        <View style={[styles.ust, { borderBottomColor: tema.kenar }]}>
          <PitiSimge boyut={45} />
          <View style={styles.ustYazi}>
            <Text accessibilityRole="header" style={[styles.baslik, { color: tema.metin }]}>Sohbet</Text>
            <Text style={[styles.altBaslik, { color: tema.ikincilMetin }]}>{altBaslik}</Text>
          </View>
          {kopru && !ornekMod ? (
            <Text accessibilityLabel={kopru.gunluk_istek + ' / ' + kopru.gunluk_sinir + ' günlük soru'}
              style={[styles.gunluk, { color: gunlukDoldu ? tema.hata : tema.ikincilMetin, backgroundColor: tema.yuzey2 }]}>
              {kopru.gunluk_istek}/{kopru.gunluk_sinir}
            </Text>
          ) : null}
        </View>

        {satirlar.length > 0 || canliVar ? (
          <FlatList
            ref={liste}
            inverted
            style={styles.esnek}
            data={satirlar}
            keyExtractor={(satir) => satir.anahtar}
            renderItem={renderItem}
            keyboardShouldPersistTaps="handled"
            contentContainerStyle={styles.liste}
            ListHeaderComponent={<CanliBalon bekleyen={gorunenSoru} yazi={canli} tema={tema} />}
          />
        ) : (
          <ScrollView style={styles.esnek} contentContainerStyle={[styles.liste, styles.bosListe]} keyboardShouldPersistTaps="handled">
            {!ornekMod && !cevrimdisi && !ilkCekimBitti ? (
              <View style={styles.bos} accessibilityLabel="Sohbet yükleniyor">
                <ActivityIndicator color={tema.ikincilMetin} />
              </View>
            ) : (
              <View style={styles.bos}>
                <PitiSimge boyut={58} />
                <Text style={[styles.bosBaslik, { color: tema.metin }]}>{cevrimdisi ? (baglanti ? 'Pıtırcık çevrimdışı' : 'Pıtırcık’la eşleş') : 'İlk sorunu sor'}</Text>
                {cevrimdisi ? (
                  <Tus tema={tema} simge="baglanti" ad={baglanti ? 'Bağlantıyı kontrol et' : 'Eşleştirmeyi aç'}
                    onPress={() => router.navigate('/baglanti')} />
                ) : (
                  <View style={styles.ornekler}>
                    {ornekSorular.map((soru) => (
                      <Pressable key={soru} accessibilityRole="button" disabled={engelli}
                        onPress={() => { setMetin(soru); girdi.current?.focus(); }}
                        style={[styles.ornek, { backgroundColor: tema.yuzey, borderColor: tema.kenar, opacity: engelli ? 0.6 : 1 }]}>
                        <Text style={[styles.ornekMetin, { color: tema.metin }]}>{soru}</Text>
                      </Pressable>
                    ))}
                  </View>
                )}
              </View>
            )}
          </ScrollView>
        )}

        {hata || yenilemeHatasi ? (
          <View>
            <Text accessibilityLiveRegion="polite" style={[styles.hata, { color: tema.hata }]}>{hata || yenilemeHatasi}</Text>
            {hata && !gonderilemez && !hata.includes('ulaşmış olabilir') ? (
              <Pressable accessibilityRole="button" onPress={gonder} style={styles.baglan}>
                <Text style={[styles.ornekMetin, { color: tema.vurgu }]}>Yeniden dene</Text>
              </Pressable>
            ) : null}
          </View>
        ) : null}
        {karakter > 0 ? <Text accessibilityLiveRegion={uzun ? 'polite' : 'none'} style={{ color: uzun ? tema.hata : tema.ikincilMetin, textAlign: 'right', marginVertical: 4 }}>
          {uzun ? 'Soruyu kısalt · ' : ''}{karakter}/200 karakter · {bayt}/250 bayt
        </Text> : null}
        {cevrimdisi && sohbet.turlar.length === 0 ? null : <View style={[styles.yazma, { backgroundColor: tema.yuzey, borderColor: uzun ? tema.hata : odakta ? tema.vurgu : tema.kenar }]}>
          <TextInput ref={girdi} onFocus={() => odakla(true)} onBlur={() => odakla(false)} value={metin} onChangeText={setMetin} onSubmitEditing={gonder} returnKeyType="send"
            placeholder={ipucu} placeholderTextColor={tema.ikincilMetin} style={[styles.girdi, { color: tema.metin }]}
            editable={!engelli} accessibilityLabel="Pıtırcık’a soru" />
          <Pressable accessibilityRole="button" accessibilityLabel="Soruyu gönder" accessibilityState={{ disabled: gonderilemez }}
            disabled={gonderilemez} onPress={gonder}
            style={({ pressed }) => [styles.gonder, { backgroundColor: tema.anaEylem, opacity: gonderilemez ? 0.45 : pressed ? 0.7 : 1 }]}>
            <Isaret ad="gonder" renk={tema.eylemMetin} boyut={21} />
          </Pressable>
        </View>}
      </View>
    </KlavyeKacin>
  );
}

const styles = StyleSheet.create({
  ekran: { flex: 1 },
  icerik: { flex: 1, width: '100%', maxWidth: 620, alignSelf: 'center', paddingHorizontal: 20, paddingBottom: 12 },
  ust: { flexDirection: 'row', alignItems: 'center', gap: 11, paddingBottom: 13, borderBottomWidth: 1 },
  ustYazi: { flex: 1, gap: 2 },
  baslik: { fontSize: 28, fontWeight: '800', letterSpacing: -1.1 },
  altBaslik: { fontSize: 13, lineHeight: 18, fontWeight: '500' },
  gunluk: { fontSize: 12, fontWeight: '700', paddingVertical: 7, paddingHorizontal: 10, borderRadius: 14, fontVariant: ['tabular-nums'] },
  hata: { fontSize: 13, marginBottom: 8 },
  esnek: { flex: 1 },
  // Ters listede 'flex-end' ekranın üstüdür: az mesaj varken sohbet yukarıdan başlar.
  liste: { gap: 17, paddingVertical: 16, flexGrow: 1, justifyContent: 'flex-end' },
  bosListe: { justifyContent: 'center' },
  tur: { gap: 11 },
  canliTur: { marginTop: 17 },
  canliBalon: { flexDirection: 'row', alignItems: 'baseline' },
  balon: { borderRadius: 19, paddingHorizontal: 14, paddingVertical: 10, borderWidth: 1, borderColor: 'transparent' },
  kullanici: { maxWidth: '86%', alignSelf: 'flex-end', borderBottomRightRadius: 5 },
  robotSatiri: { gap: 8, flexDirection: 'row', alignItems: 'flex-end', maxWidth: '90%' },
  robotGovde: { flexShrink: 1, gap: 4 },
  robotBalonu: { borderBottomLeftRadius: 5 },
  mesaj: { fontSize: 15, lineHeight: 22 },
  mesajSahibi: { fontSize: 11, fontWeight: '700', marginLeft: 4 },
  saat: { fontSize: 10, alignSelf: 'flex-end', marginTop: 3, opacity: 0.72 },
  bos: { alignItems: 'center', gap: 14, paddingVertical: 28, paddingHorizontal: 10 },
  bosBaslik: { textAlign: 'center', fontSize: 24, lineHeight: 30, fontWeight: '800', letterSpacing: -0.8 },
  ornekler: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', gap: 7 },
  ornek: { minHeight: 44, borderRadius: 20, borderWidth: 1, paddingHorizontal: 12, justifyContent: 'center' },
  ornekMetin: { fontSize: 13, fontWeight: '700' },
  baglan: { minHeight: 44, flexDirection: 'row', alignItems: 'center', gap: 5 },
  yazma: { borderRadius: 21, borderWidth: 1, padding: 6, flexDirection: 'row', gap: 4, alignItems: 'center' },
  girdi: { flex: 1, minHeight: 46, minWidth: 0, paddingHorizontal: 11, fontSize: 16 },
  gonder: { width: 46, height: 46, borderRadius: 15, alignItems: 'center', justifyContent: 'center' },
});
