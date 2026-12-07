# Pıtırcık — Claude Devir Bağlamı (7 Aralık 2026)

Bu belge, Bartın Üniversitesi **BTS421** dersi için geliştirilen **Pıtırcık** sesli yapay zekâ masa robotu projesinde şu ana kadar yapılan tüm işleri, çözülen teknik sorunları, güncel sistem durumunu ve kalan adımları özetler. Devralan ajan olarak doğrudan buradan devam edebilirsin.

> **Ana şartname:** `C:\Users\baran\Pitircik\belgeler\referans\PITIRCIK_IS_DOSYASI.md` (bu dosya `Pitircik.md` ile çeliştiğinde geçerlidir).

---

## 1. Özet ve Mevcut Durum

- **Hedef:** Donanımı tamamlanmış ESP32-S3 N16R8 masa robotunun yazılımını (laptop Python/Flask köprüsü + ESP32 ana yazılımı + çevrimdışı mod + demo dokümanları) uçtan uca bitirmek ve kabul testlerinden (T1–T15) geçirmek.
- **Şu an çalışan kısım (canlı doğrulandı):**
  - Pıtırcık Wi-Fi üzerinden laptop köprüsüne bağlanıyor (`24 ms`, `%0` paket kaybı).
  - Buton 1'e bas-konuş ile ses kaydediliyor → OpenAI ses→yazı + JSON cevap + 24→16 kHz ses sentezi yapılıyor → ESP32 hoparlörden çalıyor, OLED'de Türkçe'den ASCII'ye çevrilmiş 4×21 metin ve duyguya göre RoboEyes yüzü gösteriliyor.
  - Köprü veya internet yoksa flash içindeki 9 hazır cümleyle (`phrases.h`) çevrimdışı çalışıyor.
  - Son yapılan iyileştirme (kullanıcı **henüz dinleyip onaylamadı**): ses seçimi **`sage`** yapıldı, sert sıkıştırma (`tanh`) yerine temiz ses işleme (240 Hz yüksek geçiren + 2,8 kHz konuşma netliği + zarf dengeleyici) eklendi ve ESP32 sesi `/ses 85` olarak ayarlandı.

---

## 2. Kullanıcıyla Çalışma, Güvenlik ve Yapılmayacaklar

- **İletişim kuralları:** Baran elektronikte yeni. **Türkçe, kısa ve sade** konuş; teknik terimleri tek cümleyle açıkla. Fiziksel bir adım isteyeceksen **tek mesajda tek adım** iste. Pin anlatırken breadboard koordinatı değil kartın üstünde yazan GPIO etiketini kullan. Onay almadan kablo değiştirtme.
- **Güvenlik (kesin kurallar):**
  - `OPENAI_API_KEY` **yalnızca** Windows Kullanıcı ortam değişkeninden okunur (durumu: `VAR`). Koda, dosyaya, `.env`'ye, loga, seri porta, sohbete **asla** yazılmaz; kontrol ederken yalnızca `var / yok` yaz.
  - Wi-Fi adı ve şifresi kaynak koda yazılmaz; seri porttan ESP32 `Preferences` (`pitircik`) alanına kaydedilir ve asla geri yazdırılmaz.
  - Hiçbir şeyi herkese açık bir yere (GitHub, pastebin vb.) yükleme.
  - **Bütçe koruması:** OpenAI hesabında ~4 dolar kredi var. Günlük sınır `GUNLUK_SINIR = 300`, kayıt ≤ 6 sn, cevap ~25 kelime, `LLM_MAX_TOKENS = 200`. Daha pahalı modele geçmeden önce kullanıcıya sor.
- **Yapılmayacaklar (`PITIRCIK_IS_DOSYASI.md` Bölüm 3 & 8):**
  - Gemini veya ElevenLabs entegrasyonu **uygulanmaz** (yalnızca OpenAI zinciri + Edge-TTS yedeği).
  - `GPIO 17` / `PIN_AMP_SD` **kullanılmaz** — donanımda amfinin SD pini doğrudan VIN'e bağlı (amfi hep açık). Boştayken amfiye veri yazma; çalma bitince sessizlik gönder.
  - Amfiye 24 kHz doğrudan gönderilmez (her ses yolu **16 kHz s16le mono**; amfi tarafında mono örnek L+R stereo çerçeveye çoğaltılır).
  - `Adafruit_MPU6050` **kullanılmaz** (klon sensörde `WHO_AM_I` yüzünden başarısız olur); ham `Wire` okuma kullanılır.
  - `Huge APP` bölümleme ve `FFat` kullanılmaz.
  - Dokunulmayacak pinler: `0, 3, 45, 46, 19, 20, 43, 44, 35, 36, 37, 18, 21`, kartın `5V` pini.

---

## 3. Doğrulanmış Donanım, Ortam ve Derleme Bilgileri

### 3.1 Pin Haritası
| İşlev | GPIO / Adres | Not |
|---|---|---|
| OLED SSD1306 128×64 (I2C) | SDA **41**, SCL **42**, `0x3C` (yedek `0x3D`) | `Wire.setClock(400000)` |
| GY-521 / MPU-6050 | aynı I2C, `0x68` (AD0 → GND) | Ham `Wire`, ivme + iç sıcaklık |
| TTP223B dokunma | **47** | `INPUT`, `HIGH` = dokunuldu (pull-up yok) |
| Buton 1 (bas-konuş) | **40** | `INPUT_PULLUP`, `LOW` = basılı |
| Buton 2 (MOD) | **39** | `INPUT_PULLUP`, `LOW` = basılı |
| INMP441 mikrofon | WS **4**, SCK **5**, SD **6**, L/R → GND | 32-bit mono sol kanal, önce başlatılır |
| MAX98357A amfi (8 Ω 3 W) | DIN **7**, BCLK **15**, LRC **16** | `I2S_SLOT_MODE_STEREO` (L+R kopya), sonra başlatılır |
| Güç | Kablo 1: ESP32 native USB (`COM5`) · Kablo 2: ayrı USB-A→C ile amfiye 5 V | Ortak GND jumper'ı var |

### 3.2 Kurulu Araçlar ve Sürümler
- **OS / Kabuk:** Windows, PowerShell 5.1 (`&&` yerine `;` ve `$LASTEXITCODE` kullan).
- **Arduino CLI:** `1.6.0` · **ESP32 Core:** `esp32:esp32 4.0.0` (bununla devam edilir).
- **Kütüphaneler:** `FluxGarage RoboEyes 1.1.1`, `Adafruit SSD1306 2.5.18`, `Adafruit GFX Library 2.0.0`, `Adafruit BusIO 1.17.4`, `ArduinoJson 7.4.3`, `eFLL 1.5.1`.
- **Python:** `3.11.9` (`C:\Users\baran\Pitircik\.venv\Scripts\python.exe` kullan; `python3` Windows Store takma adına gider!). Paketler: `flask 3.1.3`, `openai 3.65.0`, `numpy 2.4.6`, `scipy 1.17.1`, `edge-tts 7.4.2`.
- **FFmpeg:** `9.0` kurulu (`PATH` üzerinde).
- **Derleme ve Yükleme (değiştirme):**
  ```powershell
  arduino-cli compile --fqbn "esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc" C:\Users\baran\Pitircik\firmware\pitircik_ana
  arduino-cli upload -p COM5 --fqbn "esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc" C:\Users\baran\Pitircik\firmware\pitircik_ana
  ```
- **Son derleme boyutu:** `1.861.100`–`1.862.xxx` bayt flash (~%59), ~52 KB global RAM (%15), 8 MB PSRAM (`7.64 MB` boş).

---

## 4. Proje Dosya Haritası (`C:\Users\baran\Pitircik\`)

| Yol | Açıklama |
|---|---|
| `.gitignore` | `*.log`, `kayitlar/`, `__pycache__/`, `*.pyc`, `.venv/` hariç |
| `kopru\ayarlar.py` | Model adları, `TTS_SES = "sage"`, `TTS_HIZ = 1.15`, DSP hedefleri, sistem talimatı |
| `kopru\pitircik_kopru.py` | Flask sunucusu (`/ping`, `/ask`, `/ask_text`, `/audio/<id>`), model yedeği, DSP, günlük sayaç, JSONL |
| `kopru\test_kopru.py` | `--offline` (59 sahte/birim test) ve canlı uçtan uca testler (72/72 geçti) |
| `kopru\requirements.txt` | Python bağımlılıkları |
| `kopru\kopru_baslat.bat` | `.venv` üzerinden tek tıkla köprü başlatıcı |
| `firmware\pitircik_ana\pitircik_ana.ino` | ESP32-S3 ana yazılımı (Core 1 UI/RoboEyes/eFLL/MPU/Seri, Core 0 Wi-Fi/HTTP/I2S) |
| `firmware\pitircik_ana\phrases.h` | 9 çevrimdışı cümle (`825 KB`, 26,4 sn; 7 Aralık'ta OpenAI `sage` sesiyle, köprüyle aynı ses işlemeden geçirilip `/ses 85` yüksekliğinde üretildi) |
| `firmware\yedek\phrases_edge_2026-12-07.h` | Eski Edge-TTS cümlelerinin yedeği (derlemeye girmez) |
| `araclar\cumleler.txt` | 9 cümle listesi (0–6 `OFFLINE_EKRAN` sırası, 7 açılış, 8 "duyamadım") |
| `araclar\pitircik_cumleler.py` | `--openai` / `--edge` / `--mp3-dir` ile `phrases.h` üretici |
| `araclar\wifi_ayarla.bat` & `wifi_bagla.ps1` | Otomatik Wi-Fi/Hotspot algılayıp `COM5` üzerinden bağlayan araç |
| `araclar\sesleri_dinle.bat` | `nova` / `shimmer` / `sage` örneklerini sırayla çalan betik |
| `araclar\seri_test.ps1` | `COM5` otomatik seri test betiği |
| `belgeler\README_TAKIM.md` | Takım kullanım ve sorun giderme kılavuzu (hotspot değişikliği için güncellenmeli) |
| `belgeler\DEMO_SENARYOSU.md` | 5–6 dakikalık sunum senaryosu (hotspot değişikliği için güncellenmeli) |
| `belgeler\referans\*` | `PITIRCIK_IS_DOSYASI.md`, `Pitircik.md`, `pitircik_wokwi_sanal_ikiz.ino` |
| `kayitlar\*` | WAV ses örnekleri, günlük JSONL ve sayaç, derleme/seri test günlükleri |

---

## 5. Çözülen Kritik Sorunlar ve Güncel Ayarlar

### 5.1 Wi-Fi Paket Kaybı (%83 kayıp → 3 ms, %0 kayıp)
- **Sorun:** Telefon hotspot'u (Xiaomi 15T Pro, 2,4 GHz `802.11ac`) ile ESP32-S3 arasında laptop → ESP32 pinglerinde `%50–%100` paket kaybı, `141–950 ms` gecikme, `E wifi:addba response cb: sta bss deleted` ve `HTTP -11 (read Timeout)` yaşandı (45 sn TCP takılması).
- **Çözüm 1 (ağ mimarisi):** Telefon internetini laptopa verip, **Windows Mobil Etkin Nokta** açıldı (`192.168.137.1`). Pıtırcık doğrudan laptopun ağına bağlandı → ping **3 ms, %0 kayıp**, `/ping` **24 ms**, canlı `/ask` **4,9–6,7 sn**!
- **Çözüm 2 (firmware):** `pitircik_ana.ino`'da `WiFi.begin()` **sonrası** `WiFi.setSleep(false)`, `esp_wifi_set_ps(WIFI_PS_NONE)`, varsayılan `802.11b/g` (`gWifiBgOnly = true`), `WIFI_POWER_13dBm`, geç Wi-Fi bağlantısında otomatik `bridgePing()` ve canlı ayar için `/tx <5..19>`, `/proto <bg|bgn>` seri komutları eklendi.
- **Not:** `wifi_bagla.ps1` Mobil Etkin Nokta açıksa otomatik onu ve `192.168.137.1` IP'sini seçer. Mobil Etkin Nokta ayarında bandın `2,4 GHz` (veya çalışan `Auto`) olması gerekir.

### 5.2 Ses Kesilmesi ve Ses Kalitesi (MAX98357A + DSP)
- **Sorun 1:** İlk açılışta ESP32 sesi `/ses 40`'ta kaldığı için kısık geliyordu.
- **Sorun 2:** `/ses 100` + agresif `tanh` sıkıştırma + `-1.5 dBFS` tepe ayarıyla hoparlör amfisi USB 5 V hattından ani aşırı akım çektiği için konuşma ortasında ses kesiliyordu (ESP32 resetlemedi; tüm 112.640 bayt 165 ms'de indirilip çalınmıştı).
- **Çözüm (`ayarlar.py` & `pitircik_kopru.py`):**
  - `tanh` dalga şekillendirici kaldırıldı (tiz bozulmasını önlemek için).
  - 4. derece **240 Hz yüksek geçiren filtre** (çıplak 8 Ω hoparlörü titreten/akım çeken alt basları keser) + **+3,5 dB @ 2800 Hz** konuşma netliği ekolayzırı + **6800 Hz alçak geçiren filtre** + bozunumsuz ileri-bakışlı (`maximum_filter1d` + `uniform_filter1d`) zarf dengeleyici eklendi.
  - Tepe hedefi `-2.0 dBFS`, ESP32 ses seviyesi `/ses 85` yapıldı. Canlı `/ask_text` ölçümü: `pk=-2.00 dBFS`, `rms=-16.87 dBFS`.
  - Kullanıcı seçimi: **`sage`** sesi, `TTS_HIZ = 1.15`, `"robot sesi"` talimatı kaldırılıp tatlı/akıcı Türkçe talimatı kondu.

### 5.3 Canlı Çalışan OpenAI Modelleri ve Süreler
- Antigravity oturumundan önce `OPENAI_API_KEY` Windows `User` kapsamına eklendiği için Process ortamında yoktu; köprü ve testler `User` kapsamından anahtarı okuyarak çalıştırıldı.
- **Modeller (`ayarlar.py`):** STT `gpt-transcribe` (yedek `gpt-4o-mini-transcribe`), LLM `gpt-6-luna` (yedek `gpt-5.4-nano`, `gpt-5-mini`), TTS `gpt-4o-mini-tts` (`sage`, yedek Edge-TTS `tr-TR-EmelNeural`).
- **Gözlenen canlı süreler:**
  - `/ask_text` (masaüstü): ortalama **3,39 sn** (5 deneme).
  - `/ask` (gerçek mikrofon kaydı, ESP32 → köprü → ESP32): **4,9 – 6,7 sn** (`STT 0,8–2,1 sn | LLM 1,4–2,8 sn | TTS 1,5–2,2 sn`).
- **Köprü süreci notu:** Antigravity kapatıldığında arka plan görevi durur; devam ederken `kopru\kopru_baslat.bat` ile başlat (veya arka planda `.venv\Scripts\python.exe kopru\pitircik_kopru.py` çalıştır).

---

## 6. Faz ve Kabul Testi Durumu (T1–T15)

| Test | Durum | Not |
|---|---|---|
| Faz 0 & Faz 1 (Köprü) | **TAMAM** | `test_kopru.py`: 59/59 offline, 72/72 canlı PASS; kullanıcı `sage` seçti |
| Faz 2 (İskelet & yüzler) | **KISMEN DOĞRULANDI** | Derlendi, yüklendi, seri komutlarla tüm yüzler + bulanık mantık doğrulandı; fiziksel dokunma/sallama/Buton 2 kullanıcının elinde kontrol edilmeli |
| Faz 3 (Wi-Fi + `/sor`) | **TAMAM** | `192.168.137.1` ile canlı `/ping` 24 ms ve `/sor` doğrulandı |
| Faz 4 (Bas-konuş mikrofon) | **ÇALIŞIYOR, İNCE AYAR KALDI** | Canlı `/ask` 3 kez doğru duydu; 10 soruluk doğruluk testi + `≤ 4 sn` gecikme hedefi kaldı |
| Faz 5 (Çevrimdışı `phrases.h`) | **TAMAM** | 7 Aralık: `sage` sesiyle yeniden üretildi, yüklendi; açılış + `/cevrimdisi` ile `/sor` seri testte çaldı |
| Faz 6 (Cila & demo) | **BEKLİYOR** | Hotspot doküman güncellemesi + gecikme iyileştirme + T1–T15 + 30 dk test |

**T1–T15 özeti:**
- Otomatik doğrulananlar: T7 (`/sor`), T11 (çevrimdışı mod seri test), T13 (günlük sınır `429`), T14 (anahtar sızıntısı yok).
- Kalan / elle doğrulanacaklar: T1 (açılış), T2–T4 (dokunma/sallama), T5 (Buton 2 MOD ekranı), T6 (uyku/uyanma), T8 (10 sesli soru ve ≤ 4 sn), T9 (0,2 sn kısa basma), T10 (7 sn basılı tutma), T12 (Wi-Fi'siz açılış), T15 (30 dk dayanıklılık).

---

## 7. Kalan İşler (Öncelik Sırasıyla)

1. ~~Ses onayı~~ **TAMAM (7 Aralık):** Kullanıcı canlı `/sor` cevabını dinledi: "net ve hoş". `sage` + mevcut DSP + `/ses 85` referans sestir; sormadan değiştirme.
2. ~~`phrases.h`'i `sage` sesiyle yeniden üret~~ **TAMAM (7 Aralık):** `pitircik_cumleler.py` artık `speed=TTS_HIZ` kullanıyor ve köprünün `postprocess_pcm16k` işlemini aynen uyguluyor (tepe ≈ −3,4 dBFS = köprü sesi × `/ses 85`).
3. **Gecikmeyi ≤ 4 sn hedefine çek (Faz 6.1):**
   - Şu an canlı `/ask` **4,9–6,7 sn** sürüyor (`STT 0,8–2,1 sn | LLM 1,4–2,8 sn | TTS 1,5–2,2 sn`).
   - Hızlandırma adayları: `STT_MODELLER` içinde `gpt-4o-mini-transcribe` vs `gpt-transcribe` hızını ölçmek; `LLM` çıkış/talimat kısalığını ve `reasoning_effort` ayarını kontrol etmek; kullanıcının onayını almadan model maliyetini artırmamak.
4. **Belgeleri güncelle (`README_TAKIM.md` & `DEMO_SENARYOSU.md`):**
   - Sunumda/demoda **Windows Mobil Etkin Nokta (`192.168.137.1`)** yöntemini, `araclar\wifi_ayarla.bat`, `araclar\sesleri_dinle.bat`, `/tx` ve `/proto` komutlarını belgelere ekle (eski belgeler yalnızca telefon hotspot'unu anlatıyor).
5. **Kabul testleri (T1–T15) + 30 dk dayanıklılık testi:**
   - T8 için 10 sesli sorudan ≥ 8 doğru `duyulan` ve gerekirse `/mik <8-20>` ayarı.
   - T1–T6, T9, T10, T12, T14 (son sızıntı taraması) ve T15 (30 dk boyunca 2 dk'da bir soru + `/durum` heap/PSRAM takibi).
6. **Faz 7 (Telegram kumandası — isteğe bağlı):** Yalnızca tüm fazlar biterse ve kullanıcı isterse sorup başla.
