# Pıtırcık — Codex için güncel bağlam (10 Aralık 2026 akşamı)

> Bu belge, 10 Aralık öğleden sonra ve akşamı Claude'un yaptığı işleri, projenin şu anki gerçek durumunu ve
> bilinen açıkları anlatır. Daha eski geçmiş: `belgeler/CLAUDE_DEVIR_BAGLAMI.md`, ayrıntılı mimari ve kurallar:
> `belgeler/ROBOT_GELISTIRME_BAGLAM.md` ve `belgeler/MOBIL_UYGULAMA_BAGLAM.md`. **Kod ile belge çelişirse kod doğrudur.**
> Görevin: `belgeler/CODEX_ARASTIRMA_GOREVI.md`.

---

## 1. Tek doğru klasör (önemli)

| | |
|---|---|
| **Projenin tek ve en güncel kopyası** | `C:\Users\Public\Desktop\GitHub\Pitircik` |
| Git | bağımsız depo, dal `main`, **uzak depo yok** (push yapılmaz) |
| Son commit | `9ae8a0f` — bu belge ve görev dosyası bir sonraki commit'te |
| Git kimliği | depoya özel `user.email = pitircik@localhost`, `user.name = NyancatGo` (değiştirme; kişisel e-posta girmesin) |

**Eski kopyalar artık kullanılmaz, dokunma:**
- `C:\Users\baran\.codex\worktrees\sunum-24-aralik\Pitircik` (`sunum-24-aralik` dalı, `a88ac4b`). Oradaki kaydedilmemiş
  iki değişiklik (README + alkış/sohbet) yeni klasöre `c647902` ile alındı.
- `C:\Users\baran\MAİN_PITIRCIK\…` (`Pitircik`, `Pitircik-robot`, `Pitircik-zeka`) — eski dallar ve kaydedilmemiş eski kopyalar.

Yeni klasörde git dışı ama çalışma için gerekli olanlar:
- `.venv\` — köprünün Python ortamı (Flask, openai, numpy, scipy, edge-tts, pyserial, qrcode). Köprüyü ve testleri hep bu Python ile çalıştır.
- `mobil\node_modules\` — Expo SDK 58 bağımlılıkları (kopyalandı; `npm install` gerekmez).
- `kayitlar\` — yalnız `uygulama_anahtari.txt` (telefon eşleştirme anahtarı — **asla yazdırma/paylaşma**),
  `yapilacaklar.json`, `gunluk_sayac.json`; konuşma günlükleri `sorular_YYYY-MM-DD.jsonl` buraya yazılır (kişisel).
- `ciktilar\` — `Pitircik-Android-arm64.apk` (telefonda kurulu sürüm) ve `firmware\` (robottaki güncel derleme: `.bin`,
  `flash_args`, `partitions.csv`).

Satır sonları: depo Windows'ta `core.autocrlf` ile açıldı, `.ino` ve `.py` dosyaları **CRLF**. Betikle düzenlerken
satır sonunu koru (Python'da `newline=""` ile oku, `\r\n` ↔ `\n` çevir).

## 2. Şu anki canlı kurulum

- **Robot (ESP32-S3, COM5):** `9ae8a0f` yazılımı yüklü ve çalışıyor. Laptopun Windows Mobil Etkin Noktasına bağlı
  (`192.168.137.19`, RSSI ≈ −34 dBm). Ses seviyesi kullanıcı tarafından 57'ye ayarlı (sunumda `/demo` 85'e alır).
- **Köprü:** yeni klasörden `kopru\kopru_baslat.bat` ile ayrı bir pencerede çalışıyor (`0.0.0.0:5000`).
  Not: ajan ortamında `Start-Process <bat>` reddedildi; `cmd /c start "Pitircik Kopru" "<yol>\kopru_baslat.bat"` çalıştı.
  Başka bir süreç 5000'i tutuyorsa yeni köprü açılmaz; önce `Get-NetTCPConnection -LocalPort 5000` ile kontrol et.
- **Tailscale:** laptop (`pc`, `100.97.44.27`) ve telefon (`xiaomi-15t-pro`, `100.124.196.75`, Android 17) aynı tailnet'te,
  ikisi de bağlı; doğrudan bağlantı (aracı sunucu yok), gecikme 57–94 ms.
- **Telefon:** APK kurulu, eşleştirme sayfasındaki "Her yerden (Tailscale)" QR'ı ile eşleşti; **Wi-Fi kapalı, mobil
  veriyle** köprüye bağlandı ve robotu çevrimiçi gördü.
- Laptopun interneti yurt Wi-Fi'sinden (`10.203.174.x`); etkin nokta aynı radyodan 2,4 GHz yayın yapıyor.

## 3. 10 Aralık'ta yapılanlar (commit sırasıyla)

### 3.1 `a88ac4b` (Codex) — OLED sayaç komutları + Windows ses yedeği
- Köprü: "sayacı 20 saniye göster / tam ekranda tut / gizle" kalıpları LLM'e gitmeden `_sayac_ekran_istegi()` ile
  yakalanır, `sayac_ekrani` aracı doğrudan çalışır (`_SAYAC_EKRAN_ONAY` sabit cevapları, TTS önbelleğine alınır).
- `kopru/tts_windows.py`: OpenAI sesi çökerse önce Windows'un yerel Türkçe sesi (PowerShell + WinRT
  SpeechSynthesizer, en fazla 4 sn), sonra Edge-TTS (artık `EDGE_TTS_TOPLAM_SN = 8`). Bu laptopta tek Türkçe Windows sesi
  **Microsoft Tolga (erkek)**; sage ve Edge Emel kadın sesi → cevap ortasında ses değişebilir. Ölçüm: 0,5 sn, 16 kHz mono.

### 3.2 `c647902` — Codex'in kaydedilmemiş işi kaydedildi
- Çift alkış artık **yalnız tepki**: merak yüzü + iki nota (`SFX_DINLE`), butonsuz dinleme **başlamaz** (konuşmak için
  Buton 1). `ALKIS_EFENDIM_MS` sabiti artık kullanılmıyor.
- Sohbet modu (soru sonrası butonsuz dinleme) **varsayılan kapalı** (`prefs.getBool("sohbet", false)`); `/sohbet ac`
  ya da `/demo` açar. README buna göre.

### 3.3 `3003758` — Sağlamlık
1. **Uyarlanır nabız.** Köprü her anahtarlı uygulama isteğinde `_uygulama_son` zamanını tutar
   (`uygulama_api._anahtar_kapisi`). `/robot/nabiz` cevabına `uygulama_aktif` eklenir: telefon son
   `UYGULAMA_AKTIF_SN = 8` sn içinde geldiyse ya da kuyrukta iş varsa `true`. Robot: `NABIZ_MS = 1000` (telefon açık),
   `NABIZ_BOS_MS = 4000` (telefon kapalı), `NABIZ_YAVAS_MS = 10000` (Wi-Fi yok); `gUygulamaAktif` (alan yoksa hızlı kalır).
   Durum değişince 300 ms sonra erken nabız sürüyor.
2. **Cevap öncesi ek nabızlar kaldırıldı** (`doAskText`, `doSoyle`, `doSelam`): zayıf ağda cevabı 1,5 sn'ye kadar
   geciktiriyordu. `oyunAnimBekle` içinde nabız yalnız animasyona sığıyorsa (`gecenAnim + 1600 < OYUN_ANIM_MS`).
3. **Dinlerken telefon komutu kaydı kesmez.** Firmware `uzakDinlemeyiBozar()` — robot LISTENING iken uzaktan gelen
   `/sor /soyle /nefes /yuz /demo` reddedilir; telefondan gelen oyun eylemi LISTENING'de reddedilir (teslim onayı
   `false`). Köprü: `_robot_bos_mu()` LISTENING'i meşgul sayar; `/uygulama/oyun` LISTENING'de 409.
4. **Sıcaklık kalibrasyonu.** Sıcaklık MPU6050'nin çip sıcaklığı (odadan yüksek okur; 25–27 °C ham). `/sicaklik ofset <C>`
   (−15…15, Preferences `sic_ofset`, `gSicOfset`), `currentTempC()` = ham + ofset (elle değer yoksa). `/sicaklik`
   ham/ofset/düzeltilmiş yazar. "Erime" eşiği `SICAKLIK_SICAK_C` 30 → **32 °C**. Henüz kalibre edilmedi.

### 3.4 `b02fb4d`, `3b2820f` — Klasör düzeni
Kök `README.md` (yapı, hızlı başlangıç, testler, açık işler, güvenlik), inceleme raporu `belgeler/` altına,
`.gitignore`: `ciktilar/`, `*.keystore`, `firmware/pitircik_ana/build/`.

### 3.5 `bd38adf` — Telefon her yerden (Tailscale)
- `ayarlar.UZAK_AGLAR = ["100.64.0.0/10", "fd7a:115c:a1e0::/48"]`, `UZAK_YOLLAR = ("/uygulama/",)`,
  `UZAK_TEK_YOLLAR = ("/ping",)`; env `PITIRCIK_UZAK_AGLAR` (`yok` = kapalı).
- `pitircik_kopru._ag_kapisi`: `IZINLI_AGLAR` her şeye; Tailscale yalnız `/uygulama/*` (anahtarlı) ve `/ping`.
  **`/ask`, `/ask_text`, `/soyle`, `/selam`, `/audio`, `/robot/*` dışarıdan 403** (OpenAI kredisi dışarıdan harcanamaz).
  Canlı doğrulandı: Tailscale adresinden `/ping` 200, `/ask_text` 403.
- Eşleştirme sayfası (`/uygulama/eslestir`, yalnız 127.0.0.1): Tailscale açıksa önce "Her yerden (Tailscale)", sonra
  "Aynı ağ (etkin nokta)" QR'ı; yoksa kurulum ipucu. Laptop Tailscale adresi `uygulama_api._tailscale_ip()`
  (arayüzler, yoksa `tailscale ip -4`). Mobil uygulama değişmedi (Android'de düz HTTP açık).
- Belgeler: `README_TAKIM.md` → "Telefonu her yerden bağlama (Tailscale)".

### 3.6 `9ae8a0f` — Ekstralar + telefon onayı
1. **`alarm_kur`** (`asistan_araclari._alarm_kur`): `saat` HH:MM, `yarin` bool|null, `mesaj`; bir sonraki geliş ya da
   açıkça yarın; 30 sn – 48 saat; robotun mevcut **hatırlatma** sayacını kullanır (`{"tur":"hatirlatma","sn":..,"metin":"Saat 08:00. Günaydın, kalkma vakti!"}`).
   **Robot kapanırsa/yeniden başlarsa alarm silinir** (sayaçlar `millis()` tabanlı, kalıcı değil).
2. **`sarki_soyle`** (`ad`: `dogum_gunu | kucuk_yildiz | ninni | neseli | null`): eylem `{"tur":"melodi","ad":..}`.
   Firmware: `MEL_*` nota tabloları (`struct Nota {f, ms}` — Arduino otomatik prototipleri yüzünden tür dosyanın
   başında tanımlı), `melodiCal()` cevaptan sonra ağ görevinde çalar (`toneSeg`, amfi kilidi, Buton 1 keser),
   `EVT_DANS` → UI `OY_DANS` + `yuzDans()` (`ifadeler.h`; zıplayan mutlu yay gözler, süzülen notalar); melodi sırasında
   butonsuz dinleme planlanmaz. Süreler: neşeli ~6 sn, doğum günü 9,9 sn, küçük yıldız ~13 sn, ninni 13,5 sn.
   Melodiler eski kamu malı parçalar + özgün ezgi; söz yok.
3. **Gece modu:** 23:00–07:00 (`yerelSaat`, köprü saatinden) `display.dim(true)` ve ses yarı (`etkinSes()` dört ölçek
   noktasında); `gGeceMuaf` alarm/sayaç anonsunu tam seste tutar (`CMD_SOYLE arg 1` = sayaç anonsu). `/gece ac|kapa`
   (Preferences `gece`, varsayılan açık; uzak izin listesinde). Canlı görülmedi (saat 23 olmadı).
4. **Telefon komut onayı hızlandı.** Sorun: telefondan gelen `/sor`'un "uygulandı" onayı ancak cevap + şarkı bittikten
   sonraki nabızla gidiyordu (ölçüm 24,7 sn; uygulama 32 sn bekliyor). İlk düzeltme görevler arası yarış yüzünden çalışmadı
   (ağ görevi, UI onayı yazmadan önce bakıyordu). Çözüm: UI uzaktan gelen komutları işaretler (`CMD_ASK_TEXT arg 1`,
   `CMD_SOYLE arg 2`), ağ görevi `uzakOnayiGonder()` ile onayı en fazla 150 ms bekleyip tek kısa nabız atar
   (`onayBekliyor()`, `gSonGidenOnay`). Canlı ölçüm: komut robota ulaştıktan **0,1 sn** sonra onay.
5. Talimat (`ayarlar.SISTEM_TALIMATI_SABIT`): araç listesine `alarm_kur`, `sarki_soyle`; kullanım kuralı (şarkı sözü okuma,
   kısa giriş cümlesi). `_YAN_ETKI_KELIME`: `alarm_kur` ("alarm","uyandir","kaldir"), `sarki_soyle` ("sarki","melodi",
   "muzik","dans","ninni"). Toplam **23 araç**.

## 4. Test ve derleme

| Kontrol | Komut | Son sonuç |
|---|---|---|
| Köprü | `.venv\Scripts\python.exe kopru\test_kopru.py` — **OPENAI_API_KEY olmayan oturumda** (Git Bash: `env -u OPENAI_API_KEY`), yoksa canlı testler para harcar | 475/475 |
| Araçlar | `… kopru\test_zeka.py` | 57/57 |
| Dayanıklılık aracı | `… araclar\test_dayaniklilik.py` | 28/28 |
| Alkış DSP | `g++ -std=c++17 -O1 -o test_alkis.exe araclar\test_alkis.cpp` | 11/11 |
| Mobil | `cd mobil && npx tsc --noEmit && npx jest` | temiz, 28/28 |
| Firmware | `arduino-cli compile --fqbn esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc firmware\pitircik_ana` | uyarısız, flash %82 (2.603.272 / 3.145.728) |

Konsolda Türkçe/`≤` için `PYTHONIOENCODING=utf-8`. Git Bash'te `curl -d` ile Türkçe gövde yanlış kodlanır; JSON'u Python ile gönder.

**Canlı doğrulananlar (10 Aralık):** telefondan mobil veriyle Tailscale `/ping` ✓ · APK kurulumu ve Tailscale QR ile
eşleşme ✓ · robot çevrimiçi ve nabız ✓ · "doğum günü şarkısı" ve "ninni" robotta çaldı, dans yüzü açıldı ✓ ·
telefon onayı 0,1 sn ✓ · seri port 50/50 ve yazma zaman aşımı yok ✓ (Codex) · yükleme sonrası açılış: OLED, MPU, mik, amfi ok.

## 5. Bilinen açıklar ve sınırlar

- **Ağ:** robotun nabız istekleri arada bağlanamıyor (`[Nabiz] HTTP -1, 703 ms`). Laptop hem yurt Wi-Fi'sine bağlı hem
  2,4 GHz etkin nokta yayınlıyor (tek radyo). Sunumda laptopa kablolu ya da telefondan USB internet önerildi.
- **Gecikme:** yurt ağında LLM 4–7 sn, ilk ses köprüde 8 sn civarı (7–8 Aralık medyanı 4,7–5,7 sn). Soru başına
  ~8.200 giriş token (yarısı önbellekten; 23 araç şeması + uzun talimat + 10 tur hafıza). T8'in 4 sn hedefi açık.
- **Alarm kalıcı değil** (robot yeniden başlarsa gider); tekrarlayan alarm yok.
- **Yedek ses** Windows'ta erkek ses (Tolga); Edge yavaş olabilir.
- Alkışta çalınan iki nota, sohbet modunda "dinliyorum" anlamına gelen notayla aynı (kafa karıştırabilir).
- **Taildrop** (Tailscale dosya gönderme) telefona çalışmadı (telefonda alma klasörü ayarlı değil olabilir); APK geçici
  HTTP yayınıyla kuruldu.
- Kabul testleri yeni yazılımla yapılmadı: **T8** (kullanıcının sesiyle 10 soru) ve **T15** (30 dk). Sıcaklık ofseti ayarlanmadı.
- Robot yalnız istemci; `/robot/nabiz` kimlik doğrulamasız (etkin nokta şifresine güveniyor).
- Mobil uygulamada değişiklik = yeni APK derlemesi (Android/Gradle araçları bu laptopta var; Codex daha önce derledi).
- Flash %82 (uygulama bölümü 3 MB; iki OTA yuvası `app0`/`app1` + 9 MB FAT, bkz. `ciktilar/firmware/partitions.csv`): büyük ses verisi eklemek sınırlı. PSRAM 8 MB (OPI).

## 6. Kurallar (özet — tamamı `ROBOT_GELISTIRME_BAGLAM.md` §1)

- `OPENAI_API_KEY` yalnız Windows ortam değişkeninde; hiçbir dosyaya/loga/sohbete yazılmaz ("var/yok"). Eşleştirme
  anahtarı ve Wi-Fi bilgileri de yazdırılmaz. Kişisel veri (ad, e-posta, telefon, konuşma içerikleri) dosyaya/commit'e girmez.
- Git yalnız yerel; **push yok**, uzak depo ekleme yok. Bir şeyi internete yayınlama.
- Bütçe: OpenAI kredisi azdır; günlük sınır 300; yeni ücretli model/servis eklemeden önce kullanıcıya sor.
  Gemini/ElevenLabs ürüne eklenmez.
- Donanım: GPIO 17 ve yasaklı pinler (0, 3, 45, 46, 19, 20, 43, 44, 35, 36, 37, 18, 21, 5V) yok; ses 16 kHz mono;
  `Adafruit_MPU6050`/Huge APP/FFat yok; kablo değişikliği önerme. Onaylı ses: `sage`, hız 1.15, sunumda `/ses 85`.
- `.ino`'da varsayılan parametreli fonksiyon yok; dosyanın ortasında yeni `struct`/`enum` tanımlayıp fonksiyon
  imzasında kullanma (Arduino prototipleri en başa eklenir → türü en üste koy).
- Kullanıcı Baran: Türkçe, kısa ve sade; özellik/tasarım kararlarını ajana bırakır ama ücretli/riskli adımlarda onay ister;
  fiziksel adımlar tek tek.
