# Pıtırcık

Bartın Üniversitesi **BTS421** projesi: masada duran, Türkçe konuşan, sevimli bir yapay zekâ robotu.
ESP32-S3 üzerinde OLED gözleri, dokunma/sallama/eğme tepkileri, bulanık mantıkla ruh hâli ve bas-konuş ile
sesli sohbet; laptoptaki köprü OpenAI ile cevap üretir; telefon uygulaması robotu canlı izler ve yönetir.

Bu klasör projenin **tek ve en güncel sürümüdür** (git dalı `main`, 10 Aralık 2026).

## Klasörler

| Klasör | İçerik |
|---|---|
| `firmware/pitircik_ana/` | ESP32-S3 ana yazılımı (Arduino): görevler, yüzler, ses, ağ, nabız, alkış algılama, bulanık mantık |
| `kopru/` | Laptop köprüsü (Python 3.11 + Flask): ses→yazı, cevap, yazı→ses, asistan araçları, mobil API |
| `mobil/` | Telefon uygulaması (Expo / React Native, TypeScript) |
| `araclar/` | Çevrimdışı cümle ve ek ses üreticileri, Wi-Fi yardımcıları, T15 dayanıklılık aracı, alkış testi |
| `belgeler/` | Takım kılavuzu, demo senaryosu, devir ve bağlam belgeleri, inceleme raporu, `referans/` (ana şartname) |
| `kayitlar/` | *(git dışı)* eşleştirme anahtarı, yapılacaklar listesi, günlük istek sayacı, konuşma günlükleri |
| `ciktilar/` | *(git dışı)* hazır Android paketi (APK) ve derlenmiş robot yazılımı |
| `.venv/` | *(git dışı)* köprünün Python ortamı |

## Hızlı başlangıç

1. **Köprü:** `kopru\kopru_baslat.bat` dosyasına çift tıkla. Pencerede `OPENAI_API_KEY: VAR` ve `KOPRU HAZIR` görünmeli.
   Anahtar yalnızca Windows ortam değişkeninde durur; hiçbir dosyaya yazılmaz.
2. **Robot yazılımı** (kart COM5'teyken, bu klasörün kökünden):
   ```
   arduino-cli compile --fqbn esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc firmware\pitircik_ana
   arduino-cli upload -p COM5 --fqbn esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc firmware\pitircik_ana
   ```
3. **Telefon:** `ciktilar\Pitircik-Android-arm64.apk` paketini Android telefona kur ya da geliştirme için
   `cd mobil` → `npx expo start --lan`. Eşleştirme: laptopta `http://127.0.0.1:5000/uygulama/eslestir`
   sayfasındaki QR'ı uygulamadan okut. Telefon laptopun Mobil Etkin Noktasına bağlı olmalı; **ya da** iki cihaza
   Tailscale kurulursa telefon mobil veride/başka Wi-Fi'da da bağlanır (bkz. `belgeler/README_TAKIM.md`,
   "Telefonu her yerden bağlama").
4. **Sunumdan önce** robotun seri portundan `/demo` yaz (ses 85, hafıza ve sayaçlar sıfır, sohbet modu açık) ve
   bir kez `/sicaklik ofset <oda − sensör>` ile sıcaklık sensörünü kalibre et.

Ayrıntılı kurulum, seri komutlar ve sık sorunlar: [`belgeler/README_TAKIM.md`](belgeler/README_TAKIM.md) ·
demo akışı: [`belgeler/DEMO_SENARYOSU.md`](belgeler/DEMO_SENARYOSU.md) ·
tüm geçmiş: [`belgeler/CLAUDE_DEVIR_BAGLAMI.md`](belgeler/CLAUDE_DEVIR_BAGLAMI.md).

## Testler

```
.venv\Scripts\python.exe kopru\test_kopru.py        (OpenAI anahtarı olmayan bir oturumda: canlı test çalışmaz, para harcamaz)
.venv\Scripts\python.exe kopru\test_zeka.py
.venv\Scripts\python.exe araclar\test_dayaniklilik.py
cd mobil && npx tsc --noEmit && npx jest
```

10 Aralık sonuçları: köprü 475/475, asistan araçları 57/57, dayanıklılık aracı 28/28, alkış algılayıcı 11/11,
mobil tip kontrolü temiz ve 28/28; robot yazılımı uyarısız derleniyor (flash %82).

## Açık işler (sunum: 24 Aralık)

- Robotla yapılacak kabul testleri: **T8** (kullanıcının sesiyle 10 soru, ≥ 8 doğru) ve **T15** (30 dk dayanıklılık).
- Telefonla uçtan uca deneme: eşleştirme, canlı yüz, sorulan soruya sesli cevap, ayar değişikliği.
- İlk sesin gecikmesi büyük ölçüde internete bağlı: sunumda laptopa kablolu ya da telefondan USB ile internet ver.
- Robotta ses şu an düşük olabilir; `/demo` 85'e alır.

## Güvenlik

- `kayitlar/`, `.venv/`, `node_modules/`, `ciktilar/` git dışındadır; **eşleştirme anahtarı ve konuşma kayıtları
  asla GitHub'a yüklenmemeli.** Bir depoya göndermeden önce `git status` ile kontrol et.
- Wi-Fi adı/şifresi yalnızca robotun kendi belleğinde (seri porttan girilir), kaynak kodda yoktur.
