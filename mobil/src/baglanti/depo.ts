import * as SecureStore from 'expo-secure-store';
import type { BaglantiBilgisi } from '@/src/types/robot';

const ADRES_ANAHTARI = 'pitircik.kopru.adres';
const ESLESME_ANAHTARI = 'pitircik.eslestirme.anahtari';

export async function baglantiOku(): Promise<BaglantiBilgisi | null> {
  const [adres, anahtar] = await Promise.all([
    SecureStore.getItemAsync(ADRES_ANAHTARI),
    SecureStore.getItemAsync(ESLESME_ANAHTARI),
  ]);
  return adres && anahtar ? { adres, anahtar } : null;
}

export async function baglantiKaydet(baglanti: BaglantiBilgisi): Promise<void> {
  await SecureStore.setItemAsync(ADRES_ANAHTARI, baglanti.adres);
  await SecureStore.setItemAsync(ESLESME_ANAHTARI, baglanti.anahtar);
}

export async function baglantiSil(): Promise<void> {
  await Promise.all([
    SecureStore.deleteItemAsync(ADRES_ANAHTARI),
    SecureStore.deleteItemAsync(ESLESME_ANAHTARI),
  ]);
}
