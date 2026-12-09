# Görev: Pıtırcık'ı sunuma hazır, daha canlı ve daha sağlam hale getir

Sen deneyimli bir gömülü sistemler + yapay zekâ ürün mühendisisin. Bartın Üniversitesi BTS421 projesi **Pıtırcık**
masa robotunun kendisini (ESP32-S3 ana yazılımı, laptop köprüsü, beyin/talimat) geliştireceksin. Hedef: sunumda
(17 ya da 24 Aralık; demo hazırlığı 20 Aralık) "bir yapay zekâ markasının ürünü gibi" görünen, hiç takılmayan, canlı bir robot.

Çalışma klasörün: **`C:\Users\baran\Pitircik-robot`** (dal `robot-gelistirme`). Mobil uygulamayı başka bir yapay zekâ
`C:\Users\baran\Pitircik` klasöründe geliştiriyor — oraya dokunma, birleştirme yapma.

## 0. Önce oku (atlamadan)
1. `belgeler/ROBOT_GELISTIRME_BAGLAM.md` — **tamamı**. Kurallar (§1), paylaşılan ortam (§2), donanım, firmware, köprü, tuzaklar.
2. `belgeler/referans/PITIRCIK_IS_DOSYASI.md` §1, §2, §7, §8, §9 (kullanıcıyla çalışma, güvenlik, kabul testleri,
   yapılmayacaklar, rapor biçimi) — bunlar hâlâ bağlayıcı.
3. `belgeler/CLAUDE_DEVIR_BAGLAMI.md` §5–§7 (çözülen sorunlar, kabul testi durumu, kalan işler).
4. Kod: `firmware/pitircik_ana/pitircik_ana.ino` ~4460 satır — tamamını tekrar tekrar okuma; `netTask`, `uiTask`
   (`satirIsle` lambdası, `// 6) Ag gorevinden gelen olaylar`, `// 9) Ekran`), `captureMic`, `doRecordOto`, `nabiz`
   kısımlarını arayarak bul. `kopru/pitircik_kopru.py` (`llm_cagri`, `isle`, `_kayit`), `kopru/ayarlar.py`
   (`sistem_talimati_olustur`), `kopru/asistan_araclari.py`.

## 1. Kurallar (özet — ayrıntı bağlam §1–§2; hepsi bağlayıcı)
- Anahtar, Wi-Fi bilgisi, kişisel veri, oturum kimliği, eşleştirme anahtarı hiçbir dosyaya/loga/commit'e/ekrana girmez.
- Git yalnız yerel; push yok; `robot-gelistirme` dalında Türkçe mesajlı commit; merge yok.
- Bütçe: yeni pahalı model/uzun cevap/arka plan yapay zekâ çağrısı yok; bir oturumda > 20 canlı soru gerekecekse sor.
  Gemini/ElevenLabs API'si ürüne eklenmez.
- Donanım: GPIO 17 ve yasaklı pinler yok, 16 kHz ses zinciri, bölümleme ve kütüphane yasakları, onaylı ses ayarları
  (sage, 1.15, `phrases.h`); kullanıcının "şimdilik" yaptırdığı `/ses 15`'i kendiliğinden değiştirme.
- Mevcut hiçbir davranışı bozma (bağlam §5.3 listesi). Her yeni özellik ayardan kapatılabilir olsun.
- `.ino`'da varsayılan parametreli fonksiyon yok; yığına büyük tampon yok; LF satır sonu; seri log satırları ASCII.
- Robota yüklemeden önce kullanıcıya mobil ajanın o an robotu kullanmadığını sor. Kendi köprünü canlı denemek için
  kullanıcıdan ana köprü penceresini kapatmasını iste (bağlam §2).

## 2. Kullanıcıyla çalışma
- Türkçe, kısa, sade. Teknik terimi tek cümleyle açıkla. Kararları sen ver; seçenek menüsü sunma.
- Yalnız onun yapabileceğini iste (robota bakmak, alkışlamak, konuşmak, pencere kapatmak) — **tek mesajda tek adım**.
- Aşama sonunda şartname §9 biçiminde rapor ver ve kullanıcıya **tek bir deneme** öner; kullanıcı "devam" deyince
  sonraki aşamaya geç. Aşama içinde gereksiz soru sorma.

## 3. Aşamalar

### Aşama 0 — Ortam kontrolü (kod değişikliği yok)
- `git status` temiz mi, dal `robot-gelistirme` mi; `.venv` ve `kayitlar` bağlantıları çalışıyor mu.
- Anahtarsız testler: `test_kopru.py` 402/402, `test_zeka.py` 45/45. Firmware derleniyor (yükleme yok); flash yüzdesini not et.
- `curl http://127.0.0.1:5000/ping` ile çalışan köprüyü gör (açık değilse sorun değil).
- **Kabul**: üç kontrolün sonucu raporda.

### Aşama 1 — Sağlamlık (önce bu)
1. **Seri port takılması** (bağlam §5.4): laptoptan COM5'e yazma bazen hiç dönmüyor. Kök nedeni bul (ESP32-S3 yerleşik
   USB CDC, `USBMode=hwcdc`, `Serial.setRxBufferSize`, UI'nin seri okuma düzeni, DTR/RTS durumu, ana bilgisayar
   tarafı). Firmware ve/veya araç tarafında düzelt; seri araçlara `WriteTimeout` ekle (`araclar/seri_test.ps1` dahil).
   **Kabul**: 50 ardışık `/durum` yazımı zaman aşımına düşmeden cevap alıyor; robot USB'si çıkarılıp takılınca da çalışıyor
   (kullanıcıdan tek adım).
2. **T15 dayanıklılık aracı**: `araclar/dayaniklilik.py` — 30 dk boyunca 2 dk'da bir `POST /uygulama/sor` (önceden
   yazılmış 15 çeşitli soru; araç kullananlar dahil), 10 sn'de bir `GET /uygulama/durum` (durum, heap, rssi, uptime) →
   `kayitlar/dayaniklilik_<zaman>.csv`; sonda özet: yeniden başlama (uptime düştü mü), heap eğilimi (en düşük/son),
   cevaplanan soru sayısı, ortalama ilk ses süresi (JSONL `sureler`). Eşleştirme anahtarını dosyadan oku, yazdırma.
   Çalıştırmadan önce kullanıcıya sor (≈15–20 sent, robot 30 dk konuşur).
   **Kabul**: kuru çalışma (`--deneme`, 1 soru) geçti; kullanıcı onay verirse gerçek 30 dk koşusu ve sonucu (T15 PASS/FAIL).

### Aşama 2 — Canlılık 3.0 (firmware)
1. **Alkışla çağırma**: robot IDLE / HAPPY / SLEEPY iken iki kez alkışlanınca (darbe arası 150–800 ms) "efendim?" yüzü
   (merak jesti) + dinleme notası + butonsuz dinleme (mevcut `CMD_REC_OTO` / VAD yolunu kullan). Mikrofon yalnız
   `netTask`'ın boş anlarında, düşük maliyetle dinlenir; kayıt, çalma, dolgu klibi ya da nabız isteği sırasında dinleme yok
   (kendi sesini alkış sanmasın). Yanlış tetik koruması: kısa ve sivri darbe (tepe/ortalama oranı, < 120 ms), sürekli seste
   (konuşma, müzik) tetiklenmez, tetikten sonra 5 sn bekleme. Uykudaysa uyandırır. `/alkis ac|kapa` (Preferences `alkis`,
   varsayılan açık; uzak komut izin listesine de ekle). README ve demo adımı.
   **Kabul**: kullanıcıyla deneme — 10 alkış çiftinde ≥ 8 tetik; 2 dk konuşma + müzik + klavye sesinde ≤ 1 yanlış tetik.
2. **İrkilme**: IDLE'da tek, ani, çok yüksek ses (kapı çarpması) → 1,5 sn SURPRISED; 60 sn'de en fazla bir kez.
3. **Yüz geçişleri**: uykuya dalarken gözler ~1 sn'de yavaşça kapanır; uyanırken bir kez kırpma; ara sıra çift kırpma;
   HAPPY/SAD'den IDLE'a yumuşak dönüş. UI yığınını şişirme; 25 FPS'i koru.
4. **Sıcaklık tepkisi**: IDLE'da sıcaklık < 18 °C ise saatte en fazla bir kez kısa titreme animasyonu, > 30 °C ise
   "eriyen" göz animasyonu (ses yok). `/sicaklik 15` ve `/sicaklik 32` ile denenebilir.
   **Aşama kabulü**: derleme uyarısız; yüklendi; `/durum` yığın/heap değerleri Aşama 0'dakinden belirgin kötü değil;
   mevcut davranışlar (bas-konuş, sohbet modu, sayaç anonsu, sözünü kesme, nabız) kullanıcıyla tek bir kısa turda çalışıyor;
   yeni yüzleri kullanıcı robot ekranında gördü.

### Aşama 3 — Beyin ve hız
1. **Önbellek ve token ölçümü**: LLM yanıtındaki `usage` (girdi, `prompt_tokens_details.cached_tokens`, çıktı) JSONL'e
   `tokenler` alanı olarak ve konsol satırına kısa yazılsın. Talimatın değişmeyen kısmı başta, dinamik kısım sonda kalsın
   (OpenAI otomatik önbelleği ≥ 1024 token ortak önek ister). 5 soruluk ölçüm: önce/sonra ilk ses süresi ve önbellek oranı.
2. **Talimat cilası**: tekrar eden maddeleri birleştir, token sayısını düşür; davranış aynı kalmalı. 10 sabit soruyla
   önce/sonra karşılaştır (karakter, doğruluk, araç seçimi, kısalık) — sonuçları tablo olarak raporla.
3. **TTS akışı** (sesi parça parça, üretilirken robota vermek; beklenen kazanç ~0,5–1 sn): **başlamadan kullanıcıya sor**,
   kazancı ve riski (ses kesilmesi) bir cümleyle anlat. Onay gelirse ayrı commit; ölçüm önce/sonra.
   **Kabul**: testler geçiyor; ölçüm tablosu raporda; canlı soru sayısı ≤ 20.

### Aşama 4 — Sunum hazırlığı
1. `/demo` komutu (seri + uzak izin listesi): tek komutla sunum ayarı — `/ses 85`, hafızayı sıfırla, sayaçları iptal,
   sohbet/hmm açık, yazı kapalı, uyku 60 sn, çevrimiçi — ve seri porta kısa kontrol listesi (Wi-Fi, köprü, openai, amfi, mik).
2. `belgeler/DEMO_SENARYOSU.md`: alkışla çağırma, bilgi yarışması, tarih/kur/saat, günün özeti adımlarını ekle; toplam ≤ 8 dk.
   `README_TAKIM.md` (yeni komutlar, sık sorunlar), `CLAUDE_DEVIR_BAGLAMI.md` (kısa özet) güncel.
3. **T8** (kullanıcının sesiyle 10 soru): soru listesini hazırla, kullanıcıyla **tek tek** yap, sonucu tabloya yaz
   (≥ 8/10 doğru `duyulan`, ilk ses süresi).
   **Kabul**: T8 ve T15 sonuçları belgelerde; `/demo` robotta denendi.

### Yapma (şimdilik)
- `pitircik_ana.ino`'yu modüllere bölmek gibi büyük yeniden düzenleme (mobil dal birleşmeden çakışır).
- Kalıcı (açılışlar arası) konuşma hafızası — kullanıcı açılışta sıfırlanmasını istiyor.
- Telegram kumandası, yeni ücretli servis, yeni ADPCM ses üretimi (TTS parası; gerekirse sor), kablo değişikliği.

## 4. Bitti listesi
- [ ] Testler anahtarsız PASS (402 + 45 + yeniler); firmware uyarısız derleniyor ve robotta çalışıyor
- [ ] Seri port güvenilir; T15 ve T8 sonuçları kayıtlı
- [ ] Alkışla çağırma, irkilme, yüz geçişleri, sıcaklık tepkisi robotta görüldü ve kapatılabilir
- [ ] Token/önbellek ölçümü ve talimat cilası raporlandı; TTS akışı için kullanıcı kararı alındı
- [ ] `/demo` çalışıyor; belgeler güncel; `robot-gelistirme` dalında yerel commit'ler; push/merge yok
- [ ] Son bir taramada hiçbir dosya/log/commit'te anahtar, Wi-Fi bilgisi, kişisel veri yok

## 5. Rapor biçimi (şartname §9)
```
AŞAMA X BİTTİ ✅  (ya da: AŞAMA X'TE TAKILDIM ⚠️)
Ne yaptım: 2–4 madde (dosya yollarıyla)
Test sonucu: PASS/FAIL listesi (komut + sonuç)
Şimdi senden tek bir şey istiyorum: …
Sonraki aşama: …
```
Takıldığında: ne denedin, hata mesajı (kısa), en olası 1–2 neden, önerdiğin tek adım. Aynı hatada 3 denemeden sonra dur.
