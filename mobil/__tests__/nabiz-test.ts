import { ApiHatasi, PitircikApi, hataYazisi } from '@/src/api/istemci';
import { CEVRIMDISI_ESIK, NABIZ_ARALIK_MS, anlikSec, ayarOnayiBekle, durumSec, komutAyari, nabizAdimi, nabizIstegiAcik, olcumDurumu, yuzDilimi } from '@/src/baglanti/nabiz';
import { yuzModeli } from '@/src/components/yuzModel';
import type { DurumCevabi, RobotDurumu } from '@/src/types/robot';

afterEach(() => {
  jest.restoreAllMocks();
  jest.useRealTimers();
});

function yuk(durum: RobotDurumu, cevrimici = true, ekstra: Partial<DurumCevabi['robot']> = {}): DurumCevabi {
  return {
    robot: {
      cevrimici,
      son_gorulme_sn: 1,
      durum,
      m: 40,
      e: 70,
      sicaklik: 21,
      ses: 85,
      sayaclar: [{ tur: 'zamanlayici', kalan_sn: 30 }],
      ...ekstra,
    },
    kopru: { surum: '1', openai: true, gunluk_istek: 2, gunluk_sinir: 300 },
    sohbet_surum: 4,
  };
}

const acik = { eslestirilmis: true, onPlan: true, ornekMod: false };

test('durum isteği yalnız eşleşmiş, ön plan ve örnek olmayan oturumda açılır', () => {
  expect(NABIZ_ARALIK_MS).toBeGreaterThanOrEqual(800);
  expect(NABIZ_ARALIK_MS).toBeLessThanOrEqual(1500);
  expect(nabizIstegiAcik(acik)).toBe(true);
  expect(nabizIstegiAcik({ ...acik, eslestirilmis: false })).toBe(false);
  expect(nabizIstegiAcik({ ...acik, onPlan: false })).toBe(false);
  expect(nabizIstegiAcik({ ...acik, ornekMod: true })).toBe(false);
});

test('aynı yüz dilimi kalır, halkalar ve ayarlar yeni duruma yazılır', async () => {
  const ilk = yuk('IDLE', true, { sohbet: true, hmm: true, yazi: false, hareket: true, cevrimdisi: false, uyku_sn: 60 });
  const yuz = yuzDilimi('IDLE', true);
  const ikinci = yuk('IDLE', true, {
    m: 90, e: 10, sicaklik: 35, heap: 10, uptime_sn: 50,
    sohbet: false, hmm: false, yazi: true, hareket: false, cevrimdisi: true, uyku_sn: 120,
  });
  ikinci.kopru = { ...ikinci.kopru, gunluk_istek: 11, gunluk_sinir: 200, openai: false };
  expect(anlikSec(yuz, yuzDilimi('IDLE', true))).toBe(yuz);
  expect(durumSec(ilk, ikinci)).toBe(ikinci);

  const yalnizYigin = yuk('IDLE', true, { sohbet: true, hmm: true, yazi: false, hareket: true, cevrimdisi: false, uyku_sn: 60, heap: 99 });
  expect(durumSec(ilk, yalnizYigin)).toBe(ilk);
  expect(anlikSec(yuz, yuzDilimi('HAPPY', true)).durum).toBe('HAPPY');

  const getir = jest.fn(async () => ikinci);
  const adim = await nabizAdimi({ durum: ilk, yuz }, acik, getir);
  expect(adim.istendi).toBe(true);
  expect(adim.hata).toBeNull();
  expect(adim.durum).toBe(ikinci);
  expect(adim.durum?.robot.m).toBe(90);
  expect(adim.durum?.robot.e).toBe(10);
  expect(adim.durum?.robot.sicaklik).toBe(35);
  expect(adim.durum?.robot.sohbet).toBe(false);
  expect(adim.durum?.robot.hmm).toBe(false);
  expect(adim.durum?.robot.yazi).toBe(true);
  expect(adim.durum?.robot.hareket).toBe(false);
  expect(adim.durum?.robot.cevrimdisi).toBe(true);
  expect(adim.durum?.robot.uyku_sn).toBe(120);
  expect(adim.durum?.kopru.gunluk_istek).toBe(11);
  expect(adim.durum?.kopru.gunluk_sinir).toBe(200);
  expect(adim.yuz).toBe(yuz);
  expect(yuzModeli(adim.yuz?.durum, Boolean(adim.yuz?.cevrimici)).stil).toBe('idle');
});

test('yüz ve ruh hâli değişmese de yeni sohbet sürümü ve robot sayaç süresi görünür', () => {
  const ilk = yuk('IDLE');
  const yeniSohbet = { ...yuk('IDLE'), sohbet_surum: ilk.sohbet_surum + 1 };
  expect(durumSec(ilk, yeniSohbet)).toBe(yeniSohbet);
  const yeniSayac = yuk('IDLE', true, { sayaclar: [{ tur: 'zamanlayici', kalan_sn: 29 }] });
  expect(durumSec(ilk, yeniSayac).robot.sayaclar?.[0].kalan_sn).toBe(29);
});

test('eski robottan yeni robota geçilince kapalı alkış ve canlılık da görünür', () => {
  const eski = yuk('IDLE');
  const yeni = yuk('IDLE', true, { alkis: false, canli: false });
  expect(durumSec(eski, yeni)).toBe(yeni);
  expect(durumSec(yeni, yuk('IDLE', true, { alkis: true, canli: false })).robot.alkis).toBe(true);
  expect(komutAyari('alkis', false)).toEqual({ alan: 'alkis', deger: false });
  expect(komutAyari('canli', true)).toEqual({ alan: 'canli', deger: true });
});

test('tek takılan nabız robotu çevrimdışı göstermez, ardışık hatalar gösterir', async () => {
  const idle = yuk('IDLE');
  const getir = jest.fn().mockRejectedValue(new ApiHatasi('zaman_asimi', 'ham'));
  let bellek: { durum: DurumCevabi | null; yuz: ReturnType<typeof yuzDilimi> | null; hataSayisi?: number } = {
    durum: idle, yuz: yuzDilimi('IDLE', true),
  };
  for (let n = 1; n < CEVRIMDISI_ESIK; n++) {
    const sonuc = await nabizAdimi(bellek, acik, getir);
    expect(sonuc.hata).toBeNull();
    expect(sonuc.durum).toBe(idle);
    expect(sonuc.yuz).toBe(bellek.yuz);
    expect(sonuc.hataSayisi).toBe(n);
    bellek = sonuc;
  }
  const dustu = await nabizAdimi(bellek, acik, getir);
  expect(dustu.hata).toBe(hataYazisi(new ApiHatasi('zaman_asimi', '')));
  expect(dustu.durum?.robot.cevrimici).toBe(false);

  // Araya giren tek başarılı nabız sayacı sıfırlar.
  getir.mockResolvedValueOnce(idle);
  const geri = await nabizAdimi({ durum: idle, yuz: bellek.yuz, hataSayisi: 2 }, acik, getir);
  expect(geri.hataSayisi).toBe(0);

  // Köprünün bildirdiği gerçek çevrimdışılık beklemeden gösterilir.
  getir.mockRejectedValueOnce(new ApiHatasi('cevrimdisi', 'ham'));
  const kapali = await nabizAdimi({ durum: idle, yuz: bellek.yuz }, acik, getir);
  expect(kapali.durum?.robot.cevrimici).toBe(false);
});

test('geçersiz anahtar çevrimiçi rozetini düşürür', async () => {
  const idle = yuk('IDLE');
  const getir = jest.fn().mockRejectedValue(new ApiHatasi('anahtar', 'ham'));
  const sonuc = await nabizAdimi({ durum: idle, yuz: yuzDilimi('IDLE', true) }, acik, getir);
  expect(sonuc.durum?.robot.cevrimici).toBe(false);
  expect(sonuc.hata).toBe(hataYazisi(new ApiHatasi('anahtar', '')));
});

test('sevilme, sallanma, ilgisizlik ve kural maskesi donmaz', () => {
  const ilk = yuk('IDLE', true, { s: 2, h: 0.2, i: 10, kurallar: 136 });
  expect(durumSec(ilk, yuk('IDLE', true, { s: 2.2, h: 0.204, i: 10.4, kurallar: 136 }))).toBe(ilk);
  const yeni = yuk('IDLE', true, { s: 8, h: 1.4, i: 90, kurallar: 2080 });
  expect(durumSec(ilk, yeni).robot.s).toBe(8);
  expect(durumSec(ilk, yeni).robot.kurallar).toBe(2080);
});

test('yalnız ilgisizlik saniyesi ilerleyince sekmeler yeniden çizilmez, ölçüm ekranları yeni değeri alır', async () => {
  const ilk = yuk('IDLE', true, { s: 0, h: 0, i: 70, kurallar: 544 });
  const sonra = yuk('IDLE', true, { s: 0, h: 0, i: 71, kurallar: 544 });
  expect(durumSec(ilk, sonra)).toBe(ilk);
  const adim = await nabizAdimi({ durum: ilk, yuz: yuzDilimi('IDLE', true) }, acik, async () => sonra);
  expect(adim.durum).toBe(ilk);
  expect(adim.olcum?.robot.i).toBe(71);
});

test('ısınan sıcaklık ya da küsuratlı ruh hâli ekranda aynıysa durum nesnesi değişmez', () => {
  const ilk = yuk('IDLE', true, { m: 40.12, e: 70.4, sicaklik: 21.31 });
  const kucuk = yuk('IDLE', true, { m: 40.37, e: 69.6, sicaklik: 21.44 });
  expect(durumSec(ilk, kucuk)).toBe(ilk);
  const buyuk = yuk('IDLE', true, { m: 41.2, e: 70.4, sicaklik: 21.31 });
  expect(durumSec(ilk, buyuk)).toBe(buyuk);
});

test('zaman aşımı ve ulaşılamayan köprü Türkçe hatadır, sonraki durum yüzü geri getirir', async () => {
  const idle = yuk('IDLE');
  const bellek = { durum: idle, yuz: yuzDilimi('IDLE', true), hataSayisi: CEVRIMDISI_ESIK - 1 };
  const getir = jest.fn();
  getir.mockRejectedValueOnce(new ApiHatasi('zaman_asimi', 'ham'));
  const zaman = await nabizAdimi(bellek, acik, getir);
  expect(zaman.istendi).toBe(true);
  expect(zaman.hata).toBe(hataYazisi(new ApiHatasi('zaman_asimi', '')));
  expect(yuzModeli(zaman.yuz?.durum, Boolean(zaman.yuz?.cevrimici)).stil).toBe('offline');
  expect(zaman.durum?.robot.cevrimici).toBe(false);
  expect(zaman.durum?.kopru.surum).toBe(idle.kopru.surum);

  getir.mockRejectedValueOnce(new ApiHatasi('baglanti', 'ham'));
  const kopru = await nabizAdimi({ durum: zaman.durum, yuz: zaman.yuz }, acik, getir);
  expect(kopru.hata).toBe('Köprüye ulaşılamadı.');
  expect(kopru.durum).toBe(zaman.durum);
  expect(kopru.yuz).toBe(zaman.yuz);

  getir.mockRejectedValueOnce(new ApiHatasi('mesgul', 'ham'));
  const mesgul = await nabizAdimi(bellek, acik, getir);
  expect(mesgul.hata).toBe('Pıtırcık şu an meşgul. Biraz bekle.');
  expect(mesgul.durum).toBe(idle);
  expect(mesgul.yuz).toBe(bellek.yuz);

  getir.mockRejectedValueOnce(new ApiHatasi('cevrimdisi', 'ham'));
  const kapali = await nabizAdimi(bellek, acik, getir);
  expect(kapali.hata).toBe('Pıtırcık çevrimdışı.');
  expect(yuzModeli(kapali.yuz?.durum, Boolean(kapali.yuz?.cevrimici)).konusuyor).toBe(false);

  const konusma = yuk('TALKING');
  getir.mockResolvedValueOnce(konusma);
  const geri = await nabizAdimi({ durum: kapali.durum, yuz: kapali.yuz }, acik, getir);
  expect(geri.hata).toBeNull();
  expect(geri.durum).toBe(konusma);
  expect(yuzModeli(geri.yuz?.durum, Boolean(geri.yuz?.cevrimici)).konusuyor).toBe(true);
  expect(yuzModeli(geri.yuz?.durum, Boolean(geri.yuz?.cevrimici)).stil).toBe('talking');

  getir.mockResolvedValueOnce(yuk('SAD', false));
  const bildirilen = await nabizAdimi({ durum: geri.durum, yuz: geri.yuz }, acik, getir);
  expect(bildirilen.hata).toBe('Pıtırcık çevrimdışı.');
  expect(yuzModeli(bildirilen.yuz?.durum, Boolean(bildirilen.yuz?.cevrimici)).stil).toBe('offline');
  const dinleme = yuk('LISTENING');
  getir.mockResolvedValueOnce(dinleme);
  const toparlandi = await nabizAdimi({ durum: bildirilen.durum, yuz: bildirilen.yuz }, acik, getir);
  expect(toparlandi.hata).toBeNull();
  expect(toparlandi.durum).toBe(dinleme);
  expect(yuzModeli(toparlandi.yuz?.durum, Boolean(toparlandi.yuz?.cevrimici)).stil).toBe('listening');
});

test('ilk zaman aşımı ve kopuk köprü sahte bağlantı üretmez', async () => {
  for (const tur of ['zaman_asimi', 'baglanti'] as const) {
    const getir = jest.fn().mockRejectedValue(new ApiHatasi(tur, 'ham'));
    const sonuc = await nabizAdimi({ durum: null, yuz: null }, acik, getir);
    expect(sonuc.durum).toBeNull();
    expect(sonuc.yuz?.cevrimici).toBe(false);
    expect(yuzModeli(sonuc.yuz?.durum, false).stil).toBe('offline');
    expect(sonuc.hata).toBe(hataYazisi(new ApiHatasi(tur, '')));
  }
});

test('arka plan ve örnek mod canlı durum isteği yapmaz', async () => {
  const getir = jest.fn().mockRejectedValue(new Error('cagrilmadi'));
  const onceki = { durum: yuk('SLEEPY'), yuz: yuzDilimi('SLEEPY', true) };
  const arka = await nabizAdimi(onceki, { ...acik, onPlan: false }, getir);
  const ornek = await nabizAdimi(onceki, { ...acik, ornekMod: true }, getir);
  const eksik = await nabizAdimi(onceki, { ...acik, eslestirilmis: false }, getir);
  expect(getir).not.toHaveBeenCalled();
  expect(arka.durum).toBe(onceki.durum);
  expect(arka.yuz).toBe(onceki.yuz);
  expect(ornek.istendi).toBe(false);
  expect(eksik.istendi).toBe(false);
});

test('ayar onayı komut sırasından eski nabzı ve yeni nabızdaki yanlış değeri bekler', async () => {
  jest.useFakeTimers();
  const uygulanan = yuk('IDLE', true, { ses: 65, nabiz_sira: 12 });
  const getir = jest.fn()
    .mockResolvedValueOnce(yuk('IDLE', true, { ses: 65, nabiz_sira: 10 }))
    .mockResolvedValueOnce(yuk('IDLE', true, { ses: 85, nabiz_sira: 11 }))
    .mockResolvedValueOnce(uygulanan);
  const bekleme = ayarOnayiBekle(getir, { alan: 'ses', deger: 65 }, 10, new AbortController().signal);
  await jest.advanceTimersByTimeAsync(500);
  await expect(bekleme).resolves.toBe(uygulanan);
  expect(getir).toHaveBeenCalledTimes(3);
});

test('bağlantıdaki bekleyen durum isteği üç saniyede iptal olur', async () => {
  jest.useFakeTimers();
  const getir = jest.fn((sinyal: AbortSignal) => new Promise<DurumCevabi>((_resolve, reject) => {
    sinyal.addEventListener('abort', () => reject(new ApiHatasi('zaman_asimi', 'iptal')));
  }));
  const bekleme = ayarOnayiBekle(getir, { alan: 'sohbet', deger: true }, 2, new AbortController().signal);
  const sonuc = expect(bekleme).rejects.toThrow('Pıtırcık ayarı 3 saniye içinde doğrulamadı.');
  await jest.advanceTimersByTimeAsync(3000);
  await sonuc;
  expect(getir.mock.calls[0][0].aborted).toBe(true);
});

test('eşleşme kapanınca eski köprüden ayar onayı kabul edilmez', async () => {
  const oturum = new AbortController();
  const getir = jest.fn(async () => {
    oturum.abort();
    return yuk('IDLE', true, { ses: 65, nabiz_sira: 11 });
  });
  await expect(ayarOnayiBekle(getir, { alan: 'ses', deger: 65 }, 10, oturum.signal))
    .rejects.toThrow('Bağlantı değişti');
});

test('sor, söyle, ses, sayaç ve yapılacak mevcut köprü uçlarını kullanır', async () => {
  const al = jest.spyOn(globalThis, 'fetch').mockImplementation(async () => (
    new Response(JSON.stringify({ ok: true, maddeler: [], sayi: 1 }), { status: 200 })
  ));
  const api = new PitircikApi({ adres: 'http://127.0.0.1:9', anahtar: 'x' });
  await api.sor('merhaba');
  await api.soyle('merhaba');
  await api.komut('ses', { deger: 85 });
  await api.sayac({ tur: 'zamanlayici', dakika: 1 });
  await api.yapilacakEkle('su');
  expect(al.mock.calls.map((cagri) => String(cagri[0]))).toEqual([
    'http://127.0.0.1:9/uygulama/sor',
    'http://127.0.0.1:9/uygulama/soyle',
    'http://127.0.0.1:9/uygulama/komut',
    'http://127.0.0.1:9/uygulama/sayac',
    'http://127.0.0.1:9/uygulama/yapilacaklar',
  ]);
});

test('yalnız sinyal değişirse telemetri tazelenir, ana durum aynı kalır', async () => {
  const durum = yuk('IDLE', true, { rssi: -40, heap: 180000 });
  const yeni = yuk('IDLE', true, { rssi: -71, heap: 99000 });
  const cevap = await nabizAdimi({ durum, yuz: null }, acik, async () => yeni);
  expect(cevap.durum).toBe(durum);
  expect(cevap.olcum?.robot).toMatchObject({ rssi: -71, heap: 99000 });
});

test('köprüye erişim robotun erişilebilirliğinden bağımsızdır, eski veri canlı kalmaz', async () => {
  jest.useFakeTimers().setSystemTime(10000);
  const ilk = await nabizAdimi({ durum: null, yuz: null }, acik, async () => yuk('IDLE'));
  expect(olcumDurumu(ilk.olcum!, 10000)).toMatchObject({ kopruBagli: true, canli: true, olcumMs: 9000 });
  expect(olcumDurumu(ilk.olcum!, 17000)).toMatchObject({ kopruBagli: false, canli: false, sonGorulme: 8 });
  const kopuk = await nabizAdimi(ilk, acik, async () => yuk('IDLE', false));
  expect(olcumDurumu(kopuk.olcum!, 10000)).toMatchObject({ kopruBagli: true, canli: false });
  const hata = await nabizAdimi(kopuk, acik, async () => { throw new ApiHatasi('anahtar', ''); });
  expect(olcumDurumu(hata.olcum!, 10100).kopruBagli).toBe(false);
  const donus = await nabizAdimi(hata, acik, async () => yuk('HAPPY'));
  expect(olcumDurumu(donus.olcum!, 10100).canli).toBe(true);
  expect(olcumDurumu(null, 10200)).toMatchObject({ canli: false, sonGorulme: null, olcumMs: null });
});
