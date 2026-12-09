# Pıtırcık mobil — başka ajana teknik devir

Tarih: 8 Aralık 2026. Amaç: Android telefonda **Expo Go ile açılmayan uygulamayı** çalıştırmak ve Faz 6'yı tamamlamak.
Kullanıcı Türkçe, kısa iletişim istiyor. Fiziksel işlem isterken mesaj başına tek adım ver.

## 1. Deponun ve çalışma düzeninin özeti

- Depo: `C:\Users\baran\Pitircik`, aktif dal: `mobil-uygulama`.
- Yalnız **yerel git**. Push, uzak depo, GitHub'a yükleme, Expo/EAS hesabı, bulut derleme veya dış servise dosya yükleme YOK.
- Kullanıcı Android kullanıyor. Telefon laptopun **Mobil Etkin Noktasına** bağlı olduğunu söyledi.
- **Hiçbir dosyaya/loga/commit'e** OpenAI anahtarı, Wi-Fi adı/şifresi, oturum kimliği, eşleştirme anahtarı veya kişisel veri koyma.
- `kayitlar/` git dışı. Burada geçici QR'lar ve anahtar bulunur; içeriğini yazdırma/paylaşma.
- Her faz sonunda testler geçerse Türkçe yerel commit. Mevcut çalışma ağacı temiz.
- Güncel commit'ler:
  - `d3a009d` Faz 1 köprü API'si
  - `fc21d7a` Faz 2 robot nabız/uzaktan komut
  - `d9fc67c` Faz 3 Expo iskeleti/canlı yüz
  - `5fa261e` Faz 4 sohbet/asistan/ayarlar
  - `c54b410` Faz 5 cila
  - Ardından başka bir ajan `bc3a642` birleştirmesi ve `5d7c76b` araç değişiklikleri yaptı. Bunlar mevcut dalda, korunacak.

## 2. Faz 1 ve 2 tamamlandı, canlı robot kanıtları

- `kopru/uygulama_api.py`: ayrı Flask Blueprint, uygulama ve nabız uçları, anahtar, QR, komut/eylem kuyruğu.
- `firmware/pitircik_ana/pitircik_ana.ino`: nabız, `qUzak`, ortak seri komut ayrıştırıcı, izin listesi, `/soyle`, `/nefes`.
- `belgeler/README_TAKIM.md`: yeni seri komutlar.
- Robot ESP32-S3, COM5. Derleme FQBN:
  `esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc`
- Köprü testleri: **402/402 PASS**.
- Firmware: flash **%82**, global değişkenler **60.524 bayt**.
- COM5'e yükleme ve canlı doğrulama yapıldı: gerçek nabız, durum, ses **85→80→85**, uygulamadan soru, robot `THINKING→TALKING→HAPPY`.
- Bellek: UI boş yığın **4,65 KB**, ağ **11,97 KB**, Hmm **3,32 KB**, heap yaklaşık **199 KB**.
- Kullanıcı bas-konuşun cevap verdiğini doğruladı.
- Köprü şu an çalışıyor: `http://127.0.0.1:5000/ping` → `ok=True, openai=True`.

## 3. Mobil uygulama mevcut durumu

- `mobil/` Expo **SDK 58.1.1**, React Native 0.88.1, TypeScript 6, Expo Router.
- Sekmeler: Pıtırcık, Sohbet, Asistan, Ayarlar, Bağlantı.
- `app/eslestir.tsx`: kamera QR eşleştirme.
- `src/api/istemci.ts`: tipli API, hata türleri, zaman aşımı, GET/POST/DELETE metodları.
- `src/baglanti/depo.ts`: Android/iOS `expo-secure-store`; `depo.web.ts` web'de anahtar saklamaz.
- `src/components/RobotYuzu.native.tsx`: SVG + Reanimated, göz kırpma, konuşan ağız, tüm durumlar.
- `src/components/RobotYuzu.tsx`: web yedeği; `Halka.native.tsx` SVG, `Halka.tsx` web yedeği.
- Örnek veri modu tüm ekranları destekliyor. Örnek modda gerçek API çağrısı yok.
- Testler:
  - `npx tsc --noEmit`: temiz.
  - `npm run lint`: temiz.
  - `npm test -- --runInBand`: **13/13 PASS**, canlı test varsayılan olarak atlanır.
  - `npx expo-doctor`: **20/20 PASS**.
  - `npm run test:live` + `PITIRCIK_CANLI_TEST=1`: gerçek durum/sohbet/yapılacaklar/istatistik **PASS**.
  - `npx expo export --platform android --output-dir dist-kontrol`: Android paketi üretildi.
  - Web'de dokuz yüz durumu ve tüm sekmeler görüldü.
- Üretim bağımlılıklarında `npm audit --omit=dev`: **0 açık**. Geliştirme/test bağımlılıklarında 20 orta seviye dolaylı paket uyarısı var; SDK bozulmadan bırakıldı.

## 4. Telefon bağlantısında yaşanan sorun

- Kullanıcı Expo Go'yu Android'e kurdu.
- Önce üretilen `exp+pitircik-mobil://192.168.137.1:8081` QR'ı telefon hatası verdi:
  **"Expo Go couldn't open exp+pitircik-mobil://192.168.137.1:8081 because no app on this device can handle it."**
- Ardından `exp://192.168.137.1:8081` denendi; kullanıcı açılmadığını söyledi.
- `npx expo start --lan --port 8081 --clear` çalışıyor. `http://192.168.137.1:8081` laptop üzerinden **HTTP 200**.
- Başlangıçta `_expo/open` yanlış adres (`10.203.174.228`) verdi; `REACT_NATIVE_PACKAGER_HOSTNAME=192.168.137.1` ile Expo yeniden başlatıldı.
- Şu an:
  `GET http://127.0.0.1:8081/_expo/open` Android için:
  `exp://192.168.137.1:8081?__expo_disable_fab=1&__expo_disable_auto_launch=1&__expo_disable_onboarding=1`
  dönüyor.
- En son bu URL'nin büyük QR'ı paylaşıldı: `kayitlar/expo_qr_dogru.png` (git dışı).
- Kullanıcı hâlâ "açılmıyor" dedi. Yeni hatanın ekran görüntüsü/metni alınmadı.
- `app.json` `slug: pitircik-mobil`, `scheme: pitircik`. Bu değerler korunmalı; scheme değiştirerek rastgele deneme yapma.
- `web.output: single`; bu sadece web SSR/önbellek sorunlarını azaltır, Android deep-link'i değiştirmez.
- Windows ağ profili `Public`. `New-NetFirewallRule -DisplayName "Pitircik Expo LAN 8081" ...` denemesi **Erişim engellendi / Error 5** verdi. Yönetici yetkisi gerekiyor; henüz kural eklenmedi.
- Mevcut güvenlik duvarı kuralları sadece kullanıcı sorgulu Node/Python kuralları gösteriyor.
- Telefonun `192.168.137.1:8081` adresine erişip erişemediği henüz kanıtlanmadı.
- Metro PID son kontrolde `37296` idi; komut arka planda kaldığı için değişebilir. Portu kontrol et.

## 5. İlk yapılacaklar (önerilen sıra)

1. Kullanıcıdan **yeni hatanın ekran görüntüsünü veya tam metnini** iste; "açılmıyor"un hangi aşamada olduğunu ayırt et:
   - QR okunmuyor / derin bağlantı açılmıyor,
   - Metro'ya ulaşamıyor,
   - paket indiriliyor ama uygulama kırmızı ekran veriyor,
   - uygulama açılıp hemen kapanıyor.
2. Telefon tarayıcısında `http://192.168.137.1:8081` açtır. Bu sayfa açılmıyorsa problem uygulama değil, **LAN/güvenlik duvarı** olabilir. Kullanıcıdan Windows Güvenlik Duvarı'nda Node.js'e **özel ağ izni** vermesini tek adım olarak iste.
3. Metro çalışırken `_expo/open` çıktısını kontrol et; Android URL'si `exp://192.168.137.1:8081?...` olmalı. Bu URL'nin QR'ını kullan, özel `exp+slug` üretme.
4. Telefon sayfası açılıyorsa QR tarama ve SDK/Expo Go sürümünü kontrol et. SDK 58 destekli Expo Go gerektiğini unutma.
5. Metro paketinin indirilmesi başlıyorsa logları izle; Android özelinde olası `expo-symbols`, `react-native-reanimated` veya `SecureStore` hatasını kök nedenle çöz.
6. Uygulama açıldığında **Pıtırcık eşleştirme** sayfasını laptop üzerinde `http://127.0.0.1:5000/uygulama/eslestir` aç; QR telefondan okutulacak. Anahtarı yazdırma.
7. Faz 6 kabulü: canlı yüz, uygulamadan soru ve robot sesi, ses ayarı, sayaç, yapılacak ekleme. Sonra `belgeler/README_TAKIM.md`, `DEMO_SENARYOSU.md`, `CLAUDE_DEVIR_BAGLAMI.md` ve `mobil/README.md` güncellenecek.

## 6. Dikkat edilecekler

- Expo/EAS hesabı açma, `--tunnel` kullanma, dış servise paket gönderme. Kullanıcı açıkça izin vermeden bulut derleme yok.
- Telefonu farklı Wi-Fi ağına bağlatma; şu an laptop Mobil Etkin Noktasında.
- Gizli anahtarları test/log için kullanırken ekrana bastırma.
- `mobil/dist-kontrol`, `.expo`, `node_modules` git dışı kalmalı.
- `belgeler/MOBIL_UYGULAMA_GOREV.md` ve `MOBIL_UYGULAMA_BAGLAM.md` asıl şartname; onların kurallarını koru.
- Kamera ve SecureStore SDK 58'de Expo Go'da var; yanlışlıkla geliştirme derlemesi gerektiren modül ekleme.
- Kullanıcı yoruldu. Önce bağlantı kök nedenini bul, gereksiz yeni faz/özellik ekleme.
