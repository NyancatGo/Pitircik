# Pıtırcık mobil

## Android’de açma

Uygulama Expo SDK 58 ile çalışır. Laptop Pıtırcık köprüsünü çalıştırır. Telefon ve robot laptopla aynı yerel ağa bağlanır.

Geliştirme sunucusunu `mobil` klasöründe açın.

```powershell
npm ci
npx expo start --go --lan --port 8081
```

Expo Go ile Metro’nun başlangıç QR kodunu okutun. Laptopta birden fazla ağ kartı varsa Metro’nun ilan ettiği adres telefonun bağlı olduğu ağa ait olmalıdır. Windows Mobil Etkin Noktası kullanılıyorsa `REACT_NATIVE_PACKAGER_HOSTNAME` değerini etkin nokta adaptörünün IPv4 adresiyle ayarlayıp Metro’yu açın. Telefonun tarayıcısından aynı adreste 8081 numaralı porta, köprü için de 5000 numaralı porta erişim kontrol edilebilir.

Uygulama açılınca laptop tarayıcısından `http://127.0.0.1:5000/uygulama/eslestir` adresini açın. Pıtırcık’ın **Bağlantı** sekmesinde bu sayfadaki eşleştirme QR kodunu okutun. Köprü adresi ve eşleştirme anahtarı elle de girilebilir. Robot kapalıyken uygulamayı incelemek için **Örnek veri** modunu açın.

## Yerel kontroller

```powershell
npm run typecheck
npm run lint
npm test
npx expo-doctor
npx expo export --platform android --output-dir dist-kontrol
```

Android kurulum paketi için JDK ve Android SDK gerekir. Expo Prebuild ile Android projesi üretilir. Gradle’ın `:app:assembleRelease` görevi yerel APK çıktısını hazırlar. Bu pakete JavaScript de dahil olduğundan uygulama açılışında Metro gerekmez. Köprü bağlantısı aynı yerel ağdan çalışmaya devam eder.

Yeni firmware, telefon komutlarını uyguladıktan sonra köprüye onay bildirir. Telefon bekleme, robot reddi ve onay alınamaması durumlarını gösterir. Eski firmware ile ayarların doğrulaması robottan gelen sonraki durum paketiyle yapılır.
