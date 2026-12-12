import { kalanGoster } from '@/src/components/KalanSure';

describe('kalanGoster', () => {
  it('yeni değer gelene kadar telefon saatiyle geri sayar', () => {
    expect(kalanGoster(90, 1000, 1000)).toBe(90);
    expect(kalanGoster(90, 1000, 1999)).toBe(90);
    expect(kalanGoster(90, 1000, 2000)).toBe(89);
    expect(kalanGoster(90, 1000, 31000)).toBe(60);
  });
  it('sıfırın altına inmez, geri giden saatte değer korunur', () => {
    expect(kalanGoster(3, 0, 10_000)).toBe(0);
    expect(kalanGoster(5, 5000, 1000)).toBe(5);
  });
});
