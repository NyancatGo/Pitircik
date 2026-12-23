# Deney ve Karakter · Robot 2.5 ile kullanım

[Android uygulamasını](https://github.com/NyancatGo/Pitircik/releases/tag/apk-son) kurun ve aynı daldaki köprüyü yeniden başlatın. Ölçümler telefona kesirli saniye ve g değerleriyle iletilir. Eski kartla temel özellikler çalışır. Oyundaki bağımsız olay sayaçları için robot yazılımını 2.5’e güncelleyin.

## İki dakikalık gösterim

1. Ana ekrandan **Örnek modu dene → Deney** yolunu izleyin. Sevilme 4, sallanma 0,20 g, ilgisizlik 20 sn iken klasik mutluluk 50, bulanık sonuç 73,35 olur. R2 ve R3 aynı anda etkindir. Uygulama sonucu tek ondalıkla gösterir.
2. Sevilmeyi 8'e çıkarın. Enerji ve mutluluğu sırayla inceleyin. Kontrol yüzeyinde her çizgi kesişimi bir hesaplamadır. Sallanma sabitken sevilme ve ilgisizlik değişir. Çıktıyı yükseklik ve renk gösterir.
3. **Deney CSV’sini paylaş** ile 300 satırı alın. Web dosya indirir, telefonda CSV metni sistem paylaşım menüsüne gider.
4. **Karakter → Sonraki tepkiyi dene** ile beş sahneyi gezin. **Ritmi yakala** oyununda beş işareti sırayla takip edin. Örnek mod profili saklamaz ve robota komut iletmez.

## Karşılaştırma yöntemi

Referans olarak bu deney için yazılan [keskin eşikli model](../mobil/src/bulanik/deney.ts) kullanıldı. Eşikler sevilme için 2 ve 5, sallanma için 0,5 ve 1,1 g, ilgisizlik için 20 ve 60 sn. Çıkışlar 15, 50 veya 85. [12 kurallı mobil motor](../mobil/src/bulanik/motor.ts) ve karttaki ilk katman korunmuştur.

| Seri | Değişen giriş | Sabit girişler |
|---|---|---|
| 1 | Sevilme 0–10 | 0,20 g ve 35 sn |
| 2 | Sallanma 0–2 g | Sevilme 4 ve 20 sn |
| 3 | İlgisizlik 0–120 sn | Sevilme 1 ve 0,20 g |

Her seride uçlar dahil 100 eşit aralıklı örnek var. Aynı seri içinde ardışık iki sonuç arasındaki en büyük mutlak fark ölçülür. Seriler arasındaki geçişler hesaba katılmaz.

| Ölçülen en büyük değişim | Klasik | Bulanık |
|---|---:|---:|
| Mutluluk | 35 | 3,41 |
| Enerji | 70 | 3,41 |

Bu deneyde bulanık model daha küçük adımlarla değişti. Sonuç eşiklere ve örnekleme sıklığına bağlı. Gerçek sensör gürültüsü, tepki süresi ve donanım performansı ayrı ölçülmeli.

## Robotla prova

- **Deney → Son robot ölçümünü al** üç girdiyi telefona kopyalar. Kaydırıcılar robotu değiştirmez. **Yeni kayıt başlat** ile ekran açıkken en fazla 300 farklı nabız kaydedin. Çıkmadan önce CSV’yi paylaşın. Nabız sıra numarası, telefonun alım zamanı (Unix ms), üç giriş, iki çıkış ve kural maskesi bulunur. Eksik maske -1 olur. Nabız ölçümleri ham ivme verisinden daha seyrektir.
- Geçmiş grafiği köprünün belleğinde tuttuğu son 24 saatin saatlik ortalamalarını gösterir. Yeniden başlatma geçmişi temizler.
- **Karakter → Profili oluştur** yalnızca istenirse kullanılır. Tek ortak profil bilgisayarda kayitlar/karakter.json dosyasına yazılır. Ad ve tercih dışındaki kişisel bilgiler otomatik öğrenilmez. “Adım ne?” ve “Neyi severim?” sorularını normal sohbet açıkken deneyin. Yanıtlar ses hizmetlerine, konuşma geçmişine ve günlüğe girebilir. Profili silmek bu kayıtları temizlemez.
- Nazik dokunma artışı sevgiye 2 ve güvene 1 ekler. Sert hareket eşiğinin yukarı geçilmesi güvenden 3 düşürür. Cevaplanan her soru sosyalliğe 2 ekler. Puanlar 0–100 arasındadır. Bunlar robot davranışını modelleyen göstergelerdir.
- [İkinci katman](../kopru/karakter.py) min/max işlemleriyle stres, merak, bağ, etkileşim isteği ve uyku eğilimi çıkarır. Yeni mimikler telefonda gösterilir. Kart mevcut yüzlerini kullanır. İki otomatik seçenek başlangıçta kapalıdır. Açıp kaydettikten sonra iki ardışık boş durum ve 90 saniyelik bekleme gerekir. Sayaç, kurulu alarm veya bekleyen komut varken otomatik yüz gönderilmez. Uyku yüzü için en az 40 saniye ilgisizlik gerekir. Bu özellik kartın uyku ayarını değiştirmez.
- Oyunda her adımda tek işareti takip edin. Robot 2.5, son dakikadaki sevilme puanı 10 olsa bile yeni dokunuşu sayar. Hareket 0,30 g ile başlar ve 0,20 g altında 150 ms durgunluktan sonra tamamlanır. Tepe 0,80 g değerini aşarsa puan verilmez. Her yeni adım için telefonun işaretini bekleyin. Eski kartlarda dokunma sayısının veya son hareket tepesinin düşmesini beklemek gerekebilir.

## Uyumluluk ve geri dönüş

Eski köprüyle profil kullanılamaz. Yeni uygulama ve köprü birlikte görevleri kalıcı kimlikle siler. Eski istemciler için sıra numarası desteği sürer. İlk liste okumasında geçerli eski maddelere kimlik eklenir. Alarm yuvası değiştiğinde önceki alarm beklemeye alınır. Çok uzun UTF-8 sorular reddedilir. Kota dosyası okunamaz veya yazılamazsa istek durur.

Otomatik tepkileri durdurmak için iki anahtarı kapatıp kaydedin. Profili kaldırmak için **Profili sil** seçimini doğrulayın. Tam geri dönüşte eski köprü ve mevcut APK birlikte kullanılabilir.
