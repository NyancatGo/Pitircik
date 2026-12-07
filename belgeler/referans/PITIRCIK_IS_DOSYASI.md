# Pıtırcık — Antigravity İş Dosyası (yazılımı baştan sona bitir)

**Tarih:** 7 Aralık 2026 · **Hedef:** Katman 1 → 12 Aralık, Katman 2 + demo hazırlığı → 20 Aralık · Sunum: 17 ya da 24 Aralık civarı (kesin tarih hocadan teyit edilecek).

Bu dosya, `Pitircik.md` (proje planı) ve `pitircik_wokwi_sanal_ikiz.ino` (Wokwi'de çalışan sanal ikiz kodu) ile birlikte verilir. **Bu dosya ile plan çeliştiğinde bu dosya geçerlidir** (bkz. Bölüm 3).

---

## 0. Kimsin, ne yapacaksın

Sen kullanıcının (Baran) Windows laptopunda çalışan kodlama ajanısın. Görevin, donanımı **bitmiş ve test edilmiş** Pıtırcık masa robotunun yazılımını uçtan uca yazmak, karta yüklemek ve test etmek:

1. **Köprü (laptop, Python/Flask):** ESP32'den gelen sesi/yazıyı OpenAI'ye gönderir, cevabı (yazı + duygu + ekran metni + 16 kHz ses) ESP32'ye geri verir.
2. **Pıtırcık ana yazılımı (ESP32-S3):** gözler, dokunma, sallama, butonlar, bulanık mantık ruh hâli, Wi-Fi, bas-konuş ile soru sorma, cevabı ekranda gösterme ve hoparlörden söyleme, internet yoksa çevrimdışı mod.
3. **Araçlar ve demo kiti:** çevrimdışı cümle üretici, köprüyü tek tıkla başlatan dosya, takım için kısa kullanım kılavuzu, demo senaryosu.

İşi **fazlar hâlinde** yap (Bölüm 6). Her fazın sonunda kabul testlerini çalıştır, kısa rapor ver (Bölüm 9) ve kullanıcı "devam" demeden sonraki faza geçme.

---

## 1. Kullanıcıyla çalışma kuralları (çok önemli)

- Kullanıcı elektronikte yeni. **Türkçe, kısa ve sade** konuş. Teknik terimleri tek cümleyle açıkla.
- Kullanıcıdan fiziksel bir şey isteyeceksen (kablo takmak, buton basmak, ölçüm yapmak) **tek mesajda tek adım** iste. "Şunu, sonra şunu, sonra şunu" deme.
- Pin anlatırken kartın üstünde **yazan etiketi** kullan ("ESP32'nin üst sırasında 47 yazan pin"). Breadboard satır/sütun koordinatı verme; kullanıcı karışıyor.
- **Kabloları kendi kararınla değiştirtme.** Donanım hatası sandığın bir şey olursa önce yazılımla teşhis et (seri çıktı, test kodu); gerçekten kablo değişikliği gerekiyorsa durup kullanıcıya nedenini söyle ve onay al.
- Kullanıcı bir hata mesajı yapıştırırsa önce sorunu düzelt, sonra kısa açıkla.
- Her fazın sonunda kullanıcıya "şimdi şunu dene" diye **tek bir deneme** ver (ör. "Buton 1'e basılı tut ve 'merhaba' de").

---

## 2. Güvenlik ve gizlilik kuralları (pazarlık yok)

1. **API anahtarları yalnızca ortam değişkeninden okunur:** `OPENAI_API_KEY` (Windows kullanıcı ortam değişkeni olarak kullanıcı tarafından girildi). Kodda, dosyada, `.env`'de, logda, seri portta, ekranda **asla** yazılmaz. Varlığını kontrol ederken yalnızca "var / yok" yaz; uzunluğunu ya da ilk karakterlerini bile yazma.
2. Kullanıcıdan anahtarı sohbete yapıştırmasını **isteme.** Yapıştırırsa kullanma, "Bunu sohbete yazma, ortam değişkenine gir" de ve OpenAI panelinden anahtarı yenilemesini öner.
3. Ortam değişkeni yoksa köprü çökmez: OpenAI'siz çalışır ve `/ask` istekleri `503` döner (ESP32 çevrimdışı moda geçer). Konsola "OPENAI_API_KEY bulunamadı" yaz.
4. **Wi-Fi şifresi kaynak koda yazılmaz.** ESP32'ye seri porttan girilir ve `Preferences` ile kartta saklanır (Bölüm 5.3). Seri porta geri yazdırılmaz.
5. Kullanıcının e-posta adresi, telefon numaraları ya da kişisel verileri hiçbir dosyaya, loga, commit'e girmez.
6. Hiçbir şeyi herkese açık bir yere (GitHub, pastebin vb.) yükleme. Git kullanırsan yalnızca yerel; `.gitignore`'a `*.log`, `kayitlar/`, `__pycache__/`, `.venv/` ekle.
7. **Bütçe koruması:** OpenAI hesabında yaklaşık 4 dolar kredi var. Bölüm 4.6'daki sınırları uygula; harcamayı artıracak değişiklik (daha büyük model, uzun cevap) yapmadan önce kullanıcıya sor.

---

## 3. Planla farklar — GÜNCEL durum (bu bölüm `Pitircik.md`'nin önüne geçer)

| Konu | Planda | **Gerçekte / yeni karar** |
|---|---|---|
| Yapay zekâ | Gemini (ses → cevap tek çağrı) + ElevenLabs | **OpenAI zinciri:** ses → yazı (transcribe) → küçük hızlı model (JSON cevap) → OpenAI TTS (PCM). Yedek ses: Edge-TTS. Gemini ve ElevenLabs kısımlarını **uygulama**. |
| Amfi SD pini | GPIO 17 → 4,7 kΩ → SD, 10 kΩ → GND, kodla aç/kapa | **SD pini doğrudan amfinin VIN'ine bağlı; amfi hep açık.** GPIO 17 hiçbir yere bağlı değil. Kodda `PIN_AMP_SD` ve `digitalWrite(PIN_AMP_SD, …)` satırlarını **kaldır**. Sessizken amfiye sıfır örnek gönder (ya da yazmayı durdur). |
| Amfi beslemesi | 470 µF + 100 nF | 470 µF breadboard köşesinde takılı, 100 nF yok. Yazılımı etkilemez. |
| 3V3 rayı | Alt BB'nin alt rayı | O ray kartın içinde kısa devreliydi, bantlandı, kullanılmıyor; başka raylar kullanılıyor. Yazılımı etkilemez. |
| ESP32 core | 3.3.0+ | Laptopta **esp32 core 4.0.0** kurulu ve test sketch'leri (I2S dahil) bununla çalıştı. **4.0.0 ile devam et.** API farkı çıkarsa kodu kurulu sürüme uyarla; yalnızca çözülemezse 3.3.x'e düşmeyi kullanıcıya öner. |
| Telefon kumandası (Telegram) | Planlanan | **Kapsam dışı.** Bütün fazlar bitmeden başlanmaz (Faz 7, isteğe bağlı). |

### 3.1 Doğrulanmış donanım (hepsi tek tek test edildi)

| İşlev | GPIO / adres | Test sonucu |
|---|---|---|
| OLED SSD1306 128×64 (I2C) | SDA **41**, SCL **42**, adres **0x3C** | "Pitircik hazir" yazısı ekranda göründü; RoboEyes çalışıyor. |
| GY-521 / MPU-6050 (aynı I2C hattı) | adres **0x68** (AD0 → GND) | Bulundu; sallayınca gözler tepki verdi. Kütüphanesiz ham `Wire` ile oku. |
| TTP223B dokunma | **47**, `INPUT`, HIGH = dokunuldu | Çalışıyor. Pull-up ekleme. |
| Buton 1 (bas-konuş) | **40**, `INPUT_PULLUP`, LOW = basılı | Çalışıyor. |
| Buton 2 (mod) | **39**, `INPUT_PULLUP`, LOW = basılı | Çalışıyor. |
| INMP441 mikrofon | WS **4**, SCK **5**, SD **6**, L/R → GND (sol kanal) | `mic_test` ile sessizken küçük, konuşunca büyük RMS ölçüldü. |
| MAX98357A amfi + 8 Ω 3 W hoparlör | DIN **7**, BCLK **15**, LRC **16** | `ses_test` ile 1 kHz bip duyuldu. Hoparlör çıplak olduğu için hafif titreme normal. |
| PSRAM / Flash | 8 MB OPI / 16 MB | `psram_test`: 8.388.608 bayt PSRAM. |
| Güç | Kablo 1: ESP32'nin native USB'si (COM5). Kablo 2: ayrı Type-C soketten amfiye 5 V (USB-A → C kablo şart) | — |

**Referans çalışan sketch'ler** laptopta: `C:\Users\baran\.gemini\antigravity\scratch\` altında `psram_test`, `oled_test`, `mpu_test`, `mic_test`, `ses_test`, `pitircik_gozler`. I2S ayarlarında **bunlardaki çalışan ayarları** esas al (özellikle `ses_test`'in son hâli ve `mic_test`).

**FQBN (değiştirme):**
`esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc` · Port: **COM5**.

**Kurulu kütüphaneler:** FluxGarage RoboEyes 1.1.1, Adafruit SSD1306 2.5.18 (+GFX, BusIO), ArduinoJson 7.4.3, eFLL 1.5.1. `Adafruit_MPU6050` **kullanılmaz** (klon sensörde WHO_AM_I yüzünden başarısız olur).

---

## 4. Köprü (laptop) — ayrıntılı tanım

### 4.1 Klasör ve ortam

Proje kökü: `C:\Users\baran\Pitircik\` (yoksa oluştur).

```
Pitircik\
  kopru\
    pitircik_kopru.py      ← Flask sunucusu
    ayarlar.py             ← model adları, ses, sınırlar (anahtar YOK)
    test_kopru.py          ← uçtan uca test (yazı ve ses)
    requirements.txt
    kopru_baslat.bat       ← çift tıkla başlat (venv + IP gösterimi)
  firmware\
    pitircik_ana\
      pitircik_ana.ino
      phrases.h            ← çevrimdışı cümleler (Faz 5'te üretilir)
  araclar\
    pitircik_cumleler.py   ← phrases.h üretici (plandaki Ek C'nin uyarlaması)
    cumleler.txt
  belgeler\
    README_TAKIM.md
    DEMO_SENARYOSU.md
  kayitlar\                ← soru-cevap günlükleri (ses dosyası değil)
```

- Python **3.11 veya 3.12**, proje içinde `.venv`. Paketler: `flask`, `openai` (güncel), `numpy`, `scipy`, `edge-tts`. `ffmpeg` yalnızca Edge-TTS yedeği ve cümle üretici için gerekir (`winget install Gyan.FFmpeg`); yoksa köprü yine çalışır, sadece Edge-TTS yedeği devre dışı kalır.
- `.env` / `python-dotenv` **kullanma**; anahtar Windows ortam değişkeninden gelir.

### 4.2 Uç noktalar (ESP32 ile sözleşme — değiştirme)

| Uç | Ne yapar |
|---|---|
| `GET /ping` | `{"ok":true,"openai":true/false,"surum":"…"}` · 2 sn'de dönmeli. |
| `POST /ask` | Gövde: ham PCM **s16le, 16 kHz, mono**. `Content-Type: application/octet-stream`, `Content-Length` zorunlu, en fazla **192.000 bayt** (6 sn). Başlıklar: `X-Ruh-Hali: M=72;E=30` (ASCII), isteğe bağlı `X-Sicaklik: 31`. |
| `POST /ask_text` | Gövde JSON: `{"soru":"…"}` + aynı başlıklar. Mikrofonsuz test ve seri porttan yazılı soru için. |
| `GET /audio/<id>` | Cevabın ham PCM'i (**16 kHz s16le mono**), `Content-Length` dolu. **Bir kez indirilince silinir**; bellekte en fazla 10 kayıt. |

`/ask` ve `/ask_text` cevabı (her zaman bu alanlar):

```json
{"id":"a1b2","duyulan":"bugün hava nasıl","cevap":"Bugün güneşli görünüyor, dışarı çıkmak için harika bir gün!","duygu":"mutlu","ekran":"Bugun gunesli\ngorunuyor, disari\ncikmak icin harika!","pcm_bytes":123456}
```

- `duygu` yalnızca: `mutlu`, `uzgun`, `saskin`, `notr`.
- `ekran`: **yalnızca ASCII**, en fazla **4 satır × 21 karakter**, satırlar `\n` ile. Köprü, modelin verdiği metni **kendisi de temizler**: ğ→g, ş→s, ı→i, İ→I, ö→o, ü→u, ç→c (büyük harfler de), ASCII dışı karakterleri at, kelime bölmeden 21 karakterde kaydır, 4 satırı aşarsa son satırı `..` ile bitir.
- Hata kodları: OpenAI anahtarı yok / OpenAI hatası → `503`; günlük sınır aşıldı → `429`; gövde boş ya da çok büyük → `400` / `413`. ESP32 bunların hepsinde çevrimdışı moda geçer.
- Flask: `MAX_CONTENT_LENGTH = 256 * 1024`, `host="0.0.0.0"`, `port=5000`, `debug=False` (debug açılırsa `use_reloader=False`).

### 4.3 OpenAI zinciri

Model adlarını `ayarlar.py`'de tut. **İlk çalıştırmada** aşağıdaki adların hesapta kullanılabilir olduğunu doğrula (developers.openai.com/api/docs/models); ad bulunamazsa (`model_not_found`) sıradaki yedeğe otomatik geç ve konsola hangisinin kullanıldığını yaz.

| Aşama | Ana | Yedekler | Not |
|---|---|---|---|
| Ses → yazı | `gpt-transcribe` | `gpt-4o-mini-transcribe` | `language="tr"`. PCM'i bellekte WAV başlığıyla sar (16 kHz mono 16-bit). |
| Cevap (JSON) | `gpt-6-luna` | `gpt-5.4-nano`, `gpt-5-mini` | Structured output / JSON şeması ile `cevap`, `duygu`, `ekran`. Çıkış token sınırı ~200. Model akıl yürütme seviyesi destekliyorsa en düşüğü seç (hız). `temperature` desteklenmiyorsa gönderme. |
| Yazı → ses | `gpt-4o-mini-tts`, `response_format="pcm"` (24 kHz s16le mono) | Edge-TTS `tr-TR-EmelNeural` → ffmpeg → 16 kHz | `gpt-4o-mini-tts` OpenAI'de "deprecated", **6 Ocak 2027'de kapanacak**; demo bundan önce olduğu için kullanılır. Ses: `coral` (alternatifleri dene: `nova`, `shimmer`, `sage`; kullanıcıya 3 örnek dinletip seçtir). `instructions` ile: "Neşeli, sıcak, genç bir robot sesi; Türkçe, net ve biraz hızlı konuş." |

**24 kHz → 16 kHz dönüşümü zorunlu** (amfi zinciri 16 kHz). `scipy.signal.resample_poly(x, 2, 3)` kullan, sonra int16'ya kırp. Ses başındaki/sonundaki sessizliği kırp (eşik ~−45 dBFS, en fazla 150 ms bırak). Tepe seviyesini **−3 dBFS**'e normalize et (ESP32 ses seviyesini kendisi ayarlar).

**Sessiz/boş kayıt:** Transcribe boş ya da 2 karakterden kısa dönerse LLM'e gitme; doğrudan `cevap="Seni tam duyamadım, bir daha söyler misin?"`, `duygu="saskin"`, `ekran="Seni duyamadim,\nbir daha soyler\nmisin?"` üret ve TTS'e ver.

### 4.4 Sistem talimatı (LLM)

```
Sen Pıtırcık'sın: öğrencinin masasında duran, OLED gözlü, sevimli ve esprili bir yapay zekâ masa arkadaşısın.
Bartın Üniversitesi BTS421 dersinde öğrenciler tarafından yapıldın.
Kurallar:
- Türkçe cevap ver. En fazla 2 kısa cümle (yaklaşık 25 kelime). Sesli okunacak; liste, emoji, kod, markdown kullanma.
- Sıcak, cesaretlendirici ve kısa ol. Bilmediğin şeyi uydurma; emin değilsen kısaca söyle.
- "duygu": cevabın tonuna göre mutlu, uzgun, saskin ya da notr.
- "ekran": cevabın özeti; Türkçe harfleri ASCII'ye çevir (ğ→g, ş→s, ı→i, İ→I, ö→o, ü→u, ç→c); en fazla 4 satır, satır başına en fazla 21 karakter, satırları \n ile ayır.
Bağlam: Pıtırcık'ın şu anki ruh hâli mutluluk={M}/100, enerji={E}/100. Mutluluk düşükse biraz kırgın, enerji düşükse uykulu bir tonla konuş ama yine de yardımcı ol.
{varsa} İç sıcaklık sensörü yaklaşık {T} °C gösteriyor; bu çipin kendi sıcaklığıdır, oda sıcaklığı değildir. Yalnızca soru sıcaklık, hava ya da "nasılsın" ile ilgiliyse esprili bir şekilde kısaca değin.
```

### 4.5 Günlük ve ölçüm

- Her istekte konsola tek satır: `[13:42:07] STT 0.6 sn | LLM 0.9 sn | TTS 1.1 sn | toplam 2.7 sn | "bugün hava nasıl" → mutlu`.
- `kayitlar\sorular_YYYY-MM-DD.jsonl` dosyasına zaman, duyulan, cevap, duygu, süreler ve kullanılan modeller yazılır. **Ses dosyası saklanmaz.** Anahtar asla yazılmaz.
- Açılışta konsola büyük harflerle laptopun yerel IP'si yazılır: `KOPRU HAZIR → http://192.168.x.x:5000` (birden çok ağ arayüzü varsa hepsini listele, Wi-Fi olanı işaretle).

### 4.6 Bütçe ve hız sınırları

- `GUNLUK_SINIR = 300` istek (dosyada sayılır, gece yarısı sıfırlanır). Aşılınca `429`.
- Kayıt en fazla 6 sn; cevap ~25 kelime; LLM çıkış sınırı ~200 token. Bunlar bir soruyu kuruşların altında tutar.
- Hedef gecikme: buton bırakılınca **4 sn içinde** ses başlasın. `test_kopru.py` 5 denemenin ortalamasını raporlar.

### 4.7 `kopru_baslat.bat`

`.venv`'i etkinleştirir, `OPENAI_API_KEY` var mı diye bakar (yalnızca "var/yok"), köprüyü başlatır, pencere açık kalır. İlk çalıştırmada Windows Güvenlik Duvarı "özel ağ" izni isterse kullanıcıya **"İzin ver"** demesini söyle.

---

## 5. Pıtırcık ana yazılımı (ESP32) — ayrıntılı tanım

### 5.1 Temel: Wokwi sanal ikizini gerçek karta taşı

`pitircik_wokwi_sanal_ikiz.ino` Wokwi'de çalışan, sunumda gösterilmiş kod. Mimari, durum makinesi, eFLL bulanık mantığı (3 girdi, 2 çıktı, 12 kural), RoboEyes yüz eşlemesi, ham MPU okuma, `turkishToAscii`, konuşma ekranı (4×21), MOD bilgi ekranı ve seri komutları **hazır**; bunları koru ve gerçek donanıma uyarla:

**Kaldır:** DeepSeek çağrıları, `WiFiClientSecure`, anahtar isteme akışı (`/anahtar`, `sk-` yakalama, `KEY_PROMPT_MS`), `Wokwi-GUEST`, `PIN_AMP_SD` ve ona yazan her satır, "Wokwi I2S yer tutucusu" notları.

**Ekle:** gerçek I2S mikrofon kaydı, I2S amfi çalma, köprü HTTP istemcisi (düz HTTP, TLS yok), `Preferences`, çevrimdışı ses cümleleri, ses efektleri, açılış öz-testi.

**Koru:** `uiTask` Core 1 (ekran, sensörler, durum makinesi; `Wire`'a yalnızca o dokunur), ağ/ses işleri Core 0. Görevler kuyruk + mutex ile haberleşir. Paylaşılan metinler `strncpy` + son bayta `'\0'`.

### 5.2 Durum makinesi (plan 9.2 + gerçek davranış)

```
IDLE (göz kırpma, ruh hâline göre yüz)
 ├─ Buton 1 basılı tutuldu → LISTENING (kayıt başlar)
 ├─ Dokunma → HAPPY (2 sn) + kısa "bi-bip" sesi
 ├─ Sallanma → DIZZY (2,5 sn) + kısa "vuuu" sesi   ← yalnızca IDLE / HAPPY / SLEEPY'den
 ├─ Buton 2 kısa → MOD ekranı (4 sn): M, E, S, H, I ve ateşlenen kurallar
 └─ 60 sn ilgisizlik → SLEEPY (herhangi bir etkileşim uyandırır)
LISTENING → (bırakıldı ya da 6 sn doldu) THINKING → (JSON geldi) TALKING → duyguya göre HAPPY / SAD / SURPRISED (3 sn) → IDLE
LISTENING, THINKING, TALKING sırasında sallama ve dokunma yok sayılır.
THINKING için emniyet sınırı: 25 sn; aşılırsa çevrimdışı cümle ve IDLE.
```

- Kayıt **0,5 sn'den kısaysa** soru gönderme; kısa bir "bip" ve IDLE (yanlışlıkla basma).
- TALKING sırasında ekranda **konuşma metni** (`ekran` alanı) gösterilir, gözler değil (RoboEyes `update()` ekranı kendisi temizler; ikisini aynı anda çizme). Ses bitince duygu yüzüne geç.
- Uyku süresi seri komutla ayarlanabilir (`/uyku 20` demo için).

### 5.3 Wi-Fi, köprü adresi ve `Preferences`

Namespace `pitircik`. Anahtarlar: `ssid`, `pass`, `kopru_ip`, `kopru_port` (varsayılan 5000), `ses` (0–100, varsayılan 50), `uyku_sn` (varsayılan 60).

Seri komutlar (115200):

| Komut | İş |
|---|---|
| `/ssid <ad>` | Satırın geri kalanı SSID (boşluk içerebilir). |
| `/sifre <şifre>` | Satırın geri kalanı şifre. **Geri yazdırma**; sadece "Sifre kaydedildi" de. |
| `/kopru <ip>` | Köprü IP'si (köprü açılırken ekrana yazar). |
| `/baglan` | Wi-Fi'ye yeniden bağlan + `/ping`. |
| `/sor <metin>` | Yazılı soru → `/ask_text` (mikrofonsuz test; Katman 1). |
| `/ses <0-100>` | Ses seviyesi. |
| `/cevrimdisi`, `/cevrimici` | Çevrimdışı modu zorla / kapat (demo için). |
| `/durum`, `/bulanik S H I`, `/sicaklik <C ya da sensor>`, `/yuz <ad>`, `/uyku <sn>`, `/yardim` | Wokwi kodundaki gibi; `/durum` ayrıca Wi-Fi, IP, köprü durumu, PSRAM boş alanı ve görev yığını tepe değerlerini yazar. |

Wi-Fi 10 sn'de bağlanamazsa çevrimdışı modda açılır ve 30 sn'de bir arka planda yeniden dener. Üniversite ağı (eduroam) kullanılmaz; demo telefon hotspot'unda (2,4 GHz) yapılır.

### 5.4 Ses kaydı (mikrofon)

- İki ayrı `I2SClass`: `micI2S` (yalnızca alıcı) ve `ampI2S` (yalnızca verici); kullanılmayan veri pini `-1`. **Önce mikrofon, sonra amfi** başlatılır. Ayarlar plan Bölüm 3'teki gibi; `mic_test`/`ses_test`'te çalışan hâlinden sapma.
- Kayıt tamponu **açılışta bir kez** `ps_malloc(192000)` ile PSRAM'den alınır. `NULL` dönerse ekrana ve seri porta "PSRAM yok: Araclar > PSRAM = OPI PSRAM olmali" yaz ve dur.
- 32-bit örnek → 16-bit: üstteki anlamlı bitleri al (`>> 14` ya da `>> 16`; `mic_test`'teki RMS değerlerine göre konuşma tepesi ~−6 dBFS olacak şekilde ayarla), **DC'yi çıkar** (basit yüksek geçiren filtre), int16'ya kırp. İlk ~100 ms'yi at (mikrofon oturma gürültüsü).
- Kayıt bitince seri porta süre ve tepe/RMS yaz (ayar yapabilmek için).

### 5.5 Köprüye istek

- `GET /ping` açılışta ve her `/baglan`'da; 2 sn zaman aşımı.
- `POST /ask`: `setConnectTimeout(5000)`, `setTimeout(25000)`, başlıklar `X-Ruh-Hali` ve (MPU sıcaklığı varsa) `X-Sicaklik`. JSON'u ArduinoJson ile oku; `ekran`'ı paylaşılan tampona yaz; `duygu`'yu duruma çevir.
- `pcm_bytes` > 512 KB ise sesi indirme, çevrimdışı cümle çal.
- `GET /audio/<id>` → PSRAM'deki çalma tamponuna (açılışta `ps_malloc(512*1024)`), sonra çal. İndirirken akış (stream) kullan; tamamını `String`'e alma.
- Herhangi bir hata (Wi-Fi yok, ping yok, HTTP ≠ 200, JSON bozuk, zaman aşımı) → **çevrimdışı mod**: sıradaki hazır cümleyi ekranda göster + sesini çal. Seri porta nedeni yaz.

### 5.6 Ses çalma ve efektler

- Çalmadan önce ses seviyesi uygulanır: `örnek * ses / 100` (varsayılan 50). Kırpma kontrolü yap.
- Amfi hep açık olduğu için **çalma bitince ~50 ms sıfır örnek gönder** (tıkırtı olmasın) ve boştayken amfiye veri yazma.
- Efektler kodda üretilir (dosya gerekmez), kısa ve kısık: dokunma "bi-bip" (iki nota, ~80 ms), sallanma "vuuu" (inen ton, ~400 ms), kayıt başlangıcı tek "tık", hata "bıp-bıp" (alçak).
- Çalma sırasında `uiTask` takılmamalı: çalma Core 0'da, UI 40–50 ms'de bir güncellenmeye devam eder.

### 5.7 Çevrimdışı mod

- Wokwi kodundaki `OFFLINE_EKRAN` metinleri korunur; her birinin sesi `phrases.h`'de PROGMEM'de (Faz 5). Ekrandaki metin ile ses aynı sırada eşleşir.
- Ek cümleler: açılış "Merhaba, ben Pıtırcık!" ve "Seni duyamadım, bir daha söyler misin?".
- PROGMEM cümleleri −6 dB üretildiği için ses seviyesi çarpanından **geçmez** (plan 9.6).

### 5.8 Bulanık mantık

Wokwi kodundaki eFLL kurulumu (S: son 60 sn'deki dokunuş sayısı 0–10, H: sallanma şiddeti 0–2 g, I: ilgisizlik 0–120 sn; çıktılar M ve E, 0–100, trapez/üçgen; 12 kural) **aynen** kalır. Saniyede bir hesaplanır; `Fuzzy*` nesneleri yalnızca `setup()`'ta oluşturulur. `isFiredRule()` ile ateşlenen kurallar MOD ekranında ve `/durum`'da gösterilir. M ve E, IDLE yüzünü ve köprüye giden `X-Ruh-Hali` başlığını belirler.

### 5.9 Açılış öz-testi

Açılışta 2 sn'lik ekran: `OLED ok · MPU ok · PSRAM 8MB · WiFi ok/yok · Kopru ok/yok`. Aynısı seri porta. Bir parça yoksa robot yine çalışır (ör. MPU yoksa sallama kapalı), sadece uyarı verir. Sonra açılış cümlesi çalar ve IDLE.

### 5.10 Sağlamlık kuralları

- `while (!Serial)` döngüleri her zaman zaman aşımlı (en fazla 2 sn).
- `uiTask` içinde 50 ms'den uzun bekleme yok. Yığınlar: UI 8 KB, ağ/ses 16 KB ile başla, `uxTaskGetStackHighWaterMark()` ile ölç, `/durum`'da göster.
- Butonlarda 30–40 ms debounce. Dokunma sayımı `unsigned long petTimes[10]` ile son 60 sn.
- `Wire.setClock(400000)`; ekran bozulursa 200000.
- `loop()` boş kalır (`vTaskDelay`), her şey görevlerde.

---

## 6. Faz planı (sırayla; her faz sonunda rapor + kullanıcı onayı)

### Faz 0 — Ortam kontrolü (≈15 dk)
1. `arduino-cli version`, kurulu esp32 core sürümü, 4 kütüphanenin sürümleri.
2. Python sürümü; `Pitircik\` klasörünü ve `.venv`'i oluştur; paketleri kur.
3. `OPENAI_API_KEY` **var mı** (yalnızca var/yok). Yoksa kullanıcıya Windows'ta "Hesabınız için ortam değişkenlerini düzenleyin" ile eklemesini ve Antigravity'yi yeniden başlatmasını söyle.
4. `ffmpeg -version` (yoksa kurulum komutunu öner; zorunlu değil).
5. Laptopun yerel IP'si ve bağlı Wi-Fi'nin 2,4 GHz olup olmadığı (bilinmiyorsa sorun değil).

**Bitti sayılır:** Hepsi raporlandı, eksikler listelendi.

### Faz 1 — Köprü (≈1–2 saat)
1. `ayarlar.py`, `pitircik_kopru.py`, `test_kopru.py`, `requirements.txt`, `kopru_baslat.bat` (Bölüm 4).
2. Model adlarını doğrula, yedeğe geçiş mantığını test et.
3. `test_kopru.py`:
   - `/ping`
   - `/ask_text` ile 3 soru ("Merhaba, kimsin?", "Bana ders çalışma tavsiyesi ver", "PWM nedir?") → JSON alanları tam mı, `ekran` 4×21 ve ASCII mi, `/audio/<id>` 16 kHz mi (bayt sayısı ÷ 32000 = süre).
   - `/ask` için: OpenAI TTS ile "Bugün hava nasıl?" cümlesini üret, 16 kHz PCM'e çevir ve onu `/ask`'e gönder (laptop mikrofonu gerekmesin).
   - İndirilen PCM'leri `kayitlar\test_*.wav` olarak kaydet; kullanıcıya birini dinlet.
4. Ses seçimi: 3 farklı sesle aynı cümleyi üret, kullanıcıya dinletip seçtir; `ayarlar.py`'ye yaz.

**Bitti sayılır:** Bütün testler geçti, ortalama gecikme raporlandı, kullanıcı sesi seçti.

### Faz 2 — Ana yazılım iskeleti gerçek kartta (ağsız) (≈1–2 saat)
1. Wokwi kodunu `firmware\pitircik_ana\` altına taşı; Bölüm 5.1'deki kaldır/ekle listesini uygula; şimdilik ağ ve mikrofon kapalı, çevrimdışı metinler ekranda.
2. Amfi: efekt sesleri ve açılışta kısa bir melodi.
3. Derle, COM5'e yükle (ilk yüklemede gerekirse BOOT+RST'yi kullanıcıya tek adımla tarif et).

**Kabul testleri (kullanıcıyla tek tek):** açılış öz-testi ekranda · gözler kırpıyor · dokununca HAPPY + bi-bip · sallayınca DIZZY + vuuu · Buton 2 → MOD ekranı ve kurallar · 60 sn sonra SLEEPY (testte `/uyku 15`) · `/bulanik 8 0 5` → mutlu yüz.

### Faz 3 — Wi-Fi + yazılı soru = **Katman 1 bitti** (≈1–2 saat)
1. `Preferences` + seri komutlar (Bölüm 5.3). Kullanıcıya Wi-Fi adını ve şifresini **seri monitöre kendisinin** yazmasını söyle (`/ssid …`, `/sifre …`); sen bu değerleri görmeye çalışma ve hiçbir yere kopyalama. Köprü IP'sini `/kopru` ile gir.
2. Güvenlik duvarı: kullanıcının telefonundan `http://<laptop-ip>:5000/ping` açılıyor mu, kontrol ettir.
3. `/sor <metin>` → `/ask_text` → THINKING yüzü → TALKING (ekranda metin + hoparlörde ses) → duygu yüzü → IDLE.
4. Köprüyü kapatıp `/sor` dene → çevrimdışı metin (ses Faz 5'te gelecek).

**Bitti sayılır:** 5 yazılı soru art arda sorunsuz; köprü kapalıyken çökme yok. **Kullanıcıya kısa bir video çekmesini öner (Katman 1 teslimi).**

### Faz 4 — Bas-konuş (mikrofon) (≈2 saat)
1. Kayıt (Bölüm 5.4), `/ask` gönderimi, ses indirme ve çalma.
2. Mikrofon kazancını ayarla: kullanıcı "Merhaba Pıtırcık, bugün nasılsın?" desin; seri porttaki tepe/RMS ve köprünün `duyulan` metnine bakarak kazancı düzelt.
3. Kısa basma (<0,5 sn) yok sayılıyor mu, 6 sn sınırı çalışıyor mu.

**Kabul testleri:** 10 sesli sorudan en az 8'inde `duyulan` doğru, ses 4 sn içinde başlıyor, kayıt sırasında ve sonrasında yankı/çığlık yok.

### Faz 5 — Çevrimdışı cümleler (≈45 dk)
1. Plandaki Ek C betiğini `araclar\pitircik_cumleler.py` olarak uyarla. İki mod: `--openai` (köprüyle **aynı ses**, varsayılan; 24→16 kHz, −6 dB) ve `--edge` (yedek). `cumleler.txt`: Wokwi'deki 7 `OFFLINE_EKRAN` cümlesinin Türkçe karakterli hâli + açılış + "seni duyamadım" (toplam 9).
2. `phrases.h` üret, firmware'e ekle; toplam ≤ 1,2 MB olmalı (derleme çıktısındaki flash kullanımını raporla).
3. Wi-Fi kapalıyken bas-konuş → çevrimdışı cümle sesli ve ekranda.

### Faz 6 — Cila ve demo kiti (≈1–2 saat)
1. Gecikme ölçümü ve iyileştirme (TTS sessizlik kırpma, HTTP keep-alive yok, gereksiz log yok).
2. `belgeler\README_TAKIM.md`: köprüyü başlatma, ESP32'ye Wi-Fi girme, sık sorunlar ve çözümleri (IP değişti, güvenlik duvarı, ses yok → amfinin USB kablosu USB-A→C mi, COM portu değişti).
3. `belgeler\DEMO_SENARYOSU.md` (5–6 dk): açılış öz-testi → göz kırpma → dokun (mutlu) → salla (başı döner) → MOD ekranında bulanık mantık kuralları (MAT403 bağlantısı) → sesli 2 soru → `/cevrimdisi` ile internetsiz mod → kapanış. Her adımın yanında konuşmacı için tek cümlelik açıklama.
4. Demo günü kontrol listesi (plan 9.7'yi güncelle): telefon hotspot'u 2,4 GHz, laptop + ESP32 aynı ağa, köprüyü başlat, IP değiştiyse `/kopru`, güvenlik duvarı, yedek: `/cevrimdisi`.
5. 30 dakikalık dayanıklılık testi: 2 dakikada bir soru, arada dokunma/sallama; çökme, bellek sızıntısı (PSRAM ve heap boş alanı `/durum`'da sabit mi) yok.

### Faz 7 — İsteğe bağlı (yalnızca her şey bittiyse ve kullanıcı isterse)
Telegram kumandası (plan 9.5, "Telefon kumandası"). Başlamadan kullanıcıya sor.

---

## 7. Kabul testi tablosu (son kontrol — hepsi PASS olmalı)

| # | Test | Beklenen |
|---|---|---|
| T1 | Açılış | Öz-test ekranı, açılış cümlesi, IDLE gözler |
| T2 | Dokunma | HAPPY + bi-bip, 2 sn sonra IDLE |
| T3 | Sallama (IDLE'da) | DIZZY + vuuu |
| T4 | Sallama (THINKING'de) | Yok sayılır |
| T5 | Buton 2 | MOD ekranı: M, E, S, H, I + kurallar, 4 sn |
| T6 | 60 sn ilgisizlik | SLEEPY; dokununca uyanır |
| T7 | `/sor PWM nedir?` | THINKING → metin + ses → duygu yüzü → IDLE |
| T8 | Bas-konuş "Merhaba Pıtırcık" | Doğru `duyulan`, ≤4 sn'de ses |
| T9 | 0,2 sn basma | Soru gönderilmez |
| T10 | 7 sn basılı tutma | 6. saniyede kayıt kendiliğinden biter |
| T11 | Köprü kapalı | Çevrimdışı cümle (ses + metin), çökme yok |
| T12 | Wi-Fi kapalı açılış | Çevrimdışı modda açılır, 30 sn'de bir yeniden dener |
| T13 | Günlük sınır (testte `GUNLUK_SINIR=2`) | 3. istekte 429 → çevrimdışı |
| T14 | Anahtar sızıntısı | Kodda, loglarda, seri çıktıda anahtar yok (`findstr` ile ara) |
| T15 | 30 dk dayanıklılık | Çökme yok, boş bellek sabit |

---

## 8. Yapılmayacaklar

- Anahtarı koda/dosyaya/loga yazmak; kullanıcıdan anahtarı sohbete yapıştırmasını istemek.
- Wi-Fi şifresini kaynak koda yazmak ya da seri porta geri basmak.
- GPIO 17'yi kullanmak ya da amfiyi kodla kapatmaya çalışmak (SD donanımda VIN'e bağlı).
- 24 kHz sesi amfiye doğrudan göndermek (her yol 16 kHz s16le mono).
- `Adafruit_MPU6050` kütüphanesi; `Huge APP` bölümleme; FFat.
- Dokunulmayacak pinler: 0, 3, 45, 46, 19, 20, 43, 44, 35, 36, 37, 18, 21, kartın 5V pini.
- Kullanıcıya kablo değiştirtmek (onay almadan); breadboard raylarına 5 V önermek.
- Daha pahalı modele geçmek (sormadan); Gemini/ElevenLabs entegrasyonu yazmak.
- Hazır xiaozhi yazılımını ana yazılım gibi kullanmak (plan 9.8 yalnızca acil yedek; kullanılırsa hocaya söylenir).

---

## 9. Raporlama biçimi (her fazın sonunda, kısa)

```
FAZ X BİTTİ ✅  (ya da: FAZ X'TE TAKILDIM ⚠️)
Ne yaptım: 2–4 madde
Test sonucu: PASS/FAIL listesi
Şimdi senden tek bir şey istiyorum: …  (fiziksel adım ya da deneme)
Sonraki faz: …
```

Takıldığında: ne denedin, hata mesajı (kısa), en olası 1–2 neden, önerdiğin tek adım. Aynı hatada 3 denemeden sonra dur ve kullanıcıya sor.

---

## 10. Sunum için kısa notlar (README'ye de ekle)

- **Mimari:** ESP32 (gözler, sensörler, bulanık mantık, ses kaydı/çalma) + laptop köprüsü (OpenAI: ses→yazı, cevap, yazı→ses). Köprü ESP32'yi API anahtarından ve ağır işten kurtarır; anahtar laptopta, ortam değişkeninde kalır.
- **Neden 16 kHz?** Amfi ve mikrofon zinciri 16 kHz'de; OpenAI TTS 24 kHz verir, köprü 16 kHz'e çevirir.
- **İnternet giderse?** Pıtırcık susmaz: flash'taki hazır cümlelerle çevrimdışı konuşur.
- **Bulanık mantık:** eFLL ile Mamdani + centroid; 3 girdi (sevilme, sallanma, ilgisizlik), 2 çıktı (mutluluk, enerji), 12 kural; MOD ekranında hangi kuralların ateşlendiği canlı görünür.
- **Neden amfi ayrı kablodan?** Hoparlör akımı kartın USB hattından geçmesin, Wi-Fi akım tepeleriyle birleşip kartı resetlemesin diye.
