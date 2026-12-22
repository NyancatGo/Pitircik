# Pıtırcık 🤖

**Dokunmayı ve hareketi hisseden, ruh hâlini bulanık mantıkla hesaplayan, Türkçe konuşan bir ESP32-S3 masa robotu.**

OLED gözleri duygusuna göre değişir. Bas-konuş düğmesiyle soru sorarsın, cevabı hoparlörden sesli verir. İnternet yokken bile karttaki hazır cümlelerle konuşmaya devam eder. Telefon uygulamasıyla robotu yönetir, sohbet eder ve hangi bulanık mantık kurallarının o anda çalıştığını canlı izlersin.

Bartın Üniversitesi · **BTS421 Robotik Programlama** final projesi · **MAT403 Bulanık Mantık** uygulaması

| Robot yazılımı | Telefon uygulaması | Bulanık mantık |
|:---:|:---:|:---:|
| **2.5** · ESP32-S3 N16R8 | **1.5.0** · Android 7.0+ (ARM64)<br>depodaki hazır paket 1.4.1 | **3 giriş · 2 çıkış · 12 kural** (Mamdani + ağırlık merkezi) |

**[Android APK’yı indir](https://github.com/NyancatGo/Pitircik/raw/refs/heads/main/ciktilar/mobil-1.4.1/Pitircik-1.4.1-arm64.apk)** · [Sunum rehberi](https://github.com/NyancatGo/Pitircik/raw/refs/heads/main/ciktilar/mobil-1.3.0/Sunum-Rehberi.html) · [Takım kılavuzu](belgeler/README_TAKIM.md) · [7–8 dakikalık demo senaryosu](belgeler/DEMO_SENARYOSU.md)

| İlk açılış · açık tema | Örnek mod · koyu tema | 1.4.0 ile gelenler |
|:---:|:---:|:---|
| <img src="belgeler/gorseller/mobil-1.4.0/ana.png" width="235" alt="Eşleştirme ve Keşfet ekranı"> | <img src="belgeler/gorseller/mobil-1.4.0/ornek.png" width="235" alt="Örnek modda robot yüzü ve ölçümler"> | **Keşfet** bölümünden altı araca ulaş. <br><br> **Deney masasında** yöntemleri karşılaştır ve ölçümleri CSV olarak dışa aktar. <br><br> **Karakter** ekranında ortak profili düzenle ve hareket oyununu dene. <br><br> **Sohbet** yazarken 200 karakter ve 250 UTF-8 bayt sınırını gösterir. |

*Görseller mobil web önizlemesinden alınmıştır. Örnek moddaki ölçümler temsilidir.*

> [!IMPORTANT]
> Profil kaydetme ve silme işlemlerinde çakışmaları önlemek için uygulamayla birlikte **aynı sürümdeki köprüyü** çalıştır. Mevcut 2.3 kartlarla temel özellikler çalışır. Oyunun yeni dokunma ve hareket sayaçları için robot yazılımını 2.5’e güncelle. Ek sensör gerekmez.

| Ne yapmak istiyorsun? | Nereden başlamalı? |
|---|---|
| Robot olmadan denemek | Örnek modu dene → Beyin → Simülasyon |
| İki karar yöntemini karşılaştırmak | [Deney masası ve ölçüm sonuçları](#deney-masası) |
| Pıtırcık'ın tepkilerini kişiselleştirmek | [Karakter ve hafıza](#karakter-ve-hafıza) |
| Kartı ve telefonu bağlamak | [Kurulum ve çalıştırma](#kurulum-ve-çalıştırma) |

## Son güncelleme · Robot ve köprü

Yeni yazılım, robot boşken kısa OLED jestleri gösteriyor. Bir konuşma, alarm veya sayaç devreye girdiğinde kart yeni otomatik jesti reddediyor. Jestler uyku sayacını sıfırlamıyor. **Kart artık 2.5 bildiriyor.** Köprü, OLED jesti desteğini durum mesajındaki `mimik` alanından tanıyor.

- **2.5 ile düzelenler:** Kısa basışlar kaçmaz. Konuşma sesi çift alkış sanılmaz. Köprü robottan sonra açılırsa saat ve `openai=var` kendiliğinden gelir. Robot konuşurken telefon da “konuşuyor” gösterir, melodi çalarken “çevrimdışı” göstermez.
- **Beyin ve Deney** ekranlarına hareket ile ilgisizlik süresi kesirli olarak ulaşır. Örneğin `/bulanik 4 0.2 15.9` için mutluluk yaklaşık 81,59 ve kural maskesi 396 olur.
- **Kumanda** uzun metni kesmeden uyarır. Üst sınır 200 karakterdir. Söyletme için 248, soru için 250 UTF-8 baytı kullanılabilir.
- **Ritmi yakala** son dakikadaki dokunuş sayısı 10’a çıktığında da yeni dokunuşları algılar. Hafif hareketten sonra robotu sabit tut ve bir sonraki işareti bekle. [Oyun ve ölçümler](belgeler/DENEY_VE_KARAKTER.md)

| Denemek istediğin özellik | Nasıl denersin? |
|---|---|
| OLED jestleri | Canlı yüzler açıkken seri monitörden `/mimik happy` gönder. Kalp gözleri yaklaşık 2,2 saniye görünür. |
| Kişisel yanıtlar | Profil oluşturduktan sonra “Beni hatırlıyor musun?” veya “Aramız nasıl?” diye sor. |
| Profil çakışması koruması | Başka bir telefon profili değiştirirse eski formun kaydı reddedilir. Ekranı yeniden açarak güncel bilgileri al. |

[Geçiş ve fiziksel prova kılavuzu](belgeler/ROBOT_DOGRULAMA.md) · [Derleme ve test sonuçları](#doğrulama-ve-testler)

## İçindekiler

- [Neler yapabiliyor?](#neler-yapabiliyor)
- [Sistem nasıl çalışıyor?](#sistem-nasıl-çalışıyor)
- [Bulanık mantık nasıl kullanılıyor?](#bulanık-mantık-nasıl-kullanılıyor)
- [Donanım](#donanım)
- [Kurulum ve çalıştırma](#kurulum-ve-çalıştırma)
- [Robotu kullanma](#robotu-kullanma)
- [Seri komutlar](#seri-komutlar)
- [Bulanık mantığı sınıfta göster](#bulanık-mantığı-sınıfta-göster)
- [Klasör yapısı](#klasör-yapısı)
- [Doğrulama ve testler](#doğrulama-ve-testler)
- [Sorun giderme](#sorun-giderme)
- [Güvenlik ve gizlilik](#güvenlik-ve-gizlilik)
- [Belgeler](#belgeler)

---

## Neler yapabiliyor?

### 🧠 Duygular ve bulanık mantık
- **Sevilme, sallanma ve ilgisizlik** girişlerinden her saniye **mutluluk** ve **enerji** hesaplar ([eFLL](https://github.com/alvesoaj/eFLL), Mamdani).
- Boştayken gözleri bu sonuca göre mutlu, yorgun ya da normal görünür. Çok sevilince gözleri kalp olur.
- **Buton 2** ile MOD ekranında giriş, çıkış ve çalışan kurallar görünür.
- Ruh hâli sohbete de yansır: köprü puanları kelimeye çevirip ("mutlusun, biraz yorgunsun") dil modeline verir.

### 🗣️ Sesli sohbet
- **Buton 1’e basılı tutup konuş**, bırakınca cevap gelir (0,5–6 sn kayıt, 16 kHz).
- Köprü sesi yazıya çevirir, cevabı yazar ve seslendirir. Cevap **cümle cümle** gelir: ilk cümle çalarken sonraki hazırlanır.
- **Konuşma hafızası:** robot açıkken son 10 soru-cevabı hatırlar (`/unut` ile sıfırlanır).
- **Sohbet modu:** robot cevabını soruyla bitirirse butona basmadan dinler (`/sohbet ac`).
- Cevap gecikirse araya "Bir saniye, bakıyorum..." gibi doğal dolgu cümleleri girer.
- **İnternet yoksa susmaz:** flash belleğe gömülü hazır cümlelerle çevrimdışı konuşur.

### 🛠️ Asistan araçları (köprüde)
- Hava durumu (Open-Meteo), zamanlayıcı, **Pomodoro**, hatırlatıcı, **saatli alarm**, yapılacaklar listesi, hesap makinesi, birim çevirme.
- Vikipedi özeti ve Google Haberler ile güncel konularda kısa bilgi.
- Sayaçları ve alarmları **robotun kendisi sayar**. Süre dolunca zil çalar ve mesajı söyler.

### 🎲 Oyun, müzik ve canlılık
- Zar, yazı tura, taş kâğıt makas: sonuç köprüde rastgele üretilir, ekranda animasyonla gösterilir.
- Şarkı ve ninni melodileri çalarken gözler dans eder.
- **Hareket algısı:** eğince o yöne bakar, yan yatırınca uyur, ters çevirince şaşırır, sert sallanınca başı döner.
- İki alkışla dikkati çekilir, ani seste irkilir, gece 23:00–07:00 arası ekranı ve sesi kısar.
- Konuşurken yazı yerine sesle açılıp kapanan bir ağız, cevap sonunda jest yüzleri (göz kırpma, yıldız göz, utanma…).

### 📱 Telefon uygulaması (Expo / React Native)
- **Pıtırcık · Sohbet · Asistan · Ayarlar** sekmeleri.
- **Beyin:** canlı ölçüm, etkin kurallar, üç girişli simülasyon ve beş değişkenin üyelik eğrileri.
- **Kumanda:** yüz ifadeleri, oyunlar ve melodiler.
- **Sunum:** köprü ve robot bağlantı göstergeleri, sunum profili ve hızlı kontroller.
- **Örnek mod:** robot olmadan bütün ekranları ve simülasyonu dener.
- QR kodla eşleştirme. Telefon robota değil, bilgisayardaki köprüye bağlanır.

---

## Sistem nasıl çalışıyor?

Pıtırcık üç parçadan oluşur. Ağır iş ve API anahtarı bilgisayarda kalır. Robot sensörleri, yüzü, bulanık mantığı, ses kaydını ve çalmayı yönetir.

```mermaid
flowchart LR
    subgraph R["ESP32-S3 robot"]
        S["Dokunma · MPU6050 · Butonlar"] --> F["Bulanık mantık<br/>eFLL, 12 kural"]
        F --> Y["OLED yüz<br/>RoboEyes"]
        M["INMP441 mikrofon"] --> W["Wi-Fi istemcisi"]
        W --> H["MAX98357A amfi<br/>hoparlör"]
    end
    subgraph K["Bilgisayar · Python köprüsü"]
        B["Flask sunucusu<br/>port 5000"] --> A["Asistan araçları<br/>alarm, sayaç, hava..."]
    end
    T["Android uygulaması"] <-->|"Durum ve komutlar"| B
    W <-->|"Wi-Fi 2,4 GHz<br/>ses, durum, nabız"| B
    B <-->|"Ses→yazı, cevap,<br/>yazı→ses"| O["OpenAI"]
```

Bir sesli sorunun yolculuğu:

```mermaid
sequenceDiagram
    actor K as Kullanıcı
    participant R as Robot
    participant B as Köprü
    participant O as OpenAI
    K->>R: Buton 1'e basılı tutup konuşur
    R->>B: 16 kHz ses kaydı
    B->>O: Ses → yazı
    B->>O: Yazı + ruh hâli + hafıza → cevap
    B->>O: İlk cümle → ses
    B-->>R: İlk cümlenin sesi
    R->>K: Konuşur (ağız sesle hareket eder)
    R->>B: Sonraki cümleyi ister
    Note over R,B: Köprüye ya da internete ulaşılamazsa<br/>robot flash'taki hazır cümleyi söyler
```

| Parça | Dosya | Ne yapar? |
|---|---|---|
| Robot yazılımı | [`firmware/pitircik_ana/pitircik_ana.ino`](firmware/pitircik_ana/pitircik_ana.ino) | FreeRTOS görevleriyle sensörleri, durum makinesini (IDLE, LISTENING, THINKING, TALKING, HAPPY, DIZZY, SLEEPY…), bulanık mantığı, gözleri, ses kaydını, oynatmayı, sayaçları ve alarmları kartta yönetir. |
| Köprü | [`kopru/pitircik_kopru.py`](kopru/pitircik_kopru.py) | Bilgisayarda çalışan Flask sunucusu. Ses tanıma, cevap ve seslendirmeyi OpenAI ile yapar. Yavaş çağrıya yedek istek gönderir. Asistan araçlarını ([`asistan_araclari.py`](kopru/asistan_araclari.py)) ve alarmları ([`alarmlar.py`](kopru/alarmlar.py)) çalıştırır. |
| Telefon API’si | [`kopru/uygulama_api.py`](kopru/uygulama_api.py) | Telefonun durum, sohbet, komut, sayaç, oyun, alarm ve eşleştirme isteklerini karşılar. |
| Mobil uygulama | [`mobil/`](mobil/README.md) | Expo SDK 58 + React Native. Canlı ölçüm, sohbet, alarmlar, oyunlar ve sunum kontrolleri. |

---

## Bulanık mantık nasıl kullanılıyor?

Robot her saniye üç girişi ölçer, [eFLL](https://github.com/alvesoaj/eFLL) kütüphanesiyle **Mamdani** çıkarımı yapar ve **ağırlık merkezi (centroid)** yöntemiyle iki çıkış hesaplar.

### Girişler

| Giriş | Nasıl ölçülür? | Aralık | Kümeler |
|---|---|---|---|
| **Sevilme (S)** | Son 60 saniyedeki dokunuş sayısı | 0–10 | az (0, 0, 1, 3) · orta (1, 3.5, 3.5, 6) · çok (4, 7, 10, 10) |
| **Sallanma (H)** | Son 2 saniyedeki en büyük ivme sapması, \|a\| − 1 g | 0–2 g | sakin (0, 0, 0.2, 0.5) · hafif (0.3, 0.7, 0.7, 1.1) · sert (0.9, 1.3, 2, 2) |
| **İlgisizlik (I)** | Son etkileşimden bu yana geçen süre | 0–120 sn | yeni (0, 0, 10, 30) · biraz (15, 40, 40, 70) · uzun (50, 80, 120, 120) |

### Çıkışlar

| Çıkış | Aralık | Kümeler |
|---|---|---|
| **Mutluluk (M)** | 0–100 | üzgün (0, 0, 20, 40) · normal (30, 50, 50, 70) · mutlu (60, 80, 100, 100) |
| **Enerji (E)** | 0–100 | yorgun (0, 0, 20, 40) · orta (30, 50, 50, 70) · canlı (60, 80, 100, 100) |

Dört sayılı kümeler yamuk, ortadaki iki sayısı eşit olanlar üçgendir.

### 12 kural

| # | EĞER | O HÂLDE |
|---|---|---|
| R1 | S = çok | M = mutlu |
| R2 | S = orta VE I = yeni | M = mutlu |
| R3 | S = orta VE (I = biraz VEYA I = uzun) | M = normal |
| R4 | S = az VE (I = yeni VEYA I = biraz) | M = normal |
| R5 | S = az VE I = uzun | M = üzgün |
| R6 | H = sert | M = üzgün |
| R7 | I = yeni | E = canlı |
| R8 | I = biraz | E = orta |
| R9 | I = uzun | E = yorgun |
| R10 | S = çok | E = canlı |
| R11 | H = hafif | E = canlı |
| R12 | H = sert | E = yorgun |

### Sonuç nereye gidiyor?

- **Gözler:** boştayken mutluluk 65’in üstündeyse mutlu, mutluluk ya da enerji 35’in altındaysa yorgun göz görünür.
- **Kalp gözler:** son dakikada 3 ve daha fazla dokunuş, mutluluk 60 ve üstü.
- **Sohbet:** köprü puanları kelimeye çevirir; model duyguyu sayıyla değil kelimeyle bilir.
- **Gösterim:** MOD ekranı, seri porttaki `/durum` ve `/bulanik S H I`, telefondaki **Beyin** ekranı.

Telefondaki [hesaplama motoru](mobil/src/bulanik/motor.ts) robottaki eFLL ile aynı kümeleri ve kuralları kullanır. 990 örnekte aynı kurallar çalıştı, en büyük çıktı farkı 0,0001 puanın altında kaldı.

---

## Donanım

Robot bilerek kutusuz, iki breadboard üzerinde modüler prototip olarak kuruldu.

| Parça | Adet | Görevi |
|---|---|---|
| ESP32-S3 N16R8 geliştirme kartı (16 MB flash, 8 MB OPI PSRAM) | 1 | Ana kart |
| INMP441 I2S MEMS mikrofon | 1 | Sesli soru |
| MAX98357A I2S amfi | 1 | Hoparlörü sürer |
| Hoparlör 8 Ω 3 W | 1 | Ses çıkışı |
| 0,96" SSD1306 I2C OLED (128×64) | 1 | Yüz ve gözler |
| MPU6050 (GY-521) ivmeölçer | 1 | Sallanma, eğilme, ters çevrilme ve sıcaklık |
| TTP223B dokunma sensörü | 1 | Sevilme |
| 6×6 tact buton | 2 | Bas-konuş ve mod |
| Breadboard 830 nokta | 2 | Kart iki breadboard arasında |
| USB-C güç soketi, 470 µF ve 100 nF kondansatörler | 1 takım | Amfinin ayrı 5 V beslemesi |

> Amfi ayrı bir USB kablosundan beslenir. Böylece hoparlör akımı kartın hattından geçmez ve Wi-Fi akım tepeleriyle birleşip kartı resetlemez.

<details>
<summary>Pin haritası</summary>

| İşlev | GPIO |
|---|---|
| Mikrofon WS / SCK / SD | 4 / 5 / 6 |
| Amfi DIN / BCLK / LRC | 7 / 15 / 16 |
| Buton 2 (mod) | 39 (`INPUT_PULLUP`) |
| Buton 1 (bas-konuş) | 40 (`INPUT_PULLUP`) |
| I2C SDA / SCL (OLED + MPU6050) | 41 / 42 |
| TTP223B sinyal | 47 |

MPU6050 adresi `0x68`. Ayrıntılı kablolama ve parça notları: [`belgeler/referans/Pitircik.md`](belgeler/referans/Pitircik.md).

</details>

---

## Kurulum ve çalıştırma

### Gerekenler

- Windows bilgisayar ve **Python 3.11**
- Ses ve sohbet için bir **OpenAI API anahtarı** (yalnızca ortam değişkeninde)
- **2,4 GHz** Wi-Fi ya da Windows Mobil Etkin Nokta (ESP32 5 GHz ağları görmez, eduroam’a bağlanamaz)
- Robota yazılım yüklemek için `arduino-cli`
- Android telefon (7.0+, ARM64)

### 1. Köprüyü başlat

Depo kökünde, Windows PowerShell’de:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r kopru\requirements.txt
```

API anahtarını **Windows kullanıcı ortam değişkeni** olarak ekle. Anahtarı koda, dosyaya ya da sohbete yazma.

*Başlat → "Hesabınız için ortam değişkenlerini düzenleyin" → Yeni → Ad: `OPENAI_API_KEY`*

Sonra köprüyü aç:

```powershell
.\kopru\kopru_baslat.bat
```

Pencerede `OPENAI_API_KEY: VAR` ve `KOPRU HAZIR` satırlarını gör. Güvenlik Duvarı sorarsa **özel ağ** için izin ver. Pencere açık kaldıkça köprü çalışır. Anahtar yoksa köprü yine açılır ve robot çevrimdışı cümlelerle konuşur.

### 2. Robotu Wi-Fi’a bağla

1. Bilgisayarda **Mobil etkin nokta**yı aç. Bandı **2,4 GHz** seç ve güç tasarrufunu kapat. Windows etkin noktasında bilgisayarın adresi her zaman `192.168.137.1` olur.
2. Robot USB’deyken seri monitörü kapat ve [`araclar/wifi_ayarla.bat`](araclar/wifi_ayarla.bat) dosyasını çalıştır. Betik ağ adını ve köprü adresini bulur, şifreyi gizli sorar ve karta gönderir. Şifre dosyaya yazılmaz.
3. Seri monitörü **115200 baud** ile açıp `/durum` yaz. `surum=2.5`, `WiFi=OK`, `Kopru=OK` ve `openai=var` görmelisin.

<details>
<summary>Elle bağlama</summary>

Seri monitör 115200 baud, satır sonu "Yeni satır":

```
/ssid <ağ adı>
/sifre <ağ şifresi>
/kopru 192.168.137.1
/baglan
/durum
```

Telefon etkin noktası kullanıyorsan `/kopru` satırına bilgisayarın o ağdaki adresini yaz. Bilgiler kartta saklanır, kaynak kodda yer almaz.

</details>

### 3. Robota yazılım yükle (yeni kart ya da güncelleme)

Arduino ortamı: ESP32 çekirdeği 4.0.0, ArduinoJson 7.4.3, eFLL 1.5.1, Adafruit GFX 2.0.0, Adafruit SSD1306 2.5.18, FluxGarage RoboEyes 1.1.1.

```powershell
arduino-cli board list
$fqbn = 'esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc'
arduino-cli compile --fqbn $fqbn firmware\pitircik_ana
arduino-cli upload -p COM5 --fqbn $fqbn firmware\pitircik_ana
```

`COM5` yerine `board list` çıktısındaki portu yaz. Yüklemeden önce seri monitörü kapat.

<details>
<summary>İsteğe bağlı: imzalı robot bağlantısı</summary>

[USB eşleştirme aracı](araclar/robot_eslestir.py) robotla köprü arasında ortak bir anahtar kurar. Anahtar ekrana yazılmaz. Bu işlem telefonun QR eşleştirmesinden bağımsızdır.

```powershell
.\.venv\Scripts\python.exe -m pip install pyserial
.\.venv\Scripts\python.exe araclar\robot_eslestir.py --port COM5
```

Ardından köprüyü yeniden başlat.

</details>

### 4. Telefona uygulamayı kur

[**Pıtırcık 1.4.1 APK’yı indir**](https://github.com/NyancatGo/Pitircik/raw/refs/heads/main/ciktilar/mobil-1.4.1/Pitircik-1.4.1-arm64.apk) · [SHA-256](https://github.com/NyancatGo/Pitircik/raw/refs/heads/main/ciktilar/mobil-1.4.1/SHA256.txt) · [Paket klasörü](https://github.com/NyancatGo/Pitircik/tree/main/ciktilar/mobil-1.4.1)

**Android 7.0 ve üzeri · ARM64 · 35,7 MiB · sürüm kodu 8**

[Bu paketin kaynak kodu](https://github.com/NyancatGo/Pitircik/tree/614f6b9dfd54f1c6463a90d8b4c910587cf24c8e) · [Köprü kodu](kopru/) · [Robot yazılımı](firmware/pitircik_ana/)

SHA-256  `e10cf1ce28d3df025fe885fe41edd5bc04b72b6e32146f91b17e030d82a4b8f7`

Önceki [1.3.0 paketi ve sunum rehberi](ciktilar/mobil-1.3.0) arşivde kalır.

1. Telefonda depoya erişimi olan GitHub hesabınla oturum aç ve APK’yı indir.
2. APK’yı aç, gerekirse Android’in yükleme iznini onayla. Ders gösterimi için debug imzası kullanılır. Arşivdeki 1.3.0 ile paket adı ve imza sertifikası aynı. Önce mevcut uygulamayı kaldırmadan güncellemeyi dene.
3. **Örnek modu dene → Keşfet → Beyin → Simülasyon** yolunu izle. Örnek mod robota komut göndermez.

Kurulu APK için Metro ya da Expo Go gerekmez. Geliştirme ve APK derleme: [`mobil/README.md`](mobil/README.md).

### 5. Telefonu eşleştir

1. Bilgisayarda eşleştirme sayfasını aç: `http://127.0.0.1:5000/uygulama/eslestir`
2. Telefonda **Pıtırcık’ı eşleştir → QR kodu okut**. Kamera izni vermek istemiyorsan **Elle bağlan** seçeneğiyle köprü adresini ve eşleştirme anahtarını gir.
3. **Sunum** ekranında Köprü ve Robot göstergeleri **Bağlı** olmalı. **Selam** ile sesi dene.

Telefon ve robot, bilgisayarla aynı yerel ağda olmalı. Başka ağdan bağlanmak için Tailscale kurulumu [takım kılavuzunda](belgeler/README_TAKIM.md#telefonu-her-yerden-bağlama-tailscale).

---

## Robotu kullanma

| Eylem | Tepki |
|---|---|
| **Buton 1** basılı tut, konuş, bırak | Soru köprüye gider, cevap sesli gelir |
| **Buton 2** bir kez | 4 sn MOD ekranı: mutluluk, enerji, girişler, çalışan kurallar |
| **Buton 2** çift tık | 3 turluk nefes egzersizi (4 sn al, 4 sn ver) |
| Dokunma sensörüne dokun | Mutlu yüz; art arda 3 hızlı dokunuşta kıkırdama |
| Yaklaşık bir saniye ileri geri salla | En az üç güçlü yön değişimi baş dönmesini tetikler. Tek darbede tepki vermez. Yeniden tetiklemek için robotu kısa süre sabit tut. |
| Eğ / yan yatır / ters çevir | O yöne bakar / uyur / şaşırır |
| 60 sn kimse ilgilenmezse | Uykuya geçer; herhangi bir etkileşim uyandırır |
| İki kez alkışla | Bir nota çalar, ekranda `Konusmak icin BUTON 1` yazar |

Sesli örnekler: *"Bugün Bartın’da hava nasıl?"*, *"25 dakikalık Pomodoro başlat"*, *"Yarın sabah 8’de beni uyandır"*, *"Taş kâğıt makas oynayalım, ben taş"*, *"Bir ninni çalar mısın?"*

---

## Seri komutlar

Seri monitör **115200 baud**, satır sonu "Yeni satır". En sık kullanılanlar:

| Komut | İş |
|---|---|
| `/durum` | Sürüm, yüz, M/E/S/H/I değerleri, kurallar, Wi-Fi, köprü, bellek |
| `/bulanik S H I` | Bulanık mantığı elle dene, örn. `/bulanik 8 0 5` |
| `/sor <metin>` | Mikrofonsuz yazılı soru |
| `/yuz <ad>` | happy, sad, surprised, dizzy, listening, thinking, sleepy, idle |
| `/mimik <ad>` | Güncel kart boşken kısa jest gösterir. `happy` kalp, `surprised` merak, `sad` çekingenlik, `sleepy` esneme |
| `/ses <0-100>` | Ses seviyesi (kartta saklanır) |
| `/uyku <sn>` | Uykuya geçme süresi |
| `/ssid`, `/sifre`, `/kopru`, `/baglan` | Wi-Fi ve köprü ayarı |
| `/cevrimdisi`, `/cevrimici` | Çevrimdışı modu zorla / kapat |
| `/sohbet <ac\|kapa>` | Butonsuz dinleme |
| `/unut` | Konuşma hafızasını sıfırla |
| `/sayac` | Açık sayaçları listele (`/sayac iptal` hepsini iptal eder) |
| `/demo` | Sunum profili: ses 85, uyku 60 sn, hafıza ve sayaçlar sıfırlanır |
| `/yardim` | Komut listesi |

Tam liste (mikrofon kazancı, sıcaklık kalibrasyonu, gece modu, hareket ve diğerleri): [takım kılavuzu § 5](belgeler/README_TAKIM.md#5-seri-komutlar).

---

## Bulanık mantığı sınıfta göster

1. **Beyin → Ölçümü dondur** ile girişleri, çıkışları ve etkin kuralları aynı ölçümde sabitle.
2. **Simülasyon → Sıfırla**. Sevilme 4, sallanma 0,20 g ve ilgisizlik 20 sn iken mutluluk ve enerji yaklaşık **73,3** olur.
3. **Üyelik eğrileri** bölümünde 20 saniyenin hem "yeni" kümesine 0,50 hem de "biraz" kümesine 0,20 derecesiyle ait olduğunu göster.
4. Sevilmeyi 8’e çıkar. Diğer girişler aynı kaldığında mutluluk **84,4**, enerji **78,2** olur.
5. Robotta aynısı: seri monitörde `/bulanik 8 0 5` ve `/bulanik 0 1.8 10` ile farklı kuralların çalıştığını göster.

**Robotta hesaplat** deneme sonucunu seri monitöre gönderir; canlı sensörler ve MOD ekranı değişmez.

> [!WARNING]
> **Sunum profilini uygula** ve `/demo` komutu konuşma hafızasını ve sayaçları sıfırlar. Normal gösterim için bu adımı atlayabilirsin.

---

## Deney masası

**Bir sensör değeri eşiği geçtiğinde robotun ruh hâli ne kadar değişiyor?** Deney ekranında klasik eşik modeliyle 12 kurallı bulanık modeli aynı girdilerle çalıştırabilirsin.

1. **Örnek modu dene → Deney** yolunu aç. Sevilme **4**, sallanma **0,20 g**, ilgisizlik **20 sn** olsun.
2. Klasik mutluluk **50**, bulanık mutluluk **73,35** çıkar. R2 ve R3 birlikte çalışır. Kural yüzdeleri, her kuralın ne kadar etkin olduğunu gösterir.
3. Sevilmeyi **8** yap. Mutluluk **84,44**, enerji **78,20** olur. 3B yüzeyde sallanma sabitken sevilme ve ilgisizlik değişir. Yükseklik seçtiğin çıkış puanıdır.

### 300 sentetik ölçümde ne gördük?

Her giriş için 100 adımda bir tarama yaptık. Diğer iki girişi sabit tuttuk. Tabloda her çıktı için aynı taramadaki iki ardışık ölçüm arasında gördüğümüz **en büyük değişim** yer alıyor.

| Çıkış | Klasik eşik modeli | Bulanık model |
|---|---:|---:|
| Mutluluk | 35 puan | 3,41 puan |
| Enerji | 70 puan | 3,41 puan |

Bu taramalarda bulanık model daha küçük adımlarla değişti. Sonuçlar seçilen eşiklere ve adım büyüklüğüne bağlı. Gerçek sensörlerle karşılaştırmak için **Yeni kayıt başlat** düğmesine dokun. En fazla 300 nabız kaydedilir. Ekrandan çıkmadan önce CSV’yi paylaş.

[Deney yöntemi ve CSV alanları](belgeler/DENEY_VE_KARAKTER.md) · [Klasik model](mobil/src/bulanik/deney.ts) · [Bulanık model](mobil/src/bulanik/motor.ts)

## Karakter ve hafıza

Kartın 12 kuralı mutluluk ve enerjiyi hesaplar. [Köprüdeki ikinci katman](kopru/karakter.py) bu iki sonucu dokunma, hareket ve profil puanlarıyla birleştirerek merak, stres, yakınlık, etkileşim isteği ve uyku eğilimini hesaplar.

- **Karakter → Profili oluştur** ile bir takma ad ve sevdiğin bir şey gir. Sesli sohbet açıkken “Adım ne?” veya “Neyi severim?” diye sor.
- **Otomatik yüz tepkileri ve erken uyku yüzü** başlangıçta kapalıdır. Açıp kaydettiğinde robot boşken en sık 90 saniyede bir tepki verir. Güncel kart kalp, merak, çekingenlik ve esneme jestlerini gösterir. Önceki kartlarda temel yüz ifadeleri kullanılır.
- **“Aramız nasıl?”** ve **“Bana güveniyor musun?”** sorularını dene. Hızlı yanıt yolu açıkken köprü cevapları kaydedilmiş etkileşim puanlarından seçer. Yeni konuşma metinleri profile eklenmez.
- **Ritmi yakala** oyununda dokunma ve hafif hareketle beş adımı tamamla. Örnek modda aynı oyunu ekrandaki düğmelerle deneyebilirsin.
- **Deney → Son 24 saat** köprü açıldığından beri veri bulunan saatlerin ortalamasını gösterir. Köprü yeniden başlatılınca bu grafik sıfırlanır.

> [!NOTE]
> Profil aynı köprüye bağlı herkes için ortaktır. Ad, tercih, sevgi, güven ve sosyallik puanları bilgisayarda `kayitlar/karakter.json` dosyasında tutulur. **Profili sil** seçeneği otomatik tepkileri kapatır ve profil dosyasını kaldırır. Sesli yanıtlar mevcut ses hizmetlerine ve sohbet günlüğüne girebilir. Önceki sohbet kayıtları ayrı tutulur.

---

## Klasör yapısı

```
Pitircik/
├── firmware/
│   └── pitircik_ana/        ESP32-S3 yazılımı (.ino + yüz, hareket, ses, alkış başlıkları)
├── kopru/                   Python köprüsü
│   ├── pitircik_kopru.py    Ana sunucu: ses, cevap, seslendirme
│   ├── uygulama_api.py      Telefon API’si ve eşleştirme
│   ├── asistan_araclari.py  Hava, sayaç, yapılacaklar, hesap, haber araçları
│   ├── alarmlar.py          Saatli alarmlar (SQLite)
│   ├── ayarlar.py           Modeller, sınırlar, kişilik talimatı
│   ├── kopru_baslat.bat     Windows’ta tek tıkla başlatma
│   └── test_*.py            Köprü testleri
├── mobil/                   Expo / React Native uygulaması
│   ├── app/                 Ekranlar (sekmeler, Beyin, Kumanda, Sunum, Teknik, Eşleştir)
│   ├── src/bulanik/         Telefondaki bulanık mantık motoru ve grafikler
│   └── __tests__/           Jest testleri
├── araclar/                 Wi-Fi kurulumu, robot eşleştirme, ses üretimi, dayanıklılık testi, sanal robot ve sanal kart
├── belgeler/                Takım kılavuzu, demo senaryosu, raporlar, ekran görüntüleri
├── ciktilar/mobil-1.3.0/    Önceki paket ve sunum rehberi
├── ciktilar/mobil-1.4.1/    Güncel ARM64 APK ve SHA-256
└── .github/workflows/       APK’yı GitHub Actions’ta derleyen iş akışı
```

---

## Doğrulama ve testler

Aşağıdaki sonuçlar 22 Aralık 2026’da robot takılı değilken alındı. Ayrıntılar ve robotla bakılacaklar [son kontrol notunda](belgeler/SON_KONTROL_2026-12-22.md). eFLL karşılaştırması önceki doğrulamaya aittir.

| Kontrol | Sonuç |
|---|---|
| Köprü · çevrimdışı | 561 kontrol, 18 karakter ve 22 protokol testi geçti |
| Asistan araçları | 57 kontrol geçti |
| Dayanıklılık aracı · sahte sunucu | 28 kontrol geçti |
| Alkış algılama · sentetik ses | 14 kontrol geçti |
| Butonsuz dinleme ve duruş algılama | 16 kontrol geçti |
| Sanal kart · gerçek firmware bilgisayarda | 57 kontrol geçti: demo adımları, kısa basış, alarm, köprü kopması, eksik donanım, bellek hatası |
| Sanal robot · köprü protokolü | 13 test geçti |
| Mobil · Jest | 116 test geçti, canlı API testi atlandı |
| Mobil · TypeScript ve ESLint | Temiz |
| Mobil web · 12 ekran | 320, 390 ve 768 piksel genişliklerinde kontroller geçti. Altı araçtan geri dönüş, QR ekranından elle bağlantıya geçiş ve örnek sohbet denendi. |
| Telefondaki motor ile eFLL karşılaştırması | 990 örnekte aynı etkin kurallar, en büyük fark 0,0001 puanın altında |
| Android 1.4.1 | ARM64 APK derlendi. İmza, ZIP hizalaması, arşiv bütünlüğü ve sürüm bilgileri doğrulandı. |

### ESP32-S3 derlemesi ve ek kontroller

Arduino ESP32 4.0.0 ile N16R8 hedefi için derleme başarılı oldu. Uygulama **2.613.376 / 3.145.728 bayt (%83)**, global değişkenler **62.860 / 327.680 bayt (%19)** kullandı. Kart çalışırken en yüksek RAM kullanımı henüz ölçülmedi.

Hareket sayacı bilgisayarda örnek ivme dizileriyle kontrol edildi. İki ayrı hafif hareket iki olay, tek kesintisiz hareket bir olay üretti. Sert sallama sayılmadı.

- **14.091 giriş** bilgisayarda kartın eFLL 1.5.1 koduyla işlendi. Mutluluk ve enerji 0–100 aralığında kaldı, tüm kural maskeleri geçerliydi.
- **10.000 durum mesajı** geçici profille Flask test istemcisinde işlendi. Profil sürümü korundu ve puanlar sınırları aşmadı.

Bu iki ek kontrol önceki sürümde yapıldı. Fiziksel kartta OLED, ses, Wi-Fi, T8 sesli soru ve T15 dayanıklılık testleri ile gerçek telefonda kurulum henüz doğrulanmadı. [Cihaz provası adımları](belgeler/ROBOT_DOGRULAMA.md)

<details>
<summary>Testleri kendin çalıştır</summary>

```powershell
.\.venv\Scripts\python.exe kopru\test_kopru.py --offline
.\.venv\Scripts\python.exe kopru\test_yeni_surum.py
.\.venv\Scripts\python.exe kopru\test_karakter.py
.\.venv\Scripts\python.exe kopru\test_zeka.py
.\.venv\Scripts\python.exe araclar\test_dayaniklilik.py
.\.venv\Scripts\python.exe araclar\test_sanal_robot.py
.\.venv\Scripts\python.exe araclar\test_sanal_kart.py
Set-Location mobil
npm ci
npm run typecheck
npm run lint
$env:PITIRCIK_CANLI_TEST = '0'
npm test
```

`test_sanal_kart.py` robotun gerçek yazılımını bilgisayarda derler; `arduino-cli` kitaplıkları ve bir C++ derleyicisi (g++, clang++ ya da `pip install ziglang`) ister. Derleyici yoksa bunu söyleyip atlar.

</details>

[GitHub Actions](.github/workflows/apk.yml), ana dalda ve geliştirme dalında mobil değişiklikleri derler. Geliştirme dalında her yeni sürüm numarası için ayrı bir ön sürüm yayımlanır. Aynı numaralı sonraki derlemeler Actions çıktılarında kalır.

---

Yeni köprünün istek sınırları, profil uyumluluğu ve cihaz provası için [robot doğrulama kılavuzuna](belgeler/ROBOT_DOGRULAMA.md) bak.

## Sorun giderme

| Belirti | İlk kontrol |
|---|---|
| Profil kaydedilemiyor veya silinemiyor (409) | Başka bir cihaz profili değiştirmiş veya silmiş olabilir. Karakter ekranında **Güncel profili yükle** seçeneğini kullan. Kaydedilmemiş düzenlemeler sıfırlanır. |
| Telefonun sorusu reddediliyor (400) | Soru en fazla 200 karakter ve 250 UTF-8 baytı olabilir. Türkçe harfler birden fazla bayt tutabilir. |
| Sayaç dosyası hatası (503) | Köprü günlüğünü ve kayıt klasörüne erişimi kontrol et. Günlük kota gerçekten dolduğunda 429 döner. |
| Robot Wi-Fi’a bağlanmıyor | Etkin nokta **2,4 GHz** mi? "Otomatik" bant 5 GHz’e geçebilir. Güç tasarrufu kapalı mı? |
| Robot hep çevrimdışı cümle söylüyor | `/durum` → `WiFi=OK`, `Kopru=OK`, `openai=var` olmalı. Köprü penceresi açık mı? |
| Köprü bağlı, robot çevrimdışı | Kartta `/durum` ile köprü adresini kontrol et (`/kopru 192.168.137.1`, `/baglan`). |
| Telefon köprüyü göremiyor | Aynı yerel ağ, köprü penceresi ve Güvenlik Duvarı’nda TCP 5000 izni. |
| Sohbet yanıt vermiyor | Köprüde `OPENAI_API_KEY: VAR` satırı ve bilgisayarın interneti. |
| Ses yok, robot konuşuyor görünüyor | Amfinin ayrı USB kablosunu kontrol et; önce amfi, sonra kart takılır. |
| Köprü robota `403` veriyor | Köprü yalnız izinli yerel ağlardan istek kabul eder: `kopru/ayarlar.py` → `IZINLI_AGLAR`. |
| Kumanda tuşları kapalı | Robotun dinlemeyi, düşünmeyi ya da konuşmayı bitirmesini bekle. |
| Windows’ta Android derlenmiyor | [NDK sürümü ve uzun dosya yolu çözümü](mobil/README.md). |

Daha fazlası: [takım kılavuzu § 8](belgeler/README_TAKIM.md#8-sık-sorunlar).

---

## Güvenlik ve gizlilik

- OpenAI anahtarı **yalnızca** `OPENAI_API_KEY` ortam değişkenindedir; kodda, günlükte ve seri çıktıda yer almaz.
- Wi-Fi şifresi yalnızca kartın belleğinde durur, geri yazdırılmaz.
- Köprü yalnızca izinli yerel ağlardan istek kabul eder. Telefon QR koduyla eşleşir.
- Bütçe koruması: günde en fazla 300 istek, en fazla 6 sn kayıt. Soru günlüğünde ses saklanmaz.
- Eşleştirme anahtarları, kişisel kayıtlar (`kayitlar/`), sanal ortamlar ve imza dosyaları depoya girmez.

---

## Belgeler

| Belge | İçerik |
|---|---|
| [Robot doğrulama kılavuzu](belgeler/ROBOT_DOGRULAMA.md) | Kart uyumluluğu, profil sürümleri, OLED jestleri ve fiziksel prova |
| [Deney ve Karakter](belgeler/DENEY_VE_KARAKTER.md) | Deney adımları, sensör kayıtları, profil ve geri dönüş |
| [Proje incelemesi](belgeler/PROJE_ANALIZI_2026-12-19.md) | Geliştirme öncesi bulgular ve test kapsamı |
| [Takım kılavuzu](belgeler/README_TAKIM.md) | Kurulum, tüm seri komutlar, kullanım, sık sorunlar, demo günü listesi |
| [Demo senaryosu](belgeler/DEMO_SENARYOSU.md) | 7–8 dakikalık sunum akışı ve konuşmacı cümleleri |
| [Mobil uygulama](mobil/README.md) | Expo ile geliştirme, APK derleme, yerel kontroller |
| [Yazılım inceleme raporu](belgeler/PITIRCIK_YAZILIM_INCELEME_RAPORU.md) | Kod incelemesi ve bulgular |
| [Mobil geliştirme raporu](belgeler/MOBIL_GELISTIRME_RAPORU.md) | Mobil uygulamanın gelişimi |
| [Donanım ve iş dosyası](belgeler/referans/Pitircik.md) | Parça listesi, pin haritası, kablolama kuralları |
| [Proje geçmişi](belgeler/CLAUDE_DEVIR_BAGLAMI.md) | Geliştirme süreci ve kararlar |

---

<sub>Pıtırcık · Bartın Üniversitesi · BTS421 Robotik Programlama · 2026</sub>
