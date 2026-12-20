# Pıtırcık mobil

## Hazır Android uygulaması

[**Pıtırcık 1.4.0 APK’yı indir**](https://github.com/NyancatGo/Pitircik/releases/download/mobil-v1.4.0/Pitircik-1.4.0-arm64.apk) · [SHA-256](https://github.com/NyancatGo/Pitircik/releases/download/mobil-v1.4.0/SHA256.txt) · [Sürüm sayfası](https://github.com/NyancatGo/Pitircik/releases/tag/mobil-v1.4.0) · [Kurulum ve eşleştirme](../README.md)

ARM64 ve Android 7.0 veya üzeri gerekir. APK’yı yükledikten sonra **Örnek modu dene** ile robot olmadan simülasyonu açabilirsin.

## Expo Go ile geliştirme

Uygulama Expo SDK 58 ile çalışır. Laptop Pıtırcık köprüsünü çalıştırır. Telefon ve robot laptopla aynı yerel ağa bağlanır.

Geliştirme sunucusunu `mobil` klasöründe açın.

```powershell
npm ci
npx expo start --go --lan --port 8081
```

Expo Go ile Metro’nun başlangıç QR kodunu okutun. Laptopta birden fazla ağ kartı varsa Metro’nun ilan ettiği adres telefonun bağlı olduğu ağa ait olmalıdır. Windows Mobil Etkin Noktası kullanılıyorsa `REACT_NATIVE_PACKAGER_HOSTNAME` değerini etkin nokta adaptörünün IPv4 adresiyle ayarlayıp Metro’yu açın. Telefonun tarayıcısından aynı adreste 8081 numaralı porta, köprü için de 5000 numaralı porta erişim kontrol edilebilir.

Uygulama açılınca laptop tarayıcısından `http://127.0.0.1:5000/uygulama/eslestir` adresini açın. Pıtırcık’ın **Bağlantı** ekranında bu sayfadaki eşleştirme QR kodunu okutun. Köprü adresi ve eşleştirme anahtarı elle de girilebilir. Robot kapalıyken uygulamayı incelemek için **Örnek modu dene** modunu açın.

## Yerel kontroller

```powershell
npm run typecheck
npm run lint
npm test
npx expo-doctor
npx expo export --platform android --output-dir dist-kontrol
```

Android kurulum paketi için JDK ve Android SDK gerekir. Expo Prebuild ile Android projesi üretilir. Gradle’ın `:app:assembleRelease` görevi yerel APK çıktısını hazırlar. Bu pakete JavaScript de dahil olduğundan uygulama açılışında Metro gerekmez. Köprü bağlantısı aynı yerel ağdan çalışmaya devam eder.

### APK derleme

1.4.0 sürümü Android sürüm kodu 7 ile gelir. Gezinme animasyonları cihazın hareket azaltma ayarını izler. Profil çakışması uyarısında **Güncel profili yükle** işlemi kaydedilmemiş değişiklikleri sıfırlar. Silme koruması için köprüyü de güncelle.

```powershell
cd mobil
npm ci
npx expo prebuild --platform android
cd android
.\gradlew.bat :app:assembleRelease
```

- `prebuild`'i `--clean` olmadan çalıştırın. `--clean`, `android/app/debug.keystore` dosyasını silip yenisini üretir; yeni imzalı APK telefondaki eski uygulamanın üstüne kurulmaz.
- Çıktı: `android/app/build/outputs/apk/release/app-release.apk`. Yalnız ARM64 için derlenir.
- Release derlemesinde R8 küçültmesi ve kullanılmayan kaynakları atma açıktır (`app.config.js`). Yeni APK açılışta çökerse `$env:PITIRCIK_KUCULT="0"` ile prebuild ve derlemeyi tekrarlayın.
- Ayarlar ekranının altında sürüm, versionCode ve derlendiği kısa commit görünür (ör. `1.4.0 (7) · abc1234`). Sonda `+` varsa APK, commit edilmemiş değişikliklerle derlenmiştir.

Yeni firmware, telefon komutlarını uyguladıktan sonra köprüye onay bildirir. Telefon bekleme, robot reddi ve onay alınamaması durumlarını gösterir. Eski firmware ile ayarların doğrulaması robottan gelen sonraki durum paketiyle yapılır.

### Windows’ta NDK ve uzun yol hataları

Bu bilgisayardaki alternatif derleme, JDK 17 ve kurulu Android NDK 28.2.13676358 ile çalışır. NDK 27.1.12297006 dizininde `source.properties` yoksa veya Ninja dosya yolunu uzun bulursa mobil projenin kısa bir yoldaki kopyasını kullanın. Mobil dizininin tam yolu 27 karakteri geçmesin. Daha önce kullanılan imza dosyasını koruyun. Bu kopyada bağımlılıklar ve Android projesi hazırken `android` dizininden çalıştırın.

```powershell
$env:NODE_ENV = 'production'
.\gradlew.bat -I ..\windows-ndk.gradle --max-workers=4 :app:assembleRelease
```

Yardımcı dosya NDK seçimini o Gradle çalıştırmasıyla sınırlar. CMake geçici dosyaları mobil kopyasının altındaki `a` ve `x` klasörlerinde üretilir. Sistem ayarları ve bağımlılık kaynakları değişmez.
