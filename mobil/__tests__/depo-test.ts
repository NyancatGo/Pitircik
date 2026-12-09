import * as SecureStore from 'expo-secure-store';
import { baglantiKaydet, baglantiOku, baglantiSil } from '@/src/baglanti/depo';

jest.mock('expo-secure-store', () => ({
  getItemAsync: jest.fn(),
  setItemAsync: jest.fn(),
  deleteItemAsync: jest.fn(),
}));

test('eski bağlantı okunur, yeni bağlantı adres ve anahtarı tek işlemde yazar', async () => {
  const eski = { adres: 'http://192.0.2.1:5000', anahtar: 'eski-test-anahtari-123456' };
  const yeni = { adres: 'http://192.0.2.2:5000', anahtar: 'yeni-test-anahtari-123456' };
  const kayitlar = new Map([
    ['pitircik.kopru.adres', eski.adres],
    ['pitircik.eslestirme.anahtari', eski.anahtar],
  ]);
  jest.mocked(SecureStore.getItemAsync).mockImplementation(async (ad) => kayitlar.get(ad) ?? null);
  jest.mocked(SecureStore.setItemAsync).mockImplementation(async (ad, veri) => { kayitlar.set(ad, veri); });
  jest.mocked(SecureStore.deleteItemAsync).mockImplementation(async (ad) => { kayitlar.delete(ad); });

  expect(await baglantiOku()).toEqual(eski);
  await baglantiKaydet(yeni);
  expect(SecureStore.setItemAsync).toHaveBeenCalledTimes(1);
  expect(await baglantiOku()).toEqual(yeni);
  await baglantiSil();
  expect(await baglantiOku()).toBeNull();
  expect(kayitlar.size).toBe(0);
});
