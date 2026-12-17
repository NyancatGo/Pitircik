import { useRef, useState } from 'react';
import * as Haptics from 'expo-haptics';

import { hataYazisi } from '@/src/api/istemci';
import { useBaglanti, useOlcum } from '@/src/baglanti/BaglantiContext';

/** Komutun üç hali: yolda, robot onayladı, hata. Aynı anda ikinci dokunuş gitmez. */
export function useRobotKomut() {
  const baglanti = useBaglanti();
  const olcum = useOlcum();
  const kilit = useRef(false);
  const [mesaj, setMesaj] = useState<string | null>(null);
  const [hata, setHata] = useState<string | null>(null);
  const [calisiyor, setCalisiyor] = useState(false);
  const durum = olcum.robot?.durum;
  const mesgul = olcum.canli && (durum === 'LISTENING' || durum === 'THINKING' || durum === 'TALKING');

  async function calistir(is: () => Promise<void>, tamam: string, ornekMetin = 'Örnek modda denendi. Robota gitmedi.') {
    if (kilit.current || (!baglanti.ornekMod && !olcum.canli)) return;
    kilit.current = true;
    setCalisiyor(true);
    setHata(null);
    setMesaj(baglanti.ornekMod ? null : 'Gönderildi. Robotun onayı bekleniyor…');
    void Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => undefined);
    let oldu = false;
    try {
      if (baglanti.ornekMod) {
        setMesaj(ornekMetin);
      } else {
        await is();
        setMesaj(tamam);
      }
      oldu = true;
    } catch (e) {
      setMesaj(null);
      setHata(hataYazisi(e));
    } finally {
      kilit.current = false;
      setCalisiyor(false);
      void Haptics.notificationAsync(oldu ? Haptics.NotificationFeedbackType.Success
        : Haptics.NotificationFeedbackType.Error).catch(() => undefined);
    }
  }

  return { ...baglanti, olcum, mesaj, komutHatasi: hata, calisiyor, mesgul, calistir };
}
