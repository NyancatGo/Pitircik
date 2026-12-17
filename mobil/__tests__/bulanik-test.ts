import { bulanikHesap, kuralAcik, uyelik } from '@/src/bulanik/motor';

test('omuz yamukları kenarda tam üyedir', () => {
  expect(uyelik(0, [0, 0, 1, 3])).toBe(1);
  expect(uyelik(10, [4, 7, 10, 10])).toBe(1);
  expect(uyelik(3, [0, 0, 1, 3])).toBe(0);
  expect(uyelik(2, [0, 0, 1, 3])).toBeCloseTo(0.5, 5);
});

test('tek mutlu kümenin alanı merkezi geometrik değere yakındır', () => {
  // Yalnız R1: S=10, H=0, I=0 → mutlu kümesi tam, diğer mutluluk kuralları da bakılır.
  // S=10 yalnız "çok". H=0 sakin, sert değil. I=0 yeni.
  // Mutluluk: R1 (çok→mutlu) güç 1. R2 orta değil. R6 sert değil.
  // Enerji: R7 yeni, R10 çok.
  const sonuc = bulanikHesap(10, 0, 0);
  expect(kuralAcik(sonuc.maske, 1)).toBe(true);
  expect(kuralAcik(sonuc.maske, 6)).toBe(false);
  expect(kuralAcik(sonuc.maske, 12)).toBe(false);
  expect(sonuc.maske & 8190).toBe(sonuc.maske);
  expect(sonuc.m).toBeGreaterThan(80);
  expect(sonuc.m).toBeLessThan(90);
  expect(sonuc.e).toBeGreaterThan(80);
});

test('sert sallama ve uzun ilgisizlik mutluluğu ve enerjiyi düşürür', () => {
  const sonuc = bulanikHesap(0, 1.8, 100);
  expect(kuralAcik(sonuc.maske, 6)).toBe(true);
  expect(kuralAcik(sonuc.maske, 12)).toBe(true);
  expect(kuralAcik(sonuc.maske, 9)).toBe(true);
  expect(sonuc.m).toBeLessThan(40);
  expect(sonuc.e).toBeLessThan(40);
  expect(1 << 12).toBe(4096);
  expect(sonuc.maske & 4096).toBe(4096);
});

test('girdiler firmware sınırına kırpılır', () => {
  const dis = bulanikHesap(-5, 9, 500);
  const ic = bulanikHesap(0, 2, 120);
  expect(dis.m).toBeCloseTo(ic.m, 1);
  expect(dis.e).toBeCloseTo(ic.e, 1);
});

test('alan merkezleri sağ sınırı aşmadan eFLL sonuçlarına yuvarlanır', () => {
  const tek = bulanikHesap(8, 0, 5);
  expect(tek.m).toBeCloseTo(84.4444, 3);
  expect(tek.e).toBeCloseTo(84.4444, 3);
  const kesisim = bulanikHesap(4, 0.2, 20);
  expect(kesisim.maske).toBe(396);
  expect(kesisim.m).toBeCloseTo(73.3475, 3);
  expect(kesisim.e).toBeCloseTo(73.3475, 3);
});
