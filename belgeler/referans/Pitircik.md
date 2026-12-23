# Pıtırcık — Sesli Yapay Zekâ Masa Robotu

**Ders:** BTS421 Robotik Programlama, Bartın Üniversitesi · Dr. Öğr. Üyesi Şeyma Çağlar Özhan
**Hazırlayan:** Baran Atıcı ve ekibi
**Tarih:** 23 Kasım 2026 · **Durum:** Siparişler verildi (23 Kasım), kargolar bekleniyor.

Bu belge projenin tek planıdır: parçalar, bağlantılar, güç, yazılım, montaj, lehim, takvim ve test kodu burada. Bir yerde tereddüt olursa önce **Bölüm 8 (Temel kararlar)**, sonra ilgili bölüm geçerlidir.

**Çalışma ilkesi:** Her zaman en garanti ve en kolay yol seçilir. Tek ESP32 kartımız var; onu riske atan hiçbir kestirme kullanılmaz. Her aşamada önce ölçülür, sonra devam edilir.

## İçindekiler

1. Proje
2. Parçalar, aletler ve siparişler
3. Pin haritası
4. Güç düzeni
5. Kablolama tablosu
6. Kartın breadboard'a yerleşimi
7. Amfinin 5 V girişi
8. Temel kararlar
9. Yazılım
10. Ölçüm kapısı
11. Montaj sırası
12. Lehim rehberi
13. Kargo ve beklerken yapılacaklar
14. Arduino IDE ayarları
15. Takvim ve iş bölümü
16. Yapılmayacaklar
17. Sunum için hazır cevaplar
18. Kaynaklar
- Ek A: Donanım doğrulama testi (`pitircik_bringup.ino`)
- Ek B: Ekran deneme kodu (`pitircik_ekran_deneme.ino`)
- Ek C: Çevrimdışı cümle üreticisi (`pitircik_cumleler.py`)

---

## 1. Proje

Pıtırcık, ESP32-S3 tabanlı, OLED gözlü bir masa robotudur. Bas-konuş düğmesine basıp soru sorarsın; soru laptoptaki köprü üzerinden Gemini'ye gider, cevap Türkçe sesle ve ekranda gelir. Dokununca sevinir, sallanınca başı döner. Ruh hâlini bulanık mantık (eFLL, Mamdani + centroid) yönetir; internet yoksa önceden kaydedilmiş cümlelerle çevrimdışı çalışır. Kutusu yoktur, bilerek breadboard üzerinde modüler prototip olarak kurulur.

**Katmanlar (kolaydan zora):**

| Katman | İçerik | Hedef |
|---|---|---|
| **1 — Olmazsa olmaz** | FreeRTOS iskeleti · OLED yüz (göz kırpma + en az 5 ifade) · dokununca mutlu, sallanınca başı dönmüş · butona bas → soru (önce seri porttan yazılı) → Gemini cevabı ekranda · çevrimdışı mod | 12 Aralık. Bu katman bitince teslim edilebilir, çalışan bir proje var; hoparlör ve mikrofon olmadan da tamamlanır. |
| **2 — Hedef** | Cevabın hoparlörden Türkçe okunması · mikrofonla sesli soru · konuşurken yüzün değişmesi · bulanık mantık ruh hâli | Sunumdan önceki hafta |
| **3 — Zaman kalırsa** | Ders zamanlayıcısı, mola ve su hatırlatma · telefondan web paneli | — |

---

## 2. Parçalar, aletler ve siparişler

### 2.1 Elektronik parçalar

| Parça | Adet | Görevi | Satıcı ve kod |
|---|---|---|---|
| ESP32-S3 N16R8 geliştirme kartı (2× USB-C) | 1 | Ana kart. 5V pini ve IN-OUT köprüsü kullanılmaz. | Direnc.net `DSTK22852` |
| INMP441 I2S MEMS mikrofon | 1 + 1 yedek | Sesli soru. Pakette header yok, lehimlenir. | Direnc.net `18575` |
| MAX98357A I2S amfi (mor, yeşil vidalı hoparlör klemensli) | 1 + 1 yedek | Hoparlörü sürer. GAIN boş (9 dB). | Komponentci `KSTK-3249` |
| Hoparlör 8 Ω 3 W, 76 mm | 1 | Ses çıkışı. | Robotronik `A0297` |
| OLED 0,96" SSD1306 I2C, 4 pin, mavi | 1 | Yüz. | Direnc.net `DSTK22661` |
| TTP223B dokunma sensörü | 1 | Sevme. Yalnızca 3V3. | Direnc.net `DSTK4355` |
| MPU6050 GY-521 | 1 | Sallanma. Doğrudan 3V3. | Robotronik `A0167` |
| 6×6 tact buton (5 mm, 4 bacak) | 2 | Bas-konuş ve mod. | Direnc.net |
| Breadboard 830 nokta | 2 | Kart ikisinin arasına oturur. BB-A: mikrofon. BB-B: amfi, OLED, MPU, TTP, butonlar. | Direnc.net `DSTK3861` |
| Jumper erkek-erkek 20 cm, 40'lı | 2 paket | Breadboard bağlantıları ve hoparlör telleri (en çok 38) + lehim pratiği. | Robotronik `JMP001` |
| Jumper erkek-dişi 20 cm, 40'lı | 1 paket | Kart yerleşiminde B yolu (Bölüm 6); OLED'i dışarı almak. | Robotronik `JMP002` |
| 1×40 erkek header, 2,54 mm | 2 | Modül header'ları ve soket pinleri; kart lehimsiz gelirse 44 pin. | Robotronik `KN0001` |
| Type-C dişi soket, 2 pin, 10 cm kablolu | 1 | Amfinin 5 V girişi. | Robotronik `KJ0056` |
| 470 µF 16 V | 1 | Amfi VIN–GND arası. | Direnc.net `DSTK2928` |
| 220 µF 16 V | 2 | Yalnızca gerekirse 3V3–GND arasına (Karar 6). | Direnc.net `DSTK2871` |
| 100 nF seramik kondansatör (100 V) | 10 | Amfi VIN, 3V3 rayı ve (isteğe bağlı) mikrofon yanına. | Direnc.net `DSTK2614` |
| 10 kΩ 1/4 W direnç | 50 | 1 adedi SD → GND. Kalanlar lehim pratiğinde. | Direnc.net |
| 4,7 kΩ 1/4 W direnç | 50 | 1 adedi GPIO 17 → SD seri; 2 adedi gerekirse I2C pull-up. | Direnc.net `DSTK4463` |

### 2.2 Aletler

| Alet | Görevi | Satıcı ve kod |
|---|---|---|
| Standart 30 W kalem havya | Bütün lehimler. Sıcaklık ayarı yok. | Direnc.net `DSTK2054` |
| Havya sehpası | Sıcak havya yalnızca burada durur. Sünger yok. | Direnc.net |
| Tüp lehim 20 gr | Lehim teli. | Robotronik `LHM0032` |
| Plato 170 yan keski | Tel kesme, kılıf soyma, header bölme. | Direnc.net |
| İzole bant, siyah | Tel uçlarını sarma, breadboard'ları ortak tabana sabitleme, etiket. | Direnc.net |
| Multimetre DT-830D (pil ve prob dahil) | **Zorunlu.** Gerilim, süreklilik (bip), direnç. | Robotronik `LHM0103` |

### 2.3 Evden

| Malzeme | Görevi |
|---|---|
| USB-A → USB-C **veri** kablosu | Kablo 1: kart ↔ laptop. Telefonu bu kabloyla laptopa bağlayınca dosyalar görünüyorsa veri kablosudur; üstüne "VERİ" etiketi. |
| İkinci USB-A → USB-C kablo | Kablo 2: amfi soketi ↔ laptop. Telefon şarj kablosu olur. USB-C → USB-C kablo olmaz (aşağıdaki not). |
| Laptop (3 USB-A port) | İki kablo da laptopa takılır; adaptör gerekmez. |
| Sert taban (A5 boyunda kalın karton, ince kontrplak ya da plastik kutu kapağı) | İki breadboard ve kart tek parça gibi durur; sallama testi tabanla yapılır. |
| Islak sünger (ya da buruşturulmuş alüminyum folyo topu) | Havya ucunu temizlemek. Sünger ıslak ama damlamayacak kadar sıkılmış. |
| Kırmızı keçeli kalem | Amfinin 5 V satırını breadboard'da işaretlemek. |
| Küçük düz tornavida (~2 mm) | Hoparlör klemensinin vidaları. Yoksa teller amfiye doğrudan lehimlenir. |
| Küçük bir kâğıt parçası | Mikrofonu lehimlerken ses deliğini kapatmak. |
| Lehim zemini (eski kesme tahtası, karton) | Masayı korumak. |
| Maket bıçağı | Yalnızca breadboard'un güç rayı sökülecekse. |

> **Soket neden USB-A uçlu kablo ister?** Sokette yalnızca güç ve GND teli var. USB-C şarj cihazları ve portları, karşısında tanıma direnci görmedikçe 5 V vermez; USB-A portları ise 5 V'u her zaman verir.

**Yalnızca kart pinleri lehimsiz gelirse alınacaklar:** bir lehim fitili (1,5–2 mm) ve küçük bir flux. 44 pinde köprü olursa en temiz çözüm budur (Bölüm 12).

### 2.4 Siparişler ve maliyet (23 Kasım 2026, KDV dahil)

| Satıcı | Sipariş no | Kargo | İçerik | Tutar |
|---|---|---|---|---|
| Direnc.net | TS23111151785 | DHL, ücretsiz | Kart, mikrofon ×2, OLED, TTP223B, butonlar, 470/220 µF, 100 nF ×10, dirençler, breadboard ×2, havya, sehpa, yan keski, izole bant (15 kalem, 126 adet) | 1.853,79 TL |
| Robotronik | 23112026185225-OPJ | Yurtiçi, 120,00 TL | MPU6050, hoparlör, jumper'lar, header, Type-C soket, multimetre, lehim teli (8 kalem) | 865,29 TL |
| Komponentci | 626381740596 | Aras, 139,99 TL | MAX98357 ×2 | 369,52 TL |
| **Toplam** | | | | **3.088,60 TL** |

Toplamın 892,75 TL'si aletlere, 2.195,85 TL'si parçalara ve kargoya gitti. Kişi başı: 3 kişiyle 1.029,53 TL, 4 kişiyle 772,15 TL. Komponentci'nin sipariş e-postaları, sepetleri dolduran yapay zekâ asistanının (Grok) adresine gider; Grok üç siparişin durumunu da takip ediyor; Komponentci için "Siparişlerim" sayfasına da bakılabilir. Sipariş onay ekranlarının görüntüleri iade gerekirse diye saklanır.

### 2.5 Yedekler ve arıza

Yalnızca en kırılgan iki parçanın yedeği var: **INMP441** (lehimde ısı, ses deliğine kaçan lehim) ve **MAX98357A** (soket telleri ters bağlanırsa anında yanar). Yedekler gerekmedikçe lehimlenmez. Yedeği olmayan parçaları koruyan şey kurallar ve ölçümlerdir:

| Parça | Bozulma yolu | Koruyan adım |
|---|---|---|
| ESP32-S3 kartı | 5 V'un 3V3 rayına ya da bir GPIO'ya değmesi; header lehiminde köprü | Raylarda 5 V yok (Karar 15); ölçüm 5; lehim sonrası bip kontrolü |
| OLED | VCC/GND'yi ters takmak | Ölçüm 0: pin yazısını oku, yazıya göre bağla |
| GY-521 | VCC/GND'yi ters takmak | Aşama 0'da pin yazılarını oku |
| TTP223B | 5 V'tan beslemek | Raylarda 5 V yok; ölçüm 6 |
| Butonlar, pasifler | Pratikte bozulmaz | — |

**Bir parça arızalı çıkarsa:** önce satıcıya yaz (değişim, yeniden siparişten ucuzdur); yedeği olanda önce yedeği kullan. Yeniden alım gerekirse (fiyatlar 14–23 Kasım okumasıdır):

| Parça | Nereden |
|---|---|
| MAX98357A | Komponentci `KSTK-3249` ~114,77 TL (dolara bağlı) + kargo · Robo90 150 TL + kargo · Roboyol 212,16 TL + kargo · Amazon (Alkatronik) 309 TL, kargo ücretsiz |
| MPU6050 GY-521 | Robotronik `A0167` 181,78 TL · Motorobit 247,20 TL |
| Hoparlör | Robotronik `A0297` 83,82 TL · Motorobit 4 Ω 3 W 139,05 TL (4 Ω da çalışır; `>>= 1` satırı yerinde kalmalı) |
| OLED | Direnc.net `DSTK22661` · Robotronik `A0364` (beyaz) 156,88 TL; pin sırasını yazıdan oku |
| TTP223B | Direnc.net `DSTK4355` 15,12 TL · Robotronik `A0560` 15,24 TL |
| Breadboard | Direnc.net `DSTK3861` 59,28 TL · Robotronik `A0036` 52,98 TL |
| Jumper, header, soket | Robotronik: jumper 43,42 TL · header 4,04 TL · `KJ0056` 29,29 TL |
| INMP441 | Önce yedek; yalnızca Direnc.net `18575` |
| ESP32-S3 N16R8 | Direnc.net `DSTK22852` 635,16 TL · Robotronik `A0921` 530,80 TL (fotoğrafını bizim kartla karşılaştırmadan alma) |
| Lehim teli | Robotronik `LHM0032` 148,45 TL · Direnc.net 10 gr 52,93 TL |

**Kullanılmadan kalabilecekler (bilinçli):** yedek mikrofon ve amfi (bir şey bozulmazsa), 220 µF ×2 (3V3 düşmezse), dişi-erkek jumper'ların çoğu (B yolu gerekmezse), 100 nF'lerin çoğu. Fazla dirençler lehim pratiğinde kullanılır.

---

## 3. Pin haritası

| İşlev | GPIO | Not |
|---|---|---|
| Mikrofon WS | 4 | INMP441 |
| Mikrofon SCK | 5 | INMP441 |
| Mikrofon SD | 6 | INMP441 (veri girişi) |
| Amfi DIN | 7 | MAX98357A (veri çıkışı) |
| Amfi BCLK | 15 | MAX98357A |
| Amfi LRC | 16 | MAX98357A |
| Amfi SD | 17 | **4,7 kΩ seri**; SD → **10 kΩ → GND**; `setup()` ilk satırda LOW |
| Buton 1 (bas-konuş) | 40 | `INPUT_PULLUP`, diğer uç GND |
| Buton 2 (mod) | 39 | `INPUT_PULLUP`, diğer uç GND |
| I2C SDA (OLED + GY-521) | 41 | |
| I2C SCL (OLED + GY-521) | 42 | |
| TTP223B SIG | 47 | `INPUT`, HIGH = dokunuş; VCC = 3V3 |
| RGB LED (kart üstü) | 48 (ya da 38) | Kritik değil |
| GY-521 AD0 | GND | Adres 0x68 |

GPIO 39–42 normal GPIO olarak serbesttir. GPIO 47/48 N16R8 kartta 3,3 V seviyesindedir.

**Dokunulmayacak pinler:** 0, 3, 45, 46 (açılış ayarı) · 19, 20 (USB) · 43, 44 (UART0) · 35, 36, 37 (flash/PSRAM) · 18 · 21 · **5V pini**.

```cpp
micI2S.setPins(5, 4, -1, 6);    // yalnızca alıcı (mikrofon)
ampI2S.setPins(15, 16, 7, -1);  // yalnızca verici (amfi)
micI2S.begin(I2S_MODE_STD, 16000, I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO, I2S_STD_SLOT_LEFT);
ampI2S.begin(I2S_MODE_STD, 16000, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO, I2S_STD_SLOT_BOTH);
```

Önce mikrofon, sonra amfi başlatılır.

---

## 4. Güç düzeni

```
KABLO 1 (veri + güç)                          KABLO 2 (yalnızca güç)
Laptop USB-A portu                            Laptopun başka bir USB-A portu
   │ USB-A → USB-C veri kablosu                  │ USB-A → USB-C kablo
   ▼                                             ▼
Kartın "USB" yazan portu                      Type-C dişi soket (KJ0056)
   │                                             ├─ + teli ──► AMFİ VIN satırı ──┬─ 470 µF (+)
   ├─ 3V3 pini ──► breadboard 3V3 rayları        │                              └─ 100 nF
   └─ GND pini ──► breadboard GND rayları        └─ − teli ──► AMFİ GND satırı ──┴─ 470 µF (−)
                          ▲                                          │
                          └────────── GND jumper'ı (ZORUNLU) ────────┘
```

**Dört kural:**
1. **Amfinin 5 V satırı tek başına durur.** Raylara, 3V3'e, kartın 5V pinine bağlanmaz. Orada yalnızca soketin + teli, amfinin VIN pini ve kondansatörlerin + bacağı vardır. Satırın yanına kırmızı kalemle "5V" yazılır.
2. **GND jumper'ı zorunludur.** Amfi ile kartın ortak referansı yalnızca bu teldir; takılı değilse ses çıkmaz ya da cızırtı gelir.
3. **Takma sırası:** önce Kablo 2 (amfi), sonra Kablo 1 (kart). Sökme sırası tersi. Sıra unutulursa 4,7 kΩ seri direnç amfiyi korur.
4. **Kablo değiştirirken ve lehim yaparken iki USB de çekilidir.**

**Neden iki kablo?** Hoparlör akımı kartın USB hattından geçmesin, Wi-Fi'nin akım tepeleriyle üst üste binip kartı resetlemesin diye. Amfinin ses girişleri (LRC, BCLK, DIN) beslemesiz durumda bile 6 V'a dayanır; bu yüzden kart açıkken amfinin kapalı olması sorun değildir.

**Yasak:** kartın 5V pinine dışarıdan 5 V vermek; amfiyi 3V3'ten beslemek (kartın regülatörünü zorlar, reset attırır).

---

## 5. Kablolama tablosu

Kart iki breadboard'un arasına oturur (Bölüm 6). Kartın bir yanındaki **BB-A**'ya mikrofon, öbür yanındaki **BB-B**'ye amfi, OLED, GY-521, TTP223B ve butonlar yerleşir. İki breadboard'un dış kenar rayları: kırmızı çizgi = 3V3, mavi çizgi = GND.

| # | Nereden | Nereye | Tel |
|---|---|---|---|
| 1 | Kart 3V3 | BB-A 3V3 rayı | E-E |
| 2 | Kart GND | BB-A GND rayı | E-E |
| 3 | BB-A 3V3 rayı | BB-B 3V3 rayı | E-E |
| 4 | BB-A GND rayı | BB-B GND rayı | E-E |
| 5–7 | INMP441 VDD / GND / L/R | 3V3 rayı / GND rayı / GND rayı | E-E ×3 |
| 8–10 | INMP441 WS / SCK / SD | Kart 4 / 5 / 6 | E-E ×3 |
| 11–13 | MAX98357A DIN / BCLK / LRC | Kart 7 / 15 / 16 | E-E ×3 |
| 14 | Kart 17 | BB-B'de boş bir satır ("SD-ön") | E-E |
| 15 | "SD-ön" satırı | MAX98357A SD satırı | **4,7 kΩ direnç** |
| 16 | MAX98357A SD satırı | GND rayı | **10 kΩ direnç** (bacak yetmezse + E-E) |
| 17 | MAX98357A GND satırı | BB-B GND rayı | E-E (**zorunlu GND jumper'ı**) |
| 18 | Soket + teli | MAX98357A VIN satırı | Lehimli pin |
| 19 | Soket − teli | MAX98357A GND satırı | Lehimli pin |
| 20 | 470 µF | VIN satırı (+) ↔ GND satırı (− şeritli bacak) | — |
| 21 | 100 nF | VIN satırı ↔ GND satırı | — |
| 22 | 100 nF | BB-B'de 3V3 rayı ↔ GND rayı (OLED ve GY-521'in yakını) | — |
| 23 | 100 nF (isteğe bağlı) | INMP441 VDD satırı ↔ GND satırı (modülde zaten bir kondansatör var) | — |
| — | MAX98357A GAIN | **Boş** | — |
| 24–25 | OLED VCC / GND | 3V3 rayı / GND rayı (**yazıya göre!**) | E-E ×2 |
| 26–27 | OLED SDA / SCL | Kart 41 / 42 | E-E ×2 |
| 28–29 | GY-521 VCC / GND | 3V3 rayı / GND rayı | E-E ×2 |
| 30–31 | GY-521 SDA / SCL | OLED'in SDA / SCL satırları | E-E ×2 |
| 32 | GY-521 AD0 | GND rayı | E-E |
| 33–34 | TTP223B VCC / GND | 3V3 rayı / GND rayı | E-E ×2 |
| 35 | TTP223B SIG | Kart 47 | E-E |
| 36–37 | Buton 1 | Kart 40 / GND rayı | E-E ×2 |
| 38–39 | Buton 2 | Kart 39 / GND rayı | E-E ×2 |
| 40 | Hoparlör | Amfinin hoparlör çıkışı (+ / −): klemens ya da doğrudan lehim; breadboard'a takılmaz | **2** E-E jumper (her tele bir tane, ~19 cm) |

**Sayım:** 31 erkek-erkek tel; 10 kΩ'un bacağı yetmezse 32; hoparlör için 2 = 34. Bazı breadboard'larda raylar ortadan bölünmüştür (çizgide boşluk görürsün); her bölünme için 1 köprü teli daha (en çok 4). Toplam en çok **38**; 80 tel rahat yeter.

**Buton yönü:** 4 bacaklı buton breadboard'un orta oluğuna ata biner gibi oturur. Bacaklar ikişer ikişer içten bağlıdır; kabloları **çapraz** iki bacağa takarsan yön hatası olmaz.

---

## 6. Kartın breadboard'a yerleşimi

Kartın iki pin sırası arası **25,4 mm** (Espressif ESP32-S3-DevKitC-1 çizimi; bu kart aynı yerleşimde). 830'luk tek breadboard'da kart bir yandaki bütün delikleri kapatır, o yandaki pinlere tel takılamaz. Bu yüzden kart iki breadboard'un arasına oturur.

**Kutudan çıkınca kontrol (güç yok):** Header lehimliyse kartı bir breadboard'un **b ve j** sütunlarına hafifçe oturt. Zorlamadan giriyorsa ölçü 25,4 mm'dir.

**A yolu — iki breadboard (birincil):** BB-A ile BB-B'yi yan yana koy. Kartın bir pin sırası BB-A'nın BB-B'ye en yakın terminal sütununa, öbür sırası BB-B'nin BB-A'ya en yakın sütununa oturacak şekilde aradaki mesafeyi ayarla; her pinin yanında dört boş delik kalır. Aradaki güç rayları yaklaşmayı engelliyorsa birbirine bakan iki kenardan en az birinin rayını sök (çoğu 830'lukta raylar geçmelidir; alttaki yapışkan kâğıdı maket bıçağıyla kesmek gerekebilir). Breadboard'ların kenarındaki geçme çıkıntılarıyla birbirine tam kilitlenince kart iki tarafa oturuyorsa öyle kullan; oturmuyorsa kilitlemeden mesafeyi ayarla.

Hizalayınca iki breadboard'u **ortak sert tabana** izole bantla ya da yapışkan arkalarıyla sabitle, sonra kartı tak. Masaya değil tabana: sallama testinde bütün devre tabanla birlikte kaldırılıp sallanır; breadboard'lar birbirine göre kayarsa kartın pinleri eğilir.

**Bizim breadboard'lar:** Ürün sayfası rayların sökülüp sökülmediğini yazmıyor. Aşama 0'da kenardaki güç rayı şeridini parmakla hafifçe yana it: ayrı bir şerit gibi oynuyorsa sökülür. Sökülmüyorsa güç vermeden dene: kartın iki pin sırası iki breadboard'un kenardaki terminal sütunlarına aynı anda giriyor mu? Giriyorsa A yolu, girmiyorsa zorlamadan B yolu.

**B yolu — dişi-erkek jumper (her durumda çalışır):** Kartı breadboard'a takma; pinleri yukarı bakacak şekilde breadboard'larla aynı tabana bantla ve 14 bağlantıyı (3V3, GND, 4, 5, 6, 7, 15, 16, 17, 39, 40, 41, 42, 47) **dişi-erkek** jumper'larla breadboard'a taşı. Bu jumper'lar siparişte. Sallama testi tabanla birlikte yapılır.

**Kartın 5V pini:** Hangi yolda olursa olsun boş kalır.

**Kart header'ı lehimsiz gelirse:** iki 22'lik header şeridini tek bir breadboard'un **b ve j** sütunlarına tak, kartı üstüne oturt, öyle lehimle (Bölüm 12). Pinler dik ve doğru aralıkta kalır.

---

## 7. Amfinin 5 V girişi

**Yol 1 — Type-C soket (birincil):**
1. Soketin ucundaki beyaz fişi kes; iki telin ucunu 5 mm soy ve kalayla (Bölüm 12).
2. Header şeridinden iki **tek pin** ayır; her telin ucuna bir pin lehimle, lehimi izole bantla sar.
3. Hiçbir yere takmadan: Kablo 2'yi sokete ve laptopun boş bir USB-A portuna tak. Multimetre DC V (20) kademesinde kırmızı probu bir pine, siyahı öbürüne değdir.
   - **+4,75…+5,25 V** okuyorsan kırmızı probun değdiği pin **+**'dır. O tele "+5V" yazılı küçük bir kâğıt etiket sar.
   - Eksi işaretli okuyorsan diğer tel +'dır.
   - 0 V okuyorsan kablo USB-A uçlu değil ya da yalnızca veri taşıyor; başka kablo dene.
4. Kablo 2'yi çek. + pini amfinin VIN satırına, − pini amfinin GND satırına tak.

Tellerin rengine güvenme, ölç: amfinin ters gerilim koruması yoktur.

**Yol 2 — kesik USB kablosu (0 TL):** kullanılmayan bir USB-A kabloyu USB-A ucundan 25–30 cm bırakarak kes. Dış kılıfı 3 cm soy; veri tellerini (beyaz/yeşil) ve varsa örgüyü farklı boylarda kısa kesip ayrı ayrı bantla. Kırmızı ve siyah telin uçlarına birer pin lehimle, bantla, kılıfı breadboard'un kenarına bantla. Sonra Yol 1'in 3. ve 4. adımları (renge güvenme, ölç).

**Son çare — IN-OUT köprüsü:** yalnızca iki yol da iki kez denenip çalışmadıysa. İki USB çekili; kartın IN-OUT pedlerini bir damla lehimle birleştir. Yalnızca Kablo 1 takılıyken kartın 5V pininde **4,4–5,1 V** okunmalı (~3,3 V okursan bu yolu kullanma). Amfi VIN'i kartın 5V pinine bağlanır; soket kullanılmaz. Bu durumda kartın 5V pinine asla dışarıdan gerilim verilmez ve ölçüm 11 (3V3 ≥ 3,0 V) mutlaka yapılır.

---

## 8. Temel kararlar

| # | Karar | Neden |
|---|---|---|
| 1 | **Amfi 5 V'u ayrı USB kablosundan alır** (Kablo 2, Type-C soket). VIN–GND arasında 470 µF + 100 nF. Amfi GND'si GND rayına jumper'la bağlanır. | Hoparlör akımı kartın USB hattından geçmez. Amfinin ses girişleri beslemesizken de 6 V'a dayanır. |
| 2 | **GPIO 17 → 4,7 kΩ seri → SD; SD → 10 kΩ → GND.** | SD pininin üst sınırı amfi beslemesi + 0,3 V'tur; amfi kablosu takılı değilken GPIO 17 HIGH olursa seri direnç akımı ~0,6 mA'de tutar. Seviyeler: HIGH'da SD ≈ 2,18 V (amfi açık), LOW'da ≈ 0,015 V, açılışta pin boştayken ≈ 0,045 V (ikisi de < 0,08 V, amfi kapalı). Örnekler iki kanala da kopyalandığı için hangi kanalın seçildiği önemsizdir; yalnızca açık/kapalı önemlidir. |
| 3 | **Kartın 5V pini kullanılmaz; IN-OUT köprüsü lehimlenmez** (son çare hariç, Bölüm 7). | Köprü kapanınca USB 5 V'u pine çıkar ve dışarıdan 5 V tehlikeli olur. |
| 4 | **IDE ayarları Bölüm 14'teki gibidir.** | Yanlış PSRAM ayarında kart bozuk sanılır. |
| 5 | **TTP223B yalnızca 3V3'ten beslenir.** | Çıkışı besleme seviyesindedir; 5 V'ta GPIO 47'ye 5 V gider. |
| 6 | **3V3 hattına varsayılan olarak büyük kondansatör takılmaz.** Hoparlör çalarken 3V3 < 3,0 V ölçülürse 220 µF eklenir. | Amfi ayrı kablodan beslendiği için 3V3 yalnızca kartı ve küçük modülleri taşır. |
| 7 | **GY-521 doğrudan 3V3'ten beslenir.** | Modül 3–5 V kabul eder; üstündeki regülatörün düşümü birkaç milivolttur. |
| 8 | **Mikrofon ve amfi için iki ayrı `I2SClass` nesnesi; kullanılmayan veri pini −1.** | Tek nesne iki yönü aynı ayarla açar; mikrofon 32-bit, amfi 16-bit. ESP32-S3'te alıcı ve verici saatleri bağımsızdır. |
| 9 | **Ses her yolda 16 kHz, 16-bit, mono PCM.** | MAX98357A 16 kHz'i destekler, 24 kHz'i desteklemez. ElevenLabs'ten `output_format=pcm_16000` ile doğrudan 16 kHz istenir; yedek Edge-TTS'in varsayılanı 24 kHz olduğu için ffmpeg ile çevrilir. |
| 10 | **Gemini: `gemini-3.5-flash-lite` (ana), `gemini-3.8-flash` (yedek). Ses: ElevenLabs `eleven_flash_v2_5` (ana), `edge-tts>=7.3.1` (yedek).** | Ana model ses girdisini kabul ediyor. Ücretsiz katman limitleri değişebilir; AI Studio'da kontrol edilir. ElevenLabs ücretsiz planı aylık 10.000 kredi verir, ticari kullanım içermez ve kaynak gösterilmesini ister; Voice Library sesleri ücretsiz planda API'den kullanılamaz, bu yüzden hazır (premade) bir ses seçilir. Kota biterse köprü Edge-TTS'e geçer. |
| 11 | **Bulanık mantık Mamdani:** çıktı kümeleri trapez/üçgen, evren 0–100, singleton yok; durulaştırma centroid. | Singleton çıktı ağırlıklı ortalamaya (Sugeno) dönüşür. |
| 12 | **RoboEyes eşlemesi:** üzgün → TIRED · şaşkın → `setSweat(true)` + `open(1,1)` · başı dönmüş → `anim_confused()` · düşünüyor → `setCuriosity(true)`. | Kütüphanenin hazır ruh hâlleri TIRED, ANGRY, HAPPY, DEFAULT'tur. |
| 13 | **Asıl yedek çevrimdışı moddur;** sabit cümleler PROGMEM'de (flash), FFat yok. | Dış bağımlılık yok; 3 cümle ≈ 192 KB, 3 MB'lık uygulama alanına sığar. |
| 14 | **Modül header'ları lehimlenir; yedek modüller gerekmedikçe lehimlenmez.** Kart header'ı lehimsiz gelirse tek breadboard'un b ve j sütunlarında lehimlenir. | Header pinleri asıl parçalara ve karta yeter; yedekler iade ya da sonradan kullanım için temiz kalır. |
| 15 | **Breadboard raylarında 5 V yok.** Raylar yalnızca 3V3 ve GND taşır. | Tek kartımız var; 5 V'un bir GPIO'ya ya da 3V3'e değmesi kartı bitirir. |
| 16 | **Hoparlöre iki erkek-erkek jumper** (her tele bir tane). Amfi tarafı klemense vidalanır, klemens yoksa amfinin + / − pedlerine lehimlenir. Amfinin hoparlör çıkışı breadboard'a takılmaz. | Hoparlör çıkışı 7 pinlik header sırasında değil, ayrı pedlerdedir. |
| 17 | **Hoparlör 8 Ω 3 W.** | Amfi 5 V'ta 8 Ω'a en fazla 1,8 W verir; hoparlör hiçbir seviyede zorlanmaz, akım 4 Ω'a göre yarıdır. |
| 18 | **Lehimi ekip yapar:** önce pratik, sonra kolaydan zora (Bölüm 12). | Okul laboratuvarı kullanılamıyor; aletler alındı. |
| 19 | **Sunumda bulanık mantık:** "Ön prototipte hızlı deneme için Sugeno, finalde eFLL ile Mamdani + centroid." Yedek plan (Bölüm 9.8) planlanan sunumun parçası değildir; kullanılırsa hocaya açıkça söylenir ve kaynağı gösterilir. | Hazır kod kaynak gösterilerek kullanılır. |

---

## 9. Yazılım

### 9.1 Mimari

- **ESP32 (Arduino core 3.3.0+):** `uiTask` Core 1'de (ekran, sensörler, durum makinesi), `netTask` Core 0'da (Wi-Fi, HTTP, ses kaydı ve çalma). Görevler kuyruk ve mutex ile haberleşir; `Wire`'a yalnızca `uiTask` dokunur.
- **Köprü (laptop, Python/Flask):** ses → Gemini (yazıya dökme + cevap tek çağrıda) → ElevenLabs (`pcm_16000`, doğrudan 16 kHz PCM; yedek: Edge-TTS `tr-TR-EmelNeural` → ffmpeg) → ESP32.
- **Kütüphaneler:** FluxGarage RoboEyes, Adafruit SSD1306, ArduinoJson, eFLL, WebServer, Preferences. MPU6050 kütüphanesiz ham `Wire` ile okunur.

### 9.2 Durum makinesi

```
IDLE (göz kırpma)
 ├─ Buton 1 basılı → LISTENING (amfi SD = LOW)
 ├─ TTP223B dokunuş → HAPPY
 └─ Sallanma → DIZZY          ← yalnızca boşta durumlardan (IDLE, HAPPY, SLEEPY)

LISTENING → (bırakıldı) THINKING → (cevap geldi) TALKING (amfi SD = HIGH)
TALKING → duyguya göre HAPPY / SAD / SURPRISED (3 sn) → IDLE
IDLE → 60 sn ilgisizlik → SLEEPY
LISTENING, THINKING ve TALKING sırasında sallama yok sayılır.
```

### 9.3 Bulanık mantık

- **Girdiler (3):** sevilme sıklığı (son 60 sn'deki dokunuş), sallanma şiddeti, ilgisizlik süresi.
- **Çıktılar:** mutluluk ve enerji (0–100, trapez/üçgen kümeler), saniyede bir hesaplanır.
- Kural tabanı girdi uzayının tamamını kapsar (kümeler örtüşür); böylece her durumda en az bir kural ateşlenir. eFLL'de hiçbir kural ateşlenmezse çıktı 0 döner.
- Bütün `Fuzzy*` nesneleri `setup()`'ta bir kez oluşturulur; `loop()` içinde `new` yapılmaz.
- Sunumda `isFiredRule()` ile ateşlenen kurallar seri porttan gösterilir.

### 9.4 Ses zinciri

1. ElevenLabs → `POST /v1/text-to-speech/<voice_id>?output_format=pcm_16000` (model `eleven_flash_v2_5`, anahtar `xi-api-key` başlığında) → 16 kHz s16le mono, ffmpeg gerekmez. `pcm_16000` alınamazsa mp3 istenir ve ffmpeg ile 16 kHz'e çevrilir.
2. Hata ya da kota biterse Edge-TTS (`tr-TR-EmelNeural`) → ffmpeg → 16 kHz.
3. Hata ya da ağ yoksa PROGMEM sabit cümleler (Ek C ile üretilir; üretimde -6 dB).

2 saniyelik cümle ≈ 64 KB; 3 cümle ≈ 192 KB.

### 9.5 Köprü

- `POST /ask` — gövde ham PCM s16le 16 kHz mono; `Content-Type: application/octet-stream`; `Content-Length` zorunlu (en fazla 192.000 bayt = 6 sn). Başlık `X-Ruh-Hali: M=72;E=30` (yalnızca ASCII).
  Cevap: `{"id":"a1b2","duyulan":"…","cevap":"…","duygu":"mutlu","ekran":"Merhaba! Bugun...","pcm_bytes":123456}`
- `GET /audio/<id>` — ham PCM, `Content-Length` dolu. ESP32 önce JSON ile yüzü ve metni günceller, sonra sesi çeker.
- `GET /ping` — sağlık testi; yanıt yoksa çevrimdışı mod.
- **Gemini çağrısı:** ses tek çağrıda gider; yazıya dökülmüş metin, cevap, duygu ve ekran metni birlikte döner. `response_mime_type="application/json"` ve bu dört alanlı bir şema verilir. `temperature`, `top_p`, `top_k` gönderilmez (Google, Gemini 3.x'te varsayılanların değiştirilmemesini öneriyor). Ana model varsayılan olarak en düşük düşünme seviyesindedir; yedek modelde düşünme seviyesi `minimal` (desteklemiyorsa `low`) verilir.
- **Sistem talimatı:** cevap Türkçe, en fazla 2 kısa cümle (~25 kelime). `ekran` alanında Türkçe harfler ASCII'ye çevrilir (ğ→g, ş→s, ı→i, İ→I, ö→o, ü→u, ç→c); en fazla 4 satır × 21 karakter.
- **Boyut sınırları:** Flask'ta `MAX_CONTENT_LENGTH = 256 * 1024`. `/audio/<id>` bir kez indirilince bellekten silinir (en fazla 10 kayıt). ESP32, `pcm_bytes` 512 KB'ı (~16 sn) aşarsa sesi indirmez, çevrimdışı cümle çalar.

#### Telefon kumandası (planlanan)

- **Rol:** Pıtırcık yalnız çalışmayı canlandıran bir masa arkadaşıdır: masadayken sesle, uzaktayken telefonla yönetilir. Telefon, Pıtırcık'ın uzaktan kumandasıdır.
- **Adım 1, Telegram botu:** Köprüdeki Python sürecine eklenir (`python-telegram-bot`, uzun yoklama; laptopa dışarıdan bağlantı açmak gerekmez). Bot jetonu ortam değişkeninde tutulur (`TELEGRAM_BOT_TOKEN`); yalnızca izin verilen sohbet kimlikleri komut verebilir (`TELEGRAM_IZINLI`).
- **Komutlar:** `/durum` (yüz, mutluluk M, enerji E, sıcaklık) · `/sor <metin>` (cevap hem robotta ekran + ses olarak hem Telegram'da) · `/mesaj <metin>` (ekrana yazar ve söyler) · `/sessiz` · `/uyut` · `/uyandir` · `/yuz <ad>`.
- **Köprü ↔ cihaz:** ESP32 `netTask` köprüye 2 sn'de bir `GET /komut` diye sorar (bekleyen komut varsa JSON döner) ve durumunu `POST /durum` ile bildirir; ESP32'de sunucu açmaya gerek kalmaz. `/sor` yazılı soruyu Gemini'ye metin olarak gönderir; ses yine ElevenLabs'ten 16 kHz gelir.
- **Adım 2, kendi uygulamamız:** Aynı köprü uçlarını kullanan bir mobil uygulama (ör. Flutter); Telegram botu çalıştıktan sonra yapılır.

### 9.6 Uygulama kuralları

| Konu | Kural |
|---|---|
| Köprü zaman aşımı | `/ask`: `setConnectTimeout(5000)`, `setTimeout(25000)` · `/ping`: `setTimeout(2000)`. Beklerken yüz THINKING animasyonunda. |
| Ekran yoksa | 0x3C yoksa 0x3D denenir; ikisi de yoksa `oledOk=false` ile devam edilir. |
| PSRAM hatası | `ps_malloc` NULL dönerse hangi IDE ayarının yanlış olduğunu yazan mesaj, sonra dur. |
| Görev yığını | UI 8 KB, ağ 16 KB ile başlanır; `uxTaskGetStackHighWaterMark()` ile ölçülür. |
| Paylaşılan metin | `strncpy` + son bayta `'\0'`. |
| Dokunuş sayımı | `unsigned long petTimes[10];` son 60 sn penceresi. |
| Flask | `debug=True` ise `use_reloader=False`; `host="0.0.0.0"`. |
| Ses seviyesi | Köprüden gelen PCM çalınmadan önce `>>= 1` (yarım genlik). PROGMEM cümleler zaten -6 dB üretildiği için bu satırdan geçmez. Ses az gelirse `>>= 1` kaldırılır; 8 Ω hoparlörde tam genlik de güvenlidir. |
| Kayıt sınırı | `REC_MAX_BYTES = 16000*2*6` (192.000 bayt) = 6 sn; ekranda sınır göstergesi. |
| Seri port | `while (!Serial)` döngüleri her zaman zaman aşımlıdır. |
| OLED metni | Yalnızca ASCII `ekran` alanı yazılır (varsayılan font Türkçe harfleri bozar); `textSize(1)`'de satır 21 karakter, en fazla 4 satır. |
| Ekran ve I2C hızı | `Wire.setClock(400000)` (gürültü varsa 200000). Tam ekran gönderimi 400 kHz'de ~24 ms: ekran ~20–25 FPS (40–50 ms'de bir), butonlar ve MPU 10–20 ms'de bir okunur. |
| RoboEyes | `update()` ekranı kendisi temizleyip gönderir: göz ekranına metin eklenmez. Cevap metni TALKING'de ayrı metin ekranında; mutluluk/enerji değerleri mod butonuyla açılan bilgi ekranında ve seri portta. |
| MPU6050 | Kütüphanesiz ham `Wire`. `Adafruit_MPU6050` kullanılmaz: yalnızca WHO_AM_I = 0x68 kabul eder, klon sensörde başarısız olur. |

### 9.7 Demo günü ağ kontrol listesi

1. Üniversite Wi-Fi'ı (eduroam) ESP32 ile kullanılmaz; **telefon hotspot'u, 2,4 GHz** açılır.
2. Laptop ve ESP32 aynı hotspot'a bağlanır.
3. Laptopun IP'si değişebilir: köprü açılırken IP'yi ekrana yazar; ESP32'de IP seri porttan girilip `Preferences` ile saklanır.
4. Windows Güvenlik Duvarı'nda Python'a "özel ağ" izni verilir. Kontrol: telefon tarayıcısından `http://<laptop-ip>:5000/ping`.
5. Demodan önce ağ kapatılıp çevrimdışı mod bir kez denenir.

### 9.8 Yedek plan: hazır xiaozhi yazılımı

Ana yazılım demoda çökerse hazır **xiaozhi** yazılımı (`bread-compact-wifi-128x64`, MIT lisanslı) yüklenebilir; pin haritamız onunkiyle aynıdır. Geçerken (güç yokken):

1. TTP223B'nin SIG telini GPIO 47'den çıkar (xiaozhi bu pini düğme sanar; TTP boşta LOW verdiği için sürekli basılı görünür). Arkadaki A pedi lehimlenmez.
2. Amfinin **SD → GND 10 kΩ direncini çıkar.** xiaozhi GPIO 17'yi hiç sürmez; direnç takılıyken amfi kapalı kalır. Çıkarınca SD ≈ 0,45 V olur, amfi açılır. Ses yine yoksa 4,7 kΩ'u da çıkar ve SD satırını bir jumper'la amfinin VIN satırına bağla.
3. Konuşma kartın **BOOT** düğmesiyle başlatılır; breadboard'daki butonlar ses aç/kıs olur.

xiaozhi.me hesabı gerekir. Bu yazılımda dokunma, sallama ve bulanık mantık yoktur; amfi kayıt sırasında susturulmadığı için yankı olabilir. Demodan en az bir hafta önce bir kez denenir, sonra dirençler yerine takılıp ana yazılıma dönülür. **Kullanılırsa hocaya açıkça söylenir** ve xiaozhi kaynak gösterilir.

---

## 10. Ölçüm kapısı

Her ölçüm, montaj sırasında ilgili aşamada yapılır (Bölüm 11). Gerilimler multimetrenin DC V 20 kademesinde, siyah prob GND'de.

| # | Ölçüm | Beklenen | Değilse |
|---|---|---|---|
| 0 | OLED üzerindeki pin yazıları | Hangi pin VCC, hangisi GND okundu | Yazıya göre bağla, şemaya göre değil |
| 1 | Soket tellerinde gerilim (Kablo 2 takılı, amfi bağlı değil) | + telde +4,75…+5,25 V | Ters işaret → teller ters. 0 V → kablo USB-A uçlu değil ya da soket arızalı |
| 2 | Kart tek başına: 3V3 pini | 3,2–3,4 V | Kart şüpheli; satıcıya dön |
| 3 | Kart tek başına: 5V pini (bilgi) | ~0–2 V | Normal; bu pin kullanılmaz |
| 4 | `ESP.getPsramSize()` | 8.388.608 | IDE ayarı yanlış (Bölüm 14) |
| 5 | Güç yokken süreklilik: amfi 5 V satırı ↔ 3V3 rayı | Süreklilik **yok** | Yanlış delik; düzelt |
| 6 | TTP223B VCC | ≈ 3,3 V | 5 V ise beslemeyi 3V3'e al |
| 7 | SDA/SCL boşta | ≈ 3,3 V | 5 V görürsen kartı sök, modül beslemesini kontrol et |
| 8 | Amfi VIN–GND | ≈ 5 V | Soket ya da kablo |
| 9 | Amfi SD pini, GPIO 17 LOW iken | < 0,08 V | 10 kΩ takılı mı? Takılıysa modüldeki pull-up 1 MΩ yerine 100 kΩ olabilir: 10 kΩ yerine **iki 4,7 kΩ paralel** (≈ 2,35 kΩ) tak → LOW ≈ 0,076 V, HIGH ≈ 1,1 V (amfi açık) |
| 10 | Donanım testi (Ek A) | Bütün satırlar PASS | FAIL olan kalem düzeltilir |
| 11 | Hoparlör çalarken 3V3 | ≥ 3,0 V | 3V3–GND arasına 220 µF |

---

## 11. Montaj sırası

**Değişmez kural:** her tel takılıp çıkarılırken ve lehim yapılırken iki USB de çekilidir. Her aşamanın sonunda dur ve test et; parçaları birer birer eklemek, bir sorunun hangi parçadan geldiğini hemen gösterir.

**Aşama 0 — Kutu açılışı (güç yok)**
- [ ] Dış ambalajın fotoğrafı; ezik ya da yırtık varsa kargo görevlisine söyle. Paketleri say: Direnc.net 15 kalem / 126 adet, Robotronik 8 kalem, Komponentci 2 amfi. Eksik ya da kırık varsa aynı gün fotoğrafla satıcıya yaz.
- [ ] Multimetre: pili tak. Bip kademesinde iki probu birbirine değdir → ötmeli (bip zayıfsa ekranda 000'a yakın sayı da süreklilik demektir). DC V 20 kademesinde → 0,00. Kırmızı prob "VΩmA", siyah "COM" girişinde; "10A" girişi kullanılmaz.
- [ ] ESP32 modülünün metal kapağında **N16R8** yazıyor mu? Farklıysa kullanmadan iade. Header lehimli mi? Fotoğraf çek.
- [ ] Header lehimliyse kartı güç vermeden bir breadboard'un b ve j sütunlarına hafifçe oturt (Bölüm 6).
- [ ] **Header lehimsizse:** başka hiçbir header kesilmeden önce iki 1×40 şeridin her birinden 22'lik birer parça ayır, "ESP32" yazıp kenara koy. Lehimden önce lehim fitili ve flux al (Bölüm 2.3).
- [ ] Breadboard rayları sökülüyor mu (Bölüm 6)? A ya da B yolu kararını yaz. Sert tabanı hazırla.
- [ ] OLED'in pin yazılarını sırasıyla kâğıda yaz (ör. `GND VCC SCL SDA`). **Bundan sonra OLED bu yazıya göre bağlanır.**
- [ ] Amfinin pin yazılarını oku (LRC, BCLK, DIN, GAIN, SD, GND, Vin). Header ve yeşil klemens karta lehimli mi, poşette ayrı mı?
- [ ] GY-521'in pin yazılarını oku (VCC, GND, SCL, SDA, XDA, XCL, AD0, INT).
- [ ] TTP223B'nin arkasındaki A ve B pedleri açık mı? Açık kalacak. Pinleri lehimli mi?
- [ ] INMP441'in pin yazılarını oku ve küçük **ses deliğini** bul: deliğin olduğu yüz lehimde yukarı bakacak.
- [ ] Lehim teli tüpünde "flux", "rosin", "reçine" ya da alaşım (Sn60Pb40, 63/37) yazıyor mu? Not al.
- [ ] İki USB kablodan veri kablosunu belirle, etiketle (Kablo 1).

**Aşama 1 — Lehim (güç yok)** — tarif Bölüm 12
- [ ] Önce pratik (12.4). Pratik bitmeden gerçek modüle havya değmez.
- [ ] Sıra: GY-521 → MAX98357A (+ klemens gerekirse) → TTP223B (gerekirse) → soket telleri (Bölüm 7) → hoparlör → INMP441 → kart (yalnızca lehimsiz geldiyse).
- [ ] Her modülden sonra: yan yana pinler arasında sürekli bip yok; yakın fotoğraf.
- [ ] Yedek mikrofon ve amfi lehimlenmez.

**Aşama 2 — Kart tek başına (breadboard yok)**
- [ ] Kablo 1'i kartın "USB" yazan portuna ve laptopa tak; yeni bir COM portu görünmeli. Görünmezse öbür portu ("UART/COM") dene; CH343 sürücüsü gerekebilir. O porttan çalışırsan seri çıktı için IDE'de **USB CDC On Boot: Disabled** seç.
- [ ] Bölüm 14 ayarlarıyla boş bir koda `Serial.println(ESP.getPsramSize());` yaz, yükle → **8388608**.
- [ ] 3V3 pini 3,2–3,4 V; 5V pini ~0–2 V.
- [ ] Bu aşama geçmeden hiçbir modül takılmaz; geçmiyorsa kart için satıcıya yaz.

**Aşama 3 — Kartı yerleştir, rayları kur**
- [ ] İki breadboard'u sert tabana sabitle; kartı yerleştir (Bölüm 6). Tel 1–4.
- [ ] Rayların çizgisinde ortada boşluk varsa iki yarıyı jumper'la köprüle.
- [ ] 100 nF'yi BB-B'nin 3V3 ve GND raylarına tak (tel 22).
- [ ] Süreklilik: 3V3 rayı ↔ GND rayı sürekli bip **yok** (kondansatör yüzünden bir an ötmesi normal).
- [ ] Kablo 1'i tak: iki breadboard'un 3V3 rayında, rayın iki ucunda da 3,3 V.

**Aşama 4 — OLED**
- [ ] Tel 24–27 (yazıya göre). Güç ver; SDA ve SCL'de ≈ 3,3 V.
- [ ] Donanım testini (Ek A) yükle; Serial Monitor'de bir harf yazıp Enter'a bas. "OLED bulundu" ve "OLED komutları kabul etti" PASS; ekran 1,5 sn tamamen yanar. Henüz takılmayan parçaların satırları FAIL verir, bu aşamada normaldir. Ekran yanmadıysa Ek B'yi dene.

**Aşama 5 — GY-521**
- [ ] Tel 28–32 (VCC/GND yazıya göre). Test: MPU bulundu, WHO_AM_I ve ivme satırları PASS.

**Aşama 6 — TTP223B ve butonlar**
- [ ] Tel 33–39. TTP223B VCC ≈ 3,3 V ölç.
- [ ] Test: butonlar boşta HIGH, TTP boşta LOW; etkileşimli testte Buton 1, Buton 2 ve dokunma PASS.
- [ ] **Buraya kadar gelen donanım Katman 1 için yeterlidir.** Kod yazmaya paralel başlanabilir.

**Aşama 7 — Mikrofon**
- [ ] (İsteğe bağlı) 100 nF'yi mikrofonun VDD ve GND satırları arasına tak (tel 23).
- [ ] Tel 5–10. Test: "Mikrofon canlı" PASS (konuşmanın AC RMS'i ≥ 3 × sessiz taban). Seri ekrandaki DC değeri büyük olsa da sorun değildir; test DC'yi çıkarır.

**Aşama 8 — Amfi ve hoparlör**
- [ ] Güç yokken: amfiyi tak; tel 11–17, 20, 21; hoparlörü bağla. Soket pinlerini henüz takma.
- [ ] Süreklilik: amfi VIN satırı ↔ 3V3 rayı **yok**; VIN ↔ GND sürekli bip **yok** (470 µF dolarken bir an ötmesi normal).
- [ ] Soket pinlerini tak (tel 18–19). Kablo 2'yi tak: VIN–GND ≈ 5 V. Windows "USB bağlantı noktasında güç dalgalanması" uyarısı verirse kondansatör ilk anda fazla akım çekmiştir, zarar yoktur: kabloyu çıkar, birkaç saniye bekle, yeniden tak; sürerse 470 µF yerine 220 µF dene.
- [ ] Kablo 1'i tak. Teste başlamadan (Enter'dan önce) SD pini < 0,08 V (ölçüm 9).
- [ ] Test: hoparlörden **yarım saniyelik 1 kHz** ton. Ton çeyrek saniye kadar kısa ve bir oktav tiz (≈ 2 kHz) çıkarsa ses ayarı yanlıştır, Katman 2'ye geçme. İstersen telefona frekans ölçer uygulaması kurup ~1.000 Hz oku.
- [ ] Ton yerine bozuk, cızırtılı ses geliyorsa ve kablolama doğruysa modülde MAX98357**B** çipi olabilir: çipin yazısını telefonla yakınlaştırıp oku, yedek amfiyi dene, satıcıya yaz.

**Aşama 9 — Tam test**
- [ ] Testte **bütün satırlar PASS**.
- [ ] Ton çalarken 3V3 ≥ 3,0 V. Altındaysa 220 µF'yi kartın 3V3–GND pinlerinin yanına tak (− şeritli bacak GND'ye).
- [ ] Devrenin fotoğrafını çek. Katman 1 koduna geç.

---

## 12. Lehim rehberi

Hiç lehim yapmamış biri için yazıldı. Bütün lehimler 2,54 mm aralıklı, delikli lehimlerdir.

| İş | Lehim noktası | Ne zaman |
|---|---|---|
| Pratik | ~14 | Her şeyden önce |
| GY-521 header | 8 | 1. iş |
| MAX98357A header (+ klemens) | 7 (+2) | 2. iş |
| TTP223B header | 3 | 3. iş, yalnızca pinleri lehimsizse |
| Soket telleri | 2 | 4. iş |
| Hoparlör telleri | 2 (+2 klemens yoksa) | 5. iş |
| INMP441 header | 6 | 6. iş |
| ESP32 kart header'ı | 44 | Yalnızca lehimsiz geldiyse, en son |

**Oturumlar:** 1. oturum: hazırlık + pratik + GY-521 + MAX98357A (~1,5 saat). 2. oturum: TTP223B + soket + hoparlör + INMP441 (~1 saat). Kart gerekirse ayrı bir oturum. Yorgunken lehim yapma.

### 12.1 Aletler ve ortam

- **Havya:** ucu boşta 400 °C civarına çıkabilir; ucu ve metal gövdeyi asla tutma, yalnızca plastik saptan tut. Fişe takınca 2–3 dakikada ısınır. Elde değilken her zaman sehpada durur; iş yokken fişten çek.
- **Lehim teli:** tüpten 10 cm dışarı çek. Çoğu elektronik lehim telinin içinde reçine (flux) vardır; erirken çıkan ince duman odur. Pratikte lehim pede kolayca yayılmıyor, top oluyorsa ve ucu temizleyip daha uzun ısıtmak da işe yaramıyorsa küçük bir flux alınır.
- **Ortam:** pencere açık, yüzünü dumanın üstüne eğme. Lehim zemini ortada, sehpa yazı yazdığın elin tarafında, sünger sehpanın yanında. Havyanın kablosu çalışma alanından geçmesin. Lehim teli kurşun içerebilir: lehim yaparken yeme-içme, iş bitince ellerini sabunla yıka. Gözlüğün varsa tak. Havya fişteyken masadan ayrılma; iş bitince fişten çek, 15 dakika soğumadan kaldırma.
- **Lehim yaparken hiçbir USB kablosu takılı değildir.**

### 12.2 Havyanın hazırlanması (her oturumun başında)

1. Havyayı sehpaya koy, fişe tak, 3 dakika bekle.
2. Lehim telini uca değdir: hemen erimeli.
3. **Kalaylama:** ucun tamamını biraz lehimle kapla, sonra ıslak süngere hızlıca sür. Uç parlak gümüş kalmalı; kararıp mat olursa lehim tutmaz, tekrarla.
4. Her 3–4 lehimde ucu süngere sil. Havyayı sehpaya bırakmadan önce ucunda küçük bir damla lehim bırak.

### 12.3 Temel teknik — 4 adım, 3–5 saniye

Lehimlenen her zaman iki metaldir: modülün **pedi** (deliğin etrafındaki bakır halka) ve **pin** (ya da tel).

1. **Isıt:** havyanın ucunu pede ve pine **aynı anda** değdir, 1–2 saniye bekle.
2. **Lehim ver:** lehim telini havyanın karşı tarafından pin ile pedin birleştiği yere değdir (havyanın ucuna değil). Az miktar, ~1 saniye: pedi kaplayıp pinin etrafında küçük bir koni olunca yeter.
3. **Önce teli çek, sonra havyayı.**
4. **Kıpırdatma:** 2–3 saniye dokunma; lehim donuyor.

Lehim sıcak yüzeye akar. Lehimi havyanın ucunda eritip pede taşırsan soğuk yüzeye topak olarak yapışır: bağlı görünür ama elektrik geçirmeyebilir (soğuk lehim). **Tek noktada en fazla 5 saniye**; akmıyorsa çek, 5 saniye bekle, ucu temizle, tekrar dene. Havyayı bastırma: baskı ısıyı artırmaz, pedi kaldırır.

### 12.4 Pratik (30–45 dakika)

Malzeme: fazla dirençler, 1 erkek-erkek jumper, header şeridinden 2 pin. Yedek modüller pratikte kullanılmaz.

1. **Tel–tel (en az 10 kez):** iki direncin birer bacağını 1 cm boyunca birbirine sar, birleşimi lehimle. Son 3 tanesi parlak ve düzgün olunca geç.
2. **Tel soyma ve kalaylama:** jumper'ı ortadan kes. Yan keskinin ağzını uçtan 5 mm geride kılıfa hafifçe kapat (teli kesmeyecek kadar), keskiyi sabit tutup teli çek; kılıf çıkar. İnce telleri parmakla bük, 1 saniye ısıtıp lehim ver: uç gümüş renk alıp sertleşir.
3. **Tel–pin (2 kez):** 2'li header parçasını uzun uçları aşağıda breadboard'a tak; kalaylı tel ucunu bir pinin üst ucuna yan yana tutup lehimle. Breadboard plastiğine havya değdirme. Bitince lehimi bantla sar. Bu, soket işinin provasıdır.

**Kontrol:** lehimli tel–tel birleşiminin iki ucu arasında bip **var**; tel ile pin arasında bip **var**; 2'li header'ın iki pini arasında bip **yok**. Fotoğraf çek.

**Header kesim sırası:** 2 şerit × 40 = 80 pin; en kötü durumda (kart lehimsiz) gereken 70, pratikle 72.
- Kart lehimsizse **önce** her şeritten 22'lik bir parça ayır. Kesimde 1 pin harcanabilir; her şeritte en az 17 pin kalır.
- Şerit 1'in kalanından GY-521 (8) + MAX98357A (7); kesim kaybıyla 16 ≤ 17.
- Şerit 2'nin kalanından INMP441 (6) + TTP223B (3) + pratik (2) + soket için 2 tek pin; kesim kayıplarıyla 17 ≤ 17.
- Modülün kendi poşetinden header çıkarsa önce onu kullan.
- 22'lik sıra iki parçadan da olur (ör. 20 + 2); breadboard pinleri hizalı tutar.

### 12.5 Gerçek işler

**Genel header yöntemi** (GY-521, MAX98357A, TTP223B, INMP441):
1. Gereken pin sayısını şeritten ayır (8 / 7 / 3 / 6).
2. Header'ı **uzun uçları aşağıda** breadboard'a tak.
3. Modülü yazılı yüzü yukarı bakacak şekilde header'ın kısa uçlarına geçir.
4. Önce bir uçtaki pini lehimle; modüle yandan bak, yamuksa o pini yeniden ısıtırken yan keskinin sapıyla düzelt (modül ısınır, parmakla tutma).
5. Sonra öbür uçtakini, sonra aradakileri lehimle.
6. Modülü breadboard'dan dik yukarı çek.
7. **Kontrol:** her pinde parlak koni; iki pin arasında köprü yok; yan yana her pin çiftinde sürekli bip **yok** (besleme pinlerinde kondansatör yüzünden bir an ötmesi normal); yakın fotoğraf.

**1. GY-521 (8 pin):** pedleri büyük ve ısıya dayanıklı; ilk gerçek iş için en uygunu.

**2. MAX98357A (7 pin + klemens):** header genel yöntemle. Yeşil klemens poşette ayrı geldiyse: hoparlör ucundaki (+ / −) iki deliğe, tel ağızları dışa bakacak şekilde tak; modülü klemensin üstüne ters çevirip masaya koy, iki pini lehimle. Klemens pinleri kalındır; pedi 3–4 saniye ısıt.

**3. TTP223B (3 pin, gerekirse):** arkadaki A ve B pedlerine lehim değdirme.

**4. Soket telleri:** Bölüm 7, Yol 1, adım 1–3.

**5. Hoparlör:**
1. İki erkek-erkek jumper al (her tele bir tane, ~19 cm). Her birinin bir ucundaki pini kes, 5 mm soy, kalayla.
2. Hoparlörün arkasındaki iki lehim kulakçığına birer tel: deliğinden geçirip kıvır, lehimle. Kâğıt koniye ve koniye giden ince tellere havya değdirme.
3. Hoparlörde + işareti varsa o teli amfinin + ucuna bağla; yoksa yön fark etmez.
4. Amfi tarafı: klemens varsa öbür uçtaki pinleri kes, telleri soy ve kalayla, klemense sok, vidayı sık, hafifçe çekip kontrol et. Klemens yoksa soyulmuş uçları doğrudan amfinin + / − pedlerine lehimle; iki tel birbirine değmesin.
5. Kontrol: multimetre 200 Ω kademesinde iki tel arasında **~8 Ω** (6–9 Ω normal); 0 Ω kısa devre, "1" kopuk demektir.
6. Hoparlörü laptoptan en az 20 cm uzak tut (mıknatısı bazı laptopların kapak sensörünü tetikleyebilir). Daha dolgun ses için yüzü dışarı bakacak şekilde küçük bir karton kutunun ya da kâğıt bardağın ağzına oturt.

**6. INMP441 (6 pin):** en hassas parça, el alıştıktan sonra yapılır.
- **Yön:** ses deliği **yukarı**, mikrofonun metal kapağı **aşağı** (breadboard'a bakar). Header'ın uzun bacakları metal kapaklı yüzden aşağı çıkar; lehim üst yüzde, deliğe yakın yapılır. Ters takılırsa ses boğuk gelir.
- Lehimden önce deliğin üstüne küçük bir kâğıt parçası koyup kenarlarından bantla tuttur (yapışkan deliğe değmesin); bitince çıkar.
- Tek pinde 3 saniyeyi geçme; her pinden sonra 5 saniye ara ver.

**7. ESP32 kart (yalnızca header lehimsiz geldiyse, en son):** iki 22'lik header'ı tek breadboard'un **b ve j** sütunlarına tak, kartı üstüne oturt. Önce dört köşe pini, sonra kalanları; 2–3 molada. Bitince her sıradaki yan yana pin çiftlerinde bip kontrolü (yan yana iki GND ya da iki 3V3 pini arasında bip normaldir, kartta zaten bağlıdırlar). Köprü olursa lehim fitiliyle al.

### 12.6 İyi lehim, kötü lehim

| Görünüş | Anlamı | Düzeltme |
|---|---|---|
| Parlak, düzgün koni; ped tamamen kaplı | İyi | — |
| Top gibi, pede yayılmamış | Soğuk lehim: ped yeterince ısınmadı | Ucu temizle, pede ve pine 2 sn değdir, gerekirse çok az lehim ekle |
| Mat, gri, çatlak | Lehim donarken oynadı | 2 sn yeniden ısıt, kıpırdatmadan soğut |
| İki pin arasında köprü | Kısa devre | Temiz ucu köprünün ortasına değdirip iki pinin arasından dışarı doğru çek, süngere sil. Fitil varsa: fitili köprünün üstüne koy, havyayla 2–3 sn bastır |
| Çok az lehim, ped görünüyor | Zayıf bağlantı | Biraz daha lehim ver |
| Damla gibi fazla lehim | Köprü riski | Temiz uçla fazlayı al |
| Ped kalktı | Aşırı ısı ya da bastırma | Modülü ayır; mikrofon ve amfide yedeği kullan, ötekilerde Bölüm 2.5 |

### 12.7 Sık yapılan hatalar

Lehimi havyanın ucunda eritip pede taşımak · havyayı pede bastırmak · kirli, mat uçla çalışmak · tek noktayı 5 saniyeden uzun ısıtmak · lehimden hemen sonra modülü parmakla tutmak · USB takılıyken lehim yapmak · yedek modüllere deneme lehimi yapmak · ölçmeden devreye takmak.

---

## 13. Kargo ve beklerken yapılacaklar

| Paket | Kargo | Ne getiriyor | O gelmeden yapılamayan |
|---|---|---|---|
| Direnc.net | DHL | Kart, OLED, TTP223B, butonlar, mikrofonlar, kondansatörler (100 nF dahil), dirençler, breadboard'lar, havya, sehpa, yan keski, izole bant | Her şey |
| Robotronik | Yurtiçi | MPU6050, hoparlör, jumper'lar, header, soket, multimetre, lehim teli | Lehim, bütün ölçümler, breadboard bağlantıları |
| Komponentci | Aras | MAX98357 ×2 | Yalnızca amfi işleri (lehimde 2. iş, montajda Aşama 8) |

**Yalnızca Direnc.net geldiyse:** Aşama 0'ın o kısmı ve Aşama 2'nin PSRAM testi yapılabilir. **Direnc.net + Robotronik geldiyse:** amfi hariç lehim ve Aşama 0–7; Katman 1 için yeterli. Robotronik'in takip numarası genelde akşam saatlerinde sisteme düşer. Mesafeli satışta cayma süresi 14 gündür; eksik ya da arızalı ürün için aynı gün satıcıya yazılır.

**Kargo beklerken (parça gerekmez):**
1. **Arduino IDE 2** kur; Boards Manager'dan **esp32 by Espressif 3.3.0 veya üstü**; Bölüm 14 ayarlarını seç.
2. **Kütüphaneler:** FluxGarage RoboEyes, Adafruit SSD1306 (bağımlılıklar için "Install all"), ArduinoJson, eFLL. MPU6050 için kütüphane kurulmaz.
3. **Ek A'yı** IDE'ye yapıştırıp **Doğrula**ya bas; derleme hatasız bitmeli. Çıkan "Sketch uses … bytes" satırını not al.
4. **Köprüyü laptopta uçtan uca çalıştır:** Python 3, ffmpeg, `pip install flask requests edge-tts google-genai`. Google AI Studio'dan Gemini API anahtarı, ElevenLabs'ten API anahtarı ve seçilen sesin `voice_id`'sini al (anahtarları kimseyle paylaşma, koda yazma; ortam değişkeninde tut: `GEMINI_API_KEY`, `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`). Laptop mikrofonuyla 5 sn'lik Türkçe bir WAV kaydet, `/ask`'e gönder; JSON ve 16 kHz PCM dönsün (Bölüm 9.5).
5. **Bulanık mantık:** 3 girdinin üyelik kümelerini ve kural tablosunu kâğıtta çıkar.
6. **Wokwi'de** Katman 1 prototipini çalıştır.
7. CH343 sürücüsünü indirip hazır tut (Aşama 2'de gerekebilir).
8. Bölüm 12'yi bir kez baştan sona oku; header lehimini gösteren kısa bir video izle.
9. Bölüm 15'teki iş bölümünü doldur; kesin sunum tarihini hocadan öğren.

---

## 14. Arduino IDE ayarları

| Ayar | Değer |
|---|---|
| Board | `ESP32S3 Dev Module` |
| Flash Mode | QIO 80MHz |
| Flash Size | 16MB (128Mb) |
| PSRAM | OPI PSRAM |
| Partition Scheme | 16M Flash (3MB APP/9.9MB FATFS) |
| USB Mode | Hardware CDC and JTAG |
| USB CDC On Boot | Enabled |
| Core | esp32 3.3.0 veya üzeri |
| Port | Kartın "USB" yazan konnektörü; yükleme ve seri monitör aynı porttan |

Yükleme başlamazsa: BOOT düğmesini basılı tut, RST'ye bas-bırak, BOOT'u bırak; sonra yükle. `Huge APP` bölümlemesi kullanılmaz.

**Kod yazarken kontrol edilecek üç şey:** `setPins()` çağrılarında kullanılmayan veri pini −1 mi? Köprüde her ses yolu 16 kHz'e çevriliyor mu (ElevenLabs `pcm_16000`, Edge-TTS ffmpeg ile)? Sabit cümleler Ek C ile (16 kHz, -6 dB) üretildi mi?

---

## 15. Takvim ve iş bölümü

İzlencede ara sınav 8. hafta (vize 12 Kasım), proje sunumları 13–14. hafta. Ders Perşembe olduğu için sunumlar **17 ve 24 Aralık 2026 civarı** görünüyor; **kesin tarihi hocadan teyit edin**. Bir hafta hedefi kaçarsa Katman 2'den kısılır, Katman 1 korunur.

| Hafta | Tarih | Hedef | Bitti sayılması için |
|---|---|---|---|
| 10 | 23–29 Kasım | Kargolar gelir. Beklerken Bölüm 13'teki işler: IDE, Doğrula, köprü uçtan uca, kural tablosu, rol dağılımı. | Köprüye WAV gönderilince JSON + PCM dönüyor |
| 10–11 | Kargo + 2 gün | Aşama 0–1: sayım, pratik, bütün lehimler. | Modüller lehimli, bip kontrolü temiz, fotoğraflar |
| 11 | 30 Kasım–6 Aralık | Aşama 2–9; testte bütün satırlar PASS. Katman 1 kodu gerçek karta taşınmaya başlar. | Test PASS ekran görüntüsü |
| 12 | 7–13 Aralık | **Katman 1 bitti:** yüz, dokunma, sallama, butonla yazılı soru → Gemini cevabı ekranda; çevrimdışı mod ve hoparlörden TTS çalışıyor. | **Teslim edilebilir sürüm** (hedef 12 Aralık) + kısa video |
| 13 | 14–20 Aralık | Katman 2: mikrofonla soru, bulanık mantık ruh hâli. Demo provası (hotspot, çevrimdışı deneme). Slayt ve yedek demo videosu. | Tam prova videosu |
| 14 | 21–24 Aralık | Sunum. | — |

| Rol | İşler | Sorumlu |
|---|---|---|
| Donanım | Lehim, montaj, ölçümler, donanım testi | ______ |
| ESP32 yazılımı | FreeRTOS iskeleti, OLED/RoboEyes, sensörler, durum makinesi, HTTP istemcisi, çevrimdışı mod | ______ |
| Köprü (laptop) | Flask, Gemini, ElevenLabs (yedek Edge-TTS), ffmpeg, sabit cümleler, demo ağı | ______ |
| Bulanık mantık + sunum | eFLL kural tabanı ve MAT403 bağlantısı, slayt, demo videosu, rapor | ______ |

3 kişiyseniz son iki rol birleşir. Lehim pratiğini herkes bir kez yapar; donanım sorumlusu yoksa iş durmaz.

---

## 16. Yapılmayacaklar

- Kartın 5V pinine bir şey bağlamak; IN-OUT köprüsünü lehimlemek (son çare hariç)
- Breadboard raylarına 5 V vermek; amfinin 5 V satırını 3V3'e ya da raylara köprülemek
- GND jumper'ını unutmak
- USB takılıyken kablo değiştirmek ya da lehim yapmak; havyayı sehpa dışında bırakmak
- TTP223B'yi 5 V'tan beslemek
- Amfinin GAIN pinini GND'ye bağlamak (kazancı 12 dB yapar)
- OLED'i yazısını okumadan takmak
- `setPins`'te kullanılmayan veri pinine −1 yazmamak
- 24 kHz sesi doğrudan çalmak
- `Huge APP` bölümleme; çevrimdışı mod için FFat
- `Adafruit_MPU6050` kütüphanesi kullanmak
- Yedek mikrofon ve amfiye deneme lehimi yapmak
- Yedek planı (xiaozhi) kendi kodumuz gibi sunmak

---

## 17. Sunum için hazır cevaplar

> 23 Aralık 2026'da robot 2.4 yazılımına göre güncellendi. Belgenin geri kalanı 23 Kasım planıdır; sonradan değişenler [`PITIRCIK_IS_DOSYASI.md`](PITIRCIK_IS_DOSYASI.md) Bölüm 3'te.

1. **Neden breadboard?** Modüler prototip: ses yolları ve sensörler görünür, her parça ayrı test edilebilir.
2. **Bulanık mantık nasıl çalışıyor?** Mamdani min-max + centroid (eFLL): 3 girdi, 2 çıktı, 12 kural. Hangi kuralların ateşlendiğini `isFiredRule()` ile okuyoruz; Buton 2'nin MOD ekranında ve telefondaki Beyin ekranında görünüyor.
3. **Yapay zekâ çalışmazsa?** Yalnız ses üretimi bozulursa köprü önce Windows'un Türkçe sesine, sonra Edge-TTS'e geçiyor. İnternete, köprüye ya da OpenAI'ye ulaşılamazsa robot karttaki hazır cümlelerle cevap veriyor. Gözler, dokunma, sallanma ve bulanık mantık kartta çalıştığı için internetsiz de sürüyor.
4. **Kodu siz mi yazdınız?** Büyük bölümünü yapay zekâ kodlama asistanlarıyla yazdık: Antigravity, Claude, Codex ve Grok. Donanımı biz kurduk, ne istediğimizi biz belirledik, robottaki denemeleri biz yaptık. Pin düzenini açık kaynak xiaozhi breadboard kartından aldık, yazılımını kullanmadık.
5. **Neden iki I2S nesnesi?** Mikrofon 32-bit okuyor, amfi 16-bit yazıyor. Arduino'nun `I2SClass` sınıfı tek nesnede iki yönü aynı ayarla açtığı için ayrı nesneler kullandık; ESP32-S3'te iki yönün saatleri bağımsızdır.
6. **Neden amfi ayrı kablodan besleniyor?** Hoparlör akımı kartın USB hattından geçmesin, Wi-Fi'nin akım tepeleriyle üst üste binip kartı resetlemesin diye.

---

## 18. Kaynaklar

- MAX98357A datasheet (Analog Devices): `https://www.analog.com/media/en/technical-documentation/data-sheets/max98357a-max98357b.pdf`
- Adafruit MAX98357 rehberi (pin yerleşimi): `https://learn.adafruit.com/adafruit-max98357-i2s-class-d-mono-amp`
- ESP32-S3-DevKitC-1 PCB çizimi (pin aralığı): `https://dl.espressif.com/dl/PCB_ESP32-S3-DevKitC-1_V1_20210312CB.pdf`
- ESP32-S3 datasheet: `https://www.espressif.com/sites/default/files/documentation/esp32-s3_datasheet_en.pdf`
- arduino-esp32 `ESP_I2S`: `https://github.com/espressif/arduino-esp32/tree/3.3.0/libraries/ESP_I2S`
- xiaozhi breadboard pinleri: `https://github.com/78/xiaozhi-esp32/blob/main/main/boards/bread-compact-wifi/config.h`
- Gemini modelleri ve ayarları: `https://ai.google.dev/gemini-api/docs/models` · `https://ai.google.dev/gemini-api/docs/whats-new-gemini-3.5`
- Adafruit_MPU6050 kaynak kodu (WHO_AM_I kontrolü): `https://github.com/adafruit/Adafruit_MPU6050`
- INMP441 lehim yönü: `https://forum.arduino.cc/t/how-to-soldering-inmp441/1430378`
- eFLL: `https://github.com/alvesoaj/eFLL` · RoboEyes: `https://github.com/FluxGarage/RoboEyes` · ElevenLabs TTS: `https://elevenlabs.io/docs/capabilities/text-to-speech` · edge-tts: `https://pypi.org/project/edge-tts/`
- Ürün sayfaları: `https://www.direnc.net` · `https://www.robotronik.com.tr` · `https://www.komponentci.net`

Wokwi prototipi (Katman 1 sanal devresi) ve hocaya sunulan proje araştırma metinleri ayrı dosyalarda tutulur.

---

## Ek A: Donanım doğrulama testi (`pitircik_bringup.ino`)

Montaj sırasında aşama aşama yüklenir (Bölüm 11). Serial Monitor 115200 baud; başlamak için bir harf yazıp Enter. Henüz takılmamış parçaların satırları FAIL verir; montaj bitince bütün satırlar PASS olmalıdır.

```cpp
// Pıtırcık — Donanım Doğrulama Testi (bring-up)
// ---------------------------------------------------------------------------
// Amaç: Montaj sırasında aşama aşama, sonunda bütünüyle her alt sistemin
// çalıştığını kanıtlamak. Seri monitörde PASS/FAIL listesi basar. Bütün
// satırlar PASS olmadan Katman 1 koduna geçilmez. (Pitircik.md, Ek A)
//
// Güç: İKİ AYRI USB KABLOSU. GPIO 21 kullanılmaz.
//   Kablo 1: laptop -> kartın "USB" portu (veri + güç).
//   Kablo 2: laptopun başka bir USB-A portu -> Type-C dişi soket
//            -> amfi VIN/GND (+ 470 µF + 100 nF). Önce Kablo 2 takılır.
// Amfi GND'si breadboard GND rayına jumper ile bağlanır (ZORUNLU).
// Kartın 5V pini kullanılmaz; IN-OUT köprüsü LEHİMLENMEZ.
// Breadboard raylarında 5V yoktur. 3V3 hattına varsayılan olarak
// büyük kondansatör TAKILMAZ (3V3 < 3,0 V ölçülürse 220 µF).
//
// Kurulum:
//   Board:  ESP32S3 Dev Module
//   Flash:  QIO 80MHz · 16MB (128Mb)
//   PSRAM:  OPI PSRAM
//   Partition: 16M Flash (3MB APP/9.9MB FATFS)
//   USB Mode: Hardware CDC and JTAG · USB CDC On Boot: Enabled
//   Core:   3.3.0 veya üzeri
//   -> PSRAM görmüyorsan bu sketch'i bile çalıştırma.
//
// Bağlantı:
//   INMP441  : WS=4  SCK=5  SD=6  L/R=GND  VDD=3V3
//   MAX98357A: DIN=7 BCLK=15 LRC=16, GAIN=BOŞ (9 dB), hoparlör 8 ohm 3 W
//              SD: GPIO17 -> 4,7k SERİ -> SD pini; SD pini -> 10k -> GND
//              VIN=5V (Kablo 2, Type-C soket), GND -> breadboard GND rayı
//   OLED     : SDA=41 SCL=42 (VCC=3V3)  MPU6050 : SDA=41 SCL=42, AD0=GND, VCC=3V3
//   TTP223B  : SIG=47 (INPUT, HIGH=dokunuş, VCC=3V3)   Buton1=40  Buton2=39
//   RGB LED  : 48 (v1.0/klon) veya 38 (v1.1)
// ---------------------------------------------------------------------------

#include <Arduino.h>
#include <Wire.h>
#include <ESP_I2S.h>

// --------------------------- PINLER -----------------------------------------
#define PIN_I2S_MIC_BCLK   5
#define PIN_I2S_MIC_WS     4
#define PIN_I2S_MIC_DIN    6
#define PIN_I2S_AMP_BCLK   15
#define PIN_I2S_AMP_WS     16
#define PIN_I2S_AMP_DOUT   7
#define PIN_AMP_SD         17
#define PIN_I2C_SDA        41
#define PIN_I2C_SCL        42
#define PIN_TOUCH          47
#define PIN_BTN_PTT        40
#define PIN_BTN_TIMER      39
#define PIN_LED_A          48   // DevKitC-1 v1.0 / klon
#define PIN_LED_B          38   // DevKitC-1 v1.1
#define MPU_ADDR           0x68

static const uint32_t SAMPLE_RATE = 16000;

// --------------------------- DURUM ------------------------------------------
int  gPass = 0, gFail = 0;
bool gFailFatal = false;

void hdr(const char *t) {
  Serial.println();
  Serial.println("==================================================");
  Serial.printf("  %s\r\n", t);
  Serial.println("==================================================");
}

void ok(const char *t)   { Serial.printf("  [ PASS ] %s\r\n", t); gPass++; }
void bad(const char *t)  { Serial.printf("  [ FAIL ] %s\r\n", t); gFail++; }
void warn(const char *t) { Serial.printf("  [ WARN ] %s\r\n", t); }
void note(const char *t) { Serial.printf("           %s\r\n", t); }

void result(const char *t, bool pass, const char *why = "") {
  if (pass) { ok(t); }
  else { bad(t); if (why && *why) note(why); }
}

// --------------------------- I2S --------------------------------------------
I2SClass micI2S;
I2SClass ampI2S;

static int32_t micRaw[512];

// Amfi test tonu: 0,5 sn @ 16 kHz s16le = 16000 bayt.
// (ONCE 4096 baytlik tampon vardi ama 32000 bayt yaziliyordu -> tampon tasmasi!)
static constexpr size_t AMP_TONE_SAMPLES = 8000;
static constexpr size_t AMP_TONE_BYTES   = AMP_TONE_SAMPLES * 2;
static uint8_t  ampBuf[AMP_TONE_BYTES];
static_assert(sizeof(ampBuf) == AMP_TONE_BYTES, "ampBuf boyutu AMP_TONE_BYTES ile eslesmeli");

// 1 kHz sinüs (16-bit mono PCM), hoparlör testi için
static void fillTone(uint8_t *dst, size_t samples, size_t dstBytes) {
  if (samples * 2 > dstBytes) { Serial.println("HATA: fillTone hedef tamponu tasardi, atlandi"); return; }
  int16_t *p = (int16_t *)dst;
  for (size_t i = 0; i < samples; i++) {
    // 16000/32767 ≈ 0,49 = yarim genlik (tam olcegin -6 dB alti; 8 ohm 3 W hoparlorun sinirinin cok altinda).
    p[i] = (int16_t)(16000.0 * sinf(2.0f * PI * 1000.0f * (float)i / (float)SAMPLE_RATE));
  }
}

// Belirtilen sure icin mikrofon seviyesini olcer.
// DC kaymasi (ortalama) cikarilir: donen deger AC RMS'tir; dcOut'a ortalama yazilir.
// Boylece DC kaymasi olan saglam bir mikrofon yanlislikla FAIL vermez.
static double measureRms(I2SClass &dev, uint32_t ms, double *dcOut) {
  double sum = 0.0, sumsq = 0.0; long n = 0; uint32_t t0 = millis();
  while ((millis() - t0) < ms) {
    size_t got = dev.readBytes((char *)micRaw, sizeof(micRaw)) / 4;
    if (got == 0) break;
    for (size_t i = 0; i < got; i++) {
      double s = (double)(int16_t)(micRaw[i] >> 16);
      sum += s; sumsq += s * s; n++;
    }
  }
  if (n == 0) { if (dcOut) *dcOut = 0.0; return 0.0; }
  double mean = sum / (double)n;
  if (dcOut) *dcOut = mean;
  double var = sumsq / (double)n - mean * mean;
  return (var > 0.0) ? sqrt(var) : 0.0;
}

// I2C adres tarama
static int scanI2C(uint8_t *found, int maxFound) {
  int n = 0;
  for (uint8_t a = 1; a < 127 && n < maxFound; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) found[n++] = a;
  }
  return n;
}

uint8_t readReg(uint8_t addr, uint8_t reg) {
  Wire.beginTransmission(addr);
  Wire.write(reg);
  if (Wire.endTransmission(false) != 0) return 0xFF;
  if (Wire.requestFrom(addr, (uint8_t)1) != 1) return 0xFF;
  return Wire.read();
}

// ===========================================================================
void setup() {
  // Ilk satirda GPIO17 (amfi SD) LOW surulur:
  pinMode(PIN_AMP_SD, OUTPUT);
  digitalWrite(PIN_AMP_SD, LOW);

  Serial.begin(115200);
  uint32_t t0 = millis();
  while (!Serial && millis() - t0 < 3000) delay(10);

  // Test baslamadan once Serial Monitor'den bir karakter beklenir.
  // Istem 3 sn'de bir tekrarlanir: Serial Monitor gec acilsa da gorulur.
  // "No line ending" seciliyken bos Enter hicbir bayt gondermez -> bir harf yazip Enter'a basin.
  while (Serial.available()) Serial.read();
  uint32_t tPrompt = millis() - 3000;
  while (!Serial.available()) {
    if (millis() - tPrompt >= 3000) {
      tPrompt = millis();
      Serial.println();
      Serial.println("  >> [PITIRCIK] Teste baslamak icin Serial Monitor'de bir harf yazip ENTER'a basin (Send).");
    }
    delay(20);
  }
  while (Serial.available()) Serial.read();

  hdr("PITIRCIK - DONANIM DOGRULAMA TESTI");
  note("Guc: Kablo 1 = kart (laptop). Kablo 2 = amfi (Type-C soket). Kart 5V pini kullanilmaz; IN-OUT lehimlenmez.");

  // --- 1) PSRAM -----------------------------------------------------------
  size_t ps = ESP.getPsramSize();
  Serial.printf("  PSRAM: %u bytes | Heap: %u\r\n", (unsigned)ps, (unsigned)ESP.getFreeHeap());
  const uint32_t PSRAM_MIN = 7864320UL;   // 7,5 MiB
  result("PSRAM 8 MB hazir (>= 7,5 MiB)", ps >= PSRAM_MIN,
         "Arduino IDE -> Tools -> PSRAM: OPI PSRAM. Yanlissa kart bozuk sanilir!");
  if (ps < PSRAM_MIN) gFailFatal = true;

  // --- 2) Flash / build ----------------------------------------------------
  Serial.printf("  Flash: %u bytes\r\n", (unsigned)ESP.getFlashChipSize());
  result("Flash 16 MB", ESP.getFlashChipSize() >= 16UL * 1024 * 1024);

  // --- 3) GPIO cikis okuma (SD pini + butonlar) -----------------------------
  digitalWrite(PIN_AMP_SD, LOW);
  delay(5);
  bool sdLow = (digitalRead(PIN_AMP_SD) == LOW);
  digitalWrite(PIN_AMP_SD, HIGH);
  delay(5);
  bool sdHigh = (digitalRead(PIN_AMP_SD) == HIGH);
  digitalWrite(PIN_AMP_SD, LOW);
  result("GPIO17 (amp SD) sürülebiliyor", sdLow && sdHigh);

  pinMode(PIN_BTN_PTT, INPUT_PULLUP);
  pinMode(PIN_BTN_TIMER, INPUT_PULLUP);
  bool pttIdle = (digitalRead(PIN_BTN_PTT) == HIGH);
  bool btnIdle = (digitalRead(PIN_BTN_TIMER) == HIGH);
  result("Buton 1/2 bos durumda HIGH (INPUT_PULLUP)", pttIdle && btnIdle);

  pinMode(PIN_TOUCH, INPUT);          // PULLUP YOK - TTP223B aktif HIGH
  bool touchIdle = (digitalRead(PIN_TOUCH) == LOW);
  result("TTP223B SIG bos durumda LOW (dokununca HIGH)", touchIdle,
         "Varsayilan modul A ve B pedi ACIK: anlik, aktif-HIGH -> dokununca HIGH, "
         "bosta LOW. Bos durumda HIGH goruluyorsa: A pedi kisa devre olabilir "
         "(aktif-LOW) ya da SIG kopuk olabilir.");
  warn("TTP223B VCC pini 3,3 V olmali - MULTIMETRE ILE OLCULECEK (otomatik olculemez)");
  note("VCC 5V ise dokununca SIG ~5V olur ve GPIO47'ye 5V biner (S3 5V toleransli degil).");
  note("Beslemeyi 3V3'e cevir. Yedek planda (xiaozhi) TTP'nin SIG telini GPIO47'den sok (A pedi lehimlenmez).");

  // --- 4) I2C --------------------------------------------------------------
  Wire.begin(PIN_I2C_SDA, PIN_I2C_SCL);
  Wire.setClock(100000);

  uint8_t devs[8]; int n = scanI2C(devs, 8);
  Serial.printf("  Bulunan adresler (%d):", n);
  for (int i = 0; i < n; i++) Serial.printf(" 0x%02X", devs[i]);
  Serial.println();

  bool oled = false, mpu = false;
  for (int i = 0; i < n; i++) {
    if (devs[i] == 0x3C || devs[i] == 0x3D) oled = true;
    if (devs[i] == 0x68 || devs[i] == 0x69) mpu = true;
  }
  result("OLED bulundu (0x3C veya 0x3D)", oled);
  result("MPU6050 bulundu (0x68 veya 0x69)", mpu);

  if (oled) {
    // Gorsel test: SSD1306 128x64 baslatilir ve "butun pikselleri yak" (0xA5) komutu verilir.
    // Kutuphane gerekmez; adres bulunsa bile ekrani kirik bir OLED burada yakalanir.
    uint8_t oa = 0x3C;
    for (int i = 0; i < n; i++) if (devs[i] == 0x3C || devs[i] == 0x3D) { oa = devs[i]; break; }
    static const uint8_t oledInit[] = {
      0xAE, 0xD5, 0x80, 0xA8, 0x3F, 0xD3, 0x00, 0x40, 0x8D, 0x14,
      0x20, 0x00, 0xA1, 0xC8, 0xDA, 0x12, 0x81, 0xCF, 0xD9, 0xF1,
      0xDB, 0x40, 0xA5, 0xA6, 0xAF };
    Wire.beginTransmission(oa);
    Wire.write((uint8_t)0x00);                          // ardindan gelen baytlar komut
    for (size_t i = 0; i < sizeof(oledInit); i++) Wire.write(oledInit[i]);
    bool oledCmdOk = (Wire.endTransmission() == 0);
    result("OLED komutlari kabul etti", oledCmdOk);
    Serial.println("  >> OLED 1,5 sn tamamen yakiliyor - EKRANA BAKIN!");
    delay(1500);
    Wire.beginTransmission(oa);
    Wire.write((uint8_t)0x00); Wire.write((uint8_t)0xA4); Wire.write((uint8_t)0xAE);  // normal mod, ekran kapali
    Wire.endTransmission();
    warn("OLED 1,5 sn boyunca TAMAMEN yandi mi? Gozle kontrol et.");
    note("Yanmadiysa: VCC/GND yazisina gore mi bagli? Cam kirik mi? (SH1106 tipi ekranlarda bu test calismayabilir;");
    note("o zaman Ek B'deki ekran deneme kodunu yukle.)");
  }

  if (mpu) {
    uint8_t addr = 0x68;
    for (int i = 0; i < n; i++) if (devs[i] == 0x68 || devs[i] == 0x69) { addr = devs[i]; break; }
    uint8_t who = readReg(addr, 0x75);
    Serial.printf("  WHO_AM_I = 0x%02X\r\n", who);
    bool whoOk = (who == 0x68 || who == 0x70 || who == 0x71 || who == 0x98);
    result("WHO_AM_I okundu (0x68/0x70/0x71/0x98 kabul)", whoOk,
           "Baska bir deger: sensor klon olabilir. Katman 1'de kutuphanesiz ham Wire kodu kullanilir "
           "(Adafruit_MPU6050 yalnizca 0x68 kabul eder).");

    // Uyandir (PWR_MGMT_1 = 0x6B)
    Wire.beginTransmission(addr);
    Wire.write(0x6B); Wire.write(0x00);
    Wire.endTransmission();
    delay(100);

    // IVME 0x3B'den 6 bayt  (X, Y, Z)
    Wire.beginTransmission(addr);
    Wire.write(0x3B);
    Wire.endTransmission(false);
    uint8_t b[6] = {0};
    uint8_t got = Wire.requestFrom(addr, (uint8_t)6);
    for (uint8_t i = 0; i < got; i++) b[i] = Wire.read();

    bool gotAll = (got == 6);
    result("IVME 6 bayt okundu", gotAll,
           "requestFrom 6 bayt donmedi - I2C hat sorunu veya sensor uyanik degil.");

    int16_t ax = (int16_t)((b[0] << 8) | b[1]);
    int16_t ay = (int16_t)((b[2] << 8) | b[3]);
    int16_t az = (int16_t)((b[4] << 8) | b[5]);
    int64_t mag = (int64_t)ax * ax + (int64_t)ay * ay + (int64_t)az * az;
    Serial.printf("  Accel X=%d Y=%d Z=%d  (1g = 16384)\r\n", ax, ay, az);

    bool magOk = (mag > (int64_t)8000 * 8000) && (mag < (int64_t)24000 * 24000);
    result("IVME degeri makul (|a| 8000..24000)", magOk && gotAll,
           "|a| 0 ise sensor veri vermiyor ya da kayda hizali degil. "
           "Sifir deger 'gecerli' sayilmaz.");
  }

  // --- 5) I2S mikrofon -----------------------------------------------------
  hdr("I2S MIKROFON (WS=4 SCK=5 SD=6)");
  micI2S.setTimeout(200);
  micI2S.setPins(PIN_I2S_MIC_BCLK, PIN_I2S_MIC_WS, /*dout*/-1, PIN_I2S_MIC_DIN);
  bool micOk = micI2S.begin(I2S_MODE_STD, SAMPLE_RATE, I2S_DATA_BIT_WIDTH_32BIT,
                            I2S_SLOT_MODE_MONO, I2S_STD_SLOT_LEFT);
  result("Mikrofon I2S basladi (dout=-1 => sadece RX)", micOk,
         "setPins'de dout MUTLAKA -1 olmali; -1 degilse surucu ayni portta "
         "hem TX hem RX acar ve 32/16-bit cakisir.");

  if (micOk) {
    for (int i = 0; i < 4; i++) micI2S.readBytes((char *)micRaw, sizeof(micRaw));

    Serial.println("  >> SESSIZ KALIN (1 saniye) - 3 - 2 - 1");
    for (int i = 3; i > 0; i--) { Serial.printf("  %d\r\n", i); delay(500); }
    double noiseDc = 0.0;
    double noiseRms = measureRms(micI2S, 1000, &noiseDc);
    Serial.printf("  Sessiz taban: DC %.0f | AC RMS %.1f\r\n", noiseDc, noiseRms);

    Serial.println("  >> SIMDI KONUSUN (2 saniye) - 3 - 2 - 1");
    for (int i = 3; i > 0; i--) { Serial.printf("  %d\r\n", i); delay(500); }
    double speakDc = 0.0;
    double speakRms = measureRms(micI2S, 2000, &speakDc);
    Serial.printf("  Konusma: DC %.0f | AC RMS %.1f\r\n", speakDc, speakRms);
    Serial.println("  (Konusma seviyesi tabanin 3 katindan buyuk olmali)");

    double ratio = (noiseRms > 0.5) ? (speakRms / noiseRms) : 99.0;
    Serial.printf("  Oran: %.1fx\r\n", ratio);
    result("Mikrofon canli (konusma >= 3x taban)", ratio >= 3.0 && speakRms > 20.0,
           "Oran < 3 ise: mikrofon 3V3 almiyor, hizalama (raw>>16) yanlis, "
           "L/R kanal ayari degil, ya da konusmadin. DC degerinin buyuk olmasi tek basina "
           "ariza degildir (test AC RMS kullanir).");
  }

  // --- 6) I2S amfi ---------------------------------------------------------
  hdr("I2S AMFI (BCLK=15 WS=16 DIN=7 SD=17)");
  ampI2S.setTimeout(100);
  ampI2S.setPins(PIN_I2S_AMP_BCLK, PIN_I2S_AMP_WS, PIN_I2S_AMP_DOUT, /*din*/-1);
  bool ampOk = ampI2S.begin(I2S_MODE_STD, SAMPLE_RATE, I2S_DATA_BIT_WIDTH_16BIT,
                            I2S_SLOT_MODE_MONO, I2S_STD_SLOT_BOTH);
  result("Amfi I2S basladi (din=-1 => sadece TX)", ampOk,
         "setPins'de din MUTLAKA -1 olmali.");

  if (ampOk) {
    digitalWrite(PIN_AMP_SD, LOW);
    delay(20);
    fillTone(ampBuf, AMP_TONE_SAMPLES, sizeof(ampBuf));
    digitalWrite(PIN_AMP_SD, HIGH);
    delay(20);
    size_t w = ampI2S.write(ampBuf, AMP_TONE_BYTES);
    // ~128 ms sessizlik: DMA kuyrugu (~90 ms) tonun sonunu calana kadar SD acik kalir.
    static const uint8_t zeros[4096] = {0};
    ampI2S.write(zeros, sizeof(zeros));
    Serial.printf("  Yazilan: %u bayt\r\n", (unsigned)w);
    result("Amfiye 1 kHz ton yazildi", w == AMP_TONE_BYTES);
    digitalWrite(PIN_AMP_SD, LOW);

    note("Hoparlorden ses geldi mi? Ses yoksa sirayla olc:");
    note("  a) Kablo 2 (amfi) takili mi? Amfi VIN-GND arasinda ~5 V var mi?");
    note("  b) Amfi GND satirindan breadboard GND rayina jumper cekili mi? (ZORUNLU)");
    note("  c) GPIO17 -> 4,7k SERI -> SD; SD -> 10k -> GND dogru mu? (seri direnc 10k OLMAMALI)");
    note("  d) GAIN pini BOS mu (9 dB)? Hoparlor terminalleri arasi ~8 ohm mu?");
    note("  e) Bring-up yarim genlik kullanir; 8 ohm 3 W hoparlorde tam genlik de guvenlidir.");
  }

  // --- 7) RGB LED ----------------------------------------------------------
  hdr("RGB LED (48 veya 38)");
  warn("RGB LED testi GORSEL olmalidir - otomatik olculemez");
  for (int p = 0; p < 2; p++) {
    int ledPin = (p == 0) ? 48 : 38;
    rgbLedWrite(ledPin, 60, 0, 0); delay(350);
    rgbLedWrite(ledPin, 0, 60, 0); delay(350);
    rgbLedWrite(ledPin, 0, 0, 60); delay(350);
    rgbLedWrite(ledPin, 0, 0, 0);   delay(200);
  }
  note("GPIO48 ve GPIO38 sirayla kirmizi-yesil-mavi yandi mi? Bak ve sonucu not et.");
  note("Yanmadiysa kartin 'RGB' lehim jumper'i aciktir - dekor, kritik degil.");

  // --- 8) Buton / dokunma interaktif testi --------------------------------
  hdr("BUTON + DOKUNMA (interaktif)");
  Serial.println("  [1/3] Buton 1'e (GPIO40) basin (10 sn icinde)...");
  bool saw1 = false;
  uint32_t tEnd = millis() + 10000;
  while (millis() < tEnd) {
    if (digitalRead(PIN_BTN_PTT) == LOW) { saw1 = true; break; }
    delay(20);
  }
  result("Buton 1 basildi", saw1, "Basmadin ya da buton bacaklari capraz takili degil (Pitircik.md Bolum 5).");

  Serial.println("  [2/3] Buton 2'ye (GPIO39) basin (10 sn icinde)...");
  bool saw2 = false;
  tEnd = millis() + 10000;
  while (millis() < tEnd) {
    if (digitalRead(PIN_BTN_TIMER) == LOW) { saw2 = true; break; }
    delay(20);
  }
  result("Buton 2 basildi", saw2, "Basmadin ya da buton bacaklari capraz takili degil (Pitircik.md Bolum 5).");

  Serial.println("  [3/3] Simdi dokunma sensorune dokunun (GPIO47, 8 sn icinde)...");
  tEnd = millis() + 8000;
  bool touched = false;
  while (millis() < tEnd) {
    if (digitalRead(PIN_TOUCH) == HIGH) { touched = true; break; }
    delay(20);
  }
  result("Dokunma algilandi (HIGH = dokunma)", touched);

  // --- 9) OZET ------------------------------------------------------------
  hdr("OZET");
  Serial.printf("  PASS: %d   FAIL: %d\r\n", gPass, gFail);
  if (gFail == 0 && !gFailFatal) {
    Serial.println("  >> KATMAN 1 icin donanim HAZIR. Kod yazmaya gecebilirsin.");
  } else {
    Serial.println("  >> FAIL VAR. Kod yazma; once Yukaridaki FAIL satirlarini coz.");
    Serial.println("  >> Bir sonraki adim: Pitircik.md Bolum 10 (olcum kapisi) ve 11 (montaj sirasi)");
  }
  Serial.println();
}

void loop() {
  // Bu sketch bittikten sonra bos doner.
  vTaskDelay(pdMS_TO_TICKS(1000));
}
```

---

## Ek B: Ekran deneme kodu (`pitircik_ekran_deneme.ino`)

Donanım testi ekranı bulup yakamazsa ya da ekranın gerçekten çalıştığını yazıyla görmek istersen yüklenir.

```cpp
// Pıtırcık — Ekran deneme kodu (Pitircik.md, Ek B)
// OLED'e "Pitircik hazir" yazar. Kütüphane: Adafruit SSD1306 (+ Adafruit GFX).
// Donanım testi ekranı bulup yakamazsa bu kodla denenir. Donanım testi
// adresi 0x3D gösterdiyse aşağıdaki 0x3C'yi 0x3D yap.

#include <Wire.h>
#include <Adafruit_GFX.h>
#include <Adafruit_SSD1306.h>

#define SDA_PIN 41
#define SCL_PIN 42
Adafruit_SSD1306 oled(128, 64, &Wire, -1);

void setup() {
  Serial.begin(115200);
  Wire.begin(SDA_PIN, SCL_PIN);
  Wire.setClock(400000);
  if (!oled.begin(SSD1306_SWITCHCAPVCC, 0x3C)) {
    Serial.println("OLED bulunamadi!");
    while (true) delay(10);
  }
  oled.clearDisplay();
  oled.setTextColor(SSD1306_WHITE);
  oled.setTextSize(2);
  oled.setCursor(10, 16);
  oled.println("Pitircik");
  oled.setCursor(28, 38);
  oled.println("hazir");
  oled.display();
  Serial.println("Pitircik hazir");
}

void loop() {}
```

---

## Ek C: Çevrimdışı cümle üreticisi (`pitircik_cumleler.py`)

Çevrimdışı modun sabit cümlelerini Edge-TTS ile seslendirir, ffmpeg ile 16 kHz / 16-bit / mono yapar (-6 dB) ve ESP32 koduna eklenecek `phrases.h` dosyasını üretir. Laptopta çalışır.

**Ses birliği için:** Ana ses ElevenLabs olduğundan sabit cümleler de aynı sesle üretilir: cümleleri ElevenLabs'te köprünün kullandığı sesle mp3 olarak indir, bir klasöre koy ve `--mp3-dir` moduyla çevir. Edge-TTS modu yedek olarak kalır.

```python
#!/usr/bin/env python3
"""
Pıtırcık — çevrimdışı sabit cümle üreticisi (Pitircik.md, Ek C)

Amaç: Çevrimdışı modun sabit cümlelerini ESP32 firmware'sine gömmek.
Edge-TTS ile Türkçe ses sentezlenir, ffmpeg ile ESP32'nin oynatabileceği
biçime (16 kHz, 16-bit, mono, ham s16le) çevrilir ve C başlık dosyası üretilir.

Çıktı: phrases.h  →  sketch klasörüne kopyalanır, kodda #include "phrases.h"

Kullanım:
    # 1) Kurulum
    pip install edge-tts
    # ffmpeg kurulu olmalı:  ffmpeg -version

    # 2) Cümleleri bir dosyaya yaz (her satır bir cümle; # ile başlayan satır yorumdur)
    #    Windows: Not Defteri ile phrases.txt oluşturun ve "UTF-8" olarak kaydedin.
    #    Linux/macOS: printf 'Bağlantı yok, ama ben buradayım.\nSeni duyamadım, tekrar söyler misin?\n' > phrases.txt

    # 3) Üret (Windows'ta python3 yerine python yazın)
    python3 pitircik_cumleler.py --text phrases.txt --out phrases.h --voice tr-TR-EmelNeural

    # 4) Hazır mp3'lerden üretmek isterseniz (köprüdeki ffmpeg hattınızı kullanabilirsiniz)
    python3 pitircik_cumleler.py --mp3-dir ./mp3 --out phrases.h

Çıktı dosyasının içinde:
    - Her cümle için PROGMEM dizisi
    - Phrase yapısı ve dizi
    - Toplam flash tüketimi (derleme çıktısında "Flash: ... bytes" satırına bakın)

Not (ESP32-S3): PROGMEM, ESP32 çekirdeğinde pratikte boş bir makro; sabitler
normal .rodata olarak flash'a yerleşir ve doğrudan işaretçiyle okunur.
64 KB'lık bir diziyi ses çıkışına yazarken ilk okuma flash önbelleğinden
geçtiği için birkaç milisaniye sürebilir — tek seferlik çalma için sorun değildir.
Daha büyük veri gerekirse: esp_partition_read() kullanın.
"""

import argparse
import asyncio
import json
import os
import shutil
import subprocess
import sys
import tempfile

SAMPLE_RATE = 16000
CHANNELS = 1
BITS = 16

DEFAULT_VOICES = ["tr-TR-EmelNeural", "tr-TR-AhmetNeural"]


# --------------------------------------------------------------------------
def die(msg: str) -> None:
    print(f"\n[HATA] {msg}\n", file=sys.stderr)
    sys.exit(1)


def have(binary: str) -> bool:
    return shutil.which(binary) is not None


# --------------------------------------------------------------------------
def synth(text: str, voice: str, out_mp3: str) -> None:
    """Edge-TTS ile mp3 üret."""
    try:
        import edge_tts
    except ImportError:
        die("edge-tts kurulu değil.  ->  pip install -U \"edge-tts>=7.3.1\"")

    async def run() -> None:
        comm = edge_tts.Communicate(text, voice)
        await comm.save(out_mp3)

    try:
        asyncio.run(run())
    except Exception as e:
        # 7.2.x sürümlerindeki "403 Invalid response status" hatası buraya düşer.
        die(
            f"Edge-TTS sentezi başarısız: {e}\n"
            f"  ->  pip install -U \"edge-tts>=7.3.1\"   (7.3.0+ token rotasyonunu düzeltiyor)\n"
            f"  ->  Alternatif: gTTS kullanın ya da hazır mp3 ile --mp3-dir modunu kullanın."
        )


def to_pcm16k(mp3: str, out_raw: str) -> int:
    """ffmpeg ile 16 kHz / 16-bit / mono ham s16le PCM'e çevir. Bayt sayısını döndürür."""
    if not have("ffmpeg"):
        die("ffmpeg bulunamadı. Kurun (ör. apt install ffmpeg / choco install ffmpeg).")

    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-i", mp3,
        "-af", "volume=0.5",
        "-ar", str(SAMPLE_RATE),
        "-ac", str(CHANNELS),
        "-f", "s16le",
        out_raw,
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if res.returncode != 0:
        die(f"ffmpeg dönüştürme başarısız:\n{res.stderr}")

    return os.path.getsize(out_raw)


# --------------------------------------------------------------------------
def c_array(data: bytes, name: str) -> str:
    """baytları C dizisi olarak biçimlendir."""
    lines = []
    lines.append(f"// {name}: {len(data)} bayt, {len(data)//2} örnek @ {SAMPLE_RATE} Hz s16le mono")
    lines.append(f"const uint8_t {name}[] PROGMEM = {{")
    row = []
    for i, b in enumerate(data):
        row.append(f"0x{b:02X}")
        if len(row) == 16:
            lines.append("  " + ", ".join(row) + ",")
            row = []
    if row:
        lines.append("  " + ", ".join(row) + ",")
    lines.append("};")
    lines.append(f"const uint32_t {name}_LEN = {len(data)};")
    return "\n".join(lines)


def write_header(entries_with_bytes, out_path: str) -> int:
    """entries_with_bytes: [(symbol, text, bytes)] -> gerçek başlığı yaz."""
    total = sum(len(b) for _, _, b in entries_with_bytes)

    parts = []
    parts.append("// ===========================================================")
    parts.append("// Pıtırcık — otomatik üretilmiş sabit cümle verisi")
    parts.append(f"// {SAMPLE_RATE} Hz, {BITS}-bit, mono, ham s16le")
    parts.append(f"// Toplam: {total} bayt ({total/1024:.1f} KB)")
    parts.append("// Üreten: pitircik_cumleler.py — elle düzenlemeyin.")
    parts.append("// Metin sabitleri UTF-8 kodlanmistir; C dosyasini da UTF-8 olarak saklayin.")
    parts.append("// ===========================================================")
    parts.append("#pragma once")
    parts.append("#include <Arduino.h>")
    parts.append("")
    parts.append(f"#define PHRASE_SAMPLE_RATE   {SAMPLE_RATE}")
    parts.append(f"#define PHRASE_BITS          {BITS}")
    parts.append(f"#define PHRASE_CHANNELS      {CHANNELS}")
    parts.append(f"#define PHRASE_COUNT        {len(entries_with_bytes)}")
    parts.append("")

    for i, (symbol, text, blob) in enumerate(entries_with_bytes):
        # json.dumps: tirnak, ters eğik çizgi ve satir sonunu dogru kacirir.
        # (onceki surum sadece " karakterini ele aliyordu -> bir \ C derlemesini bozardi)
        parts.append(f'#define PHRASE_TEXT_{symbol} {json.dumps(text, ensure_ascii=False)}')
    parts.append("")

    for symbol, text, blob in entries_with_bytes:
        parts.append(c_array(blob, symbol))
        parts.append("")

    # typedef: hem C++ hem C derleyicisinde gecerli olsun (salt "struct Phrase" degil)
    parts.append("typedef struct {")
    parts.append("  const uint8_t *data;")
    parts.append("  uint32_t      len;")
    parts.append("} Phrase;")
    parts.append("")
    parts.append("const Phrase PHRASES[PHRASE_COUNT] PROGMEM = {")
    for symbol, text, blob in entries_with_bytes:
        parts.append(f"  {{ {symbol}, {symbol}_LEN }},")
    parts.append("};")
    parts.append("")
    parts.append("// Çalmak için (parça parça; gerekirse çalma yarıda kesilebilir):")
    parts.append("//   for (uint32_t o = 0; o < PHRASES[0].len; o += 2048) {")
    parts.append("//     uint32_t k = PHRASES[0].len - o; if (k > 2048) k = 2048;")
    parts.append("//     ampI2S.write(PHRASES[0].data + o, k);")
    parts.append("//   }")
    parts.append("// Sonrasına 4096 bayt (~128 ms) sessizlik yazın (son hece kesilmesin).")
    parts.append("// Bu veri -6 dB üretildi: köprü sesine uygulanan '>>= 1' buna UYGULANMAZ.")
    parts.append("")

    text_out = "\n".join(parts)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(text_out)
    return total


# --------------------------------------------------------------------------
def main() -> None:
    ap = argparse.ArgumentParser(description="Pıtırcık çevrimdışı sabit cümle üreticisi")
    ap.add_argument("--text", help="Her satır bir cümle olan metin dosyası")
    ap.add_argument("--mp3-dir", help="Hazır mp3 dosyalarının bulunduğu klasör")
    ap.add_argument("--out", default="phrases.h", help="Üretilecek C başlık dosyası")
    ap.add_argument("--voice", default=DEFAULT_VOICES[0], help=f"TTS sesi ({', '.join(DEFAULT_VOICES)})")
    ap.add_argument("--prefix", default="PHRASE", help="Sembol öneki")
    args = ap.parse_args()

    if not args.text and not args.mp3_dir:
        die("--text veya --mp3-dir zorunlu.")

    entries = []   # (symbol, text, bytes)

    with tempfile.TemporaryDirectory() as tmp:
        if args.text:
            if not os.path.isfile(args.text):
                die(f"Metin dosyası yok: {args.text}")
            # utf-8-sig: Windows Not Defteri'nin eklediği BOM karakterini atar
            with open(args.text, encoding="utf-8-sig") as f:
                lines = [l.strip() for l in f if l.strip() and not l.strip().startswith("#")]
            if not lines:
                die("Metin dosyası boş.")
            print(f"[{len(lines)}] cümle sentezleniyor (ses: {args.voice}) ...")
            for i, line in enumerate(lines):
                mp3 = os.path.join(tmp, f"p{i}.mp3")
                raw = os.path.join(tmp, f"p{i}.raw")
                print(f"  [{i+1}/{len(lines)}] {line[:60]}")
                synth(line, args.voice, mp3)
                size = to_pcm16k(mp3, raw)
                with open(raw, "rb") as rf:
                    blob = rf.read()
                entries.append((f"{args.prefix}_{i}", line, blob))
        else:
            files = sorted(
                f for f in os.listdir(args.mp3_dir)
                if f.lower().endswith((".mp3", ".wav", ".m4a"))
            )
            if not files:
                die(f"Klasörde ses dosyası yok: {args.mp3_dir}")
            print(f"[{len(files)}] dosya dönüştürülüyor ...")
            for i, name in enumerate(files):
                src = os.path.join(args.mp3_dir, name)
                raw = os.path.join(tmp, f"p{i}.raw")
                size = to_pcm16k(src, raw)
                with open(raw, "rb") as rf:
                    blob = rf.read()
                entries.append((f"{args.prefix}_{i}", name, blob))

    total = write_header(entries, args.out)
    print(f"\nTamam: {args.out}")
    print(f"  Cümle sayısı : {len(entries)}")
    print(f"  Toplam flash : {total} bayt ({total/1024:.1f} KB)")
    print(f"  Süre         : {total/2/SAMPLE_RATE:.1f} sn")
    print(f"\nDosyayı sketch klasörüne kopyalayın ve kodda:")
    print(f'  #include "{os.path.basename(args.out)}"')
    print(f"  Çalma örneği {os.path.basename(args.out)} dosyasının sonunda (parça parça yazma).")


if __name__ == "__main__":
    main()
```
