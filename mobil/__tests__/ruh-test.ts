import { CUBUK_EN_FAZLA, ruhCubuklari } from '@/src/veri/ruh';

test('az nokta olduğu gibi çizilir', () => {
  expect(ruhCubuklari([{ m: 10 }, { m: 90 }])).toEqual([10, 90]);
  expect(ruhCubuklari([])).toEqual([]);
});

test('bir günlük kayıt karta sığar, ortalama ve sıra korunur', () => {
  const gun = Array.from({ length: 1440 }, (_, i) => ({ m: i / 14.4 }));
  const cubuklar = ruhCubuklari(gun);
  expect(cubuklar).toHaveLength(CUBUK_EN_FAZLA);
  expect(cubuklar.every((m, i) => i === 0 || m > cubuklar[i - 1])).toBe(true);
  expect(cubuklar.reduce((a, b) => a + b, 0) / cubuklar.length).toBeCloseTo(49.97, 1);
  // 3 dp çubuk + 4 dp aralık, 320 dp ekranda 40 dp sayfa ve 36 dp kart boşluğundan sonra kalana sığmalı.
  expect(CUBUK_EN_FAZLA * 7 - 4).toBeLessThanOrEqual(248);
});

test('noktalar çubuk sayısına tam bölünmese de boş dilim kalmaz', () => {
  for (const n of [37, 41, 71, 73]) {
    expect(ruhCubuklari(Array.from({ length: n }, () => ({ m: 50 }))).every((m) => m === 50)).toBe(true);
  }
});
