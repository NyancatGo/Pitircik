# Pıtırcık yazılım incelemesi ve tamamlama planı

**9 Aralık 2026 · BTS421 robotik kodlama projesi**

## 24 Aralık sunum planı

Sunum tarihi **24 Aralık 2026**. Canlı demonun çekirdeği açılış, dokunma ve MOD ekranı, bas-konuş ve çevrimdışı hazır ses. Android ve çift alkış, gerçek cihaz provasında düzenli çalışırsa programa eklenir.

- **9–12 Aralık:** Birleşik sunum kopyasını çıkar. Testleri ve firmware derlemesini tamamla. Kart USB’de görülünce seri bağlantı, açılış ve ses zinciriyle başla.
- **13–17 Aralık:** Aynı yazılımla T8, 30 dakikalık T15 ve bağlantı kesintisi provasını tamamla. Bas-konuş, sensör tepkisi ve çevrimdışı cümleye öncelik ver.
- **18–20 Aralık:** Android eşleşmesi ve alkışın cihaz kabulünü kapat. 20 Aralık’ta demo akışına girecek özellikleri sabitle.
- **21–23 Aralık:** En fazla 8 dakikalık iki tam prova yap. Kullanılacak yazılım sürümünü sabitle. Bir provada internet kesintisini canlandır.

**9 Aralık ilerleme:** Ayrı `sunum-24-aralik` çalışma kopyasında robot ve mobil değişiklikleri `09ae73e` commit’inde toplandı. Firmware **%82 flash** ile derlendi. Köprü 409/409, asistan araçları 45/45, dayanıklılık aracı 23/23 ve alkış 11/11 geçti. Mobilde 20 Jest testi, tip kontrolü, genel lint ve yerel Android paket çıktısı başarılı. Bir sonraki kabul USB seri bağlantısından başlayacak.

**9 Aralık yükleme öncesi cihaz kontrolü:** ESP32-S3, COM5’te görüldü. İlk seri yazmalar Windows semafor zaman aşımına düştü. Flash’a yazmadan yapılan esptool çip sorgusu ve yeniden başlatma sonrasında `/durum` **50/50** yanıt verdi. Ortalama **33 ms**, en uzun **63 ms**. Kart OLED, MPU, mikrofon ve I²S amfi başlangıcını başarılı bildirdi. Wi-Fi ve köprü kapalıyken firmware bir hazır yanıtı çaldı ve kullanıcı cümleyi hoparlörden duyduğunu doğruladı.

**9 Aralık sunum sürümü yüklendi:** `09ae73e` derlemesi COM5 üzerinden yüklendi ve flash doğrulaması başarılı oldu. Kullanıcının istediği ses seviyesi **65** olarak ayarlandı ve yeniden başlatmadan sonra kart yine **65** bildirdi. Yeni firmware’de açılış sırasında OLED, MPU, mikrofon ve I²S amfi başlangıcı başarılı. Seri kabul **50/50**, ortalama **35 ms**, en uzun **63 ms**. Wi-Fi ve köprü kapalıydı. T8, 30 dakikalık T15 ve telefon kabulü açık.

**9 Aralık ağ kontrolü:** ESP32 Windows Mobil Etkin Noktasına bağlandı ve sunum kopyasındaki Flask köprüsünden gerçek `POST /robot/nabiz` istekleri HTTP 200 aldı. Yerel `/ping` OpenAI istemcisinin hazır olduğunu bildirdi.

**9 Aralık ilk canlı T8 denemesi:** `09ae73e` sürümü, “Merhaba Pıtırcık” cümlesini doğru yazıya çevirdi ve kullanıcı robotun sesli cevabını duydu. `/ask` ve ilk ses segmenti HTTP 200. Köprü ilk sesi **10,40 sn**’de hazırladı. STT **3,80 sn**, LLM **3,81 sn**, TTS toplamı **3,48 sn**. Bu denemede 4 saniye hedefi aşılmış durumda. Hoparlörden duyulma anı kronometreyle ölçülmedi. 10 soruluk T8 serisi tamamlanacak.

**9 Aralık mobil ayar onayı:** `c5f4d6b` commit’inde köprü gerçek durum paketlerine sıra numarası ekliyor. Mobilde ses, uyku ve anahtar ayarları yeni nabızda görülünce doğrulanıyor. 3 saniyede onay gelmezse son bilinen ayar gösteriliyor ve kullanıcıya bilgi veriliyor. Köprü **411/411**, mobil Jest **23/23**, tip kontrolü, lint ve Android paket çıktısı geçti. Çalışan robotun durumu, ses seviyesi **65** ve sohbet/istatistik uçları mevcut köprüden canlı okundu. Yeni ayar-onay akışının telefonla canlı testi açık.

**9 Aralık tam T15 koşusu (18.31–19.01): Geçmedi.** `09ae73e` firmware’iyle 30 dakika ve 180 durum örneği tamamlandı. Yeniden başlama yok. Başlangıç/en düşük/son boş heap **192.504 / 192.312 / 192.440 bayt**. 180 örneğin tamamı aracın erişim eşiğinin içindeydi. En eski durum paketi **15,6 sn**. Köprü 15 soruyu kabul etti, **11/15** planlı soruyla eşleşen yanıt kaydedildi. İlk ses köprüde medyan **15,65 sn**, ortalama **14,39 sn**. Dört ara komut HTTP 200 aldı. Test sürerken kullanıcı isteğiyle ses **65’ten 15’e** indirildi.

USB seri kaydında bazı yazılı sorular, HTTP isteği gönderilmeden önce `HTTP -1 (connection refused)` hatası alıp hazır çevrimdışı yanıta düştü. Eski araç, eşleşmeyen beş konuşma kaydını da sayarak **16 yanıt ve yanlış PASS** yazdı. `a1668e3` commit’i yalnız testin kabul edilmiş sorularını eşleştiriyor. Aracın yerel testleri **24/24**. `51bdbda` bağlantı açma hatasında tek yeniden deneme ekliyor. Başlık ya da gövde gönderilmiş olabilecek durumlarda tekrar yapılmıyor. Firmware ESP32-S3 için **%82 flash** ile derlendi.

**9 Aralık bağlantı düzeltmesinin cihaz denemesi:** `51bdbda` firmware’i COM5 üzerinden yüklendi ve doğrulandı. Açılış sonrası robot Wi-Fi ve köprüye yeniden bağlandı. Ses **15** olarak kaldı. **195,4 saniyelik** kısa koşuda **3/3** planlı soru yanıtlandı. İki soruda ilk bağlantı kurulamadı. Seri kayıtta tekrar denemeleri ve devamında sesli yanıt görüldü. Yeniden başlama yok, erişim **%100**, ilk ses ortalaması **10,22 sn**. Yeni firmware ile tam 30 dakikalık T15 kabulü açık.

**9 Aralık mobil senkronizasyon:** `bed5041` commit’inde ana ekran ve Asistan sayaçta robotun kalan süresini aynı şekilde gösteriyor. Sohbet, yeni konuşma kaydıyla artan sürümü izliyor ve açık ekranda yenileniyor. Örnek sohbet ve canlı sohbet ayrı tutuluyor. Tip kontrolü ve lint başarılı. Köprü **412/412**, mobil Jest **24/24**. Güncellenen köprü yerelde başlatıldı ve canlı robot nabzı geldi. Sessiz canlı uyku ayarı kontrolünde **60→61→60** değerleri robot tarafından doğrulandı. Geçişler yaklaşık **1,9 sn** ve **6,0 sn** sürdü, ses **15** kaldı. 3 saniyelik mobil doğrulama hedefi ikinci geçişte aşıldı. Expo Go geliştirme sunucusu hotspot IP’sinde çalışıyor. Android manifesti ve 8,9 MB JavaScript paketi laptopta HTTP 200 ile alındı. Fiziksel Android açılışı ve uçtan uca eşleşme açık.

**9 Aralık OLED sayaç ekranı:** `530b195` commit’i, robot boştayken önce bitecek sayacı büyük geri sayım ve dolan bir çubukla gösteriyor. Pomodoro’nun çalışma/mola başlığı ve turu her fazda güncelleniyor. ESP32-S3 derlemesi başarılı (%82 flash). Yerel çizim senaryolarında saniye gösterimi, faz değişimi, birden çok sayaç, uzun süre ve milisaniye taşması doğrulandı. Kartta aktif dört turluk Pomodoro olduğundan yükleme ve fiziksel OLED doğrulaması bekliyor.

**9 Aralık sesli sayaç ekranı güncellemesi.** `14989e0` ile “Sayacı 20 saniye göster” görünümü geçici olarak açıyor. “Sayaç tam ekranda kalsın” görünümü sayaçlar bitene veya “Sayacı gizle” komutu gelene kadar açık tutuyor. Gizleme sırasında geri sayım sürüyor. Süre belirtilmediğinde geçici görünüm 10 saniye açık kalıyor. Birden çok aktif sayaçta önce bitecek olan gösteriliyor. Köprü kayıtlarında 20.08–20.28 arasında altı ekran komutu görüldü. Üçü sesli girişten geldi ve kayıtlar süreli, tam ekran ve gizleme eylemlerini içeriyor. Köprü 422/422 ve asistan araçları 45/45 geçti. Commit’in ESP32-S3 derlemesi %82 flash kullandı. Güncel köprü çalışıyor. Son kontrolde robot çevrimdışı ve USB seri port görünmüyor. Karttaki sürümün ve fiziksel ekranın doğrulaması açık.

**10 Aralık cihazsız doğrulama.** `81de963` ile soru, söyletme, ayar, sayaç ve oyun komutları aynı kimlikle onay gelene kadar yeniden teslim ediliyor. Robot aynı kimliği bir kez kuyruğa alıyor. Uygulama başarıyı robotun onayından sonra gösteriyor ve reddi ekrana yansıtıyor. Bir açılışa ait komutlar robot yeniden başlarsa iptal ediliyor. Uzun Türkçe sorular seri portun 255 bayt sınırına karakter kesmeden sığıyor. `1a25781` ile yeniden eşleşme eski bağlantının verisini temizliyor, örnek yapılacaklar ve istatistikler canlı veriden bağımsız çalışıyor. Alkış ve canlı yüz ayarları mobilde doğrulanabiliyor. `/demo` komutu boşta olan robotu sunum profiline alıyor. Taşınmış robot ve zekâ Git çalışma kopyalarının bağlantıları ile robotun ortak Python ve kayıt yolu onarıldı.

Yerel kanıtlar arasında **435/435 köprü**, **45/45 asistan**, **24/24 dayanıklılık aracı** ve **27/27 mobil birim testi** bulunuyor. Tip kontrolü, lint, Android Hermes paketlemesi ve ESP32-S3 derlemesi başarılı. Derleme **%82 flash**, **62.060 bayt global bellek** kullandı. Fiziksel mobil eşleşme, OLED, ses ve T8/T15 cihaz kabulü açık. Android kurulum paketi çalışması sürüyor.

**10 Aralık bağlantı ve SDK doğrulaması.** `a2e58ef` ile uzun sesli ve yazılı istek hazırlanırken uygulama robotun çalıştığını gösteriyor. Yeni gerçek nabız öncelikli, istek 30 saniyeden sonra bağlantıyı açık tutmuyor. Köprü **442/442** ve alkış DSP testi **11/11** geçti. TypeScript mobil istemci, gerçek bir yerel TCP köprüsü ve robot simülatörüyle sınandı. İlk teslimi düşürülen sayaç paketi ikinci teslimde aynı kimlikle bir kez işlendi. Sayaç durumu telefona döndü ve simüle edilen robot reddi istemcide göründü.

`4cce8ba` ile Expo SDK 58’in beklediği bağımlılık sürümleri ve Android paket kimliği tamamlandı. Expo Doctor **20/20**, tip kontrolü, lint ve **27/27 Jest** geçti. Üretim bağımlılık taramasında açık bulunmadı. Jest zincirindeki 20 orta seviye geliştirme uyarısı sürüyor. Güncellenen Metro `exp://` başlangıç bağlantısı ve Android manifestini HTTP 200 ile verdi. Commit’ten üretilen firmware `kayitlar/sunum_4cce8ba/firmware` altında hazır. Kart ve telefon son kontrolde bilgisayarda görünmüyordu.

`1a1344f` ile Android ve iOS eşleştirmesi adresi ve anahtarı tek SecureStore kaydına yazıyor. Eski çift anahtarlı kayıtlar okunabiliyor ve bağlantıyı kesince her iki biçim siliniyor. Yerel Jest **28/28**. Önceki cihaz kayıtlarındaki 22 sesli turun köprüde ilk ses medyanı **11,32 sn**. Aşama medyanları STT **3,24 sn**, LLM **5,21 sn** ve TTS **3,82 sn**. Bu geçmiş ölçümler 4 saniyelik T8 hedefini açık bırakıyor. Yeni sürümün mikrofon ve hoparlör gecikmesi fiziksel provada ölçülecek.

`2f10a2d` ile Wi-Fi bağlı olduğu sürece çevrimdışı yapay zekâ modunda da yerel kumanda bir saniyelik normal nabız aralığını kullanıyor. Komut sonucu hazır olduğunda firmware daha erken nabız isteyebiliyor. Son ESP32-S3 paketi `kayitlar/sunum_2f10a2d/firmware` altında duruyor. `224a031` ile Jest’in geliştirme bağımlılıkları düzeltildi. Tam npm taraması **0 açık**, kapsam ölçümlü Jest **28/28** ve Expo Doctor **20/20**. Üretim bağımlılıklarının 559 paket sürümü ve bütünlük kaydı aynı. `32e082f` ile sabit Pomodoro, etiketsiz sayaç ve sessizlik repliklerinin başarılı ses çıktısı bellekte yeniden kullanılıyor. Aynı ses ayarlarında tekrarlanan anons bir kez sentezleniyor. Köprü **446/446** geçti.

**10 Aralık ses ve teslim doğrulaması.** `50a0713`, süre sınırında gelen robot onayını koruyor. `d72c50c` ile 6 Ocak 2027’de kapanacak Speech modeline Realtime yedeği eklendi. Köprü Speech modelinin kullanılamadığını bildiren hatadan sonra aynı istemcide Realtime’a geçiyor. `PITIRCIK_TTS_SAGLAYICI=realtime` ile yeni ses yolu doğrudan seçilebiliyor. Canlı API denemesinde 4,75 saniyede 16 kHz mono PCM alındı. Ölçüm yalnız ses üretimini kapsıyor. Köprü **451/451**, asistan araçları **45/45**. Sunum için varsayılan ses yolu Speech. [OpenAI model kapanış takvimi](https://developers.openai.com/api/docs/deprecations)

Dayanıklılık aracı artık ara komutlar için robot onayını sorguluyor. CSV’de uygulama, ret ve onay süresinin dolması ayrı görülüyor. Eski protokolün HTTP kabulü ayrı raporlanıyor. Ses üretilmediği kaydedilen yanıtlar başarı sayımından çıkarılıyor. Sahte HTTP sunucusuyla **28/28** test geçti. Fiziksel 30 dakikalık koşu güncel sürümde açık.

Köprü sanal ortamının kurulum aracı `setuptools` **84.2.1** sürümüne güncellendi. Güncelleme sonrası PyPI güvenlik veritabanına göre taranan **40 pakette bilinen açık bulunmadı** ve `pip check` bağımlılık uyuşmazlığı bildirmedi. [PyPA paket denetimi](https://pypi.org/project/pip-audit/)

**10 Aralık Android bağımlılıkları.** `dc1ec88`, `react-native-svg` altında kullanılan CSS seçiciyi `css-select 7.0.0` ve `css-what 8.1.0` sürümlerine yükseltti. Yerel seçici denemesi, **28/28 Jest**, tip ve lint kontrolleri ve **20/20 Expo Doctor** geçti. Tam npm taraması bilinen açık bulmadı. Telefon gerektiren Jest senaryosu atlandı. [Güncel npm güvenlik kaydı](https://github.com/advisories/GHSA-2xp8-p559-r942)

**10 Aralık Android kurulum paketi.** `com.pitircik.mobil` **1.0.0** sürümü, minimum Android 7.0 ve ARM64 için yerel test sertifikasıyla imzalandı. Güncel **39.888.286 baytlık** APK, onarılan Gradle ortamında `:app:assembleRelease` ile doğrudan üretildi. `807e079` ile eski depolama ve ekran üstü çizim izinleri kaldırıldı. Kamera ve ağ izinleri, ZIP paket bütünlüğü, 16 KB hizalama, Hermes kodu, DEX ve v2 imzası doğrulandı. Telefon kurulumu ve canlı eşleşme fiziksel cihazla doğrulanacak. [Android APK](<C:/Users/baran/.codex/worktrees/sunum-24-aralik/Pitircik/kayitlar/sunum_2f10a2d/Pitircik-Android-arm64.apk>)

APK SHA-256 `6B4CAFBCA0813975AD9AD5A262FB530EE5BB440711C4E097A8E82B254E88C688`.

**10 Aralık sayaç gecikmesi ve yerel ses.** `a88ac4b`, süreli gösterim, tam ekran ve gizleme gibi açık OLED komutlarını köprüde mevcut sayaç aracıyla doğrudan işliyor. Sayaç kurmayı da içeren istekler sohbet yolunda işleniyor. Bilinen üç kısa ekran onayı ses önbelleğine dâhil. OpenAI ses üretimi başarısız olursa Windows’ta kurulu Türkçe ses kullanılıyor. Windows sesi bulunmazsa Edge yedeğinin sentez ve dönüşüm için toplam süresi 8 saniye. Köprünün çevrimdışı testleri dış ses hizmetlerini taklit ederek **463/463**, asistan araçları **45/45** geçti.

Sentetik Türkçe komutun canlı STT denemesinde 20 saniyelik OLED eylemi **2,238 sn**, ilk 16 kHz mono PCM parçası **2,625 sn** içinde döndü. Dil modeli çağrısı **0**. Ses yanıtı için OpenAI hatası taklit edildi ve PCM’i Windows’un Türkçe sesi üretti. Aynı komut metin olarak verildiğinde eylem **6 ms**, PCM **461 ms** içinde döndü. Sesli ölçüm Flask istemcisinde başlıyor, ESP32 ve hoparlör gecikmesini kapsamıyor. Sentetik test sesi üretmek için yapılan ilk canlı Speech isteği zaman aşımına uğradı.

Varsayılan Speech yoluyla yazılı tam ekran denemesinde eylem **9 ms**, ilk PCM **4,648 sn** içinde döndü. Aynı onay tekrar istendiğinde önbellekten PCM **12 ms** içinde döndü. Edge yedeği ayrı bir kısa Türkçe cümlede **6,344 sn** içinde 16 kHz PCM üretti.

Son APK’nın üretilmiş Android manifesti, SDK Lint ile altı bileşen ve manifest kontrolünden geçti. Gradle derlemesi için silinen önbellek yeniden kurulurken iki Google Maven paketi zaman aşımına uğradı. Bu iki paket, yayıncının modül verisindeki SHA-256 özetleriyle doğrulanarak ayrı derleme önbelleğine alındı. Sonraki `:app:lintVitalRelease` koşusu Android Lint 32.2.1 ile **başarılı**.

## Projenin geldiği nokta

Pıtırcık, ESP32-S3 üzerinde çalışan bir masa robotu. Dokunma ve hareket tepkileri, OLED yüzü, bas-konuş, zamanlayıcı ve hazır çevrimdışı cümleler mevcut. Laptop köprüsü Türkçe konuşmayı yazıya çeviriyor, robotun bağlamıyla bir yanıt oluşturuyor ve hoparlöre gönderilecek sesi üretiyor. Telefon uygulaması beş ekranıyla yazılmış. Daha önce köprüden robota komut gönderme ve robotun sesli yanıtı denenmiş. Android telefon üzerinden aynı akışın tamamlandığına dair kayıt yok.

Yazılım üç klasörde duruyor. Mobil uygulama ile son robot geliştirmeleri farklı Git dallarında. Mobil klasörde önceki oturumdan kalan ve henüz commit’lenmemiş firmware, köprü ve uygulama değişiklikleri de var. Sunum için önce bu çalışmaların tek bir sürümde buluşması, ardından robot ve telefonla kabul testlerinin tamamlanması gerekiyor.

**Önerilen sıra:** Yerel çalışma düzenini toparla → ortak sürümü çıkar → Android’in açılışını ve eşleşmesini doğrula → gerçek ses ve dayanıklılık testlerini tamamla → demo provasını al.

## 1. Donanım ile yazılımın bağlantısı

- **Kart ve bellek.** ESP32-S3 N16R8, 16 MB flash ve 8 MB OPI PSRAM. Uygulama bölümü yaklaşık 3 MB. Uzun ses tamponları PSRAM’de, hazır klipler flash’ta. Kurulu Arduino ESP32 çekirdeği 4.0.0. [Donanım iş dosyası](Pitircik/belgeler/referans/PITIRCIK_IS_DOSYASI.md)
- **Görüntü ve hareket.** SSD1306 128×64 OLED `0x3C` ve MPU-6050 `0x68` aynı I²C hattında, SDA 41 ve SCL 42. Firmware MPU’yu doğrudan `Wire` ile okuyor. Ekran durum makinesi ve RoboEyes; hareket, uyku, jest ve menü çizimleriyle birlikte çalışıyor. Sıcaklık alanı MPU sensöründen geliyor ve gövde içindeki ölçümü yansıtıyor. [Ana firmware](Pitircik/firmware/pitircik_ana/pitircik_ana.ino)
- **Fiziksel etkileşim.** TTP223B GPIO 47’de, bas-konuş GPIO 40’ta, mod/çift tıklama GPIO 39’da. eFLL, sevilme, sallanma ve ilgisizlikten 12 kuralla mutluluk ve enerji hesaplıyor. Buton 2, bu girdileri ve ateşlenen kuralları gösteriyor. [Donanım iş dosyası](Pitircik/belgeler/referans/PITIRCIK_IS_DOSYASI.md)
- **Ses.** INMP441 mikrofon I²S girişinde WS 4, SCK 5 ve SD 6’yı kullanıyor. MAX98357A amfi I²S çıkışında DIN 7, BCLK 15 ve LRC 16’yı kullanıyor. Amfi ayrı 5 V beslemeli ve SD ucu VIN’e bağlı. Arduino taslaklarında geçen GPIO 17, güncel devrede boşta. Robotun ses akışı 16 kHz mono PCM. [Güncel kablolama](Pitircik/belgeler/referans/PITIRCIK_IS_DOSYASI.md)

## 2. Yazılım mimarisi ve iş akışları

### Robot firmware’i

`uiTask` butonları, dokunmayı, hareketi, sayacı, seri komutları ve OLED’i yönetiyor. `netTask` Wi-Fi, HTTP, I²S mikrofon ve yanıt sesini işliyor. `hmmTask` kısa efektleri ve ADPCM tepki seslerini amfi kilidiyle çalıyor. Görevler kuyruklarla haberleşiyor. Kullanıcı yeni bir bas-konuş isteği başlattığında istek kimliği değişiyor ve eski yanıt bırakılabiliyor.

Bas-konuşta kayıt yaklaşık 0,5–6 saniye aralığında. Mikrofon seviyeleniyor, ses 16-bit PCM olarak köprüye gidiyor. Yanıt bir takip sorusu içeriyorsa ses etkinliği algılama ile butonsuz dinleme açılabiliyor. OLED durumları arasında IDLE, LISTENING, THINKING, TALKING ve SLEEPY var. Uyku, sayacın bitmesi ve sensör tepkileri yerelde yürütülüyor. Ağ kesilince hazır cümle ve efektler flash’tan çalınabiliyor. [Ana firmware](Pitircik/firmware/pitircik_ana/pitircik_ana.ino) · [Robot geliştirme bağlamı](Pitircik-robot/belgeler/ROBOT_GELISTIRME_BAGLAM.md)

### Python/Flask köprüsü

`/ask` PCM alıyor, sessizliği/gürültüyü ayıklıyor ve konuşmayı metne çeviriyor. `/ask_text` metin sorusunu aynı yanıt hattına doğrudan veriyor. Yanıtta metin ve duyguya ek olarak OLED için kısa metin, jest, butonsuz dinleme bayrağı ve varsa zamanlayıcı/oyun eylemi dönüyor. Ses cümle bazında hazırlanıyor, robot `/audio/<id>?p=n` ile alıyor. Köprü OpenAI’den gelen 24 kHz sesi robot için 16 kHz mono PCM’e çeviriyor. OpenAI ses üretiminde sorun çıkarsa Edge-TTS ve FFmpeg yedek yolu var. Edge-TTS için internet gerekiyor. Flash klipleri robotun ağsız yedeğini sağlıyor.

Araçlar hava durumu, haber ve Vikipedi, tarih/kur/dünya saati, hesaplama ve birim dönüşümü, Pomodoro, hatırlatma, yapılacaklar ve oyunları kapsıyor. Sayaçlar robotta ilerliyor, yapılacaklar laptopta saklanıyor. Son 10 konuşma turu oturum bazında RAM’de tutuluyor. OpenAI anahtarı laptop ortamında, mobil eşleştirme anahtarı ayrı.

[Köprü](Pitircik/kopru/pitircik_kopru.py) · [Model ve ses ayarları](Pitircik/kopru/ayarlar.py) · [Asistan araçları](Pitircik/kopru/asistan_araclari.py)

### Mobil uygulama

Expo 58.1.1, React Native 0.88.1 ve Expo Router. Pıtırcık, Sohbet, Asistan, Ayarlar ve Bağlantı ekranları var. Örnek mod yerel veriyle açılabiliyor. Gerçek modda telefon Wi-Fi üzerinden Flask API’ye ulaşıyor, kamera ile eşleştirme QR’ı okunabiliyor ve anahtar Android/iOS’ta SecureStore’da tutuluyor.

Robot `POST /robot/nabiz` ile durum, ruh hâli, sayaç, ses ayarı ve bağlantı ölçülerini bildiriyor. Telefon `GET /uygulama/durum` ile bunları okuyor. Telefonun gönderdiği soru `/uygulama/sor` üzerinden sıraya alınıyor. Robot bir sonraki uygun nabızda komutu alıp kendi `/ask_text` yolundan yanıt üretiyor ve hoparlöründen çalıyor. Bu akışta telefon kumanda ve canlı gösterge görevinde. [Mobil API](Pitircik/kopru/uygulama_api.py) · [Mobil bağlantı sağlayıcısı](Pitircik/mobil/src/baglanti/BaglantiContext.tsx) · [Android devir notu](Pitircik/belgeler/MOBIL_EXPO_DEVIR.md)

## 3. Depo durumu ve entegrasyon

- **`Pitircik` → `mobil-uygulama` (`c54b410`).** Mobil iskelet, beş ekran ve cila commit’lenmiş. Çalışma dizininde 9 değiştirilmiş, 3 izlenmeyen dosya var. Bu ek çalışmalar yaklaşık 1 saniyelik nabız, 12 saniyelik çevrimiçi eşiği, bazı komut ve oyun davranışları ile mobil yüzün seçici güncellenmesini içeriyor.
- **`Pitircik-robot` → `robot-gelistirme` (`e192235`).** Mobil dalla son ortak noktadan sonra 8 commit var. USB seri RX toparlama ve yazma zaman aşımı, T15 aracı, çift alkış ve irkilme, yüz geçişleri ve sıcaklık tepkisi, LLM token/önbellek ölçümü ile sadeleştirilmiş sistem talimatı burada.
- **`Pitircik-zeka` → `zeka-araclari` (`5d7c76b`).** Tarih, döviz, dünya saati, gün özeti ve bilgi yarışması talimatı iki güncel dalın geçmişinde zaten var.
- **Taşıma sonrası eski yollar.** İki bağlı çalışma kopyasının Git dosyaları eski mutlak klasöre bakıyor. Ana deponun içindeki Git bilgisiyle okununca iki kopya da temiz görünüyor. Robot kopyasındaki `.venv` ve `kayitlar` bağlantıları da eski hedefe bakıyor. Bu nedenle robotun köprü testi geçici bir kopya ve ana kopyadaki Python ile çalıştırıldı.
- **Birleşme provası.** İki dalın commit’lenmiş uçları Git’in içerik birleştirme denemesinde otomatik birleşti. Sonra yerel değişiklikleri geçici kopyaya uygulama kontrolünde `pitircik_ana.ino` çakıştı. Nabız, durum ve komut akışları ortak noktaya dokunuyor. Bu kısımları iki taraftaki davranışları inceleyerek elle bir araya getirmek gerekiyor.

[Mobil çalışma kopyası devir notu](Pitircik/belgeler/MOBIL_EXPO_DEVIR.md) · [Robot geliştirme görevi](Pitircik-robot/belgeler/ROBOT_GELISTIRME_GOREV.md)

## 4. Doğrulamalar ve kayıt ölçümleri

### Bu incelemede çalıştırılan kontroller

- **Mobil kopyadaki köprü:** `test_kopru.py` **402/402**, `test_zeka.py` **45/45**.
- **Robot kopyasındaki köprü:** `test_kopru.py` **409/409**, `test_zeka.py` **45/45**. Dayanıklılık aracının sahte sunucu ve hesaplama testleri **23/23**.
- **Alkış sayısal sinyal işleme testi:** **11/11**. Sentetik 10 çift alkışın tamamı algılandı. Sentetik konuşma, müzik ve klavyede yanlış tetik görülmedi. Gerçek mikrofon, mesafe ve oda yankısı ayrıca ölçülecek.
- **Mobil kontroller:** TypeScript tip kontrolü ve kaynak dizinlerine uygulanmış ESLint başarılı. Jest’te **20 test geçti**, ortam değişkeni gerektiren canlı test atlandı. Expo, güncel kopyanın Android JavaScript paketini yerelde, ağsız üretti.
- **Firmware derlemesi:** ESP32-S3 için iki kopya da başarılı. Mobil kopya **2.589.472 bayt flash** ve **60.524 bayt statik RAM**, robot kopyası **2.595.628 bayt flash** ve **61.948 bayt statik RAM** kullanıyor. İki derlemede de 3.145.728 baytlık uygulama bölümünün **%82’si** kullanılıyor.
- **Canlı erişim:** Arduino CLI bağlı kart bulamadı. Yerel 5000 (Flask) ve 8081 (Metro) bağlantıları reddedildi. Telefonda açılış ve robota yükleme bu incelemede doğrulanamadı. Köprü testleri OpenAI anahtarı olmadan çalıştırıldı.

Mobilin standart `npm run lint` komutu `node_modules` içindeki dosyalara da girip hata veriyor. Uygulamanın kendi kaynakları temiz. `eslint.config.js` kapsamını düzeltip proje geneli komutunu yeşil hâle getirmek birleşik sürüm işine dahil.

[Köprü testleri](Pitircik/kopru/test_kopru.py) · [Alkış testleri](Pitircik-robot/araclar/test_alkis.cpp) · [Dayanıklılık aracı testleri](Pitircik-robot/araclar/test_dayaniklilik.py)

### T8 · Gerçek konuşmayı anlama ve ilk ses

Ana şartname, “Merhaba Pıtırcık” örneğinde doğru `duyulan` ve ilk sesin en geç **4 saniyede** gelmesini istiyor. Robot geliştirme görevi kapsamı 10 soruya genişletiyor ve en az **8/10 doğru transkripsiyon** istiyor. İncelenen eski JSONL kayıtlarında beklenen cümle etiketleri yok. Gecikme verisi mevcut.

- **7 Aralık:** Gecikmesi kaydedilmiş 21 sesli turda medyan ilk ses **4,73 sn**, %90 dilimi **14,08 sn**, 4 saniye içinde **8/21**.
- **8 Aralık:** 107 sesli turda medyan **5,79 sn**, %90 dilimi **11,49 sn**, 4 saniye içinde **8/107**.
- **9 Aralık:** 12 sesli turda medyan **6,71 sn**, %90 dilimi **16,00 sn**, 4 saniye içinde **0/12**.

Seçim, `stt > 0`, dolu `duyulan` ve sayısal `ilk_ses` alanı olan eski kayıtlara dayanıyor. Köprüdeki `ilk_ses` hoparlörden fiziksel olarak duyulma anından önce ölçülüyor. Ağ ve kod sürümleri kayıtlar arasında değişmiş olabilir. Bu süreler yeni sürüm karşılaştırması veya T8 kabul sonucu olarak kullanılmamalı. 8 Aralık medyanları STT **1,37 sn**, LLM **2,29 sn**, TTS **2,10 sn**. Birden fazla aşama gecikmeye katkı veriyor. Yeni ölçümde buton bırakma anından hoparlöre kadar süreyi de al.

### T15 · Dayanıklılık

En uzun mevcut kayıt **8 Aralık 19.33.40–19.50.07**, yani **16 dk 27 sn**. 97 durum örneğinde yeniden başlama gözlenmedi. Boş heap başlangıç/en düşük/son ölçümü **193.800 / 193.660 / 193.788 bayt**. 15 soru köprü sırasına alındı, günlükte bunların **14’üyle** eşleşen yanıt görüldü. Bu 14 yanıtta köprüde ortalama ilk ses **10,29 sn**. Aracın 35 saniyelik erişim tanımına göre örneklerin **96/97’si** erişilebilir, en eski nabız **39,2 sn**. Kullanıcı arayüzündeki çevrimiçi bayrağı ise 97 örneğin **52’sinde** açık. Nabız duraksaması ile fiziksel kopmayı ayırmak için iki ölçüm de önemli.

Tam **30 dakikalık** koşu kaydı bulunmadı. Buradaki soru eşleşmeleri köprü günlüklerinden geliyor. Hoparlörün her yanıtı bitirdiği ve ara komutların uygulandığı, robot tarafından ayrıca doğrulanmalı. [T15 ölçüm ve karar kodu](Pitircik-robot/araclar/dayaniklilik.py)

## 5. Kodda kalan somut işler

1. **Nabız ve komut onayı.** Telefonun aldığı HTTP 200, köprünün komutu kuyruğa aldığını gösteriyor. Köprü öğeyi nabız cevabına koyarken kuyruktan çıkarıyor. Bağlantı cevabı kaybolursa veya firmware kuyruğu doluysa komut sessizce kaybolabilir. Ayarlar ekranı da HTTP sonucunu başarı kabul ediyor. Önce ayarları yeni robot nabzında gelen gerçek değerle doğrula. 3 saniye içinde onay yoksa durumu ekrana yansıt. Sayaç ve soru gibi tekrarı etkili işlemlerde komut kimliğiyle teslim/uygulama onayı ve tekrar engelleme ekle. İlk hedef ses ayarı, çevrimdışı anahtarı, sayaç ve soru. [Mobil şartname](Pitircik/belgeler/MOBIL_UYGULAMA_BAGLAM.md) · [Kuyruk uygulaması](Pitircik/kopru/uygulama_api.py)
2. **Uzun ses sırasında durum güncellemesi.** Firmware’de nabız, ses ve HTTP işleri aynı ağ görevini paylaşıyor. Son mobil değişiklikler bazı geçişlerde ek nabız gönderiyor ve köprü bazı ses isteklerinde son görülmeyi güncelliyor. Uzun bir STT/LLM/TTS beklemesinde yeni robot durum paketi hâlâ gecikebilir. Birleştirmede 1 saniyelik boşta nabzı, ses sırasında işin sürüyor bilgisini ve alkışın ikinci darbeyi beklediği pencereyi birlikte doğrula. Aynı turda telefonu arka plana alıp geri dönme, eşleşmeyi değiştirme ve gecikmiş eski yanıt davranışını da dene. [Firmware ağ görevi](Pitircik/firmware/pitircik_ana/pitircik_ana.ino) · [Nabız durumu](Pitircik/mobil/src/baglanti/nabiz.ts)
3. **Alkış ve canlılık ayarlarının uçtan uca tamamlanması.** Robot dalında `/alkis` ve `/canli` seri ve firmware uzak izin listesinde var. Köprünün mobil komut çevirisi ve telefonun ayarlar ekranı bu alanları sunmuyor. Mobilde kullanıcıya açılacaksa komut, nabız alanı ve ayar denetimini aynı değişiklikte ekle. Gerçek cihaz kabulü, 10 çift alkışta en az 8 tetik ve 2 dakikalık gürültü testinde en fazla 1 yanlış tetik. Bas-konuşu ve 25 FPS hedefini de aynı sürümde kontrol et. [Alkış algılayıcı](Pitircik-robot/firmware/pitircik_ana/alkis.h) · [Robot geliştirme görevi](Pitircik-robot/belgeler/ROBOT_GELISTIRME_GOREV.md)
4. **Gecikme ve ses sağlayıcısı.** Token ölçümü ve sabit sistem talimatı robot dalında var. İncelenen yerel günlüklerde `tokenler` alanı bulunmadı. Aynı sorularla kontrollü bir ölçüm yapıp model, STT/LLM/TTS süreleri, hazırlanan ve duyulan ilk ses, yedek istek sayısı ve önbellek oranını kıyasla. OpenAI, aktif `gpt-4o-mini-tts` modelini **6 Ocak 2027**’de kapatacak ve `gpt-realtime-2.1-mini` modelini öneriyor. Köprüde sağlayıcı adaptörünü ayrı dene. Çıkış sözleşmesi 16 kHz mono PCM, Türkçe telaffuz, parça sırası, kesilebilirlik ve Edge yedeğini kapsasın. STT’nin ana modeli `gpt-transcribe`; `gpt-4o-mini-transcribe` yedeği için **26 Şubat 2027** tarihi ayrıca izlenmeli. [OpenAI kapanış takvimi](https://developers.openai.com/api/docs/deprecations) · [Prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching)
5. **Demo ayarı ve belgeler.** Görevde istenen `/demo` komutu kaynakta bulunmadı. Çalışan seri komutlarla prova akışı hazırlanabilir. Tek tuş istenirse komut, ses seviyesi, hafıza, sayaçlar, sohbet modu ve öz-test durumunu belirleyen ortak bir firmware yolu olmalı. Ses seviyesini sunum ortamında seç; devir notunda test için düşürülmüş bir ayar da var. Takım kılavuzu ve mobil çalıştırma belgesinde taşınmış dizinleri, gerçek nabız sürelerini ve cihazda alınan son kanıtı güncelle. [Demo senaryosu](Pitircik/belgeler/DEMO_SENARYOSU.md) · [Robot geliştirme görevi](Pitircik-robot/belgeler/ROBOT_GELISTIRME_GOREV.md)

## 6. Uygulama sırası ve kabul ölçütleri

### Aşama 1 · Birleşik ve tekrar kurulabilir sürüm

Mobil çalışma dizinindeki yerel değişiklikleri eksiksiz koruyarak bir entegrasyon dalı hazırla. Robot dalındaki seri port, alkış, dayanıklılık ve beyin değişikliklerini taşı. Git çalışma yollarını onar, yerel Python ortamını ve kayıt konumunu doğrula. Köprü ayarları ve firmware bölümlemesi birlikte test edilsin. **Bitti ölçütü:** bir firmware, bir köprü ve bir mobil commit kümesiyle anahtarsız Python testleri, TypeScript, Jest, proje lint’i ve Arduino derlemesi başarılı.

Derlemede kullanılan FQBN:

```text
esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc
```

### Aşama 2 · Android açılışı ve eşleşme

Önce hotspot üzerinde yerel Metro’yu Expo Go hedefiyle aç (`npx expo start --go --lan --port 8081`). Telefonun tarayıcısında laptopun hotspot IP’sindeki **8081** portuna erişimi ölç. Eski denemede laptopta HTTP 200 görülmüş, telefondan erişim doğrulanmamış. Telefon ulaşamıyorsa Windows ağ profili ve port iznini kontrol et. Ulaşabiliyorsa Expo CLI’nin ürettiği `exp://` bağlantısı, telefondaki Expo Go’nun SDK 58 uyumu ve tam hata metni üzerinden ilerle. Daha önceki `exp+pitircik-mobil://` hatası özel uygulama bağlantısının Expo Go’da kullanılmasıyla ilgili. Sonraki `exp://` denemesinin kök nedeni belirlenemedi.

Uygulama örnek modda açıldıktan sonra **5000** portundaki Flask köprüsünü doğrula. Laptopta yerel eşleştirme ekranını aç, uygulamanın içinden Pıtırcık QR’ını okut. **Bitti ölçütü:** telefonda canlı yüz ve sayaç, uygulamadan gönderilen soruya robotun sesli yanıtı, nabızla doğrulanan ses ayarı, yapılacak ekleme ve bağlantı kesilip gelince toparlanma.

[Android devir notu](Pitircik/belgeler/MOBIL_EXPO_DEVIR.md) · [Expo LAN bağlantısı](https://docs.expo.dev/troubleshooting/development-server-connection/) · [Expo Go SDK uyumu](https://docs.expo.dev/troubleshooting/expo-go-version-mismatch/)

### Aşama 3 · Cihaz kabulü ve ölçüm

- **Seri port:** 50 ardışık `/durum`, zaman aşımı olmadan. USB çıkarılıp takılınca seri port yeniden çalışmalı.
- **T8:** Kullanıcının sesiyle 10 sabit soru. Görünen `duyulan`, beklenen anlam ve hoparlörden gelen ilk ses süresi kaydedilsin. En az 8 doğru transkripsiyon ve şartnamedeki “Merhaba Pıtırcık” denemesinde en fazla 4 saniye ilk ses. Örnekler “Merhaba Pıtırcık”, “PWM nedir?”, “OLED ne işe yarar?”, “On iki çarpı sekiz”, “Bir dakikalık zamanlayıcı kur”, “Zar at”, “Bugün günlerden ne?”, “Japonya’da saat kaç?”, “Bartın’da bugün hava nasıl?”, “Birimi santimetreye çevir, üç inç”.
- **T15:** Tam 30 dakika, 15 soru ve 10 saniyede bir durum örneği. Araçtaki ölçütler en az 14 yanıt, sıfır reset, en az %90 erişilebilir örnek, en fazla 60 saniye son görülme boşluğu, en düşük 100.000 bayt boş heap ve başlangıca göre en fazla 20.000 bayt net düşüş. Son rapora robot/firmware sürümünü, çalıştırma süresini, uygulanan komutları ve gözlenen sesi ekle.
- **Regresyon:** Açılış, dokunma, sallama, uyku, kısa/uzun basma, söz kesme, otomatik dinleme, sayaç anonsu, Wi-Fi geri gelmesi ve internet kapalıyken yerel ses. Önceki devirde T1–T7 ve T9–T14 geçti. Sonuçlar birleşik sürüme aktarılmadan önce hızlı tekrar yapılmalı.

[Ana kabul şartnamesi](Pitircik/belgeler/referans/PITIRCIK_IS_DOSYASI.md) · [Robot geliştirme görevi](Pitircik-robot/belgeler/ROBOT_GELISTIRME_GOREV.md)

### Aşama 4 · Sunum provası ve devam planı

Prova akışını **açılış ve yüz → dokunma ve bulanık mantık → bas-konuş → araçlı bir örnek → mobil canlı yüz → çevrimdışı hazır ses** sırasıyla, en fazla 8 dakikada tamamla. Alkış hareketini gerçek ortamda kabulü geçerse ekle. Sunum için başarıyla denenmiş sürümü belirle. TTS sağlayıcı geçişini aynı ses ve gecikme ölçümleriyle ayrı bir sürümde bitir.

## İncelemenin sınırı

Fiziksel devrelerin tamamlandığı bilgisi kullanıcı beyanına ve donanım devir dosyasındaki eski testlere dayanıyor. Çalışan cihazda hangi commit’in yüklü olduğu bu oturumda tespit edilemedi. Proje kaynaklarına düzeltme uygulanmadı, dal birleştirilmedi, robota yükleme ve ücretli OpenAI çağrısı yapılmadı. Eski kayıtların yalnız sayısal özetleri rapora alındı.
