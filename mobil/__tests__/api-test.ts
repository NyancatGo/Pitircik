import { PitircikApi, ApiHatasi, hataYazisi } from '@/src/api/istemci';
import { adresiNormalizeEt, eslestirmeCoz } from '@/src/api/istasyon';

const baglanti = { adres: 'http://192.168.137.1:5000', anahtar: 'test-anahtari-12345678901234567890' };
const ornekDurum = { robot: { cevrimici: true, durum: 'IDLE' }, kopru: { surum: '1', openai: true, gunluk_istek: 0, gunluk_sinir: 300 }, sohbet_surum: 1 };

beforeEach(() => {
  jest.restoreAllMocks();
});

test('yanlış QR ve adreste genel hata yerine nedeni yazar', () => {
  const yazi = (is: () => unknown) => { try { is(); return ''; } catch (e) { return hataYazisi(e); } };
  expect(yazi(() => eslestirmeCoz('https://ornek.com'))).toBe('QR kod Pıtırcık eşleştirmesi değil.');
  expect(yazi(() => adresiNormalizeEt('ftp://ornek'))).toBe('Köprü adresi geçersiz.');
  expect(hataYazisi(new Error('iç ayrıntı'))).toBe('Beklenmeyen bir hata oluştu.');
});

test('adres normalize edilir ve yanlış adres reddedilir', () => {
  expect(adresiNormalizeEt(' 192.168.137.1:5000/ ')).toBe('http://192.168.137.1:5000');
  expect(() => adresiNormalizeEt('')).toThrow();
  expect(() => adresiNormalizeEt('ftp://ornek')).toThrow();
  expect(() => adresiNormalizeEt('http://kullanici@192.168.137.1:5000')).toThrow();
  expect(() => adresiNormalizeEt('192.168.137.1:70000')).toThrow();
  expect(() => adresiNormalizeEt('deneme\\yanlis')).toThrow();
  expect(adresiNormalizeEt('[fd00::1]:5000')).toBe('http://[fd00::1]:5000');
});

test('QR eşleştirmesi okunur, anahtar URL içinde saklanmaz', () => {
  const veri = 'pitircik://eslestir?adres=192.168.137.1%3A5000&anahtar=test-anahtari-12345678901234567890';
  expect(eslestirmeCoz(veri)).toEqual(baglanti);
  expect(() => eslestirmeCoz('https://ornek.test')).toThrow();
  expect(eslestirmeCoz('  pitircik://eslestir/?anahtar=test-anahtari-12345678901234567890&adres=http%3A%2F%2F192.168.137.1%3A5000\n'))
    .toEqual(baglanti);
  expect(() => eslestirmeCoz('pitircik://baska?adres=1.2.3.4&anahtar=test-anahtari-12345678901234567890')).toThrow();
  expect(() => eslestirmeCoz('pitircik://eslestir?adres=1.2.3.4&anahtar=kisa')).toThrow();
  expect(() => eslestirmeCoz('pitircik://eslestir?anahtar=test-anahtari-12345678901234567890')).toThrow();
});

test('durum isteği anahtar başlığıyla yapılır', async () => {
  const al = jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify(ornekDurum), { status: 200 }));
  const sonuc = await new PitircikApi(baglanti).durum();
  expect(sonuc.robot.durum).toBe('IDLE');
  const [url, secenek] = al.mock.calls[0];
  expect(url).toBe('http://192.168.137.1:5000/uygulama/durum');
  expect((secenek?.headers as Record<string, string>)['X-Uygulama-Anahtari']).toBe(baglanti.anahtar);
});

test('401 anahtar hatasına çevrilir ve yeniden denenmez', async () => {
  const al = jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ hata: 'anahtar gecersiz' }), { status: 401 }));
  await expect(new PitircikApi(baglanti).durum()).rejects.toMatchObject({ tur: 'anahtar', kod: 401 });
  expect(al).toHaveBeenCalledTimes(1);
  expect(hataYazisi(new ApiHatasi('anahtar', ''))).toContain('Yeniden eşleştir');
});

test('409 meşgul ve 503 çevrimdışı ayrılır', async () => {
  jest.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ hata: 'robot mesgul' }), { status: 409 }));
  await expect(new PitircikApi(baglanti).durum()).rejects.toMatchObject({ tur: 'mesgul' });
  jest.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ hata: 'robot cevrimdisi' }), { status: 503 }));
  await expect(new PitircikApi(baglanti).durum()).rejects.toMatchObject({ tur: 'cevrimdisi' });
});

test('ağ hatası bağlantı türüne çevrilir', async () => {
  jest.spyOn(globalThis, 'fetch').mockRejectedValue(new TypeError('Network request failed'));
  await expect(new PitircikApi(baglanti).durum()).rejects.toMatchObject({ tur: 'baglanti' });
});

test('sayaç robot onayından sonra tamamlanır, arada POST tekrarlanmaz', async () => {
  jest.useFakeTimers();
  try {
    const kimlik = '0123456789abcdef';
    const al = jest.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(Response.json({ ok: true, teslim_id: kimlik }))
      .mockResolvedValueOnce(Response.json({ durum: 'bekliyor' }))
      .mockResolvedValueOnce(Response.json({ durum: 'uygulandi' }));
    const tamam = jest.fn();
    const bekleme = new PitircikApi(baglanti).sayac({ tur: 'zamanlayici', dakika: 1 }).then(tamam);
    await jest.advanceTimersByTimeAsync(0);
    expect(tamam).not.toHaveBeenCalled();
    await jest.advanceTimersByTimeAsync(500);
    await bekleme;
    expect(tamam).toHaveBeenCalledTimes(1);
    expect(al.mock.calls.map(([url, ayar]) => [String(url).split('/uygulama/')[1], ayar?.method])).toEqual([
      ['sayac', 'POST'], [`teslim/${kimlik}`, 'GET'], [`teslim/${kimlik}`, 'GET'],
    ]);
  } finally {
    jest.useRealTimers();
  }
});

test('robot komutu reddederse uygulama başarı göstermez', async () => {
  const al = jest.spyOn(globalThis, 'fetch')
    .mockResolvedValueOnce(Response.json({ ok: true, teslim_id: '0123456789abcdef' }))
    .mockResolvedValueOnce(Response.json({ durum: 'reddedildi' }));
  await expect(new PitircikApi(baglanti).sor('Merhaba')).rejects.toThrow('komutu uygulayamadı');
  expect(al).toHaveBeenCalledTimes(2);
});

test('zaman aşımı AbortController ile sınırlanır', async () => {
  jest.useFakeTimers();
  jest.spyOn(globalThis, 'fetch').mockImplementation((_url: RequestInfo | URL, secenek?: RequestInit) => new Promise<Response>((_resolve, reject) => {
    secenek?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')));
  }));
  const bekleme = new PitircikApi(baglanti).istek('/uygulama/durum', { zamanAsimiMs: 100, deneme: 0 });
  const kontrol = expect(bekleme).rejects.toMatchObject({ tur: 'zaman_asimi' });
  await jest.advanceTimersByTimeAsync(150);
  await kontrol;
  jest.useRealTimers();
});

test('soru gönderirken zaman aşımı "ulaşmış olabilir" diye işaretlenir, red işaretlenmez', async () => {
  jest.useFakeTimers();
  jest.spyOn(globalThis, 'fetch').mockImplementation((_url: RequestInfo | URL, secenek?: RequestInit) => new Promise<Response>((_resolve, reject) => {
    secenek?.signal?.addEventListener('abort', () => reject(new DOMException('Aborted', 'AbortError')));
  }));
  const bekleme = new PitircikApi(baglanti).sor('Merhaba');
  const kontrol = expect(bekleme).rejects.toMatchObject({ tur: 'zaman_asimi', belirsiz: true });
  await jest.advanceTimersByTimeAsync(4100);
  await kontrol;
  jest.useRealTimers();

  jest.spyOn(globalThis, 'fetch').mockResolvedValueOnce(new Response(JSON.stringify({ hata: 'robot mesgul' }), { status: 409 }));
  await expect(new PitircikApi(baglanti).sor('Merhaba')).rejects.toMatchObject({ tur: 'mesgul', belirsiz: false });
});

test('telefonun sesi ham gövdeyle bir kez gider, metin döner', async () => {
  const ses = new Int16Array([1, -2, 3]).buffer;
  const al = jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify({ metin: 'Saat kaç?' }), { status: 200 }));
  await expect(new PitircikApi(baglanti).duy(ses)).resolves.toBe('Saat kaç?');
  const [url, secenek] = al.mock.calls[0];
  expect(url).toBe('http://192.168.137.1:5000/uygulama/duy');
  expect(secenek).toMatchObject({ method: 'POST', body: ses });
  expect(secenek?.headers).toMatchObject({ 'Content-Type': 'application/octet-stream', 'X-Uygulama-Anahtari': baglanti.anahtar });
});

test('ses yazıya çevrilemezse yeniden denenmez, sebebi anlaşılır yazılır', async () => {
  const dene = async (kod: number, govde: object) => {
    const al = jest.spyOn(globalThis, 'fetch').mockResolvedValue(new Response(JSON.stringify(govde), { status: kod }));
    const hata = await new PitircikApi(baglanti).duy(new ArrayBuffer(4)).then(() => null, (e: unknown) => e);
    expect(al).toHaveBeenCalledTimes(1);
    al.mockRestore();
    return hataYazisi(hata);
  };
  expect(await dene(429, { hata: 'Günlük soru sınırı doldu.' })).toBe('Günlük soru sınırı doldu.');
  expect(await dene(502, { hata: 'Ses yazıya çevrilemedi. Tekrar dene.' })).toBe('Ses yazıya çevrilemedi. Tekrar dene.');
  expect(await dene(409, { hata: 'robot mesgul' })).toContain('meşgul');
  expect(await dene(503, { hata: 'robot cevrimdisi' })).toContain('çevrimdışı');
  expect(await dene(404, {})).toContain('Köprüyü güncelle');
  expect(await dene(200, { baska: 1 })).toContain('geçersiz cevap');
});
