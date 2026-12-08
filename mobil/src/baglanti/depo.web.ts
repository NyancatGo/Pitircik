// Web önizlemesi yalnız örnek veri modu içindir; eşleştirme anahtarı tarayıcıya yazılmaz.
import type { BaglantiBilgisi } from '@/src/types/robot';

export async function baglantiOku(): Promise<BaglantiBilgisi | null> {
  return null;
}

export async function baglantiKaydet(_baglanti: BaglantiBilgisi): Promise<void> {
  throw new Error('Web önizlemesinde eşleştirme anahtarı saklanmaz. Telefonda Expo Go kullan.');
}

export async function baglantiSil(): Promise<void> {
  // Web önizlemesinde kalıcı bağlantı yok.
}
