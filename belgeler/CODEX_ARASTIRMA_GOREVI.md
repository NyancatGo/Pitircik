# Codex görevi: Pıtırcık'a eklenebilecekleri araştır (yalnız araştırma)

**Önce oku:** `belgeler/CODEX_BAGLAM_10_ARALIK.md` (güncel durum), sonra `README.md`, `belgeler/README_TAKIM.md`,
`belgeler/ROBOT_GELISTIRME_BAGLAM.md` §1 (kurallar). Proje klasörü: `C:\Users\Public\Desktop\GitHub\Pitircik`.

## Amaç

Pıtırcık şu an çalışıyor ve kullanıcı memnun. Sunum **24 Aralık 2026** (bugün 10 Aralık, ~2 hafta). Proje üzerine
**gerçekten değer katacak** eklemeleri araştır, her birini bu projenin kısıtlarıyla değerlendir ve sıralı bir rapor yaz.
Kullanıcı rapordan seçim yapacak; uygulama ayrı bir görevde olacak.

## Bu görevde YAPMA

- Firmware, köprü ya da mobil kodu **değiştirme**. Tek çıktın rapor dosyası (gerekirse `belgeler/` altında küçük ek).
- Robota dokunma: **COM5'i açma**, firmware yükleme (robot şu an canlı ve ayarlı; seri portu açmak onu yeniden başlatabilir).
- Çalışan köprüyü durdurma/yeniden başlatma; 5000 portunda ikinci köprü açma.
- **OpenAI'ye canlı istek atma** (kredi az). Gecikme/token tahminini koddan, `kayitlar\sorular_*.jsonl` içindeki
  `sureler` alanlarından ve OpenAI fiyat sayfalarından yap. Konuşma içeriklerini rapora kopyalama (kişisel).
- Yeni paket kurma, internete bir şey yükleme, `git push`. Commit yalnız yerel ve yalnız rapor için.
- Anahtar/şifre/kişisel veri yazdırma (bağlam belgesi §6).

Web'de belge ve kaynak okuyabilirsin (Espressif, OpenAI, Arduino, Tailscale, Expo belgeleri vb.). Kullandığın her
dış bilgi için raporda bağlantı ver.

## Önce envanter çıkar (tekrar önermemek için)

Kodu tara ve mevcut özelliklerin kısa listesini rapora koy: 23 asistan aracı (`kopru/asistan_araclari.py`), seri
komutlar (`/yardim` metni, `pitircik_ana.ino`), yüzler (`ifadeler.h`), oyunlar, alkış, sohbet modu, sayaçlar, gece modu,
melodiler, mobil uygulama ekranları (`mobil/`). Zaten var olan bir şeyi "yeni" diye önerme; varsa iyileştirmesini öner.

## Araştırılacak başlıklar (en az bunlar; başka iyi fikrin varsa ekle)

1. **Gecikme (T8 hedefi: ilk ses ≤ 4 sn).** Soru başına ~8.200 giriş token'ı nereden geliyor (talimat, 23 araç şeması,
   10 tur hafıza)? Araç alt kümesi seçimi, şema kısaltma, hafıza kırpma, önbellek isabeti; STT modeli/akışlı TTS;
   ilk cümleyi erken seslendirme. Her öneri için beklenen kazanç (sn) ve kalite riski.
2. **Kalıcı alarm/hatırlatıcı.** Robot yeniden başlayınca silinmesin: köprüde saklama (`kayitlar\`) + nabızla teslim mi,
   robotta Preferences + köprü saati mi? Tekrarlayan alarm (her gün 08:00). Robot kapalıyken zamanı gelen alarm ne olur?
3. **Ağ dayanıklılığı.** Laptop hem yurt Wi-Fi'si hem etkin nokta (tek radyo) → nabız bazen `HTTP -1`. Sunum salonu için
   seçenekler: kablolu internet, telefondan USB internet, telefon etkin noktası, ayrı mini yönlendirici. ESP32-S3 yalnız
   2,4 GHz. Her seçeneğin kurulum adımı ve riski.
4. **Kablosuz firmware güncelleme (OTA).** Bölüm tablosunda iki OTA yuvası var (`ciktilar/firmware/partitions.csv`).
   ArduinoOTA ya da köprüden HTTP OTA; güvenlik (parola/imza, yalnız etkin nokta ağı); flash/RAM etkisi; demoya değer mi?
5. **Uyandırma kelimesi (butonsuz).** ESP-SR WakeNet ESP32-S3'te mümkün mü, Türkçe/özel kelime, model bölümü ihtiyacı
   (bölüm tablosu değişikliği, flash %82), CPU/RAM; alternatifler. 24 Aralık'a gerçekçi mi? Dürüst ol.
6. **Mobil uygulama eklemeleri.** Alarm listesi/kurma, şarkı/dans düğmeleri, gece modu anahtarı, konuşma geçmişi,
   bildirim (robot alarmı çaldı vb.). Hangisi yeni APK gerektirir, hangisi yalnız köprü ucu ister?
7. **Sunumda etki yaratacak küçük şeyler.** Yeni yüz/animasyon, MPU6050 hareketleri (sallama, eğme ile evet/hayır oyunu),
   bilmece/kısa sınav oyunu, "kendini tanıt" sahnesi, ders konusu (BTS421) ile ilgili gösteri. Her biri için tahmini süre.
8. **Güvenlik ve maliyet.** `/robot/nabiz` kimlik doğrulamasız (paylaşılan gizli anahtar önerisi, Preferences'ta);
   günlük harcama/token göstergesi (uygulamada ya da `/durum`'da); OpenAI fiyatları ile soru başı maliyet tahmini.
9. **Yedek ses.** OpenAI sesi çökerse Windows'ta yalnız erkek Türkçe ses (Tolga) var, Edge (Emel, kadın) yavaş olabilir.
   Ücretsiz ve çevrimdışı Türkçe kadın sesi seçenekleri (ör. Piper modelleri, Windows dil paketi sesleri): kalite,
   gecikme, lisans, kurulum boyutu.

## Her öneri için değerlendir

| Alan | Açıklama |
|---|---|
| Ne | 1–2 cümle |
| Neden | kullanıcıya/sunuma değeri |
| Nereye dokunur | firmware / köprü / mobil (APK gerekir mi?) |
| İş | tahmini saat (bu kod tabanına bakarak) |
| Risk | neyi bozabilir, sunuma yakın yapmak güvenli mi |
| Maliyet | OpenAI token/₺ etkisi; ücretsiz mi |
| Kaynak etkisi | flash (%82'den kaça), RAM, CPU, ağ |
| Kurallar | pin, ses formatı, bütçe, gizlilik kurallarına uyuyor mu; uymuyorsa neden elendi |
| Test | nasıl doğrulanır (birim test + robotta adım) |

## Çıktı

`belgeler/CODEX_ARASTIRMA_RAPORU.md` — Türkçe, sade, kısa cümleler:

1. **Özet** (en fazla 10 satır): ilk yapılması gerekenler.
2. **Mevcut özellik envanteri** (kısa).
3. **Öneriler tablosu** (hepsi, puanla: değer × kolaylık ÷ risk).
4. **24 Aralık'a kadar önerilen ilk 3–5 iş**, her biri için uygulama planı: dosyalar, fonksiyonlar, adımlar, testler.
5. **Sunumdan sonraya** bırakılacaklar.
6. **Yapılmaması gerekenler** ve nedenleri (kurallara aykırı, riskli, pahalı).
7. **Kaynaklar** (bağlantılar).

Bitince raporu yerel olarak commit et (`git add belgeler/CODEX_ARASTIRMA_RAPORU.md`; Türkçe mesaj). Kod dosyalarını
değiştirmediğini `git status` ile doğrula.
