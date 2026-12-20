import { useFocusEffect } from 'expo-router';
import { useCallback, useRef, useState } from 'react';
import { StyleSheet, Switch, Text, TextInput, View } from 'react-native';

import { hataYazisi, type PitircikApi } from '@/src/api/istemci';
import { Kart, Tus } from '@/src/components/Ortak';
import { sayiKlavyesi } from '@/src/components/KlavyeBitti';
import type { Tema } from '@/src/tema/renkler';
import type { Alarm, AlarmDurumu } from '@/src/types/robot';

const DURUMLAR: Record<AlarmDurumu, string> = {
  bekliyor: 'Zamanı bekleniyor',
  gonderildi: 'Robotun onayı bekleniyor',
  kuruldu: 'Robotta kurulu',
  caldi: 'Çaldı',
  kacirildi: 'Kaçırıldı',
  belirsiz: 'Çalma doğrulanamadı',
  iptal_bekliyor: 'İptal onayı bekleniyor',
  iptal: 'İptal edildi',
};

export function AlarmKarti({ api, tema }: { api: PitircikApi; tema: Tema }) {
  const [saat, setSaat] = useState('08');
  const [dakika, setDakika] = useState('00');
  const [herGun, setHerGun] = useState(false);
  const [liste, setListe] = useState<Alarm[] | null>(null);
  const [bekliyor, setBekliyor] = useState(false);
  const [hata, setHata] = useState<string | null>(null);
  const surum = useRef(0);

  useFocusEffect(useCallback(() => {
    const iptal = new AbortController();
    let zaman: ReturnType<typeof setTimeout>;
    async function getir() {
      const onceki = surum.current;
      try {
        const cevap = await api.alarmlar(iptal.signal);
        if (!iptal.signal.aborted && onceki === surum.current) {
          setListe(cevap.alarmlar);
          setHata(null);
        }
      } catch (e) {
        if (!iptal.signal.aborted && onceki === surum.current) setHata(hataYazisi(e));
      } finally {
        if (!iptal.signal.aborted) zaman = setTimeout(getir, 4000);
      }
    }
    zaman = setTimeout(getir, 0);
    return () => { iptal.abort(); clearTimeout(zaman); };
  }, [api]));

  async function islem(yap: () => Promise<{ alarm: Alarm }>) {
    setBekliyor(true);
    setHata(null);
    surum.current++;
    try {
      const { alarm } = await yap();
      setListe((onceki) => [alarm, ...(onceki ?? []).filter((a) => a.id !== alarm.id)]);
    } catch (e) {
      setHata(hataYazisi(e));
    } finally {
      surum.current++;
      setBekliyor(false);
    }
  }

  const saatGecerli = /^(?:[01]?\d|2[0-3])$/.test(saat) && /^[0-5]?\d$/.test(dakika);
  return (
    <Kart tema={tema}>
      <Text style={[styles.baslik, { color: tema.metin }]}>Saatli alarmlar</Text>
      {hata ? <Text style={{ color: tema.hata }} accessibilityLiveRegion="polite">{hata}</Text> : null}
      <View style={styles.satir}>
        {([
          ['Saat', saat, setSaat],
          ['Dakika', dakika, setDakika],
        ] as const).map(([ad, deger, degistir]) => (
          <View key={ad} style={styles.girdiSutun}>
            <Text style={{ color: tema.ikincilMetin }}>{ad}</Text>
            <TextInput accessibilityLabel={ad} keyboardType="number-pad" {...sayiKlavyesi} maxLength={2}
              value={deger} onChangeText={degistir} editable={!bekliyor}
              style={[styles.girdi, { color: tema.metin, borderColor: tema.kenar }]} />
          </View>
        ))}
        <View style={styles.girdiSutun}>
          <Text style={{ color: tema.ikincilMetin }}>Her gün</Text>
          <Switch accessibilityLabel="Her gün tekrarla" value={herGun}
            onValueChange={setHerGun} disabled={bekliyor} />
        </View>
      </View>
      <Tus ad={bekliyor ? 'Kaydediliyor…' : 'Alarm kur'} tema={tema}
        disabled={bekliyor || !saatGecerli}
        onPress={() => islem(() => api.alarmKur([saat, dakika].map((a) => a.padStart(2, '0')).join(':'), herGun))} />
      {liste?.length === 0 ? <Text style={{ color: tema.ikincilMetin }}>Kayıtlı alarm yok.</Text> : null}
      {liste?.map((a) => (
        <View key={a.id} style={[styles.alarm, { borderColor: tema.kenar }]}>
          <View style={styles.ayrinti}>
            <Text style={[styles.zaman, { color: tema.metin }]}>
              {a.saat} · {a.her_gun ? 'Her gün' : 'Bir kez'}
            </Text>
            <Text style={{ color: tema.ikincilMetin }}>{DURUMLAR[a.durum]}</Text>
            {a.her_gun && a.son_durum ? (
              <Text style={{ color: tema.ikincilMetin }}>Son alarm · {DURUMLAR[a.son_durum]}</Text>
            ) : null}
          </View>
          {['bekliyor', 'gonderildi', 'kuruldu'].includes(a.durum) ? (
            <Tus ad="İptal et" tema={tema} ikincil disabled={bekliyor}
              onPress={() => islem(() => api.alarmIptal(a.id))} />
          ) : null}
        </View>
      ))}
    </Kart>
  );
}

const styles = StyleSheet.create({
  baslik: { fontSize: 19, fontWeight: '700' },
  satir: { flexDirection: 'row', gap: 10, alignItems: 'flex-start' },
  girdiSutun: { flex: 1, gap: 5 },
  girdi: { borderWidth: 1, borderRadius: 12, minHeight: 44, paddingHorizontal: 12 },
  alarm: { borderTopWidth: StyleSheet.hairlineWidth, flexDirection: 'row', alignItems: 'center', paddingTop: 10, gap: 8 },
  ayrinti: { flex: 1, gap: 4 },
  zaman: { fontSize: 16, fontWeight: '700', fontVariant: ['tabular-nums'] },
});
