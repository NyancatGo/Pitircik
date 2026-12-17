# Pıtırcık

**Pıtırcık, dokunmayı ve hareketi algılayan, Türkçe konuşan bir ESP32-S3 masa robotu.** OLED gözleri ruh hâline göre değişir. Telefon uygulamasıyla Pıtırcık’a soru sorabilir, yüz ifadelerini yönetebilir ve hangi bulanık mantık kurallarının devreye girdiğini izleyebilirsin.

Bartın Üniversitesi · BTS421 robot projesi · MAT403 bulanık mantık uygulaması

**[Android APK’yı indir](https://github.com/NyancatGo/Pitircik/raw/refs/heads/main/ciktilar/mobil-1.3.0/Pitircik-1.3.0-arm64.apk)** · [Sunum rehberini indir](https://github.com/NyancatGo/Pitircik/raw/refs/heads/main/ciktilar/mobil-1.3.0/Sunum-Rehberi.html) · [Takım kılavuzu](belgeler/README_TAKIM.md) · [7–8 dakikalık demo](belgeler/DEMO_SENARYOSU.md)

| Beyin | Simülasyon | Üyelik eğrileri | Sunum |
|:---:|:---:|:---:|:---:|
| ![Etkin kurallar ve ölçüm](belgeler/gorseller/mobil-1.3.0/beyin.png) | ![Üç girişli simülasyon](belgeler/gorseller/mobil-1.3.0/sim.png) | ![Beş değişkenin üyelik eğrileri](belgeler/gorseller/mobil-1.3.0/grafik.png) | ![Sunum kumandası](belgeler/gorseller/mobil-1.3.0/sunum.png) |

*Görüntüler örnek modda alınmıştır.*

## Telefona kur

| Android 1.3.0 · sürüm kodu 6 | İndirme kodu |
|---|:---:|
| [**Pıtırcık 1.3.0 APK**](https://github.com/NyancatGo/Pitircik/raw/refs/heads/main/ciktilar/mobil-1.3.0/Pitircik-1.3.0-arm64.apk) · 35,6 MiB<br>Android 7.0 ve üzeri · ARM64 · Robot yazılımı 2.3<br>[SHA-256](ciktilar/mobil-1.3.0/SHA256.txt) · [Paket klasörü](ciktilar/mobil-1.3.0) | <img src="belgeler/gorseller/mobil-1.3.0/apk-qr.png" width="150" alt="GitHub üzerinden APK indir"> |

1. Telefonda APK bağlantısını aç veya yukarıdaki kodu kamerayla okut. GitHub oturum isterse depoya erişimi olan hesapla giriş yap.
2. İndirilen APK’yı aç. Gerekirse Android’in yükleme iznini onayla. Bu paket ders gösterimi için projenin mevcut Android debug sertifikasıyla imzalandı.
3. **Robot olmadan denemek için** ana ekranda **Örnek modu dene → Beyin → Simülasyon** yolunu izle. Kaydırıcılar telefonda çalışır. Örnek mod robota komut göndermez.
4. **Gerçek robota bağlanmak için** örnek moddan çık ve aşağıdaki eşleştirme adımlarını izle. Kurulu APK için Metro veya Expo Go gerekmez.

## Sistem nasıl çalışıyor?

```mermaid
flowchart LR
    T["Android uygulaması"] <-->|"Durum ve komutlar"| K["Bilgisayar · Python / Flask"]
    K <-->|"Wi-Fi · Ses ve sensör verileri"| R["ESP32-S3 · OLED, mikrofon, hoparlör"]
    K <-->|"Ses tanıma, yanıt ve seslendirme"| O["OpenAI"]
```

| Parça | Ne yapar? |
|---|---|
| [Robot yazılımı](firmware/pitircik_ana/pitircik_ana.ino) | Dokunma ve hareketi işler. Bulanık mantığı, gözleri, ses kaydını, oynatmayı ve sayaçları kartta yönetir. |
| [Köprü](kopru/pitircik_kopru.py) | Bilgisayarda çalışır. Sesli sohbeti ve [telefon API’sini](kopru/uygulama_api.py) yönetir. Eksik ses yanıtlarını robota bildirir. |
| [Mobil uygulama](mobil/README.md) | Canlı ölçümleri, sohbeti, alarmları, oyunları ve sunum kontrollerini bir araya getirir. |

İnternet kesildiğinde karttaki sensör tepkileri, bulanık mantık ve hazır sesler çalışmaya devam eder. Telefondan canlı yönetim için yerel köprü, çevrimiçi sohbet için ayrıca internet ve `OPENAI_API_KEY` gerekir.

## Robot ve telefonu eşleştir

### 1. Bilgisayarda köprüyü başlat

İlk kurulum için Windows PowerShell’de depo kökünden çalıştır.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r kopru\requirements.txt
.\kopru\kopru_baslat.bat
```

Sesli sohbet için Windows kullanıcı ortam değişkenlerine `OPENAI_API_KEY` ekle ve köprüyü yeniden aç. Pencerede `KOPRU HAZIR` satırını kontrol et. Sonraki açılışlarda [köprüyü başlatan dosya](kopru/kopru_baslat.bat) yeterli.

### 2. Robotu ağa bağla

- Bilgisayarda 2,4 GHz mobil etkin nokta aç. Robotu ve telefonu aynı ağa bağla.
- Kartın Wi-Fi ve köprü adresi ilk kez ayarlanacaksa USB kablosunu tak, seri monitörü kapat ve [Wi-Fi yardımcısını](araclar/wifi_ayarla.bat) çalıştır.
- Seri monitörü 115200 baud ile açıp `/durum` yaz. `surum=2.3`, `WiFi=OK` ve `Kopru=OK` değerlerini kontrol et.

<details>
<summary>Yeni karta 2.3 yazılımını yükleme</summary>

Kullanılan Arduino ortamı ESP32 çekirdeği 4.0.0, ArduinoJson 7.4.3, eFLL 1.5.1, Adafruit GFX 2.0.0, Adafruit SSD1306 2.5.18 ve FluxGarage RoboEyes 1.1.1 içerir. Aşağıdaki ayarlar projedeki 16 MB flash ve OPI PSRAM’li ESP32-S3 içindir.

```powershell
arduino-cli board list
$fqbn = 'esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc'
arduino-cli compile --fqbn $fqbn firmware\pitircik_ana
```

Derleme başarılıysa seri monitörü kapat. `COM5` yerine kartın listelenen portunu kullan.

```powershell
arduino-cli upload -p COM5 --fqbn $fqbn firmware\pitircik_ana
```

İsteğe bağlı imzalı robot bağlantısı için [USB eşleştirme aracı](araclar/robot_eslestir.py) kullanılır. Bu işlem telefonun QR eşleştirmesinden bağımsızdır.

```powershell
.\.venv\Scripts\python.exe -m pip install pyserial
.\.venv\Scripts\python.exe araclar\robot_eslestir.py --port COM5
```

Anahtar kaydedildikten sonra köprüyü yeniden başlat.

</details>

### 3. Telefonu eşleştir

Bilgisayarda [yerel eşleştirme sayfasını](http://127.0.0.1:5000/uygulama/eslestir) aç. Telefonda **Pıtırcık’ı eşleştir → QR kodu okut** adımlarını izle. Burada bilgisayarın ürettiği bağlantı kodunu kullan. README’nin başındaki kod yalnızca APK’yı indirir.

**Sunum** ekranında Köprü ve Robot göstergelerinin ayrı ayrı **Bağlı** olduğunu doğrula. **Selam** ile ses çıkışını kontrol edebilirsin.

## Bulanık mantığı sınıfta göster

Pıtırcık, **sevilme** (0–10), **sallanma** (0–2 g) ve **ilgisizlik** (0–120 sn) değerlerini 12 Mamdani kuralıyla işler. Mutluluk ve enerjiyi 0–100 aralığında alan merkezi yöntemiyle hesaplar.

1. **Beyin → Ölçümü dondur** ile girişleri, çıkışları ve etkin kuralları aynı ölçümde sabitle.
2. **Simülasyon → Sıfırla** seçeneğine dokun. Sevilme 4, sallanma 0,20 g ve ilgisizlik 20 sn iken mutluluk ve enerji yaklaşık **73,3** olur.
3. **Üyelik eğrileri** bölümünde 20 saniyenin hem “yeni” kümesine 0,50 hem de “biraz” kümesine 0,20 derecesiyle ait olduğunu göster.
4. Sevilmeyi 8’e çıkar. Diğer girişler aynı kaldığında mutluluk **84,4**, enerji **78,2** olur. [Hesaplama kodunu incele](mobil/src/bulanik/motor.ts).

**Robotta hesaplat** deneme sonucunu seri monitöre gönderir. Canlı sensörler ve MOD ekranı değişmez. Kumandadaki **Dinliyor** ve **Düşünüyor** yüzleri yalnızca telefonda önizlenir.

> [!WARNING]
> **Sunum profilini uygula** ve seri porttaki `/demo` komutu konuşma hafızasını ve sayaçları sıfırlar. Ses 85, uyku süresi 60 saniye olur. Normal gösterim için bu adımı atlayabilirsin.

## Sorun giderme

| Belirti | İlk kontrol |
|---|---|
| Telefon köprüyü göremiyor | Köprü penceresini, aynı yerel ağı ve bilgisayarda TCP 5000 erişimini kontrol et. Eşleştirme sayfasını bilgisayarda aç. |
| Köprü bağlı, robot çevrimdışı | Kartta `/durum` ile Wi-Fi ve köprü adresini kontrol et. Etkin nokta 2,4 GHz olmalı. |
| Kumanda tuşları kapalı | Robotun dinlemeyi, düşünmeyi veya konuşmayı bitirmesini bekle. Ardından bağlantı göstergelerine bak. |
| Sohbet yanıt vermiyor | Köprüde `OPENAI_API_KEY: VAR` satırını ve internet bağlantısını kontrol et. |
| Windows’ta Android derlenmiyor | [NDK sürümü ve uzun dosya yolu çözümünü](mobil/README.md) incele. |

## Doğrulama ve geliştirme

| Kontrol | Sonuç |
|---|---|
| Köprü · çevrimdışı | 560 kontrol ve 9 ek test geçti |
| Mobil · Jest | 45 test geçti, canlı API testi atlandı |
| Mobil · TypeScript ve ESLint | Temiz |
| Mobil hesap ile bilgisayarda çalıştırılan eFLL | 990 örnekte aynı etkin kurallar, en büyük mutlak çıktı farkı 0,0001 puanın altında |
| Android 1.3.0 | ARM64 APK derlendi. İmza, hizalama ve paket içeriği doğrulandı. |

Bu sürümün ekranları tarayıcıda örnek veri ve sahte köprüyle denendi. Fiziksel Android telefonla kurulum, robotla uçtan uca prova, T8 sesli soru testi ve T15 dayanıklılık denemesi bekliyor.

<details>
<summary>Yerel kontrolleri çalıştır</summary>

```powershell
.\.venv\Scripts\python.exe kopru\test_kopru.py --offline
.\.venv\Scripts\python.exe kopru\test_yeni_surum.py
Set-Location mobil
npm ci
npm run typecheck
npm run lint
$env:PITIRCIK_CANLI_TEST = '0'
npm test
```

</details>

[Android derleme kılavuzu](mobil/README.md) · [Mobil inceleme raporu](belgeler/MOBIL_GELISTIRME_RAPORU.md) · [Yardımcı araçlar](araclar) · [Proje geçmişi](belgeler/CLAUDE_DEVIR_BAGLAMI.md)

[GitHub Actions](.github/workflows/apk.yml) mobil değişiklikleri için ayrı bir APK derler. Bu sayfanın üstündeki indirme bağlantısı depoya eklenen doğrulanmış 1.3.0 paketine gider. Eşleştirme anahtarları, kişisel kayıtlar, geliştirme ortamları ve eski derlemeler yerelde kalır.
