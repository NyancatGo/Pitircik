import { ApiHatasi, hataYazisi } from '@/src/api/istemci';
import { useEffect, useRef, useState } from 'react';
import { ScrollView, Switch, Text, TextInput, View } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useBaglanti, useOlcum } from '@/src/baglanti/BaglantiContext';
import { onizle } from '@/src/bulanik/karakter';
import { GeriTusu, Kart, SayfaBasligi, Tus } from '@/src/components/Ortak';
import HareketOyunu from '@/src/components/HareketOyunu';
import { useTema } from '@/src/tema/useTema';
import type { Profil } from '@/src/types/robot';

const bos: Profil = { ad: '', favori: '', sevgi: 20, guven: 50, sosyal: 10, otonom: false, uyku: false };
const ornekler = [
  { s: 8, h: .1, i: 2 }, { s: 0, h: 1.3, i: 5 }, { s: 0, h: 0, i: 90 },
  { s: 4, h: .6, i: 15 }, { s: 1, h: .1, i: 5 },
];
const mimik: Record<string, string> = {
  Sevecen: '♥   ♥', Meraklı: '◉   ◕', Tedirgin: '﹏   ﹏', Uykulu: '◡   ◡   ᶻ', Sakin: '●   ●',
};

export default function KarakterEkrani() {
  const { api, ornekMod } = useBaglanti();
  return <Icerik key={ornekMod ? 'demo' : api?.adres ?? 'yok'} />;
}

function Icerik() {
  const { api, ornekMod } = useBaglanti();
  const { robot, canli } = useOlcum();
  const t = useTema();
  const inset = useSafeAreaInsets();
  const [p, degistir] = useState(bos);
  const [kayit, varMi] = useState(false);
  const [mesaj, yaz] = useState('');
  const [hazir, hazirla] = useState(ornekMod);
  const [bekle, kilitle] = useState(false);
  const [sil, sor] = useState(false);
  const [yenileme, yenile] = useState(0);
  const kilit = useRef(false);
  const [sahne, sec] = useState(0);
  const bilgi = { color: t.ikincilMetin, lineHeight: 21 };
  const baslik = { color: t.metin, fontSize: 19, fontWeight: '800' as const };
  const k = ornekMod ? onizle(ornekler[sahne], p, sahne === 2) : canli && kayit ? robot?.karakter : null;
  useEffect(() => {
    if (!api || ornekMod) return;
    let aktif = true;
    void api.profil('GET').then(({ profil }) => {
      if (!aktif) return;
      degistir(profil ?? bos);
      varMi(!!profil);
      yaz(profil && !profil.revizyon ? 'Bu köprü profil sürümünü bildirmiyor. Düzenlemek için köprüyü güncelle.' : '');
      hazirla(!profil || !!profil.revizyon);
    }).catch(e => {
      if (aktif) yaz(e instanceof ApiHatasi && e.kod === 404 ? 'Bu köprü profili desteklemiyor. Köprüyü güncelle.' : hataYazisi(e));
    });
    return () => { aktif = false; };
  }, [api, ornekMod, yenileme]);

  async function uygula(kaldir: boolean) {
    if (kilit.current || !hazir || (!ornekMod && !api)) return;
    kilit.current = true;
    kilitle(true);
    try {
      const profil = ornekMod ? (kaldir ? null : p)
        : (await api!.profil(kaldir ? 'DELETE' : 'POST', p)).profil;
      degistir(profil ?? bos);
      varMi(!!profil);
      yaz(ornekMod ? 'Yalnızca bu önizlemede değişti.' : profil ? 'Profil köprüye kaydedildi.' : 'Profil silindi. Otomatik tepkiler kapalı.');
    } catch (e) {
      hazirla(false);
      yaz(hataYazisi(e) + ' Güncel profili yükleyerek sonucu kontrol et. Kaydedilmemiş değişiklikler sıfırlanır.');
    } finally { kilit.current = false; kilitle(false); sor(false); }
  }

  return <ScrollView style={{ backgroundColor: t.zemin }} keyboardShouldPersistTaps="handled"
    contentContainerStyle={{ width: '100%', maxWidth: 660, alignSelf: 'center', padding: 18, gap: 16, paddingTop: inset.top + 10, paddingBottom: inset.bottom + 42 }}>
    <GeriTusu tema={t} />
    <SayfaBasligi tema={t} ad="Karakter" aciklama={ornekMod ? 'Örnek mod · Değişiklikler saklanmaz.' : 'Dokunuş, hareket ve konuşma geçmişiyle değişen yerel profil.'} />
    {k ? <Kart tema={t} style={{ gap: 12 }}>
      <View style={{ backgroundColor: t.yuzZemin, borderRadius: 20, paddingVertical: 22, alignItems: 'center', gap: 10 }}>
        <Text style={{ color: '#FFCC90', fontSize: 36 }}>{mimik[k.ifade]}</Text>
        <Text style={{ color: '#FFF0DA', fontSize: 20, fontWeight: '700' }}>{k.ifade}</Text>
      </View>
      {ornekMod ? <Tus tema={t} ad="Sonraki tepkiyi dene" ikincil onPress={() => sec((sahne + 1) % ornekler.length)} /> : null}
      {([['Bağ','bag'],['Güven','guven'],['Sevgi','sevgi'],['Sosyallik','sosyal'],['Merak','merak'],
        ['Stres','stres'],['Etkileşim isteği','istek'],['Uyku eğilimi','uyku']] as const).map(([ad, alan]) =>
        <View key={alan} style={{ gap: 6 }}>
          <Text style={{ color: t.metin }}>{ad} · {k[alan]}</Text>
          <View style={{ height: 6, borderRadius: 3, backgroundColor: t.yuzey2 }}>
            <View style={{ height: 6, borderRadius: 3, width: k[alan] + '%' as `${number}%`, backgroundColor: alan === 'stres' ? t.hata : t.basari }} />
          </View>
        </View>)}
      <Text style={bilgi}>İkinci katman kartın mutluluk ve enerji değerlerini kullanır. Nazik dokunuş güveni artırır, sert hareket azaltır. Mimik telefondaki yorumdur.</Text>
    </Kart> : <Text style={bilgi}>{kayit ? 'Güncel sensör verisi bekleniyor.' : 'Kişiselleştirme için profil oluştur.'}</Text>}
    <Kart tema={t} style={{ gap: 12 }}>
      <Text style={baslik}>Beni hatırla</Text>
      <Text style={bilgi}>Profil bu köprüye bağlı herkes için ortaktır. Ad, tercih ve üç puan bilgisayara kaydedilir. “Adım ne?” veya “Neyi severim?” diye sorabilirsin. Sesli cevaplar mevcut ses hizmetlerine ve sohbet günlüğüne girebilir. Profili silmek eski sohbetleri silmez.</Text>
      {(['ad','favori'] as const).map((alan,i) => <TextInput key={alan} value={p[alan]} maxLength={i ? 60 : 24}
        placeholder={i ? 'Sevdiğin şey, ör. satranç oynamayı' : 'Adın veya takma adın'} placeholderTextColor={t.ikincilMetin}
        accessibilityLabel={i ? 'Sevdiğin şey' : 'Adın'} editable={hazir && !bekle}
        onChangeText={v => { sor(false); degistir({ ...p, [alan]: v }); yaz(''); }}
        style={{ backgroundColor: t.yuzey2, color: t.metin, padding: 13, borderRadius: 12 }} />)}
      {(['otonom','uyku'] as const).map((alan,i) => <View key={alan} style={{ flexDirection: 'row', alignItems: 'center' }}>
        <Text style={{ flex: 1, color: t.metin }}>{i ? 'Yorgunken erken uyku yüzü' : 'Otomatik yüz tepkileri'}</Text>
        <Switch disabled={!hazir || bekle} value={p[alan]} onValueChange={v => { sor(false); degistir({ ...p, [alan]: v }); yaz(''); }} />
      </View>)}
      <Text style={bilgi}>Ayarlar kaydedince etkinleşir. Robot boşken en sık 90 saniyede bir yüz değişir. Uyku yüzü için en az 40 saniye ilgisizlik gerekir.</Text>
      {!api && !ornekMod ? <Text style={bilgi}>Önce köprüyle eşleş veya örnek modu aç.</Text> : null}
      <Tus tema={t} ad={kayit ? 'Değişiklikleri kaydet' : 'Profili oluştur'} disabled={!hazir || bekle || sil} onPress={() => void uygula(false)} />
      {kayit ? <Tus tema={t} ikincil ad={sil ? 'Evet, profili ve puanları sil' : 'Profili sil'} disabled={!hazir || bekle} onPress={() => sil ? void uygula(true) : sor(true)} /> : null}
      {sil ? <Tus tema={t} ad="Vazgeç" ikincil onPress={() => sor(false)} /> : null}
      {mesaj ? <Text accessibilityLiveRegion="polite" style={hazir ? bilgi : { ...bilgi, color: t.hata }}>{mesaj}</Text> : null}
      {api && !ornekMod && !hazir && mesaj ? <Tus tema={t} ad="Güncel profili yükle" ikincil
        onPress={() => { yaz(''); yenile(n => n + 1); }} /> : null}
    </Kart>
    <HareketOyunu />
  </ScrollView>;
}
