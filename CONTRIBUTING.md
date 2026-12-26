# Contributing · Katkı rehberi

[English](#english) · [Türkçe](#türkçe)

## English

Issues and pull requests in English are welcome. You do not need the robot: every part can be run and tested on a computer.

**Pick something.** Issues labelled [good first issue](https://github.com/NyancatGo/Pitircik/labels/good%20first%20issue) say which files to open, what "done" means and how to test it. Leave a comment before you start so two people do not do the same work. For a larger idea, open an issue first.

**Set up and test the part you change.**

| Part | Folder | Setup | Tests |
|:---|:---|:---|:---|
| Bridge | `kopru/` | Python 3.11, `pip install -r kopru/requirements.txt` | `python kopru/test_kopru.py --offline`, `python kopru/test_yeni_surum.py` |
| Phone app | `mobil/` | Node 22, `npm ci` | `npm run typecheck`, `npm run lint`, `npm test` |
| Firmware | `firmware/` | `arduino-cli` libraries from the [README](README.md#try-it-without-hardware) and a C++ compiler | `python araclar/test_sanal_kart.py` |
| Browser robot | `web/` | The same, plus [Emscripten](https://emscripten.org/docs/getting_started/downloads.html) | `python araclar/web_robot.py`, `node araclar/test_web_robot.mjs` |

None of these tests need an OpenAI key, and none of them cost money. CI runs them on every pull request.

**See it all work together without a robot or a key.** `python araclar/demo.py` starts the real bridge with a fake OpenAI and connects a virtual robot to it. The phone app can pair with it as if it were the real thing.

**House rules.**

- Fix one thing per pull request and add a test that fails without your change.
- The fuzzy sets and the 12 rules are the subject of a university course. Discuss them in an issue before changing them.
- If you change a screen or a message, attach a screenshot. Say in the pull request what you tried and what you could not try.
- Never commit keys, passwords or anything from `kayitlar/`.

**Reading the code.** Names and comments are in Turkish. These words cover most of it:

| Turkish | English | Turkish | English |
|:---|:---|:---|:---|
| köprü | bridge | nabız | heartbeat (robot status message) |
| araçlar | tools | teslim | delivery (command acknowledgement) |
| belgeler | docs | sevilme / sallanma / ilgisizlik | being petted / being shaken / being ignored |
| kart | board | bulanık | fuzzy |
| ses / yüz / uyku | sound / face / sleep | sayaç / alarm / görev | timer / alarm / task |

New code may use English names.

## Türkçe

Robotun olmasa da katkı verebilirsin: her parça bilgisayarda çalışıyor ve deneniyor.

1. **Bir iş seç.** [good first issue](https://github.com/NyancatGo/Pitircik/labels/good%20first%20issue) etiketli işlerde hangi dosyaya bakacağın, işin ne zaman bitmiş sayılacağı ve nasıl deneneceği yazıyor. Başlamadan yorum bırak. Büyük bir fikrin varsa önce issue aç.
2. **Depoyu çatalla, dal aç.** `git switch -c kisa-bir-ad`
3. **Değiştirdiğin parçayı kur ve dene.** Komutlar yukarıdaki tabloda. Testler OpenAI anahtarı istemez, para harcamaz. `python araclar/demo.py` sahte yapay zekâlı köprüyü ve sanal robotu birlikte açar; telefon uygulaması da buna bağlanabilir.
4. **Pull request aç.** Ne değişti, nasıl denedin, neyi deneyemedin: üçünü de yaz. Ekran değiştiyse görüntü ekle.

Kurallar:

- Her pull request tek bir işi yapsın ve o iş olmadan kalan bir test içersin.
- Bulanık mantık kümeleri ve 12 kural ders konusu. Değiştirmeden önce issue'da konuşalım.
- Anahtar, şifre ya da `kayitlar/` klasöründen bir şey ekleme.
- Kullanıcının gördüğü metinler Türkçe, kısa ve sade olsun.

Takılırsan issue'nun altına sor. Cevap birkaç gün sürebilir: projeyi öğrenciler yürütüyor.
