import { useEffect, useMemo, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import Slider from '@react-native-community/slider';
import { router } from 'expo-router';
import { useSafeAreaInsets } from 'react-native-safe-area-context';

import { useBaglanti, useOlcum } from '@/src/baglanti/BaglantiContext';
import { RuhGecmisi, UyelikGrafigi } from '@/src/bulanik/grafik';
import { CIKTILAR, GIRDILER, KURALLAR, bulanikHesap, kuralAcik, sinir } from '@/src/bulanik/motor';
import { Kart, Tus } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';
import type { Robot } from '@/src/types/robot';

const girisler = ['s', 'h', 'i'] as const;
const cikislar = ['m', 'e'] as const;
const baslangic = { s: 4, h: 0.2, i: 20 };
const birim = { s: '', h: ' g', i: ' sn' };
const degerYaz = (k: keyof typeof baslangic, v: number) => v.toFixed(k === 'h' ? 2 : 0) + birim[k];

type Kare = { robot: Robot; zaman: number };

export default function BeyinEkrani() {
  const { ornekMod, ornekDegistir, komutGonder, istatistik, istatistikYenile, hata } = useBaglanti();
  const olcum = useOlcum();
  const tema = useTema();
  const insets = useSafeAreaInsets();
  const [donuk, setDonuk] = useState<Kare | null>(null);
  const [sim, setSim] = useState(false);
  const [girdi, setGirdi] = useState(baslangic);
  const [tumu, setTumu] = useState(false);
  const [gonderiliyor, setGonderiliyor] = useState(false);
  const [not, setNot] = useState<string | null>(null);
  const kopru = olcum.kopruBagli;
  useEffect(() => {
    if (!kopru || sim || donuk) return;
    const yenile = () => { void istatistikYenile().catch(() => undefined); };
    yenile();
    const aralik = setInterval(yenile, 60000);
    return () => clearInterval(aralik);
  }, [kopru, sim, donuk, istatistikYenile]);

  // Girdiler, çıktılar ve maske tek bir robot paketinden gelir.
  const robot = donuk?.robot ?? olcum.robot;
  const { s, h, i } = sim ? girdi : robot ?? {};
  const hesap = useMemo(() => s == null || h == null || i == null ? null : bulanikHesap(s, h, i), [s, h, i]);
  const maske = sim ? hesap?.maske : robot?.kurallar;
  const etkin = maske ?? hesap?.maske;
  const uyumsuz = !sim && maske != null && hesap != null && maske !== hesap.maske;
  const kurallar = KURALLAR.filter((k) => kuralAcik(etkin, k.no));
  const hazir = olcum.canli || ornekMod;
  const kisa = { color: tema.ikincilMetin, fontSize: 13, lineHeight: 18 };
  const baslik = [st.baslik, { color: tema.metin }];
  const saat = donuk?.zaman ?? olcum.olcumMs;
  const kaynak = donuk ? 'Donduruldu' : ornekMod ? 'Örnek ölçüm' : olcum.canli ? 'Canlı ölçüm' : robot ? 'Son ölçüm' : 'Ölçüm bekleniyor';
  const zaman = saat != null ? ' · ' + new Date(saat).toLocaleTimeString('tr-TR') : '';

  async function karttaHesapla() {
    if (!olcum.canli || gonderiliyor || ornekMod) return;
    setGonderiliyor(true);
    setNot(null);
    try {
      await komutGonder('bulanik', girdi);
      setNot('Komut onaylandı. Sonucu seri monitörde görebilirsin.');
    } catch {
      setNot('Komut onaylanmadı. Robot bağlantısını kontrol et.');
    } finally {
      setGonderiliyor(false);
    }
  }

  return (
    <ScrollView style={{ backgroundColor: tema.zemin }} contentContainerStyle={[st.icerik, { paddingTop: insets.top + 6, paddingBottom: insets.bottom + 32 }]}>
      <View style={st.satir}>
        <Pressable accessibilityRole="button" onPress={() => router.back()} style={st.tus}><Text style={[st.link, { color: tema.vurgu }]}>Geri</Text></Pressable>
        <Text style={kisa}>Mamdani · 12 kural · Alan merkezi</Text>
      </View>
      <Text accessibilityRole="header" style={[st.buyuk, { color: tema.metin }]}>Beyin</Text>
      <View style={[st.secim, { backgroundColor: tema.yuzey2 }]}>
        {[ornekMod ? 'Örnek' : 'Robot', 'Simülasyon'].map((ad, n) => (
          <Pressable key={ad} accessibilityRole="tab" accessibilityState={{ selected: sim === Boolean(n) }}
            onPress={() => setSim(Boolean(n))} style={[st.sekme, sim === Boolean(n) && { backgroundColor: tema.yuzey }]}>
            <Text style={{ color: sim === Boolean(n) ? tema.vurgu : tema.ikincilMetin, fontWeight: '800' }}>{ad}</Text>
          </Pressable>
        ))}
      </View>
      <View style={st.satir}>
        {cikislar.map((k) => {
          const v = sim ? hesap?.[k] : robot?.[k];
          const renk = k === 'm' ? tema.vurgu : tema.basari;
          return <View key={k} style={[st.sonuc, { backgroundColor: k === 'm' ? tema.vurguYumusak : tema.basariYumusak }]}>
            <Text style={{ color: renk, fontWeight: '700' }}>{CIKTILAR[k].ad}</Text>
            <Text style={[st.buyuk, { color: renk }]}>{v == null ? '—' : v.toFixed(sim ? 1 : 0)}</Text>
            <View style={[st.olcek, { backgroundColor: tema.yuzey }]}>
              <View style={[st.olcek, { width: `${sinir(v ?? 0, 0, 100)}%`, backgroundColor: renk }]} />
            </View>
          </View>;
        })}
      </View>
      {!sim && !hazir && <Text style={{ color: tema.uyari }}>{hata ?? 'Canlı ölçüm için Pıtırcık’a bağlan.'}</Text>}
      <Kart tema={tema} style={{ gap: 8 }}>
        <View style={st.satir}>
          <Text style={{ ...kisa, flexShrink: 1 }}>{sim ? 'Telefonda hesaplanır' : kaynak + zaman}</Text>
          {sim ? (
            <Pressable accessibilityRole="button" style={st.tus} disabled={gonderiliyor} onPress={() => { setGirdi(baslangic); setNot(null); }}>
              <Text style={[st.link, { color: tema.vurgu }]}>Sıfırla</Text>
            </Pressable>
          ) : donuk || (hazir && robot && hesap) ? (
            <Pressable accessibilityRole="button" style={st.tus} onPress={() => {
              if (donuk) setDonuk(null);
              else if (robot) setDonuk({ robot, zaman: olcum.olcumMs ?? Date.now() });
            }}>
              <Text style={[st.link, { color: tema.vurgu }]}>{donuk ? (ornekMod ? 'Örneğe dön' : 'Canlıya dön') : 'Ölçümü dondur'}</Text>
            </Pressable>
          ) : null}
        </View>
        {hesap ? girisler.map((k) => {
          const alan = GIRDILER[k];
          const v = sim ? girdi[k] : robot![k]!;
          return <View key={k} style={{ gap: 4 }}>
            <View style={st.satir}>
              <Text style={{ color: tema.metin, fontWeight: '600' }}>{alan.ad}</Text>
              <Text style={{ color: tema.vurgu, fontWeight: '800', fontVariant: ['tabular-nums'] }}>{degerYaz(k, v)}</Text>
            </View>
            {sim ? <Slider accessibilityLabel={alan.ad} value={v} minimumValue={0} maximumValue={alan.ust} step={k === 'h' ? 0.05 : 1}
              style={{ height: 34 }} disabled={gonderiliyor} minimumTrackTintColor={tema.vurgu} maximumTrackTintColor={tema.kenar} thumbTintColor={tema.vurgu}
              onValueChange={(yeni) => { setNot(null); setGirdi((eski) => ({ ...eski, [k]: Number(yeni.toFixed(2)) })); }} />
              : <View style={[st.olcek, { backgroundColor: tema.yuzey2, marginBottom: 5 }]}>
                  <View style={[st.olcek, { width: `${sinir(v / alan.ust, 0, 1) * 100}%`, backgroundColor: tema.vurgu }]} />
                </View>}
          </View>;
        }) : <Tus tema={tema} ad="Simülasyonu aç" onPress={() => setSim(true)} />}
        {ornekMod && !sim && !donuk && <Tus ad="Sonraki örnek" tema={tema} ikincil onPress={ornekDegistir} />}
      </Kart>
      {hesap && <>
        <Kart tema={tema}>
          <View style={st.satir}>
            <Text style={baslik}>Etkin kurallar</Text>
            <Text style={kisa}>{kurallar.length} / 12 · Maske {etkin}</Text>
          </View>
          {uyumsuz && <Text style={kisa}>Robotun etkin kuralları gösteriliyor. İletilen girdilerle telefonun hesapladığı maske {hesap.maske}.</Text>}
          {maske == null && <Text style={kisa}>Robot maske göndermedi. Kurallar telefonda hesaplandı.</Text>}
          {(tumu ? KURALLAR : kurallar).map((k) => {
            const acik = kuralAcik(etkin, k.no);
            const renk = acik ? (k.cikti === 'm' ? tema.vurgu : tema.basari) : tema.ikincilMetin;
            return <View key={k.no} style={st.satir}>
              <Text style={[st.kural, { color: renk, backgroundColor: !acik ? tema.yuzey2 : k.cikti === 'm' ? tema.vurguYumusak : tema.basariYumusak }]}>R{k.no}</Text>
              <View style={{ flex: 1, gap: 3 }}>
                <Text style={{ lineHeight: 19, color: acik ? tema.metin : tema.ikincilMetin }}>{k.metin}</Text>
                <Text style={{ ...kisa, color: renk }}>{CIKTILAR[k.cikti].ad} · {k.kumesi} · {uyumsuz ? (acik ? 'etkin' : 'pasif') : 'güç ' + hesap.guc[k.no - 1].toFixed(2)}</Text>
              </View>
            </View>;
          })}
          <Pressable accessibilityRole="button" accessibilityState={{ expanded: tumu }} onPress={() => setTumu(!tumu)} style={st.tus}>
            <Text style={[st.link, { color: tema.vurgu }]}>{tumu ? 'Yalnızca etkinler' : '12 kuralı göster'}</Text>
          </Pressable>
        </Kart>
        <Kart tema={tema} style={{ gap: 18 }}>
          <Text style={baslik}>Üyelik eğrileri</Text>
          {[...girisler, ...cikislar].map((k) => {
            const cikti = k === 'm' || k === 'e';
            const alan = cikti ? CIKTILAR[k] : GIRDILER[k];
            const v = !sim ? robot?.[k] : cikti ? hesap[k] : girdi[k];
            if (v == null) return null;
            return <View key={k} style={{ gap: 8 }}>
              <View style={st.satir}>
                <Text style={{ color: tema.metin, fontWeight: '700' }}>{alan.ad}</Text>
                <Text style={{ color: tema.metin, fontWeight: '700' }}>{cikti ? v.toFixed(sim ? 1 : 0) : degerYaz(k, v)}</Text>
              </View>
              <UyelikGrafigi tema={tema} kumeler={alan.kumeler} ust={cikti ? 100 : GIRDILER[k].ust} deger={v} />
            </View>;
          })}
        </Kart>
      </>}
      {sim && !ornekMod && <Kart tema={tema}>
        <Text style={kisa}>Deneme sonucu robotun seri monitörüne yazılır. Sensörler ve MOD ekranı değişmez.</Text>
        <Tus ad={gonderiliyor ? 'Gönderiliyor…' : 'Robotta hesaplat'} tema={tema} ikincil disabled={!olcum.canli || gonderiliyor} onPress={() => void karttaHesapla()} />
        {not || !olcum.canli ? <Text accessibilityLiveRegion="polite" style={kisa}>{not ?? 'Robot bağlantısı gerekli.'}</Text> : null}
      </Kart>}
      {!sim && !donuk && Boolean(istatistik?.ruh_gecmisi.length) && <Kart tema={tema}>
        <Text style={baslik}>Son ölçümler</Text>
        <RuhGecmisi noktalar={istatistik!.ruh_gecmisi} tema={tema} />
      </Kart>}
    </ScrollView>
  );
}

const st = StyleSheet.create({
  icerik: { paddingHorizontal: 18, gap: 12, width: '100%', maxWidth: 660, alignSelf: 'center' },
  satir: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', gap: 10 },
  buyuk: { fontSize: 34, fontWeight: '800', letterSpacing: -1.2 },
  baslik: { fontSize: 17, fontWeight: '800', flexShrink: 1 },
  link: { fontSize: 14, fontWeight: '700' },
  tus: { minHeight: 44, justifyContent: 'center', alignItems: 'center' },
  secim: { flexDirection: 'row', borderRadius: 17, padding: 4 },
  sekme: { flex: 1, minHeight: 44, alignItems: 'center', justifyContent: 'center', borderRadius: 14 },
  sonuc: { flex: 1, gap: 6, borderRadius: 22, padding: 16 },
  olcek: { height: 5, borderRadius: 4 },
  kural: { minWidth: 42, textAlign: 'center', paddingVertical: 9, borderRadius: 12, fontWeight: '800' },
});
