/** Yalnız mikrofon ve ağ taklit: gerçek ekran, gerçek tuş, gerçek kayıt kancası ve gerçek bağlantı koduyla. */
import { act, useEffect } from 'react';
import { AppState } from 'react-native';
import { createRoot } from 'test-renderer';

import SohbetEkrani from '@/app/(tabs)/sohbet';
import { BaglantiSaglayici, useBaglanti } from '@/src/baglanti/BaglantiContext';
import { hepsi, kimlikli, yazi, type Dugum } from './yardim';

const mockMik = { acik: false, gecikme: 60, onBuffer: undefined as undefined | ((p: object) => void) };
jest.mock('expo-audio', () => {
  let zaman: ReturnType<typeof setInterval>;
  const akis = {
    start: () => new Promise<void>((coz) => setTimeout(() => {
      mockMik.acik = true;
      zaman = setInterval(() => mockMik.onBuffer?.({ data: new Int16Array(1600).fill(3000).buffer, sampleRate: 16000, channels: 1 }), 100);
      coz();
    }, mockMik.gecikme)),
    stop: () => { mockMik.acik = false; clearInterval(zaman); },
  };
  return {
    getRecordingPermissionsAsync: async () => ({ granted: true, canAskAgain: true }), requestRecordingPermissionsAsync: async () => ({ granted: true, canAskAgain: true }),
    setAudioModeAsync: async () => undefined, useAudioStream: (a: { onBuffer: (p: object) => void }) => { mockMik.onBuffer = a.onBuffer; return { stream: akis, isStreaming: false }; },
  };
});
jest.mock('@/src/baglanti/depo', () => ({
  baglantiOku: async () => ({ adres: 'http://192.168.137.1:5000', anahtar: 'test-anahtari-12345678901234567890' }), baglantiKaydet: async () => undefined, baglantiSil: async () => undefined,
}));
jest.mock('expo-router', () => {
  const { useEffect: etki } = jest.requireActual('react');
  return { useIsFocused: () => true, useFocusEffect: (f: () => void) => etki(f, [f]), router: { navigate: jest.fn() } };
});
jest.mock('expo-haptics', () => ({ selectionAsync: async () => undefined, impactAsync: async () => undefined, ImpactFeedbackStyle: {} }));
jest.mock('expo-symbols', () => ({ SymbolView: () => null }));
jest.mock('react-native-safe-area-context', () => ({ useSafeAreaInsets: () => ({ top: 0, bottom: 0, left: 0, right: 0 }) }));
jest.setTimeout(30_000);

const D = { duy: [] as number[], sor: [] as string[], duyMs: 300, sorTakilir: false, metin: 'Bugün hava nasıl?' };
let kapat: (() => Promise<void>) | undefined;
beforeEach(() => {
  jest.useFakeTimers();
  AppState.currentState = 'active';
  Object.assign(mockMik, { acik: false, gecikme: 60 });
  Object.assign(D, { duy: [], sor: [], duyMs: 300, sorTakilir: false });
  const cevap = (govde: object) => new Response(JSON.stringify(govde), { status: 200 });
  jest.spyOn(globalThis, 'fetch').mockImplementation((url, secenek) => new Promise((coz, red) => {
    const u = String(url);
    secenek?.signal?.addEventListener('abort', () => red(new Error('iptal')));
    if (u.endsWith('/uygulama/duy')) {
      D.duy.push((secenek!.body as ArrayBuffer).byteLength);
      setTimeout(() => coz(cevap({ metin: D.metin })), D.duyMs);
    } else if (u.endsWith('/uygulama/sor')) {
      D.sor.push(JSON.parse(String(secenek!.body)).metin);
      if (!D.sorTakilir) coz(cevap({ ok: true }));
    } else if (u.includes('/uygulama/sohbet')) coz(cevap({ sohbet_surum: 1, turlar: [] }));
    else coz(cevap({ robot: { cevrimici: true, durum: 'IDLE', m: 50, e: 50 }, kopru: { surum: '1', openai: true, gunluk_istek: 0, gunluk_sinir: 300 }, sohbet_surum: 1 }));
  }));
});
afterEach(async () => { await kapat?.(); kapat = undefined; jest.useRealTimers(); jest.restoreAllMocks(); });

const bag = { simdi: undefined as unknown as ReturnType<typeof useBaglanti> };
function Yakala() {
  const b = useBaglanti();
  useEffect(() => { Object.assign(bag, { simdi: b }); });
  return null;
}
async function gec(ms: number) {
  for (let kalan = ms; kalan > 0; kalan -= 20) await act(async () => { await jest.advanceTimersByTimeAsync(Math.min(20, kalan)); });
}
async function kur() {
  const kok = createRoot();
  await act(async () => kok.render(<BaglantiSaglayici><Yakala /><SohbetEkrani /></BaglantiSaglayici>));
  kapat = () => act(async () => kok.unmount());
  await gec(1200);
  const agac = () => kok.container.toJSON() as unknown as Dugum;
  const etiketli = (ad: string) => hepsi(agac(), (x) => x.props.accessibilityLabel === ad)[0]?.props as Record<string, (e?: object) => unknown> & { editable?: boolean; value?: string };
  const nokta = { pageX: 353, pageY: 723 };
  const olay = { persist() {}, currentTarget: { measure: (f: (...a: number[]) => void) => f(0, 0, 46, 46, 330, 700) }, nativeEvent: { touches: [nokta], changedTouches: [nokta], ...nokta } };
  return {
    metin: () => yazi(agac()), ceviriBalonu: () => kimlikli(agac(), 'ceviri-balonu').length, girdi: () => etiketli('Pıtırcık’a soru'), gonder: () => etiketli('Soruyu gönder'),
    parmakIn: () => act(async () => { const t = etiketli('Basılı tutup konuş'); if (t.onStartShouldSetResponder()) t.onResponderGrant(olay); }),
    parmakKalk: () => act(async () => { etiketli('Basılı tutup konuş').onResponderRelease(olay); }),
  };
}

test('basılı tut, konuş, bırak: ses köprüye bir kez gider, soru balonu çıkar ve robota sorulur', async () => {
  const e = await kur();
  await e.parmakIn();
  await gec(2000);
  expect(e.metin()).toContain('0:01');
  await e.parmakKalk();
  await gec(240);
  expect(mockMik.acik).toBe(false);
  expect(e.metin()).toContain('Yazıya çevriliyor');
  expect([e.girdi().editable, e.ceviriBalonu()]).toEqual([false, 1]);
  await gec(600);
  expect(D.duy).toHaveLength(1);
  expect(D.duy[0]).toBeGreaterThan(55_000);
  expect(D.sor).toEqual(['Bugün hava nasıl?']);
  expect(e.metin()).toContain('Bugün hava nasıl?');
  expect([e.girdi().value, e.ceviriBalonu()]).toEqual(['', 0]);
});

test('dokunup hemen yeniden basınca ikinci basış kaybolmaz', async () => {
  for (const gecikme of [40, 120, 250]) {
    for (const [dokunus, ara] of [[60, 40], [60, 120], [150, 80], [150, 200], [150, 320]]) {
      Object.assign(mockMik, { gecikme, acik: false });
      D.duy = [];
      const e = await kur();
      await e.parmakIn();
      await gec(dokunus);
      await e.parmakKalk();
      await gec(ara);
      await e.parmakIn();
      await gec(3000);
      await e.parmakKalk();
      await gec(700);
      expect([gecikme, dokunus, ara, D.duy.length, D.duy[0] > 75_000]).toEqual([gecikme, dokunus, ara, 1, true]);
      await kapat?.();
      kapat = undefined;
    }
  }
});

test('soru robota ulaşmış olabilirse kutuya geri konmaz, çift cevap istenmez', async () => {
  D.sorTakilir = true;
  const e = await kur();
  await e.parmakIn();
  await gec(1500);
  await e.parmakKalk();
  await gec(600);
  expect(D.sor).toHaveLength(1);
  await gec(4500);
  expect(e.metin()).toContain('ulaşmış olabilir');
  expect(e.girdi().value).toBe('');
});

test('çeviri sürerken örnek moda geçilirse soru gitmez, sebebi doğru yazılır', async () => {
  D.duyMs = 3000;
  const e = await kur();
  await e.parmakIn();
  await gec(1500);
  await e.parmakKalk();
  await gec(400);
  await act(async () => bag.simdi.ornekSec(true));
  await gec(3500);
  expect(D.sor).toHaveLength(0);
  expect(e.metin()).toContain('Bağlantı değişti, soru gönderilmedi.');
});

test('yazılı soruda gönder tuşu ok uçana kadar durur, sonra mikrofon gelir', async () => {
  const e = await kur();
  expect(e.gonder()).toBeUndefined();
  await act(async () => { (e.girdi() as unknown as { onChangeText: (m: string) => void }).onChangeText('Saat kaç?'); });
  await gec(50);
  await act(async () => { e.gonder().onClick({ currentTarget: 1, target: 1 }); });
  await gec(300);
  expect(e.gonder()).toBeDefined();
  expect(D.sor).toEqual(['Saat kaç?']);
  await gec(700);
  expect(e.gonder()).toBeUndefined();
});
