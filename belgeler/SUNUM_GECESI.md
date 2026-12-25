# Sunum gecesi: 2.5.1'i karta yükleme ve prova

Bilgisayardaki ajana "`belgeler/SUNUM_GECESI.md` dosyasını uygula" demen yeterli. Fiziksel adımları (kablo, buton, ses) sen yaparsın.

**Ajan için:** Kodu değiştirme, yalnız sırayla uygula. `COM5` yerine `arduino-cli board list` çıktısındaki portu yaz. Bir adım beklenen sonucu vermezse dur, çıktıyı göster. Wi-Fi şifresini ve API anahtarını ekrana yazdırma.

## 1. Hazırlık

- Önce amfinin, sonra kartın USB kablosunu tak. Seri monitörü ve açık köprü penceresini kapat.
- Telefonun hotspot'u açık (2,4 GHz). Bilgisayar ve robot ona bağlı, bilgisayarın Mobil etkin noktası **kapalı**. İkisi birden açıkken tek Wi-Fi kartı iki ağ arasında atlıyor, robot ara ara köprüye ulaşamıyor (23 Aralık'ta ölçüldü).
- Robot başka bir ağdaysa ya da telefon yeniden başladıysa `araclar\wifi_arayuzu.bat` penceresinde **Robotu bağla**, sonra uygulamada yeni QR'ı okut. Pencere açılmazsa yedeği `araclar\wifi_ayarla.bat`: bilinen ağda iki kez Enter yeter.
- Bilgisayarda indirme olmasın (Steam, Epic, Windows Update). İndirme sürerken cevaplar 10–14 saniyeye çıkıyor.

```powershell
git status
git switch main
git pull
```

`git status` kaydedilmemiş değişiklik gösteriyorsa silme, önce ne olduğuna bak.

## 2. Karttaki çalışan yazılımı yedekle

Yeni yazılım sorun çıkarırsa birkaç dakikada bu geceki haline dönersin.

```powershell
$esptool = (Get-ChildItem "$env:LOCALAPPDATA\Arduino15\packages\esp32\tools\esptool_py\*\esptool.exe" | Select-Object -Last 1).FullName
& $esptool --chip esp32s3 --port COM5 --baud 921600 read-flash 0 0x1000000 "$env:USERPROFILE\pitircik_yedek.bin"
```

Yedeğin içinde Wi-Fi şifresi de var. Depoya ekleme, kimseye gönderme.

**Geri dönüş:** `& $esptool --chip esp32s3 --port COM5 --baud 921600 write-flash 0 "$env:USERPROFILE\pitircik_yedek.bin"`

## 3. Derle ve yükle

```powershell
$fqbn = 'esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc'
arduino-cli compile --fqbn $fqbn firmware\pitircik_ana
arduino-cli upload -p COM5 --fqbn $fqbn firmware\pitircik_ana
```

- Derleme sonunda programın alanın %83'ünü kullandığı yazmalı.
- "Erase All Flash" açma. Wi-Fi, köprü adresi, ses ve kalibrasyon kartta kayıtlı, yüklemede silinmez.
- Yükleme başlamazsa: BOOT'u basılı tut, RST'ye bas-bırak, BOOT'u bırak, yeniden yükle.

Sonra `.\kopru\kopru_baslat.bat` ile köprüyü aç. "zaten bir kopru acik" derse eski pencere açık kalmıştır, onu kapatıp yeniden başlat. Seri monitörde (115200) `/durum` yaz:

| Beklenen | Değilse |
|:---|:---|
| `surum=2.5.1` | Yükleme olmamış, port doğru mu? |
| `WiFi=OK`, `Kopru=OK`, `openai=var` | `araclar\wifi_arayuzu.bat`, yedeği `araclar\wifi_ayarla.bat` |
| `OLED=ok MPU=ok Mik=ok Amfi=ok` | İlgili parçanın kablosu |
| `ses=85` | `/ses 85` |
| `Yigin`: UI 4000, Ag 10000'den fazla. `Heap bos` 150000'den fazla | 2. adımdaki yedeğe dön, çıktıyı sakla |

Soru sorunca "kopru kimligi dogrulanamadi" yazıyorsa robotla bilgisayarın imza anahtarı farklıdır. Seri monitörü kapat, eşleştir, köprüyü yeniden aç:

```powershell
.\.venv\Scripts\python.exe -m pip install pyserial
.\.venv\Scripts\python.exe araclar\robot_eslestir.py --port COM5
```

## 4. Telefon

Uygulama 1.5.0'ı kur: [indirme sayfası](https://github.com/NyancatGo/Pitircik/releases/tag/apk-son). GitHub'a giriş yapmış olman gerekir. Eski sürümün üstüne kurulur, eşleştirme durur.

1.5.0 sorun çıkarırsa uygulamayı kaldır, [1.4.1'i](../ciktilar/mobil-1.4.1/Pitircik-1.4.1-arm64.apk) kur ve QR ile yeniden eşleştir. Android eski sürümü yeninin üstüne kurmaz. Köprü ikisiyle de çalışır.

## 5. Prova (15 dakika)

Aşağıdakiler bilgisayarda taklit kartla geçti. Asıl denenmesi gereken, orada ölçülemeyen kısım: ses, mikrofon, el çırpma ve Wi-Fi.

| Yap | Olması gereken |
|:---|:---|
| Buton 1'e bas, **gözler büyüyünce** "Kendini tanıtır mısın?" de, bırak | 3-4 saniyede konuşur, cümle aralarında takılmaz |
| Uzun bir cevabın ortasında Buton 1'e bas | Hemen susar, yeniden dinler |
| "Kaç kuralın var, nasıl çalışıyor?" | 12 kural, Mamdani, ağırlık merkezi |
| Dokun, ters çevir, yan yatır | Mutlu olur, şaşırır, uyur |
| 1 saniye sertçe ileri geri salla, hemen Buton 2'ye bas | Başı döner, ekranda mutluluk düşmüştür. Düşmediyse daha sert salla |
| Buton 2'ye 5 hızlı basış, 3 çift tık | Her basışta ruh hâli ekranı, her çift tıkta nefes egzersizi |
| 1 metreden 5 kez çift alkış, sonra 1 dakika robotun yanında konuş | Alkışların çoğunda nota ve "Konusmak icin BUTON 1". Konuşurken tepki yok. Olmazsa `/alkis kapa` |
| Telefonda **Beyin** açıkken art arda 5 kez dokun, hemen Buton 1'e bas | Sevilme 1-2 saniyede artar, kıkırdama kesilir, robot hemen dinler |
| Telefonda **Sohbet**te mikrofona basılı tut, bir cümle söyle, bırak | Söylediğin balon olarak çıkar, cevabı robot söyler. İlk basışta izin sorar |
| Telefonda **Sunum → Neşeli melodi** | Onay şarkı bitmeden gelir |
| Telefonda 2 dakika sonrasına alarm kur | Çalar, Buton 1 susturur, mesajı söyler |
| "Beni yarın 8'de uyandırır mısın?" | Kurduğunu söyler. **Sonra telefondan sil** |
| Köprü penceresini kapat, soru sor, yeniden aç | Hazır cümle söyler, köprü açılınca kendisi bağlanır |

Saat 23.00'ten sonra ses yarıya iner ve ekran kısılır. Bu gece modudur, arıza değildir. Prova için `/gece kapa`, bitince `/gece ac`.

Robot cevabını soruyla bitirip iki nota çalarsa seni dinliyordur. Sunumda anlatmaya geçeceksen önce bir kez dokun, yoksa sözünü soru sanıp cevaplar.

Hepsi tamamsa provanın 2 dakikalık videosunu telefona çek, sınıfta bir aksilik olursa onu gösterirsin. **Bundan sonra kod değiştirme.** README'deki "tam prova henüz belgelenmedi" notu güncellenebilir.

## 6. Sunumdan önce

1. Bilgisayar ve telefon şarjda. **Bilgisayarın saati telefonunkiyle aynı mı bak**, değilse Ayarlar → Saat ve dil → Tarih ve saat → **Şimdi eşitle**. Köprü açıkken bilgisayar uyumaz, kapağını kapatma. Telefonun hotspot'u ve köprü açık, Mobil etkin nokta kapalı, indirme yok. OpenAI hesabında kredi olduğuna bak: telefondaki "Hazır" yalnız anahtarın bulunduğunu gösterir.
2. Önce amfi, sonra kart. Robot masada dik dursun, açılışta yukarı yönünü öğrenir. Bir kez dokun: günün sözü sahneye kalmasın.
3. Telefonda **Sunum** ekranında Köprü, Robot ve OpenAI yeşil. **Profili uygula** sesi 85 yapar, hafızayı temizler.
4. Bir deneme sorusu sor, sesin sınıfa yettiğini duy.
5. İnternet takılırsa telefondan **Çevrimdışı ol**. Gözler, sensörler ve bulanık mantık aynen çalışır.

Adım adım akış: [`DEMO_SENARYOSU.md`](DEMO_SENARYOSU.md). Muhtemel sorular: [`referans/Pitircik.md`](referans/Pitircik.md) Bölüm 17.
