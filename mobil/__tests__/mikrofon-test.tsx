import { act } from 'react';
import { AppState } from 'react-native';
import { createRoot } from 'test-renderer';

import { ApiHatasi } from '@/src/api/istemci';
import { useSesliSoru } from '@/src/bilesen/useSesliSoru';

type Parca = (p: { data: ArrayBuffer; sampleRate: number; channels: number }) => void;
const mockMik = {
  odakta: true, web: false,
  izin: { granted: true, canAskAgain: true }, istenen: { granted: true, canAskAgain: true },
  baslat: jest.fn(async () => undefined), durdur: jest.fn(), iste: jest.fn(), onBuffer: undefined as Parca | undefined,
};
jest.mock('expo-router', () => ({ useIsFocused: () => mockMik.odakta }));
jest.mock('expo-haptics', () => ({ impactAsync: async () => undefined, selectionAsync: async () => undefined, ImpactFeedbackStyle: {} }));
jest.mock('react-native-reanimated', () => {
  const { useState } = jest.requireActual('react');
  return { useSharedValue: (v: unknown) => useState(() => ({ value: v, set() { /* yalnız görünüş */ } }))[0], withTiming: (v: unknown) => v };
});
jest.mock('expo-audio', () => {
  const akis = { start: () => mockMik.baslat(), stop: () => mockMik.durdur() };
  return {
    getRecordingPermissionsAsync: async () => mockMik.izin,
    requestRecordingPermissionsAsync: async () => { mockMik.iste(); return mockMik.istenen; },
    setAudioModeAsync: async () => undefined,
    useAudioStream: ({ onBuffer }: { onBuffer: Parca }) => { mockMik.onBuffer = onBuffer; return { stream: mockMik.web ? null : akis, isStreaming: false }; },
  };
});

let durumDegisti: (yeni: string) => void;
beforeEach(() => {
  jest.useFakeTimers();
  jest.clearAllMocks();
  mockMik.baslat.mockImplementation(async () => undefined);
  Object.assign(mockMik, { odakta: true, web: false, izin: { granted: true, canAskAgain: true }, istenen: { granted: true, canAskAgain: true } });
  AppState.currentState = 'active';
  jest.spyOn(AppState, 'addEventListener').mockImplementation(((_ad: string, f: (yeni: string) => void) => {
    durumDegisti = f;
    return { remove: () => undefined };
  }) as unknown as typeof AppState.addEventListener);
});
afterEach(() => { jest.useRealTimers(); jest.restoreAllMocks(); });

async function kur(ek: { engelli?: boolean; ornekMod?: boolean; cevir?: (b: ArrayBuffer) => Promise<string> } = {}) {
  const cevir = jest.fn(ek.cevir ?? (async () => 'Bugün hava nasıl?'));
  const metinGeldi = jest.fn();
  const uyar = jest.fn();
  let s!: ReturnType<typeof useSesliSoru>;
  function Deney() {
    s = useSesliSoru({ engelli: ek.engelli ?? false, ornekMod: ek.ornekMod ?? false, cevir, metinGeldi, uyar });
    return null;
  }
  const kok = createRoot();
  await act(async () => kok.render(<Deney />));
  return {
    cevir, metinGeldi, uyar,
    evre: () => s.evre, destekli: () => s.destekli,
    bas: () => act(async () => { s.bas(); }),
    birak: (ms = 400) => act(async () => { s.birak(); jest.advanceTimersByTime(ms); }),
    /** 100 ms'lik parçalar, telefonun verdiği gibi. */
    konus: (sn: number) => act(async () => { for (let i = 0; i < Math.round(sn * 10); i++) mockMik.onBuffer?.({ data: new Int16Array(1600).fill(3000).buffer, sampleRate: 16000, channels: 1 }); }),
    ciz: () => act(async () => kok.render(<Deney />)),
    kapat: () => act(async () => kok.unmount()),
  };
}
const sonUyari = (uyar: jest.Mock) => uyar.mock.calls.at(-1)?.[0] as string;

test('basılı tut, konuş, bırak: ses bir kez çevrilir, metin gönderime gider', async () => {
  const k = await kur();
  await k.bas();
  expect(k.evre()).toBe('kayit');
  await k.konus(1.5);
  await k.birak();
  expect(mockMik.durdur).toHaveBeenCalled();
  expect(k.cevir).toHaveBeenCalledTimes(1);
  expect(k.cevir.mock.calls[0][0].byteLength).toBe(48000);
  expect(k.metinGeldi).toHaveBeenCalledWith('Bugün hava nasıl?');
  expect(k.evre()).toBe('bos');
});

test('bırakınca son hece için kısa bir süre daha dinlenir', async () => {
  const k = await kur();
  await k.bas();
  await k.konus(1);
  await k.birak(50);
  expect(k.evre()).toBe('kayit');
  await k.konus(0.1);
  await act(async () => { jest.advanceTimersByTime(200); });
  expect(k.cevir.mock.calls[0][0].byteLength).toBe(35200);
});

test('çok kısa basış soru göndermez, kota harcamaz', async () => {
  const k = await kur();
  await k.bas();
  await k.konus(0.3);
  await k.birak();
  expect(k.cevir).not.toHaveBeenCalled();
  expect(sonUyari(k.uyar)).toContain('Çok kısa');
  expect(k.evre()).toBe('bos');
});

test('mikrofon açılırken bırakılırsa akış kapanır', async () => {
  let ac!: () => void;
  mockMik.baslat.mockImplementation(() => new Promise<undefined>((r) => { ac = () => r(undefined); }));
  const k = await kur();
  await k.bas();
  await k.birak();
  await act(async () => ac());
  expect(mockMik.durdur).toHaveBeenCalled();
  expect(k.evre()).toBe('bos');
  expect(k.cevir).not.toHaveBeenCalled();
});

test('6 saniyede kendiliğinden biter, hiç parça gelmezse de açık kalmaz', async () => {
  const k = await kur();
  await k.bas();
  await k.konus(7);
  expect(k.cevir).toHaveBeenCalledTimes(1);
  expect(k.cevir.mock.calls[0][0].byteLength).toBe(192000);
  await k.birak();
  expect(k.cevir).toHaveBeenCalledTimes(1);
  await k.bas();
  await act(async () => { jest.advanceTimersByTime(7000); });
  expect(k.evre()).toBe('bos');
  expect(k.cevir).toHaveBeenCalledTimes(1);
});

test('izin ilk kez verilince kayıt sonraki basışta başlar, reddedilince ne yapacağı yazılır', async () => {
  mockMik.izin = { granted: false, canAskAgain: true };
  const k = await kur();
  await k.bas();
  expect(mockMik.iste).toHaveBeenCalledTimes(1);
  expect(mockMik.baslat).not.toHaveBeenCalled();
  expect(sonUyari(k.uyar)).toContain('Mikrofon hazır');
  mockMik.istenen = { granted: false, canAskAgain: true };
  await k.bas();
  expect(sonUyari(k.uyar)).toContain('izni gerekiyor');
  mockMik.istenen = { granted: false, canAskAgain: false };
  await k.bas();
  expect(sonUyari(k.uyar)).toContain('ayarlarında');
  expect(k.evre()).toBe('bos');
});

test('kayıt sürerken uygulamadan ya da sohbetten çıkılırsa mikrofon kapanır, yarım soru gitmez', async () => {
  const k = await kur();
  await k.bas();
  await k.konus(2);
  await act(async () => durumDegisti('background'));
  expect(mockMik.durdur).toHaveBeenCalled();
  expect(sonUyari(k.uyar)).toContain('yarım kaldı');
  await k.birak();
  await k.bas();
  await k.konus(2);
  mockMik.odakta = false;
  await k.ciz();
  await k.birak();
  expect(k.evre()).toBe('bos');
  expect(k.cevir).not.toHaveBeenCalled();
});

test('mikrofon açılırken uygulamadan ya da sohbetten çıkılırsa kayıt başlamaz', async () => {
  let ac!: () => void;
  const yavas = () => mockMik.baslat.mockImplementation(() => new Promise<undefined>((r) => { ac = () => r(undefined); }));
  yavas();
  const k = await kur();
  await k.bas();
  AppState.currentState = 'background';
  await act(async () => ac());
  expect([k.evre(), mockMik.durdur.mock.calls.length > 0]).toEqual(['bos', true]);
  AppState.currentState = 'active';
  mockMik.durdur.mockClear();
  yavas();
  await k.bas();
  mockMik.odakta = false;
  await k.ciz();
  await act(async () => ac());
  expect([k.evre(), mockMik.durdur.mock.calls.length > 0]).toEqual(['bos', true]);
  expect(k.cevir).not.toHaveBeenCalled();
});

test('mikrofon hiç ses vermezse uzun basışa "çok kısa" denmez', async () => {
  const k = await kur();
  await k.bas();
  await act(async () => { jest.advanceTimersByTime(2000); });
  await k.birak();
  expect(sonUyari(k.uyar)).toContain('ses gelmedi');
});

test('konuşma yoksa ya da köprü hata verirse soru gönderilmez, sebebi yazılır', async () => {
  const bos = await kur({ cevir: async () => '  ' });
  await bos.bas();
  await bos.konus(1);
  await bos.birak();
  expect(sonUyari(bos.uyar)).toContain('duyamadım');
  expect(bos.metinGeldi).not.toHaveBeenCalled();
  const hatali = await kur({ cevir: async () => { throw new ApiHatasi('mesgul', 'robot mesgul', 409); } });
  await hatali.bas();
  await hatali.konus(1);
  await hatali.birak();
  expect(sonUyari(hatali.uyar)).toBe('Pıtırcık şu an meşgul. Biraz bekle.');
  expect(hatali.evre()).toBe('bos');
});

test('mikrofon başka uygulamadaysa, düğme kapalıyken, örnek modda ve web’de çökmez', async () => {
  mockMik.baslat.mockRejectedValueOnce(new Error('mic busy'));
  const k = await kur();
  await k.bas();
  expect(sonUyari(k.uyar)).toContain('Mikrofon açılamadı');
  const engelli = await kur({ engelli: true });
  await engelli.bas();
  expect(engelli.evre()).toBe('bos');
  mockMik.baslat.mockClear();
  const ornek = await kur({ ornekMod: true });
  await ornek.bas();
  expect(sonUyari(ornek.uyar)).toContain('Örnek modda');
  expect(mockMik.baslat).not.toHaveBeenCalled();
  mockMik.web = true;
  const web = await kur();
  expect(web.destekli()).toBe(false);
  await web.bas();
  await web.birak();
  expect(mockMik.baslat).not.toHaveBeenCalled();
});
