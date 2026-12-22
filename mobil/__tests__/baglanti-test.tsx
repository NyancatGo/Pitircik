import { act } from 'react';
import { AppState } from 'react-native';
import { createRoot } from 'test-renderer';

import { BaglantiSaglayici, useBaglanti } from '@/src/baglanti/BaglantiContext';

jest.mock('@/src/baglanti/depo', () => ({
  baglantiOku: async () => ({ adres: 'http://192.168.137.1:5000', anahtar: 'test-anahtari-12345678901234567890' }),
  baglantiKaydet: async () => undefined,
  baglantiSil: async () => undefined,
}));

beforeEach(() => jest.useFakeTimers());
afterEach(() => { jest.useRealTimers(); jest.restoreAllMocks(); });

test('soğuk açılışta uygulama dinleyiciden önce ön plana geçse de nabız başlar', async () => {
  const al = jest.spyOn(globalThis, 'fetch').mockImplementation(async () => new Response(JSON.stringify({
    robot: { cevrimici: true, durum: 'IDLE', m: 50, e: 50 }, kopru: { surum: '1', openai: true, gunluk_istek: 0, gunluk_sinir: 300 }, sohbet_surum: 1,
  }), { status: 200 }));
  let cevrimici: boolean | undefined;
  function Oku() {
    cevrimici = useBaglanti().durum?.robot.cevrimici;
    return null;
  }
  AppState.currentState = 'background';
  const kok = createRoot();
  await act(async () => kok.render(<BaglantiSaglayici><Oku /></BaglantiSaglayici>));
  AppState.currentState = 'active';                      // olay, dinleyici kurulmadan geçti: 'change' gelmez
  await act(async () => { jest.advanceTimersByTime(1); });
  for (let sn = 0; sn < 3; sn++) await act(async () => { jest.advanceTimersByTime(1000); });
  expect(al.mock.calls.filter(([url]) => String(url).endsWith('/uygulama/durum')).length).toBeGreaterThanOrEqual(2);
  expect(cevrimici).toBe(true);
  await act(async () => kok.unmount());
});
