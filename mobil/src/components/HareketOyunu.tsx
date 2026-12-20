import { useEffect, useRef, useState } from 'react';
import { Text } from 'react-native';
import { useBaglanti, useOlcum } from '../baglanti/BaglantiContext';
import { oyunAdimi, type OyunOlcumu } from '../bulanik/deney';
import { useTema } from '../tema/useTema';
import { Kart, Tus } from './Ortak';

const dizi = ['dokun', 'eg', 'dokun', 'eg', 'dokun'] as const;
export default function HareketOyunu() {
  const t = useTema();
  const { ornekMod } = useBaglanti();
  const { robot, canli } = useOlcum();
  const [puan, ata] = useState(-1);
  const once = useRef<OyunOlcumu | null>(null);
  const aktif = puan >= 0 && puan < dizi.length;
  const hazir = ornekMod || (canli && robot?.s != null && robot.h != null && robot.i != null);
  useEffect(() => {
    if (!aktif || ornekMod || !canli || robot?.s == null || robot.h == null || robot.i == null) {
      once.current = null;
      return;
    }
    const { s, h, i, oyun_dokun, oyun_hareket, uptime_sn } = robot;
    const yeni = { s, h, i, oyun_dokun, oyun_hareket, uptime_sn };
    if (once.current && oyunAdimi(dizi[puan], once.current, yeni)) ata(puan + 1);
    once.current = yeni;
  }, [robot, canli, puan, aktif, ornekMod]);
  return <Kart tema={t} style={{ gap: 12 }}>
    <Text style={{ color: t.metin, fontWeight: '800', fontSize: 19 }}>Ritmi yakala · {Math.max(0, puan)}/5</Text>
    <Text style={{ color: t.ikincilMetin }}>Robota dokun veya hafifçe hareket ettirip sabit tut. Sert hareket puan kazandırmaz. Her adımda yeni ölçümü bekle.</Text>
    {aktif ? <Text style={{ color: t.basari, fontWeight: '700' }}>{!hazir ? 'Ölçüm bekleniyor' :
      dizi[puan] === 'dokun'
        ? !ornekMod && robot?.oyun_dokun == null && (robot?.s ?? 0) >= 10 ? 'Dokunma sayısı 10. Sayı düşünce tekrar dokun.' : 'Şimdi dokun'
        : !ornekMod && robot?.oyun_hareket == null && (robot?.h ?? 0) >= .3 ? 'Robotu sabit tut. Hareket ölçümü düşünce hazır olacak.' : 'Şimdi hafifçe hareket ettir'}</Text> : null}
    {puan === 5 ? <Text style={{ color: t.basari }}>Beş adımı da tamamladın!</Text> : null}
    {aktif && ornekMod ? (['dokun','eg'] as const).map(ad => <Tus key={ad} tema={t}
      ad={ad === 'dokun' ? 'Dokunmayı dene' : 'Hareketi dene'} onPress={() => {
        const g = { s: 0, h: 0, i: 0 };
        if (oyunAdimi(dizi[puan], g, ad === 'dokun' ? { ...g, s: 1 } : { ...g, h: .5 })) ata(puan + 1);
      }} />) : null}
    <Tus tema={t} ad={aktif ? 'Oyunu bitir' : 'Oyuna başla'} ikincil disabled={!aktif && !hazir}
      onPress={() => { once.current = null; ata(aktif ? -1 : 0); }} />
  </Kart>;
}
