import { useEffect, useMemo, useRef, useState } from 'react';
import { Platform, ScrollView, Share, Text, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import Slider from '@react-native-community/slider';
import { useBaglanti, useOlcum } from '@/src/baglanti/BaglantiContext';
import { acikla, csv, deneySatiri, sicrama, type Cikti, type Girdi } from '@/src/bulanik/deney';
import Yuzey from '@/src/bulanik/Yuzey';
import { RuhGecmisi } from '@/src/bulanik/grafik';
import { GeriTusu, Kart, SayfaBasligi, Tus } from '@/src/components/Ortak';
import { useTema } from '@/src/tema/useTema';

export default function Deney() {
  const t = useTema();
  const inset = useSafeAreaInsets();
  const { istatistik, istatistikYenile, ornekMod } = useBaglanti();
  const { robot, canli } = useOlcum();
  const [g, ayarla] = useState<Girdi>({ s: 4, h: .2, i: 20 });
  const [c, sec] = useState<Cikti>('m');
  const [ters, cevir] = useState(false);
  const [veri, kaydet] = useState<number[][]>([]);
  const [sifirla, onayla] = useState(false);
  const [kayitta, baslat] = useState(false);
  const kayit = useRef<number[][]>([]);
  const [canliVeri, ekle] = useState<number[][]>([]);
  const [hata, bildir] = useState('');
  const sonuc = useMemo(() => acikla(g, c), [g, c]);
  const sutun = c === 'm' ? 4 : 6;
  const baslik = { color: t.metin, fontWeight: '700' as const, fontSize: 18 };
  const not = { color: t.ikincilMetin, lineHeight: 21 };
  const mevcut = robot?.s != null && robot.h != null && robot.i != null && (canli || ornekMod);
  useEffect(() => {
    if (!kayitta || !canli || ornekMod || robot?.nabiz_sira == null || robot.s == null || robot.h == null ||
        robot.i == null || robot.m == null || robot.e == null) return;
    const satir = [robot.nabiz_sira, Date.now(), robot.s, robot.h, robot.i, robot.m, robot.e, robot.kurallar ?? -1];
    const satirlar = kayit.current;
    if (satirlar.length < 300 && satirlar[satirlar.length - 1]?.[0] !== satir[0]) satirlar.push(satir);
  }, [kayitta, canli, ornekMod, robot]);
  useEffect(() => {
    if (!kayitta) return;
    const id = setInterval(() => {
      const satirlar = kayit.current;
      ekle(eski => eski.length === satirlar.length ? eski : satirlar.slice());
      if (satirlar.length >= 300) baslat(false);
    }, 500);
    return () => clearInterval(id);
  }, [kayitta]);
  const saatler = useMemo(() => {
    const gruplar = Array.from({ length: 24 }, () => ({ m: 0, e: 0, n: 0 }));
    for (const p of istatistik?.ruh_gecmisi ?? []) {
      const a = gruplar[23 - Math.floor(p.sn / 3600)];
      if (a) { a.m += p.m; a.e += p.e; a.n++; }
    }
    return gruplar.flatMap((a, i) => a.n ? [{ sn: (23 - i) * 3600, m: Math.round(a.m / a.n),
      e: Math.round(a.e / a.n), durum: 'IDLE' as const }] : []);
  }, [istatistik]);
  useEffect(() => {
    void istatistikYenile().catch(() => bildir('Geçmiş alınamadı.'));
  }, [istatistikYenile]);
  useEffect(() => {
    const satirlar: number[][] = [];
    const id = setInterval(() => {
      for (let j = 0; j < 5; j++) satirlar.push(deneySatiri(satirlar.length));
      if (satirlar.length === 300) { clearInterval(id); kaydet(satirlar); }
    }, 16);
    return () => clearInterval(id);
  }, []);

  async function aktar(metin: string, ad: string) {
    try {
      if (Platform.OS === 'web') {
        const link = document.createElement('a');
        link.href = 'data:text/csv;charset=utf-8,' + encodeURIComponent(metin);
        link.download = ad + '.csv';
        link.click();
      } else await Share.share({ message: metin, title: ad + '.csv' });
    } catch { bildir('Paylaşım açılamadı.'); }
  }

  return <ScrollView style={{ backgroundColor: t.zemin }} contentContainerStyle={{ width: '100%', maxWidth: 660, alignSelf: 'center', padding: 18, gap: 16,
    paddingTop: inset.top + 10, paddingBottom: inset.bottom + 32 }}>
    <GeriTusu tema={t} />
    <SayfaBasligi tema={t} ad="Deney masası" aciklama="Aynı girdiler, iki karar yöntemi. Ayarlar yalnızca telefonda değişir." />
    <Kart tema={t} style={{ gap: 12 }}>
      <Text style={baslik}>{c === 'm' ? 'Mutluluk' : 'Enerji'} nasıl hesaplandı?</Text>
      <View style={{ flexDirection: 'row', gap: 8 }}>
        {(['Bulanık', 'Klasik'] as const).map((ad, n) => <View key={ad} style={{ flex: 1, borderRadius: 16,
          backgroundColor: n ? t.yuzey2 : t.basariYumusak, padding: 14 }}>
          <Text style={not}>{ad}</Text>
          <Text style={{ fontSize: 32, fontWeight: '800', color: n ? t.metin : t.basari }}>
            {(n ? sonuc.klasik : sonuc.bulanik).toFixed(1)}</Text>
        </View>)}
      </View>
      <Tus tema={t} ikincil ad={c === 'm' ? 'Enerjiyi incele' : 'Mutluluğu incele'} onPress={() => sec(c === 'm' ? 'e' : 'm')} />
      <Tus tema={t} disabled={!mevcut} ad={ornekMod ? 'Örnek ölçümü al' : 'Son robot ölçümünü al'}
        onPress={() => { if (robot && mevcut) ayarla({ s: robot.s!, h: robot.h!, i: robot.i! }); }} />
      {(['s','h','i'] as const).map((k, i) => <View key={k}>
        <Text style={{ color: t.metin }}>{['Sevilme','Sallanma','İlgisizlik'][i]} · {g[k].toFixed(k === 'h' ? 2 : 0)}{['',' g',' sn'][i]}</Text>
        <Slider maximumValue={[10,2,120][i]} step={k === 'h' ? .05 : 1} value={g[k]}
          accessibilityLabel={['Sevilme','Sallanma','İlgisizlik'][i]} minimumTrackTintColor={t.vurgu} thumbTintColor={t.vurgu}
          onValueChange={v => ayarla(eski => ({ ...eski, [k]: +v.toFixed(2) }))} />
      </View>)}
      {sonuc.kurallar.map(k => <Text key={k.no} style={not}>
        <Text style={{ color: t.basari, fontWeight: '800' }}>R{k.no} · %{Math.round(k.guc*100)}   </Text>{k.metin}</Text>)}
      <Text style={not}>Yüzdeler kuralın etkinlik derecesi. Birleşen çıkış alanının merkezi sonucu verir.</Text>
      <Text style={not}>{c === 'm' ? 'Klasik modelde sert hareket veya düşük sevgiyle uzun ilgisizlik 15, yüksek sevgi veya yeni ilgiyle orta sevgi 85, diğer durumlar 50 verir.' :
        'Klasik modelde sert hareket 15, yüksek sevgi, yeni ilgi veya hafif hareket 85, diğer durumlarda uzun ilgisizlik 15, kalanı 50 verir.'}</Text>
    </Kart>
    <Kart tema={t} style={{ gap: 10 }}>
      <Text style={baslik}>3B kontrol yüzeyi</Text>
      <Text style={not}>Sallanma {g.h.toFixed(2)} g sabit. Yükseklik {c === 'm' ? 'mutluluk' : 'enerji'} puanı. Kırmızı 35 altı, yeşil 65 ve üzeri.</Text>
      <Yuzey key={c+g.h} h={g.h} c={c} ters={ters} />
      <Tus ad="Sevilme eksenini ters çevir" tema={t} ikincil onPress={() => cevir(!ters)} />
    </Kart>
    <Kart tema={t} style={{ gap: 12 }}>
      <Text style={baslik}>300 sentetik ölçüm</Text>
      <Text style={not}>Her giriş için 100 adım. Diğer iki giriş sabit. Aynı seri içindeki en büyük ardışık {c === 'm' ? 'mutluluk' : 'enerji'} değişimi</Text>
      <Text style={baslik}>{veri.length ? 'Klasik ' + sicrama(veri,sutun).toFixed(2) + '  ·  Bulanık ' + sicrama(veri,sutun+1).toFixed(2) : 'Hesaplanıyor…'}</Text>
      <Tus tema={t} disabled={!veri.length} ad="Deney CSV’sini paylaş" onPress={() => void aktar(csv(veri),'deney')} />
    </Kart>
    {!ornekMod ? <Kart tema={t} style={{ gap: 12 }}>
      <Text style={baslik}>Robot deneyi · {canliVeri.length}/300</Text>
      <Text style={not}>Her yeni nabızdan bir ölçüm. Paylaşmak için kaydı durdur. Ekrandan çıkınca ölçümler silinir. Saat, telefonun alım zamanıdır.</Text>
      {kayitta && !mevcut ? <Text style={{ color: t.uyari }}>Ölçüm bekleniyor. Bağlantı dönünce kayıt devam edecek.</Text> : null}
      {sifirla ? <Text style={not}>Yeni kayıt mevcut ölçümleri siler. Önce CSV olarak paylaşabilirsin.</Text> : null}
      <Tus tema={t} ad={kayitta ? 'Kaydı durdur' : sifirla ? 'Ölçümleri sil ve başlat' : 'Yeni kayıt başlat'}
        disabled={!kayitta && (!mevcut || robot?.nabiz_sira == null)}
        onPress={() => {
          if (kayitta && canliVeri.length < 300) { ekle(kayit.current.slice()); baslat(false); }
          else if (canliVeri.length && !sifirla) onayla(true);
          else { onayla(false); kayit.current = []; ekle([]); baslat(true); }
        }} />
      {sifirla ? <Tus tema={t} ikincil ad="Ölçümleri koru" onPress={() => onayla(false)} /> : null}
      <Tus tema={t} ikincil ad="Sensör CSV’sini paylaş" disabled={!canliVeri.length || kayitta}
        onPress={() => void aktar(['nabiz,unix_ms,s,h,i,m,e,maske', ...canliVeri.map(v => v.join(','))].join('\r\n'), 'sensor')} />
    </Kart> : null}
    <Kart tema={t} style={{ gap: 12 }}>
      <Text style={baslik}>Son 24 saat {ornekMod ? '· örnek' : ''}</Text>
      <Text style={not}>Köprü açıldığından beri veri bulunan saatlerin ortalaması. Boş saatler atlanır.</Text>
      {saatler.length ? <RuhGecmisi noktalar={saatler} tema={t} /> : <Text style={not}>Henüz ölçüm yok.</Text>}
      <Tus ad="Ölçümleri CSV olarak paylaş" tema={t} ikincil disabled={!saatler.length}
        onPress={() => void aktar(['once_sn,m,e', ...(istatistik?.ruh_gecmisi ?? []).map(p => [p.sn,p.m,p.e].join(','))].join('\r\n'),'gecmis')} />
      {hata ? <Text style={{ color: t.hata }}>{hata}</Text> : null}
    </Kart>
  </ScrollView>;
}
