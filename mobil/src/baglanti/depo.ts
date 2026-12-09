import * as SecureStore from 'expo-secure-store';
import type { BaglantiBilgisi } from '@/src/types/robot';

const ADRES_ANAHTARI = 'pitircik.kopru.adres';
const ESLESME_ANAHTARI = 'pitircik.eslestirme.anahtari';
const BAGLANTI_ANAHTARI = 'pitircik.baglanti.v1';

export async function baglantiOku(): Promise<BaglantiBilgisi | null> {
  const kayit = await SecureStore.getItemAsync(BAGLANTI_ANAHTARI);
  if (kayit !== null) {
    const veri = JSON.parse(kayit) as Partial<BaglantiBilgisi> | null;
    if (typeof veri?.adres === 'string' && veri.adres && typeof veri.anahtar === 'string' && veri.anahtar) {
      return { adres: veri.adres, anahtar: veri.anahtar };
    }
    throw new Error('Kayıtlı bağlantı geçersiz.');
  }
  // Önceki uygulama sürümlerinin çift anahtarlı kaydını okumayı sürdür.
  const [adres, anahtar] = await Promise.all([
    SecureStore.getItemAsync(ADRES_ANAHTARI),
    SecureStore.getItemAsync(ESLESME_ANAHTARI),
  ]);
  return adres && anahtar ? { adres, anahtar } : null;
}

export async function baglantiKaydet(baglanti: BaglantiBilgisi): Promise<void> {
  const { adres, anahtar } = baglanti;
  await SecureStore.setItemAsync(BAGLANTI_ANAHTARI, JSON.stringify({ adres, anahtar }));
}

export async function baglantiSil(): Promise<void> {
  await Promise.all([
    SecureStore.deleteItemAsync(ADRES_ANAHTARI),
    SecureStore.deleteItemAsync(ESLESME_ANAHTARI),
  ]);
  await SecureStore.deleteItemAsync(BAGLANTI_ANAHTARI);
}
