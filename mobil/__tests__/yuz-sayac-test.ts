import { boslukYuzu, yuzModeli } from '@/src/components/yuzModel';
import { sayaclariAyristir } from '@/src/veri/sayaclar';
import { sayacKalanSaniye, sayacYazisi, ornekDurum } from '@/src/veri/ornek';
import { duyguYazisi, ROBOT_DURUMLARI } from '@/src/types/robot';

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

test('köprünün duygu adları ekranda Türkçe yazılır', () => {
  expect(['mutlu', 'uzgun', 'saskin', 'notr'].map(duyguYazisi)).toEqual(['Mutlu', 'Üzgün', 'Şaşkın', 'Sakin']);
  expect(duyguYazisi('bilinmiyor')).toBe('');
});

test('tüm robot durumları kendi yüz modeline eşlenir', () => {
  const modeller = ROBOT_DURUMLARI.map((durum) => yuzModeli(durum, true));
  modeller.forEach((model, n) => {
    expect(model.stil).toBe(ROBOT_DURUMLARI[n].toLowerCase());
  });
  const imzalar = new Set(modeller.map((model) => JSON.stringify(model)));
  expect(imzalar.size).toBe(ROBOT_DURUMLARI.length);
});

test('konuşma ağzı açar, ulaşılamayan robot çevrimdışı yüze düşer', () => {
  expect(yuzModeli('HAPPY', true).mutluYay).toBe(true);
  expect(yuzModeli('DIZZY', true).spiral).toBe(true);
  expect(yuzModeli('SLEEPY', true).uyku).toBe(true);
  const konusma = yuzModeli('TALKING', true);
  expect(konusma.stil).toBe('talking');
  expect(konusma.konusuyor).toBe(true);
  for (const durum of ROBOT_DURUMLARI) {
    if (durum !== 'TALKING') expect(yuzModeli(durum, true).konusuyor).toBe(false);
    const kapali = yuzModeli(durum, false);
    expect(kapali.stil).toBe('offline');
    expect(kapali.konusuyor).toBe(false);
  }
  expect(yuzModeli(undefined, false).stil).toBe('offline');
});

test('boşta yüz robotun mutluluk eşiğiyle aynı', () => {
  expect(boslukYuzu(80, 70)?.stil).toBe('happy');
  expect(boslukYuzu(20, 80)?.stil).toBe('sad');
  expect(boslukYuzu(50, 20)?.stil).toBe('sad');
  expect(boslukYuzu(50, 80)).toBeNull();
  expect(yuzModeli('IDLE', true).stil).toBe('idle');
});

test('örnek veri bütün yüzleri dolaşır', () => {
  expect(ornekDurum(0).robot.durum).toBe('IDLE');
  expect(ornekDurum(ROBOT_DURUMLARI.length).robot.durum).toBe('IDLE');
  expect(new Set(ROBOT_DURUMLARI.map((_, n) => ornekDurum(n).robot.durum)).size).toBe(ROBOT_DURUMLARI.length);
});
