import { getRecordingPermissionsAsync, requestRecordingPermissionsAsync, setAudioModeAsync, useAudioStream, type AudioStream } from 'expo-audio';
import * as Haptics from 'expo-haptics';
import { useIsFocused } from 'expo-router';
import { useCallback, useEffect, useRef, useState } from 'react';
import { AppState, Platform } from 'react-native';
import { useSharedValue, withTiming, type SharedValue } from 'react-native-reanimated';

import { hataYazisi } from '@/src/api/istemci';
import { pcmBirlestir, SES_EN_AZ_BAYT, SES_HZ, sesDuzeyi, sesSuresi, type SesParcasi } from '@/src/api/ses';

export type SesEvresi = 'bos' | 'aciliyor' | 'kayit' | 'ceviri';

export const EN_COK_SN = 6;
/** Android sesi 100 ms'lik parçalarla verir; bırakınca bu kadar daha dinlenir ki son hece kesilmesin. */
const KUYRUK_MS = 160;

interface Ayar {
  engelli: boolean;
  ornekMod: boolean;
  cevir: (pcm: ArrayBuffer) => Promise<string>;
  /** Boş olmayan metin. Uzunluk, meşgul robot ve gönderim kilidi denetimi çağıranındır. */
  metinGeldi: (metin: string) => void;
  /** `iyi`: hata değil, yol gösteren bilgi. */
  uyar: (mesaj: string | null, iyi?: boolean) => void;
}

interface SesliSoru {
  /** Web'de akış yoktur; düğme gösterilmez. */
  destekli: boolean;
  evre: SesEvresi;
  duzey: SharedValue<number>;
  bas: () => void;
  birak: () => void;
}

/** Bas-konuş: basılı tutarken kaydeder, bırakınca köprüde yazıya çevirtir. */
export function useSesliSoru(ayar: Ayar): SesliSoru {
  const [evre, setEvre] = useState<SesEvresi>('bos');
  const evreRef = useRef<SesEvresi>('bos');
  const ayarRef = useRef(ayar);
  const parcalar = useRef<SesParcasi[]>([]);
  const basili = useRef(false);
  const kayitNo = useRef(0);
  const zaman = useRef<ReturnType<typeof setTimeout> | undefined>(undefined);
  const bitirRef = useRef<() => void>(() => undefined);
  const duzey = useSharedValue(0);
  const odakta = useIsFocused();
  const odakRef = useRef(odakta);
  const basAni = useRef(0);

  const gec = useCallback((yeni: SesEvresi) => {
    evreRef.current = yeni;
    setEvre(yeni);
  }, []);

  const { stream } = useAudioStream({
    sampleRate: SES_HZ,
    channels: 1,
    encoding: 'int16',
    onBuffer: (parca) => {
      if (evreRef.current !== 'kayit') return;
      parcalar.current.push(parca);
      duzey.set(withTiming(sesDuzeyi(parca.data), { duration: 90 }));
      if (sesSuresi(parcalar.current) >= EN_COK_SN) bitirRef.current();
    },
  });
  const akis = stream as AudioStream | null;

  useEffect(() => { ayarRef.current = ayar; });
  useEffect(() => { odakRef.current = odakta; }, [odakta]);

  const durdur = useCallback(() => {
    clearTimeout(zaman.current);
    basili.current = false;
    duzey.set(withTiming(0, { duration: 120 }));
    try {
      akis?.stop();
    } catch {
      // Akış zaten kapanmış.
    }
  }, [akis, duzey]);

  const bitir = useCallback(async () => {
    if (evreRef.current !== 'kayit') return;
    const pcm = pcmBirlestir(parcalar.current);
    const sessiz = !parcalar.current.length && Date.now() - basAni.current > 800;
    parcalar.current = [];
    durdur();
    if (pcm.byteLength < SES_EN_AZ_BAYT) {
      gec('bos');
      ayarRef.current.uyar(sessiz ? 'Mikrofondan ses gelmedi. Yeniden dene.' : 'Çok kısa oldu. Basılı tutup konuş, bitince bırak.');
      return;
    }
    gec('ceviri');
    try {
      const metin = (await ayarRef.current.cevir(pcm)).trim();
      gec('bos');
      if (metin) ayarRef.current.metinGeldi(metin);
      else ayarRef.current.uyar('Seni duyamadım. Telefona yaklaşıp yeniden dene.');
    } catch (e) {
      gec('bos');
      ayarRef.current.uyar(hataYazisi(e));
    }
  }, [durdur, gec]);

  useEffect(() => { bitirRef.current = () => { void bitir(); }; }, [bitir]);

  const vazgec = useCallback(() => {
    if (evreRef.current !== 'kayit') return;
    kayitNo.current++;
    parcalar.current = [];
    durdur();
    gec('bos');
    ayarRef.current.uyar('Kayıt yarım kaldı, soru gönderilmedi.');
  }, [durdur, gec]);

  // Kayıt sürerken uygulamadan ya da sohbetten çıkılırsa mikrofon hemen kapanır. Çeviri sürüyorsa soru yarım kalmaz.
  useEffect(() => {
    const abone = AppState.addEventListener('change', (yeni) => { if (yeni !== 'active') vazgec(); });
    return () => abone.remove();
  }, [vazgec]);
  useEffect(() => { if (!odakta) vazgec(); }, [odakta, vazgec]);
  useEffect(() => () => clearTimeout(zaman.current), []);

  const enUzun = useCallback(() => {
    // Ses parçası hiç gelmezse de kayıt açık kalmasın.
    clearTimeout(zaman.current);
    zaman.current = setTimeout(() => bitirRef.current(), (EN_COK_SN + 0.6) * 1000);
  }, []);

  const bas = useCallback(async () => {
    const { engelli, ornekMod, uyar } = ayarRef.current;
    if (!basili.current && (evreRef.current === 'aciliyor' || evreRef.current === 'kayit')) {
      // Dokunup hemen yeniden basıldı: mikrofon hâlâ açık (ya da açılıyor), kayıt kaldığı yerden sürer.
      basili.current = true;
      if (evreRef.current === 'kayit') enUzun();
      return;
    }
    if (!akis || engelli || evreRef.current !== 'bos') return;
    uyar(null);
    if (ornekMod) {
      uyar('Örnek modda ses yazıya çevrilmez. Köprüyle eşleşince dene.', true);
      return;
    }
    const no = ++kayitNo.current;
    basili.current = true;
    gec('aciliyor');
    try {
      if (!(await getRecordingPermissionsAsync()).granted) {
        // İzin penceresi açılınca parmak tuştan kalkmış olur; kayıt bir sonraki basışta başlar.
        const izin = await requestRecordingPermissionsAsync();
        gec('bos');
        uyar(izin.granted ? 'Mikrofon hazır. Şimdi basılı tutup konuş.'
          : izin.canAskAgain ? 'Sesle sormak için mikrofon izni gerekiyor.'
            : 'Mikrofon izni kapalı. Telefonun ayarlarında Pıtırcık için aç.', izin.granted);
        return;
      }
      if (Platform.OS === 'ios') await setAudioModeAsync({ allowsRecording: true, playsInSilentMode: true });
      parcalar.current = [];
      if (basili.current) await akis.start();
    } catch {
      durdur();
      gec('bos');
      uyar('Mikrofon açılamadı. Başka bir uygulama kullanıyor olabilir.');
      return;
    }
    if (!basili.current || no !== kayitNo.current || AppState.currentState !== 'active' || !odakRef.current) {
      durdur();
      gec('bos');
      uyar('Çok kısa oldu. Basılı tutup konuş, bitince bırak.');
      return;
    }
    basAni.current = Date.now();
    gec('kayit');
    void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Medium).catch(() => undefined);
    enUzun();
  }, [akis, durdur, enUzun, gec]);

  const birak = useCallback(() => {
    basili.current = false;
    if (evreRef.current !== 'kayit') return;
    void Haptics.selectionAsync().catch(() => undefined);
    clearTimeout(zaman.current);
    zaman.current = setTimeout(() => bitirRef.current(), KUYRUK_MS);
  }, []);

  return { destekli: akis !== null, evre, duzey, bas: () => { void bas(); }, birak };
}
