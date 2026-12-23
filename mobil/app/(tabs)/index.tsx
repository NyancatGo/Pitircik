import { memo, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View, useWindowDimensions } from 'react-native';
import Animated, { useReducedMotion } from 'react-native-reanimated';
import * as Haptics from 'expo-haptics';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { router } from 'expo-router';

import { hataYazisi } from '@/src/api/istemci';
import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import { Belir, Cubuk, SayanSayi, useBasma, YumusakYazi } from '@/src/components/Hareketli';
import { Isaret, Kart, PitiSimge, Tus, type IsaretAdi } from '@/src/components/Ortak';
import KalanSure from '@/src/components/KalanSure';
import OyunSahnesi, { type OynananOyun } from '@/src/components/OyunSahnesi';
import RobotSahnesi from '@/src/components/RobotSahnesi';
import { useTema } from '@/src/tema/useTema';
import { sahne, type Tema } from '@/src/tema/renkler';
import { durumYazisi } from '@/src/types/robot';
import { ornekOyun, oyunAyristir, type OyunSonucu, type OyunTuru } from '@/src/veri/oyun';

const eylemler = [
  ['Nefes egzersizi', 'nefes', 'nefes'],
  ['Merhaba söylet', 'ses', 'selam'],
  ['Zar at', 'zar', 'zar'],
  ['Yazı-tura', 'para', 'yazi'],
  ['Taşla oyna', 'oyun', 'tkm'],
] as const;

type Eylem = (typeof eylemler)[number][2];

const OYUNLAR: Partial<Record<Eylem, OyunTuru>> = { zar: 'zar', yazi: 'yazitura', tkm: 'tkm' };

function Olcu({ ad, deger, ek, cubuk = false, tema }: { ad: string; deger?: number | null; ek?: string; cubuk?: boolean; tema: Tema }) {
  const yazi = [styles.olcuSayi, { color: tema.metin }];
  return (
    <View style={styles.olcu}>
      {deger == null ? <Text style={yazi}>—</Text> : <SayanSayi deger={Math.round(deger)} ek={ek} style={yazi} />}
      <Text style={[styles.olcuEtiket, { color: tema.ikincilMetin }]}>{ad}</Text>
      {cubuk && deger != null ? <Cubuk oran={deger / 100} renk={ad === 'Enerji' ? tema.basari : tema.vurgu} zemin={tema.yuzey2} style={styles.iz} /> : null}
    </View>
  );
}

function EylemTusu({ ad, simge, tema, disabled, calisiyor, onPress }: {
  ad: string; simge: IsaretAdi; tema: Tema; disabled: boolean; calisiyor: boolean; onPress: () => void;
}) {
  const renk = simge === 'nefes' ? tema.basari : tema.vurgu;
  const { stil, ...basma } = useBasma();
  return (
    <Animated.View style={[styles.eylemYeri, stil]}>
      <Pressable {...basma} accessibilityRole="button" accessibilityState={{ disabled, busy: calisiyor }} disabled={disabled}
        onPress={onPress}
        style={({ pressed }) => [styles.eylem, { backgroundColor: tema.yuzey, borderColor: calisiyor ? renk : tema.kenar,
          opacity: disabled && !calisiyor ? 0.58 : pressed ? 0.75 : 1 }]}>
        <View style={[styles.eylemSimge, { backgroundColor: simge === 'nefes' ? tema.basariYumusak : tema.vurguYumusak }]}>
          {calisiyor ? <ActivityIndicator size="small" color={renk} /> : <Isaret ad={simge} renk={renk} boyut={19} />}
        </View>
        <Text style={[styles.eylemMetni, { color: tema.metin }]}>{ad}</Text>
      </Pressable>
    </Animated.View>
  );
}

const ARACLAR = [
  ['/beyin', 'beyin', 'Beyin', 'Kurallar ve üyelik'],
  ['/kumanda', 'oyun', 'Kumanda', 'Yüz, ses, oyun'],
  ['/sunum', 'sunum', 'Sunum', 'Ders akışı'],
  ['/teknik', 'sinyal', 'Durum', 'Sinyal ve süre'],
  ['/deney', 'deney', 'Deney', '3B yüzey ve CSV'],
  ['/karakter', 'yuz', 'Karakter', 'Hafıza ve oyun'],
] as const;

const AracKarti = memo(function AracKarti({ arac: [yol, simge, ad, alt], nane, genislik, tema }: {
  arac: (typeof ARACLAR)[number]; nane: boolean; genislik: '100%' | '48%'; tema: Tema;
}) {
  const { stil, ...basma } = useBasma();
  return (
    <Animated.View style={[styles.yolYeri, { width: genislik }, stil]}>
      <Pressable {...basma} accessibilityRole="button" accessibilityLabel={ad} accessibilityHint={alt} onPress={() => router.navigate(yol)}
        style={({ pressed }) => [styles.yolTusu, { backgroundColor: pressed ? tema.yuzey2 : tema.yuzey, borderColor: tema.kenar }]}>
        <View style={styles.bolumUst}>
          <View style={[styles.eylemSimge, { backgroundColor: nane ? tema.basariYumusak : tema.vurguYumusak }]}>
            <Isaret ad={simge} renk={nane ? tema.basari : tema.vurgu} boyut={21} />
          </View>
          <Isaret ad="ok" renk={tema.ikincilMetin} boyut={16} />
        </View>
        <Text style={[styles.yolAd, { color: tema.metin }]}>{ad}</Text>
        <Text style={[styles.yolAlt, { color: tema.ikincilMetin }]}>{alt}</Text>
      </Pressable>
    </Animated.View>
  );
});

export default function AnaEkran() {
  const { durum, yuz, baglanti, ornekMod, hata, ornekDegistir, ornekSec, yenile, soyleGonder, komutGonder, api, acilisHazir } = useBaglanti();
  const [hizliMesaj, setHizliMesaj] = useState<string | null>(null);
  const [hizliHata, setHizliHata] = useState<string | null>(null);
  const [oyun, setOyun] = useState<OynananOyun | null>(null);
  const oyunNo = useRef(0);
  const kaydirma = useRef<React.ComponentRef<typeof ScrollView>>(null);
  const azalt = useReducedMotion();
  // Oyun sahnesi tuşların altında açılır: tuşlar parmağın altından kaymaz, sonuç görünür.
  useEffect(() => {
    if (!oyun) return;
    const zaman = setTimeout(() => kaydirma.current?.scrollToEnd({ animated: !azalt }), 60);
    return () => clearTimeout(zaman);
  }, [oyun, azalt]);
  const [bekliyor, setBekliyor] = useState(false);
  const [calisanEylem, setCalisanEylem] = useState<Eylem | null>(null);
  const kilit = useRef(false);
  const tema = useTema();
  const insets = useSafeAreaInsets();
  const { width, fontScale } = useWindowDimensions();
  const robot = durum?.robot;
  const kopru = durum?.kopru;
  const eslesmis = Boolean(baglanti || ornekMod);
  const robotHazir = Boolean(robot?.cevrimici);
  const mesgul = !ornekMod && ['LISTENING', 'THINKING', 'TALKING'].includes(robot?.durum ?? '');
  const olcu = robotHazir ? robot : undefined;
  const sahneDurumu = ornekMod ? robot?.durum : yuz?.durum;
  const yuzOlcek = Math.min(0.72, Math.max(0.5, (width - 124) / 320));
  const rozet = ornekMod ? 'Örnek mod' : robotHazir ? 'Robot bağlı' : eslesmis ? 'Robot çevrimdışı' : 'Henüz eşleşmedi';
  const rozetRenk = robotHazir && !ornekMod ? sahne.bagli : sahne.bekliyor;

  function oyunuGoster(sonuc: OyunSonucu) {
    setHizliMesaj(null);
    setOyun({ ...sonuc, no: ++oyunNo.current, ornek: ornekMod });
  }

  async function eylem(ad: Eylem) {
    if (bekliyor || kilit.current || mesgul || !robotHazir) return;
    kilit.current = true;
    // Basış anında hissedilsin: titreşim + o tuşta dönen gösterge + "gönderildi" yazısı.
    void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => undefined);
    setBekliyor(true);
    setCalisanEylem(ad);
    const oyunTuru = OYUNLAR[ad];
    // Oyun üst üste oynanınca eski sahne yeni sonuca kadar yerinde kalır.
    setHizliMesaj(ornekMod || (oyunTuru && oyun) ? null : 'Gönderildi, Pıtırcık hazırlanıyor…');
    setHizliHata(null);
    if (!oyunTuru) setOyun(null);
    let basarili = false;
    try {
      if (ornekMod) {
        if (oyunTuru) oyunuGoster(ornekOyun(oyunTuru));
        else setHizliMesaj('Örnek modda denendi.');
      } else if (ad === 'nefes') {
        await komutGonder('nefes');
        setHizliMesaj('Nefes egzersizi başlatıldı.');
      } else if (ad === 'selam') {
        await soyleGonder('Merhaba, ben Pıtırcık!');
        setHizliMesaj('Selam komutu iletildi.');
      } else if (api && oyunTuru) {
        const { sonuc } = await api.oyun({
          tur: oyunTuru,
          adet: ad === 'zar' ? 2 : undefined,
          oyuncu: ad === 'tkm' ? 'tas' : undefined,
        });
        const oynanan = oyunAyristir(oyunTuru, sonuc);
        if (oynanan) oyunuGoster(oynanan);
        else setHizliMesaj('Oyun başlatıldı.');
      }
      basarili = true;
    } catch (e) {
      setHizliMesaj(null);
      setOyun(null);
      setHizliHata(hataYazisi(e));
    } finally {
      kilit.current = false;
      setBekliyor(false);
      setCalisanEylem(null);
      void Haptics.notificationAsync(basarili ? Haptics.NotificationFeedbackType.Success
        : Haptics.NotificationFeedbackType.Error).catch(() => undefined);
    }
  }

  return (
    <ScrollView ref={kaydirma} style={{ backgroundColor: tema.zemin }}
      contentContainerStyle={[styles.icerik, { paddingTop: insets.top + 14 }]}>
      <View style={styles.ust}>
        <View style={styles.marka}>
          <PitiSimge />
          <Text accessibilityRole="header" style={[styles.baslik, { color: tema.metin }]}>Pıtırcık</Text>
        </View>
        <Pressable onPress={() => router.push('/baglanti')} accessibilityRole="button" accessibilityLabel="Bağlantı ayarları"
          style={({ pressed }) => [styles.baglantiTusu, { backgroundColor: tema.yuzey, borderColor: tema.kenar,
            opacity: pressed ? 0.7 : 1 }]}>
          <Isaret ad="baglanti" renk={tema.metin} />
        </Pressable>
      </View>

      <Belir basla={acilisHazir} style={styles.sahne}>
        <View style={styles.sahneUst}>
          <View style={styles.durumRozeti}>
            <View style={[styles.nokta, { backgroundColor: rozetRenk }]} />
            <Text style={[styles.rozetMetni, { color: rozetRenk }]}>{rozet}</Text>
          </View>
          {eslesmis ? (
            <Pressable onPress={ornekMod ? ornekDegistir : yenile} accessibilityRole="button"
              accessibilityLabel={ornekMod ? 'Sonraki yüz' : 'Durumu yenile'} hitSlop={5} style={styles.yenile}>
              <Isaret ad={ornekMod ? 'yuz' : 'yenile'} renk={sahne.simge} boyut={19} />
            </Pressable>
          ) : null}
        </View>
        <RobotSahnesi durum={eslesmis ? sahneDurumu : 'IDLE'} cevrimici={!eslesmis || (ornekMod ? robotHazir : Boolean(yuz?.cevrimici))}
          mutluluk={robot?.m} enerji={robot?.e} sevilme={robot?.s} olcek={yuzOlcek} uyan={acilisHazir ? 'basla' : 'bekle'} />
        <YumusakYazi style={styles.yanitDurumu} yazi={!eslesmis ? 'Pıtırcık’la tanış' : robot ? durumYazisi(robot) : 'Bağlantı bekleniyor'} />
        <Text style={styles.sahneAciklama}>
          {!eslesmis ? 'Robotun yanında değilse örnek modu dene.' : ornekMod ? 'Yüzü değiştirmek için simgeye dokun.' :
            !robotHazir ? 'Köprü bağlantısını kontrol et.' : mesgul ? 'Konuşma bitince hızlı eylemler açılacak.' :
              kopru?.openai === false ? 'Yerel kontroller kullanılabilir.' : 'Sohbet ve robot kontrolleri hazır.'}
        </Text>
      </Belir>

      <Belir sira={1} basla={acilisHazir} style={styles.birincil}>
        <Tus ad={robotHazir ? 'Sohbeti aç' : eslesmis ? 'Bağlantıyı kontrol et' : 'Pıtırcık’ı eşleştir'} tema={tema} simge={robotHazir ? 'sohbet' : 'baglanti'}
          onPress={() => router.navigate(robotHazir ? '/sohbet' : '/baglanti')} />
        {!eslesmis || ornekMod ? (
          <Pressable accessibilityRole="button" onPress={() => ornekSec(!ornekMod)} style={styles.metinTusu}>
            <Text style={[styles.baglantiMetni, { color: tema.vurgu }]}>{ornekMod ? 'Örnek moddan çık' : 'Örnek modu dene'}</Text>
          </Pressable>
        ) : null}
      </Belir>

      {hata && !ornekMod ? (
        <View accessibilityLiveRegion="polite" style={[styles.bildirim, { backgroundColor: tema.yuzey2, borderColor: tema.kenar }]}>
          <Text style={[styles.bildirimMetni, { color: tema.hata }]}>{hata}</Text>
        </View>
      ) : null}

      {olcu ? <Belir sira={2} basla={acilisHazir}><Kart tema={tema} style={styles.olcuKarti}>
        <Olcu ad="Mutluluk" deger={olcu.m} cubuk tema={tema} />
        <View style={[styles.ayrac, { backgroundColor: tema.kenar }]} />
        <Olcu ad="Enerji" deger={olcu.e} cubuk tema={tema} />
        <View style={[styles.ayrac, { backgroundColor: tema.kenar }]} />
        <Olcu ad="Sıcaklık" deger={olcu.sicaklik} ek="°" tema={tema} />
      </Kart></Belir> : null}

      <Belir sira={3} basla={acilisHazir}>
        <Text accessibilityRole="header" style={[styles.bolumAdi, { color: tema.metin }]}>Keşfet</Text>
      </Belir>
      <Belir sira={4} basla={acilisHazir} style={styles.yol}>
        {ARACLAR.map((arac, i) => (
          <AracKarti key={arac[0]} arac={arac} nane={i % 2 === 1} genislik={width < 318 || fontScale > 1.25 ? '100%' : '48%'} tema={tema} />
        ))}
      </Belir>

      {eslesmis ? <View style={styles.hizliBolum}>
        <View style={styles.bolumUst}>
          <Text accessibilityRole="header" style={[styles.bolumAdi, { color: tema.metin }]}>Hızlı eylemler</Text>
          <Pressable onPress={() => router.push('/asistan')} accessibilityRole="button" style={styles.asistanTusu}>
            <Text style={[styles.baglantiMetni, { color: tema.vurgu }]}>Asistan</Text>
            <Isaret ad="ok" renk={tema.vurgu} boyut={16} />
          </Pressable>
        </View>
        {hizliHata || hizliMesaj || (bekliyor && !oyun) ? (
          <View accessibilityLiveRegion="polite" style={[styles.bildirim, { backgroundColor: tema.yuzey2, borderColor: tema.kenar }]}>
            <Text style={[styles.bildirimMetni, { color: hizliHata ? tema.hata : tema.metin }]}>
              {hizliHata || hizliMesaj || 'Robotun onayı bekleniyor…'}
            </Text>
          </View>
        ) : null}
        <View style={styles.eylemIzgara}>
          {eylemler.map(([ad, simge, kimlik]) => (
            <EylemTusu key={kimlik} ad={ad} simge={simge} tema={tema} disabled={bekliyor || !robotHazir || mesgul}
              calisiyor={calisanEylem === kimlik} onPress={() => eylem(kimlik)} />
          ))}
        </View>
        {oyun && oyun.ornek === ornekMod ? <OyunSahnesi oyun={oyun} tema={tema} /> : null}
      </View> : null}

      {robotHazir && robot?.sayaclar?.length ? (
        <Kart tema={tema}>
          <View style={styles.bolumUst}>
            <Text style={[styles.bolumAdi, { color: tema.metin }]}>Çalışan sayaçlar</Text>
            <Isaret ad="saat" renk={tema.vurgu} boyut={20} />
          </View>
          {robot.sayaclar.map((sayac, n) => (
            <View style={styles.bolumUst} key={sayac.tur + n}>
              <Text style={[styles.bildirimMetni, { color: tema.ikincilMetin }]}>
                {sayac.tur === 'pomodoro' ? 'Pomodoro ' + sayac.tur_no + '/' + sayac.tur_sayisi : sayac.tur === 'hatirlatma' ? 'Hatırlatma' : 'Zamanlayıcı'}
              </Text>
              <KalanSure kalanSn={sayac.kalan_sn} style={[styles.sayacSure, { color: tema.vurgu }]} />
            </View>
          ))}
        </Kart>
      ) : null}

    </ScrollView>
  );
}

const styles = StyleSheet.create({
  icerik: { paddingHorizontal: 20, paddingBottom: 26, gap: 15, width: '100%', maxWidth: 620, alignSelf: 'center' },
  ust: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', marginBottom: 2 },
  marka: { flexShrink: 1, flexDirection: 'row', alignItems: 'center', gap: 10 },
  baslik: { flexShrink: 1, fontSize: 29, fontWeight: '800', letterSpacing: -1.3 },
  baglantiTusu: { height: 46, width: 46, alignItems: 'center', justifyContent: 'center', borderWidth: 1, borderRadius: 15 },
  sahne: { backgroundColor: sahne.zemin, borderRadius: 28, padding: 16, paddingBottom: 20, overflow: 'hidden' },
  sahneUst: { zIndex: 1, minHeight: 44, flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' },
  durumRozeti: { flexShrink: 1, flexDirection: 'row', alignItems: 'center', gap: 7, backgroundColor: sahne.rozet, borderRadius: 20, paddingHorizontal: 10, paddingVertical: 7 },
  nokta: { width: 7, height: 7, borderRadius: 4 },
  rozetMetni: { fontWeight: '700', fontSize: 12 },
  yenile: { width: 44, height: 44, borderWidth: 1, borderColor: sahne.tusKenar, borderRadius: 12, alignItems: 'center', justifyContent: 'center', backgroundColor: sahne.tus },
  yanitDurumu: { color: sahne.baslik, fontSize: 24, fontWeight: '800', letterSpacing: -0.55, textAlign: 'center', lineHeight: 29 },
  sahneAciklama: { color: sahne.aciklama, fontSize: 13, lineHeight: 19, textAlign: 'center', marginTop: 3, marginBottom: 2 },
  yol: { marginTop: -5, flexDirection: 'row', flexWrap: 'wrap', gap: 8 },
  yolYeri: { flexGrow: 1 },
  yolTusu: { flexGrow: 1, borderWidth: 1, borderRadius: 16, paddingHorizontal: 12, paddingVertical: 12, minHeight: 64, justifyContent: 'center' },
  yolAd: { marginTop: 10, fontSize: 16, fontWeight: '800' },
  yolAlt: { fontSize: 13, marginTop: 2 },
  birincil: { gap: 5 },
  metinTusu: { alignSelf: 'center', alignItems: 'center', justifyContent: 'center', minHeight: 44, paddingHorizontal: 12 },
  baglantiMetni: { fontSize: 14, fontWeight: '700' },
  bildirim: { borderWidth: 1, padding: 11, borderRadius: 13 },
  bildirimMetni: { fontSize: 14, lineHeight: 19 },
  olcuKarti: { flexDirection: 'row', paddingVertical: 13, paddingHorizontal: 5, gap: 0 },
  olcu: { flex: 1, minWidth: 0, alignItems: 'center', gap: 3 },
  olcuSayi: { fontSize: 25, lineHeight: 29, fontWeight: '800', fontVariant: ['tabular-nums'] },
  olcuEtiket: { fontSize: 12, fontWeight: '600', textAlign: 'center' },
  iz: { width: '48%' },
  ayrac: { width: StyleSheet.hairlineWidth, alignSelf: 'stretch', marginVertical: 4 },
  bolumUst: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 10 },
  bolumAdi: { fontWeight: '800', fontSize: 20, letterSpacing: -0.35 },
  sayacSure: { fontVariant: ['tabular-nums'], fontSize: 23, fontWeight: '800' },
  hizliBolum: { gap: 7 },
  asistanTusu: { flexDirection: 'row', alignItems: 'center', gap: 4, minHeight: 44 },
  eylemIzgara: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'space-between', rowGap: 8 },
  eylemYeri: { width: '49%' },
  eylem: { flexGrow: 1, minHeight: 60, borderRadius: 16, borderWidth: 1, padding: 8, flexDirection: 'row', gap: 7, alignItems: 'center' },
  eylemSimge: { width: 34, height: 34, borderRadius: 11, alignItems: 'center', justifyContent: 'center' },
  eylemMetni: { flex: 1, fontSize: 13, fontWeight: '700', lineHeight: 17 },
});
