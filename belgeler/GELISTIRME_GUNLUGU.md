# Pıtırcık — Geliştirme günlüğü (8 Aralık 2026, Pıtırcık 2.0)

Bu belge, Bartın Üniversitesi **BTS421** dersi için geliştirilen **Pıtırcık** sesli yapay zekâ masa robotu projesinde şu ana kadar yapılan tüm işleri, çözülen teknik sorunları, güncel sistem durumunu ve kalan adımları özetler. Devralan ajan olarak doğrudan buradan devam edebilirsin.

> **Ana şartname:** `C:\Users\baran\Pitircik\belgeler\referans\PITIRCIK_IS_DOSYASI.md` (bu dosya `Pitircik.md` ile çeliştiğinde geçerlidir).

---

## 1. Özet ve Mevcut Durum

- **Hedef:** Donanımı tamamlanmış ESP32-S3 N16R8 masa robotunun yazılımını (laptop Python/Flask köprüsü + ESP32 ana yazılımı + çevrimdışı mod + demo dokümanları) uçtan uca bitirmek ve kabul testlerinden (T1–T15) geçirmek.
- **Şu an çalışan kısım (canlı doğrulandı):**
  - Pıtırcık Wi-Fi üzerinden laptop köprüsüne bağlanıyor (`24 ms`, `%0` paket kaybı).
  - Buton 1'e bas-konuş ile ses kaydediliyor → OpenAI ses→yazı + JSON cevap + 24→16 kHz ses sentezi yapılıyor → ESP32 hoparlörden çalıyor, OLED'de Türkçe'den ASCII'ye çevrilmiş 4×21 metin ve duyguya göre RoboEyes yüzü gösteriliyor.
  - Köprü veya internet yoksa flash içindeki 9 hazır cümleyle (`phrases.h`) çevrimdışı çalışıyor.
  - Ses onaylı (7 Aralık, "net ve hoş"): **`sage`**, `tanh` yok, 240 Hz yüksek geçiren + 2,8 kHz netlik + zarf dengeleyici, `/ses 85`.
  - Gecikme işi bitti: cevap cümle cümle çalar. Buton bırakılınca ilk ses OpenAI normalken ~3 sn, yavaşken 5–7 sn (bölüm 7, madde 3).
- **Git:** Yerel dal `gecikme-iyilestirme` (`main` = gecikme işinden önceki taban). Commit'ler yalnızca yerel; uzak depoya hiç gönderilmedi.
- **Köprü testi:** `.venv\Scripts\python.exe kopru\test_kopru.py` (anahtarsız ortamda çevrimdışı) → **320/320 PASS** (8 Aralık). Anahtar varsa canlı testler de koşar (para harcar; yalnız gerekince). Konsol `≤` basamazsa `PYTHONIOENCODING=utf-8`.
- **Köprüyü daima `.venv` Python'uyla aç** (`kopru_baslat.bat`). Sistem Python'unda `openai` paketi yok → `ModuleNotFoundError`, `/ping` `openai=false`.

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
| `kopru\pitircik_kopru.py` | Flask (`/ping`, `/ask`, `/ask_text`, `/audio/<id>?p=n`), parçalı ses, yedek istek, DSP, sayaç, JSONL |
| `kopru\test_kopru.py` | `--offline` → 101/101 PASS (7 Aralık) |
| `kopru\requirements.txt` | Python bağımlılıkları |
| `kopru\kopru_baslat.bat` | `.venv` üzerinden tek tıkla köprü başlatıcı |
| `firmware\pitircik_ana\pitircik_ana.ino` | ESP32-S3 ana yazılımı (Core 1 UI/RoboEyes/eFLL/MPU/Seri, Core 0 Wi-Fi/HTTP/I2S) |
| `firmware\pitircik_ana\phrases.h` | 9 çevrimdışı cümle (`825 KB`, 26,4 sn; 7 Aralık'ta OpenAI `sage` sesiyle, köprüyle aynı ses işlemeden geçirilip `/ses 85` yüksekliğinde üretildi) |
| `firmware\yedek\phrases_edge_2026-12-07.h` | Eski Edge-TTS cümlelerinin yedeği (derlemeye girmez) |
| `araclar\cumleler.txt` | 9 cümle listesi (0–6 `OFFLINE_EKRAN` sırası, 7 açılış, 8 "duyamadım") |
| `araclar\pitircik_cumleler.py` | `--openai` / `--edge` / `--mp3-dir` ile `phrases.h` üretici |
| `araclar\wifi_arayuzu.bat` & `.py` & `.html`, `wifi_windows.py` | Wi-Fi penceresi (24 Aralık). Windows çağrıları `wifi_windows.py`'de (ctypes, ek paket yok), kararlar `wifi_arayuzu.py`'de, ekrandaki metinler `.html`'de. Testi: `test_wifi_arayuzu.py` |
| `araclar\wifi_ayarla.bat` & `wifi_bagla.ps1` | Pencerenin yazılı yedeği. Önce Mobil Etkin Nokta, yoksa laptopun Wi-Fi'si. Şifre `Read-Host -AsSecureString` ile maskeli |
| `araclar\sesleri_dinle.bat` | `nova` / `shimmer` / `sage` örneklerini sırayla çalan betik |
| `araclar\seri_test.ps1` | `COM5` otomatik seri test betiği |
| `belgeler\README_TAKIM.md` | Takım kılavuzu (7 Aralık: Mobil Etkin Nokta, `/tx` `/proto` `/ses 85`, amfi kablosu, parçalı ses) |
| `belgeler\DEMO_SENARYOSU.md` | 5–6 dakikalık sunum senaryosu (7 Aralık'ta güncellendi) |
| `belgeler\referans\*` | `PITIRCIK_IS_DOSYASI.md`, `Pitircik.md`, `pitircik_wokwi_sanal_ikiz.ino` |
| `kayitlar\*` | WAV ses örnekleri, günlük JSONL ve sayaç, derleme/seri test günlükleri |

---

## 5. Çözülen Kritik Sorunlar ve Güncel Ayarlar

### 5.1 Wi-Fi Paket Kaybı (%83 kayıp → 3 ms, %0 kayıp)
- **Sorun:** Telefon hotspot'u (Xiaomi 15T Pro, 2,4 GHz `802.11ac`) ile ESP32-S3 arasında laptop → ESP32 pinglerinde `%50–%100` paket kaybı, `141–950 ms` gecikme, `E wifi:addba response cb: sta bss deleted` ve `HTTP -11 (read Timeout)` yaşandı (45 sn TCP takılması).
- **Çözüm 1 (ağ mimarisi):** Telefon internetini laptopa verip, **Windows Mobil Etkin Nokta** açıldı (`192.168.137.1`). Pıtırcık doğrudan laptopun ağına bağlandı → ping **3 ms, %0 kayıp**, `/ping` **24 ms**. O günkü bütün-cevap `/ask` **4,9–6,7 sn** idi; güncel ilk ses bölüm 7, madde 3.
- **Çözüm 2 (firmware):** `pitircik_ana.ino`'da `WiFi.begin()` **sonrası** `WiFi.setSleep(false)`, `esp_wifi_set_ps(WIFI_PS_NONE)`, varsayılan `802.11b/g` (`gWifiBgOnly = true`), `WIFI_POWER_13dBm`, geç Wi-Fi bağlantısında otomatik `bridgePing()` ve canlı ayar için `/tx <5..19>`, `/proto <bg|bgn>` seri komutları eklendi.
- **Not:** `wifi_bagla.ps1` Mobil Etkin Nokta açıksa onu ve `192.168.137.1` adresini seçer; kapalıysa laptopun bağlı olduğu ağı (telefon hotspot'u yedek yoldur). Şifre maskeli sorulur, Windows'tan okunmaz. Bant `2,4 GHz` (veya çalışan `Auto`) olmalı.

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
- **Gözlenen süreler:**
  - Gecikme işinden önce (bütün cevap): `/ask_text` ortalama **3,39 sn**; `/ask` **4,9–6,7 sn** (`STT 0,8–2,1 | LLM 1,4–2,8 | TTS 1,5–2,2`).
  - 7 Aralık sonrası: ilk ses buton bırakılınca OpenAI normalken **~3 sn**, yavaşken **5–7 sn** (akşam bir kez 14 sn). Ayrıntı bölüm 7, madde 3.
- **Köprü süreci notu:** Antigravity kapatıldığında arka plan görevi durur; devam ederken `kopru\kopru_baslat.bat` ile başlat (veya arka planda `.venv\Scripts\python.exe kopru\pitircik_kopru.py` çalıştır).

---

## 6. Faz ve Kabul Testi Durumu (T1–T15)

| Test | Durum | Not |
|---|---|---|
| Faz 0 & Faz 1 (Köprü) | **TAMAM** | `test_kopru.py --offline`: 101/101 PASS (7 Aralık); kullanıcı `sage` seçti |
| Faz 2 (İskelet & yüzler) | **KISMEN DOĞRULANDI** | Derlendi, yüklendi, seri komutlarla tüm yüzler + bulanık mantık doğrulandı; fiziksel dokunma/sallama/Buton 2 kullanıcının elinde kontrol edilmeli |
| Faz 3 (Wi-Fi + `/sor`) | **TAMAM** | `192.168.137.1` ile canlı `/ping` 24 ms ve `/sor` doğrulandı |
| Faz 4 (Bas-konuş mikrofon) | **ÇALIŞIYOR** | Canlı `/ask` duyuyor. İlk ses hedefi bitti (bölüm 7, madde 3). T8'in 10 soruluk doğruluğu sürüyor |
| Faz 5 (Çevrimdışı `phrases.h`) | **TAMAM** | 7 Aralık: `sage` sesiyle yeniden üretildi, yüklendi; açılış + `/cevrimdisi` ile `/sor` seri testte çaldı |
| Faz 6 (Cila & demo) | **KISMEN** | Belgeler ve gecikme TAMAM (7 Aralık). T1–T7, T11, T13, T14 geçti; kalan: T8, T9, T10, T12, T15 |

**T1–T15 özeti (7 Aralık):**
- Geçenler: T1 (açılış), T2 (dokunma), T3 (sallama), T4 (THINKING'de sallama yok sayıldı), T5 (Buton 2 MOD ekranı), T6 (60 sn'de SLEEPY, dokununca uyanır), T7 (`/sor`), T11 (çevrimdışı), T13 (`PITIRCIK_GUNLUK_SINIR=2` → 429, robot çevrimdışı cümleyi söyledi), T14 (anahtar sızıntısı yok).
- 8 Aralık gece geçenler: T9 (kısa basmada soru gitmedi), T10 (kayıt 6,00 sn'de kendiliğinden kesildi), T12 (Wi-Fi'siz açılış → çevrimdışı, 30 sn'de bir deneme, ağ gelince kendiliğinden bağlandı).
- Kalan: T8 (10 sesli soru; kullanıcı daha sonra yapacak) ve T15 (30 dk). İkisi de internet gerektirir.
- **Mikrofon iyileştirmesi (8 Aralık, kullanıcı istedi):** robotta `gRecRaw` (PSRAM float, 384 KB) ile kırpılmasız kayıt, kayıt sonu otomatik seviye (tepe −3 dBFS, `/mik` = azami kazanç, üstüne en fazla +12 dB), buton bırakınca son 80 ms kesilir, `/mikolc <1-6>` sessiz ölçüm. Köprüde `stt_on_isle` (DC + 80 Hz HPF + kenar sessizliği kırpma 300 ms pay + −3 dBFS) ve `STT_IPUCU` ipucu kelimeleri (`prompt`), ≥3 kelimelik ipucu yankısı boş sayılır. Sentetik bozuk seslerle ölçüm (gpt-transcribe): tam doğru 8/18 → 14/18, benzerlik 0,64 → 0,91, kötüleşen yok. Gerçek sesle T8 henüz yapılmadı.
- **Daha zeki/bilinçli yapay zekâ + hafıza (8 Aralık, kullanıcı istedi):** `ayarlar.sistem_talimati_olustur` yeniden yazıldı: kimlik (ChatGPT değil, Pıtırcık), donanım ve sınırlar (kamera yok, arama yok), tutarlılık ve uydurmama kuralları, yanlış duyulan soruda tekrar sorma, tarih/saat (laptop saati), son hisler (`X-Ruh-Hali: M;E;S;H;I`). Konuşma hafızası: robot her açılışta `X-Oturum` (8 hex) üretir, `/unut` yeniler; köprü oturum başına son `HAFIZA_TUR=10` turu (en fazla 8 oturum) RAM'de tutar ve LLM'e user/assistant mesajları olarak verir; yalnızca gerçek cevaplar yazılır; oturum kimliği loglanmaz. Ölçüm: eski talimat tarihi uydurdu ("7 Aralık Pazartesi"), "ChatGPT teknolojisiyle çalışıyorum" dedi; yeni talimat doğru tarih, doğru kimlik, anlamsız soruda tekrar sorma, hislerden bahsetme; hafıza 5 tur sonra ad/renk hatırladı, robotla uçtan uca "En sevdiğin hayvan kediydi!" doğrulandı. `reasoning_effort` low denendi: cevaplar aynı, +0,7 sn → `none` kaldı. Girdi tokenı ~2 kat (hafıza dolunca ~4 kat). Testler 149/149.
- **Asistan + canlılık paketi (8 Aralık gece, kullanıcı istedi; seçimleri kullanıcı bana bıraktı):**
  - Köprü: `kopru/asistan_araclari.py` (OpenAI tools: hava_durumu Open-Meteo, zamanlayici_kur, pomodoro_baslat, hatirlatici_kur, sayac_iptal, yapilacak_* (`kayitlar/yapilacaklar.json`), hesapla (ast, eval yok), birim_cevir). Cevap JSON'unda `eylemler` (robotta çalışan sayaçlar) ve `kutlama`; `POST /soyle` (metni seslendir), `POST /selam` (saate göre selam, gün dilimi açıkça verilir), `/ping` `zaman`+`utc_fark_sn`; `X-Zamanlayici` başlığı (robottaki sayaçlar) talimata girer; hava yüzü (WMO koduna göre duygu). Testler 229/229.
  - Robot: düşünürken bakınan gözler + bir kez "hmm" (`hmm.h`, `araclar/ek_sesler_uret.py`), konuşurken ağızlı yüz (`/yazi`), sayaçlar/Pomodoro/hatırlatma + chime + `/soyle` anonsu, saat `/ping`'den, açılışta `/selam`. Ek tatlı davranışlar: `cizimler.h` (kalp göz, esneme, uyku Zzz, nefes), `hareket.h` (kendini kalibre eden eğim/yan/ters algılama), `sozler.h` (günün sözü), `tatli_sesler.h` (kıkırdama, esneme). `/hareket`, `/sayac`, `/hmm`, `/yazi` komutları.
  - Doğrulanan: robotta 1 dk çay zamanlayıcısı → 60 sn sonra chime + anons; açılışta "Selam! Gece epey ilerlemiş..."; canlı araç testi (hava Bartın/İstanbul, 348×27, 5 inç, Pomodoro, hatırlatma, yapılacaklar, "ne kadar kaldı" → doğru süre).
  - Bilerek yapılmayan: kalıcı ad/dünkü konuşma hafızası (kullanıcı hafızanın açılışta sıfırlanmasını istedi).
- **Ses:** kullanıcı gece için `/ses 10` yaptı (kartta kayıtlı). Hazır cümleler artık `gSes/85` ile ölçeklenir (85'te değişmez). Sunumdan önce `/ses 85`.
- **Ağ kararsızlığı (8 Aralık):** laptop yurt Wi-Fi'sine 5 GHz bağlıyken etkin nokta 2,4 GHz → tek radyo iki bant arasında gidip geliyor; robot↔köprü arada 3–5 sn gecikme / `connection refused`. Sunum için laptopa kablo ya da telefondan USB ile internet önerildi.
- **Ağ notu (8 Aralık):** laptop yurt Wi-Fi'sine 5 GHz'de bağlıyken Mobil Etkin Nokta "Auto" bantta 5 GHz yayın yaptı → robot göremedi. Çözüm: etkin nokta **Bant = 2,4 GHz** (kart aynı anda 5 GHz istemci + 2,4 GHz yayın yapabiliyor). Etkin noktada **Güç tasarrufu** açıksa robot kopunca etkin nokta kapanır → kapatılması önerildi. Bu ağ ping'i engelliyor; internet testi için `curl https://api.openai.com/v1/models` (401 ve süre) kullan.
- **Pıtırcık 2.0 (8 Aralık, kullanıcı "marka ürünü gibi, canlı olsun; bana sorma, kaptan sensin" dedi):**
  - Grok Build ile tarama (g1 firmware, g2 köprü) → plan. Grok kodladı: G3 beyin 2.0 (jest/devam_dinle alanları, ton ipucu, zar/yazı-tura/TKM araçları), G4 `ifadeler.h`, G5a çekirdek sağlamlık (40 sn emniyet, seri tampon, Wi-Fi yeniden bağlanma, sözünü kesme, ADPCM ek sesler + sesli tepkiler + kendiliğinden cümleler), G6 köprü sağlamlık (araç süre bütçesi, arama sonucu talimat koruması, `IZINLI_AGLAR`, parçalı seste 504/TTL/Edge tamamlama, sessiz kayıtta STT atlanır). **Grok bakiyesi bitti (HTTP 402)**; G5b ve son düzeltmeleri ajan yazdı, göz bebeklerini kaldırma işini bir ajan alt ajanı yaptı.
  - G5b (firmware): oyun eylemi (`EYLEM_OYUN`, `veri[4]`) → UI `OY_OYUN` animasyonu (2,2 sn), konuşma animasyondan sonra başlar (`oyunAnimBekle`), oyunda "hmm" yok; `TALK_DONE` olayı jest + devam taşır → `OY_JEST` (2,2 sn); sohbet modu `CMD_REC_OTO` + `vad.h` (taban 250 ms, açık +14 dB ve ≥ −44 dBFS, başla 150 ms, sus 900 ms, bekle 4,5 sn, en az 350 ms sesli, konuşma başından en fazla 6 sn; beklerken yalnız son 300 ms tutulur), `SFX_DINLE` iki nota, üst üste en fazla 3, Buton 1 devralır, dokunma/Buton 2 iptal; `X-Oto: 1` başlığıyla köprü boş STT'de `{"sessiz": true}` döner → robot "duyamadım" demeden `EVT_SESSIZ` ile IDLE; açılışta `yuzAcilis`; meşgulken kaçan yan yatma/ters dönme sonradan bir kez uygulanır; `/sohbet <ac|kapa>` (Preferences `sohbet`).
  - Talimat: oyun araçları yalnız açıkça istenince (canlı testte model "canım sıkkın" deyince kendiliğinden zar atmıştı).
  - Canlı doğrulandı (8 Aralık): "İki zar at" → animasyon + "5 ve 4" + yıldız göz; TKM → animasyon + yıldız göz; "Bugün ne yapsam bilemedim" → soru + butonsuz dinleme, sessizlikte 4,6 sn sonra sessizce IDLE; köprü `X-Oto` sessiz yanıtı. Flash %82, heap min ~197 KB, yığın min UI 4,7 KB / Ağ 12,7 KB / Hmm 3,3 KB.
  - Yüzlerin görünümü PC emülatöründe (oturuma özel scratchpad'deki `yuz_paftasi.png`) kontrol edildi; gerçek OLED'e henüz gözle bakılmadı. Gerçek sesle sohbet modu (butonsuz cevap) ve T8/T15 kullanıcıyla yapılacak.
- T2 notu: 1 dk içinde 2+ dokunuşta M=65,7 (>65) olur; IDLE yüzü de HAPPY görünür (tasarım). Tek dokunuşta 2 sn sonra normal göze döner — kullanıcı doğruladı. Kullanıcı ilk başta "mutlu yüz geçmiyor" sandı; istenirse dokunma tepkisi IDLE-mutlu yüzden farklı yapılabilir (sormadan değiştirme).

---

## 7. Kalan İşler (Öncelik Sırasıyla)

1. ~~Ses onayı~~ **TAMAM (7 Aralık):** Kullanıcı canlı `/sor` cevabını dinledi: "net ve hoş". `sage` + mevcut DSP + `/ses 85` referans sestir; sormadan değiştirme.
2. ~~`phrases.h`'i `sage` sesiyle yeniden üret~~ **TAMAM (7 Aralık):** `pitircik_cumleler.py` artık `speed=TTS_HIZ` kullanıyor ve köprünün `postprocess_pcm16k` işlemini aynen uyguluyor (tepe ≈ −3,4 dBFS = köprü sesi × `/ses 85`).
3. ~~Gecikmeyi ≤ 4 sn hedefine çek (Faz 6.1)~~ **TAMAM (7 Aralık):**
   - Parçalı ses: `X-Parcali: 1` → LLM bitince JSON (`pcm_bytes: -1`). `GET /audio/<id>?p=n` n. cümle hazır olana kadar bekler; `X-Devam: 1/0`. Firmware cümle cümle çalar.
   - `reasoning_effort` `none`. Cümleler paralel TTS. Kısa ilk parça: `ILK_PARCA_MIN_KR=6`.
   - Yavaş çağrıya kopya istek: `TTS_YEDEK_*`, `STT_YEDEK_SN=3`, `LLM_YEDEK_SN=4`. 22 sn'lik LLM takılması artık çevrimdışı cümleyle bitmiyor.
   - LLM akışı ölçüldü; değmez (ilk token 1,2–1,8 sn). `gpt-5.4-nano` yalnızca ~0,3 sn hızlı, cevaplar kötü → `gpt-6-luna` kalır.
   - Sonuç: buton bırakılınca ilk ses OpenAI normalken ~3 sn, yavaşken 5–7 sn (7 Aralık akşamı çok yavaştı, bir kez 14 sn).
4. ~~Belgeleri güncelle (`README_TAKIM.md` & `DEMO_SENARYOSU.md`)~~ **TAMAM (7 Aralık):** Mobil Etkin Nokta `192.168.137.1`, `wifi_ayarla.bat`, `sesleri_dinle.bat`, `/tx`, `/proto`, `/ses 85`, amfi kablosu arızası, parçalı ses.
5. **Kabul testleri (T1–T15) + 30 dk dayanıklılık — sürüyor:**
   - 7 Aralık geçenler: T1–T7, T11, T13, T14 (ayrıntı yukarıdaki T1–T15 özeti).
   - 8 Aralık: T9, T10, T12 de geçti. Kalan: T8 (≥ 8/10 doğru `duyulan`; mikrofon iyileştirmesinden sonra gerçek sesle) ve T15 (2 dk'da bir soru + `/durum` heap/PSRAM).
   - **7 Aralık akşamı internet bulgusu:** son saatteki yavaşlık (LLM 14 sn, STT 4–6 sn, TTS zaman aşımı) OpenAI'den değil, laptopun internetinden (telefonun mobil verisi) çıktı: laptop↔telefon %0 kayıp / 8 ms, ama 1.1.1.1 ve api.openai.com'a %26–60 kayıp, 0,2–3,3 sn ping. Teşhis: `ping -n 20 1.1.1.1`. Öneri: laptop interneti eduroam/okul Wi-Fi'sinden alıp Mobil Etkin Nokta ile robota paylaşabilir (robot eduroam'a bağlanamaz ama laptopun etkin noktasına bağlanır) — sunumdan önce dene.
   - **Doğrulanacak:** T5 sonrası COM5 kayboldu ama robot çalışmaya devam etti → kart USB'si sallarken gevşemiş olabilir; kart amfi tarafından beslenmeye devam ediyor olabilir. Kabloyu kontrol ettir; gerekirse besleme yolunu incele (kablo değişikliği için kullanıcı onayı şart).
   - Seri test yardımcıları (oturuma özel scratchpad'de, kalıcı değil): `seri_oturum.ps1` kart tak-çıkarda yeniden bağlanan kayıtçı; `seri_komut.txt`'e yazılan satırları karta gönderir.
6. **Faz 7 (Telegram kumandası — isteğe bağlı):** Yalnızca tüm fazlar biterse ve kullanıcı isterse sorup başla.
