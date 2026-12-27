<h1 align="center">Pıtırcık</h1>

<p align="center">
  <b>A Turkish-speaking desk robot whose mood you can explain.</b><br>
  Pet it and it smiles. Shake it and it gets dizzy. Ask why, and it shows you the fuzzy rules that fired.
</p>

<p align="center">
  <a href="https://nyancatgo.github.io/Pitircik/"><b>▶ Play with it in your browser</b></a><br>
  <sub>The robot's real firmware, compiled to WebAssembly. Nothing to install. · <a href="https://youtu.be/Co1wPBSkMi0">Watch the one-minute video</a></sub>
</p>

<p align="center">
  <a href="https://github.com/NyancatGo/Pitircik/actions/workflows/test.yml"><img src="https://github.com/NyancatGo/Pitircik/actions/workflows/test.yml/badge.svg?branch=main" alt="Tests"></a>
  <a href="https://github.com/NyancatGo/Pitircik/actions/workflows/firmware.yml"><img src="https://github.com/NyancatGo/Pitircik/actions/workflows/firmware.yml/badge.svg?branch=main" alt="Firmware build"></a>
  <a href="https://github.com/NyancatGo/Pitircik/releases/latest"><img src="https://img.shields.io/github/v/release/NyancatGo/Pitircik?filter=v*&label=release" alt="Latest release"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
  <a href="https://github.com/NyancatGo/Pitircik/labels/good%20first%20issue"><img src="https://img.shields.io/github/issues/NyancatGo/Pitircik/good%20first%20issue?label=good%20first%20issues&color=7057ff" alt="Good first issues"></a>
</p>

<p align="center">
  <img src="belgeler/gorseller/robot/pitircik.webp" width="49%" alt="The robot on a desk: an ESP32-S3 board and coloured wires on two breadboards, two blue eyes on a small OLED screen, a speaker on the left and a touch sensor in front">
  <img src="belgeler/gorseller/robot/yuzler.gif" width="43%" alt="Animation of the robot's screen: idle eyes, a smile when touched, heart eyes, listening, talking, dizzy, the mood screen with the active fuzzy rules, a yawn and sleep">
</p>

<p align="center"><sub>Left: the real robot. Right: its screen, recorded from the real firmware running on the <a href="#try-it-without-hardware">virtual board</a>.</sub></p>

<p align="center">
  <a href="#why-it-is-interesting">Why</a> ·
  <a href="#try-it-without-hardware">Try it without hardware</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#the-fuzzy-engine">Fuzzy engine</a> ·
  <a href="#build-one">Build one</a> ·
  <a href="CONTRIBUTING.md">Contribute</a> ·
  <a href="#türkçe"><b>Türkçe</b></a>
</p>

Pıtırcık (say *puh-tur-JUHK*) is an open robot built by students at Bartın University, Türkiye, from an ESP32-S3 and hobby parts. This repository holds everything: the firmware, a Python bridge that handles speech, and an Android app.

## Why it is interesting

- **A mood you can inspect.** Once a second the robot turns touch, shaking and neglect into happiness and energy with 12 fuzzy rules. Press a button and its screen lists the rules firing at that moment. The app plots the same engine next to a classic threshold model.
- **The real firmware runs without a board.** The unmodified `.ino` is compiled for a PC, connected to the real bridge, and then pressed, petted, shaken, spoken to and unplugged by a test. That is 68 of the project's 1,053 automated checks. The same layer runs it in a browser tab, and it can run [your own ESP32 sketch](araclar/sanal_kart/README.md#your-own-sketch) too.
- **A complete voice assistant in Turkish.** Speech in, speech out, tools for weather, alarms, timers and lists, and a memory of the last ten turns. The API key never leaves your computer. When the internet is down, the robot still talks with phrases stored in flash.

## Try it without hardware

**In your browser, right now.** [Open the robot](https://nyancatgo.github.io/Pitircik/), wake it up, pet it four times. The page shows which of the 12 rules fire as you play.

<p align="center">
  <a href="https://nyancatgo.github.io/Pitircik/"><img src="belgeler/gorseller/tarayici-robotu.webp" width="90%" alt="Animation of the robot in a browser: a cursor pets it, it smiles, giggles and gets heart eyes while the panel lights up the fuzzy rules behind its mood; then it is shaken and gets dizzy"></a>
</p>

**On a phone, one minute.** Download the [Android app](https://github.com/NyancatGo/Pitircik/releases/tag/apk-son) (`.apk`, Android 7+, ARM64), open it and choose **Örnek modu dene** (demo mode). Every screen works with sample data.

**On a computer, five to ten minutes.** This compiles the robot's firmware for your machine and plays the demo against the real bridge. OpenAI is faked, so you need no key.

```bash
git clone https://github.com/NyancatGo/Pitircik.git && cd Pitircik
pip install -r kopru/requirements.txt ziglang   # Python 3.11+, ziglang is a C++ compiler
arduino-cli lib install --no-deps "ArduinoJson@7.4.3" "eFLL@1.5.1" "Adafruit BusIO@1.17.4"
arduino-cli lib install --no-deps "Adafruit GFX Library@2.0.0" "Adafruit SSD1306@2.5.18"
arduino-cli lib install --no-deps "FluxGarage RoboEyes@1.1.1"
python araclar/test_sanal_kart.py demo
```

Two more ways in: `python araclar/demo.py` connects the virtual robot to the real bridge with a fake OpenAI, and the phone app can pair with it. [The virtual board](araclar/sanal_kart/README.md) can also be driven from a few lines of Python: tap it, shake it, read its screen.

## How it works

```mermaid
flowchart TB
    R["<b>Robot</b><br/>ESP32-S3 with FreeRTOS<br/>eyes, sensors, fuzzy mood,<br/>microphone, speaker"]
    A["<b>Phone app</b><br/>Expo and React Native<br/>live face, rules, chat"]
    B["<b>Bridge</b><br/>Python on your computer<br/>tools, memory, alarms"]
    O["<b>OpenAI</b><br/>speech to text, answer, text to speech"]
    R <-->|"audio and mood"| B
    A <-->|"state and commands"| B
    B <--> O
```

| Folder | What is inside |
|:---|:---|
| [`firmware/`](firmware/pitircik_ana) | The robot: FreeRTOS tasks for buttons and touch, the face and mood, the network and audio, and short sounds |
| [`kopru/`](kopru) | The bridge: streaming answers sentence by sentence, 23 tools, alarms, the phone API |
| [`mobil/`](mobil) | The app: live face, rule view, 3D control surface, chat, alarms |
| [`araclar/`](araclar) | [Virtual board](araclar/sanal_kart/README.md), Wi-Fi setup window, endurance test |
| [`web/`](web) | The page that runs the firmware in a browser |

The robot keeps its own mood, timers and face. If the bridge disappears, it carries on and reconnects by itself.

## The fuzzy engine

Mamdani inference with min, max and centroid. It runs on the board with [eFLL](https://github.com/alvesoaj/eFLL) and, written again in [170 lines of TypeScript](mobil/src/bulanik/motor.ts), in the app.

| Input | Measured as | Example | Fuzzy value |
|:---|:---|:---:|:---|
| Affection | touches in the last 60 s | 4 | *medium* 0.80 |
| Shaking | largest change from 1 g in the last 2 s | 0.2 g | *calm* 1.00 |
| Neglect | seconds since anyone interacted | 20 s | *recent* 0.50 and *a while* 0.20 |

Four rules fire together (R2 and R7 at 0.50, R3 and R8 at 0.20) and give **happiness 73.3** and **energy 73.3**. Above 65 the eyes smile, below 35 they look tired. In a sweep of 100 small steps per input, the largest jump between neighbouring results is 3.41 points; the threshold model we compare it with jumps 35 to 70. [All 12 rules and the sets](#12-kural) · [method](belgeler/DENEY_VE_KARAKTER.md) (Turkish)

## The app

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/ana-koyu.webp">
    <img src="belgeler/gorseller/mobil-1.4.1/ana-acik.webp" width="160" alt="Home screen: the robot's face with happiness, energy and temperature">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/beyin-koyu.webp">
    <img src="belgeler/gorseller/mobil-1.4.1/beyin-acik.webp" width="160" alt="Rule view: three sliders for affection, shaking and neglect, and the rules they fire">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/deney-koyu.webp">
    <img src="belgeler/gorseller/mobil-1.4.1/deney-acik.webp" width="160" alt="Experiment: a 3D control surface next to the classic threshold model">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/karakter-koyu.webp">
    <img src="belgeler/gorseller/mobil-1.4.1/karakter-acik.webp" width="160" alt="Character: heart eyes with bond, trust and affection scores">
  </picture>
</p>

Live face, the rules as they fire, a 3D control surface, chat, alarms and games. The interface is in Turkish. Screens are from version 1.4.1 in demo mode, with sample values.

## Build one

You need an ESP32-S3 N16R8 board, an SSD1306 screen, an INMP441 microphone, a MAX98357A amplifier with a speaker, an MPU6050, a TTP223B touch sensor, two buttons, a Windows PC and an OpenAI API key. The [build guide](belgeler/BUILD.en.md) goes from the parts and pins to a talking robot. It was written by a contributor from the Turkish [original](#kurulum) and has not been followed step by step on new hardware yet, so tell us if something is unclear.

## Status

| | |
|:---|:---|
| **Versions** | Robot 2.5.2, app 1.5.1 · [changelog](CHANGELOG.md) |
| **Tried on the real robot** | 2.5.1 on 23 December 2026: 22 answers in 31 minutes with no crash or restart, first sound a median of 5.3 s after releasing the button. 2.5.2 has only run on the virtual board so far. |
| **Not measured yet** | Real hand claps, a 30-minute endurance run on the robot |
| **Coming up** | OpenAI retires the current voice model on 6 January 2027. The bridge switches to its successor by itself. By keeping the connection open it now makes a sentence in 1.1 s, against 4.1 s before and 1.5 s with the old model (median of 10). It still needs [a listening test on the robot](https://github.com/NyancatGo/Pitircik/issues/15). |

Plans live in the [issues](https://github.com/NyancatGo/Pitircik/issues). Start with a [good first issue](https://github.com/NyancatGo/Pitircik/labels/good%20first%20issue) and the [contributing guide](CONTRIBUTING.md); English is welcome.

## License

[MIT](LICENSE) © Pıtırcık contributors. The firmware links RoboEyes, which is GPL-3.0, so a *compiled* firmware image must follow the GPL if you share it. See [third-party licenses](THIRD_PARTY.md). The robot's voice is AI-generated. Much of the code was written with AI coding agents, then reviewed and tried on the robot by the team.

---

# Türkçe

<p align="center">
  <b>Dokununca sevinen, sallayınca başı dönen, Türkçe konuşan masa robotu.</b><br>
  Ruh hâlini her saniye bulanık mantıkla hesaplar.
</p>

<p align="center">
  <a href="#kurulum">Kurulum</a> ·
  <a href="#bulanık-mantık">Bulanık mantık</a> ·
  <a href="#telefon-uygulaması">Telefon uygulaması</a> ·
  <a href="belgeler/DEMO_SENARYOSU.md">Demo senaryosu</a> ·
  <a href="belgeler/README_TAKIM.md">Takım kılavuzu</a>
</p>

<p align="center">
  <sub>Bartın Üniversitesi · BTS421 Robotik Programlama final projesi · MAT403 Bulanık Mantık uygulaması</sub>
</p>

---

Pıtırcık, ESP32-S3 ile çalışan ve bilerek kutusuz bırakılmış bir masa robotu. Gözlerini, sensörlerini, sesini ve ruh hâlini kendi kartı yönetir. Sorduğun soruyu bilgisayardaki Python köprüsü OpenAI'ye iletir, robot da cevabı hoparlöründen söyler. İnternet kesilirse susmaz, karttaki hazır cümlelerle konuşur.

## Ne yaparsan ne olur?

| Sen | Pıtırcık |
|:---|:---|
| **Buton 1**'e basılı tutup konuşursun | Dinler, düşünür ve cevabı sesli söyler |
| Dokunma sensörüne dokunursun | Sevinir. Çok seversen gözleri kalp olur, hızlı hızlı dokunursan kıkırdar |
| Bir saniye kadar ileri geri sallarsın | Başı döner. Sert sallarsan mutluluğu da düşer |
| Eğersin, yan yatırırsın, ters çevirirsin | O yöne bakar, uyur, şaşırır |
| İki kez alkışlarsın | Bir nota çalar, ekranında "Konuşmak için Buton 1" yazar |
| Bir dakika ilgilenmezsin | Uykuya dalar |
| **Buton 2**'ye basarsın | Ruh hâlini ve o an çalışan kuralları ekranına yazar |
| **Buton 2**'ye çift basarsın | Üç turluk nefes egzersizi yaptırır |

Robotun yok mu? Bunların çoğunu [tarayıcıda deneyebilirsin](https://nyancatgo.github.io/Pitircik/?lang=tr): orada robotun gerçek yazılımı çalışıyor, yalnız sorulara cevap veren bölüm yok.

Şunları söylemeyi dene: *"Bugün Bartın'da hava nasıl?"*, *"25 dakikalık Pomodoro başlat"*, *"Yarın sabah 8'de beni uyandır"*, *"Taş kâğıt makas oynayalım, ben taş"*, *"Ninni çal"*.

Bunlar da var:

- **Hafızalı sohbet:** Son 10 soru ve cevabı hatırlar. `/sohbet ac` yazarsan ya da telefondan **Sohbet modu**nu açarsan, cevabını soruyla bitirdiğinde butona basmanı beklemeden dinler.
- **Asistan:** Hava durumu, alarm, zamanlayıcı, Pomodoro, yapılacaklar, hesap, birim ve döviz çevirme, Vikipedi, haberler. Sayaç ve alarmları robot kendi sayar.
- **Oyun ve müzik:** Zar, yazı tura ve taş kâğıt makas ekranda canlanır. Şarkı çalarken gözleri dans eder.
- **Gece hâli:** 23.00 ile 07.00 arasında ekranını ve sesini kısar. Alarmlar tam seste kalır.

## Parçaları

<p align="center">
  <img src="belgeler/gorseller/robot/parcalar.webp" width="100%" alt="Pıtırcık'ın parçaları 1'den 10'a kadar numaralı. Numaraların karşılığı aşağıdaki tabloda">
</p>

| # | Parça | GPIO |
|:---:|:---|:---|
| 1 | **ESP32-S3 N16R8 kartı.** Beyni: sensörler, gözler, bulanık mantık ve ses burada çalışır | USB ile bilgisayara |
| 2 | **OLED ekran** (SSD1306, 0,96", 128×64). Gözleri ve bilgi ekranı | SDA&nbsp;41<br>SCL&nbsp;42 |
| 3 | **Mikrofon** (INMP441). Kulağı: sesi 16 kHz kaydeder | WS&nbsp;4 · SCK&nbsp;5<br>SD&nbsp;6 |
| 4 | **İki buton.** Buton 1 konuşmak, Buton 2 ruh hâlini görmek için | Buton&nbsp;1:&nbsp;40<br>Buton&nbsp;2:&nbsp;39 |
| 5 | **Dokunma sensörü** (TTP223B). Okşandığını anlar | 47 |
| 6 | **İvmeölçer** (MPU6050, GY-521). Denge duyusu: sallanmayı, eğilmeyi, ters dönmeyi ve sıcaklığı ölçer | SDA&nbsp;41<br>SCL&nbsp;42 |
| 7 | **Amfi** (MAX98357A). Hoparlörü sürer | DIN&nbsp;7 · BCLK&nbsp;15<br>LRC&nbsp;16 |
| 8 | **Hoparlör** (8 Ω, 3 W). Sesi buradan çıkar | Amfiye |
| 9 | **USB-C güç girişi.** Amfiye ayrı 5 V verir | Yalnız amfiye |
| 10 | **Kondansatör** (470 µF). Amfinin ani akım isteğini karşılar | Amfinin 5 V hattı |

> **Güç:** Amfi ayrı bir USB kablosundan beslenir. Böylece hoparlörün çektiği akım kartı yeniden başlatmaz. Önce amfinin, sonra kartın kablosunu tak.

Kart, 830 noktalı iki breadboard'un arasında oturur. Parça listesi ve kablolama planı [`Pitircik.md`](belgeler/referans/Pitircik.md) belgesinde, plandan sonra değişenler [iş dosyasının](belgeler/arsiv/PITIRCIK_IS_DOSYASI.md) 3. bölümünde.

## Nasıl çalışıyor?

```mermaid
flowchart TB
    R["Pıtırcık<br/>gözler, sensörler,<br/>bulanık mantık,<br/>mikrofon, hoparlör"]
    T["Telefon<br/>Android uygulaması"]
    K["Köprü<br/>bilgisayarda Python"]
    O["OpenAI<br/>yazıya çevirme,<br/>cevap, seslendirme"]
    R <-->|"ses ve ruh hâli<br/>Wi-Fi"| K
    T <-->|"durum ve komutlar"| K
    K <--> O
```

- **Pıtırcık** gözlerini, sensörlerini, bulanık mantığını, sayaçlarını ve sesini kendi yönetir. Köprü kapalıyken de tepki vermeyi sürdürür.
- **Köprü** bilgisayarda çalışır. Sesi OpenAI'ye gönderir, cevabı ve seslendirmesini alır, hava ve haber gibi araçları kullanır. İlk cümle çalarken sonraki cümle hazırlanır.
- **Telefon** robota değil köprüye bağlanır. Robotu izler, komutlarını köprü üzerinden gönderir.

Kartta FreeRTOS ile üç ana görev ve düğmeleri örnekleyen küçük bir görev paralel çalışır: `uiTask` gözlere, sensörlere ve bulanık mantığa, `netTask` Wi-Fi'a, mikrofona ve hoparlöre, `hmmTask` kısa tepki seslerine bakar. Robotun o an ne yaptığını bir durum makinesi belirler:

```mermaid
stateDiagram-v2
    direction TB
    state "Boşta" as IDLE
    state "Dinliyor" as LISTENING
    state "Düşünüyor" as THINKING
    state "Konuşuyor" as TALKING
    state "Mutlu, üzgün, şaşkın" as DUYGU
    state "Başı dönüyor" as DIZZY
    state "Uyuyor" as SLEEPY
    [*] --> IDLE
    IDLE --> LISTENING: Buton 1
    LISTENING --> THINKING: bırakınca
    THINKING --> TALKING: cevap gelince
    TALKING --> LISTENING: sohbet modu açıkken<br/>soruyla bitirirse
    TALKING --> DUYGU: cevabın duygusu
    IDLE --> DUYGU: dokunma
    IDLE --> DIZZY: sallama
    IDLE --> SLEEPY: 60 sn ilgisizlik
    DUYGU --> IDLE
    DIZZY --> IDLE
    SLEEPY --> IDLE
```

Mutlu yüz dokunmada 2, duygu yüzü cevaptan sonra 3, baş dönmesi 2,5 saniye sürer. Uykudan herhangi bir etkileşim uyandırır.

## Bulanık mantık

Robot her saniye üç şeye bakar: son bir dakikada kaç kez dokunuldu (**sevilme**), ne kadar sallandı (**sallanma**), en son ne zaman ilgi gördü (**ilgisizlik**). [eFLL](https://github.com/alvesoaj/eFLL) kütüphanesiyle Mamdani çıkarımı yapar ve ağırlık merkezi yöntemiyle iki puan bulur: **mutluluk** ve **enerji**.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/uyelik-koyu.webp">
  <img align="right" width="340" src="belgeler/gorseller/mobil-1.4.1/uyelik-acik.webp" alt="Üyelik eğrileri. Sevilme 4 iken orta 0,80. Sallanma 0,2 g iken sakin 1,00. İlgisizlik 20 sn iken yeni 0,50 ve biraz 0,20">
</picture>

### Bir örnek

Bir dakikada 4 kez dokunuldu, neredeyse hiç sallanmadı (0,2 g) ve 20 saniyedir kimse ilgilenmiyor.

1. **Bulanıklaştırma.** 4 dokunuş 0,80 derecesiyle *orta* sayılır. 20 saniye ise aynı anda hem 0,50 *yeni* hem 0,20 *biraz* olur.
2. **Kurallar.** Dört kural birden çalışır: R2 ve R7 0,50, R3 ve R8 0,20 gücünde.
3. **Durulaştırma.** Kuralların çıkışları birleşir, oluşan alanın ağırlık merkezi alınır.

Sonuç: mutluluk **73,3**, enerji **73,3**. Eğriler telefondaki Beyin ekranından.

### Sonuç nereye gidiyor?

- **Gözlere.** Mutluluk 65'i geçince gözleri güler. Mutluluk ya da enerji 35'in altına inince yorgun bakar.
- **Sohbete.** Köprü puanları "mutlusun, biraz yorgunsun" gibi kelimelere çevirip dil modeline verir.
- **Sana.** Çalışan kuralları Buton 2 ile robotun ekranında, `/durum` ile seri monitörde ya da telefondaki Beyin ekranında görürsün.

<br clear="right">

### 12 kural

| | Mutluluk | | Enerji |
|:---:|:---|:---:|:---|
| **R1** | sevilme çok → *mutlu* | **R7** | ilgisizlik yeni → *canlı* |
| **R2** | sevilme orta ve ilgisizlik yeni → *mutlu* | **R8** | ilgisizlik biraz → *orta* |
| **R3** | sevilme orta ve ilgisizlik biraz ya da uzun → *normal* | **R9** | ilgisizlik uzun → *yorgun* |
| **R4** | sevilme az ve ilgisizlik yeni ya da biraz → *normal* | **R10** | sevilme çok → *canlı* |
| **R5** | sevilme az ve ilgisizlik uzun → *üzgün* | **R11** | sallanma hafif → *canlı* |
| **R6** | sallanma sert → *üzgün* | **R12** | sallanma sert → *yorgun* |

<details>
<summary><b>Kümelerin sınırları</b></summary>

| Değişken | Nasıl ölçülür? | Kümeler |
|:---|:---|:---|
| **Sevilme** (0–10) | Son 60 saniyedeki dokunuş sayısı | az (0, 0, 1, 3) · orta (1, 3.5, 3.5, 6) · çok (4, 7, 10, 10) |
| **Sallanma** (0–2 g) | Son 2 saniyedeki en büyük ivme sapması, \|a\| − 1 g | sakin (0, 0, 0.2, 0.5) · hafif (0.3, 0.7, 0.7, 1.1) · sert (0.9, 1.3, 2, 2) |
| **İlgisizlik** (0–120 sn) | Son etkileşimden bu yana geçen süre | yeni (0, 0, 10, 30) · biraz (15, 40, 40, 70) · uzun (50, 80, 120, 120) |
| **Mutluluk** (0–100) | Hesaplanır | üzgün (0, 0, 20, 40) · normal (30, 50, 50, 70) · mutlu (60, 80, 100, 100) |
| **Enerji** (0–100) | Hesaplanır | yorgun (0, 0, 20, 40) · orta (30, 50, 50, 70) · canlı (60, 80, 100, 100) |

Ortadaki iki sayısı eşit olanlar üçgen, diğerleri yamuk kümedir.

</details>

### Kendin dene

1. Telefonda **Örnek modu dene → Beyin → Simülasyon** yolunu aç ve **Sıfırla**'ya bas. Yukarıdaki örneği görürsün.
2. Yalnız sevilmeyi 8'e çıkar. Mutluluk **84,4**, enerji **78,2** olur.
3. Robotta seri monitöre `/bulanik 0 1.8 10` yaz. Sert sallanan robotun mutluluğu **29,2**'ye düşer, enerjisi **50**'de kalır. Çünkü R7 enerjiyi yukarı, R12 aşağı çeker ve ikisi dengelenir.

### Klasik eşikten farkı

Telefondaki **Deney** ekranı aynı girdileri iki yöntemle hesaplar. Her girişi 100 küçük adımda taradık ve ardışık iki sonuç arasındaki en büyük sıçramaya baktık:

| | Klasik eşik | Bulanık mantık |
|:---|---:|---:|
| Mutluluk | 35 puan | **3,41 puan** |
| Enerji | 70 puan | **3,41 puan** |

Klasik modelde bir eşik geçilince ruh hâli birden değişiyor, bulanık modelde yumuşakça kayıyor. Sonuç seçilen eşiklere ve adım büyüklüğüne bağlı. Yöntem [Deney ve Karakter](belgeler/DENEY_VE_KARAKTER.md) belgesinde.

## Telefon uygulaması

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/ana-koyu.webp">
    <img src="belgeler/gorseller/mobil-1.4.1/ana-acik.webp" width="160" alt="Ana ekran: robotun yüzü, mutluluk, enerji ve sıcaklık">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/beyin-koyu.webp">
    <img src="belgeler/gorseller/mobil-1.4.1/beyin-acik.webp" width="160" alt="Beyin ekranı: üç kaydırıcı ve çalışan kurallar">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/deney-koyu.webp">
    <img src="belgeler/gorseller/mobil-1.4.1/deney-acik.webp" width="160" alt="Deney ekranı: 3B kontrol yüzeyi ve klasik modelle karşılaştırma">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/karakter-koyu.webp">
    <img src="belgeler/gorseller/mobil-1.4.1/karakter-acik.webp" width="160" alt="Karakter ekranı: kalp gözler ve bağ, güven, sevgi puanları">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/mobil-1.4.1/asistan-koyu.webp">
    <img src="belgeler/gorseller/mobil-1.4.1/asistan-acik.webp" width="160" alt="Asistan ekranı: açık sayaçlar ve yeni sayaç kurma">
  </picture>
</p>

<p align="center">
  <sub>Pıtırcık, Beyin, Deney, Karakter ve Asistan ekranları. Görüntüler 1.4.1 sürümünün örnek modundan, ölçümler temsilî.</sub>
</p>

**[Android uygulamasını indir](https://github.com/NyancatGo/Pitircik/releases/tag/apk-son)** (Android 7.0 ve üzeri, ARM64). Sayfadaki `.apk` dosyasına dokun. GitHub hesabı gerekmez.

Robot yanında değilse **Örnek modu dene** ile bütün ekranları gezebilirsin.

- **Beyin** çalışan kuralları canlı gösterir, **Deney** klasik modelle karşılaştırır.
- **Karakter** robotun hatırlayacağı takma adı, sevdiğin bir şeyi ve aranızdaki bağı tutar.
- **Kumanda** yüzleri, oyunları ve melodileri, **Sunum** sahnede işe yarayan hızlı düğmeleri açar.
- **Asistan** sayaç, alarm ve yapılacaklar listesidir.
- **Sohbet**te yazarak ya da mikrofona basılı tutup konuşarak sorarsın, cevabı robot söyler.

## Kurulum

**Gerekenler:** Windows bilgisayar, Python 3.11, OpenAI API anahtarı, 2,4 GHz Wi-Fi ya da Windows Mobil Etkin Nokta. Robota yazılım yükleyeceksen `arduino-cli`. ESP32 5 GHz ağları görmez ve eduroam'a bağlanamaz.

### 1. Köprüyü başlat

Depo klasöründe PowerShell aç:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r kopru\requirements.txt
```

OpenAI anahtarını Windows ortam değişkeni olarak ekle: *Başlat → "Hesabınız için ortam değişkenlerini düzenleyin" → Yeni*, adı `OPENAI_API_KEY`. Sonra köprüyü aç:

```powershell
.\kopru\kopru_baslat.bat
```

`OPENAI_API_KEY: VAR` ve `KOPRU HAZIR` satırlarını görünce hazır. Güvenlik Duvarı sorarsa özel ağ için izin ver, pencereyi açık bırak.

> **Dikkat:** Anahtarı koda, dosyaya ya da sohbete yazma. Anahtar yoksa köprü yine açılır, robot hazır cümlelerle konuşur.

### 2. Robota yazılımı yükle

Kartta zaten 2.5.2 varsa bu adımı atla. Yüklemeden önce seri monitörü kapat.

```powershell
$fqbn = 'esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc'
arduino-cli board list
arduino-cli compile --fqbn $fqbn firmware\pitircik_ana
arduino-cli upload -p COM5 --fqbn $fqbn firmware\pitircik_ana
```

`COM5` yerine `board list` çıktısındaki portu yaz.

<details>
<summary><b>Arduino ortamını ilk kez kuruyorsan</b></summary>

```powershell
$esp = 'https://espressif.github.io/arduino-esp32/package_esp32_index.json'
arduino-cli core update-index --additional-urls $esp
arduino-cli core install esp32:esp32@4.0.0 --additional-urls $esp
arduino-cli lib install --no-deps "ArduinoJson@7.4.3" "eFLL@1.5.1" "Adafruit BusIO@1.17.4" "Adafruit GFX Library@2.0.0" "Adafruit SSD1306@2.5.18" "FluxGarage RoboEyes@1.1.1"
```

</details>

### 3. Robotu Wi-Fi'a bağla

1. Telefonunun hotspot'unu aç (**2,4 GHz**) ve bilgisayarı ona bağla. Bilgisayarın kendi **Mobil etkin nokta**sı kapalı kalsın: ikisi birden açıkken tek Wi-Fi kartı iki ağ arasında atlar ve robot ara ara kopar. (İnternet kablodan geliyorsa tersine, Mobil etkin noktayı kullan.)
2. Robot USB'deyken seri monitörü kapat ve [`araclar/wifi_arayuzu.bat`](araclar/wifi_arayuzu.bat) dosyasına çift tıkla. Wi-Fi penceresi açılır, bilgisayarın bağlı olduğu ağ seçili gelir.
3. Şifreyi yaz, **Robotu bağla**'ya bas. Robot bu ağı zaten biliyorsa şifre gerekmez.
4. Robot gülümseyip **Bağlandı!** yazınca hazır. Olmazsa pencere nedenini ve ne yapacağını söyler.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="belgeler/gorseller/wifi-penceresi-koyu.webp">
    <img src="belgeler/gorseller/wifi-penceresi-acik.webp" width="100%" alt="Wi-Fi penceresinin üç hâli: ağ seçip şifre yazma, robotun ağa bağlanması ve gülen robotla Bağlandı yazısı">
  </picture>
</p>

<details>
<summary><b>Pencere açılmazsa: yazıyla bağlama</b></summary>

[`araclar/wifi_ayarla.bat`](araclar/wifi_ayarla.bat) aynı işi siyah pencerede yapar. Ağ adını ve köprü adresini kendisi bulur, şifreyi gizli sorar. Robot bu ağı zaten biliyorsa iki kez Enter yeter.

Sonucu seri monitörde de görebilirsin: 115200 baud, `/durum`. `surum=2.5.2`, `WiFi=OK`, `Kopru=OK` ve `openai=var` yazmalı.

</details>

<details>
<summary><b>Elle bağlama</b></summary>

Seri monitörde satır sonunu "Yeni satır" yap:

```
/ssid <ağ adı>
/sifre <ağ şifresi>
/kopru 192.168.137.1
/baglan
/durum
```

Bu adres Windows etkin noktası içindir. Telefonun hotspot'unda Wi-Fi penceresini kullan: köprü robotun ağını ondan öğrenir.

</details>

<details>
<summary><b>İsteğe bağlı: imzalı robot bağlantısı</b></summary>

[`robot_eslestir.py`](araclar/robot_eslestir.py) robotla köprü arasında ortak bir anahtar kurar. Telefonun QR eşleştirmesinden bağımsızdır.

```powershell
.\.venv\Scripts\python.exe -m pip install pyserial
.\.venv\Scripts\python.exe araclar\robot_eslestir.py --port COM5
```

Ardından köprüyü yeniden başlat.

</details>

### 4. Telefonu bağla

1. Telefonda [indirme sayfasını](https://github.com/NyancatGo/Pitircik/releases/tag/apk-son) aç, `.apk` dosyasına dokun ve kur. GitHub hesabı gerekmez. Android "bilinmeyen kaynak" diye sorarsa tarayıcına izin ver.
2. Bilgisayarda `http://127.0.0.1:5000/uygulama/eslestir` sayfasını aç.
3. Telefonda **Pıtırcık'ı eşleştir → QR kodu okut** yolunu izle.
4. **Sunum** ekranında Köprü ve Robot **Bağlı** olunca **Selam**'a bas.

Telefon, robot ve bilgisayar aynı yerel ağda olmalı. Başka bir ağdan bağlanmak için [Tailscale kurulumuna](belgeler/README_TAKIM.md#telefonu-her-yerden-bağlama-tailscale) bak. Kamera kullanmak istemezsen **Elle bağlan**'ı seç, eşleştirme anahtarı bilgisayardaki `kayitlar/uygulama_anahtari.txt` dosyasında.

## Seri komutlar

Seri monitör 115200 baud, satır sonu "Yeni satır". En çok işe yarayanlar:

| Komut | Ne yapar? |
|:---|:---|
| `/durum` | Sürümü, ruh hâlini, çalışan kuralları, Wi-Fi'ı ve köprüyü gösterir |
| `/sor <metin>` | Mikrofonsuz soru sorar |
| `/bulanik S H I` | Bulanık mantığı elle dener, örneğin `/bulanik 8 0 5` |
| `/yuz <ad>` | Yüz gösterir: happy, sad, surprised, dizzy, listening, thinking, sleepy, idle |
| `/mimik <ad>` | Kısa jest oynatır: happy, surprised, sad, sleepy |
| `/ses <0-100>` | Sesi ayarlar ve kartta saklar. Önerilen 85 |
| `/cevrimdisi`, `/cevrimici` | İnternetsiz modu açar ve kapatır |
| `/demo` | Sunum ayarını yapar: ses 85, uyku 60 sn. **Konuşma hafızasını ve sayaçları siler** |
| `/yardim` | Bütün komutları listeler |

Tam liste [takım kılavuzunun 5. bölümünde](belgeler/README_TAKIM.md#5-seri-komutlar).

## Sorun giderme

| Belirti | İlk bakılacak yer |
|:---|:---|
| Robot Wi-Fi'a bağlanmıyor | [Wi-Fi penceresini](araclar/wifi_arayuzu.bat) aç, nedenini söyler. En sık: hotspot'un bandı 2,4 GHz değil |
| Robot ara ara kopuyor | Telefonun hotspot'u ile bilgisayarın Mobil etkin noktası aynı anda açık mı? Birini kapat |
| Hep hazır cümle söylüyor | Köprü penceresi açık mı? `/durum` çıktısında `Kopru=OK` ve `openai=var` olmalı |
| Köprü açık ama robot bağlanmıyor ya da `403` alıyor | Telefon yeniden başlayınca adres değişir. [Wi-Fi penceresinde](araclar/wifi_arayuzu.bat) **Robotu bağla**'ya bas |
| Gündüz ekranı kısık, sesi yarı, saati yanlış | Kendini gece sanıyor. Bilgisayarın saatini düzelt: Ayarlar → Saat ve dil → Tarih ve saat → **Şimdi eşitle**, sonra köprüyü yeniden aç |
| Konuşuyor görünüyor ama ses yok | Amfinin ayrı USB kablosu takılı mı? Ses kısılmış olabilir, `/ses 85` dene |
| Telefon köprüyü bulamıyor | Aynı ağda mısınız? Güvenlik Duvarı'nda TCP 5000 açık mı? |
| Telefondaki düğmeler kapalı | Robotun dinlemeyi, düşünmeyi ya da konuşmayı bitirmesini bekle |
| Profil kaydedilmiyor (409) | Başka bir telefon değiştirmiş. Karakter ekranında **Güncel profili yükle**'ye bas |

Fazlası [takım kılavuzunun 8. bölümünde](belgeler/README_TAKIM.md#8-sık-sorunlar).

## Testler ve güncel durum

Güncel sürümler robot **2.5.2** ve uygulama **1.5.1**. 1.053 otomatik kontrol var ve [her pull request'te çalışıyor](https://github.com/NyancatGo/Pitircik/actions/workflows/test.yml):

| Ne deneniyor? | Kontrol |
|:---|---:|
| Köprü | 561 kontrol, 76 protokol, alarm, ses ve hata testi, 18 karakter testi |
| Asistan araçları | 65 |
| Telefon uygulaması | 120 test, TypeScript ve ESLint |
| Robotun gerçek yazılımı, bilgisayardaki [sanal kartta](araclar/sanal_kart/README.md) | 68 |
| Aynı yazılım, [tarayıcıda](https://nyancatgo.github.io/Pitircik/) | 15 |
| Köprü protokolü, sanal robotla | 13 |
| Dayanıklılık aracı, sahte sunucuyla | 28 |
| Alkış, butonsuz dinleme ve duruş algılama | 31 |
| Wi-Fi penceresi (38'i taklitle, 4'ü robotun gerçek yazılımıyla) | 42 |
| Masaüstü kısayolları | 16 |

2.5.1 yazılımı ayrıca bir ESP32-S3 taklitçisinde (QEMU) açılıp gerçek köprüye bağlandı. [Demo senaryosunun](belgeler/DEMO_SENARYOSU.md) 12 adımı, köprünün ve ağın kopması, elektriğin kesilmesi, telefon mikrofonu ve art arda 41 soru denendi. Çökme ve bellek sızıntısı görülmedi. OpenAI, ses ve mikrofon bu denemede yapaydı.

Telefondaki bulanık mantık motoru ile karttaki kod 42.099 noktada karşılaştırıldı. Her noktada aynı kurallar çalıştı, en büyük fark 0,00005 puan oldu. Robot yazılımı kartın uygulama alanının %83'ünü kullanıyor.

23 Aralık'ta 2.5.1 gerçek robota, 1.5.0 gerçek telefona yüklendi: 31 dakikada 22 cevap, hiç çevrimdışı cümle ve yeniden başlama yok. Ölçümler [doğrulama kılavuzunda](belgeler/ROBOT_DOGRULAMA.md#23-aralık-2026-gerçek-robot).

> **Gerçek robotta henüz denenmeyen:** 2.5.2'nin kendisi, Buton 2'nin tek basışı, gerçek el çırpmasının algılanma oranı ve 30 dakikalık dayanıklılık testi.

<details>
<summary><b>Testleri kendin çalıştır</b></summary>

```powershell
.\.venv\Scripts\python.exe kopru\test_kopru.py --offline
.\.venv\Scripts\python.exe kopru\test_yeni_surum.py
.\.venv\Scripts\python.exe kopru\test_karakter.py
.\.venv\Scripts\python.exe kopru\test_zeka.py
.\.venv\Scripts\python.exe araclar\test_dayaniklilik.py
.\.venv\Scripts\python.exe araclar\test_sanal_robot.py
.\.venv\Scripts\python.exe araclar\test_wifi_arayuzu.py
.\.venv\Scripts\python.exe araclar\test_kisayol.py
.\.venv\Scripts\python.exe araclar\test_sanal_kart.py
Set-Location mobil
npm ci
npm run typecheck
npm run lint
$env:PITIRCIK_CANLI_TEST = '0'
npm test
```

`test_sanal_kart.py` robotun gerçek yazılımını bilgisayarda derler. `arduino-cli` kitaplıkları ve bir C++ derleyicisi (g++, clang++ ya da `pip install ziglang`) ister, yoksa bunu söyleyip atlar.

</details>

## Güvenlik ve gizlilik

- OpenAI anahtarı yalnız bilgisayardaki ortam değişkeninde durur. Kodda, günlükte ve robotta yer almaz.
- Wi-Fi şifresi yalnız kartta saklanır ve geri yazdırılmaz. Wi-Fi penceresi yalnız bu bilgisayara açıktır, şifreyi kaydetmez.
- Köprü yalnız izinli yerel ağlardan istek kabul eder. Telefon ayrıca eşleştirme anahtarı ister.
- Sorduğun soru cevap için OpenAI'ye gider. Köprü ses kaydını saklamaz, soru ve cevap metnini yalnız bilgisayardaki `kayitlar/` klasörüne yazar. Bu klasör depoya girmez.
- Günde 300 istek ve soru başına 6 saniyelik kayıt sınırı bütçeyi korur.
- Robotun sesi yapay zekâyla üretilir, bir insanın kaydı değildir.

## Depoda ne nerede?

| Klasör | İçinde |
|:---|:---|
| [`firmware/`](firmware/pitircik_ana) | Robotun yazılımı: ana dosya ile yüz, hareket, ses ve alkış kodları |
| [`kopru/`](kopru) | Python köprüsü: sunucu, asistan araçları, alarmlar, telefon API'si ve testleri |
| [`mobil/`](mobil) | Expo ve React Native uygulaması, telefondaki bulanık mantık motoru |
| [`araclar/`](araclar) | Wi-Fi penceresi, robot eşleştirme, ses üretimi, sanal kart, dayanıklılık testi |
| [`web/`](web) | Robotun gerçek yazılımını tarayıcıda çalıştıran sayfa |
| [`belgeler/`](belgeler) | Kılavuzlar, raporlar ve görseller |

| Belge | Ne zaman lazım olur? |
|:---|:---|
| [Takım kılavuzu](belgeler/README_TAKIM.md) | Kurulum, bütün komutlar, sık sorunlar |
| [Demo senaryosu](belgeler/DEMO_SENARYOSU.md) | 7–8 dakikalık sunum akışı ve konuşmacı cümleleri |
| [Donanım planı](belgeler/referans/Pitircik.md) | Parça listesi, kablolama ve sunum için hazır cevaplar |
| [Robot doğrulama](belgeler/ROBOT_DOGRULAMA.md) | Gerçek robotta ve taklitçide ölçülenler |
| [Deney ve Karakter](belgeler/DENEY_VE_KARAKTER.md) | Deney yöntemi, CSV alanları, profil ve oyun |
| [Uygulamayı geliştirme](mobil/README.md) | Expo ile çalışma ve APK derleme |
| [Değişiklik günlüğü](CHANGELOG.md) · [Katkı rehberi](CONTRIBUTING.md) | Sürümlerde ne değişti, nasıl katkı verilir |
| [Arşiv](belgeler/arsiv) | Eski raporlar ve geliştirme notları |

---

<p align="center"><sub>Pıtırcık · Bartın Üniversitesi · 2026</sub></p>
