import { useCallback, useEffect, useRef, useState } from 'react';
import { useReducedMotion } from 'react-native-reanimated';
import { router, useFocusEffect } from 'expo-router';
import { Alert, Pressable, ScrollView, StyleSheet, Text, TextInput, View } from 'react-native';

import { useBaglanti } from '@/src/baglanti/BaglantiContext';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { hataYazisi, type TeslimDurumu } from '@/src/api/istemci';
import { AlarmKarti } from '@/src/components/AlarmKarti';
import KalanSure from '@/src/components/KalanSure';
import OyunSahnesi, { type OynananOyun } from '@/src/components/OyunSahnesi';
import { Isaret, Kart, SayfaBasligi, Tus } from '@/src/components/Ortak';
import { KlavyeKacin } from '@/src/components/KlavyeKacin';
import { sayiKlavyesi } from '@/src/components/KlavyeBitti';
import { useTema } from '@/src/tema/useTema';
import type { Tema } from '@/src/tema/renkler';
import { ornekOyun, oyunAyristir, type OyunSonucu, type OyunTuru, type Secim } from '@/src/veri/oyun';

const TESLIM_METNI: Record<TeslimDurumu, string> = {
  bekliyor: 'Köprü komutu aldı. Robotun onayı bekleniyor.',
  uygulandi: 'Pıtırcık komutu uyguladı.',
  reddedildi: 'Pıtırcık komutu reddetti.',
  zaman_asimi: 'Robotun komut onayı zamanında gelmedi.',
};

const BOLUMLER = [
  ['Plan', 'saat'],
  ['Oyun ve ses', 'oyun'],
  ['Listem', 'liste'],
] as const;

export default function AsistanEkrani() {
  const { api, durum, ornekMod, yapilacaklar, yapilacakYenile, yapilacakEkle, yapilacakSil, komutGonder } = useBaglanti();
  const [tur, setTur] = useState<'zamanlayici' | 'hatirlatma' | 'pomodoro'>('zamanlayici');
  const [bolum, setBolum] = useState<(typeof BOLUMLER)[number][0]>('Plan');
  const [dakika, setDakika] = useState('5');
  const [etiket, setEtiket] = useState('');
  const [calisma, setCalisma] = useState('25');
  const [mola, setMola] = useState('5');
  const [turlar, setTurlar] = useState('4');
  const [yeniMadde, setYeniMadde] = useState('');
  const [hata, setHata] = useState<string | null>(null);
  const [bilgi, setBilgi] = useState<string | null>(null);
  const [calisiyor, setCalisiyor] = useState(false);
  const [teslim, setTeslim] = useState<TeslimDurumu | null>(null);
  const [oynanan, setOynanan] = useState<OynananOyun | null>(null);
  const oyunNo = useRef(0);
  const kaydirma = useRef<React.ComponentRef<typeof ScrollView>>(null);
  const azalt = useReducedMotion();
  useEffect(() => {
    if (!oynanan) return;
    const zaman = setTimeout(() => kaydirma.current?.scrollToEnd({ animated: !azalt }), 60);
    return () => clearTimeout(zaman);
  }, [oynanan, azalt]);
  const insets = useSafeAreaInsets();
  const tema = useTema();
  const robot = durum?.robot;
  const komutKapali = calisiyor || (!ornekMod && (!api || !robot?.cevrimici));

  // Sekme açık kaldığı için her gelişte tazele: robota sesle eklenen maddeler de görünsün.
  useFocusEffect(useCallback(() => {
    const ilk = setTimeout(() => yapilacakYenile().catch((e) => setHata(hataYazisi(e))), 0);
    return () => clearTimeout(ilk);
  }, [yapilacakYenile]));

  async function islem(fn: () => Promise<string | void>, basari: string): Promise<boolean> {
    setCalisiyor(true);
    setHata(null);
    setBilgi(null);
    setTeslim(null);
    try {
      const mesaj = await fn();
      setBilgi(mesaj || basari);
      return true;
    } catch (e) {
      setHata(hataYazisi(e));
      return false;
    } finally {
      setCalisiyor(false);
    }
  }

  async function sayacKur() {
    setBilgi(null);
    setTeslim(null);
    const n = Number(dakika.trim());
    if (tur !== 'pomodoro' && (!Number.isInteger(n) || n < 1 || n > 180)) {
      setHata('Dakika 1–180 arasında bir tam sayı olmalı.');
      return;
    }
    // "2,5" gibi virgüllü yazım da kabul; geçersiz yazı köprüye boş gidip varsayılana dönmesin.
    const [c, m, t] = [calisma, mola, turlar].map((d) => Number(d.trim().replace(',', '.')));
    if (tur === 'pomodoro' && (!(c > 0 && c <= 180) || !(m > 0 && m <= 180) || !Number.isInteger(t) || t < 1 || t > 12)) {
      setHata('Çalışma ve mola 0–180 dakika arası, tur sayısı 1–12 olmalı.');
      return;
    }
    if (ornekMod) {
      setHata(null);
      setBilgi('Örnek modda denendi. Gerçek sayaç kurulmadı.');
      return;
    }
    if (!api) return;
    await islem(async () => { await api.sayac(tur === 'pomodoro'
      ? { tur, calisma_dk: c, mola_dk: m, tur_sayisi: t }
      : { tur, dakika: n, etiket, mesaj: etiket }, setTeslim); }, 'Sayaç komutu gönderildi.');
  }

  const oyunuGoster = (sonuc: OyunSonucu) => setOynanan({ ...sonuc, no: ++oyunNo.current, ornek: ornekMod });

  async function oyun(turAdi: OyunTuru, oyuncu?: Secim) {
    if (ornekMod) {
      oyunuGoster(ornekOyun(turAdi, oyuncu));
      return;
    }
    if (!api) return;
    const oldu = await islem(async () => {
      const { sonuc } = await api.oyun({ tur: turAdi, adet: turAdi === 'zar' ? 2 : undefined, oyuncu }, setTeslim);
      const cozulen = oyunAyristir(turAdi, sonuc);
      if (cozulen) oyunuGoster(cozulen);
    }, 'Pıtırcık da oynuyor.');
    if (!oldu) setOynanan(null);
  }

  return (
    <KlavyeKacin>
      <ScrollView ref={kaydirma} style={[styles.ekran, { backgroundColor: tema.zemin }]} contentContainerStyle={[styles.icerik, { paddingTop: insets.top + 16, paddingBottom: insets.bottom + 30 }]} keyboardShouldPersistTaps="handled">
        <SayfaBasligi ad="Asistan" tema={tema} aciklama={ornekMod ? 'Örnek mod · Komutlar robota gönderilmez.' : undefined} />
        <View style={[styles.bolumler, { backgroundColor: tema.yuzey2, borderColor: tema.kenar }]}>
          {BOLUMLER.map(([ad, simge]) => {
            const secili = bolum === ad;
            const renk = secili ? tema.metin : tema.ikincilMetin;
            return (
              <Pressable key={ad} accessibilityRole="tab" accessibilityState={{ selected: secili }}
                onPress={() => { setBolum(ad); setBilgi(null); setHata(null); setTeslim(null); setOynanan(null); }}
                style={[styles.bolumTusu, { backgroundColor: secili ? tema.yuzey : 'transparent', borderColor: secili ? tema.kenar : 'transparent' }]}>
                <Isaret ad={simge} renk={secili ? tema.vurgu : renk} boyut={17} />
                <Text style={[styles.bolumYazi, { color: renk }]}>{ad}</Text>
              </Pressable>
            );
          })}
        </View>
        {!ornekMod && (!api || (!robot?.cevrimici && bolum !== 'Listem')) ?
          <Tus tema={tema} simge="baglanti" ad={api ? 'Bağlantıyı kontrol et' : 'Pıtırcık’ı eşleştir'}
            onPress={() => router.navigate('/baglanti')} /> : null}
        {hata ? <Text style={[styles.hata, { color: tema.hata }]}>{hata}</Text> : null}
        {teslim && !(teslim === 'uygulandi' && bilgi) ? <Text accessibilityLiveRegion="polite"
          style={[styles.bilgi, { color: teslim === 'uygulandi' ? tema.basari : tema.ikincilMetin }]}>
          {TESLIM_METNI[teslim]}
        </Text> : bilgi ? <Text style={[styles.bilgi, { color: tema.basari }]}>{bilgi}</Text> : null}

        {bolum === 'Plan' ? <>
        {robot?.sayaclar?.length ? (
          <Kart tema={tema}>
            <Text style={[styles.kartBaslik, { color: tema.metin }]}>Açık sayaçlar</Text>
            {robot.sayaclar.map((s, n) => (
              <View style={styles.sayacSatir} key={`${s.tur}-${n}`}>
                <Text style={[styles.metin, { color: tema.ikincilMetin }]}>
                  {s.tur === 'pomodoro' ? `Pomodoro ${s.tur_no}/${s.tur_sayisi} · ${s.evre === 'mola' ? 'Mola' : 'Çalışma'}` : s.tur === 'hatirlatma' ? 'Hatırlatma' : 'Zamanlayıcı'}
                </Text>
                <KalanSure kalanSn={s.kalan_sn} style={[styles.sayacSure, { color: tema.vurgu }]} />
              </View>
            ))}
            <Tus ad="Tüm sayaçları iptal et" tema={tema} ikincil disabled={komutKapali} onPress={() => {
              if (!ornekMod) islem(() => komutGonder('sayac_iptal', { deger: 'hepsi' }), 'Sayaçlar iptal edildi.');
            }} />
          </Kart>
        ) : null}

        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Yeni sayaç</Text>
          <View style={styles.secimler}>
            {(['zamanlayici', 'hatirlatma', 'pomodoro'] as const).map((ad) => (
              <Pressable key={ad} onPress={() => setTur(ad)} style={[styles.secim, { backgroundColor: tur === ad ? tema.vurguYumusak : 'transparent', borderColor: tur === ad ? tema.vurgu : tema.kenar }]} accessibilityRole="button" accessibilityState={{ selected: tur === ad }}>
                <Text style={{ color: tur === ad ? tema.vurgu : tema.ikincilMetin, fontWeight: '600' }}>{ad === 'zamanlayici' ? 'Zamanlayıcı' : ad === 'hatirlatma' ? 'Hatırlatma' : 'Pomodoro'}</Text>
              </Pressable>
            ))}
          </View>
          {tur === 'pomodoro' ? (
            <View style={styles.ikiGirdi}>
              <Girdi ad="Çalışma (dk)" deger={calisma} onChange={setCalisma} tema={tema} />
              <Girdi ad="Mola (dk)" deger={mola} onChange={setMola} tema={tema} />
              <Girdi ad="Tur" deger={turlar} onChange={setTurlar} tema={tema} />
            </View>
          ) : (
            <>
              <Girdi ad="Dakika" deger={dakika} onChange={setDakika} tema={tema} />
              <Girdi ad={tur === 'hatirlatma' ? 'Mesaj' : 'Etiket (isteğe bağlı)'} deger={etiket} onChange={setEtiket} tema={tema} metin />
            </>
          )}
          <Tus ad={calisiyor ? 'Gönderiliyor…' : 'Sayacı kur'} tema={tema} onPress={sayacKur} disabled={komutKapali} />
        </Kart>

        {api && !ornekMod && robot?.kalici_alarm ? <AlarmKarti key={api.adres} api={api} tema={tema} /> : null}
        </> : null}

        {bolum === 'Oyun ve ses' ? <>
        {api && !ornekMod && robot?.uzak_melodi ? (
          <Kart tema={tema}>
            <Text style={[styles.kartBaslik, { color: tema.metin }]}>Melodiler</Text>
            {([
              ['Neşeli ezgi', 'neseli'], ['Doğum günü', 'dogum_gunu'],
              ['Küçük yıldız', 'kucuk_yildiz'], ['Ninni', 'ninni'],
            ] as const).map(([ad, melodi]) => (
              <Tus key={melodi} ad={ad} tema={tema} ikincil disabled={calisiyor || !robot.cevrimici}
                onPress={() => islem(async () => { await api.melodi(melodi, setTeslim); }, 'Melodi gönderildi.')} />
            ))}
          </Kart>
        ) : null}

        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Küçük oyunlar</Text>
          <View style={styles.ikiTus}>
            <View style={styles.esnek}><Tus ad="2 zar" simge="zar" tema={tema} ikincil disabled={komutKapali} onPress={() => oyun('zar')} /></View>
            <View style={styles.esnek}><Tus ad="Yazı-tura" simge="para" tema={tema} ikincil disabled={komutKapali} onPress={() => oyun('yazitura')} /></View>
          </View>
          <Text style={[styles.metin, { color: tema.ikincilMetin }]}>Taş · Kâğıt · Makas</Text>
          <View style={styles.ikiTus}>
            {([['Taş', 'tas'], ['Kâğıt', 'kagit'], ['Makas', 'makas']] as const).map(([ad, kimlik]) => (
              <View key={kimlik} style={styles.esnek}>
                <Tus ad={ad} tema={tema} ikincil disabled={komutKapali} onPress={() => oyun('tkm', kimlik)} />
              </View>
            ))}
          </View>
          {oynanan && oynanan.ornek === ornekMod ? <OyunSahnesi oyun={oynanan} tema={tema} /> : null}
        </Kart>
        </> : null}

        {bolum === 'Listem' ? (
        <Kart tema={tema}>
          <Text style={[styles.kartBaslik, { color: tema.metin }]}>Yapılacaklar</Text>
          <View style={styles.ekleme}>
            <TextInput
              editable={!calisiyor && (ornekMod || !!api)}
              value={yeniMadde}
              onChangeText={setYeniMadde}
              onSubmitEditing={() => {
                const metin = yeniMadde.trim();
                if (metin && !calisiyor && (ornekMod || api)) islem(() => yapilacakEkle(metin), 'Madde eklendi.').then((tamam) => { if (tamam) setYeniMadde(''); });
              }}
              placeholder="Yeni bir iş ekle…"
              placeholderTextColor={tema.ikincilMetin}
              maxLength={200}
              style={[styles.girdi, styles.esnek, { color: tema.metin, borderColor: tema.kenar, backgroundColor: tema.zemin }]}
              accessibilityLabel="Yeni yapılacak"
            />
            <Tus ad="Ekle" tema={tema} onPress={() => {
              const metin = yeniMadde.trim();
              if (metin) islem(() => yapilacakEkle(metin), 'Madde eklendi.').then((tamam) => { if (tamam) setYeniMadde(''); });
            }} disabled={!yeniMadde.trim() || calisiyor || (!ornekMod && !api)} />
          </View>
          {yapilacaklar.length === 0 ? <Text style={[styles.metin, { color: tema.ikincilMetin }]}>Henüz yapılacak eklenmedi.</Text> : null}
          {yapilacaklar.map((madde) => (
            <View style={styles.madde} key={madde.no}>
              <Text style={[styles.maddeMetin, { color: tema.metin }]}>{madde.metin}</Text>
              <Pressable onPress={() => {
                if (ornekMod) yapilacakSil(madde.no);
                else Alert.alert('Madde tamamlandı mı?', madde.metin, [
                  { text: 'Vazgeç', style: 'cancel' },
                  { text: 'Tamamla', onPress: () => islem(() => yapilacakSil(madde.no, madde.id), 'Madde tamamlandı.') },
                ]);
              }} accessibilityRole="button" accessibilityLabel={`${madde.metin} tamamlandı`}>
                <Text style={[styles.tamam, { color: tema.basari }]}>Tamamla</Text>
              </Pressable>
            </View>
          ))}
        </Kart>
        ) : null}
      </ScrollView>
    </KlavyeKacin>
  );
}

function Girdi({ ad, deger, onChange, tema, metin = false }: {
  ad: string; deger: string; onChange: (metin: string) => void;
  tema: Tema; metin?: boolean;
}) {
  return (
    <View style={styles.girdiKart}>
      <Text style={[styles.etiket, { color: tema.ikincilMetin }]}>{ad}</Text>
      <TextInput
        value={deger}
        onChangeText={onChange}
        keyboardType={metin ? 'default' : 'number-pad'}
        {...(metin ? {} : sayiKlavyesi)}
        maxLength={metin ? 170 : 3}
        style={[styles.girdi, { color: tema.metin, borderColor: tema.kenar, backgroundColor: tema.zemin }]}
        accessibilityLabel={ad}
      />
    </View>
  );
}

const styles = StyleSheet.create({
  ekran: { flex: 1 },
  icerik: { padding: 20, paddingTop: 56, paddingBottom: 40, gap: 16, maxWidth: 620, width: '100%', alignSelf: 'center' },
  bolumler: { borderWidth: 1, padding: 4, borderRadius: 18, flexDirection: 'row', gap: 3 },
  bolumTusu: { flex: 1, minHeight: 44, borderWidth: 1, borderRadius: 14, gap: 5, paddingVertical: 7, paddingHorizontal: 2, flexDirection: 'column', alignItems: 'center', justifyContent: 'center' },
  bolumYazi: { fontSize: 12, fontWeight: '700', flexShrink: 1, textAlign: 'center' },
  hata: { fontSize: 14, lineHeight: 20 },
  bilgi: { fontSize: 14, lineHeight: 20 },
  kartBaslik: { fontSize: 19, fontWeight: '700' },
  metin: { fontSize: 15, lineHeight: 22 },
  sayacSatir: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12 },
  sayacSure: { fontSize: 25, fontWeight: '700', fontVariant: ['tabular-nums'] },
  secimler: { flexDirection: 'row', flexWrap: 'wrap', gap: 7 },
  secim: { flexGrow: 1, minHeight: 44, justifyContent: 'center', alignItems: 'center', borderWidth: 1, borderRadius: 12, paddingHorizontal: 10, paddingVertical: 9 },
  ikiGirdi: { gap: 10 },
  girdiKart: { gap: 6 },
  etiket: { fontSize: 13, fontWeight: '600' },
  girdi: { minWidth: 0, minHeight: 46, borderWidth: 1, borderRadius: 12, paddingHorizontal: 12, fontSize: 16 },
  ikiTus: { flexDirection: 'row', gap: 10 },
  esnek: { flex: 1 },
  ekleme: { flexDirection: 'row', alignItems: 'center', gap: 8 },
  madde: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', gap: 12, paddingVertical: 8, borderBottomWidth: StyleSheet.hairlineWidth, borderBottomColor: '#363640' },
  maddeMetin: { flex: 1, fontSize: 16, lineHeight: 22 },
  tamam: { fontSize: 14, fontWeight: '700', paddingVertical: 8 },
});
