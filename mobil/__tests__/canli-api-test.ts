import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { PitircikApi, hataYazisi } from '@/src/api/istemci';

/** @jest-environment node */
jest.dontMock('expo/fetch');

const canli = process.env.PITIRCIK_CANLI_TEST === '1';
const testCanli = canli ? test : test.skip;

testCanli('gerçek köprü: durum, sohbet, yapılacaklar ve istatistik', async () => {
  const api = new PitircikApi({
    adres: 'http://127.0.0.1:5000',
    anahtar: readFileSync(resolve(__dirname, '../../kayitlar/uygulama_anahtari.txt'), 'utf8').trim(),
  });
  try {
    const durum = await api.durum();
    expect(durum.robot.cevrimici).toBe(true);
    console.log('CANLI durum:', durum.robot.durum, 'ses:', durum.robot.ses);
    const sohbet = await api.sohbet();
    expect(sohbet.sohbet_surum).toBeGreaterThanOrEqual(0);
    console.log('CANLI sohbet tur:', sohbet.turlar.length);
    const yapilacak = await api.yapilacaklar();
    expect(yapilacak.sayi).toBe(yapilacak.maddeler.length);
    console.log('CANLI yapılacak:', yapilacak.sayi);
    const istatistik = await api.istatistik();
    expect(istatistik.gunluk_sinir).toBeGreaterThan(0);
    console.log('CANLI istatistik:', istatistik.bugun_soru, 'geçmiş:', istatistik.ruh_gecmisi.length);
  } catch (e) {
    throw new Error(hataYazisi(e));
  }
}, 20000);
