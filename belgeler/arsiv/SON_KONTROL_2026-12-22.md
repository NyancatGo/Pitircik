# Son kontrol · 22 Aralık 2026

> **23 Aralık:** Bu dosyadaki üç dal (`son-kontrol`, `telefon-animasyon`, `telefon-mikrofon`) o günkü köprü düzeltmeleriyle `main`'de birleşti: robot 2.5.1, uygulama 1.5.0. Yükleme ve prova için [sunum gecesi planını](SUNUM_GECESI.md) kullan. Aşağıdaki dal, sürüm ve klasör adları 22 Aralık'a aittir.

Sunum: 24 Aralık 2026. Bu dosya robotsuz kontrolün durumudur: bulgu, kanıt, düzeltme, kalan.
Oturum özetlenirse ya da yarın yeni oturum açılırsa buradan devam edilir.

## Başlangıç durumu

| Ne | Durum |
|---|---|
| `main` | `dadf9ca`, `origin/main` ile aynı. Dokunulmadı. |
| Çalışma klasöründe bulunan iş | Commit edilmemiş **robot 2.4.1** (`sallama.h`, `.ino` ve üç belge). Baran'ın işi. İçeriği değişmeden `son-kontrol` dalının ilk commit'i oldu (`d356947`). Yedeği: `ciktilar/firmware/calisma-2.4.1-commitsiz/` |
| Robotta yüklü sürüm | Büyük ihtimalle **2.4.1**. `ciktilar/firmware-2.4.1/` içindeki `*_flashed.bin` dosyalarını yükleme aracı yalnız başarılı yüklemeden sonra yazar (ESP32 4.0.0 `tools/flasher.py`), klasör saati 20 Aralık 20:03. `/durum` ile doğrulanacak. |
| Geri dönüş firmware'i | `ciktilar/firmware/main-dadf9ca/` · 2.611.864 bayt · önceki 2.4 paketinden farkı yalnız derleme saati ve özet (73 bayt) |

## Taban (hiçbir şey değişmeden)

| Kontrol | Beklenen | Sonuç |
|---|---|---|
| `kopru/test_kopru.py --offline` | 561 | 561/561 |
| `kopru/test_yeni_surum.py` | 9 | 9 |
| `kopru/test_karakter.py` | 18 | 18 |
| `kopru/test_zeka.py` | 57 | 57/57 |
| `araclar/test_dayaniklilik.py` | 28 | 28/28 |
| `araclar/test_alkis.cpp` | 11 | 11/11 |
| Jest | 57 + 1 atlanan | 57 + 1 atlanan |
| TypeScript, ESLint | temiz | temiz |
| `main` firmware derlemesi | 2.611.864 bayt | 2.611.864 bayt (%83), RAM 62.748 (%19) |

Bilgisayarda masaüstü C++ derleyicisi yoktu. `test_alkis.cpp` geçici klasöre kurulan `ziglang 0.17.1` ile derlendi (proje klasörüne ve `.venv` klasörüne kurulmadı).

## 20 Aralık kullanım kaydı (T8 / T15)

`kayitlar/sorular_2026-12-20.jsonl` 19:08–20:03 arasında 38 cevap içeriyor, 34'ü sesli soru.

- **T8:** Ayrı bir T8 kaydı yok, ama robot kartta kullanılmış ve sesli sorular cevaplanmış. Köprüde ilk sesin hazır olması: medyan 4,5 sn, en iyi 2,6 sn, en kötü 8,0 sn. T8'in 4 sn hedefi bu kayıtta medyanda tutmuyor.
- **T15:** 30 dakikalık dayanıklılık kaydı yok. Denenmemiş sayılıyor.

## Bulgular (kanıtlı, hepsi düzeltildi)

Önem sırasıyla. "Eski kod" = robotta büyük ihtimalle yüklü olan 2.4.1 ve o günkü köprü.

| # | Sahnede ne olurdu | Kanıt | Düzeltme ve testi |
|---|---|---|---|
| 1 | **Sen konuşurken robot bunu çift alkış sanıyor**, nota çalıp "Konusmak icin BUTON 1" yazıyor. Dakikada 2–3 kez. | Senaryodaki cümleler Windows'un Türkçe sesiyle okutulup gerçek firmware'e verildi: 60 sn'de 3 (−20 dBFS) ve 2 (−27 dBFS) yanlış alkış. 15,6 dk konuşmada dakikada 2,62. | `alkis.h`: el çırpma tek karelik sivri tepe ister, öncesi ve arası sessiz olmalı. Konuşmada dakikada 0,05. Yapay alkış algılama %96 → %94. `test_alkis.cpp` (3 yeni kontrol, eski kodda 2'si kalır), `test_sanal_kart.py` |
| 2 | **Kısa basış kaçıyor.** Buton 2'ye hızlı basınca MOD ekranı açılmıyor, çift tıkla nefes egzersizi başlamıyor. | Gerçek firmware: 80 ms basışın %75'i, 60 ms çift tıkın 0/10'u algılandı. | Butonlar ayrı bir görevde 5 ms'de bir okunuyor. 35 ms'den uzun her basış yakalanıyor. `test_sanal_kart.py` |
| 3 | **Köprü robottan sonra açılırsa** (ya da yeniden başlarsa) `/durum` ve `/demo` `openai=yok` diyor, saat gelmiyor. | Gerçek firmware + gerçek köprü kodu: 60 sn boyunca `openai=yok`. | Nabız ilk kez geçince `/ping` yeniden atılıyor. `test_sanal_kart.py` |
| 4 | **Köprü iki kez açılırsa** ikinci pencere de "KOPRU HAZIR" yazıyor ama bütün istekler ilk pencereye gidiyor. Güncellemeden sonra eski pencere açık kaldıysa prova eski kodla yapılır. | Windows'ta iki süreç, 100 isteğin 100'ü ilk açılana gitti. | İkinci pencere "zaten bir kopru acik" deyip kapanıyor. `test_yeni_surum.py` |
| 5 | "**Taş kâğıt makas oynayalım. Ben taş.**" noktalı duyulunca hızlı yoldan çıkıyor, cevap ~3 sn gecikiyor. | Ses tanımanın noktalama koyduğu gerçek cümlelerle test. | Hızlı yol noktalama ve kesme işaretinden etkilenmiyor. `test_yeni_surum.py` |
| 6 | "Oyun oynayabilir miyiz?" deyince **robot taşı senin yerine seçip oynuyor**. | 20 Aralık 19:26 kaydı. | Seçim cümlede yoksa oyun başlamıyor, robot soruyor. `test_yeni_surum.py` |
| 7 | Sayaç ekrandayken "**yüzünü görmek istiyorum**" işe yaramıyor. | 20 Aralık 19:34 kaydı. | Hızlı yola eklendi. `test_yeni_surum.py` |
| 8 | **Telefon robotla uyuşmuyor:** robot konuşurken "boşta", 13,5 sn'lik ninnide "çevrimdışı" görünüyor, melodi onayı şarkı bitince geliyor. | Gerçek firmware + köprü ile saniye saniye kayıt. | Köprü, verdiği sesin süresinden robotun ne yaptığını biliyor. Konuşurken eşleşme %100, onay 1,6 sn. (Melodi çalarken telefon "boşta" gösterir, çevrimdışı göstermez.) `test_yeni_surum.py`, `test_sanal_kart.py`, `test_sanal_robot.py` |
| 9 | Seri porttan `/yuz thinking` yazılırsa robot 40 sn "Mesgul…" diyor. | Gerçek firmware. | 3 sn önizleyip boşa dönüyor, konuşurken yazılsa da. `test_sanal_kart.py` |
| 10 | **Telefonda sohbet en eski mesajda açılıyor.** 8 mesajdan sonra ekranda dünün ilk soruları duruyor, 15'ten sonra yeni soru ve cevap aşağıda kalıp görünmüyor. Köprü dünün ve bugünün kayıtlarını birlikte gönderdiği için provadan sonra sahnede çıkar. | Web önizlemesinde 8, 15, 26, 41 mesajla ölçüldü. Aynı liste kodu telefonda da çalışıyor (`scrollToEnd` ölçülmemiş satırları 0 sayıyor). | Liste ters çevrildi, en yeni mesaj hep altta. 50 mesajlık listede yeni mesaj 41 satır yerine 1–2 satır kurduruyor. `sohbet-test.ts`. (1.4.1 APK'da kusur durur.) |
| 11 | **Robot açıklamanı soru sanıp cevaplayabilir.** Cevabı soruyla biterse ("…sen nasılsın?") butonsuz dinlemeye geçiyor, sen anlatırken kaydediyor. 20 Aralık'ta 34 cevabın 9'u soruyla bitmiş. | Bağımsız inceleme: aynı tür cevaptan sonra sunucu cümlesi köprüye gitti, robot cevap verdi. | Davranış senaryonun 9b adımında işe yaradığı için kod değişmedi. Senaryonun 6. adımına not kondu: **iki nota duyarsan bir kez dokun**, dinleme iptal olur. İstersen `/sohbet kapa` ile başla, 9b'den önce `/sohbet ac` yaz (`/demo` sohbeti açar). |
| 12 | Robot "taş mı kağıt mı makas mı?" diye sorarsa tek kelimelik "Taş!" kaçıyor, robot susuyor. Oyunun adı başka sırayla söylenirse yine senin yerine seçiyor. | Bağımsız inceleme, gerçek firmware ve Windows sesi: 0,30–0,45 sn'lik kelimeler hep kaçtı. | Robot artık Buton 1'e basıp söylemeni istiyor. Oyunun adı her sırada tanınıyor. `test_yeni_surum.py` |
| 13 | Açılış animasyonu sürerken düğmeye basılırsa selamın üstünde "Mesgul…" ya da MOD paneli çıkıyor. (2.5'in ilk hâlinde benim getirdiğim gerileme.) | Bağımsız inceleme, gerçek firmware. | Açılışta basılıp bırakılanlar atılıyor, basılı tutulan yine algılanıyor. `test_sanal_kart.py` |
| 14 | Telefonda "mutlu 5 · notr 1 · saskin 1", "Pıtırcığın başı döndü" yazıları. | Ekran görüntüsü. | "Mutlu · Sakin · Şaşkın", "Pıtırcık’ın". Jest. (1.4.1 APK'da eski yazılar durur, 1.4.2 ile gelir.) |

19 Aralık'taki dört bulgunun düzeltmeleri aynı senaryolarla yeniden denendi, dördü de sağlam: görev kimliği, tek alarm yuvası, 250 bayt sınırı, kota dosyası yazma hatası.

## Katmanlar

1. **Testler.** Köprü 561, yeni sürüm 17 (9'du), karakter 18, asistan 57, dayanıklılık aracı 28, alkış 14 (11'di), butonsuz dinleme ve duruş 16 (yeni), sanal kart 57 (yeni), sanal robot 12 (yeni), Jest 63 + 1 atlanan. TypeScript ve ESLint temiz.
2. **Firmware derlemesi.** 2.5: 2.613.376 bayt (%83), RAM 62.860 (%19). Uyarılar `main` ile birebir aynı (biri `sayacEkraniCiz` içinde kısaltılabilecek yazı, ikisi `volatile` artırma, gerisi RoboEyes kitaplığında). Çıktı: `ciktilar/firmware/son-kontrol-2.5/`.
3. **Firmware mantığı.** Gerçek `pitircik_ana.ino` bilgisayarda derlenip gerçek köprü koduna bağlandı (`araclar/sanal_kart.py`). Denenenler: çok kısa ve 6 sn'yi geçen basış, düşünürken basma, konuşurken kesme (0,2 sn), basılı kalan buton, butonsuz dinleme, alarm ve zilin konuşma, kayıt ve sayaçla çakışması, susturulmayan alarm (40 sn), köprünün kapanıp açılması, Wi-Fi'siz açılış, `/cevrimdisi` ve `/cevrimici`, PSRAM ayrılamaması, görev kurulamaması, ses üretiminin yarıda kesilmesi, kota dolması, mikrofonsuz ve amfisiz açılış. 2.4.1 ve 2.5 için 16'şar rastgele olay dizisi: hepsinde robot kendine geldi (en geç ~8 sn; konuşurken seri porttan `/yuz thinking` yazılan diziler dışında, o da #9 ile düzeldi).
4. **Köprü ve sanal robot.** `araclar/sanal_robot.py` + `kabul_koprusu.py`: nabız, komut onayı, `/ask`, `/ask_text`, parçalı `/audio`, sayaç, alarm, kopup gelme, robotun yeniden başlaması. `dayaniklilik.py` 30 dakikalık koşu: 2.4.1 ile PASS (15/15 cevap, 4/4 komut), 2.5 ile PASS (15/15 cevap, 4/4 komut, en uzun nabız aralığı 1,6 sn). **Bu, köprüyü ve protokolü sınar. Gerçek T15'in yerine geçmez.**
5. **Telefon.** Web önizlemesinde, telefondaki yüz bileşeniyle: 12 ekran, 300/320/390 piksel, yazı ×1 / ×1,3 / ×1,6, açık ve koyu tema. Taşan ya da kesilen yazı yok. Gerçek bağlantı akışı (gerçek köprü + gerçek firmware): yanlış anahtar, eşleşme, meşgul robot, robotun ağı gidince "çevrimdışı" (12 sn) ve dönünce 2 sn'de toparlanma, köprü kapanınca üç denemeden sonra uyarı ve açılınca 1 sn'de dönüş, arka plana gidip gelme. Android'in kendisinde denenmedi (telefon ve emülatör yok).
6. **Masa başı prova.** Aşağıdaki tablo.

## Demo senaryosu, adım adım

Hepsi gerçek firmware + gerçek köprü kodu + sahte OpenAI ile oynandı. Hoparlör, mikrofon, ekran parlaklığı ve gerçek OpenAI gecikmesi her adımda ayrıca robotla görülür.

| Adım | İşaret | Not |
|---|---|---|
| Hazırlık | sorun bulundu, düzeltildi | #3, #4. `/durum`, `/demo`, `/unut` sağlam. |
| 1 Açılış ve selam | sorun bulundu, düzeltildi | #13. Öz-test yazısı, saat ve selam geliyor. |
| 2 Boşta canlılık, eğme | sağlam | Gözler eğilen yöne kayıyor, dikleşince ortalanıyor. |
| 3 Dokunma | sağlam | Kıkırdama ve kalp gözler geliyor. Günün ilk dokunuşunda 4 sn "günün sözü" çıkar, **sunum günü** hazırlıkta bir kez dokun (dünkü prova sayılmaz). |
| 4 Sallama, ters çevirme | yalnız robotla | Mantık sağlam. Baş dönmesi H≈0,64'te gelir ama **mutluluğun düşmesi için H 0,9'u geçmeli**, yani gerçekten sert salla. |
| 5 MOD ekranı, `/bulanik` | sorun bulundu, düzeltildi | #2. Değerler: `8 0 5` → M=84,44 E=84,44; `0 1.8 10` → M=29,19 E=50,00. |
| 6 İlk soru | sorun bulundu, senaryoya not kondu | #11: iki nota duyarsan dokun. Gecikme robotla: 20 Aralık medyanı 4,5 sn. |
| 7 Hava | sağlam | |
| 8 Çay zamanlayıcısı | sağlam | Anons 60 sn'de geliyor. |
| 9 Hafıza | sağlam | |
| 9b Butonsuz cevap | yalnız robotla | Sessiz odada sağlam. Salon gürültüsü −35 dBFS'i geçerse kısık sesi, her yerde tek kelimeyi kaçırabilir: yakından ve cümleyle konuş ya da `/sohbet kapa`. |
| 9b2 Alkış | sorun bulundu, düzeltildi | #1. **Gerçek el çırpması yalnız robotla görülür**, 1 metreden yakın alkışla: yankılı salonda ve uzaktan algılama eskisi gibi düşük (%15–35). Ekranda "?" yüzü yok, yalnız yazı var. Senaryo buna göre düzeltildi. |
| 9c Taş kâğıt makas | sorun bulundu, düzeltildi | #5, #6, #12. |
| 9d Şarkı | sağlam | #8 telefon tarafıydı. |
| 10 `/cevrimdisi` | sağlam | |
| 11 `/cevrimici`, nefes | sorun bulundu, düzeltildi | #2: hızlı çift tık. |
| 12 Yan yatır, dikleştir | sağlam | |

## Şüpheler (kanıtlanamadı)

- **Telefon soğuk açılışta "Robot çevrimdışı"da kalabilir.** Uygulama ön plana, dinleyici kurulmadan geçerse nabız hiç başlamıyor. Yarış taklit edilince 10 sn'de 0 istek gitti; gerçek telefonda görülmedi (sen de görmemişsin). Tek satırlık eşitleme eklendi, zararsız. `baglanti-test.tsx`
- **OpenAI önbelleği hiç tutmuyor.** 20 Aralık'ta tek çağrılık 15 sorunun hepsinde önbellekten okunan belirteç 0. Belgelere göre istek başına değişen sistem iletisi, sabit iletinin hemen arkasında olduğu için eşleşme olmuyor. Düzeltilirse ilk ses öne gelebilir. Canlı deneme gerektirir (1–2 sent), karar Baran'ın. 24 Aralık: düzeltme kodda hazır, kapalı duruyor ([nasıl denenir](../ROBOT_DOGRULAMA.md#24-aralık-2026-cevap-süresi)).
- Cevap sürerken Wi-Fi giderse robot 15 sn'ye kadar konuşma yüzünde sessiz kalabilir. Buton 1 keser. Tek seferlik demoda dokunmadım.

## Robot ekranı için fikirler (yapılmadı)

- Alkıştan sonra yazının yanında "?" yüzü.
- Günün ilk kalp gözlerinden önce ağızlı tepki yüzü ~1–1,5 sn görünüyor. Kalp hemen gelebilir.

## Yalnız robotla görülecekler

Yarının listesi, en risklisi başta. Sırayla yapılacak, her adımda "tamam" denmeden sonrakine geçilmeyecek.

**0. Hazırlık.** Açık bütün köprü pencerelerini kapat, seçtiğin dalda `kopru\kopru_baslat.bat` dosyasını aç. `KOPRU HAZIR` görmelisin. "zaten bir kopru acik" derse eski pencere hâlâ açıktır.

**1. Robot yazılımı 2.5.** Robotu tak, seri monitörü kapat:

```powershell
$fqbn = 'esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc'
arduino-cli upload -p COM5 --fqbn $fqbn --input-dir ciktilar\firmware\son-kontrol-2.5 firmware\pitircik_ana
```

`/durum` yaz: `surum=2.5`, `WiFi=OK`, `Kopru=OK`, `openai=var`, `ses=85`. Geri dönüş: aynı komutta `--input-dir ciktilar\firmware-2.4.1` (20 Aralık'ta robota yüklediğin paket) ya da `ciktilar\firmware\main-dadf9ca` (2.4). İki klasör arasında gidip gelmek güvenli: yükleme aracı karttaki yazılımı denetler, farklıysa tamamını yazar.

| # | Ne yap | Ne görmelisin | Olmazsa |
|---|---|---|---|
| 2 | **Alkış:** 1 metreden 10 kez çift alkışla, sonra 2 dakika robotun yanında normal konuş | En az 8 alkışta bir nota ve `Konusmak icin BUTON 1`. Konuşurken hiç tepki yok | `/alkis kapa` yaz, 9b2 adımını atla |
| 3 | **Düğmeler:** Buton 2'ye 10 hızlı basış, 5 çift tık. Buton 1'e 3 kez basılı tutup konuş | 10 kez MOD ekranı, 5 kez nefes egzersizi. Her kayıtta ilk kelime de duyulmuş | 2.4.1'e dön |
| 4 | **Ses:** bir deneme sorusu sor | Hoparlör temiz, ağız sesle oynuyor, cevap sonunda yüz normale dönüyor | Amfi USB'sini tak çıkar |
| 5 | **T8:** `/sohbet kapa`, kendi sesinle 10 soru | En az 8 doğru metin. İlk ses 4 sn civarı (20 Aralık medyanı 4,5 sn) | Laptopun internetine bak, `/mik 13` |
| 6 | **Adım 6 ve 9b:** önce `/sohbet ac` yaz (T8 kapatmıştı). "bugün nasılsın?" de. İki nota çalarsa bir kez dokun. Sonra 9b'yi salondaki sesle dene, cümleyle cevap ver | Dokununca dinleme bırakılıyor. 9b'de butonsuz cevap alınıyor | `/sohbet kapa`, 9b'yi butonla yap |
| 7 | **Sallama:** 1 sn sertçe ileri geri, hemen Buton 2 | Baş dönmesi, MOD ekranında mutluluk düşmüş | Daha sert salla (H 0,9'u geçmeli) |
| 8 | **Köprüyü kapatıp aç** | 15 sn içinde `/durum` yine `openai=var` | `/baglan` |
| 9 | **T15:** gerçek köprüyü kapat, `README_TAKIM.md` bölüm 9'daki iki komutu çalıştır, 30 dk bekle | `SONUC: T15 PASS` | Günlüğü bana ver |
| 10 | **Telefon:** seçtiğin APK'yı kur, eşleşme duruyorsa QR gerekmez | Sohbet en yeni mesajda açılıyor. 1.4.2 ve sonrasında robot uyanıyor, yüzler akıcı, kenarlarda bozukluk yok. Robota 3 kez dokununca ikisinde de kalp göz. Ana ekran 3 dk açık kalınca ısınma ya da takılma yok | Telefonda **Animasyonları kaldır** açıksa kapat. Açılışta çökerse 1.4.1'e dön |
| 11 | **Mikrofon (yalnız 1.5.0):** `git switch telefon-mikrofon` yazıp köprüyü kapat-aç, APK'yı kur, izin ver. Basılı tutup 5 soru sor. Birinde klavye açıkken dene, birinde kayıttayken uygulamadan çık | Söylediğin balon olarak çıkıyor, cevabı robot söylüyor. Çıkınca "Kayıt yarım kaldı" | 1.4.2'ye dön |
| 12 | **Baştan sona prova:** `DEMO_SENARYOSU.md`, sunumda kullanacağın sürümlerle | Bütün adımlar | |

**APK notu.** Android düşük sürüm kodunu yükseğin üstüne kurmaz. Yeni APK'dan 1.4.1'e dönmek için uygulamayı kaldırıp QR ile yeniden eşleştirmek gerekir. Bu yüzden önce 1.4.2, o iyiyse üstüne 1.5.0 kurulur. Yarın bir düzeltme yeni APK gerektirirse derleme kopyası `C:\ptk` hazır duruyor (sunumdan sonra `git worktree remove --force C:\ptk`). Üç aday da 1.4.1 ile aynı imzayı taşır:

| APK (`ciktilar/aday/`) | Dal | İçinde |
|---|---|---|
| `Pitircik-1.4.1-son-kontrol-arm64.apk` (kod 8) | `son-kontrol` | Bugünkü uygulama + sohbet düzeltmesi |
| `Pitircik-1.4.2-arm64.apk` (kod 9) | `telefon-animasyon` | + animasyonlar |
| `Pitircik-1.5.0-arm64.apk` (kod 10) | `telefon-mikrofon` | + mikrofon |

## İş 2: telefon animasyonları (dal `telefon-animasyon`, 1.4.2, sürüm kodu 9)

![Örnek modda dokuz yüz](../gorseller/mobil-1.4.2/yuzler.jpg)

- **Yüz:** bir yüzden ötekine göz kırparak geçiyor. Kalp göz (3+ dokunuş, mutluluk 60+), dönen sarmal, uyku yayları ve süzülen z'ler, gözyaşı, gülümseme ve yanaklar, hece gibi oynayan ağız. Bakış ve kırpma rastgele aralıklı. Konuşurken ağzın gözlere yapışması ve göz çevresindeki ince çizgi gitti.
- **Ana sahne:** ışık, dalga, yıldız, kulak ve gölge robotun durumuna göre renk ve hız değiştiriyor. Açılışta robot uyanıyor. Robota dokununca ezilip göz kırpıyor (robota komut gitmez). Mutluluk ve enerji akarak değişiyor.
- **Sohbet:** yeni balon köşesinden geliyor, düşünürken noktalar zıplıyor, küçük yüz bakınıyor.
- **Oyunlar:** zar, para ve taş kâğıt makas çizilerek oynanıyor; ana ekran, Asistan ve Kumanda. Örnek modda da.
- **Hız ölçümü (web, eski ve yeni yan yana):** robot dururken ana ekranda 20 sn'de 5416 bileşen çizimi 149'a, dokunma sonrası 45 sn'de 11936'dan 6360'a indi. 50 mesajlık sohbette yeni mesaj 944 bileşen yerine 25–48 bileşen kuruyor. Açılış 367 ms'den 390 ms'ye çıktı. Telefonda ölçülmedi.
- **Kurallar:** yeni paket yok, hareket azaltma açıkken hiçbiri oynamıyor, saniyelik nabız animasyonu baştan başlatmıyor, ekran arkadayken duruyor.
- **Bağımsız inceleme:** çökme bulmadı, beş kusur kanıtladı, hepsi düzeltildi: oyun sahnesi tuşları ekran dışına itiyordu, başarısız oyunda önceki sonuç kalıyordu, örnek sonuç gerçekmiş gibi duruyordu, uyanış eşleşmiş telefonda yarıda kesiliyordu, hızlı değişen sayı yanlışta takılabiliyordu. Testler artık gerçek animasyon motoruyla çalışıyor; bilerek bozulan 14 davranışın hepsini yakalıyor (`hareket-test.tsx`).
- **Testler:** Jest 85 + 1 atlanan, TypeScript ve ESLint temiz. 12 ekran 320 ve 390 pikselde, yazı ×1, ×1,3 ve ×1,6 ile taşmıyor. Değişen ekranlara iki temada bakıldı.
- **APK:** `ciktilar/aday/Pitircik-1.4.2-arm64.apk`. İmza 1.4.1 ile aynı (SHA-256 `fac61745…`), izinler aynı.
- **Gözle görülmeyen:** Android'in kendi çizimi. Bu bilgisayarda telefon ve emülatör yok; görüntüler web önizlemesinden. Yarının listesinde.

## İş 3: sohbette mikrofon (dal `telefon-mikrofon`, 1.5.0, sürüm kodu 10)

![Sohbette mikrofon](../gorseller/mobil-1.5.0/mikrofon.jpg)

- **Kullanım:** yazı kutusu boşken sağdaki tuş mikrofondur. Basılı tut, konuş, bırak. Söylediğin soru balonu olarak çıkar, kendiliğinden gider, cevabı robot söyler. En az 0,5 sn, en fazla 6 sn (altıncı saniyede kendisi bitirir).
- **Yol:** `expo-audio` `useAudioStream` ile 16 kHz, 16 bit, tek kanal ham ses. Cihaz başka hız verirse 16 kHz'e çevrilir. Ses köprünün yeni `/uygulama/duy` ucuna gider, `stt_cagri()` yazıya çevirir. Metin, yazılı sorunun denetimlerinden geçer (200 karakter, 250 bayt, çift gönderim kilidi, belirsiz hata) ve `/uygulama/sor` ile sorulur.
- **Kota:** telefondan sesli soru günlük sınırdan **iki** düşer (biri yazıya çevirme, biri cevap). Robot meşgul ya da çevrimdışıysa hiç düşmez.
- **Hata durumları, hepsinin testi var:** izin reddi, çok kısa basış, kayıtta uygulamadan ya da sohbetten çıkış, konuşma yok, mikrofon ses vermiyor, köprü hatası, eski köprü, kota dolu, robot meşgul ya da çevrimdışı, bağlantı değişmesi, örnek mod. Web'de ses akışı olmadığı için tuş görünmez.
- **Uçtan uca:** taklit mikrofon + gerçek köprü kodu + bilgisayarda çalışan gerçek firmware + sahte OpenAI. 1,8 sn'lik ses bırakıldıktan 0,2 sn sonra "yazıya çevriliyor", 0,9 sn'de balon (sahte ses tanıma 0,7 sn), 3,9 sn'de robot konuşuyor. Gerçek ses tanıma daha uzun sürebilir. İki temada bakıldı (resimdeki kaydırma çubuğu web'e ait). Sahte köprüyle aynı yol `test_sanal_robot.py` içinde.
- **Bağımsız inceleme:** kanıtladığı kusurlar düzeltildi. En önemlisi: dokunup hemen yeniden basınca ikinci basış kayboluyordu. Ayrıca gönder tuşunun oku uçmadan kayboluyordu, mikrofon açılırken sohbetten çıkılırsa kayıt başlıyordu, bağlantı değişince yanlış sebep yazıyordu. `basili-tut-test.tsx` gerçek tuş, ekran ve bağlantı koduyla çalışır; bilerek bozulan 12 davranışın hepsi yakalanıyor.
- **Testler:** Jest 116 + 1 atlanan, protokol 22, sanal robot 13. TypeScript ve ESLint temiz.
- **APK:** `ciktilar/aday/Pitircik-1.5.0-arm64.apk`. İmza 1.4.1 ile aynı. Yeni izinler: `RECORD_AUDIO`, `MODIFY_AUDIO_SETTINGS`, `WAKE_LOCK`. Arka plan servisi yok.
- **Köprü:** bu dalın köprüsü gerekir, eski köprüde uygulama "Köprüyü güncelle" der. Bu köprü 1.4.1 ve 1.4.2 ile de çalışır.
- **Gözle görülmeyen:** gerçek mikrofon, Android'in izin penceresi, klavye açıkken ilk basış. Yarının listesinde, 11. adım. Tutmazsa yedek: Android klavyesinin kendi mikrofonu.
