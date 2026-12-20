import { acikla, csv, deneySatiri, oyunAdimi, sicrama } from '@/src/bulanik/deney';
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
