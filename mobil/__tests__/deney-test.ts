import { acikla, csv, deneySatiri, oyunAdimi, sicrama } from '@/src/bulanik/deney';
import { bulanikHesap } from '@/src/bulanik/motor';
import { onizle } from '@/src/bulanik/karakter';

const g = { s: 4, h: .2, i: 20 };
test('etkin kurallar, klasik eşik ve alan merkezi', () => {
  const x = acikla(g, 'm');
  expect(x.kurallar.map(k => k.no)).toEqual([2, 3]);
  expect(x.bulanik).toBeCloseTo(73.3475, 3);
  expect(x.klasik).toBe(50);
});

test('üç tarama ve seri sınırında sıçrama yok', () => {
  const veri = Array.from({ length: 300 }, (_, i) => deneySatiri(i));
  expect(csv(veri).split('\r\n')).toHaveLength(301);
  expect(veri.flat().every(Number.isFinite)).toBe(true);
  expect(sicrama([[1,0],[1,1],[2,99]],1)).toBe(1);
  expect(sicrama(veri, 5)).toBeLessThan(sicrama(veri, 4));
});

test('kesirli süre kural maskesini ve merkezi korur', () => {
  const hesap = bulanikHesap(4, .2, 15.9);
  expect(hesap.maske).toBe(396);
  expect(hesap.m).toBeCloseTo(81.59, 2);
});

test('oyun doymuş S ve yüksek kalan H sırasında yalnızca yeni olayı sayar', () => {
  const ilk = { ...g, s: 10, h: 1, oyun_dokun: 11, oyun_hareket: 8, uptime_sn: 42 };
  expect(oyunAdimi('dokun', ilk, { ...ilk, oyun_dokun: 12 })).toBe(true);
  expect(oyunAdimi('eg', ilk, { ...ilk, oyun_hareket: 9 })).toBe(true);
  expect(oyunAdimi('eg', ilk, ilk)).toBe(false);
  expect(oyunAdimi('dokun', g, ilk)).toBe(false);
  expect(oyunAdimi('eg', ilk, { ...ilk, oyun_hareket: 9, uptime_sn: 1 })).toBe(false);
});

test('oyun sabit ve sert hareketi saymaz', () => {
  expect(oyunAdimi('dokun', g, g)).toBe(false);
  expect(oyunAdimi('dokun', g, { ...g, s: 5 })).toBe(true);
  expect(oyunAdimi('eg', g, { ...g, h: .45 })).toBe(true);
  expect(oyunAdimi('eg', g, { ...g, h: 1.2 })).toBe(false);
});

test('ikinci katman önizleme', () => {
  const p = { ad: '', favori: '', otonom: false, uyku: false, sevgi: 20, guven: 50, sosyal: 10 };
  expect(onizle({ ...g, s: 8 }, p, false).ifade).toBe('Sevecen');
  expect(onizle({ ...g, h: 1.4 }, p, false).ifade).toBe('Tedirgin');
  expect(onizle({ ...g, i: 90 }, p, true).ifade).toBe('Uykulu');
});
