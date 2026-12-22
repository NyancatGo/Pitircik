/** Taklit değil, gerçek reanimated motoruyla: animasyon bitince ekranda doğru şey kalıyor mu? */
import { act, useEffect } from 'react';
import { AppState } from 'react-native';
import { setUpTests } from 'react-native-reanimated';
import { createRoot } from 'test-renderer';

import AnaEkran from '@/app/(tabs)/index';
import AsistanEkrani from '@/app/(tabs)/asistan';
import KumandaEkrani from '@/app/kumanda';
import SohbetEkrani from '@/app/(tabs)/sohbet';
import { BaglantiSaglayici, useBaglanti } from '@/src/baglanti/BaglantiContext';
import OyunSahnesi from '@/src/components/OyunSahnesi';
import RobotSahnesi from '@/src/components/RobotSahnesi';
import { renkler } from '@/src/tema/renkler';
import type { RobotDurumu } from '@/src/types/robot';
import type { OyunSonucu } from '@/src/veri/oyun';
import { ORNEK_DURUM } from '@/src/veri/ornek';
import { donusum, hepsi, kimlikli, stil, tus, yazi, type Dugum } from './yardim';

const mockKayit = { deger: null as null | { adres: string; anahtar: string } };
jest.mock('@/src/baglanti/depo', () => ({ baglantiOku: async () => mockKayit.deger, baglantiKaydet: async () => undefined, baglantiSil: async () => undefined }));
jest.mock('expo-router', () => {
  const { useEffect } = jest.requireActual('react');
  return { useIsFocused: () => true, useFocusEffect: (f: () => void) => useEffect(f, [f]), router: { push: jest.fn(), navigate: jest.fn() } };
});
jest.mock('expo-symbols', () => ({ SymbolView: () => null }));
jest.mock('expo-haptics', () => ({
  impactAsync: async () => undefined, notificationAsync: async () => undefined, selectionAsync: async () => undefined,
  ImpactFeedbackStyle: {}, NotificationFeedbackType: {},
}));
jest.mock('@react-native-community/slider', () => () => null);
jest.mock('expo-audio', () => ({ useAudioStream: () => ({ stream: null, isStreaming: false }) }));
jest.mock('react-native-safe-area-context', () => ({ useSafeAreaInsets: () => ({ top: 0, bottom: 0, left: 0, right: 0 }) }));
// Telefonda paylaşılan değer _animation: null ile başlar, Jest sürümünde alan yoktur; dizili animasyon bunsuz atlar.
jest.mock('react-native-reanimated/lib/module/mutables.js', () => {
  const g = jest.requireActual('react-native-reanimated/lib/module/mutables.js');
  return { ...g, makeMutable: (v: unknown) => { const m = g.makeMutable(v); m._animation = null; return m; } };
});
setUpTests();
jest.setTimeout(30_000);

let kapat: (() => Promise<void>) | undefined;
beforeEach(() => {
  jest.useFakeTimers();
  AppState.currentState = 'active';
  mockKayit.deger = null;
  // Kırpma ve bakış rastgele aralıklı; ölçüm anına denk gelmesin.
  jest.spyOn(Math, 'random').mockReturnValue(0.999);
});
afterEach(async () => {
  await kapat?.();
  kapat = undefined;
  jest.useRealTimers();
  jest.restoreAllMocks();
});

/** Küçük adımlarla: React bir adımdaki güncellemeleri adımın sonunda işler, animasyon ancak ondan sonra başlar. */
async function ilerle(ms: number) {
  for (let kalan = ms; kalan > 0; kalan -= 50) await act(async () => { jest.advanceTimersByTime(Math.min(50, kalan)); });
}
async function kur(oge: React.ReactElement) {
  const kok = createRoot();
  await act(async () => kok.render(oge));
  kapat = () => act(async () => kok.unmount());
  const agac = () => kok.container.toJSON() as unknown as Dugum;
  return {
    agac, ciz: (yeni: React.ReactElement) => act(async () => kok.render(yeni)), metin: () => yazi(agac()),
    bas: (ad: string) => act(async () => { (tus(agac(), ad).props.onClick as (e: object) => void)({ currentTarget: 1, target: 1 }); }),
  };
}

const Yuz = (p: { durum?: RobotDurumu; cevrimici?: boolean; m?: number; s?: number; uyan?: 'bekle' | 'basla' }) => (
  <RobotSahnesi durum={p.durum} cevrimici={p.cevrimici ?? true} mutluluk={p.m ?? 50} enerji={60} sevilme={p.s ?? 0} olcek={0.7} uyan={p.uyan ?? 'basla'} />
);
const kapak = (agac: Dugum) => donusum(kimlikli(agac, 'sol-goz')[0], 'scaleY');

test('her yüz kendi parçasıyla çizilir ve gözler açık kalır', async () => {
  const parca = (a: Dugum) => ['kalp', 'sarmal', 'agiz'].map((id) => kimlikli(a, id).length);
  // Robotun arkasından süzülen 7 kalp + 2 göz.
  const beklenen: [RobotDurumu, number, number[]][] = [['IDLE', 0, [0, 0, 0]], ['TALKING', 0, [0, 0, 1]], ['HAPPY', 0, [0, 0, 0]], ['HAPPY', 5, [9, 0, 0]],
    ['SAD', 0, [0, 0, 0]], ['SURPRISED', 0, [0, 0, 0]], ['DIZZY', 0, [0, 2, 0]], ['LISTENING', 0, [0, 0, 0]], ['THINKING', 0, [0, 0, 0]]];
  const e = await kur(<Yuz durum="IDLE" />);
  await ilerle(2500);
  for (const [durum, s, parcalar] of beklenen) {
    await e.ciz(<Yuz durum={durum} m={80} s={s} />);
    await ilerle(1100);
    expect([durum, parca(e.agac())]).toEqual([durum, parcalar]);
    expect([durum, kapak(e.agac())]).toEqual([durum, expect.closeTo(1, 1)]);
  }
});

test('eşleşmiş telefonda açılışta robot uyanır: gözler kapalı bekler, aralanır, açılır', async () => {
  const e = await kur(<Yuz durum="IDLE" uyan="bekle" />);
  await e.ciz(<Yuz cevrimici={false} uyan="bekle" />);          // kayıt okundu, ilk durum daha gelmedi
  await ilerle(300);
  expect(kapak(e.agac())).toBeLessThan(0.1);
  await e.ciz(<Yuz durum="IDLE" m={80} uyan="basla" />);         // ilk durum: hem yüz değişir hem açılış ekranı kalkar
  await ilerle(350);
  expect(kapak(e.agac())).toBeLessThan(0.1);
  await ilerle(400);
  const aralik = kapak(e.agac());
  expect(aralik).toBeGreaterThan(0.2);
  expect(aralik).toBeLessThan(0.6);
  await ilerle(1600);
  expect(kapak(e.agac())).toBeGreaterThan(0.95);
});

test('gözler kapanırken eski yüze dönülürse kapalı kalmaz', async () => {
  const e = await kur(<Yuz durum="SURPRISED" />);
  await ilerle(2500);
  await e.ciz(<Yuz durum="IDLE" />);
  await ilerle(50);
  await e.ciz(<Yuz durum="SURPRISED" />);
  await ilerle(1000);
  expect(kapak(e.agac())).toBeGreaterThan(0.95);
});

test('çevrimdışı robot kıpırdamaz, bağlanınca canlanır', async () => {
  const anlik = (a: Dugum) => hepsi(a, (x) => Boolean(x.props.jestAnimatedStyle?.value)).map((x) => JSON.stringify(x.props.jestAnimatedStyle!.value));
  const oynayan = async (e: Awaited<ReturnType<typeof kur>>) => {
    const a = anlik(e.agac());
    await ilerle(500);
    const b = anlik(e.agac());
    return a.filter((x, n) => x !== b[n]).length;
  };
  const e = await kur(<Yuz cevrimici={false} />);
  await ilerle(3000);
  expect(await oynayan(e)).toBe(0);
  await e.ciz(<Yuz durum="IDLE" />);
  await ilerle(1500);
  expect(await oynayan(e)).toBeGreaterThan(5);
});

const Oyun = (o: OyunSonucu) => <OyunSahnesi oyun={{ ...o, no: 1, ornek: false }} tema={renkler.koyu} />;
test.each([['tura', 'para-TURA', 'para-YAZI'], ['yazi', 'para-YAZI', 'para-TURA']] as const)('para %s gelince üstte o yüz kalır', async (sonuc, ust, alt) => {
  const e = await kur(Oyun({ tur: 'yazitura', sonuc }));
  await ilerle(2200);
  expect(stil(kimlikli(e.agac(), ust)[0]).opacity).toBe(1);
  expect(stil(kimlikli(e.agac(), alt)[0]).opacity).toBe(0);
});

test('taş kâğıt makasta herkes kendi seçimini gösterir, kazananın kartı büyür', async () => {
  const kart = (a: Dugum, id: string) => {
    const k = kimlikli(a, id)[0];
    return { secim: ['tas', 'kagit', 'makas'].find((s) => kimlikli(k, 'secim-' + s).length), boy: donusum(k, 'scale'), soluk: Number(stil(k).opacity) < 0.7 };
  };
  const e = await kur(Oyun({ tur: 'tkm', oyuncu: 'tas', robot: 'makas', sonuc: 'kazandin' }));
  await ilerle(2200);
  expect(kart(e.agac(), 'tkm-sen')).toEqual({ secim: 'tas', boy: expect.closeTo(1.09, 1), soluk: false });
  expect(kart(e.agac(), 'tkm-robot')).toMatchObject({ secim: 'makas', soluk: true });
  await kapat?.();
  const k = await kur(Oyun({ tur: 'tkm', oyuncu: 'tas', robot: 'kagit', sonuc: 'kaybettin' }));
  await ilerle(2200);
  expect(kart(k.agac(), 'tkm-sen').soluk).toBe(true);
  expect(kart(k.agac(), 'tkm-robot').boy).toBeGreaterThan(1.05);
});

// --- Ekranlar, gerçek bağlantı koduyla
const bag = { simdi: undefined as unknown as ReturnType<typeof useBaglanti> };
function Yakala() {
  const b = useBaglanti();
  useEffect(() => { Object.assign(bag, { simdi: b }); });
  return null;
}
const ekran = (Oge: React.ComponentType) => <BaglantiSaglayici><Yakala /><Oge /></BaglantiSaglayici>;
const K = { turlar: [] as object[], surum: 1, durum: 'IDLE' as RobotDurumu, oyunHatasi: false };
function sunucu() {
  mockKayit.deger = { adres: 'http://192.168.137.1:5000', anahtar: 'test-anahtari-12345678901234567890' };
  Object.assign(K, { turlar: [], surum: 1, durum: 'IDLE', oyunHatasi: false });
  const cevap = (govde: object, kod = 200) => new Response(JSON.stringify(govde), { status: kod });
  jest.spyOn(globalThis, 'fetch').mockImplementation(async (url) => {
    const u = String(url);
    if (u.endsWith('/uygulama/oyun')) {
      return K.oyunHatasi ? cevap({ hata: 'robot mesgul' }, 409) : cevap({ ok: true, sonuc: { oyuncu: 'tas', robot: 'makas', sonuc: 'kazandin' } });
    }
    if (u.includes('/uygulama/sohbet')) return cevap({ sohbet_surum: K.surum, turlar: K.turlar });
    if (u.includes('/uygulama/yapilacaklar')) return cevap({ maddeler: [], sayi: 0 });
    return cevap({ ...ORNEK_DURUM, sohbet_surum: K.surum, robot: { ...ORNEK_DURUM.robot, durum: K.durum, m: 50, e: 60, s: 0 } });
  });
}

test.each([['ana ekran', AnaEkran, 'Taşla oyna', undefined], ['asistan', AsistanEkrani, 'Taş', 'Oyun ve ses'], ['kumanda', KumandaEkrani, 'Taşla oyna', undefined]] as const)(
  '%s: başarısız oyunda önceki sonuç, örnek moddan çıkınca örnek sonuç kalmaz', async (_ad, Oge, oyna, sekme) => {
    sunucu();
    const e = await kur(ekran(Oge));
    await ilerle(600);
    if (sekme) await e.bas(sekme);
    await e.bas(oyna);
    await ilerle(2000);
    expect(e.metin()).toContain('Kazandın.');
    K.oyunHatasi = true;
    await e.bas(oyna);
    await ilerle(2000);
    expect(e.metin()).not.toContain('Kazandın.');
    expect(e.metin()).toContain('meşgul');
    await act(async () => bag.simdi.ornekSec(true));
    await ilerle(200);
    await e.bas(oyna);
    await ilerle(2000);
    expect(e.metin()).toContain('sonucu telefon seçti');
    await act(async () => bag.simdi.ornekSec(false));
    await ilerle(1500);
    expect(e.metin()).not.toMatch(/Kazandın\.|Pıtırcık kazandı\.|Berabere\./);
  });

test('ana ekran açılışta tamamen belirir', async () => {
  sunucu();
  const e = await kur(ekran(AnaEkran));
  await ilerle(2500);
  const gorunmeyen = hepsi(e.agac(), (x) => Number(stil(x).opacity ?? 1) < 0.99 && /Keşfet|Mutluluk|Sohbeti aç|Beyin/.test(yazi(x)));
  expect(gorunmeyen).toHaveLength(0);
  expect(e.metin()).toContain('Keşfet');
});

test('hızlı değişen sayı doğru değerde durur', async () => {
  const e = await kur(ekran(AnaEkran));
  await ilerle(300);
  await act(async () => bag.simdi.ornekSec(true));
  for (let n = 0; n < 5; n++) { await e.bas('Sonraki yüz'); await ilerle(1200); }
  for (let n = 0; n < 3; n++) { await e.bas('Sonraki yüz'); await ilerle(170); }
  await ilerle(3000);
  const { m, e: enerji } = bag.simdi.durum!.robot;
  expect(e.metin()).toContain(`${m} | Mutluluk`);
  expect(e.metin()).toContain(`${enerji} | Enerji`);
});

test('sohbette yalnız yeni gelen mesaj canlanır', async () => {
  sunucu();
  const tur = (n: number) => ({ zaman: `2026-12-24T10:0${n}:00+03:00`, duyulan: `Soru ${n}`, cevap: `Cevap ${n}`, duygu: 'notr', jest: 'yok', sureler: {} });
  K.turlar = [tur(1), tur(2)];
  const e = await kur(ekran(SohbetEkrani));
  const balon = (ad: string) => hepsi(e.agac(), (x) => x.props.jestAnimatedStyle?.value?.opacity !== undefined && yazi(x).includes(ad)).map((x) => Number(stil(x).opacity)).at(-1);
  for (let t = 0; t < 800; t += 25) {                       // ilk doluşta hiçbiri oynamaz
    await ilerle(25);
    expect([balon('Soru 1') ?? 1, balon('Cevap 2') ?? 1]).toEqual([1, 1]);
  }
  expect([balon('Soru 1'), balon('Cevap 2')]).toEqual([1, 1]);
  K.turlar = [...K.turlar, tur(3)];
  K.surum = 2;
  let enAz = 1;
  for (let t = 0; t < 1500; t += 25) {
    await ilerle(25);
    enAz = Math.min(enAz, balon('Cevap 3') ?? 1);
    expect([balon('Soru 1'), balon('Cevap 2')]).toEqual([1, 1]);
  }
  expect(enAz).toBeLessThan(0.5);
  await ilerle(1500);
  expect(balon('Cevap 3')).toBe(1);
});
