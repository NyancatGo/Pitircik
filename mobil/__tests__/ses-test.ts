import { pcmBirlestir, SES_EN_COK_BAYT, SES_HZ, sesDuzeyi, sesSuresi, type SesParcasi } from '@/src/api/ses';

/** hz hızında, f Hz'lik sinüs. */
function ton(sn: number, sampleRate: number, f = 300, channels = 1, tepe = 8000): SesParcasi {
  const n = Math.round(sn * sampleRate);
  const a = new Int16Array(n * channels);
  for (let i = 0; i < n; i++) for (let k = 0; k < channels; k++) a[i * channels + k] = Math.round(tepe * Math.sin(2 * Math.PI * f * i / sampleRate));
  return { data: a.buffer, sampleRate, channels };
}
const oku = (b: ArrayBuffer) => new Int16Array(b);
/** Sıfırdan yukarı geçiş sayısı = tonun kaç kez salındığı. */
const salinim = (a: Int16Array) => a.reduce((n, v, i) => n + (i > 0 && a[i - 1] < 0 && v >= 0 ? 1 : 0), 0);

test('16 kHz parçalar olduğu gibi birleşir', () => {
  const a = { data: new Int16Array([1, 2, 3]).buffer, sampleRate: SES_HZ, channels: 1 };
  const b = { data: new Int16Array([4, 5]).buffer, sampleRate: SES_HZ, channels: 1 };
  expect([...oku(pcmBirlestir([a, b]))]).toEqual([1, 2, 3, 4, 5]);
  expect(pcmBirlestir([]).byteLength).toBe(0);
});

test.each([[48000, 1], [44100, 1], [48000, 2], [8000, 1]])('%i Hz %i kanal kayıt 16 kHz tek kanala çevrilir, süre ve ses perdesi korunur', (hz, kanal) => {
  const pcm = oku(pcmBirlestir([ton(0.5, hz, 300, kanal), ton(0.5, hz, 300, kanal)]));
  expect(Math.abs(pcm.length - SES_HZ)).toBeLessThanOrEqual(2);
  expect(Math.abs(salinim(pcm) - 300)).toBeLessThanOrEqual(2);
  expect(Math.max(...pcm)).toBeGreaterThan(7400);
});

test('6 saniyeden uzun kayıt köprünün sınırında kesilir', () => {
  expect(pcmBirlestir([ton(7, SES_HZ)]).byteLength).toBe(SES_EN_COK_BAYT);
  expect(pcmBirlestir([ton(7, 48000)]).byteLength).toBe(SES_EN_COK_BAYT);
});

test('süre ve ses düzeyi', () => {
  expect(sesSuresi([ton(0.1, SES_HZ), ton(0.1, 48000, 300, 2)])).toBeCloseTo(0.2, 3);
  expect(sesDuzeyi(new ArrayBuffer(0))).toBe(0);
  expect(sesDuzeyi(new Int16Array(1600).buffer)).toBe(0);
  const kisik = sesDuzeyi(ton(0.1, SES_HZ, 300, 1, 200).data);
  const yuksek = sesDuzeyi(ton(0.1, SES_HZ, 300, 1, 12000).data);
  expect(kisik).toBeLessThan(yuksek);
  expect(yuksek).toBeGreaterThan(0.8);
});
