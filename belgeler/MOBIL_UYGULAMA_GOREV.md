# Görev: Pıtırcık Mobil Uygulaması

Sen deneyimli bir mobil + gömülü sistemler mühendisisin. `C:\Users\baran\Pitircik` deposundaki **Pıtırcık** sesli
yapay zekâ masa robotu için, bir yapay zekâ markasının elinden çıkmış gibi görünen, sade, canlı ve güvenilir bir
**mobil uygulama** geliştireceksin. Uygulama telefondan robotu canlı izler (yüzü, ruh hâli, durumu), ona yazılı soru
sordurur, söyletir, sayaç/Pomodoro kurar, yapılacaklar listesini yönetir ve ayarlarını değiştirir.

## 0. Önce oku (atlamadan)
1. `belgeler/MOBIL_UYGULAMA_BAGLAM.md` — **tamamı**. Mimari kararlar, API taslağı, kesin kurallar, tuzaklar orada.
2. `kopru/pitircik_kopru.py` (özellikle `ruh_hali_oku`, `zamanlayici_oku`, `jsonl_yaz`, `_ag_kapisi`, uç noktalar),
   `kopru/asistan_araclari.py` (sayaç ve yapılacaklar fonksiyonları), `kopru/ayarlar.py` (ilk 120 satır),
   `kopru/test_kopru.py` (test tarzı: `kontrol()`, `app.test_client()`, `SahteOpenAI`).
3. `firmware/pitircik_ana/pitircik_ana.ino` içinde: `netTask`, `uiTask` (özellikle `// 5) Seri port` ayrıştırıcısı ve
   `// 6) Ag gorevinden gelen olaylar`), `eylemleriIsle`, `addCommonHeaders`, `bridgeAsk`, `doSoyle`, `printStatus`.
   Dosya ~4000 satır: tamamını tekrar tekrar okuma, ilgili fonksiyonları ara (grep) ve parça parça oku.

Belge ile kod çelişirse **kod doğrudur**; çelişkiyi raporunda belirt.

## 1. Kurallar (kısaca — ayrıntısı bağlam dosyası §1'de; hepsi bağlayıcı)
- `OPENAI_API_KEY` hiçbir yere yazılmaz, uygulamaya gitmez; sadece "var/yok" denir. Anahtarı kullanıcıdan isteme.
- Wi-Fi bilgileri, kişisel veriler, oturum kimliği hiçbir dosyaya/loga/commit'e/uygulama ekranına girmez.
- Git yalnız yerel: **push yok**, uzak depo ekleme yok. Expo/EAS hesabı, mağaza, bulut derleme, tünel modu, herhangi
  bir dış servise yükleme **kullanıcıya sormadan yok**.
- Yeni OpenAI çağrısı / pahalı model / arka planda kendiliğinden çalışan yapay zekâ özelliği **yok**. Uygulamadan gelen
  soru robotun mevcut `/sor` → `/ask_text` yolunu kullanır.
- ESP32: GPIO 17 ve yasaklı pinler, 16 kHz ses zinciri, bölümleme, kütüphane yasakları, onaylı ses ayarı (sage, 1.15,
  `/ses 85`, `phrases.h`) — dokunma. Kablo değişikliği isteme.
- Köprünün izinli ağ kapısını gevşetme. Uygulama uç noktaları ayrıca eşleştirme anahtarı ister.
- Mevcut davranışları bozma: bas-konuş, sohbet modu, sayaç anonsları, çevrimdışı mod, sözünü kesme, jestler, oyunlar.
- `.ino`'da varsayılan parametreli fonksiyon yazma; satır sonlarını (LF) koru; yığına büyük tampon koyma.

## 2. Kullanıcıyla çalışma
- Kullanıcı Baran: Türkçe konuş, kısa ve sade yaz, teknik terimi tek cümleyle açıkla. Elektronikte yeni.
- **Tasarım ve özellik kararlarını sen ver**, ona seçenek menüsü sunma. Yalnızca onun yapabileceği şeyleri iste
  (telefona Expo Go kurmak, telefonu etkin noktaya bağlamak, QR okutmak, Güvenlik Duvarı'nda "İzin ver" demek,
  robota bakıp ne gördüğünü söylemek). Fiziksel isteklerde **tek mesajda tek adım**.
- Telefonun iPhone mu Android mi olduğunu bilmiyoruz: iki platformda da çalışacak şekilde yaz; Expo Go aşamasına
  gelince kullanıcıya hangi telefonu kullandığını sor.
- Sen de ücretli bir model olabilirsin: dosyaları dar aralıklarla oku, aynı büyük dosyayı tekrar tekrar baştan okuma.

## 3. Çalışma düzeni
- Başlamadan: `git status` temiz mi bak (değilse dokunmadan kullanıcıya söyle). Mevcut daldan **`mobil-uygulama`**
  adında yeni yerel dal aç. Git kimliği depoda ayarlı (`pitircik@localhost`); değiştirme.
- Her faz sonunda: testler geçiyor → Türkçe mesajlı yerel commit. Kırık kodu commit'leme.
- Bilinmeyen bir şeyi varsayma; kodda ara, ölç, dene.

## 4. Fazlar ve kabul ölçütleri

### Faz 1 — Köprü: uygulama ve nabız API'si
Bağlam §6.2'deki tasarımı uygula (yeni `kopru/uygulama_api.py` Blueprint, `pitircik_kopru.py`'de kayıt).
- `POST /robot/nabiz`, `GET /uygulama/durum`, `GET /uygulama/sohbet`, `POST /uygulama/sor`, `POST /uygulama/soyle`,
  `POST /uygulama/komut` (izin listesi), `POST /uygulama/sayac`, `POST /uygulama/oyun`,
  `GET/POST/DELETE /uygulama/yapilacaklar`, `GET /uygulama/istatistik`, `GET /uygulama/eslestir` (yalnız 127.0.0.1),
  `POST /uygulama/anahtar_yenile` (yalnız 127.0.0.1).
- Eşleştirme anahtarı `kayitlar/uygulama_anahtari.txt`'de; `hmac.compare_digest`; anahtar loga/konsola yazılmaz.
- Komut kuyruğu: en fazla 16 öğe, öğe ömrü 30 sn, nabız başına en fazla 4 komut + 4 eylem; kilitli (thread-safe).
- Girdi doğrulama: metinlerde denetim karakteri / satır sonu temizliği, uzunluk tavanları, sayı aralıkları; izin
  listesi dışındaki komut 400. Sayaç kuralları mevcut araçlarla aynı (dakika 1–180, `SAYAC_MAX`, metin ≤ 180).
- Yeni bağımlılık eklersen `requirements.txt`'e yaz ve `.venv`'e kur; dış servise istek atan paket olmasın.
- **Kabul**: `test_kopru.py`'ye yeni uç noktaların testleri eklendi (anahtarsız/yanlış anahtar 401, izin listesi,
  kuyruk ömrü ve sınırı, nabız → durum → komut akışı, yapılacaklar eşzamanlılık, istatistik, eşleştirme yalnız
  yerelden). Anahtarsız ortamda **tüm testler PASS** (şu an 321/321 + yenileri).

### Faz 2 — Robot: nabız ve uzaktan komut
Bağlam §6.1'i uygula.
- `netTask`: boştayken 2 sn'de bir `POST /robot/nabiz` (köprü yoksa / çevrimdışıysa 10 sn); durum değişince erken nabız.
  Kısa zaman aşımı (bağlantı ≤ 800 ms, toplam ≤ 1500 ms). `http.end()` her yolda.
- Cevaptaki `komutlar` → yeni `qUzak` kuyruğu → `uiTask` ayrıştırıcısı (lambda ile ortak gövde) + **izin listesi**
  (`/ssid`, `/sifre`, `/kopru`, `/tx`, `/proto`, `/mik`, `/mikolc` reddedilir). `eylemler` → `eylemleriIsle(d, true)`.
- Yeni seri komutlar: `/soyle <metin>`, `/nefes`. `printHelp()` ve `README_TAKIM.md` komut tablosu güncellenir.
- **Kabul**: `arduino-cli compile` hatasız ve uyarısız; flash kullanımı raporlandı. COM5 varsa yükle ve canlı doğrula:
  seri portta nabız logu (sade, saniyede bir satırı geçmeyen), köprüde `GET /uygulama/durum` robotun gerçek durumunu
  gösteriyor, `POST /uygulama/komut {"ad":"ses","deger":80}` sonrası `/durum`'da `ses=80` (sonra 85'e geri al),
  `/uygulama/sor` → robot düşünüp sesli cevaplıyor. Bas-konuş ve sohbet modu hâlâ çalışıyor (kullanıcıdan tek bir sesli
  deneme iste). `/durum`'da yığın/heap değerleri §4.1'dekilerden belirgin kötü değil.

### Faz 3 — Uygulama iskeleti, bağlantı ve canlı yüz
- `mobil/` altında Expo + TypeScript + Expo Router projesi (bağlam §6.3). `.gitignore` güncel.
- Bağlantı katmanı: tipli API istemcisi (zaman aşımı, yeniden deneme, hata türleri), `expo-secure-store`'da anahtar,
  QR ile eşleştirme (`pitircik://eslestir?adres=...&anahtar=...`) + elle giriş, bağlantı testi.
- Ana ekran: SVG + Reanimated ile robot yüzü (bağlam §4.2 görsel dili, tüm durumlar + konuşan ağız + göz kırpma),
  durum yazısı, mutluluk/enerji halkaları, bağlantı rozetleri, açık sayaçlar.
- Örnek veri modu (köprüsüz; ekranları denemek için; üretimde kapalı).
- **Kabul**: `npx tsc --noEmit` hatasız; lint temiz; mantık için Jest testleri (API istemcisi, sayaç ayrıştırma
  `X-Zamanlayici` biçimi, durum → yüz eşlemesi) geçiyor; örnek veri modunda tüm yüz durumları görülebiliyor.

### Faz 4 — Sohbet, Asistan, Ayarlar
- Bağlam §6.4'teki sekmelerin hepsi; meşgul/çevrimdışı/günlük sınır durumları; iyimser güncelleme + nabızla doğrulama.
- Sohbet: gönder → robot konuşur → cevap listeye düşer (sohbet sürümü ile yenileme).
- Asistan: sayaç/Pomodoro formları, canlı geri sayım, iptal; yapılacaklar ekle/sil (robotla aynı liste).
- Ayarlar: tüm anahtarlar, ses kaydırıcısı (85 "önerilen"), hafızayı sıfırla (onaylı), istatistik ve 1 saatlik grafik.
- **Kabul**: her ekran örnek veri modunda ve gerçek köprüyle çalışıyor; hiçbir ağ hatası uygulamayı çökertmiyor.

### Faz 5 — Cila (marka seviyesi)
- Akıcı geçişler, yüz animasyonlarının robotla uyumu, dokunsal geri bildirim, boş/hata ekranları, koyu/açık tema,
  büyük yazı tipi desteği, ekran okuyucu etiketleri (Türkçe), uygulama simgesi ve açılış ekranı (siyah zemin, beyaz
  yuvarlak gözler, sarı vurgu). Pil dostu: arka planda sorgu durur.
- **Kabul**: tip kontrolü + testler geçiyor; uygulama soğuk açılışı ve ekran geçişleri takılmıyor (Expo Go'da gözle).

### Faz 6 — Uçtan uca deneme ve belgeler
- Kullanıcıyla Expo Go üzerinden canlı deneme (tek tek adımlar): eşleştir → canlı yüz robotla aynı → Sor → robot konuşur
  → sohbet listesinde → ses ayarı → robotta değişir → sayaç kur → robotta geri sayım → yapılacaklara madde ekle.
- `README_TAKIM.md`'ye "Mobil uygulama" bölümü (kurulum: Expo Go, `cd mobil && npx expo start --lan`, eşleştirme,
  sık sorunlar: telefon etkin noktada değil, Güvenlik Duvarı, Expo Go sürüm uyumu). `DEMO_SENARYOSU.md`'ye 1–2 adım.
  `CLAUDE_DEVIR_BAGLAMI.md`'ye kısa özet. `mobil/README.md` (geliştirici notları).
- **Kabul**: kullanıcı en az şu üçünü kendi telefonunda gördü: canlı yüz, uygulamadan sorulan soruya robotun sesli
  cevabı, uygulamadan değiştirilen ses seviyesi.

## 5. Bitti sayılması için
- [ ] Tüm köprü testleri PASS (anahtarsız), yeni uç noktaların testleri dahil
- [ ] Firmware derleniyor, robota yüklendi, nabız ve uzaktan komut canlı doğrulandı; eski özellikler bozulmadı
- [ ] `mobil/` tip kontrolü, lint, Jest temiz; örnek veri modu çalışıyor
- [ ] Kullanıcı telefonda uçtan uca denedi (Faz 6 kabulü)
- [ ] Belgeler güncel; `mobil-uygulama` dalında Türkçe mesajlı yerel commit'ler; push yok
- [ ] Hiçbir dosyada/logda anahtar, Wi-Fi bilgisi, oturum kimliği, kişisel veri yok (son bir `git diff` taraması yap)

## 6. Rapor biçimi (her fazın sonunda ve en sonda, Türkçe, kısa)
1. Ne yapıldı (madde madde, dosya yollarıyla)
2. Nasıl doğrulandı (komut + sonuç: "321/321 PASS", "derleme %83", "telefonda görüldü" …)
3. Doğrulanamayan / yarım kalan ne var, neden
4. Kullanıcının yapması gereken tek sonraki adım (varsa)

Sorun çıkarsa kök nedeni bul; deneme-yanılmayla geçiştirme, kuralları esnetme. Takılırsan ne denediğini ve
neyi gördüğünü raporla.
