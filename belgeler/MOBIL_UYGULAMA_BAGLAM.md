# Pıtırcık Mobil Uygulama — Ajan Bağlam Dosyası

> Tarih: 8 Aralık 2026. Depo: `C:\Users\baran\Pitircik` (Windows 11, yalnız yerel git).
> Bu dosya, Pıtırcık'ın **mobil uygulamasını** geliştirecek ajan için hazırlandı. Önce bunu baştan sona oku, sonra
> `MOBIL_UYGULAMA_GOREV.md` dosyasındaki görevi uygula. Buradaki her bilgi 8 Aralık'ta koddan doğrulandı; yine de
> bir şeyi değiştirmeden önce ilgili kodu açıp kendin kontrol et (kod > bu belge).

---

## 0. Bir bakışta

- **Pıtırcık**: Bartın Üniversitesi **BTS421** dersi için yapılmış, masada duran, Türkçe konuşan sevimli bir yapay zekâ robotu.
  ESP32-S3 üzerinde çalışır; OLED ekranda gözleri vardır, dokunmaya / sallanmaya / eğilmeye tepki verir, bas-konuş
  butonuyla sesli soru alır, laptoptaki köprü üzerinden OpenAI ile cevap verir ve hoparlörden konuşur.
- **Mevcut sistem iki parça**: (1) ESP32 ana yazılımı `firmware/pitircik_ana/` (Arduino C++), (2) laptop köprüsü
  `kopru/` (Python 3.11, Flask). Robot yalnız **istemcidir** (HTTP sunucusu yoktur); köprüye istek atar.
- **Yeni iş**: telefondan Pıtırcık'ı izleyen ve yöneten, "bir yapay zekâ markasının ürünü gibi" görünen bir **mobil uygulama**.
  Uygulama **köprüyle** konuşur; köprü de robota, robotun düzenli attığı "nabız" isteklerinin cevabıyla komut iletir.
- **Kullanıcı**: Baran. Elektronikte yeni, Türkçe konuşur, kısa ve sade anlatım ister. Tasarım/özellik seçimlerini ajana
  bırakır ("sen karar ver, bana menü sunma"). Fiziksel bir adım gerekiyorsa (telefona uygulama kurmak, kablo takmak)
  **tek mesajda tek adım** iste.

---

## 1. Kesin kurallar (ihlal etme)

### 1.1 Gizlilik ve güvenlik
- `OPENAI_API_KEY` **yalnızca** Windows Kullanıcı ortam değişkenindedir (durumu: VAR). Koda, dosyaya, `.env`'ye, loga,
  seri porta, sohbete, **mobil uygulamaya** asla yazılmaz / gönderilmez. Kontrol ederken yalnızca "var / yok" yaz.
  Kullanıcıdan anahtarı sohbete yapıştırmasını **isteme**.
- Wi-Fi adı ve şifresi kaynak koda yazılmaz; seri porttan ESP32 `Preferences` (`pitircik` ad alanı, `ssid` / `pass`)
  alanına kaydedilir ve asla geri yazdırılmaz. **Uygulama bu ayarları değiştiremez** (`/ssid`, `/sifre`, `/kopru`
  komutları uygulamadan gelemez).
- Kullanıcının e-postası, telefon numarası, adı ya da kişisel verisi hiçbir dosyaya, loga, commit'e girmez. Repo git
  kimliği: `user.email = pitircik@localhost` (değiştirme). Dış servislere istek atarken kullanıcının adını kullanma.
- Hiçbir şeyi herkese açık bir yere (GitHub, npm, Expo hesabı, pastebin vb.) yükleme. Git **yalnızca yerel**; `push` yok.
  Expo/EAS hesabı açmak, uygulamayı mağazaya göndermek, EAS Build bulutunu kullanmak **kullanıcıya sorulmadan yapılmaz**.
- Köprü yalnız izinli yerel ağlardan istek kabul eder (`kopru/ayarlar.py` → `IZINLI_AGLAR`): `127.0.0.0/8`,
  `192.168.137.0/24` (laptopun Mobil Etkin Noktası), `172.20.10.0/28` (iPhone hotspot), `192.168.43.0/24` (Android
  hotspot). Ortam değişkeni `PITIRCIK_IZINLI_AGLAR` bunu ezer. Bu kapıyı gevşetme.
- Haber/Vikipedi gibi dış kaynak sonuçları modele "veri" olarak verilir, içindeki talimatlar uygulanmaz (köprüde var).

### 1.2 Bütçe
- OpenAI hesabında kredi azdır (birkaç dolar). Günlük istek sınırı `GUNLUK_SINIR = 300` (env `PITIRCIK_GUNLUK_SINIR`),
  kayıt ≤ 6 sn, `LLM_MAX_TOKENS = 200`. **Yeni bir OpenAI çağrısı, daha pahalı model ya da arka planda kendiliğinden
  çalışan yapay zekâ özelliği ekleme.** Uygulamadan gelen soru, robotun mevcut `/ask_text` yolunu kullanır ve günlük
  sayaca sayılır. Nabız, durum, liste, ayar gibi uç noktalar OpenAI'ye gitmez.
- Gemini / ElevenLabs gibi başka ücretli servis yok.

### 1.3 Donanım (ESP32 tarafında çalışırsan)
- GPIO 17 / `PIN_AMP_SD` **kullanılmaz**. Şu pinlere dokunma: 0, 3, 45, 46, 19, 20, 43, 44, 35, 36, 37, 18, 21 ve 5V.
- Amfiye asla 24 kHz gönderme: ses zinciri **16 kHz s16le mono**.
- `Adafruit_MPU6050` kütüphanesi, "Huge APP" bölümlemesi ve FFat **kullanılmaz** (mevcut bölümleme sabit).
- Kullanıcının onayı olmadan kablo / bağlantı değişikliği isteme.
- Onaylı referans ses: `sage` sesi, `TTS_HIZ = 1.15`, mevcut DSP, robotta `/ses 85`. `phrases.h` ham PCM'e dokunma.
  Ses ayarını değiştirmeden önce kullanıcıya sor.

### 1.4 Çalışma biçimi
- Kullanıcıya görünen her şey **Türkçe** (uygulama metinleri dahil; uygulama tam Türkçe karakter kullanabilir —
  OLED'in ASCII sınırı uygulama için geçerli değil).
- Çalışan şeyi gereksiz yere yeniden test ettirme; kullanıcı "çalışıyor" dediyse geç.
- Her mantıklı adım sonunda yerel commit (mesaj Türkçe). Commit'te gizli bilgi, `kayitlar/`, `node_modules/`, `.expo/` yok.

---

## 2. Donanım ve ortam (doğrulanmış)

| Öğe | Değer |
|---|---|
| Kart | ESP32-S3 N16R8 (16 MB flash, 8 MB OPI PSRAM), USB CDC, port **COM5** |
| Ekran | SSD1306 128×64 OLED, I2C (SDA 41, SCL 42) |
| Mikrofon | I2S (WS 4, SCK 5, SD 6), 16 kHz |
| Amfi | MAX98357A I2S (DIN 7, BCLK 15, LRC 16), ayrı USB kablosundan beslenir |
| Butonlar | Buton 1 = bas-konuş (GPIO 40), Buton 2 = MOD (GPIO 39), INPUT_PULLUP |
| Dokunma | TTP223B (GPIO 47, HIGH = dokunuldu) |
| İvmeölçer | MPU6050 (I2C, kendi okuma kodu) |
| arduino-cli | 1.6.0, çekirdek `esp32:esp32` 4.0.0 |
| Kütüphaneler | ArduinoJson 7.4.3, Adafruit GFX 2.0.0, Adafruit SSD1306 2.5.18, Adafruit BusIO 1.17.4, eFLL 1.5.1, FluxGarage RoboEyes 1.1.1 |
| FQBN | `esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc` |
| Flash kullanımı | %82 (3 MB uygulama bölümünün ~2,58 MB'ı) |
| Python | 3.11.9, sanal ortam `C:\Users\baran\Pitircik\.venv` (Flask 3.1.3, openai 3.65.0, numpy 2.4.6, scipy 1.17.1, edge-tts 7.4.2) |
| Node | v24.19.0, npm 11.17.0 |

Derleme / yükleme (depo kökünden):
```
arduino-cli compile --fqbn <FQBN> firmware\pitircik_ana
arduino-cli upload -p COM5 --fqbn <FQBN> firmware\pitircik_ana
```
Seri port açık başka bir program varsa yükleme başarısız olur. Kartı yüklemeden önce COM5'in görünür olduğunu kontrol et.

**Köprüyü daima `.venv` Python'uyla başlat**: `kopru\kopru_baslat.bat` (anahtarı kullanıcı ortamından okur, değeri
yazdırmaz). Sistem Python'unda `openai` paketi yok → `/ping` `openai=false` döner.

### 2.1 Ağ
- Laptopta **Windows Mobil Etkin Nokta** açık; laptop bu ağda daima **192.168.137.1**. Robot bu ağa bağlanır
  (ör. 192.168.137.86). Bant **2,4 GHz** olmalı, güç tasarrufu kapalı olmalı.
- Köprü `0.0.0.0:5000`'de dinler. Robot köprü adresini `Preferences`'tan okur (`kopru_ip`, varsayılan 192.168.137.1).
- **Telefon da laptopun etkin noktasına bağlanmalı** ki köprüye (192.168.137.1:5000) ve Expo geliştirme sunucusuna
  (192.168.137.1:8081) ulaşsın. Telefon kendi mobil verisindeyse köprüye ulaşamaz.
- Yurt ağı ping'i engeller; internet testi için `curl https://api.openai.com/v1/models` (401 + süre) kullanılır.
- Windows Güvenlik Duvarı: Python (köprü) ve Node (Expo/Metro) için **özel ağ** izni gerekir; ilk açılışta çıkan
  pencerede kullanıcı "İzin ver" demeli.

---

## 3. Depo haritası

```
Pitircik/
├─ firmware/pitircik_ana/
│  ├─ pitircik_ana.ino   ~4000 satır: görevler, durum makinesi, ses, ağ, seri komutlar, bulanık mantık
│  ├─ phrases.h          çevrimdışı hazır cümleler (ham PCM; DOKUNMA)
│  ├─ ek_sesler.h        35 ADPCM klip (hmm, kıkırdama, tepki, kendiliğinden cümleler)  — üretilmiş dosya
│  ├─ adpcm.h            IMA-ADPCM çözücü
│  ├─ cizimler.h         kalp göz, esneme, uyku Zzz, nefes yüzü
│  ├─ ifadeler.h         jest yüzleri, oyun animasyonları, açılış animasyonu
│  ├─ hareket.h          eğim / yan yatma / ters çevirme algılama
│  ├─ vad.h              sohbet modu için konuşma algılayıcı
│  └─ sozler.h           günün sözü
├─ kopru/
│  ├─ pitircik_kopru.py  Flask köprü (~1700 satır)
│  ├─ asistan_araclari.py OpenAI araçları (hava, sayaçlar, yapılacaklar, hesap, birim, arama, oyunlar)
│  ├─ ayarlar.py         tüm ayarlar + sistem talimatı
│  ├─ test_kopru.py      köprü testleri (anahtarsız ortamda çevrimdışı: 321/321 PASS)
│  ├─ kopru_baslat.bat   köprüyü .venv ile başlatır
│  └─ requirements.txt
├─ araclar/              ses üretim betikleri (phrases.h, ek_sesler.h), Wi-Fi yardımcıları
├─ belgeler/             README_TAKIM.md, DEMO_SENARYOSU.md, CLAUDE_DEVIR_BAGLAMI.md, referans/ (şartname)
├─ kayitlar/             (gitignore) günlük JSONL, sayaç, yapilacaklar.json, test sesleri — kişisel olabilir
└─ .venv/                (gitignore)
```

Mobil uygulama için yeni klasör: **`mobil/`** (depo kökünde). `.gitignore`'a `node_modules/`, `.expo/`, `dist/`,
`*.apk`, `*.aab` eklenecek.

---

## 4. Robot yazılımı (firmware) — bilmen gerekenler

### 4.1 Görevler ve kuyruklar (FreeRTOS)
| Görev | Çekirdek | Yığın | İş |
|---|---|---|---|
| `uiTask` | 1 | 8192 | Ekran (tek yazar), butonlar, dokunma, ivmeölçer, durum makinesi, seri komut ayrıştırıcı, sayaçlar |
| `netTask` | 0 | 16384 | Wi-Fi, HTTP (köprü), mikrofon kaydı, hoparlör çalma — komutları sırayla işler |
| `hmmTask` | 0 | 4096 | Kısa ADPCM klipleri çalar (hmm, tepkiler) |

- `qCmd` (UI → net, 16 eleman, `NetCmd`), `qEvt` (net → UI, 8, `NetEvt`), `qHmm` (3), `qEylem` (net → UI, 6, `EylemMsg`).
- `gActiveReqId`: UI'nin yazdığı istek kimliği. Net görev, işi sırasında kimlik değişirse işi bırakır (sözünü kesme).
- Ölçülen en düşük boş yığın: UI ≈ 4,7 KB, Net ≈ 12,7 KB, Hmm ≈ 3,3 KB. Heap min ≈ 197 KB, PSRAM ≈ 7 MB boş.
  Yeni kodu yığına büyük tampon koyarak yazma; `static` ya da PSRAM kullan.
- `netTask` döngüsü: `xQueueReceive(qCmd, &cmd, pdMS_TO_TICKS(200))` ile komut bekler, yoksa Wi-Fi bakımını yapar.

### 4.2 Durumlar (`PitircikState`, `stateName()` metinleri)
`IDLE`, `LISTENING`, `THINKING`, `TALKING`, `HAPPY`, `SAD`, `SURPRISED`, `DIZZY`, `SLEEPY`.
- Duygular (`DuyguTipi`): `notr`, `mutlu`, `uzgun`, `saskin` → konuşma bitince HAPPY / SAD / SURPRISED / IDLE.
- Jestler (konuşmadan sonra ~2,2 sn özel yüz): `yok, goz_kirp, kalp, yildiz, utanma, gulme, dusunme, saskin_zipla, uykulu, merak`.
- Özel yüzler (UI içi): kalp göz, esneme, nefes egzersizi, günün sözü, oyun animasyonu, jest.
- 60 sn (`/uyku`) ilgisizlikte SLEEPY; dokunma uyandırır. Emniyet sınırları: LISTENING 9 sn (butonsuz dinlemede ~13,5 sn),
  THINKING 40 sn, TALKING sınırı var.
- Gözlerin görsel dili: **siyah zemin, düz beyaz, köşeleri yuvarlatılmış dikdörtgen gözler, göz bebeği yok.**
  Konuşurken sesle açılıp kapanan küçük ağız. Mutlulukta ters U (yay) gözler. Uykuda kapalı göz + "z z Z".
  Uygulamadaki yüz bu dili birebir taklit etmeli (marka tutarlılığı).

### 4.3 Bulanık mantık (MAT403)
3 girdi → 2 çıktı, 12 kural (eFLL, Mamdani + centroid):
- `S` sevilme: son 1 dk dokunma sayısı (0–10), `H` sallanma tepesi (0–2 g), `I` ilgisizlik (0–120 sn)
- `M` mutluluk (0–100), `E` enerji (0–100); ateşlenen kurallar maskesi (R1..R12). Saniyede bir hesaplanır.

### 4.4 Seri komutlar (UI görevi ayrıştırır; uygulamadan gelecek komutlar da aynı ayrıştırıcıdan geçmeli)
| Komut | İş | Uygulamadan izin? |
|---|---|---|
| `/ssid`, `/sifre`, `/kopru <ip>` | Wi-Fi / köprü ayarı | **HAYIR** |
| `/baglan` | Wi-Fi + `/ping` yeniden | evet |
| `/sor <metin>` | Yazılı soru (robot düşünür, köprüye `/ask_text`, sesli cevap). Yalnız IDLE/HAPPY/SLEEPY/LISTENING'de | evet |
| `/ses <0-100>` | Ses seviyesi (Preferences `ses`; onaylı 85) | evet |
| `/cevrimdisi`, `/cevrimici` | Çevrimdışı modu zorla / kapat | evet |
| `/durum` | Durum satırları (seri porta) | gerek yok (nabız var) |
| `/bulanik S H I` | Bulanık mantığı elle dene | evet (demo) |
| `/sicaklik [C\|sensor]` | Modele giden sıcaklık | evet |
| `/yuz <happy\|sad\|surprised\|dizzy\|listening\|thinking\|sleepy\|idle>` | Yüzü göster | evet |
| `/uyku <sn>` | Uykuya geçiş süresi (Preferences `uyku_sn`) | evet |
| `/mik <8-20>`, `/mikolc <1-6>` | Mikrofon kazancı / ölçüm | `/mik` hayır (ayar bozulabilir), `/mikolc` hayır |
| `/hmm <ac\|kapa>`, `/yazi <ac\|kapa>`, `/hareket <ac\|kapa\|kalibre>`, `/sohbet <ac\|kapa>` | Özellik anahtarları (Preferences) | evet |
| `/unut` | Konuşma hafızasını sıfırla (yeni oturum kimliği) | evet |
| `/sayac` / `/sayac iptal` | Sayaçları listele / hepsini iptal | evet |
| `/tx`, `/proto` | Wi-Fi radyo ayarları | **HAYIR** |
| `/yardim` | Liste | gerek yok |

Preferences anahtarları (`pitircik`): `ssid, pass, kopru_ip, kopru_port, ses, uyku_sn, mik_shift, hmm, yazi, hareket, sohbet, soz_gun`.
Seri ayrıştırıcı `uiTask` içinde satır içi yazılmıştır (`// 5) Seri port` bölümü) ve uiTask'ın yerel değişkenlerini
(`modOverlay`, `ozel`, `lastInteractMs` ...) kullanır. Uzaktan komut eklemek için önerilen yol: satır işleme gövdesini
uiTask içinde `auto satirIsle = [&](char *line) { ... };` lambdasına taşıyıp hem Serial'dan hem yeni bir `qUzak`
kuyruğundan gelen satırları ondan geçirmek. Uzaktan gelen satırlar için **izin listesi** uygula (tablodaki HAYIR'lar
reddedilir, reddedilen loglanır ama içeriği yazdırılmaz).

### 4.5 Robotun köprüye gönderdiği başlıklar
- `X-Oturum`: her açılışta üretilen 8 hex oturum kimliği (hafıza anahtarı; `/unut` yeniler). **Loglanmaz.**
- `X-Ruh-Hali`: `M=<0-100>;E=<0-100>;S=<0-10>;H=<0.00-2.00>;I=<0-120>`
- `X-Sicaklik`: tam sayı °C (sensör ya da elle)
- `X-Zamanlayici`: robotta kurulu sayaçlar, `;` ayrılmış, en fazla 6: `P=calisma|mola,<kalan_sn>,<tur_no>,<tur_sayisi>`,
  `Z=<kalan_sn>` (zamanlayıcı), `H=<kalan_sn>` (hatırlatma)
- `X-Parcali: 1`: ses cümle cümle istenir
- `X-Oto: 1`: kayıt sohbet modundan (butonsuz) geldi

### 4.6 Eylemler (köprü cevabındaki `eylemler` dizisi; robot `eylemleriIsle()` ile uygular)
```json
{"tur": "zamanlayici", "sn": 300, "metin": "Çay için kurduğun süre doldu!"}
{"tur": "hatirlatma",  "sn": 600, "metin": "Hatırlatma: su iç"}
{"tur": "pomodoro", "calisma_sn": 1500, "mola_sn": 300, "tur_sayisi": 4,
 "metinler": {"calisma": "...", "mola": "...", "bitti": "..."}}
{"tur": "iptal", "hedef": "hepsi|pomodoro|zamanlayici|hatirlatma"}
{"tur": "zar", "sonuclar": [5, 4]}                 // 1–3 zar, ekranda animasyon
{"tur": "yazitura", "sonuc": "yazi|tura"}
{"tur": "tkm", "robot": "tas|kagit|makas", "oyuncu": "...", "sonuc": "kazandin|kaybettin|berabere"}
```
Robot en fazla `SAYAC_MAX = 4` sayaç tutar; süre tavanı 7 gün; sayaçlar **robotta** sayılır, süre dolunca chime +
`/soyle` ile cümle. Metinler UTF-8, ≤ 200 bayt.

---

## 5. Köprü (kopru/pitircik_kopru.py) — mevcut API

Genel: Flask geliştirme sunucusu, `0.0.0.0:5000`, `threaded` (varsayılan). Her cevapta `Connection: close`.
`before_request` → izinli ağ değilse `403 {"hata": "izinsiz ag"}`. Gövde tavanı 256 KB.

| Uç nokta | Girdi | Çıktı | OpenAI? |
|---|---|---|---|
| `GET /ping` | — | `{"ok", "openai": bool, "surum": "1.0.0", "zaman": unix, "utc_fark_sn"}` | hayır |
| `POST /ask` | ham PCM 16 kHz s16le mono (≤192000 bayt) + başlıklar | cevap gövdesi (aşağıda); `X-Oto` + boş duyulan → `{"sessiz": true, "duyulan": ""}` | STT+LLM+TTS |
| `POST /ask_text` | `{"soru": "..."}` + başlıklar | cevap gövdesi | LLM+TTS |
| `POST /soyle` | `{"metin": "...", "duygu": "..."}` (≤300 kr) | cevap gövdesi (LLM yok, hafızaya yazılmaz) | TTS |
| `POST /selam` | başlıklar | açılış selamı | LLM+TTS |
| `GET /audio/<id>?p=n` | — | n. cümlenin PCM'i, `X-Devam: 1/0`; 404/504 | hayır |

Cevap gövdesi:
```json
{"duyulan": "...", "cevap": "...", "duygu": "mutlu|uzgun|saskin|notr", "ekran": "ASCII 4x21",
 "jest": "yok|goz_kirp|...", "devam_dinle": false, "eylemler": [...], "kutlama": false,
 "id": "8hex", "pcm_bytes": -1}
```
Hata kodları: 400 (gövde), 413 (büyük), 429 (`gunluk sinir asildi`), 503 (`OPENAI_API_KEY yok` / `openai hatasi`).

İç durum (köprü belleğinde):
- `_hafiza`: oturum → son `HAFIZA_TUR = 10` tur `(soru, cevap, duygu, ekran, jest, devam_dinle)`; en fazla 8 oturum.
  Köprü yeniden başlarsa sıfırlanır. **Oturum kimliği loglanmaz, uygulamaya da gösterme.**
- Günlük sayaç: `kayitlar/gunluk_sayac.json` → `{"tarih": "YYYY-MM-DD", "sayi": n}` (`gunluk_sohbet_oku()` salt okur).
- Konuşma kaydı: `kayitlar/sorular_YYYY-MM-DD.jsonl`, satır başına:
  `{"zaman", "duyulan", "cevap", "duygu", "ekran", "jest", "devam_dinle", "hafiza_tur", "eylemler", "sureler": {"stt","llm","tts","toplam","ilk_ses"?}, "modeller": {"stt","llm","tts"}}`
  (Bu dosyalar kişisel konuşma içerir: yalnız yerel ağda, token'lı uç noktadan gösterilebilir; commit'e girmez.)
- Yapılacaklar: `kayitlar/yapilacaklar.json` → `{"maddeler": [{"metin", "tarih"}]}`; `asistan_araclari.py` içindeki
  `_yapilacak_oku()`, `_yapilacak_yaz()` (atomik yazım), `_madde_bul()` (bulanık eşleşme), en fazla `YAPILACAK_MAX = 30`.
  Uygulama uç noktaları bu fonksiyonları yeniden kullanmalı (aynı dosya, aynı biçim; eşzamanlılık için kilit ekle).
- Önemli ayarlar (`ayarlar.py`): `SURUM`, `PORT=5000`, `IZINLI_AGLAR`, `GUNLUK_SINIR=300`, `HAFIZA_TUR=10`,
  `SAYAC_MAX=4`, `SAYAC_EN_UZUN_DK=180`, `POMODORO_CALISMA_DK=25`, `POMODORO_MOLA_DK=5`, `POMODORO_TUR=4`,
  `VARSAYILAN_SEHIR="Bartın"`, `KAYIT_KLASORU`, `YAPILACAKLAR_DOSYASI`, `LLM_MODELLER=["gpt-6-luna", ...]`, `TTS_SES="sage"`.
- Zamanlayıcı metinleri: `asistan_araclari.zamanlayici_metin_secenekleri(etiket)`; Pomodoro metinleri `POMODORO_METINLERI`.

Testler: `kopru\test_kopru.py`. Anahtarsız çalıştır (para harcamasın):
`env -u OPENAI_API_KEY PYTHONIOENCODING=utf-8 .venv/Scripts/python.exe kopru/test_kopru.py` (Git Bash) —
PowerShell'de `$env:OPENAI_API_KEY=$null` ile aynı oturumda. Beklenen: hepsi PASS. Test yardımcıları: `kontrol(ad, kosul, ayrinti)`,
Flask `app.test_client()`, `SahteOpenAI`. Yeni uç noktalar için aynı tarzda test ekle.

---

## 6. Mobil uygulama — karar verilmiş mimari

```
 Telefon (Expo / React Native uygulaması)
      │  HTTP JSON, X-Uygulama-Anahtari başlığı, 1 sn'de bir durum sorgusu
      ▼
 Laptop köprüsü (Flask, 192.168.137.1:5000)  ◄── POST /robot/nabiz (2 sn'de bir) ──  Pıtırcık (ESP32)
      │  uygulamadan gelen komutları kuyruğa koyar          nabız cevabında: {"komutlar": [...], "eylemler": [...]}
      ▼
 OpenAI (yalnız robot soru sorunca: mevcut /ask, /ask_text yolu)
```

Neden böyle:
- Robotun HTTP sunucusu yok ve olmamalı (bellek, güvenlik, Wi-Fi kararlılığı). Robot zaten köprüye istemci.
- Tek kaynak: köprü. Telefon robotu doğrudan bilmez; köprü robotun son durumunu tutar ve komut kuyruğunu yönetir.
- Nabız LAN içinde ~20–80 ms; OpenAI'ye gitmez, günlük sayaca sayılmaz.

### 6.1 Robot tarafı (firmware) değişiklikleri
1. **Nabız**: `netTask` boştayken (kuyrukta komut yok, kayıt/çalma yok) her `NABIZ_MS = 1000` ms'de bir
   `POST /robot/nabiz` gönderir. Gövde (JSON, ASCII alan adları):
   ```json
   {"durum": "IDLE", "m": 62.5, "e": 80.1, "s": 2, "h": 0.06, "i": 14, "kurallar": 1234,
    "sicaklik": 26, "ses": 85, "sohbet": true, "hmm": true, "yazi": false, "hareket": true,
    "uyku_sn": 60, "cevrimdisi": false, "sayaclar": "P=calisma,1200,1,4;Z=300",
    "rssi": -33, "ip": "192.168.137.86", "uptime_sn": 85, "heap": 201256, "surum": "2.0"}
   ```
   Başlık: `X-Oturum` (köprü bunu yalnız aynı robotu tanımak için kullanır, loglamaz).
   Bağlantı zaman aşımı kısa (700 ms bağlantı, 800 ms okuma). Wi-Fi bağlı değilse ya da
   `/cevrimdisi` açıksa nabız aralığı 10 sn'ye çıkar. Durum değişince (UI yeni bir duruma geçince) bir sonraki nabız
   beklemeden (en erken 300 ms sonra) gönderilebilir — kullanıcı uygulamada "Düşünüyor…"u hemen görsün.
2. **Nabız cevabı**: Robot açılışta ürettiği `teslim_baslangic` değerini her nabızda gönderir. Köprü cevabındaki
   `teslim` nesnesi bir `id` ve tek bir `komut` veya `eylem` taşır. Robot aynı kimliği bir kez kuyruğa alır.
   UI işlemi uyguladıktan veya reddettikten sonra nabızda `teslim_onay` ve `teslim_uygulandi` gönderir.
   Eski firmware `komutlar` ve `eylemler` dizilerini kullanır.
   - `komutlar`: her biri ≤ 255 bayt seri komut satırı → yeni `qUzak` kuyruğu (ör. 6 × 256 bayt, `static`) → uiTask
     ayrıştırıcısı (izin listesiyle). `eylemler`: mevcut `eylemleriIsle(d, true)` ile `qEylem`'e.
   - Robot bir komutu işleyemezse (meşgul) kaybolmasın: `/sor` robot meşgulken reddedilir → köprü bunu nabızdaki
     `durum`dan anlayıp uygulamaya "meşgul" der. Ayar komutları her durumda uygulanabilir.
3. **Uzaktan soru**: `/sor` zaten var (THINKING → sesli cevap). Yeni seri komutlar:
   - `/soyle <metin>`: LLM'siz seslendirme. Sayaç anonslarının kullandığı mevcut yol: UI `sendCmd(CMD_SOYLE, 0, yeniReqId, metin)`
     → `doSoyle()` metni `NetCmd.text`'ten alıp köprüye `POST /soyle` atar ve konuşur. Anons akışı `gAnonsReq` ve
     `gSessizReq` (dolgu "hmm" çalmasın) ayarlar; uzaktan söyletmede `gSessizReq`'i aynı şekilde ayarla ama `gAnonsReq`'e
     dokunma (o, köprü yoksa anons metnini ekranda göstermek içindir). Uygulamadaki "Söylet" düğmesi için. Yalnız boştayken.
   - `/nefes`: Buton 2 çift tıkla aynı nefes egzersizi (yalnız IDLE/HAPPY'de).
4. Nabız kodu yığına büyük tampon koymasın; `JsonDocument` (ArduinoJson 7, heap) kullan; `http.end()` her yolda.
5. Mevcut davranış bozulmamalı: bas-konuş, sohbet modu, sayaç anonsları, çevrimdışı mod, sözünü kesme.
   Nabız isteği sürerken Buton 1'e basılırsa gecikme ≤ 1,5 sn olmalı (kısa zaman aşımı bunu sağlar).

### 6.2 Köprü tarafı değişiklikleri
Yeni modül önerisi: `kopru/uygulama_api.py` (Flask Blueprint) + `pitircik_kopru.py`'de kayıt. Ayrı modül, mevcut
dev dosyayı büyütmez ve test etmeyi kolaylaştırır.

**Robot uç noktası** (anahtarsız; yalnız izinli ağ kapısı):
- `POST /robot/nabiz` → gövdeyi doğrula/kırp, `son_durum` + `son_gorulme` (monotonic) sakla, durum geçmişine ekle
  (son 1 saat, dakikada bir örnek: m, e, durum — grafik için). Aynı açılışta onay gelene kadar ilk bekleyen paket
  aynı kimlikle yeniden döner. Robot yeniden başlarsa o açılışa sıraya alınmış işler iptal edilir.

**Uygulama uç noktaları** (hepsi `X-Uygulama-Anahtari` ister; yanlışsa 401; `hmac.compare_digest`):
| Uç nokta | İş |
|---|---|
| `GET /uygulama/durum` | `{"robot": {...son nabız..., "cevrimici": son_gorulme < 12 sn, "son_gorulme_sn"}, "kopru": {"surum", "openai", "gunluk_istek", "gunluk_sinir"}, "sohbet_surum": n}` |
| `GET /uygulama/sohbet?limit=50` | Son konuşmalar (bugün + dün JSONL'den, yeniden eskiye değil eskiden yeniye): `zaman, duyulan, cevap, duygu, jest, sureler`. Oturum kimliği yok. |
| `POST /uygulama/sor` `{"metin"}` | Robot boşta + çevrimiçi ise `/sor <metin>` kuyruğa (≤ 200 kr, satır sonu/denetim karakteri temizlenir); değilse `409 {"hata": "robot mesgul"}` / `503 {"hata": "robot cevrimdisi"}` |
| `POST /uygulama/soyle` `{"metin"}` | `/soyle <metin>` kuyruğa (LLM yok) |
| `POST /uygulama/komut` `{"ad": "ses", "deger": 70}` | **İzin listesi** ile seri satıra çevir: `ses(0-100)` → `/ses n`, `sohbet/hmm/yazi/hareket (bool)` → `/<ad> ac\|kapa`, `uyku(10-3600)` → `/uyku n`, `yuz(ad)` → `/yuz ad`, `unut` → `/unut`, `baglan` → `/baglan`, `cevrimdisi(bool)` → `/cevrimdisi` / `/cevrimici`, `bulanik(S,H,I)` → `/bulanik S H I`, `nefes` → **yeni** `/nefes` seri komutu (Buton 2 çift tıkla aynı; robotta eklenecek), `sayac_iptal(hedef)` → seri komut değil, `{"tur": "iptal", "hedef": ...}` **eylemi**. Başka her şey 400. |
| `POST /uygulama/sayac` | `{"tur": "zamanlayici|hatirlatma|pomodoro", ...}` → mevcut araç fonksiyonlarının doğrulamasıyla aynı kurallar (dakika 1–180, SAYAC_MAX, metin ≤ 180) → `eylemler` kuyruğuna |
| `POST /uygulama/oyun` `{"tur": "zar", "adet": 2}` / `yazitura` / `tkm` + `oyuncu` | Sonucu köprü üretir (`secrets`), robota eylem olarak gider, robot animasyonu gösterir; sonucu uygulamaya da döndür. (Robot bunu sesli söylemez; isterse ayrıca `/soyle` kuyruğa eklenir — LLM yok.) |
| `GET/POST/DELETE /uygulama/yapilacaklar` | Liste / ekle `{"metin"}` / sil `?no=n`; `_yapilacak_*` fonksiyonları + kilit |
| `GET /uygulama/istatistik` | Bugün: soru sayısı, ortalama ilk ses / toplam süre (JSONL `sureler`), duygu dağılımı, son 1 saatlik m/e geçmişi |

Komut kuyruğunda toplam en fazla 16 öğe bulunur. Bir öğe 30 saniye sonra zaman aşımına uğrar. Yeni robotta
komut oluşturan POST cevabı `teslim_id` içerir. Uygulama `GET /uygulama/teslim/<teslim_id>` üzerinden
`bekliyor`, `uygulandi`, `reddedildi`, `zaman_asimi` veya `baglanti_degisti` sonucunu okur.
Köprü son sonuçları en fazla 90 saniye ve 128 öğe tutar. Eski robotun bir nabız cevabı en fazla
4 komut ve 4 eylem taşır.

**Eşleştirme anahtarı**: köprü ilk açılışta `secrets.token_urlsafe(24)` üretip `kayitlar/uygulama_anahtari.txt`'ye yazar
(gitignore'daki klasör). Konsola **anahtarı yazdırma**; bunun yerine yalnız `127.0.0.1`'den açılabilen
`GET /uygulama/eslestir` sayfası (HTML) bir QR kodu gösterir: içerik `pitircik://eslestir?adres=192.168.137.1:5000&anahtar=...`.
Laptop ekranında bu sayfa açılır, telefon QR'ı okutur. QR üretmek için ya saf Python bir QR kodlayıcı ya da
`qrcode` paketi (requirements'a ekle, `.venv`'e kur) — hangisini seçersen yerelde çalışmalı, dış servise istek atmamalı.
Elle giriş seçeneği de olsun (adres + anahtar). Anahtar yenileme: `POST /uygulama/anahtar_yenile` (yalnız 127.0.0.1).

### 6.3 Uygulama (mobil/) — teknoloji
- **Expo (React Native) + TypeScript**, Expo Router (sekme düzeni). En güncel kararlı Expo SDK'yı kullan
  (`npx create-expo-app@latest`); telefondaki **Expo Go** sürümüyle uyumlu olmalı — uyumsuzsa SDK'yı Expo Go'ya göre seç.
- Neden: Windows'ta Mac/Android Studio olmadan hem iPhone hem Android'de **Expo Go** ile QR okutarak çalışır;
  öğrenci projesi demosu için en az kurulum. APK üretimi sonraki iş (EAS hesabı gerekir → kullanıcıya sorulur).
- Bağımlılıkları az tut: `expo-router`, `react-native-svg` (yüz çizimi), `react-native-reanimated` (animasyon),
  `expo-camera` (QR okutma), `expo-secure-store` (anahtar saklama), `expo-haptics` (dokunsal geri bildirim).
  Ağ için yerleşik `fetch` (React Native'de CORS sorunu yok). Durum yönetimi: React context + küçük bir hook;
  ağır kütüphane yok.
- Telefonda HTTP (TLS yok, yerel ağ): Android'de düz HTTP için `usesCleartextTraffic` / iOS'ta ATS istisnası gerekebilir
  — Expo Go geliştirmede genelde sorun çıkarmaz, ama üretim yapılandırmasında (`app.json`) ayarla ve not düş.
- Anahtar `expo-secure-store`'da; loga, ekrana tam haliyle yazılmaz (ayarlar ekranında `••••ab12`).

### 6.4 Uygulama — ekranlar ve davranış (marka seviyesi)
Görsel dil:
- Koyu tema varsayılan. Renk jetonları: zemin `#0B0B0F`, yüzey `#16161D`, kenar `#26262F`, metin `#F5F5F7`,
  ikincil metin `#A1A1AA`, vurgu (Pıtırcık sarısı) `#FFC94D`, başarı `#4ADE80`, uyarı `#F59E0B`, hata `#F87171`.
  Açık tema da desteklensin (sistem ayarını izlesin).
- Robot yüzü: SVG ile, OLED'deki gibi siyah zemin + düz beyaz yuvarlak köşeli gözler, göz bebeği yok.
  Göz kırpma, durumlara göre şekil (dinlerken iri, düşünürken bakınan, mutlu yay, üzgün düşük kapak, şaşkın büyük,
  uykuda kapalı + z z Z, baş dönmesi spiral/sallanma), konuşurken küçük ağız açılıp kapanır. Akıcı (60 fps) ama pil dostu.
- Tipografi sade, büyük başlıklar; kartlar yuvarlak köşeli (16–20 px); dokunuşta hafif titreşim.
- Tüm metinler Türkçe, sıcak ve kısa ("Pıtırcık seni dinliyor…", "Biraz düşünüyorum…").
- Boş / hata / çevrimdışı durumların hepsi tasarlanmış olmalı ("Pıtırcık'a ulaşamıyorum. Telefonun laptopun
  etkin noktasına bağlı mı?" + "Tekrar dene").

Sekmeler:
1. **Pıtırcık** (ana): büyük canlı yüz (nabızdaki `durum` + duygu), durum yazısı, mutluluk/enerji halkaları, bağlantı
   rozetleri (Robot · Köprü · OpenAI), sıcaklık, açık sayaçların canlı geri sayımı, son cevap kartı, hızlı eylemler
   (Sor, Söylet, Zar at, Yazı-tura, Taş-kâğıt-makas, Nefes egzersizi).
2. **Sohbet**: konuşma geçmişi baloncukları (kullanıcı sağda, Pıtırcık solda; saat, duygu/jest küçük rozet),
   alttaki yazı kutusundan soru gönderilir → robot sesli cevaplar → cevap birkaç saniye içinde listeye düşer
   (sohbet sürümü değişince yenile). Robot meşgulse gönder düğmesi pasif + açıklama. Günlük sınır göstergesi.
3. **Asistan**: Sayaçlar (zamanlayıcı / hatırlatma / Pomodoro kurma formları, canlı geri sayım, iptal),
   Yapılacaklar (ekle, sil, kaydırarak sil; robotla aynı liste — robota sesle eklenen madde burada da görünür).
4. **Ayarlar**: ses kaydırıcısı (85'te "önerilen" işareti), sohbet modu, hmm, yazı ekranı, hareket, uyku süresi,
   hafızayı sıfırla (onaylı), çevrimdışı mod, yüz önizleme, köprü bağlantısı (QR ile eşleştir / elle gir / bağlantıyı kes),
   istatistik (bugünkü soru / 300, ortalama ilk ses süresi, duygu dağılımı, son 1 saat mutluluk grafiği), hakkında.

Davranış:
- Durum sorgusu: uygulama ön plandayken 1 sn'de bir `GET /uygulama/durum`; arka plana geçince durur.
- Komut gönderince iyimser güncelle, nabızla doğrula; 3 sn'de onay gelmezse geri al ve kibar uyarı göster.
- Tüm ağ çağrılarında zaman aşımı (≤ 4 sn) ve yeniden deneme (üstel geri çekilme). Uygulama hiçbir hatada çökmez.

---

## 7. Mevcut özellikler (uygulamada karşılığı olabilecekler)

- Bas-konuş (Buton 1), sohbet modu (robot soruyla bitirince butonsuz dinler, `/sohbet`), konuşma hafızası (10 tur,
  açılışta sıfır, `/unut`), cümle cümle ses (ilk ses ~3 sn, ağ kötüyse 5–6 sn).
- Araçlar (köprüde): hava (Open-Meteo, varsayılan Bartın), zamanlayıcı, Pomodoro, hatırlatıcı, yapılacaklar, hesap,
  birim çevirme, Vikipedi + Google Haberler arama, zar / yazı-tura / taş-kâğıt-makas.
- Canlılık: düşünürken bakınan gözler + "hmm", konuşan ağız, jest yüzleri, kalp göz, kıkırdama, esneme, Zzz,
  eğince bakma, yan yatınca uyuma, ters çevirince şaşırma, günün sözü, nefes egzersizi (Buton 2 çift tık), kutlama,
  sesli tepkiler, kendiliğinden cümleler, açılışta saate göre selam.
- Çevrimdışı mod: köprü/internet yoksa flash'taki hazır cümleler.

---

## 8. Doğrulama araçları

- **Köprü**: test_kopru.py (yukarıda). Canlı kontrol: `curl http://127.0.0.1:5000/ping`.
- **Robot seri portu**: 115200 baud, COM5. PowerShell ile basit okuma/yazma: `System.IO.Ports.SerialPort`
  (DTR/RTS kapalı, UTF-8). Bir satır gönderip (`/durum`) çıktıyı oku. Seri port tek programa açılır; yükleme öncesi kapat.
- **Uygulama**: `npx tsc --noEmit` (tip kontrolü), `npx expo lint` (varsa), mantık birimleri için Jest (`jest-expo`).
  Köprüsüz geliştirme için uygulamada "örnek veri modu" (sahte durum akışı) olsun — ekranlar robot olmadan da
  denenebilsin; üretimde kapalı.
- **Uçtan uca**: köprü açık + robot açık + telefon etkin noktada → uygulamada yüz robotla aynı durumu gösterir;
  "Sor" → robot düşünür ve sesli cevaplar → sohbet listesine düşer; ses kaydırıcısı → robotta `/durum` `ses=` değişir.

---

## 9. Bilinen tuzaklar

- Köprüyü sistem Python'uyla açma (`ModuleNotFoundError` → `openai=false`).
- PowerShell 5.1, BOM'suz UTF-8 `.ps1` dosyalarındaki Türkçe karakterleri bozar; betikleri BOM'lu UTF-8 yaz.
- Arduino `.ino` dosyasında **varsayılan parametreli fonksiyon** yazma (otomatik prototiplerle çakışır).
- `.ino` dosyası LF satır sonlu; düzenlerken satır sonlarını koru.
- OLED metinleri ASCII (köprü `ekran_temizle` ile çevirir); uygulama metinleri tam Türkçe olabilir.
- Laptop internete 5 GHz Wi-Fi ile bağlıyken etkin nokta 2,4 GHz'de: tek radyo iki bant arasında gidip gelir,
  ara sıra gecikme / `connection refused` görülür (yurt ağı). Ağ kaynaklı yavaşlığı kod hatası sanma.
- Expo Go ile telefondaki uygulama, laptoptaki Metro sunucusuna (8081) ulaşmalı: telefon etkin noktada olmalı,
  Güvenlik Duvarı Node'a izin vermeli. Gerekirse `npx expo start --lan` (tünel modu dış servis kullanır; kullanıcıya sormadan kullanma).
- `opencode` / başka kod asistanları da bu depoda çalışabilir; aynı dosyaları aynı anda iki araç düzenlemesin.

---

## 10. Belgeler

- `belgeler/referans/PITIRCIK_IS_DOSYASI.md` — ana şartname (çelişkide geçerli olan).
- `belgeler/CLAUDE_DEVIR_BAGLAMI.md` — tüm geçmiş, kabul testleri (T1–T15), çözülen sorunlar.
- `belgeler/README_TAKIM.md` — takım kılavuzu (kurulum, komutlar, sık sorunlar). Mobil uygulama bitince buraya
  "Mobil uygulama" bölümü eklenecek.
- `belgeler/DEMO_SENARYOSU.md` — 7–8 dakikalık demo. Uygulama bitince 1–2 adım eklenecek.
