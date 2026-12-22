import { act } from 'react';
import { AppState } from 'react-native';
import { createRoot } from 'test-renderer';

import OyunSahnesi from '@/src/components/OyunSahnesi';
import RobotSahnesi from '@/src/components/RobotSahnesi';
import { AGIZ_Y, gorunenYuz, oledYerlesim, YUZ_H, YUZ_W } from '@/src/components/yuzModel';
import { renkler } from '@/src/tema/renkler';
import { ROBOT_DURUMLARI, type RobotDurumu } from '@/src/types/robot';
import { oyunAyristir, oyunYazisi, ornekOyun, tkmSonucu } from '@/src/veri/oyun';

const mockAyar = { azalt: false, odakta: true };
const mockSay = jest.fn();
jest.mock('expo-router', () => ({ useIsFocused: () => mockAyar.odakta }));
jest.mock('expo-symbols', () => ({ SymbolView: () => null }));
// Animasyon motoru yok: değerler hemen hedefe varır, stil işlevleri gerçekten çalışır, başlatılan her hareket sayılır.
jest.mock('react-native-reanimated', () => {
  const { useState } = jest.requireActual('react');
  const { Text, View } = jest.requireActual('react-native');
  const say = <T,>(ad: string, deger: T) => { mockSay(ad); return deger; };
  const egri = () => (t: number) => t;
  return {
    __esModule: true,
    default: { View, Text },
    Easing: { linear: egri(), quad: egri(), cubic: egri(), in: egri, out: egri, inOut: egri },
    cancelAnimation: () => undefined,
    interpolate: (x: number, g: number[], c: number[]) => {
      const n = Math.max(1, g.findIndex((v, k) => k > 0 && x <= v));
      const t = (x - g[n - 1]) / (g[n] - g[n - 1]);
      return c[n - 1] + (c[n] - c[n - 1]) * Math.max(0, Math.min(1, t));
    },
    interpolateColor: (x: number, _g: number[], c: string[]) => c[Math.round(x)],
    useAnimatedStyle: (stil: () => object) => stil(),
    useReducedMotion: () => mockAyar.azalt,
    useSharedValue: (ilk: unknown) => useState(() => {
      const kutu = { value: ilk, set: (v: unknown) => { kutu.value = v; } };
      return kutu;
    })[0],
    withDelay: (_ms: number, v: unknown) => v,
    withRepeat: (v: unknown) => say('withRepeat', v),
    withSequence: (...v: unknown[]) => v[v.length - 1],
    withSpring: (v: unknown) => say('withSpring', v),
    withTiming: (v: unknown) => say('withTiming', v),
  };
});

beforeEach(() => {
  AppState.currentState = 'active';
  jest.useFakeTimers();
  mockSay.mockClear();
  Object.assign(mockAyar, { azalt: false, odakta: true });
});
afterEach(() => jest.useRealTimers());

const sahne = (durum: RobotDurumu, m = 50, e = 60, s = 0) => (
  <RobotSahnesi durum={durum} cevrimici mutluluk={m} enerji={e} sevilme={s} olcek={0.7} uyan="basla" />
);
async function kur(oge: React.ReactElement) {
  const kok = createRoot();
  await act(async () => kok.render(oge));
  return { ciz: (yeni: React.ReactElement) => act(async () => kok.render(yeni)), metin: () => JSON.stringify(kok.container.toJSON()), kapat: () => act(async () => kok.unmount()) };
}

test('nabızla gelen yeni ölçüm animasyonu baştan başlatmaz, yeni yüz başlatır', async () => {
  const { ciz, metin, kapat } = await kur(sahne('IDLE', 50, 60));
  expect(mockSay).toHaveBeenCalledWith('withRepeat');
  mockSay.mockClear();
  for (let n = 1; n <= 5; n++) await ciz(sahne('IDLE', 50 + n, 60 - n, n % 2));
  expect(mockSay).not.toHaveBeenCalled();
  await ciz(sahne('THINKING', 55, 55));
  await act(async () => { jest.advanceTimersByTime(120); });
  expect(mockSay).toHaveBeenCalled();
  expect(metin()).toContain('yuz-thinking');
  await kapat();
});

test('bütün yüzler çizilir; ekran arkadayken sürekli hareket durur', async () => {
  for (const durum of ROBOT_DURUMLARI) {
    const { metin, kapat } = await kur(sahne(durum, 80, 80, 5));
    expect(metin()).toContain('sag-goz');
    await kapat();
  }
  mockAyar.odakta = false;
  mockSay.mockClear();
  const { kapat } = await kur(sahne('IDLE'));
  expect(mockSay).not.toHaveBeenCalledWith('withRepeat');
  await kapat();
});

test('soğuk açılışta uygulama sonradan ön plana geçse de sahne canlanır', async () => {
  AppState.currentState = 'background';
  const { kapat } = await kur(sahne('IDLE'));
  expect(mockSay).not.toHaveBeenCalledWith('withRepeat');
  AppState.currentState = 'active';                      // olay dinleyiciden önce geçti
  await act(async () => { jest.advanceTimersByTime(5); });
  expect(mockSay).toHaveBeenCalledWith('withRepeat');
  await kapat();
});

test('hareket azaltma açıkken hiçbir animasyon başlamaz, yüz ve oyun sonucu yine görünür', async () => {
  mockAyar.azalt = true;
  const yuz = await kur(sahne('HAPPY', 80, 80, 5));
  await yuz.ciz(sahne('SAD', 20, 20));
  await act(async () => { jest.advanceTimersByTime(3000); });
  expect(yuz.metin()).toContain('yuz-sad');
  await yuz.kapat();
  const oyun = await kur(<OyunSahnesi oyun={{ tur: 'zar', sonuclar: [3, 5], no: 1, ornek: false }} tema={renkler.koyu} />);
  expect(oyun.metin()).toContain('Zarlar: 3 ve 5');
  await oyun.kapat();
  expect(mockSay).not.toHaveBeenCalled();
});

test('oyun sonucu animasyon bitmeden yazılmaz', async () => {
  const { metin, kapat } = await kur(<OyunSahnesi oyun={{ tur: 'yazitura', sonuc: 'tura', no: 1, ornek: false }} tema={renkler.acik} />);
  expect(metin()).not.toContain('Tura geldi.');
  await act(async () => { jest.advanceTimersByTime(1400); });
  expect(metin()).toContain('Tura geldi.');
  await kapat();
});

test('kalp göz robotla aynı kuralda çıkar', () => {
  expect(gorunenYuz('HAPPY', true, 60, 50, 3).stil).toBe('love');
  expect(gorunenYuz('HAPPY', true, 59, 50, 3).stil).toBe('happy');
  expect(gorunenYuz('HAPPY', true, 80, 50, 2).stil).toBe('happy');
  expect(gorunenYuz('IDLE', true, 80, 50, 9).stil).toBe('happy');
  expect(gorunenYuz('HAPPY', false, 80, 50, 9).stil).toBe('offline');
});

test('gözler ekrana sığar, ağızlı yüzlerde ağza değmez', () => {
  // Ağzın en açık hâli: 74 x 38, şaşkın halka 40.
  const agiz = { talking: [74, 38], surprised: [40, 40], dizzy: [30, 30] } as Record<string, [number, number]>;
  for (const stil of ['idle', 'listening', 'thinking', 'talking', 'happy', 'love', 'sad', 'surprised', 'dizzy', 'sleepy', 'offline'] as const) {
    const y = oledYerlesim({ stil });
    expect(y.sol).toBeGreaterThanOrEqual(8);
    expect(y.sag + y.w).toBeLessThanOrEqual(YUZ_W - 8);
    expect(y.ust).toBeGreaterThanOrEqual(2);
    expect(y.ust + y.h).toBeLessThanOrEqual(YUZ_H - 2);
    if (!agiz[stil]) continue;
    const [w, h] = agiz[stil];
    const dikey = y.ust + y.h <= AGIZ_Y - h / 2;
    const yatay = y.sol + y.w <= (YUZ_W - w) / 2 && y.sag >= (YUZ_W + w) / 2;
    expect(dikey || yatay).toBe(true);
  }
});

test('oyun cevabı ayrışır, bozuk cevap yalnız yazıya düşer', () => {
  expect(oyunAyristir('zar', { sonuclar: [3, 5], toplam: 8 })).toEqual({ tur: 'zar', sonuclar: [3, 5] });
  expect(oyunAyristir('zar', { sonuclar: [0, 9] })).toBeNull();
  expect(oyunAyristir('zar', undefined)).toBeNull();
  expect(oyunAyristir('yazitura', { sonuc: 'dik' })).toBeNull();
  const tkm = oyunAyristir('tkm', { oyuncu: 'tas', robot: 'makas', sonuc: 'kazandin' });
  expect(tkm && oyunYazisi(tkm)).toBe('Kazandın.');
  expect(oyunAyristir('tkm', { oyuncu: 'tas' })).toBeNull();
  expect([tkmSonucu('tas', 'kagit'), tkmSonucu('makas', 'makas'), tkmSonucu('kagit', 'tas')]).toEqual(['kaybettin', 'berabere', 'kazandin']);
  expect(ornekOyun('zar', 'tas', () => 0.999)).toEqual({ tur: 'zar', sonuclar: [6, 6] });
  expect(ornekOyun('yazitura', 'tas', () => 0)).toEqual({ tur: 'yazitura', sonuc: 'yazi' });
});
