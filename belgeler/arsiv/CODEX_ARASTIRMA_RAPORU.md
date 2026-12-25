# Pıtırcık araştırma raporu — 10 Aralık 2026

İncelenen sürüm yerel `main` dalındaki `40889bf`. Sunum **24 Aralık 2026**.

## 1. Özet

- İlk tercih salon Ethernet’i ve Windows’un 2,4 GHz etkin noktası. Yedek bağlantı telefondan USB internet.
- Bu kurulumda T8 ve 30 dakikalık T15 yap. T8 için ilk yanıt sesini hoparlörden ölç.
- 10 Aralık’taki altı sesli turda köprü ilk sesi medyan **8,16 sn**’de hazırladı. Hiçbiri 4 sn’ye yetişmedi.
- Açık niyetlerde az araçlı yolu dene. Önce gereksiz ikinci model çağrısını azalt.
- BTS421 gösterisini mevcut MOD ekranı, sensörler ve OLED tepkileriyle kur. İnternet kesilirse yerel akışa geç.
- Kalıcı alarmı, yeni APK’yı, OTA’yı ve uyandırma kelimesini sunum sonrasına bırak. 6 Ocak öncesi TTS geçişini prova et.

## 2. Mevcut özellik envanteri

- **23 asistan aracı.** Bilgi grubunda `hava_durumu`, `vikipedi_ara`, `haber_ara`, `hesapla`, `birim_cevir`, `tarih_hesapla`, `doviz_kuru`, `dunya_saati`, `gunun_ozeti` var. Sayaç ve saat grubunda `zamanlayici_kur`, `pomodoro_baslat`, `hatirlatici_kur`, `sayac_iptal`, `sayac_ekrani`, `alarm_kur` var. Listeyi `yapilacak_ekle`, `yapilacaklari_listele`, `yapilacak_tamamla`, `yapilacaklari_temizle` yönetir. Oyun ve ses için `zar_at`, `yazi_tura`, `tas_kagit_makas`, `sarki_soyle` var. [Araç şemaları](../../kopru/asistan_araclari.py)
- **Seri komutlar.** `/yardim` çıktısında `/ssid /sifre /kopru /baglan /sor /soyle /nefes /ses /cevrimdisi /cevrimici /durum /bulanik /sicaklik /yuz /uyku /mik /mikolc /unut /demo /hmm /yazi /hareket /sohbet /alkis /canli /gece /sayac /yardim` var. `/tx` ve `/proto` firmware’de ayrıca çalışır. `/demo` sunum ayarlarını uygular ve sayaçları sıfırlar. [Firmware](../../firmware/pitircik_ana/pitircik_ana.ino)
- **Yüz ve hareket.** Boşta, mutlu, üzgün, şaşkın, sersem, uykulu, dinleme, düşünme ve konuşma. Göz kırpma, kalp, yıldız, allık, gülme, merak, şaşkın zıplama, esneme, açılış ve dans. MPU6050 ile sallama, eğik bakış, yan yatınca uyku ve ters dönünce şaşırma. Dokunma, nefes, sıcaklık tepkisi ve MOD ekranı var. [İfadeler](../../firmware/pitircik_ana/ifadeler.h) · [Çizimler](../../firmware/pitircik_ana/cizimler.h) · [Hareket](../../firmware/pitircik_ana/hareket.h)
- **Oyun, ses ve saat.** Zar, yazı-tura ve taş-kâğıt-makas OLED’de oynar. Çift alkış merak yüzü ve iki nota üretir. Bas-konuş Buton 1’de. Sohbet modu varsayılan kapalı ve yalnız cevaptan sonraki uygun turda butonsuz dinler. Dört sayaç yuvası, OLED sayaç ekranı, saatli geçici alarm, 23.00–07.00 gece modu ve dört yerel melodi var. Gece sayaç anonsu tam seste kalır. [Firmware](../../firmware/pitircik_ana/pitircik_ana.ino)
- **Mobil.** Pıtırcık (canlı yüz, durum ve hızlı eylemler), Sohbet (yazılı soru ve son 50 konuşma turu), Asistan (sayaçlar, oyunlar, yapılacaklar), Ayarlar (kontroller, günlük soru sayısı, ortalama ilk ses ve ruh grafiği), Bağlantı ve ayrı QR eşleştirme ekranı. Tailscale erişimi ve nabızla komut onayı var. [Ekranlar](../../mobil/app) · [Mobil API](../../kopru/uygulama_api.py)

## 3. Öneriler ve sıralama

Puan = **değer × kolaylık ÷ risk**. Her ölçüt 1–5. Yüksek kolaylık daha az işi, yüksek risk daha büyük bozulma ihtimalini gösterir. Eşit puanda sunum önceliği belirleyici. Saat ve kaynak etkileri geliştirme tahminidir. Cihaz testleri uygulama görevi içindir.

| İş ve katkı | Puan | Yer / iş | Risk, maliyet ve kaynak etkisi | Doğrulama |
|---|---:|---|---|---|
| **A. Salon ağı ve USB yedeği.** Kopmaları azaltır. | 5×5÷1 = **25** | Ağ / 1–2 sa | Düşük. Mevcut donanımla ek ücret yok. Mobil veri tarifeye bağlı. Kart kaynakları aynı. | Ağ kapısı birim testi, iki bağlantıda nabız ve telefon onayı. |
| **B. T8/T15 kabul provası.** Hızı ve kararlılığı ölçer. | 5×4÷1 = **20** | Mevcut araçlar / 2–3 sa | Düşük. Canlı kullanım maliyeti §3.8’de. Kart kaynakları aynı. | Ölçüm birim testi, kullanıcı sesiyle 10 tur, 30 dk cihaz. |
| **C. BTS421 gösterisi.** Sensör ve kural etkisi görünür. | 4×5÷1 = **20** | Komutlar ve senaryo / 1–2 sa | Düşük. Yerel bölüm ücretsiz. Kart kaynakları aynı. | MOD değerleri ve çevrimdışı tam prova. |
| **D. Az araç ve sabit talimat.** Fazladan model turunu azaltır. | 5×3÷2 = **7,5** | Köprü / 4–7 sa | Orta. Türkçe niyet kaçabilir. Daha az token ve ağ yükü, kart aynı. | Sahte istemciyle araç testleri, cihazda aynı T8 örnekleri. |
| **E. Harcama göstergesi.** Kredi kullanımını gösterir. | 3×4÷2 = **6** | Köprü / 3–5 sa. Mobil kart +2–3 sa ve APK. | Düşük-orta. Küçük JSON, ek API çağrısı yok. | Eksik usage, tarih geçişi, çok tur ve yeniden deneme. |
| **F. Yeni OLED ifadesi veya alkışta Buton 1 işareti.** Robotun tepkisini daha açık yapar. | 3×4÷2 = **6** | Firmware / ifade 2–3 sa, alkış işareti 1–2 sa | Düşük-orta. +1–5 KiB flash, az RAM/CPU, token yok. | Süre ve öncelik testi, OLED ve Buton 1 provası. |
| **G. Yerel kendini tanıtma.** Her gösteride aynı açılış. | 4×3÷2 = **6** | Firmware / 3–5 sa | Orta. OLED ve notayla +2–8 KiB. 4 sn ADPCM eklenirse yaklaşık +32 KB. | Çevrimdışı başlat, kes, normal kayda dön. |
| **H. Yerel Türkçe kadın TTS.** Bağlantı kesilince hazır metni okur. | 4×3÷2 = **6** | Köprü / 4–7 sa | Orta. Ücretsiz adaylar, ses için onay. Laptopta ~61–64 MB/model + motor, kart aynı. | Sahte TTS hatası, ses biçimi, cihazda internet kapalıyken anons. |
| **I. Nabız kimlik doğrulaması.** Robot durumunu ve teslimi korur. | 5×3÷3 = **5** | Köprü + firmware / 5–8 sa | Orta. Yanlış eşlemede bağlantı kesilir. HMAC için tahmini +2–15 KiB flash, onlarca bayt ağ yükü, token yok. | Anahtar ve sıra kontrolleri için Flask testi ve cihazda anahtar değişimi. |
| **J. Bilmece / mini sınav.** BTS421 için kısa etkileşim. | 3×3÷2 = **4,5** | Firmware / 4–6 sa | Orta. +3–12 KiB, az bellek, yerel soru ve cevap, token yok. | Üç soru, zaman aşımı, buton ve iptal. |
| **K. Mobil gece, melodi ve geçmiş.** Kontroller görünür olur. | 3×3÷2 = **4,5** | Köprü + mobil, bazı işlerde firmware / özellik başına 2–7 sa, APK | Orta. Küçük alanlar ve yerel eylemler, token gerekmiyor. | Kuyruk onayı, dinlerken reddetme, geçmiş saklama sınırı. |
| **L. Kalıcı ve tekrarlayan alarm.** Yeniden başlatmada geri yüklenir. | 4×3÷3 = **4** | Köprü + firmware / 8–12 sa, mobil liste +4–7 sa ve APK | Orta. Çift/geç alarm. +5–20 KiB flash, küçük kayıt. Zamanlama için token yok. | Saat, yeniden başlama, dolu sayaç, kopma ve tek çalma. |
| **M. Gerçek ses akışı.** İlk PCM bloğuyla çalmaya başlar. | 5×2÷3 = **3,3** | Köprü + firmware / 10–18 sa | Orta-yüksek. Ses kopması. +10–35 KiB, 100–250 ms için 3,2–8 KB PCM. Ücret modele bağlı. | Yapay akış, ağ gecikmesi, kesinti ve T8 karşılaştırması. |
| **N. MPU6050 ile evet/hayır.** Eğerek veya sallayarak seçim. | 3×2÷3 = **2** | Firmware / 5–8 sa | Orta. Uyku/sersemlikle çakışabilir. +2–8 KiB, küçük durum belleği, token yok. | Kayıtlı sensör örnekleri ve art arda cihaz turu. |
| **O. Alarm olay bildirimi.** Telefon çalma olayını görür. | 3×2÷3 = **2** | Firmware + köprü + mobil / 6–10 sa ön plan, arka plan +6–10 sa. APK. | Orta. İzin, tekrar ve gizlilik. Küçük JSON, arka planda dış taşıyıcı gerekir. | Çift teslim, izin reddi, ekran kapalı, kaçırılan alarm. |
| **P. OTA.** Gelecekte kablosuz güncelleme. | 2×2÷4 = **1** | Firmware, çekmeli yöntemde köprü de / 6–10 sa temel, 12–20 sa güvenli sürüm | Yüksek. +20–80 KiB veya TLS/imzayla +50–150 KiB. İmaj başına ~2,6 MB ağ. | İmza, kesinti ve geri dönüş. |
| **Q. Uyandırma kelimesi.** Butonsuz ilk konuşma. | 3×1÷5 = **0,6** | Firmware / 16–30 sa hazır model denemesi + özel model tedariki | Yüksek. Sürekli DSP ve ayrı model bölümü. Yanlış tetikte API maliyeti. Özel model ücretli. | Gürültü, kendi hoparlörü, yanlış tetik, heap ve T15. |

Firmware tabanı **2.603.272 / 3.145.728 bayt**. Derleme raporunda %82, oran olarak yaklaşık %82,76 ve 530 KiB boşluk. Küçük çizim ve komutlar genelde %83 civarında kalır. Kesin oran aynı bölümle derlenince belli olur. Yeni pin kullanılmaz. Ses çıkışı 16 kHz s16le mono, onaylı ses `sage` ve hız 1,15. Konuşma örnekleri ve anahtarlar özel kalır.

### 3.1 Gecikme ve T8

Bu kopyada günlüğü olan tek gün 10 Aralık. `sureler.ilk_ses` bulunan 20 turun medyanı **7,60 sn**, p90 değeri **9,29 sn**, ≤4 sn sayısı **3/20**. `stt > 0` olan altı turda medyan **8,16 sn**, p90 **10,50 sn**, ≤4 sn **0/6**. Bu altı turda evre medyanları STT **1,77 sn**, LLM **4,09 sn**, toplam TTS **2,33 sn**. TTS süresine sonraki cümleler de girebilir. Evre medyanları doğrudan toplanmaz. `ilk_ses` köprüdeki ilk hazır PCM parçasını ölçüyor. Hoparlör ölçümü Wi‑Fi ve oynatmayı da içerir. Bu küçük örnek T8 kabulünün yerine geçmez. [Ölçüm kodu](../../kopru/pitircik_kopru.py) · [T8 şartnamesi](PITIRCIK_IS_DOSYASI.md)

**Yaklaşık 8.200 token nereden geliyor?** 10 Aralık’ta usage bulunan 19 tur `gpt-6-luna` kullandı. Medyan **8.963 giriş / 4.452 önbellek / 101 çıkış**. Tek çağrılı 4 turda giriş medyanı **3.086**, birden fazla çağrılı 15 turda **9.119**. Bu 15 turun 14’ünde iki, birinde üç çağrı var. Altı sesli turun beşinde iki, birinde üç çağrı var. `_token_ekle` bir sorunun model çağrılarındaki usage değerlerini topluyor. Talimat ve araç şemaları sonraki çağrıda yeniden sayılabiliyor. Sabit talimat 5.685 karakter (kabaca 1,1–1,9 bin token), 23 sıkıştırılmış JSON şeması 10.837 karakter (2,2–3,6 bin), örnek dinamik bölüm 763 karakter (150–260). Bunlar 3–5 karakter/token varsayımı. Son 10 soru ve JSON yanıtı, 70–120 token/tur varsayımıyla dolu hafızada 0,7–1,2 bin ekleyebilir. İleti biçimi, çıktı şeması, araç sonucu ve yeni soru ayrıca gider. Kesin payı sentetik aynı sorunun kontrollü varyantlarındaki usage ile ayır. [Ayarlar](../../kopru/ayarlar.py) · [İstek gövdesi](../../kopru/pitircik_kopru.py)

| Değişiklik | İlk sese tahmini katkı | Kalite riski ve deneme |
|---|---|---|
| Açık niyette araçsız veya 1–3 araçlı yol. Belirsiz istekte tam liste. | 0,2–0,7 sn girdi işleme. Gereksiz çağrı kalkarsa 1–3 sn. Harici arama beklemesi ayrıca kalkabilir. | “Bir de yarın?” gibi takipte yanlış karar. Türkçe ekler, olumsuz istek, güncel bilgi ve birleşik niyet için test. |
| Şema açıklamalarındaki tekrarları kısalt. | 0,1–0,4 sn. Yaklaşık 300–800 token/çağrı hedefi. | Birim, null, iptal veya yan etki kuralı kaybı. Tipleri, sınırları ve uyarıları koru. |
| Geçmiş yanıtta yalnız yanıt metnini gönder. Açık bağımsız soruda son 4–6 turu gönder. | 0–0,3 sn. Dolu oturumda yaklaşık 300–700 token. | Eski konuya dönüş bozulabilir. Belirsiz takipte 10 turu koru. |
| Sabit talimatı ve araç sırasını sabit tut. Saat, ruh, sayaç bağlamını daha sonra gönder. | Önbellek isabetinde 0,1–0,6 sn. | Alt kümeler isabeti bölebilir. 1.024 token eşiğini, yazma maliyetini ve isabeti ölç. |
| Mevcut `gpt-4o-mini-transcribe` ile `gpt-transcribe` karşılaştır. Sonra kayıt sürerken aktarımı dene. | Model sırası değişimi 0–0,5 sn. Eşzamanlı aktarım 0,3–1,2 sn. | Özel ad ve gürültü doğruluğu. Akışta iptali ve 6 sn sınırını koru, yalnız izinli kaydı gönder. |
| LLM’in doğrulanmış ilk cümlesini erken TTS’e ver ve küçük PCM bloklarıyla oynat. | Erken cümle 0,3–1,0 sn. PCM akışı 0,5–1,4 sn. | Kısmi JSON, geç araç kararı, ses boşluğu ve kademeli DSP. Önce araçsız akışta dene. |

Aralıklar mühendislik tahmini ve doğrudan toplanamaz. Bu örnekte 4 sn hedefi için köprü medyanından 4,16 sn kazanmak gerekiyor. Yalnız araç yönlendirmesiyle bu kazancı beklemiyorum. Mevcut sistem **LLM JSON’u bitince** `_ses_cevabi` ve `tts_cumleleri` ile cümleleri zaten paralel üretiyor. Robot `/audio/<id>?p=0` için pozitif uzunluk istiyor ve parçayı tamamen alıyor. Gerçek akış için bu sözleşme, yeniden örnekleme ve seviyeleme değişir. T8’i ilk anlamlı cevap sesiyle ölç. [OpenAI gecikme](https://developers.openai.com/api/docs/guides/latency-optimization) · [Önbellek](https://developers.openai.com/api/docs/guides/prompt-caching) · [Canlı STT](https://developers.openai.com/api/docs/guides/realtime-transcription) · [Akışlı TTS](https://developers.openai.com/api/docs/guides/text-to-speech)

### 3.2 Kalıcı alarm ve hatırlatıcı

`_alarm_kur` saati 30 sn–48 saat aralığında bir `hatirlatma` süresine çeviriyor. `SayacKaydi` RAM’de, bitiş `millis()` ile. Sıradan nabız teslimi 30 sn ömürlü ve robot oturumu değişince düşüyor.

- **Köprü merkezli.** Git dışı `kayitlar/alarmlar.json`, kilit ve atomik yazım. Alarm kimliği, UTC hedef, `Europe/Istanbul`, tekrar ve durum tutulur. Her gün 08.00 bir sonraki yerel güne göre hesaplanır. Nabız yaklaşan alarmı robotun mevcut sayaç yuvasına taşır. Robot yeniden başlarsa yeni oturuma kalan süre gönderilir. Kuyruk doluysa beklemede göster ve tekrar dene. İptal/değişiklik, robotta kurulu sayacı alarm kimliğiyle temizler.
- **Robot kapalıyken.** En çok 5 dk geçmişse ilk bağlantıda bir kez gecikmiş alarm. Daha eski olay “kaçırıldı”, günlük alarm sonraki güne geçer. “Kuruldu” ile “çalma başladı” ayrı olaylar. Onay kaybında aynı olay kimliğini kullan. Çalma başladıktan hemen sonra güç kesilirse kesin teslim bilgisi belirsiz kalır. Küçük kalıcı son-olay kaydı veya belirsiz olayda yeniden çalmama kuralı gerekir.
- **Preferences merkezli.** Mutlak zamanı karta yaz ve köprüden ilk güvenilir saat gelince hesapla. Bir kez kurulmuş alarm ağ kesilse de yerel zil/ekranla çalışabilir. Güç kaybından sonra ilk saat gelmezse bekler. Yalnız oluşturma, iptal ve olayda yaz. İki bağımsız kayıt iptal ve eşzamanlamayı zorlaştırır. Bu nedenle köprüyü ana kayıt olarak öneriyorum. [Preferences](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/preferences.html)

İlk sürüm hazır anons kullanabilir. Kişisel metni kalıcı kayda almadan önce saklama ve silme kuralı gerekir. Zamanlama için LLM gerekmez. Özel anonsu mevcut TTS üretirse maliyet doğabilir.

### 3.3 Salon ağı

ESP32-S3 2,4 GHz kullanır. Tek radyonun yurt Wi‑Fi’si ile etkin noktayı paylaşması güçlü aday neden. Görülen **703 ms** hata, `robotNabiz` içindeki 700 ms bağlantı zaman aşımına yakın. Tek hata bu nedeni ispatlamaz. Prova sırasında yerel nabız ve internet gecikmesini ayrı ölç. [ESP32-S3 veri sayfası](https://documentation.espressif.com/esp32_s3_datasheet_en.pdf)

| Seçenek | Kurulum | Risk ve maliyet |
|---|---|---|
| **1. Ethernet → laptop → Windows 2,4 GHz** | Salon Ethernet’ini doğrula. Windows Mobil Etkin Nokta kaynağını Ethernet, bandı 2,4 GHz seç. Mevcut robot ağı ve köprü adresiyle nabız/eşleşmeyi kontrol et. | Port, kablo veya ağ yetkisi gerekebilir. Portal/politika interneti engelleyebilir. Mevcut ekipmanla ücretsiz. |
| **2. Telefon USB internet → laptop → Windows 2,4 GHz** | Veri taşıyan USB kablosuyla telefonu laptopa bağla. Mobil veri ve USB paylaşımını aç. Windows’ta paylaşım kaynağını USB ağ bağdaştırıcısı olarak seç. | Çekim, kota ve ısınma. Robotun ağı aynı kalır. |
| **3. Telefon 2,4 GHz etkin noktası** | Özel 2,4 GHz ağ aç. Laptop ve robotu bağla. Laptopun IP’sini sabitleyebiliyorsan sabitle. Sonraki cihaz görevinde gerekirse `/kopru` ve yalnız bu özel ağın izinli aralığını ayarla. | İstemci yalıtımı laptopu görünmez yapabilir. IP değişebilir. Telefon uygulamasını/Tailscale yolunu ayrıca dene. |
| **4. Ayrı mini yönlendirici** | WAN’a Ethernet veya desteklenen USB interneti bağla. Robot için özel 2,4 GHz LAN aç. Laptopu LAN’a al ve DHCP rezervasyonu kullan. | Cihaz ve güç gerekir. Tek radyolu tekrarlayıcı modu aynı sorunu taşıyabilir. Hazır cihaz varsa prova et. |

Ağ kapısı kampüs ağına açılmaz. Tailscale’den yalnız uygulama uçları ve `/ping` erişilebilir kalsın. Aynı süreyle `HTTP -1` sıklığını, nabız yaşını ve telefon komut onayını karşılaştır. [Windows etkin nokta](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/use-your-windows-device-as-a-mobile-hotspot) · [Android paylaşımı](https://support.google.com/android/answer/9059108) · [Yönlendirici bağlantıları](https://docs.gl-inet.com/router/en/4/interface_guide/internet/) · [Tailscale](https://tailscale.com/docs/reference/connection-types)

### 3.4 Kablosuz firmware güncelleme

`ciktilar/firmware/partitions.csv` içinde 2 × 3 MiB `app0/app1`, 8 KiB `otadata` ve FAT bölümü var. Mevcut imaj iki yuvaya da sığar. Güncelleyici çalışmayan yuvaya yazar. Geri dönüş ve yeni uygulamayı geçerli sayma, bootloader ve derleme ayarına bağlı.

- **ArduinoOTA.** Laptop yüklemeyi başlatır. İlk OTA destekli sürüm için USB gerekir. Güçlü ayrı parola ve kısa hizmet penceresi. Erişim yalnız özel etkin nokta ağında. mDNS ve güvenlik duvarı ayrı prova ister. İmaj doğrulaması için ayrıca imza gerekir. Tahmin +20–80 KiB ile **%83–85**, birkaç KiB blok tamponu ve ağ yığını. [ArduinoOTA örneği](https://github.com/espressif/arduino-esp32/blob/master/libraries/ArduinoOTA/examples/BasicOTA/BasicOTA.ino)
- **Köprüden çekmeli OTA.** Robot kullanıcı isteğiyle imzalı imajı çeker. Kart/bölüm uyumu, sürüm, boyut ve imzayı doğrular. HTTPS’te sertifika doğrulaması gerekir. Yerel HTTP’de imzalı manifesto ve imaj doğrulaması zorunlu olmalı. Tailscale uygulama uçlarından açılamaz. Tahmin +50–150 KiB ile **%84–88**. TLS eklenirse onlarca KiB heap gereksinimi ölçülmeli. Boştayken akıtarak yaz. İmza hatası, güç kaybı ve ilk açılış öz-testiyle geri dönüş provası yap. [Espressif OTA](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/system/ota.html)

Sunum katkısı düşük. USB yüklemesi kurtarma yolu olarak kalmalı. Demo kartında eFuse veya bölüm tablosu denemesi yapma.

### 3.5 Uyandırma kelimesi

WakeNet9 ESP32-S3’te çalışır ve 16 kHz girdi alır. Resmî hazır seçeneklerde “Pıtırcık” için doğrulanmış Türkçe model bulamadım. Espressif özel model için bir defalık ücret ister. Yönteme göre örnek toplama ve birkaç haftalık eğitim gerekebilir. Türkçe kabulü ve fiyatı sağlayıcıdan doğrulanmalı. [WakeNet](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/wake_word_engine/README.html) · [Özel model süreci](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/wake_word_engine/ESP_Wake_Words_Customization.html)

ESP-SR’nin belgelenen yolu ayrı `model` bölümü ister. Örnekteki 6.000 KiB boyut seçilen modele göre değişir. FAT alanından yer ayırmak ve yeni bölüm tablosunu ilk kez yazmak gerekir. İki uygulama yuvasını koru. Ek uygulama imajı ve flash yüzdesi henüz bilinmiyor. Korvo ölçümünde WakeNet9 iki kanalda **16 KB iç RAM + 324 KB PSRAM**, 32 ms karede 3 ms (bir çekirdeğin yaklaşık %9’u). Tek mikrofonlu düşük maliyetli AFE örneği **60 KB iç RAM + 740 KB PSRAM** ve besleme/okuma için ayrı %8,8/%9,8 CPU ölçümü veriyor. Bu değerleri doğrudan toplama. Pıtırcık’ta ses ve ağ görevleriyle birlikte ölç. [Model bölümü](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/flash_model/README.html) · [Kaynak ölçümü](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/benchmark/README.html)

24 Aralık için bas-konuş gerçekçi. Çift alkışta Buton 1 işareti göstermek veya ayrı nota kullanmak küçük bir iyileştirme. Alkışla kayıt başlatmak gürültüde yanlış tetik riskini geri getirir. Laptopta yerel kelime tanıma sürekli ses aktarımı gerektirir ve ağ/gizlilik hedefiyle düşük öncelikli. Sonraki cihaz denemesinde mikrofon durumunu göster, geçerli yerel tetikten önce ses gönderme, robot konuşurken algılamayı engelle.

### 3.6 Mobil uygulama

Kurulu APK’nın ekranları sabit. Köprüye bir uç eklemek yeni düğme oluşturmaz. [Mobil istemci](../../mobil/src/api/istemci.ts)

| İstek | Köprü ve firmware | APK |
|---|---|---|
| Alarm kurma ve liste | Saatli alarm için anahtarlı okuma/kurma/iptal uçları. Geçici sürüm mevcut sayaç eylemini kullanabilir. Kalıcılık için §3.2’deki firmware teslim/olay desteği. | Yeni form ve liste için **evet**. |
| Şarkı/dans düğmeleri | Şimdiki Sohbet ekranındaki soru asistan aracını kullanabilir ve token harcar. Ücretsiz doğrudan düğme için API ucu ve firmware’de nabızdan gelen `melodi`yi ağ görevinin çalma yoluna aktar. Mevcut `melodiCal` soru cevabından sonra çağrılıyor. | Düğme için **evet**. |
| Gece modu anahtarı | Firmware’in uzak izin listesinde `/gece` var. Komut göndermek için köprüde `_komut_cevir` yeterli. Anahtarın gerçek konumunu göstermek için firmware nabzına `gece` ve API durumuna alan ekle. | Yeni anahtar için **evet**. |
| Geçmiş | Son 50 tur zaten görünüyor. Köprüde saklama/maskeleme kuralı mevcut istemciyle çalışabilir. Arama, filtre veya silme düğmesi için uç ve arayüz gerekir. | Yalnız saklama için **hayır**, arayüz için **evet**. |
| “Robot alarmı çaldı” | Olay firmware’den gelir. Açık uygulamada var olan yoklamaya olay kimliği ekle. Telefonun saatli yerel bildirimi kendi planını bilir. Arka planda gerçek olay için FCM/Expo gibi taşıyıcı, izin ve teslim yönetimi gerekir. | **Evet**, arka plan için yerel modül/yapılandırma da gerekir. |

Olay kimliği tekrarı önler. Telefon ekranı için genel alarm metni yeterli. Yetki reddini, uygulama kapalıyken teslimi ve kaçırılan alarm durumunu ayrı ayrı dene. [Expo SDK 58 bildirimleri](https://docs.expo.dev/versions/v58.0.0/sdk/notifications/) · [Push kurulumu](https://docs.expo.dev/push-notifications/push-notifications-setup/)

### 3.7 Sunumda küçük ekler

- **1–2 sa, BTS421 akışı.** MOD ekranında 3 girdi, 2 çıktı ve ateşlenen kurallar. Bir dokunuş ve eğik bakış. Kontrollü `/bulanik` denemesiyle kuralı yeniden göster.
- **2–3 sa, yeni OLED ifadesi.** “Doğru cevap” için onay işareti ve kısa göz hareketi. `ifadeler.h` ve `uiTask`. Buton 1’e öncelik ver.
- **3–5 sa, kendini tanıtma.** 15–20 sn yerel sahne, OLED’de üç kısa başlık ve mevcut notalar. Kısa bir konuşma eklenecekse ADPCM bütçesi ve ses onayı gerekir. `/demo` mevcut profil olarak kalır.
- **4–6 sa, üç soruluk bilmece/sınav.** Örneğin bulanık mantık girdileri ve OLED’in görevi. Sorular ve puan yerel, seçim butonla. Mevcut oyun çizimlerini kullan.
- **5–8 sa, eğerek evet/hayır.** `hareket.h` içindeki `bakX/bakY` alanlarından, yalnız oyun sırasında sabit tutulan sol/sağ hareketi oku. Ortaya dönmeden ikinci seçim sayma. Sallamayı önce normal duygu tepkisi olarak göster. Oyuna alınırsa normal tepkiyi o sahneyle sınırla. Cihazı masada tut, kablolara dokunma.

### 3.8 Güvenlik ve maliyet

**Robot kimliği.** `_ag_kapisi` ağ kaynağını, `robot_nabiz` gövdeyi doğruluyor. Robot kimliğinin ayrı anahtarı yok. Aynı özel ağa yetkili bir başka cihaz robot durumunu ve teslimi etkileyebilir. Rastgele, mobil anahtardan ayrı bir cihaz sırrı robotta Preferences’ta, köprüde erişimi sınırlı yerel depoda veya Windows ortamında saklanabilir. Düz HTTP’de sabit anahtarı her pakete koymak yerine HMAC ile gövde, oturum ve artan sıra doğrulansın. Robot köprü cevabını da doğrulasın. Denetim durum ve kuyruk güncellemesinden önce çalışsın. Mevcut ağ kapısı ve mobil anahtar korunsun. [Nabız ve teslim](../../kopru/uygulama_api.py) · [Preferences](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/preferences.html)

**Soru başı örnek.** TL hesabında **1 USD = 50 ₺ varsayıldı**. Fatura kuru, vergi, önbelleğe yazma ve tekrarlar ayrıca etkiler.

- LLM. `gpt-6-luna` standart giriş/önbellek/çıkış fiyatı milyon token başına 0,20 / 0,02 / 1,00 USD. 8.963 giriş, 4.452 önbellek ve 101 çıkışla **0,00109 USD**. 30 dk önbelleğe yazma 0,25 USD/milyon. Günlük yazılan token’ı ayrı göstermiyor. [OpenAI fiyatları](https://developers.openai.com/api/docs/pricing) · [Önbellek](https://developers.openai.com/api/docs/guides/prompt-caching)
- STT. `gpt-transcribe` yaklaşık 0,0045 USD/dk, `gpt-4o-mini-transcribe` 0,003 USD/dk. İlk model ve işlenmiş 3–6 sn sesle **0,00023–0,00045 USD**. [STT fiyatları](https://developers.openai.com/api/docs/pricing?latest-pricing-expanded=true)
- TTS. `gpt-4o-mini-tts` milyon token başına 0,60 USD metin girişi ve 12 USD ses çıkışı. Varsayımsal 100–250 metin ve 125–250 ses token’ı için **0,00156–0,00315 USD**. Ses token’ları günlükte ölçülmedi. [TTS tarifesi](https://developers.openai.com/api/docs/models/gpt-4o-mini-tts)
- Toplam **0,0029–0,0047 USD**, yaklaşık **0,14–0,23 ₺/sesli soru**. Aynı örnekle 300 soru yaklaşık **43–70 ₺**. Yazılı soruda STT ücreti yok. Yavaş STT/TTS için başlayan ikinci istek arka planda sürüp faturalandırılabilir. Araçlı LLM mevcut kodda yarışa sokulmuyor.

**Gösterge.** Anahtarlı `/uygulama/istatistik` için günlük model, giriş/önbellek/çıkış ve çağrı adedi. Günlük metnini taşımadan sayıları topla. STT’de işlenmiş saniye, TTS’de sentezlenen saniye veya varsa usage göster. Başlayan tekrarları da say. Eksik ölçümü “ölçülmedi”, TL değerini “tahmini” göster. Laptop/API tarafı köprüyle yapılabilir. Seri `/durum` için firmware protokolü, mobil kart için yeni APK gerekir. 300 günlük sınırı koru ve ölçüm için OpenAI çağrısı başlatma.

### 3.9 Yedek ses

Sıra OpenAI → Windows Tolga → Edge Emel. Cevap metni hazırken yerel yedek internetsiz okuyabilir. STT ve LLM de kesildiyse robotun yerel hazır cümleleri devreye girer. Windows sağlayıcısı ilk kurulu Türkçe sesi seçiyor ve 16 kHz mono 16 bit WAV kabul ediyor. [Windows yedeği](../../kopru/tts_windows.py) · [Köprü ses yolu](../../kopru/pitircik_kopru.py)

| Seçenek | Doğallık, süre ve kurulum |
|---|---|
| **Windows Tolga** | Mevcut, çevrimdışı, ek kurulum 0 MB. Bağlamda ~0,5 sn ölçüm, kod tavanı 4 sn. Anlaşılır erkek ses. Microsoft’un Türkçe Windows tablosunda kadın seçenek görünmüyor. Windows ile gelir, proje içinde dağıtılmaz. [Windows ses listesi](https://support.microsoft.com/tr-tr/accessibility/windows/narrator/appendix-a-supported-languages-and-voices) |
| **Piper Antalia medium** | Önce denenecek çevrimdışı kadın ses. 60,6 MB ONNX, motor ve metin normalleştirici ayrıca. Üretici kartına göre 22,05 kHz mono, okuma tonu ve fonem kurallarına bağlı vurgu. Ağırlıklar CC BY 4.0, atıf gerekir. Piper motoru GPL-3.0 veya üstü. [Model kartı](https://huggingface.co/ozgurguler/piper-tr-antalia-medium) · [Motor lisansı](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md) |
| **Piper İlkiz medium** | Çevrimdışı kadın ses adayı. 63,5 MB ONNX + motor. Model kartında MIT yazıyor, eğitim verisi ve ses kalitesi daha az belgelenmiş. Dağıtımdan önce veri kökeni ve lisansı doğrula. [Model kartı](https://huggingface.co/ilkeraktuna/piper-tts-tr-ilkiz-medium) · [Boyut](https://huggingface.co/ilkeraktuna/piper-tts-tr-ilkiz-medium/tree/main) |
| **Edge Emel** | Kadın ses, ağ gerekli. Mevcut FFmpeg ve bağımlılıklar yeterliyse ek model diski yok. Kod bütçesi 8 sn. Azure listesi Emel’i doğruluyor. Edge yolu için süreklilik taahhüdü varsayma. [Microsoft ses listesi](https://learn.microsoft.com/tr-tr/azure/ai-services/speech-service/language-support) |

Piper için laptopta sıcak başlangıç hedefi **≤0,7 sn**, soğuk **≤2 sn**. Bunlar ölçülmedi. Gerçek RAM’i ve süreyi saatler, sayılar ve BTS421 kısaltmalarıyla ölç. Sahte TTS hatasıyla yedek yolu çalıştır, PCM’i 16 kHz s16le mono’ya dönüştür ve mevcut DSP ile sesi eşle. Aynı cevapta ses değişimi duyuluyorsa tek sağlayıcıyla tamamlama davranışını sına. Ana ses seçimi için kullanıcı onayı gerekir.

## 4. 24 Aralık’a kadar önerilen dört iş

### 4.1 Salon ağını ve USB yedeğini prova et

1. `belgeler/DEMO_SENARYOSU.md` ile `belgeler/README_TAKIM.md` akışını kullan. Önce Ethernet, sonra USB paylaşımı. `kopru/pitircik_kopru.py` içindeki `_ag_kapisi` özel ağla sınırlı kalsın.
2. Her iki yolda 5–10 dk `robotNabiz` ve `/uygulama/durum` gözlemi. Aynı mobil eylemin teslim onayını karşılaştır. Laptop internetini ve yerel robot ağını ayrı değerlendir.
3. Ağ kapısının mevcut Flask testlerini `kopru/test_kopru.py` ile anahtarsız doğrula. Cihazda ağ değişiminden sonra nabız, telefon onayı ve çevrimdışı yedeği dene. Ethernet yoksa USB ana plan.

### 4.2 T8 ve T15’i yeni yazılımla tamamla

1. `belgeler/referans/PITIRCIK_IS_DOSYASI.md` ve `belgeler/ROBOT_GELISTIRME_GOREV.md` ölçütleriyle 10 sabit soru. En az 8 doğru transkripsiyon. “Merhaba Pıtırcık” için ilk cevap sesi ≤4 sn. Diğer dokuz turun hoparlör sürelerini de yaz. Buton bırakma ve duyulma anını aynı kronometreyle gözet. `_kayit` köprü süresini karşılaştırmak için kullanılabilir.
2. `araclar/test_dayaniklilik.py` ile sayım ve `t15_karar` testleri. Ardından `araclar/dayaniklilik.py` ile 30 dk, 15 planlı soru ve 10 sn durum örneği. Hedef ≥14 yanıt, ≥%90 erişim, 0 reset, en düşük 100.000 bayt boş heap, en çok 20.000 bayt net düşüş ve 60 sn’yi geçmeyen görülme boşluğu. 9 Aralık tam koşusu 11/15 ile kalmıştı. Yeni cihaz kabulü açık. [Önceki koşu](PITIRCIK_YAZILIM_INCELEME_RAPORU.md)
3. Bir oturumda 10+15 canlı soru, 20 sınırını aşar ve önceden onay gerektirir. Sonuç için doğru sayısı, süre ve durum yeterli. Konuşma metni rapora girmez.

### 4.3 BTS421 gösterisini mevcut parçalarla kur

1. `belgeler/DEMO_SENARYOSU.md` akışı. Dokunma → MOD ekranı → `/bulanik` ile kuralı yeniden göster → OLED oyunu veya dans. İnternet kesilirse yerel yüz, sensör, MOD, nefes ve hazır cevap.
2. `uiTask`, `printStatus`, `ifadeler.h` ve `hareket.h` bu çıkışları karşılıyor. Zaman kalırsa alkışta Buton 1 işareti küçük ek. `araclar/test_alkis.cpp` ile algılama davranışını koru.
3. Cihazda çevrimiçi ve çevrimdışı tam prova yap. Buton 1’le iptali dene. Sunum görünümünde eşleştirme QR’ı ve günlük ekranı kapalı olsun.

### 4.4 Küçük gecikme iyileştirmesini ölç

1. `kopru/pitircik_kopru.py` içinde `llm_cagri`, `_llm_kw`, `_sayac_ekran_istegi` ve `_token_ekle` üzerinden ilerle. `kopru/ayarlar.py` sabit ve dinamik bağlamı ayrı iletilere alabilir. `kopru/asistan_araclari.py` tekrar eden şema metnini kısaltsın.
2. Az araçlı yolu birkaç açık niyetle sınırla. Belirsiz niyette eski akış. İlk denemede hafıza sınırını ve ses sözleşmesini koru. Yanlış yönlendirmede otomatik ikinci LLM turuna güvenme.
3. `kopru/test_kopru.py` ve `kopru/test_zeka.py` içinde sahte modelle güncel bilgi, olumsuz komut, takip sorusu, sayaç ve arama verisi testleri. Cihazda aynı ağ ve T8 setiyle önce/sonra ölç. En az 8/10 doğru, temel araçlar çalışıyor ve hoparlör medyanı en az 0,5 sn düşüyorsa değişikliği tut. **20 Aralık** dondurma hedefi. Kazanç yoksa sunumda bilinen kararlı sürümü kullan.

## 5. Sunumdan sonraya bırakılacaklar

- **6 Ocak 2027’den önce ses geçişi.** `gpt-4o-mini-tts` kapanıyor. `tts_realtime.py` ve `PITIRCIK_TTS_SAGLAYICI=realtime` yolu zaten var. Mevcut sesi, Türkçe kelime doğruluğunu, süreyi ve maliyeti karşılaştır. Realtime Mini ses çıkışı 20 USD/milyon token. `gpt-5-mini` metin yedeği 11 Aralık 2026’da, `gpt-5.4-nano` ise 1 Nisan 2027’de kapanıyor. Sunum öncesi sahte hatalarla mevcut fallback sırasını kontrol et. Pahalı modele kendiliğinden geçme. [Kapanış tarihleri](https://developers.openai.com/api/docs/deprecations) · [Realtime fiyatı](https://developers.openai.com/api/docs/pricing)
- **Nabız doğrulaması ve maliyet göstergesi.** Özel ağda anahtar devri ve sürüm uyumu için prova yap. Gece modu, melodi düğmesi ve geçmiş iyileştirmelerini sonraki mobil derlemeye al.
- **Kalıcı alarm, mobil liste ve bildirim.** Önce yeniden başlama, iptal ve tek çalma. Ardından yeni APK.
- **Yerel kadın ses, akışlı PCM, OTA ve WakeNet.** Her birini kendi kaynak ve geri dönüş testiyle değerlendir.
- **Yeni yüz, yerel tanıtma, mini sınav ve eğim oyunu.** Temel gösteri akışı kararlı olduktan sonra ekle.

## 6. Yapılmaması gerekenler

- Kampüs ağını veya Tailscale’den robot/soru uçlarını açma. Port yönlendirme, geniş CIDR ve açık OTA gizlilik ve kredi riskini büyütür.
- Araştırma sırasında COM5’e veya çalışan köprüye müdahale etme. OpenAI’ye canlı istek gönderme, paket kurma veya kod değiştirme. Sonraki provada 300 günlük sınır ve canlı soru onayı geçerli.
- `Huge APP`, FFat, GPIO 17 ve diğer yasaklı pinleri kullanma. Amfiye 24 kHz gönderme, kablo düzenini değiştirme. Büyük ses varlıkları 3 MiB yuvayı daraltır.
- Sürekli mikrofon sesini buluta gönderme. Daha pahalı model ve yeni ücretli servis için onay gerekir. Gemini ve ElevenLabs proje dışında kalır.
- Geçmiş, alarm ve bildirimle kişisel metinleri veya anahtarları dışarı taşıma. Son gün firmware, APK, ses veya bölüm tablosu değişikliğine dayanma.

## 7. Kaynaklar

- Yerel temel. [10 Aralık bağlamı](CODEX_BAGLAM_10_ARALIK.md) · [Takım kılavuzu](../README_TAKIM.md) · [Kurallar](ROBOT_GELISTIRME_BAGLAM.md#1-kesin-kurallar-pazarlık-yok) · [T8/T15 şartnamesi](PITIRCIK_IS_DOSYASI.md)
- OpenAI. [Fiyatlar](https://developers.openai.com/api/docs/pricing) · [TTS tarifesi](https://developers.openai.com/api/docs/models/gpt-4o-mini-tts) · [Kapanış tarihleri](https://developers.openai.com/api/docs/deprecations) · [Önbellek](https://developers.openai.com/api/docs/guides/prompt-caching) · [Gecikme](https://developers.openai.com/api/docs/guides/latency-optimization)
- Espressif. [ESP32-S3](https://documentation.espressif.com/esp32_s3_datasheet_en.pdf) · [Preferences](https://docs.espressif.com/projects/arduino-esp32/en/latest/api/preferences.html) · [OTA](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/system/ota.html) · [WakeNet](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/wake_word_engine/README.html) · [Model bölümü](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/flash_model/README.html) · [Kaynak ölçümü](https://docs.espressif.com/projects/esp-sr/en/latest/esp32s3/benchmark/README.html)
- Ağ ve mobil. [Windows etkin nokta](https://support.microsoft.com/en-us/windows/experience/connectivity-networking/use-your-windows-device-as-a-mobile-hotspot) · [Android paylaşımı](https://support.google.com/android/answer/9059108) · [Mini yönlendirici modları](https://docs.gl-inet.com/router/en/4/interface_guide/internet/) · [Tailscale](https://tailscale.com/docs/reference/connection-types) · [Expo SDK 58](https://docs.expo.dev/versions/v58.0.0/sdk/notifications/)
- Yerel ses. [Windows Türkçe sesleri](https://support.microsoft.com/tr-tr/accessibility/windows/narrator/appendix-a-supported-languages-and-voices) · [Piper lisansı](https://github.com/OHF-Voice/piper1-gpl/blob/main/docs/LICENSING.md) · [Antalia](https://huggingface.co/ozgurguler/piper-tr-antalia-medium) · [İlkiz](https://huggingface.co/ilkeraktuna/piper-tts-tr-ilkiz-medium)
