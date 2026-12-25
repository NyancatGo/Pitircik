# Robot ve köprü doğrulama kılavuzu

## Geçiş

1. Köprüyü durdurup aynı kurulumdaki güncel kodla yeniden başlat. Kayıt klasörünü silme. Daha önce oluşturulmuş karakter profiline ilk okunduğunda bir kayıt sürümü eklenir.
2. Profil düzenleme ekranı önceden açıksa kapatıp tekrar aç. Köprüden alınan profilin tüm alanlarını geri gönderen uygulama yeni sürüm bilgisini de taşır. Bir başkası profili kaydetmiş veya silmişse eski formun kaydı HTTP 409 ile reddedilir. Sensör puanları bu sırada değişebilir ve form kaydedilirken korunur.
3. [Kart derleme adımlarını](../README.md) uygula. Yüklemenin ardından seri monitörde `/durum` komutuyla `surum=2.5.1` satırını kontrol et. Köprü OLED desteğini `mimik`, oyun olaylarını `oyun_dokun` ve `oyun_hareket` alanlarından tanır.

Köprü ortak bir profil tutar. Kaydetme ve silme işlemlerinde sürüm denetimi için hem uygulamayı hem köprüyü güncelle. Güncel uygulama silme isteğinde profil sürümünü gönderir. Sürüm değişmişse köprü HTTP 409 döndürür ve profili korur. **Güncel profili yükle** seçeneği kaydedilmemiş düzenlemeleri sıfırlar. Eski köprü bu silme denetimini yapmaz. Geriye dönük uyumluluk için güncel köprü de eski uygulamaların sürümsüz silme isteklerini kabul eder. Profili hiç okumamış eski bir istemcinin sürümsüz ilk kayıt isteğiyle yeni profil oluşturma isteği birbirinden ayırt edilemez.

## Beklenen davranış

- Telefonun soru yolunda temizlenmiş metin en fazla 200 karakter ve 250 UTF-8 baytı olabilir. İki sınırdan biri aşılırsa köprü 400 döndürür ve komut kuyruğu değişmez.
- Kota dosyası okunamıyor, bozuk veya yazılamıyorsa sohbet isteği 503 ile durur. Köprü günlüğündeki sayaç mesajını ve kayıt klasörünün erişimini kontrol et. Gerçek kota doluluğunda 429 döner.
- Otomatik ifadeler için profil ayarı ve karttaki canlı yüzler açık olmalı. İki ardışık boş ölçüm gerekir. Başlatma, yeniden bağlanma veya profil kaydı sonrasında ilk 90 saniyede otomatik komut verilmez. Aynı ifade yeni etkileşim veya farklı bir otomatik tepki olmadan tekrarlanmaz.
- Yeni kartta otomatik jest yalnızca kısa bir OLED animasyonu oynatır. Manuel yüz komutunu, konuşma durumunu veya uyku zamanlayıcısını değiştirmez. Eski kartın temel yüz komutları normal etkileşim olarak sayılabilir.
- Erken uyku seçeneği güncel kartta esneme jesti gösterir. Gerçek uyku geçişi kartın kendi zamanlayıcısına bağlıdır.

## Fiziksel prova

- Kart açıldığında seri monitörde başlatma hatası olmadığını ve `/durum` çıktısında Wi-Fi ile köprünün bağlı olduğunu doğrula.
- Robot boşken seri monitörden sırayla `/mimik happy`, `/mimik surprised`, `/mimik sad`, `/mimik sleepy` gönder. Her biri yaklaşık 2,2 saniye sonra normal ekrana dönmeli.
- Konuşma, dinleme, sayaç, hatırlatma ve alarm sırasında jestin araya girmediğini kontrol et. Aynı işlemleri bağlantıyı kesip geri getirdikten sonra tekrarla.
- Profil açıksa “Aramız nasıl?” ve “Bana güveniyor musun?” sorularını dene. Ardından takım kılavuzundaki T8 sesli soru ve T15 dayanıklılık denemelerini yap. Yerel sahte sunucu testleri bu iki ölçümü kapsamaz.

## 23 Aralık 2026 gerçek robot

Robot 2.5.1 karta yüklendi, uygulama 1.5.0 gerçek telefonda (Xiaomi 15T Pro) denendi. Köprü ve OpenAI gerçekti.

| Ne | Sonuç |
|---|---|
| Açılış testi | OLED, MPU, PSRAM, Wi-Fi, köprü, mikrofon, amfi `ok`. Yığın en az UI 4440, Ağ 11756, Hmm 2352; boş bellek en az 178 KB |
| Konuşmayı alkış sanma | Sunum cümleleri laptop hoparlöründen 2 dakika çalındı: 2.4.1 ile 7, 2.5.1 ile iki ölçümde 1'er yanlış algılama |
| Köprünün kapanıp açılması | Robot ~10 saniyede bağlandı, `openai=var`. 2.4.1'de `openai=yok` kalıyordu |
| Ağ | Laptop interneti telefondan Wi-Fi ile alırken Mobil Etkin Nokta da açıksa kart iki kanal arasında atlıyor: robot her 186 ms'nin 85'inde duyulmuyor, internet kaybı %26, bir soru kayboldu. Robot da telefonun hotspot'una alınınca kayıp %0, internet gecikmesi 245 ms yerine 72 ms |
| Gerçek kullanım | 31 dakikada 22 cevap, hiç çevrimdışı cümle ve yeniden başlama yok, 2 nabız kaçtı |
| İlk ses | Buton 1 bırakıldıktan sonra ortanca 5,3 sn (3,9–6,8). Laptopta büyük bir indirme sürerken köprüde 10–14 sn |
| Ses tanıma | Robotun ve telefonun mikrofonundan söylenen cümleler doğru yazıya döküldü |
| Hareket ve dokunma | Sallama, ters çevirme, yan yatırıp uyutma, uyandırma, gıdıklama çalıştı |
| Telefon | Eşleşme, sohbet mikrofonu, oyunlar, melodi, nefes egzersizi, alarm (tam vaktinde çaldı) |
| Elektrik | USB çıkarılıp takılınca 5 saniyede köprüye kendisi bağlandı |
| Hoparlör | Ses 85'te temiz |

Bulunan ve düzeltilen: model kullanıcı istemeden Pomodoro ya da melodi başlatabiliyordu; köprü telefon hotspot'undaki robota `403` veriyordu; `wifi_ayarla.bat` kart yeniden başlarken komutları kaybedip yine de "TAMAM" diyordu.

Bakılmadı: Buton 2'nin tek ve çift basışı, gerçek el çırpmasının algılanma oranı, T15'in 30 dakikalık resmî koşusu.

**24 Aralık, robotsuz son kontrol.** Laptop kapanıp açılınca saati 8 saat geride kalmıştı: robot gündüz gece moduna girip sesini yarıya indirecekti. Köprü artık saati açılışta internetten denetliyor (8 saat geri laptopta sapma 1 sn). Laptop pildeyken 3 dakikada uyuyordu, köprü açıkken uyumuyor. `wifi_ayarla.bat` laptop Wi-Fi'da değilken robota Tailscale adresini yazıyordu, artık uyarıp duruyor.

## 24 Aralık 2026 Wi-Fi penceresi

`araclar\wifi_arayuzu.bat` robotun gerçek yazılımına (sanal kart) ve gerçek köprü koduna karşı denendi. **Gerçek laptopta ve gerçek robotta henüz denenmedi.** Süreler taklit Wi-Fi ile ölçüldü, gerçek ağa girmek birkaç saniye daha sürebilir.

| Ne denendi | Pencerenin söylediği | Süre |
|---|---|---|
| Doğru şifre / robotun bildiği ağ, şifresiz | Bağlandı | 2 sn / 1 sn |
| Telefon yeniden başladı, köprünün adresi değişti | Tek tıkla bağlandı | 1 sn |
| Port açılınca kart yeniden başladı / robot konuşuyordu | Bekledi, bağlandı | 10 sn |
| Yanlış şifre | Ağa giremedi | 21 sn |
| Ağ ancak 23. saniyede açıldı | Önce "Ağa giremedi", sonra kendiliğinden "Bağlandı" | 25 sn |
| Köprü kapalı / köprüde OpenAI anahtarı yok | Köprü kapalı / OpenAI hazır değil | 4 sn / 6 sn |
| Güvenlik duvarı / köprü ağı reddetti (`403`) | Köprüye ulaşamıyor / Köprü bu ağı kabul etmedi | 13 sn |
| İş ortasında kablo çıktı | USB bağlantısı koptu | hemen |

Windows tarafı Windows Python 3.11 ile, ama Windows yerine Wine üzerinde çalıştırıldı: çift tıklama, robotun portunu USB kimliğinden bulma, seri port, pencere kapanınca programın kapanması. Wi-Fi listesini veren Windows işlevleri, Microsoft'un başlık dosyalarıyla derlenmiş taklit bir kitaplıkla denendi.

İlk gerçek denemede bakılacaklar: port açılınca kartın yeniden başlayıp başlamadığı (DTR ve RTS kapalı açılıyor, başlamaması beklenir), Windows 11'in konum izni sorusu, ağ listesinin dolması. Olmazsa yedeği `araclar\wifi_ayarla.bat`.

## 24 Aralık 2026 cevap süresi

Köprü her soruda OpenAI'ye üç yeni bağlantı açıyordu. Artık robot uyanıkken üç bağlantı açık bekliyor ve 15 saniyede bir ücretsiz bir istekle yoklanıyor. Ölçüm gerçek köprü kodu ve gerçek OpenAI kitaplığıyla, telefon hotspot'unun 72 ms gecikmesini taklit eden sahte bir OpenAI sunucusuna karşı yapıldı. **Gerçek OpenAI ile henüz ölçülmedi.**

| Durum | Önce | Şimdi |
|---|---|---|
| Sorudan ilk sese (yapay zekânın süresi sabit tutuldu) | 3,90 sn | 3,59 sn |
| Soru başına yeni bağlantı | 3 | 0–2 |
| Açık bağlantı tam kullanılırken koptu | | Aynı istek hemen yeni bağlantıdan gider |
| Ağ haber vermeden kesildi, bağlantılar öldü | 3,9 sn | O soru 6,9 sn, sonrakiler 3,9 sn |

Bir sorun çıkarsa köprü `PITIRCIK_SICAK_BAGLANTI=0` ile eski davranışına döner.

**Hazır ama kapalı: önbellek işareti.** GPT-5.6 ve sonrası yalnız işaretli yeri ya da son iletiye kadar olan bölümü hatırlıyor. Köprünün istekleri her soruda değiştiği için sabit talimat hep baştan işleniyor. `PITIRCIK_ONBELLEK_ISARETI=1` talimatın sonuna işaret koyar. Gerçek OpenAI ile denenmediği için kapalı duruyor. Denerken köprü penceresinde cevabın `tok` bölümüne bak: `onb %0` yerine yüksek bir yüzde görünmeli. OpenAI işareti kabul etmezse köprü bunu açılıştaki ısınmada anlar ve eskisi gibi sorar.

## 23 Aralık 2026 taklit kart doğrulaması

2.5.1 yazılımı ESP32-S3 taklitçisinde (Espressif QEMU 9.2.2) açıldı ve gerçek köprüye bağlandı. Ekran, sensör, buton, mikrofon, hoparlör ve Wi-Fi çağrıları sanal karşılıklarına yönlendirildi, robotun geri kalan kodu aynı kaldı. OpenAI yapaydı.

- [Demo senaryosunun](DEMO_SENARYOSU.md) 12 adımı sırayla geçti. Üç cümlelik cevapta cümle arasında ses kesilmedi.
- Köprü konuşma ortasında kapatıldı, ağ kesildi, elektrik kesilip verildi. Robot hazır cümleye geçti ve kendiliğinden geri bağlandı.
- Telefon komutları, telefon mikrofonu, alarm, sayaç, melodi ve sohbet modu denendi. Uygulama 1.5.0 bu robota bağlanıp gezildi.
- Art arda 41 soru ve 10 söz kesmede boş bellek hiç azalmadı, çökme olmadı.
- Okşama tepkisi çalarken iki kusur bulundu ve düzeltildi. Sırada ikinci bir klip varken Buton 1 dinlemeye 1,90 saniyede geçiyordu, şimdi 0,20. Telefon 6,5 saniye güncellenmiyordu, şimdi en çok 1,2.
- Boş yığın en az UI 4660, Ağ 12428, Hmm 3332 bayt. 8 Aralık'ta gerçek kartta ölçülenlerle uyumlu (UI 4,7, Ağ 12,0–12,7, Hmm 3,3 KB). Wi-Fi sürücüsü olmadığı için boş bellek gerçekten biraz yüksek çıkar (213 KB, kartta 192–201 KB).

Bu deneme gerçek sesi, mikrofonu, Wi-Fi çekimini ve amfi beslemesini ölçmez. Onlar için [sunum gecesi planındaki](arsiv/SUNUM_GECESI.md) prova gerekir.

## 19 Aralık 2026 yerel doğrulaması

ESP32-S3 N16R8 için Arduino ESP32 4.0.0 ile derleme başarılı oldu. Uygulama 2.611.588 / 3.145.728 bayt, global değişkenler 62.732 / 327.680 bayt kullandı. İkinci değer çalışma sırasındaki en yüksek bellek kullanımını göstermez.

- Köprünün 561 kontrolü, 9 protokol testi, 15 karakter ve regresyon testi, 57 asistan kontrolü, dayanıklılık aracının 28 kontrolü ve 11 C++ alkış testi geçti.
- Ek olarak Flask test istemcisi 10.000 durum mesajını geçici profille işledi. Profil sürümü korundu, puanlar 0–100 aralığında kaldı.
- Kartın çıkarım fonksiyonları bilgisayarda eFLL 1.5.1 ile 14.091 girişte sınandı. Çıkışlar sonlu ve 0–100 aralığındaydı. Etkin kural maskesi her örnekte geçerliydi. Bu kontrol bütün örneklerin matematiksel doğruluğunu tek başına kanıtlamaz.
- OLED jestlerinin komut seçimi ve meşgulken reddedilmesi bilgisayarda sınandı. Fiziksel görüntü, ses, ağ ve uzun süreli çalışma henüz doğrulanmadı.
