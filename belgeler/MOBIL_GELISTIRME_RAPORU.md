# Mobil geliştirme raporu

17 Aralık 2026. Çalışma mobil uygulamadadır. Firmware’e yazılmadı, karta yükleme yapılmadı, OpenAI çağrılmadı, anahtarlar ve kayıtlı eşleşme değiştirilmedi. Köprüde kod değişikliği yoktur. Mevcut commit edilmemiş dosyalara dokunulmadı.

## Son kontrol ve düzeltmeler

- Beyin, bir ölçümü dondururken sensörleri, sonuçları, zamanı ve etkin kuralları birlikte saklar. Simülasyon üstten açılır. Beş üyelik grafiği kesişen eğrileri ve o noktadaki üyelik derecelerini gösterir.
- Kumandada altı yüz robota gönderilebilir. Dinliyor ve Düşünüyor yalnız telefonda 2,2 saniyelik önizlemelerdir. Gerçek konuşma sırasında kumanda ve hızlı eylemler çakışan işlemleri kapatır.
- Sunumda sekiz hızlı işlem iki sütunda yer alır. Teknik ayrıntılar isteğe bağlı açılır. Komutun reddedilmesi, köprünün erişilebilirliğinden ayrı izlenir.
- Bilgisayarda eFLL ile karşılaştırılan 990 girdinin tamamında maske uydu. Dört ondalıkla kaydedilen referans çıktılarla en büyük mutlak fark 0,0001 puanın altında kaldı.
- TypeScript ve ESLint temiz. 45 test geçti. Canlı API testi atlandı. Tarayıcıda örnek mod ve sahte köprü ile dondurma, önizleme, komut reddi, bağlantı kaybı ve geri dönüş kontrol edildi. Gerçek robot ve telefon bu kontrole katılmadı.

## Android teslimi

- **1.3.0 (6)** · Android 7 ve üzeri, ARM64. [APK, SHA-256 ve görsel sunum rehberi](../ciktilar/mobil-1.3.0/).
- Gradle release derlemesi JDK 17, NDK 28.2.13676358 ve `mobil/windows-ndk.gradle` ile tamamlandı. 34 uygulama kaynak dosyası derleme kopyasıyla birebir aynı.
- APK imzası önceki yerel paketin Android debug sertifikasıyla eşleşti. Paket hizalaması ve içindeki uygulama paketinin SHA-256 özeti doğrulandı.
- Fiziksel telefonda kurulum ve gerçek robotla canlı kullanım doğrulanmadı.

## İlk geliştirme turunun kayıtları

Aşağıdaki ilk tur notları o aşamadaki durumu anlatır. Güncel işleyiş yukarıda açıklanmıştır.

### Tasarım kararı

Mevcut palet sıcak mürekkep ve amber. Yeni ekranlar aynı belirteçleri kullanır. Ana sahnedeki mor halkalar kaldırıldı. Açık ve koyu tema aynı yerleşimi paylaşır. Yüz plakası OLED gibi koyu kalır.

Dört sekme duruyor: Pıtırcık, Sohbet, Asistan, Ayarlar. Beyin, Kumanda, Sunum ve Durum ana ekrandan açılan yığın ekranlarıdır. Beşinci sekme eklenmedi. Yeni bağımlılık yok. İkonlar mevcut `expo-symbols` kümesinde kaldı.

## Yeni özellikler

- **Beyin** (`mobil/app/beyin.tsx`). Canlı sevilme, sallanma, ilgisizlik, mutluluk ve enerji. On iki kural Türkçe ve ateşlenenler vurgulu. Üç girdinin üyelik eğrisi, güncel değer işaretli. Köprünün tuttuğu ruh geçmişi varsa çizilir. Ayrı bir simülasyon bölümü kaydırıcılarla aynı motoru çalıştırır ve açıkça “robota gitmez” der. “Robotta hesaplat” mevcut `/bulanik` komutunu onaylı gönderir.
- **Kumanda** (`mobil/app/kumanda.tsx`). Sekiz yüz, söyletme, soru, ses, nefes, çevrimdışı, dört melodi, zar, yazı-tura, taş. Dinlerken, düşünürken ve konuşurken çakışan komutlar kapanır. Başarı metni robot onayı gelince yazılır.
- **Sunum** (`mobil/app/sunum.tsx`). Telefon–köprü, robot–köprü ve OpenAI ayrı satırlardır. Sinyal, ses, yazılım, sohbet, son yanıt, sıcaklık ve bellek nabızda varsa gösterilir. Hızlı ders işlemleri ve beyin kısayolu vardır. Sunum profili (`/demo`) uygulamadan önce sesi 85’e alacağını, uyku süresini 60 saniye yapacağını, sohbeti açacağını, hafızayı ve sayaçları sileceğini söyler.
- **Durum** (`mobil/app/teknik.tsx`). RSSI, çalışma süresi, bellek, sürümler, son görülme, günlük soru, ilk ses ortalaması, medyan, p90, duygu dağılımı ve ruh geçmişi. Alan yoksa “Yok” veya “Ölçüm yok” yazar. Ayrı STT, LLM ve TTS süreleri durum uçunda olmadığı için uydurulmaz. Sohbet balonunda bu üç süre, kayıtta varsa, o turun yanında görünür.

## Nabız ve bağlantı

`durumSec` artık sevilme (`s`), sallanma (`h`, yüzde bir), ilgisizlik (`i`), kural maskesi ve yazılım sürümü değişince yeni nesneyi alır. Yığın, çalışma süresi ve RSSI her saniye değiştiği için durum nesnesini yenilemez. Bunlar `CanliOlcum` olarak Durum ekranına gider. Böylece sekmeler her nabızda baştan çizilmez, sensörler de ilk değerde donmaz.

Geçersiz eşleştirme anahtarı tek nabızda çevrimiçi rozetini düşürür. Üç ardışık zaman aşımı eşiği duruyor.

Sohbette ikinci dokunuş kilitlenir. Bekleyen balon, sohbet sürümü artıp aynı soru geçmişe düşmeden kaybolmaz. Hatalı gönderimde metin kutuda kalır ve “Yeniden dene” çıkar. Belirsiz zaman aşımında otomatik tekrar yoktur. Eşleşme varken robot yoksa boş ekran “Pıtırcık çevrimdışı” der.

Alarm listesi düzeldikten sonra eski kırmızı hata silinir.

## Bulanık motor

`mobil/src/bulanik/motor.ts` firmware `initFuzzy` köşelerini ve on iki kuralı kullanır. Ve en küçük, veya en büyük, kırpma en küçük, birleşim en büyük, durulaştırma 0,05 adımlı alan merkezidir. Maske bit 1–12’dedir. R12 = 4096, geçerli bitler 8190’ın içindedir.

Bu, eFLL’nin çokgen alan merkeziyle aynı denklem ailesidir. Karttan okunmuş `/bulanik` çıktısıyla nokta nokta karşılaştırılmadı. Testler omuz üyeliklerini, sert sallamada düşüşü ve sınır kırpmayı doğrular. Tek “çok sevilmiş, sakin, yeni ilgi” durumunda mutluluk 80 ile 90 arasındadır. Ekrandaki simülasyon bu motoru gösterir. Robotun nabız maskesi ile hesap uyuşmazsa ekran bunu yazar, sayıyı örtmez.

Örnek moddaki mutluluk ve enerji artık bu motordan gelir. Örnek mod etiketlidir. Canlı nabızda eksik alan uydurulmaz.

## Yüz

Yerel yüzde göz kırpma, dinlerken hafif büyüme ve baş dönmesinde sallanma Reanimated ile sürer. Web yüzü kırpmayı yükseklik ile yapar. İfadeler firmware eşiklerini kullanmaya devam eder: boşta M>65 mutlu, M<35 veya E<35 yorgun.

## Değişen dosyalar

- `mobil/app/_layout.tsx`
- `mobil/app/(tabs)/index.tsx`
- `mobil/app/(tabs)/sohbet.tsx`
- `mobil/app/beyin.tsx` (yeni)
- `mobil/app/kumanda.tsx` (yeni)
- `mobil/app/sunum.tsx` (yeni)
- `mobil/app/teknik.tsx` (yeni)
- `mobil/src/bulanik/motor.ts` (yeni)
- `mobil/src/bulanik/grafik.tsx` (yeni)
- `mobil/src/bilesen/useRobotKomut.ts` (yeni)
- `mobil/src/baglanti/nabiz.ts`
- `mobil/src/baglanti/BaglantiContext.tsx`
- `mobil/src/components/RobotYuzu.tsx`
- `mobil/src/components/RobotYuzu.native.tsx`
- `mobil/src/components/AlarmKarti.tsx`
- `mobil/src/veri/ornek.ts`
- `mobil/__tests__/nabiz-test.ts`
- `mobil/__tests__/bulanik-test.ts` (yeni)

## API

Yeni uç yok. Kumanda ve sunum mevcut `/uygulama/komut`, `/uygulama/soyle`, `/uygulama/sor`, `/uygulama/oyun` ve `/uygulama/melodi` uçlarını kullanır. Beyindeki “Robotta hesaplat” mevcut `bulanik` komutudur.

## İlk tur kontrolleri

| Kontrol | Sonuç |
|---|---|
| `npx tsc --noEmit` | Temiz |
| `npx expo lint` | Temiz (düzeltmelerden sonra) |
| `npx jest` | 42 testten 41 geçti, 1 canlı API testi atlandı |

Telefonda, emülatörde ve tarayıcıda ekran açılmadı. Ekran görüntüsü yoktur. Yerleşim bu raporda görsel olarak doğrulanmış sayılmaz.

## İlk derleme denemesi

Üretilmedi. `gradlew :app:assembleRelease` şu hatayla durdu: NDK `C:\Users\baran\tools\android-sdk\ndk\27.1.12297006` içinde `source.properties` yok. Mevcut APK dosyalarının üzerine yazılmadı.

## İlk turda bilinen sınırlar

- Asistan sekmesinin sayfa düzeni büyük ölçüde duruyor. Sayaç süresi görünür. Toplam süre nabızda olmadığı için sahte ilerleme halkası çizilmedi.
- Bulanık merkez, karttaki eFLL çokgeniyle birebir ölçülmedi.
- Yüz ile OLED aynı karede değil. Telefon nabız aralığında (yaklaşık 1 sn) durumu görür.
- Release imzası önceki gibi debug anahtarıdır. Bu çalışma onu değiştirmedi.
- Gerçek robota `/demo`, yüz, melodi ve `/bulanik` gönderilip onaylandığı bu oturumda görülmedi.

## Robotla doğrulanacaklar

1. Ana ekrandan Beyin’i aç. Dokununca sevilme ve maske değişiyor mu.
2. Simülasyonda “Robotta hesaplat” ile gönderilen üçlünün sonucunu seri monitörde karşılaştır. Bu işlem sensörleri ve MOD ekranını değiştirmez.
3. Kumandadan mutlu yüz ve bir melodi. Robot meşgulken tuşlar kapanıyor mu.
4. Sunum profilini ancak uyarıyı okuyarak uygula. Ses 85, sayaçlar boş, hafıza yeni mi.
5. Sohbetten bir soru. Balon, cevap düşünce kalkıyor mu. Duygu ve süre satırı geliyor mu.
6. Anahtarı bozup kaydet. Rozet çevrimdışı ve hata metni birlikte mi.
