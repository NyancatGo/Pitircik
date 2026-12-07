# Pıtırcık — Takım Kılavuzu

Pıtırcık, masada duran sesli yapay zekâ robotudur (BTS421). Bu kılavuz yazılımı kurmayı, başlatmayı ve sık sorunları anlatır.

## 1. Nasıl çalışır (sunum notları)

- **Mimari:** ESP32-S3 (gözler, sensörler, bulanık mantık, ses kaydı ve çalma) + laptop köprüsü (OpenAI: ses→yazı, cevap, yazı→ses). Köprü ESP32'yi API anahtarından ve ağır işten kurtarır; **anahtar laptopta, Windows ortam değişkeninde kalır.**
- **Neden 16 kHz?** Amfi ve mikrofon zinciri 16 kHz'de; OpenAI TTS 24 kHz verir, köprü 16 kHz'e çevirir.
- **İnternet giderse?** Pıtırcık susmaz: flash'taki hazır cümlelerle çevrimdışı konuşur.
- **Bulanık mantık:** eFLL ile Mamdani + centroid; 3 girdi (sevilme, sallanma, ilgisizlik), 2 çıktı (mutluluk, enerji), 12 kural. MOD ekranında hangi kuralların ateşlendiği canlı görünür.
- **Neden amfi ayrı kablodan?** Hoparlör akımı kartın USB hattından geçmesin, Wi-Fi akım tepeleriyle birleşip kartı resetlemesin diye.

```
Mikrofon ─► ESP32 ──(Wi-Fi, HTTP)──► Laptop köprüsü ──► OpenAI (yazı → cevap → ses)
  Hoparlör ◄─ ESP32 ◄──────── 16 kHz ses + ekran metni + duygu ◄───┘
  İnternet/köprü yoksa: ESP32 kendi flash'ındaki hazır cümleyi söyler (çevrimdışı)
```

## 2. İlk kurulum (bir kez)

1. **OpenAI anahtarını ortam değişkeni olarak ekle** (anahtarı asla sohbete, dosyaya ya da koda yazma):
   Windows'ta *Başlat → "Hesabınız için ortam değişkenlerini düzenleyin"* → *Yeni* → Ad: `OPENAI_API_KEY`, Değer: anahtarın → Tamam. Sonra açık programları (Antigravity, terminal) kapatıp yeniden aç.
2. Köprü paketleri `C:\Users\baran\Pitircik\.venv` içinde kurulu. Yeniden kurmak gerekirse:
   `.venv\Scripts\python.exe -m pip install -r kopru\requirements.txt`
3. (İsteğe bağlı, Edge-TTS yedeği için) `ffmpeg` kurulu olmalı: `winget install Gyan.FFmpeg`.

## 3. Köprüyü başlatma

`kopru\kopru_baslat.bat` dosyasına çift tıkla. Pencerede şunu görürsün:

```
OPENAI_API_KEY: VAR
KOPRU HAZIR -> http://192.168.x.x:5000   <- varsayilan ag (buyuk ihtimalle Wi-Fi)
```

- Windows Güvenlik Duvarı ilk seferde sorarsa **"İzin ver" (özel ağ)** de.
- Pencere açık kaldığı sürece köprü çalışır. Her soru tek satır olarak yazılır (STT / LLM / TTS süreleri).
- Anahtar yoksa köprü yine açılır, ama `/ask` istekleri `503` döner ve Pıtırcık çevrimdışı konuşur.
- Soru-cevap günlüğü: `kayitlar\sorular_YYYY-MM-DD.jsonl` (ses saklanmaz).
- Günlük sınır 300 istek (bütçe koruması). Testte: `PITIRCIK_GUNLUK_SINIR=2` ortam değişkeni.

## 4. Pıtırcık'a Wi-Fi ve köprü adresini girme

Kartı USB ile bağla, Arduino/seri monitörü aç (**115200**, satır sonu "Yeni satır"). **Telefon hotspot'u (2,4 GHz) kullan; eduroam olmaz.** Laptop ve Pıtırcık aynı hotspot'ta olmalı.

```
/ssid <wifi adi>
/sifre <wifi sifresi>
/kopru <laptopun IP'si>      (köprü penceresinde yazan adres)
/baglan
```

Bilgiler kartta saklanır (kaynak kodda yok). Şifre seri porta geri yazdırılmaz. Wi-Fi bağlanamazsa Pıtırcık çevrimdışı açılır ve 30 sn'de bir yeniden dener.

## 5. Seri komutlar

| Komut | İş |
|---|---|
| `/ssid <ad>` | Wi-Fi adı (boşluk içerebilir) |
| `/sifre <şifre>` | Wi-Fi şifresi (geri yazdırılmaz) |
| `/kopru <ip>` | Köprü IP'si |
| `/baglan` | Wi-Fi'ye yeniden bağlan + köprüye `/ping` |
| `/sor <metin>` | Yazılı soru (mikrofonsuz test) |
| `/ses <0-100>` | Ses seviyesi (varsayılan 50) |
| `/cevrimdisi`, `/cevrimici` | Çevrimdışı modu zorla / kapat |
| `/durum` | Yüz, M/E/S/H/I, kurallar, sıcaklık, Wi-Fi, IP, köprü, PSRAM/heap boş alanı, yığın |
| `/bulanik S H I` | Bulanık mantığı elle dene (örn. `/bulanik 8 0 5`) |
| `/sicaklik [C\|sensor]` | Yapay zekâya giden sıcaklığı elle ver / sensöre dön |
| `/yuz <ad>` | happy, sad, surprised, dizzy, listening, thinking, sleepy, idle |
| `/uyku <sn>` | Uykuya geçme süresi (demo için `/uyku 20`) |
| `/mik <8-20>` | Mikrofon kazancı (küçük sayı = daha yüksek ses; varsayılan 14) |
| `/yardim` | Komut listesi |

## 6. Kullanım (robot üzerinde)

- **Buton 1 (basılı tut):** konuş, bırakınca cevap gelir. 0,5 sn'den kısa basma yok sayılır, en fazla 6 sn kaydedilir.
- **Dokunma sensörü:** HAPPY + "bi-bip". **Sallama:** DIZZY + "vuuu". Konuşma/düşünme sırasında ikisi de yok sayılır.
- **Buton 2:** 4 sn MOD ekranı (mutluluk, enerji, girdiler, ateşlenen kurallar).
- 60 sn ilgisizlik → SLEEPY (herhangi bir etkileşim uyandırır).

## 7. Çevrimdışı cümleleri yeniden üretme (`phrases.h`)

Köprüyle aynı ses için (OPENAI_API_KEY gerekir):

```
.venv\Scripts\python.exe araclar\pitircik_cumleler.py --openai --text araclar\cumleler.txt --out firmware\pitircik_ana\phrases.h
```

Anahtarsız yedek: `--edge` (Edge-TTS + ffmpeg). Üretimden sonra firmware'i yeniden derleyip yükle:

```
arduino-cli compile --fqbn esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc firmware\pitircik_ana
arduino-cli upload -p COM5 --fqbn esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc firmware\pitircik_ana
```

Cümle sırası `cumleler.txt`'te: 0–6 çevrimdışı (ekran metniyle aynı sırada), 7 açılış, 8 "duyamadım".

## 8. Sık sorunlar

| Sorun | Çözüm |
|---|---|
| Köprü IP'si değişti | Köprü penceresindeki yeni IP'yi `/kopru <ip>` ile gir, `/baglan` |
| Pıtırcık köprüye ulaşamıyor | Telefon tarayıcısından `http://<laptop-ip>:5000/ping` aç. Açılmıyorsa Güvenlik Duvarı'nda Python'a **özel ağ** izni ver; ikisi aynı hotspot'ta mı bak |
| Hep çevrimdışı cümle söylüyor | `/durum`: WiFi=OK, Kopru=OK, openai=var olmalı. `OPENAI_API_KEY` yoksa köprü 503 verir (ortam değişkenini ekleyip köprüyü yeniden başlat) |
| Ses yok / cızırtı | Amfinin USB kablosu **USB-A → Type-C** mi, GND jumper'ı takılı mı, önce amfi sonra kart takılmış mı? `/ses 70` dene |
| Beni yanlış duyuyor | `/mik 13` (daha yüksek kazanç) ya da `/mik 15` (daha düşük); seri çıktıda `[Kayit]` tepe/RMS değerlerine bak (tepe ≈ −6 dBFS iyi) |
| COM portu değişti | `arduino-cli board list` ile yeni portu bul, `upload -p COMx` yaz |
| "PSRAM yok" mesajı | Arduino IDE'de Araçlar → PSRAM = **OPI PSRAM** |
| Ekran bozuk | `Wire.setClock(400000)` satırını `200000` yap |

## 9. Demo günü kontrol listesi

1. Telefon hotspot'u **2,4 GHz** açık; laptop ve Pıtırcık aynı ağda.
2. `kopru_baslat.bat` çalıştır, `OPENAI_API_KEY: VAR` yazdığını gör.
3. IP değiştiyse `/kopru <yeni ip>` + `/baglan`.
4. Telefon tarayıcısından `/ping` testi; Güvenlik Duvarı izni.
5. Amfinin ayrı USB kablosu takılı (önce amfi, sonra kart).
6. Demodan önce bir kez `/cevrimdisi` + soru dene, sonra `/cevrimici`.
7. Yedek: sorun olursa `/cevrimdisi` ile devam et; Pıtırcık hazır cümlelerle konuşur.

## 10. Güvenlik notları

- API anahtarı yalnızca `OPENAI_API_KEY` ortam değişkenindedir; kodda, günlükte, seri çıktıda yoktur. Anahtarı sohbete yapıştırma — yapıştırdıysan OpenAI panelinden yenile.
- Hiçbir şeyi herkese açık bir yere yükleme (`.gitignore`: `*.log`, `kayitlar/`, `.venv/`).
- Bütçe: günlük 300 istek sınırı, kayıt en fazla 6 sn, cevap ~25 kelime.
