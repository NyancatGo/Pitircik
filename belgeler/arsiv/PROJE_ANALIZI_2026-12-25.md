# Pıtırcık proje incelemesi · 25 Aralık 2026

İncelenen sürüm: `main-pb02fn` dalında `34b87a5` ve commit edilmemiş `kisayol.py` değişikliği. Robot 2.5.1, uygulama 1.5.0. Kodu Gemini Neon High 9 parçaya bölünerek okudu, bulgular kodda ve çalıştırılarak denetlendi. Fiziksel robota, telefona ve ücretli OpenAI çağrısına dokunulmadı.

**Kanıt sütunu:** *Çalıştırıldı* = hata, projenin gerçek koduyla sahte veride ya da sanal kartta görüldü. *Okundu* = yalnız kodda görüldü.

> **Sonradan:** 1–9 ve 12–14 numaralı hatalar 2.5.2 ve 1.5.1'de düzeltildi, GitHub ve belge bölümündekilerin çoğu da. 10 ve 11 (kısayollar) açık.

## Karar

Proje sağlam. Testler temiz, bulanık mantık üç yerde de aynı ve README'deki sayılar doğru. Tarihi olan tek iş ses modeli: OpenAI `gpt-4o-mini-tts` modelini **6 Ocak 2027**'de kapatıyor.

## Tarihli iş: ses modeli

- Köprü, model kapanınca `gpt-realtime-2.1-mini`'ye kendiliğinden geçiyor (pitircik_kopru.py). Hesabın bu modele erişimi var (25 Aralık'ta ücretsiz sorguyla bakıldı).
- Yeni yol yalnız 10 Aralık'ta bir kez canlı denendi ve ses 4,75 saniyede geldi. Bugünkü yolda ses üretiminin medyanı 1,5 saniye (24 Aralık, 89 soru). Tek ölçüm olduğu için kesin değil, ama robotun belirgin yavaşlaması beklenebilir.
- Robotta gerçek sesle denenmedi. Denemek için köprü `PITIRCIK_TTS_SAGLAYICI=realtime` ile açılır.
- Hazır cümleleri üreten `araclar/pitircik_cumleler.py` de eski modeli kullanıyor; o tarihten sonra `--openai` ile çalışmaz.
- Yedek modellerin tarihleri de var: `gpt-4o-mini-transcribe` 26 Şubat 2027, `gpt-5.4-nano` 1 Nisan 2027 (önceki raporlardan, bugün yeniden bakılmadı).

## Testler

| Ne | Sonuç |
|:---|:---|
| Köprü | 561/561, protokol 48/48, karakter 18/18, asistan araçları 57/57 |
| Robotun gerçek yazılımı, sanal kartta | 57/57 |
| Sanal robot, dayanıklılık aracı | 13/13, 28/28 |
| Alkış, ses ve duruş algılama (C++) | 30/30 |
| Telefon | 116/116, TypeScript ve ESLint temiz, `npm audit` 0 açık |
| Masaüstü kısayolları | 16/16 |
| Wi-Fi penceresi | **37/40**, aşağıda 8. bulgu |
| Kart derlemesi | Geçti, alanın %83'ü dolu, 3 zararsız uyarı |

Bulanık mantık ayrıca bağımsız bir hesapla sınandı: 73,3 / 73,3, 84,4 / 78,2, 29,2 / 50 ve en büyük sıçrama 3,41 doğru. Hiçbir kuralın çalışmadığı bir girdi yok.

## Doğrulanan hatalar

| # | Kullanıcı ne görür? | Yer | Kanıt |
|:---:|:---|:---|:---|
| 1 | **Alarm kuruluyor ama robot "bulamadım, tekrar sor" diyor.** Araç çalıştıktan sonra internet ya da model düşerse oluyor. Aynı şey sayaçta da geçerli, tekrar soran kişi ikinci sayacı kurar. | pitircik_kopru.py | Çalıştırıldı |
| 2 | **Aynı saate ikinci alarmın mesajı kayboluyor.** 08:00 alarmı varken "8'de ilacımı hatırlat" denirse robot "tamam" der, sabah eski cümleyi okur. | alarmlar.py | Çalıştırıldı |
| 3 | **Buton 2 ekranında kurallar kesiliyor.** 7 kural çalışınca `R12` yerine `R` yazıyor. Satır 21 harfte kesiliyor. | pitircik_ana.ino | Sanal kartta |
| 4 | **Uyuyan robot telefondan melodi çalmıyor**, "uygulayamadı" diyor. Oyun aynı durumda çalışıyor. | pitircik_ana.ino | Sanal kartta |
| 5 | **Esneme animasyonu hiç görünmüyor.** Klip boyunca `> <` gözlerin yerine üzgün konuşma yüzü çiziliyor. | pitircik_ana.ino | Sanal kartta |
| 6 | **`/soyle` sesi alamazsa ekranda yazdığın metin yerine "Hatirlatma" çıkıyor**, daha önce sayaç çaldıysa onun metni. | pitircik_ana.ino | Sanal kartta |
| 7 | **Uzun Türkçe hatırlatma sesli okunmayabiliyor.** Robot metni 199 baytta kesiyor, kesik "ş" ya da "ğ"ye denk gelirse köprü 400 veriyor. 170 harflik rastgele metinlerin 63/400'ünde oldu; kısa mesajlarda olmaz. | pitircik_ana.ino | Sanal kartta |
| 8 | **Wi-Fi penceresinin 3 testi Windows'ta kalıyor.** Ürün hatası değil: test, "Baran'ın telefonu" adını komut satırından verirken "ı" bozuluyor. Türkçe harfsiz adla hepsi geçti. | test_wifi_arayuzu.py | Çalıştırıldı |
| 9 | **Seri port başka programda açıkken geçiş denenirse çalışan robot köprüden düşüyor.** `robot_agi.txt` port açılmadan siliniyor. Laptop hotspot'una geçişte görüldü. | wifi_arayuzu.py | Çalıştırıldı |
| 10 | **"Telefon 2" kısayolu şifreli ama geniş bir ağda (yurt, kafe) robotu taşıyor**, köprü o ağı kabul etmediği için robot bağlanamıyor. Commit edilmemiş kodda; `kopru_kabul_eder` denetimi eksik. | kisayol.py | Çalıştırıldı |
| 11 | **Windows konum izni kapalıysa kısayol "Telefonunun hotspot'u kapalı" diyor.** Asıl neden söylenmiyor. | kisayol.py | Çalıştırıldı |
| 12 | **Yapılacaklar dosyası bir an okunamazsa liste siliniyor**, yalnız yeni madde kalıyor. Eşleştirme anahtarında da aynı desen var, telefon eşleşmesi düşer. Nadir. | asistan_araclari.py, uygulama_api.py | Çalıştırıldı |
| 13 | **`round(10/3,2)` 3,33 yerine 3 veriyor.** Virgülden sonra boşluk varsa doğru. | asistan_araclari.py | Çalıştırıldı |
| 14 | **Telefonda yanlış QR okutunca "Beklenmeyen bir hata oluştu" yazıyor.** Hazır açıklama ("QR kod Pıtırcık eşleştirmesi değil") gösterilmiyor. Elle yazılan bozuk adreste de öyle. | istemci.ts | Okundu |

Bilinen ve hâlâ açık olanlar: Ayarlar'daki mutluluk grafiği yaklaşık 50 noktadan sonra taşıyor, Wi-Fi penceresindeki "köprüyü başlat" düğmesi bu laptopta açmıyor.

## GitHub

- **Depo herkese açık.** README ise "depoya erişimi olan GitHub hesabınla" diyor. Açık olması istenmiyorsa ayardan kapatılmalı, isteniyorsa cümle düzeltilmeli.
- 158 commit'in tamamında OpenAI, Google, GitHub, AWS anahtarı ya da özel anahtar kalıbı bulunmadı (büyük ses dosyaları hariç).
- `main` 6 commit geride: Wi-Fi penceresi, kısayollar ve hızlı OpenAI bağlantısı yalnız `main-pb02fn` dalında, PR'ı yok.
- `main` ve `main-pb02fn` dışındaki 10 uzak dalın bütün commit'leri `main`'de var, silinebilir.
- Son 9 APK derlemesi başarılı. Akış eski sürümü silip yenisini koyuyor; arada hata olursa indirme bağlantısı boşa düşer (apk.yml).
- Testleri çalıştıran bir iş akışı yok.

## Belgelerde yanlış kalanlar

- mobil/README.md hâlâ 1.4.1'i indirtiyor.
- README.md 45. satır: butonsuz dinleme varsayılan açıkmış gibi yazıyor. Varsayılan kapalı, `/sohbet ac` gerekir.
- DEMO_SENARYOSU.md 32. satır: gece kısılan ses `/ses 85` ile düzelmez, `/gece kapa` gerekir.
- README_TAKIM.md 5. bölüm: `/mimik`, `/tanit` ve `/robotanahtar` tam listede yok.

## Elenen iddialar

- "Bağlantı koparsa ses dosyası ikinci denemede boş gider": yanlış. Gerçek köprü koduyla denendi, ses eksiksiz gitti.
- "Araya erken alarm girince eski alarm takılır": alarm yine çalıyor, yalnız telefondaki durum yazısı geç düzeliyor.
- Alkış algılamanın 24 gün kesintisiz çalışınca durması ve açılıştaki milisaniyelik düğme yarışı: kodda mümkün, pratikte beklenmez.

## Şüphe olarak kalanlar

- `robot_eslestir.py` portu açarken kartı yeniden başlatıp komutu kaçırabilir. Robotla denenmeden bilinmez.
- İmzalı robot anahtarı yanlışsa Wi-Fi penceresi yine de "Bağlandı!" diyebilir. İmza bu kurulumda kullanılmıyor.

## Bakılmayanlar

- Telefon bölümünde Neon'un kotası doldu. Bağlantı, nabız, API, mikrofon, eşleştirme, bağlantı ve ayarlar kodu ayrıca okundu; Asistan, Kumanda, Sunum, Beyin ve Deney ekranları ile animasyonlar yalnız testlerle sınandı.
- Gerçek ses, radyo, pil ve bellek davranışı ancak fiziksel robotta görülür.
