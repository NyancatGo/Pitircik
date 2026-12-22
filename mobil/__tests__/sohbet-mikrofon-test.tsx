import { act } from 'react';
import { createRoot } from 'test-renderer';

import SohbetEkrani from '@/app/(tabs)/sohbet';
import type { SesEvresi } from '@/src/bilesen/useSesliSoru';

interface MockAyar { engelli: boolean; cevir: unknown; metinGeldi: (m: string) => void; uyar: (m: string | null) => void }
const mockSes = { ayar: undefined as MockAyar | undefined, evre: 'bos' as SesEvresi, destekli: true };
const mockBag = {
  durum: undefined as unknown, sohbet: { sohbet_surum: 1, turlar: [] as unknown[] }, sorGonder: jest.fn(), sesiYaz: jest.fn(),
  sohbetYenile: jest.fn(async () => undefined), ornekMod: false, baglanti: { adres: 'x', anahtar: 'y' },
};
jest.mock('@/src/baglanti/BaglantiContext', () => ({ useBaglanti: () => mockBag }));
jest.mock('@/src/bilesen/useSesliSoru', () => ({
  EN_COK_SN: 6,
  useSesliSoru: (ayar: MockAyar) => { mockSes.ayar = ayar; return { destekli: mockSes.destekli, evre: mockSes.evre, duzey: { value: 0, set() {} }, bas() {}, birak() {} }; },
}));
jest.mock('expo-router', () => ({ useIsFocused: () => true, useFocusEffect: () => undefined, router: { navigate: jest.fn() } }));
jest.mock('expo-haptics', () => ({ selectionAsync: async () => undefined }));
jest.mock('expo-symbols', () => ({ SymbolView: () => null }));
jest.mock('react-native-safe-area-context', () => ({ useSafeAreaInsets: () => ({ top: 0, bottom: 0, left: 0, right: 0 }) }));
jest.mock('@/src/components/KlavyeKacin', () => ({ KlavyeKacin: ({ children }: { children: unknown }) => children }));
jest.mock('react-native-reanimated', () => {
  const { useState } = jest.requireActual('react');
  const { Text, View } = jest.requireActual('react-native');
  const egri = () => (t: number) => t;
  return {
    __esModule: true, default: { View, Text }, Easing: { linear: egri(), quad: egri(), cubic: egri(), in: egri, out: egri, inOut: egri },
    cancelAnimation: () => undefined, useAnimatedStyle: (f: () => object) => f(), useReducedMotion: () => true,
    useSharedValue: (v: unknown) => useState(() => { const k = { value: v, set: (y: unknown) => { k.value = y; } }; return k; })[0],
    withDelay: (_: number, v: unknown) => v, withRepeat: (v: unknown) => v, withSequence: (...v: unknown[]) => v.at(-1), withSpring: (v: unknown) => v, withTiming: (v: unknown) => v,
  };
});

jest.setTimeout(20_000);

const durum = (ek: object = {}, kopru: object = {}) => ({
  robot: { cevrimici: true, durum: 'IDLE', ...ek }, kopru: { openai: true, gunluk_istek: 3, gunluk_sinir: 300, ...kopru }, sohbet_surum: 1,
});
beforeEach(() => {
  jest.useFakeTimers();
  mockBag.durum = durum();
  mockBag.ornekMod = false;
  mockBag.sorGonder.mockReset().mockResolvedValue(undefined);
  Object.assign(mockSes, { evre: 'bos', destekli: true });
});

afterEach(() => jest.useRealTimers());

type Dugum = { type: string; props: Record<string, unknown>; children: (Dugum | string)[] };
async function kur() {
  const kok = createRoot();
  await act(async () => kok.render(<SohbetEkrani />));
  const hepsi = (d: Dugum): Dugum[] => [d, ...d.children.flatMap((c) => (typeof c === 'string' ? [] : hepsi(c)))];
  const yazilar = (d: Dugum): string => d.children.map((c) => (typeof c === 'string' ? c : yazilar(c))).join(' ');
  const bul = (etiket: string) => hepsi(kok.container as unknown as Dugum).find((d) => d.props?.accessibilityLabel === etiket);
  return {
    ciz: () => act(async () => kok.render(<SohbetEkrani />)),
    duyuldu: (m: string) => act(async () => mockSes.ayar!.metinGeldi(m)),
    girdi: () => bul('Pıtırcık’a soru')?.props.value,
    mikrofon: () => bul('Basılı tutup konuş'),
    gonder: () => bul('Soruyu gönder'),
    metin: () => yazilar(kok.container as unknown as Dugum),
    kapat: () => act(async () => kok.unmount()),
  };
}

test('söylenen soru balona düşer ve kendiliğinden gider', async () => {
  const e = await kur();
  await e.duyuldu('  Bugün   hava nasıl? ');
  expect(mockBag.sorGonder).toHaveBeenCalledTimes(1);
  expect(mockBag.sorGonder).toHaveBeenCalledWith('Bugün hava nasıl?');
  expect(e.metin()).toContain('Bugün hava nasıl?');
  expect(e.girdi()).toBe('');
  await e.kapat();
});

test('200 karakteri ya da 250 baytı geçen söz gönderilmez, düzeltilsin diye kutuya yazılır', async () => {
  for (const uzun of ['a'.repeat(201), 'ş'.repeat(126)]) {
    const e = await kur();
    await e.duyuldu(uzun);
    expect(mockBag.sorGonder).not.toHaveBeenCalled();
    expect(e.girdi()).toBe(uzun);
    expect(e.metin()).toContain('uzun oldu');
    await e.kapat();
  }
});

test('metin gelirken robot meşgul olduysa soru kaybolmaz', async () => {
  const e = await kur();
  mockBag.durum = durum({ durum: 'LISTENING' });
  await e.ciz();
  await e.duyuldu('Saat kaç?');
  expect(mockBag.sorGonder).not.toHaveBeenCalled();
  expect(e.girdi()).toBe('Saat kaç?');
  await e.kapat();
});

test('önceki soru yoldayken ikinci söz çift gönderilmez', async () => {
  let bitir!: () => void;
  mockBag.sorGonder.mockImplementation(() => new Promise<void>((r) => { bitir = r; }));
  const e = await kur();
  await e.duyuldu('Birinci');
  await e.duyuldu('İkinci');
  expect(mockBag.sorGonder).toHaveBeenCalledTimes(1);
  expect(e.girdi()).toBe('İkinci');
  await act(async () => bitir());
  await e.kapat();
});

test('düğme meşgul, çevrimdışı, kota dolu ve OpenAI yokken kapalı; yazı varken gönder tuşuna döner', async () => {
  const kapali = async (d: unknown) => {
    mockBag.durum = d;
    mockBag.sohbet = { sohbet_surum: 1, turlar: [{ zaman: 'z', duyulan: 'a', cevap: 'b', duygu: 'notr', jest: 'yok', sureler: {} }] };
    const e = await kur();
    const s = (e.mikrofon()?.props.accessibilityState as { disabled?: boolean })?.disabled;
    const engelli = mockSes.ayar!.engelli;
    await e.kapat();
    return [s, engelli];
  };
  expect(await kapali(durum())).toEqual([false, false]);
  for (const d of [durum({ durum: 'TALKING' }), durum({ cevrimici: false }), durum({}, { gunluk_istek: 300 }), durum({}, { openai: false })]) {
    expect(await kapali(d)).toEqual([true, true]);
  }
  mockBag.durum = durum();
  const e = await kur();
  expect(e.gonder()).toBeUndefined();
  await e.duyuldu('x'.repeat(201));
  expect(e.mikrofon()).toBeUndefined();
  expect(e.gonder()).toBeDefined();
  await e.kapat();
  mockSes.destekli = false;
  const web = await kur();
  expect(web.mikrofon()).toBeUndefined();
  expect(web.gonder()).toBeDefined();
  await web.kapat();
});

test('çeviri sürerken soru balonunun yeri hazırlanır, kutu kilitlenir', async () => {
  mockSes.evre = 'ceviri';
  const e = await kur();
  expect(e.metin()).toContain('Yazıya çevriliyor');
  expect((e.mikrofon()?.props.accessibilityState as { disabled?: boolean }).disabled).toBe(true);
  await e.kapat();
});
