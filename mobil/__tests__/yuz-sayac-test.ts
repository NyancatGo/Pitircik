import { yuzModeli } from '@/src/components/yuzModel';
import { sayaclariAyristir } from '@/src/veri/sayaclar';
import { sayacKalanSaniye, sayacYazisi, ornekDurum } from '@/src/veri/ornek';
import { ROBOT_DURUMLARI } from '@/src/types/robot';

test('sayaç ayrıştırma: pomodoro, zamanlayıcı ve hatırlatma', () => {
  expect(sayaclariAyristir('P=calisma,1200,1,4;Z=300;H=60')).toEqual([
    { tur: 'pomodoro', evre: 'calisma', kalan_sn: 1200, tur_no: 1, tur_sayisi: 4 },
    { tur: 'zamanlayici', kalan_sn: 300 },
    { tur: 'hatirlatma', kalan_sn: 60 },
  ]);
});

test('bozuk sayaç parçaları güvenle atlanır', () => {
  expect(sayaclariAyristir('P=bozuk,3,1,4;Z=-2;H=abc;X=10')).toEqual([]);
  expect(sayaclariAyristir(undefined)).toEqual([]);
  expect(sayaclariAyristir('P=mola,90,2,4')).toEqual([
    { tur: 'pomodoro', evre: 'mola', kalan_sn: 90, tur_no: 2, tur_sayisi: 4 },
  ]);
});

test('sayaç geri sayımı sıfırın altına inmez', () => {
  expect(sayacKalanSaniye(96, 2500)).toBe(94);
  expect(sayacKalanSaniye(1, 2500)).toBe(0);
  expect(sayacYazisi(754)).toBe('12:34');
});

test('tüm robot durumları yüz modeline eşlenir', () => {
  for (const durum of ROBOT_DURUMLARI) {
    const model = yuzModeli(durum, true);
    expect(model.stil).toBe(durum.toLowerCase());
  }
});

test('özel yüzler ve çevrimdışı durum', () => {
  expect(yuzModeli('HAPPY', true).mutluYay).toBe(true);
  expect(yuzModeli('DIZZY', true).spiral).toBe(true);
  expect(yuzModeli('SLEEPY', true).uyku).toBe(true);
  expect(yuzModeli('TALKING', true).stil).toBe('talking');
  expect(yuzModeli(undefined, false).stil).toBe('offline');
});

test('örnek veri bütün yüzleri dolaşır', () => {
  expect(ornekDurum(0).robot.durum).toBe('IDLE');
  expect(ornekDurum(ROBOT_DURUMLARI.length).robot.durum).toBe('IDLE');
  expect(new Set(ROBOT_DURUMLARI.map((_, n) => ornekDurum(n).robot.durum)).size).toBe(ROBOT_DURUMLARI.length);
});
