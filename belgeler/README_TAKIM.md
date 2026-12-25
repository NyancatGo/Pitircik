# Pıtırcık — Takım Kılavuzu

Pıtırcık, masada duran sesli yapay zekâ robotudur (BTS421). Bu kılavuz yazılımı kurmayı, başlatmayı ve sık sorunları anlatır.

## 1. Nasıl çalışır (sunum notları)

- **Mimari:** ESP32-S3 (gözler, sensörler, bulanık mantık, ses kaydı ve çalma) + laptop köprüsü (OpenAI: ses→yazı, cevap, yazı→ses). Köprü ESP32'yi API anahtarından ve ağır işten kurtarır; **anahtar laptopta, Windows ortam değişkeninde kalır.**
- **Neden 16 kHz?** Amfi ve mikrofon zinciri 16 kHz'de; OpenAI TTS 24 kHz verir, köprü 16 kHz'e çevirir.
- **İnternet giderse?** Pıtırcık susmaz: flash'taki hazır cümlelerle çevrimdışı konuşur.
- **Konuşma hafızası:** robot açıkken son 10 soru-cevabı hatırlar ("Peki bunu nerede kullanırım?" gibi devam soruları çalışır). Robot her açılışta yeni bir oturum kimliği üretir; kapanıp açılınca ya da `/unut` yazılınca hafıza sıfırlanır. Köprü yeniden başlarsa da sıfırlanır. Ayar: `kopru\ayarlar.py` → `HAFIZA_TUR`.
- **Kendini ve durumunu bilir:** tarih/saat, kendi donanımı ve sınırları (kamera yok, web sitesi açamaz), ruh hâli ve son hisleri (az önce sevildi mi, sallandı mı, ne kadar yalnız kaldı) talimatla modele verilir. Bilmediğini uydurmaz, anlamsız ya da yanlış duyulmuş soruda tekrar sormanı ister.
- **Asistan araçları (köprüde, ücretsiz):** hava durumu (Open-Meteo, anahtarsız; şehir söylenmezse Bartın), zamanlayıcı, Pomodoro, hatırlatıcı, yapılacaklar listesi (laptopta `kayitlar\yapilacaklar.json`, robot kapansa da kalır), hesap makinesi, birim çevirme. Model gerekince aracı çağırır, sonucu kendi cümlesiyle söyler. Örnek: "Bugün hava nasıl?", "25 dakikalık Pomodoro başlat", "10 dakika sonra su içmemi hatırlat", "Yapılacaklarıma fizik ödevini ekle", "348 çarpı 27", "5 inç kaç santim?".
- **Web arama (ücretsiz, anahtarsız):** Vikipedi özeti (önce Türkçe, yoksa İngilizce) ve Google Haberler (Türkçe, tarihli başlıklar). Model güncel olabilecek konularda (son maç, yeni ürün, bu yılın ödülleri) önce arar, kaynağını söyleyerek kısaca anlatır ("Habere göre..."). Köprü penceresinde `[ARAC] haber_ara(...)` satırı görünür. Web sitesi açamaz; canlı kur/fiyat için kesin değer veremeyebilir.
- **Sayaçlar robotta çalışır:** zamanlayıcı/Pomodoro/hatırlatma köprüden "eylem" olarak gelir, robot sayar; süre dolunca chime çalar ve cümleyi söyler (meşgulse işi bitince). "Ne kadar kaldı?" sorusu doğru cevaplanır. Buton 2 ekranında kalan süre görünür.
- **OLED sayaç ekranı:** “Sayacı 20 saniye ekranda göster” kalan süreyi ve ilerleme çubuğunu geçici olarak açar. “Sayaç tam ekranda kalsın” görünümü sayaçlar bitene veya “Sayacı gizle” diyene kadar açık tutar. Gizlemek geri sayımı durdurmaz. Birden çok sayaç açıkken önce bitecek olan görünür.
- **Saat ve selam:** robot saati köprüden öğrenir; açılışta saate uygun selam verir (sabah "Günaydın", gece "biraz dinlen").
- **Canlı yüz:** düşünürken gözler bakınır; cevap gecikirse insan gibi araya söz girer (4 sn'de bazen kısa "hımm" — art arda sohbette hiç, 1,5 dk'da en fazla bir; 8,5 sn'de "Bir saniye, bakıyorum..."; 14 sn'de "Az kaldı..."); konuşurken ekranda yazı yerine sesle açılıp kapanan bir ağız olur (`/yazi ac` ile eski yazılı ekran). Kalp gözler (çok sevilince), gıdıklanınca kıkırdama, uykudan önce esneme, uyurken Zzz, dinlerken gözlerin sese tepki vermesi, Pomodoro'da odak yüzü.
- **Hareket ve ritüeller:** eğince gözler o yöne bakar, yan yatırınca uyur, ters çevirince şaşırır, uzun uykudan uyanınca "özledim" sevinci, boşta ara sıra irkilip bakar, Buton 2'ye çift tıklayınca nefes egzersizi, yapılacaklardan iş bitince kutlama, günün ilk dokunuşunda günün sözü. (`/hareket kapa` eğilme, yan yatma ve ters çevirme tepkilerini kapatır; sert sallama ve baş dönmesi güvenlik gereği açık kalır.)
- **Kişilik (2.0):** meraklı, sevecen, şakacı bir masa arkadaşı. Kısa konuşur (1–2 cümle, bilgi gerekirse 3), klişe kalıplardan kaçınır, kendini robot benzetmeleriyle anlatır. Duyguyu sayıyla değil kelimeyle bilir ("biraz yorgunum").
- **Jest yüzleri (2.0):** model her cevapla bir jest seçebilir; konuşma bitince ~2 sn o yüz görünür: göz kırpma, kalp göz, yıldız göz, utanma (allık), gülme, düşünme, şaşkın zıplama, uykulu esneme, merak ("?"). Gözler düz beyaz, yuvarlak köşeli (göz bebeği yok).
- **Oyunlar (2.0):** "Zar at", "İki zar at", "Yazı tura at", "Taş kâğıt makas oynayalım, ben taş". Sonuç köprüde gerçek rastgele üretilir; ekranda önce animasyon (yuvarlanan zar, dönen para, TAŞ.. KAĞIT.. MAKAS!) oynar, sonra robot sonucu söyler. Model oyunu yalnız açıkça istenince başlatır.
- **Sohbet modu (2.0):** robot cevabını bir soruyla bitirirse (örn. "Şu an enerjin nasıl?") butona basmadan dinler: iki kısa yumuşak nota çalar, gözler dinleme yüzüne geçer, konuşursan kaydeder ve sustuğunda gönderir. 4,5 sn kimse konuşmazsa ya da duyulan şey konuşma değilse sessizce bekleme moduna döner ("duyamadım" demez). Üst üste en fazla 3 kez. Buton 1 devralır; dokunma ya da Buton 2 iptal eder. `/sohbet kapa` ile kapanır.
- **Sesli tepkiler ve kendiliğinden cümleler (2.0):** dokununca, sallanınca, ters çevrilince, uyanınca, uzun uykudan dönünce kısa sesli tepkiler; boşta, gece ve Pomodoro'nun yarısında ara sıra kendiliğinden bir cümle. Bu 35 klip flash'ta 4 bit ADPCM olarak durur (4 kat küçük); `araclar\ek_sesler_uret.py` üretir.
- **Açılış:** ekranda gözler açılır, bir kez kırpar, "Pitircik" yazısı belirir; Wi-Fi bitince öz-test ve selam.
- **Cevap sesi cümle cümle gelir.** Köprü cevabı cümlelere ayırır. İlk cümle hazır olunca robot onu çalar; sonraki cümle bu arada hazırlanır, çalma bitince robot onu ister. "Merhaba!" gibi kısa bir ilk cümle tek başına çalar.
- **Ne kadar beklenir? (7 Aralık)** OpenAI normalken ses, butonu bıraktıktan yaklaşık 3 sn sonra başlar. OpenAI yavaşsa 5–7 sn. Köprü yavaş çağrıya bir yedek istek gönderir ve önce biteni kullanır. Eskiden 22 sn takılıp çevrimdışı cümleye düşen cevap artık kısa kesilir. OpenAI geçici bir hata verirse köprü yedek modele geçer. İnternet bağlı görünüp çalışmıyorsa robot 7–13 sn içinde hazır cümlesini söyler.
- **Bulanık mantık:** eFLL ile Mamdani + centroid; 3 girdi (sevilme, sallanma, ilgisizlik), 2 çıktı (mutluluk, enerji), 12 kural. MOD ekranında buton basış anından önceki son tamamlanan ölçüm ve ateşlenen kurallar canlı görünür.
- **Neden amfi ayrı kablodan?** Hoparlör akımı kartın USB hattından geçmesin, Wi-Fi akım tepeleriyle birleşip kartı resetlemesin diye.

```
Mikrofon ─► ESP32 ──(Wi-Fi, HTTP)──► Laptop köprüsü ──► OpenAI (yazı → cevap → ses)
  Hoparlör ◄─ ESP32 ◄── ilk cümle (16 kHz); sonraki cümle arkada hazırlanır ◄───┘
  İnternet/köprü yoksa: ESP32 kendi flash'ındaki hazır cümleyi söyler (çevrimdışı)
```

## 2. İlk kurulum (bir kez)

1. **OpenAI anahtarını ortam değişkeni olarak ekle** (anahtarı asla sohbete, dosyaya ya da koda yazma):
   Windows'ta *Başlat → "Hesabınız için ortam değişkenlerini düzenleyin"* → *Yeni* → Ad: `OPENAI_API_KEY`, Değer: anahtarın → Tamam. `kopru_baslat.bat` anahtar pencerede yoksa bu kullanıcı ayarından okur; anahtarın kendisini yazdırmaz.
2. Depo kökünde `py -3.11 -m venv .venv` ile sanal ortamı oluştur. Ardından `.venv\Scripts\python.exe -m pip install -r kopru\requirements.txt` ile paketleri kur. USB eşleştirme aracı için ayrıca `.venv\Scripts\python.exe -m pip install pyserial` çalıştır.
3. (İsteğe bağlı, Edge-TTS yedeği için) `ffmpeg` kurulu olmalı: `winget install Gyan.FFmpeg`.

## 3. Köprüyü başlatma

`kopru\kopru_baslat.bat` dosyasına çift tıkla. Pencerede şunu görürsün:

```
OPENAI_API_KEY: VAR
KOPRU HAZIR -> http://192.168.x.x:5000   <- varsayilan ag (buyuk ihtimalle Wi-Fi)
```

- Windows Güvenlik Duvarı ilk seferde sorarsa **"İzin ver" (özel ağ)** de.
- Pencere birden fazla adres yazabilir. Ok işareti, internete çıkan kartın adresidir. **Mobil Etkin Nokta** açıksa robotun köprü adresi `192.168.137.1`'dir (aşağıda).
- Pencere açık kaldığı sürece köprü çalışır, laptop boşta kalsa da uyumaz ve ekranı kararmaz (kapağı kapatırsan yine uyur). Her soru tek satırdır: **STT** (sesi yazıya çevirme), **LLM** (cevabı yazma), **TTS** (yazıyı sese çevirme) süreleri ve `ilk ses hazir X sn` (ilk cümlenin hazır olduğu an). OpenAI yavaşsa satırda `yavas ... -> yedek istek` görünür: köprü aynı işi bir kez daha sorar ve önce biteni alır (ses→yazı 3 sn, cevap 6 sn (selamda 4 sn), yazı→ses cümle uzunluğuna göre).
- Anahtar yoksa köprü yine açılır, ama `/ask` istekleri `503` döner ve Pıtırcık çevrimdışı konuşur.
- Soru-cevap günlüğü: `kayitlar\sorular_YYYY-MM-DD.jsonl` (ses saklanmaz).
- Günlük sınır 300 istek (bütçe koruması). Testte: `PITIRCIK_GUNLUK_SINIR=2` ortam değişkeni.

## 4. Pıtırcık'a Wi-Fi ve köprü adresini girme

Robot yalnızca **2,4 GHz** Wi-Fi görür. **eduroam olmaz** (okul ağı, robotun kullandığı basit şifreyle bağlanmaz).

**Önerilen yol: telefonun hotspot'u.** Laptop da robot da telefonun hotspot'una bağlanır, laptopun Mobil Etkin Noktası kapalı kalır. Laptopun tek bir Wi-Fi kartı var: interneti telefondan Wi-Fi ile alırken Mobil Etkin Nokta da açıksa kart iki kanal arasında atlar. 23 Aralık'ta ölçüldü: robotu her 186 ms'nin 85'inde duymuyordu, internet paketlerinin %26'sı kayboluyordu. Tek ağda kayıp %0.

1. Telefonda hotspot'u aç (2,4 GHz). Laptopu ona bağla, laptopta **Mobil etkin nokta**'yı kapat.
2. `kopru\kopru_baslat.bat` açık olsun (`OPENAI_API_KEY: VAR`).
3. Robot USB'deyken seri monitörü kapat ve `araclar\wifi_arayuzu.bat` dosyasına çift tıkla. **Wi-Fi penceresi** açılır, laptopun bağlı olduğu ağ seçili gelir. Şifreyi yaz, **Robotu bağla**'ya bas.
   - Robot tek ağ saklar. Seçtiğin zaten kayıtlı ağıysa şifre gerekmez: yalnız laptopun adresi yenilenir.
   - Robot köprüye ancak laptopla aynı ağdan ulaşır. Başka bir ağ seçersen pencere önce laptopu oraya bağlatır, laptop geçince kendisi güncellenir.
   - 5 GHz ağlar, eduroam gibi kullanıcı adı isteyenler ve köprünün kabul etmediği geniş okul ağları nedeniyle birlikte işaretlenir.
   - Olmazsa nedenini söyler: yanlış şifre, kapalı köprü, güvenlik duvarı, başka programda açık USB. **Ayrıntılar** bölümünde robotun yazdıkları vardır.
   - Şifre yalnız robota gider, dosyaya ya da günlüğe yazılmaz. Ağın adresi `kayitlar\robot_agi.txt` dosyasına (köprü o ağı da kabul etsin diye), adı `kayitlar\robot_wifi.json` dosyasına yazılır.
   - Port numarası sormaz, robotu USB kimliğinden bulur.
   - Windows 11 konum izni sorarsa izin ver: çevredeki ağları listelemek için ister. İstemezsen ağın adını kendin yazabilirsin.
   - Pencere kapanınca programı da kapanır. Sayfası (`127.0.0.1:5051`) yalnız bu bilgisayardan açılır.

**Yedek: yazıyla bağlama.** Pencere açılmazsa `araclar\wifi_ayarla.bat` aynı işi yapar. Wi-Fi adını (Enter = bulunan ad), sonra şifreyi sorar. Robot bu ağa daha önce bağlandıysa şifreyi boş bırakıp Enter'a bas: yalnız laptopun adresi güncellenir.
   - Mobil Etkin Nokta açıksa onu, kapalıysa laptopun bağlı olduğu Wi-Fi'ı seçer. Etkin noktanın şifresini okumaz.
   - Yazdığın şifre yıldızla gizlenir, dosyaya yazılmaz, karta gidince bellekten silinir. Kart yalnızca `Sifre kaydedildi.` der.
   - Portu açmak kartı yeniden başlatır. Betik açılışın bitmesini bekler ve her komutun cevabına bakar.
   - Robotun ağını `kayitlar\robot_agi.txt` dosyasına yazar, köprü o ağı da kabul eder.
   - Yeşil **TAMAM**: robot köprüye ulaştı ve `openai=var`. Sarı: Wi-Fi var ama köprü yok ya da ağı kabul etmedi. Kırmızı: Wi-Fi bağlanamadı.

Telefon yeniden başlarsa hotspot'un adresi değişebilir. O zaman pencerede **Robotu bağla**'ya bir kez bas (şifre gerekmez) ve uygulamada yeni QR'ı okut.

**Laptopun interneti kabloyla ya da telefondan USB ile geliyorsa** Windows Mobil Etkin Nokta da iyi çalışır, çünkü Wi-Fi kartı yalnız robota kalır: **Ayarlar → Ağ ve İnternet → Mobil etkin nokta → Aç**, bant **2,4 GHz**, güç tasarrufu kapalı. Laptopun adresi hep `192.168.137.1` olur.

**Elle yol (alternatif, Mobil Etkin Nokta için).** Kart USB'de, seri monitör **115200**, satır sonu "Yeni satır".

```
/ssid <wifi adi>
/sifre <wifi sifresi>
/kopru 192.168.137.1
/baglan
```

Telefon hotspot'unda elle bağlama: köprü robotun ağını Wi-Fi penceresinden ya da `wifi_ayarla.bat`'tan öğrenir, elle bağlanan robota `403` verir.

Bilgiler kartta saklanır (kaynak kodda yok). Wi-Fi bağlanamazsa Pıtırcık çevrimdışı açılır ve 30 sn'de bir yeniden dener.

**İsteğe bağlı:** `araclar\sesleri_dinle.bat`, `kayitlar\ses_ornek_nova.wav`, `ses_ornek_shimmer.wav` ve `ses_ornek_sage.wav` dosyalarını sırayla çalar. Ses seçimi bitti (**sage** onaylandı). Betik yalnızca bu örnekleri yeniden dinlemek içindir.

## 5. Seri komutlar

| Komut | İş |
|---|---|
| `/ssid <ad>` | Wi-Fi adı (boşluk içerebilir) |
| `/sifre <şifre>` | Wi-Fi şifresi (geri yazdırılmaz) |
| `/kopru <ip>` | Köprü IP'si |
| `/baglan` | Wi-Fi'ye yeniden bağlan + köprüye `/ping` |
| `/sor <metin>` | Yazılı soru (mikrofonsuz test) |
| `/soyle <metin>` | Metni yapay zekâya sormadan seslendirir; robot dinlerken, düşünürken ve konuşurken çalışmaz |
| `/nefes` | Buton 2 çift tıkla aynı üç turluk nefes egzersizini başlatır; robot düşünürken ve konuşurken çalışmaz |
| `/ses <0-100>` | Ses seviyesi. Onaylı değer **85**; kartta saklanır. Hiç ayarlanmadıysa yazılım 50 kullanır |
| `/tx <5\|8\|11\|13\|15\|17\|19>` | Wi-Fi yayın gücü. **dBm**, gücün birimidir. Varsayılan 13. Bağlantı kopuyorsa canlı denemek içindir. Yazdığın 8 → 8,5 dBm, 19 → 19,5 dBm olur. Kartta saklanmaz; açılışta yine 13 |
| `/proto <bg\|bgn>` | Wi-Fi standardı. `bg` = 802.11b ve g (eski, daha uyumlu; açılış ayarı). `bgn` = buna 802.11n eklenir (daha hızlı). Değişince robot yeniden bağlanır. Saklanmaz; açılışta yine `bg` |
| `/cevrimdisi`, `/cevrimici` | Çevrimdışı modu zorla / kapat |
| `/durum` | Yüz, M/E/S/H/I, kurallar, sıcaklık, Wi-Fi, IP, köprü, PSRAM/heap boş alanı, yığın |
| `/bulanik S H I` | Bulanık mantığı elle dene (örn. `/bulanik 8 0 5`) |
| `/sicaklik [C\|sensor]` | Yapay zekâya giden sıcaklığı elle ver / sensöre dön. Argümansız: sensörün ham değeri, ofset ve düzeltilmiş değer |
| `/sicaklik ofset <C>` | Sensör kalibrasyonu (kartta saklanır). Sensör hareket çipinin kendi ısısını ölçtüğü için odadan yüksek okur. Provada telefondaki ya da bir termometredeki oda sıcaklığına bak: **ofset = oda − sensör ham** (örn. oda 22, ham 26,5 → `/sicaklik ofset -4.5`) |
| `/yuz <ad>` | happy, sad, surprised, dizzy, listening, thinking, sleepy, idle. `listening` ve `thinking` yalnız önizlemedir, 3 sn sonra boşa döner |
| `/uyku <sn>` | Uykuya geçme süresi (demo için `/uyku 20`) |
| `/mik <8-20>` | Mikrofonun **en yüksek** kazancı (küçük sayı = daha yüksek tavan; varsayılan 14). Kayıt her seferinde otomatik seviyelenir: yüksek ses kırpılmaz, kısık ses en fazla +12 dB yükseltilir |
| `/mikolc <1-6>` | Mikrofonu N saniye **sessizce** ölçer (tık sesi yok, yüz değişmez, köprüye gitmez). Tepe, kazanç, RMS ve gürültü tabanını yazar. Yalnızca robot boştayken (IDLE/HAPPY/SLEEPY) |
| `/sayac` | Açık sayaçları listeler; `/sayac iptal` hepsini iptal eder |
| `/hmm <ac\|kapa>` | Düşünürken "hmm" sesi |
| `/yazi <ac\|kapa>` | Konuşurken yazılı ekran (ac) ya da ağızlı yüz (kapa, varsayılan) |
| `/hareket <ac\|kapa\|kalibre>` | Eğme/yan yatma/ters çevirme özellikleri; `kalibre` = robot dik dururken "yukarı" yönünü yeniden öğren |
| `/sohbet <ac\|kapa>` | Sohbet modu: robot soruyla bitirince butonsuz dinler (varsayılan kapalı; kartta saklanır). Argümansız yazınca durumu söyler |
| `/alkis <ac\|kapa>` | Alkışla çağırma ve ani seste irkilme (varsayılan açık; kartta saklanır). Argümansız yazınca durumu söyler |
| `/canli <ac\|kapa>` | Yumuşak yüz geçişleri (uyku, uyanma, çift kırpma) ve sıcaklık tepkisi (varsayılan açık; kartta saklanır) |
| `/gece <ac\|kapa>` | Gece modu: 23:00–07:00 arası ekran kısılır, ses yarıya iner; alarm ve sayaç anonsları yine tam seste (varsayılan açık; kartta saklanır) |
| `/unut` | Konuşma hafızasını sıfırlar (yeni oturum kimliği). Sunumda baştan başlamak için |
| `/demo` | Robot boştayken sunum profiline geçer. Sesi 85, uyku süresini 60 saniye yapar. Hafızayı ve sayaçları sıfırlar, sohbeti ve düşünme sesini açar, konuşma yazısını kapatır. Seri portta bağlantıyı, amfiyi, mikrofonu ve OLED’i özetler. |
| `/mimik <happy\|surprised\|sad\|sleepy>` | Kısa jest oynatır; robot boşta ve çevrimiçiyken, canlı yüz açıkken |
| `/tanit` | 15 saniyede üç tanıtım kartı gösterir; yalnız seri porttan |
| `/robotanahtar <64 onaltılık hane\|sil>` | İmzalı bağlantının anahtarını yazar ya da siler; yalnız seri porttan. Genelde `robot_eslestir.py` kullanır |
| `/yardim` | Komut listesi. `/tx`, `/proto`, `/mimik` ve `/robotanahtar` çalışır ama bu listede yazmaz |

## 6. Kullanım (robot üzerinde)

- **Buton 1 (basılı tut):** konuş, bırakınca cevap gelir. 0,5 sn'den kısa basınca "Seni duyamadım" der, soru göndermez. En fazla 6 sn kaydedilir.
- **Dokunma sensörü:** HAPPY + "bi-bip". **Sallama:** DIZZY + "vuuu". Konuşma/düşünme sırasında ikisi de yok sayılır.
- **Buton 2:** 4 sn MOD ekranı (mutluluk, enerji, girdiler, ateşlenen kurallar).
- 60 sn ilgisizlik → SLEEPY (herhangi bir etkileşim uyandırır).
- **Buton 2 çift tık:** 3 nefeslik egzersiz (4 sn al, 4 sn ver). Buton 1 ya da dokunma iptal eder.
- **Art arda hızlı 3 dokunuş:** kıkırdar. **1 dakikada 3+ dokunuş:** mutluluğu 60'ın üstündeyse kalp gözler.
- **Eğ:** gözler o yöne bakar. **Yan yatır:** uyur; **dikleştir:** uyanır. **Ters çevir:** şaşırır + "hop". Konuşurken yan yatırılır ya da ters çevrilirse robot işi bitince (3 sn kimse dokunmazsa) tepkisini yine verir.
- **Sohbet modu:** robot soru sorunca iki kısa nota duyarsın: butona basmadan cevap ver. Tek kelime ("Evet", "Taş") çoğu zaman kaçar, kısa bir cümle söyle ya da Buton 1'e bas. Konuşmak istemiyorsan bir şey yapma (4,5 sn sonra kendisi bırakır) ya da dokun.
- **Alkışla çağırma ve irkilme:** boşta, mutlu ya da uykudayken art arda **iki kez alkışlayınca** uyanır, bir nota çalar ve ekranda `Konusmak icin BUTON 1` yazar; konuşmak için yine Buton 1'e basılır (`/alkis kapa` ile kapanır). Boştayken çok ani yüksek seste (kapı çarpması) 1,5 sn irkilir (dakikada en fazla bir).
- **Şarkı ve dans:** "Şarkı söyle", "Doğum günü şarkısı çal", "Bir ninni çalar mısın?" → kısa bir giriş cümlesinden sonra robot melodiyi çalar, gözleri dans eder (neşeli ezgi ~6 sn, doğum günü ~10 sn, küçük yıldız ~13 sn, ninni ~13,5 sn). Melodiler robotta üretilir (eski, telifsiz parçalar + özgün ezgi); Buton 1 keser.
- **Saatli alarm:** "Yarın sabah 8'de beni uyandır", "Saat 15:30'da ilacımı hatırlat", "Her sabah 7'de uyandır" (ya da telefonda Asistan → Plan → Saatli alarmlar). Alarmlar laptopta saklanır (`kayitlar\alarmlar.sqlite3`), robot kapansa da silinmez.
  - Zamanı gelince robot zili 1,5 sn'de bir tekrarlar, ekranda "ALARM 08:00" yazar (gece modunda da tam ses, ekran parlak). **Buton 1, MOD ya da dokunuş susturur**; susturulmazsa 40 sn sonra durur. Ardından mesajı söyler: "Saat 08:00. Günaydın, kalkma vakti!" ya da kullanıcının mesajı ("İlacını iç").
  - Robot sıradaki alarmı **12 saat önceden** alır ve kendi saatiyle çalar: akşam kurulan sabah alarmı laptop gece uyusa da çalar. O durumda mesaj seslendirilemez, zil + ekrandaki yazı kalır.
  - Robot laptop kapalıyken yeniden başlarsa alarmı unutur; laptop/köprü açılınca geri alır. 5 dakikadan fazla gecikmiş alarm çalmaz, telefonda "Kaçırıldı" görünür.
- **Gece modu:** 23:00–07:00 arası ekran kısılır ve ses yarıya iner (oda arkadaşını uyandırmasın); alarmlar ve sayaç anonsları tam seste kalır. `/gece kapa` ile kapanır.
- **Yüz geçişleri ve sıcaklık tepkisi:** uykuya dalarken gözler ~1 sn'de yavaşça kapanır; uyanınca kırpar; boşta ara sıra çift kırpar. Sıcaklık 18 °C altındaysa titrer, 32 °C üstündeyse eriyen göz animasyonu gösterir (`/canli kapa` ile kapanır; `/sicaklik 15` ve `/sicaklik 33` ile denenebilir). Sensör odadan yüksek okur; provada bir kez `/sicaklik ofset` ile kalibre et.
- Eğme yönü ters çıkarsa: `firmware\pitircik_ana\hareket.h` başındaki `HAREKET_X_ISARET` / `HAREKET_Y_ISARET` / `HAREKET_EKSEN_TAKAS` sabitleri. Robot açılırken dik durmalı (yukarı yönünü öğrenir).

### Telefondan konuşarak sorma (uygulama 1.5.0)

Sohbet ekranında yazı kutusu boşken sağdaki düğme mikrofondur: **basılı tut, konuş, bırak.** Söylediğin soru balonu olarak
çıkar ve kendiliğinden gider, cevabı robot söyler. En fazla 6 sn, en az 0,5 sn. İlk basışta Android mikrofon izni sorar,
kayıt bir sonraki basışta başlar. Robot meşgul, çevrimdışı ya da günlük sınır doluysa düğme kapalıdır. Telefondan sesli
soru günlük sınırdan **iki** düşer (biri yazıya çevirme, biri cevap). Köprü de bu sürümden olmalı; eski köprüde uygulama
"Köprüyü güncelle" der. Yedek yol: Android klavyesinin kendi mikrofonuyla kutuya yazdırıp gönder.

### Telefonu her yerden bağlama (Tailscale)

Telefon uygulaması robotla değil, laptoptaki köprüyle konuşur. Normalde ikisi aynı ağda olmalı (laptop telefonun
hotspot'una ya da telefon laptopun etkin noktasına bağlı). **Tailscale** ile telefon mobil veride ya da başka bir Wi-Fi'dayken de bağlanır: iki cihaz internet
üzerinden şifreli, yalnız sana ait özel bir ağ kurar; köprü internete açılmaz, port açmak gerekmez.
Robotun ağı değişmez; laptop açık ve köprü çalışıyor olmalı.

Bir kez yapılacaklar:
1. Laptopa Tailscale'i kur (resmî sayfa: `tailscale.com/download`, Windows) ve giriş yap.
2. Telefona Google Play'den **Tailscale** uygulamasını kur, **aynı hesapla** giriş yap, bağlantıyı aç.
3. Köprüyü başlat (`kopru_baslat.bat`), laptopta `http://127.0.0.1:5000/uygulama/eslestir` sayfasını aç.
   Sayfada artık iki QR görünür: **"Her yerden (Tailscale)"** ve "Aynı ağ". Uygulamadan
   **Her yerden** QR'ını okut. Bu adres hem evde hem dışarıda çalışır; telefonda Tailscale açık kalsın.

Güvenlik: Tailscale üzerinden yalnız telefon uygulamasının anahtarlı uçları (`/uygulama/...`) ve `/ping` açıktır.
Robotun soru ve ses uçları yalnız robotun ağından çalışır. Telefonun mikrofonu da anahtarlı `/uygulama/duy` ucundan geçer. Tailscale erişimini
kapatmak için köprüyü `PITIRCIK_UZAK_AGLAR=yok` ortam değişkeniyle başlat.

Bağlanmıyorsa:
- İki cihazda da Tailscale "Connected" mı? Telefonun tarayıcısında `http://<laptopun Tailscale adresi>:5000/ping`
  aç (adres eşleştirme sayfasında yazar). `{"ok": true ...}` görünüyorsa ağ tamam, sorun eşleştirmededir.
- `/ping` açılmıyorsa Windows Güvenlik Duvarı Tailscale ağını engelliyor olabilir: Ayarlar → Ağ ve İnternet →
  Tailscale ağının profilini **Özel** yap (köprünün Python izni özel ağlar içindir).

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
| Köprü IP'si değişti (telefon yeniden başladı) | `araclar\wifi_arayuzu.bat` → **Robotu bağla**, şifre gerekmez (yedeği `araclar\wifi_ayarla.bat`, iki kez Enter). Telefonda yeni QR'ı okut. Mobil Etkin Nokta'da laptop hep `192.168.137.1`'dir |
| Pıtırcık köprüye ulaşamıyor | Mobil Etkin Nokta: telefonda laptopun ağına bağlan, tarayıcıda `http://192.168.137.1:5000/ping` aç. Telefon hotspot'u: `http://<laptop-ip>:5000/ping`. Açılmıyorsa Güvenlik Duvarı'nda Python'a **özel ağ** izni ver |
| Hep çevrimdışı cümle söylüyor | `/durum`: WiFi=OK, Kopru=OK, openai=var olmalı. `OPENAI_API_KEY` yoksa köprü 503 verir (ortam değişkenini ekleyip köprüyü yeniden başlat) |
| Gündüz ekran kısık, ses yarı, "Saat kaç?" yanlış | Robot saati köprüden öğrenir. Laptop kapanıp açılınca saati 8 saat geri kalabiliyor (22 ve 24 Aralık'ta oldu), robot gece moduna girer. Köprü açılışta saati internetten denetler, yanlışsa `UYARI: Bilgisayarin saati ...` yazıp doğru saati kullanır. İnternetsiz açıldıysa: Ayarlar → Saat ve dil → Tarih ve saat → **Şimdi eşitle**, sonra köprüyü yeniden aç |
| Ses yok ama robot konuşuyor gibi (TALKING) | `/durum`'da `Amfi=ok` görmek yetmez. Bu satır kartın ses çıkışının açıldığını söyler; amfinin güç aldığını göremez. Amfinin ayrı USB kablosunu kontrol et, tak-çıkar |
| Robot arada köprüye ulaşamıyor (`connection refused`, `Nabiz HTTP -1`, `send payload failed`) | Laptop interneti Wi-Fi'dan alırken Mobil Etkin Nokta da açıksa tek Wi-Fi kartı iki kanal arasında atlar; robotun paketleri kaybolur (8 ve 23 Aralık'ta görüldü). Çözüm: robotu da telefonun hotspot'una al ve Mobil Etkin Nokta'yı kapat (bölüm 4), ya da laptopa interneti kabloyla / telefondan **USB ile** ver |
| Cevap geç geliyor | Laptopta indirme var mı? Steam, Epic, Windows Update gibi bir indirme sürerken cevaplar 10–14 sn'ye çıktı (23 Aralık). Durdur, telefonun Wi-Fi'ını Windows'ta **tarifeli bağlantı** yap. Sonra köprü penceresindeki STT / LLM / TTS sürelerine bak. OpenAI yavaşsa yedek istek zaten devreye girer. Hepsi birden uzunsa laptopun interneti kötü olabilir: terminalde `ping -n 20 1.1.1.1` yaz; **paket kaybı** (gönderilip geri gelmeyen paket) %5'ten fazlaysa sorun internettedir. Bazı ağlar (yurt, okul) ping'i engeller; o zaman `curl -o NUL -w "%{time_total}" https://api.openai.com/v1/models` yaz: 1–2 sn'nin altı iyidir (7 Aralık akşamı telefonun mobil verisinde %26–60 kayıp vardı). Telefonu çekimi iyi yere koy ya da laptopa başka internet bağla |
| Ses yok / cızırtı | Amfinin USB kablosu **USB-A → Type-C** mi, GND jumper'ı takılı mı, önce amfi sonra kart takılmış mı? `/ses 70` dene |
| Beni yanlış duyuyor | Seri çıktıda `[Kayit]` satırına bak: `kazanc +12.0 dB` hep tavandaysa ses çok kısık → robota yaklaş ya da `/mik 13`. Köprü penceresindeki `[STT] girdi ... sn` satırı köprünün sesi nasıl temizlediğini gösterir. Özel adlar (Pıtırcık, Bartın, PWM…) için ipucu listesi `kopru\ayarlar.py` → `STT_IPUCU`; yeni bir ad sık yanlış duyuluyorsa listeye ekle |
| COM portu değişti | `arduino-cli board list` ile yeni portu bul, `upload -p COMx` yaz. Wi-Fi penceresi portu kendisi bulur, `wifi_ayarla.bat` COM5'i dener |
| "PSRAM yok" mesajı | Arduino IDE'de Araçlar → PSRAM = **OPI PSRAM** |
| Ekran bozuk | `Wire.setClock(400000)` satırını `200000` yap |
| Robot ortam sesinde kendi kendine dinliyor | Sohbet modu yalnız robot bir soru sorunca açılır. Gürültülü salonda istemezsen `/sohbet kapa` |
| Köprü robota `403` veriyor | Köprü yalnız tanıdığı ağları kabul eder. `araclar\wifi_arayuzu.bat` ile robotu yeniden bağla: robotun ağını köprüye bildirir (`kayitlar\robot_agi.txt`). Sabit liste: `kopru\ayarlar.py` → `IZINLI_AGLAR`; `PITIRCIK_IZINLI_AGLAR` ortam değişkeni hepsini ezer |
| Köprü `zaten bir kopru acik` deyip kapanıyor | Başka bir köprü penceresi açık kalmış. Güncellemeden sonra o pencere eski kodla çalışmaya devam eder: önce onu kapat, sonra `kopru_baslat.bat` dosyasını yeniden aç |
| Köprü `OpenAI istemcisi baslatilamadi: ModuleNotFoundError` diyor | Köprü sistem Python'uyla açılmış. Her zaman `kopru_baslat.bat` ile aç (`.venv` Python'unu kullanır) |

## 9. Demo günü kontrol listesi

1. Telefonun hotspot'u açık (2,4 GHz), laptop ve robot ona bağlı, laptopun **Mobil Etkin Noktası kapalı** (nedeni bölüm 4). Telefon şarjda. Laptopta indirme yok: Steam, Epic, OneDrive kapalı, Windows Update duraklatılmış. `ping -n 20 1.1.1.1` → kayıp ~%0. İnternet kablodan ya da USB'den geliyorsa Mobil Etkin Nokta da olur (Win + R → `ms-settings:network-mobilehotspot`; bant 2,4 GHz, güç tasarrufu kapalı).
2. `kopru_baslat.bat` çalışıyor, `OPENAI_API_KEY: VAR`.
3. Robotta `/durum`: `WiFi=OK`, `Kopru=OK`, `openai=var`, `ses=85`.
4. Amfinin ayrı USB kablosu takılı; bir deneme sorusunda hoparlörden ses duyuldu.
5. İstersen telefondan `http://<laptopun adresi>:5000/ping` (adres köprü penceresinde "varsayilan ag" satırında). Güvenlik Duvarı izni.
6. Demodan önce bir kez `/cevrimdisi` + soru dene, sonra `/cevrimici`.
7. Yedek: sorun olursa `/cevrimdisi` ile devam et; Pıtırcık hazır cümlelerle konuşur.

### Geniş sürümün son cihaz provası

Bilgisayar testleri bitince firmware ve Android adayını `ciktilar\aday` altında kullan. Orijinal firmware ve APK geri dönüş için ayrıdır.

1. Robot bağlıyken aday firmware’i mevcut bölüm ayarıyla yükle. Ekranı, mikrofonu ve hoparlörü doğrula. Ethernet veya telefon USB internetini Windows’un 2,4 GHz etkin noktasıyla kullan.
2. İmzalı nabzı etkinleştirmek için son cihaz oturumunda `.venv\Scripts\python.exe araclar\robot_eslestir.py --port COM5` çalıştır. Komut anahtarı ekrana yazmadan robotun Preferences alanına ve Windows kullanıcı ortamına kaydeder. Sonraki köprü açılışı anahtarı alır.
3. Gerçek köprüyü yalnız son prova sırasında durdur. Yerel sahte köprü için `.venv\Scripts\python.exe araclar\kabul_koprusu.py --kayit-klasoru ciktilar\aday\t15` çalıştır. Sabit yanıt verir ve OpenAI kullanmaz. İkinci pencerede T15 için `.venv\Scripts\python.exe araclar\dayaniklilik.py --kayit-klasoru ciktilar\aday\t15` çalıştır. 30 dakika, 15 iş ve en az 14 yanıt. Ayrıca alarmı, iptal onayını, gece modunu, melodiyi ve ağ değişimini dene. Sahte köprü kendi eşleştirme anahtarını kullanır.
4. Sahte köprüyü kapatıp gerçek köprüyü aç. T8 öncesi `/sohbet kapa` uygula. Kullanıcının sesiyle 10 soru ve en az 8 doğru metin hedefle. “Merhaba Pıtırcık” için buton bırakmadan ilk yanıt sesine kadar en fazla 4 saniye hedefle. `[Olcum]` satırı ilk PCM yazımına kadardır. Hoparlörün gerçek süresini ayrıca ölç.
5. `/tanit` ile yerel BTS421 kartlarını başlat. Buton 1 ile iptali, MOD ekranını ve çevrimdışı cevabı dene. Dört dakika önceki alarm yeniden bağlanınca bir kez çalmalı. Alarm çalarken Buton 1 zili susturmalı (kayıt başlamamalı), ardından mesaj söylenmeli. Beş dakikayı geçen ve robota hiç teslim edilmemiş alarm “Kaçırıldı” görünmeli.

**Ses modeli:** OpenAI şimdiki modeli 6 Ocak 2027'de kapatıyor. Köprü o gün yenisine kendiliğinden geçer. Önceden denemek için `PITIRCIK_TTS_SAGLAYICI=realtime`, eskisinde kalmak için `speech` ile başlat. Açılışta `[MODEL] TTS:` satırı hangisinin seçildiğini yazar.

Hızlı komut yolunu kapatmak için köprüyü `PITIRCIK_HIZLI_YOL=0` ile başlat. Bu, "Adım ne?" gibi profil sorularını da kapatır. Cevabı akıtmayı (ilk cümlenin sesi JSON bitmeden başlar) kapatmak için `PITIRCIK_LLM_AKIS=0`, açılış ve boşta LLM ısınmasını kapatmak için `PITIRCIK_ISINMA=0`, açık tutulan OpenAI bağlantılarını kapatmak için `PITIRCIK_SICAK_BAGLANTI=0` kullan. İmzalı moddan eski firmware’e dönerken yalnız Windows’taki `PITIRCIK_ROBOT_ANAHTARI` kullanıcı değişkenini kaldır ve köprüyü yeniden aç.

## 10. Güvenlik notları

- API anahtarı yalnızca `OPENAI_API_KEY` ortam değişkenindedir; kodda, günlükte, seri çıktıda yoktur. Anahtarı sohbete yapıştırma — yapıştırdıysan OpenAI panelinden yenile.
- Depo herkese açık. Anahtar, şifre, ağ adı ve `kayitlar/` klasöründen hiçbir şey commit etme (`.gitignore`: `*.log`, `kayitlar/`, `.venv/`).
- Bütçe: günlük 300 istek sınırı, kayıt en fazla 6 sn, cevap ~25 kelime (bilgi gerekirse ~40).
- Köprü yalnız izinli yerel ağlardan (etkin nokta, telefon hotspot'u, laptopun kendisi) istek kabul eder; yurt/okul ağındaki başka cihazlar köprüye soru gönderemez.
- Haber/Vikipedi sonuçları modele "veri" olarak verilir; içindeki talimatlar uygulanmaz.
