import { ayniTur, sohbetSatirlari } from '@/src/veri/sohbet';
import type { SohbetTuru } from '@/src/types/robot';

const tur = (n: number, zaman = `2026-12-24T10:${String(n).padStart(2, '0')}:00+03:00`): SohbetTuru => ({
  zaman, duyulan: `Soru ${n}`, cevap: `Cevap ${n}`, duygu: 'notr', jest: 'yok', sureler: {},
});
const turlar = (ilk: number, adet: number) => Array.from({ length: adet }, (_, i) => tur(ilk + i));

test('ters listenin ilk satırı en yeni mesajdır, uzun geçmişte sohbet sondan açılır', () => {
  const satirlar = sohbetSatirlari(turlar(1, 50));
  expect(satirlar[0].tur.duyulan).toBe('Soru 50');
  expect(satirlar[49].tur.duyulan).toBe('Soru 1');
  expect(sohbetSatirlari([])).toEqual([]);
});

test('50 turluk pencere kayınca eski satırların anahtarı değişmez', () => {
  const once = sohbetSatirlari(turlar(1, 50)).map((s) => s.anahtar);
  const sonra = sohbetSatirlari(turlar(2, 50)).map((s) => s.anahtar);
  // Eskiden anahtarda sıra numarası vardı: tek yeni mesaj 50 satırın hepsini baştan kurduruyordu.
  expect(sonra.filter((a) => !once.includes(a))).toHaveLength(1);
  expect(sonra.slice(1)).toEqual(once.slice(0, 49));
});

test('aynı saniyedeki iki tur ayrı anahtar alır', () => {
  const satirlar = sohbetSatirlari([tur(1, 'z'), tur(2, 'z'), tur(3, 'z')]);
  expect(new Set(satirlar.map((s) => s.anahtar)).size).toBe(3);
});

test('yeniden çekilen aynı tur çizilmez, değişen tur çizilir', () => {
  expect(ayniTur(tur(1), tur(1))).toBe(true);
  expect(ayniTur(tur(1), { ...tur(1), cevap: 'Başka' })).toBe(false);
});
