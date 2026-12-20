import { ApiHatasi, hataYazisi, PitircikApi } from '@/src/api/istemci';
import { soruOlc } from '@/src/api/soru';

const api = new PitircikApi({ adres: 'http://127.0.0.1:5000', anahtar: 'deneme' });
const profil = { ad: 'Ada', favori: 'oyun', sevgi: 20, guven: 50, sosyal: 10, uyku: false, otonom: false, revizyon: 'v1' };

afterEach(() => { jest.restoreAllMocks(); });

test('profil kaydedilirken ve silinirken sürüm taşınır', async () => {
  const al = jest.spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(new Response(JSON.stringify({ profil })))
    .mockResolvedValueOnce(new Response(JSON.stringify({ profil: null })));
  await api.profil('POST', profil);
  await api.profil('DELETE', profil);
  expect(JSON.parse(String(al.mock.calls[0][1]?.body)).revizyon).toBe('v1');
  expect(al.mock.calls[1][0]).toMatch(/karakter\?revizyon=v1$/);
  expect(al.mock.calls[1][1]?.body).toBeUndefined();
});

test('sürümsüz profil silinmez', async () => {
  const al = jest.spyOn(globalThis, 'fetch');
  await expect(api.profil('DELETE', { ...profil, revizyon: undefined })).rejects.toHaveProperty('tur', 'gecersiz');
  expect(al).not.toHaveBeenCalled();
});

test('profil çakışması robot meşgul hatasından ayrılır', async () => {
  const al = jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 409 }));
  await expect(api.profil('POST', profil)).rejects.toMatchObject({ tur: 'profil_degisti', kod: 409 });
  expect(al).toHaveBeenCalledTimes(1);
});

test('dosya hatası çevrimdışı gösterilmez', async () => {
  jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}', { status: 503 }));
  const hata = await api.profil('GET').catch(e => e);
  expect(hata).toBeInstanceOf(ApiHatasi);
  expect(hataYazisi(hata)).toContain('dosyasına');
});

test('geçersiz yanıt profil silindi sayılmaz', async () => {
  jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response('{}'));
  await expect(api.profil('DELETE', profil)).rejects.toHaveProperty('tur', 'gecersiz');
});

test('soru sınırları karakterleri ve UTF-8 baytlarını ayrı değerlendirir', () => {
  expect(soruOlc('ş'.repeat(124), 'soyle').uzun).toBe(false);
  expect(soruOlc('ş'.repeat(124) + 'a', 'soyle').uzun).toBe(true);
  expect(soruOlc('a'.repeat(204), 'soyle').uzun).toBe(true);
  expect(soruOlc('a'.repeat(200)).uzun).toBe(false);
  expect(soruOlc('a'.repeat(201)).uzun).toBe(true);
  expect(soruOlc('ş'.repeat(125))).toMatchObject({ uzun: false, bayt: 250 });
  expect(soruOlc('ş'.repeat(125) + 'a').uzun).toBe(true);
  expect(soruOlc('🙂'.repeat(63))).toMatchObject({ uzun: true, karakter: 63, bayt: 252 });
  expect(soruOlc('  iki   kelime ').soru).toBe('iki kelime');
});
