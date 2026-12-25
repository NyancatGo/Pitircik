# Pıtırcık proje incelemesi · 19 Aralık 2026

İncelenen sürüm `main` dalında `6c0348c`, robot 2.3, Android 1.3.0 (6). İnceleme kaynak kodunu, testleri, çalıştırma araçlarını, belgeleri, APK özetini ve dağıtım iş akışını kapsıyor. Kişisel kayıtlar, anahtarlar ve üretilmiş derleme klasörleri inceleme dışında tutuldu.

## Karar

Örnek mod ve bulanık mantık gösterimi için yazılım temeli güçlü. Canlı gösterim öncesinde gerçek kart ve telefonla prova gerekiyor. Günlük kullanımda ilk öncelik, yapılacakların yanlış silinmesini ve alarmın robotta kurulu olduğuna dair hatalı bildirimi gidermek.

## Sistem nasıl çalışıyor?

| Katman | Sorumluluk | Bağlantı kesilirse |
|---|---|---|
| [ESP32-S3](../../firmware/pitircik_ana/pitircik_ana.ino#L5739) | FreeRTOS görevleri arayüzü, ağı ve ses efektlerini yönetiyor. Komutlar ve olaylar kuyruklarla aktarılıyor. | Sensörler, gözler, hazır sesler ve yerel hesap çalışıyor. Kart açık kaldığı sürece o anki alarm yuvası kullanılabiliyor. |
| [Python köprüsü](../../kopru/pitircik_kopru.py#L2190) | Ses tanıma, araç seçimi, yanıt, parçalı ses üretimi ve günlükler. Alarmlar SQLite, görevler JSON, konuşmalar JSONL biçiminde tutuluyor. | Köprü kapanınca mobil kontrol ve yeni alarm aktarımı duruyor. Yeniden başlatmada bellekteki komutlar ve teslim sonuçları kayboluyor. |
| [Telefon API’si](../../kopru/uygulama_api.py#L379) | Robotun periyodik durum mesajıyla ölçüm alıyor, sıradaki komutu döndürüyor. Robot sonraki mesajda işlem kimliği ve sonucu bildiriyor. | Onay alınamazsa işlemin gerçekleşip gerçekleşmediği belirsiz kalabiliyor. |
| [Expo 58 uygulaması](../../mobil/src/baglanti/BaglantiContext.tsx) | Eşleştirme, durum takibi, sohbet, asistan, ayarlar ve sunum. Örnek modda yerel veri kullanıyor. | Simülasyon telefonda çalışıyor. Gerçek kontrol köprüye bağlı. |

[Telefonun hesaplama motorunda](../../mobil/src/bulanik/motor.ts#L27) ve [kartta](../../firmware/pitircik_ana/pitircik_ana.ino#L484) üç giriş, iki çıkış, 15 üyelik kümesi ve 12 kural yer alıyor. Üyelik köşeleri ve kural tanımları uyumlu görünüyor. İki ayrı uygulamanın ileride ayrışmasını önlemek için README’deki 990 örneklik karşılaştırmayı tekrarlanabilir bir test olarak depoya eklemek yararlı olur. Bu incelemede o karşılaştırma yeniden çalıştırılmadı.

## Öncelikli bulgular

### 1. Telefonda seçilenden farklı bir görev silinebiliyor · Yüksek

Geçici listede A, B, C oluşturuldu. Telefon B’yi 2 numarayla gösterirken başka bir işlem A’yı tamamladı. Eski listeden gelen 2 numaralı tamamlama işlemi C’yi sildi. Bu durum sesli komut ile telefon birlikte kullanılırken oluşabilir. Dosya kilidi yazma işlemlerini sıralıyor fakat seçimin kimliğini korumuyor.

[Liste numarası](../../kopru/asistan_araclari.py#L689) her okumada yeniden hesaplanıyor. [Mobil silme isteği](../../mobil/src/api/istemci.ts#L235) yalnızca numarayı gönderiyor. [Köprü](../../kopru/uygulama_api.py#L746) bu numarayı güncel listeye uyguluyor.

**Öneri** Her maddeye kalıcı kimlik verin. Eski kayıtları bir kez dönüştürün. Telefon kimlikle işlem yapsın. Sesli sıra numarası o anki liste üzerinden çözülebilir. Aynı senaryoda B tamamlanmalı veya kullanıcıdan listeyi yenilemesi istenmeli. C korunmalı.

### 2. Tek alarm yuvası için iki kurulum onayı gösteriliyor · Yüksek

Saat 08.55’te önce 10.00 alarmı kurulup onaylandı. Sonra 09.00 alarmı eklendi ve robotun yalnızca 09.00 olayını bildirdiği durum taklit edildi. SQLite listesinde iki satır da `kuruldu` kaldı. [Telefon](../../mobil/src/components/AlarmKarti.tsx#L13) ikisini de “Robotta kurulu” olarak gösteriyor. Bu sırada bilgisayar kapanırsa 10.00 alarmını karta yeniden aktaracak köprü kalmaz.

[Köprü](../../kopru/alarmlar.py#L176) yeni onayı işliyor ancak önceki yuvanın durumunu geri almıyor. [Kart](../../firmware/pitircik_ana/pitircik_ana.ino#L2188) tek olay saklıyor. Kart yeniden açıldığında son denenen olay okunuyor, gelecekteki alarmın kendisi geri yüklenmiyor.

**Öneri** Her durum mesajında kurulu kayıtları robotun bildirdiği olayla eşleştirin. Yuvadan çıkan gelecekteki alarmı yeniden beklemeye alın. İptal, geç gelen çalma onayı ve kartın yeniden başlaması için ayrı testler ekleyin. Aynı anda en fazla bir kayıt robotta kurulu görünmeli.

### 3. Uzun Türkçe soru sessizce kısalıyor · Orta

Telefon/sohbet.tsx#L272) 200 karakter kabul ediyor. [Köprü](../../kopru/uygulama_api.py#L561) komut önekiyle birlikte 255 UTF-8 baytına kesiyor. Örneğin 200 adet “ş” harfinden yalnızca 125’i iletilebiliyor. Son sözcüklerin kaybı sorunun anlamını değiştirebilir.

**Öneri** Telefon kalan bayt sayısını göstersin. Köprü sınırı aşan istekleri açıklayıcı hatayla reddetsin. 250 ve 251 baytlık soru metinlerini, Türkçe harfleri ve emojileri test edin.

### 4. Günlük istek sınırı dosya hatasında güvenilirliğini kaybediyor · Orta

[Sayaç](../../kopru/pitircik_kopru.py#L1710) yazma hatasını sessizce geçip isteğe izin veriyor. Kayıt dizini yazılamadığında sonraki istekler aynı eski sayıya göre değerlendirilebilir. Dosyanın üzerine doğrudan yazılması kesinti sonrası sayaç kaybına da yol açabilir.

**Öneri** Sayacı SQLite işlemiyle veya geçici dosya ve atomik değiştirmeyle kaydedin. Kalıcı kayıt başarısızsa bunu görünür kılın ve en azından süreç içinde saymaya devam edin. Yazma hatasını taklit eden test ekleyin.

## Dağıtım ve bakım

- [APK iş akışı](../../.github/workflows/apk.yml) mobil değişikliklerinde derleme ve ön sürüm yayını yapıyor. Yayın öncesinde TypeScript, ESLint ve Jest çalıştırılmıyor. Köprü ve firmware değişiklikleri için ayrı bir doğrulama iş akışı yok. Önce testleri zorunlu hale getirin.
- [Android ayarları](../../mobil/app.json) ARM64 ile sınırlı. README’deki APK ders gösterimi için debug sertifikalı. Mevcut paket doğrulaması yalnızca kayıtlı dosya özetiyle karşılaştırmadır. Yeniden derleme veya imza doğrulaması yapılmadı.
- [Python bağımlılıkları](../../kopru/requirements.txt) alt sınırlarla tanımlı. Çalışan sürümleri kilitlemek farklı bilgisayarlarda aynı kurulumu tekrarlamayı kolaylaştırır. Mobilde kilit dosyası mevcut, ancak bazı test ve geliştirme paketleri iki bağımlılık bölümünde de yer alıyor.
- Firmware ana dosyası 5.850, köprü ana dosyası 2.523 satır. İlk ayrıştırma adayları alarm yönetimi, komut teslimi ve ses üretimi. Bu değişiklikleri davranış testlerinden sonra yapmak daha güvenli.
- Başlangıçta değişmiş görünen 96 dosyanın farkı yalnızca CRLF/LF kaynaklıydı. Git’in satır sonu politikasını proje düzeyinde tanımlamak yararlı olur. Yerel SHA256.txt dosyasında CR karakterini doğrulama sırasında ayıklamak gerekti.

## Bu incelemede çalıştırılan kontroller

macOS üzerinde geçici kopyada Python 3.11.18 ve Node 26.15.1 kullanıldı. Mobil bağımlılıklar kilit dosyasından kuruldu, kurulum betikleri devre dışı bırakıldı. Canlı servis çağrısı gerektiren mobil test kapalı tutuldu.

| Kontrol | Sonuç |
|---|---|
| Köprü, sahte OpenAI istemcisiyle çevrimdışı | 560/560 |
| Yeni sürüm protokolü ve alarmlar | 9/9 |
| Asistan araçları | 57/57 |
| Dayanıklılık aracının sahte sunucu testleri | 28/28 |
| C++ alkış algılama, sentetik ses | 11/11 |
| Jest | 45 başarılı, 1 canlı test atlandı |
| TypeScript ve ESLint | Hata bildirilmedi |
| ARM64 APK | SHA-256 kayıtla eşleşti |

Dört bulgu ayrı, geçici verilerle yeniden üretildi. Soru testinde Flask 200 döndürdü ve robot paketinde 125 harf vardı. Günlük sınır 1 olarak ayarlanıp sayaç dosyası yerine yazılamayan bir dizin verildiğinde art arda iki isteğe de izin çıktı. Bu senaryolar yukarıdaki test sayılarına dahil değil.

Mobil motoru doğrudan çalıştırdığımda sallanma 0,20 g ve ilgisizlik 20 sn iken sevilme 4 için mutluluk ve enerji 73,35 çıktı. Sevilme 8 olduğunda değerler sırasıyla 84,44 ve 78,20 oldu. İki örnek de sunum metniyle uyumlu.

## Sonraki doğrulama sırası

1. Dört bulguya regresyon testi ekleyin ve önce görev kimliği ile alarm durumunu düzeltin.
2. Kartı README’deki hedefle derleyin. Açılışta görev ve kuyruk oluşturma sonuçlarını kontrol edin. [Başlangıç kodunda](../../firmware/pitircik_ana/pitircik_ana.ino#L5777) bazı kuyrukların ve üç ana görevin oluşturulma sonuçları kontrol edilmiyor. Bu risk donanımda gözlenmedi.
3. Fiziksel telefonda APK kurulumu, QR eşleştirme, komut onayı ve bağlantı kopup geri geldiğinde ekranın toparlanmasını deneyin.
4. T8 sesli soru ve T15 uzun süreli çalışma denemelerini gerçek kartla tamamlayın. İlk ses gecikmesini, başarısız komutları, yeniden başlamaları ve boş belleğin zaman içindeki değişimini kaydedin.

Bu ortamda Arduino CLI bulunmadığından tam ESP32 derlemesi yapılmadı. Android APK yeniden üretilmedi. Fiziksel telefon, kart, Windows ses yedeği ve gerçek çevrimiçi sohbet uçtan uca doğrulanmadı.
