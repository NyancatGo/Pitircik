import { surumYazisi } from '@/src/veri/surum';

describe('surumYazisi', () => {
  it('sürüm, versionCode ve kısa commiti birleştirir', () => {
    expect(surumYazisi({ version: '1.3.0', android: { versionCode: 6 }, extra: { commit: '24bc779' } }))
      .toBe('1.3.0 (6) · 24bc779');
  });
  it('değiştirilmiş çalışma kopyasını + ile gösterir', () => {
    expect(surumYazisi({ version: '1.3.0', extra: { commit: 'abcdef1+' } })).toBe('1.3.0 · abcdef1+');
  });
  it('eksik ya da garip commit yazmaz', () => {
    expect(surumYazisi({ version: '1.3.0', extra: { commit: null } })).toBe('1.3.0');
    expect(surumYazisi({ version: '1.3.0', extra: { commit: 'bilinmiyor' } })).toBe('1.3.0');
    expect(surumYazisi(null)).toBe('?');
  });
});
