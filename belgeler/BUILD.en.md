# Building Pitircik (English guide)

Pitircik is a Turkish-speaking ESP32-S3 desk robot. This guide covers the parts, wiring and software setup in English. The robot itself still speaks Turkish, and its on-device screens and the mobile app are in Turkish. The Turkish documents in this folder remain the reference if anything here differs from them.

## Parts list

| Part | Notes |
| --- | --- |
| ESP32-S3 N16R8 development board | 16 MB flash, 8 MB PSRAM |
| 1.28 inch round GC9A01 display | 240 x 240, SPI |
| INMP441 microphone | I2S |
| MAX98357A amplifier | I2S, drives the speaker |
| Small speaker | Connected to the MAX98357A output |
| DHT11 sensor | Temperature and humidity |
| LDR | Light sensor, read through the ADC |
| 2 push buttons | Physical inputs |
| 18650 cell and charger module | Battery power |
| Jumper wires and a breadboard or perfboard | For the prototype build |

## Wiring (GPIO map)

| Function | GPIO |
| --- | --- |
| Display MOSI | 11 |
| Display SCLK | 12 |
| Display CS | 10 |
| Display DC | 9 |
| Display RST | 8 |
| Display backlight | 14 |
| Microphone BCLK | 5 |
| Microphone WS | 4 |
| Microphone SD | 6 |
| Amplifier BCLK | 16 |
| Amplifier LRC | 17 |
| Amplifier DIN | 15 |
| DHT11 data | 21 |
| LDR (ADC) | 1 |
| Button 1 | 2 |
| Button 2 | 3 |
| Battery ADC | 7 |

Power the display, microphone, amplifier and sensors from the board 3.3 V rail unless a module datasheet says otherwise, and connect all grounds together.

## What you need on the computer

- A Windows computer
- Python 3.11
- An OpenAI API key for the voice bridge
- A 2.4 GHz Wi-Fi network or a Windows mobile hotspot. The ESP32 cannot see 5 GHz networks and cannot join eduroam.
- arduino-cli or the Arduino IDE if you will flash the firmware yourself

## 1. Clone the repository

```bash
git clone https://github.com/NyancatGo/Pitircik.git
cd Pitircik
```

## 2. Flash the firmware

Open `firmware/pitircik_ana/pitircik_ana.ino` in the Arduino IDE, or compile it with arduino-cli. Use these board settings:

- Board: ESP32S3 Dev Module
- USB CDC On Boot: Enabled
- Flash Size: 16MB
- Partition Scheme: Huge APP
- PSRAM: OPI PSRAM
- Upload Speed: 921600

Upload to the board over USB. The serial monitor runs at 115200 baud.

## 3. Start the voice bridge

Double-click `kopru/kopruyu_baslat.bat`. On the first run it asks for your OpenAI API key and saves it to `kopru/.env`, which is gitignored. Never commit or share that file or your key. Keep the bridge window open while you use the robot. You can check the bridge at `http://127.0.0.1:5000/durum`.

## 4. Connect the robot to Wi-Fi

1. Turn on your phone hotspot on the 2.4 GHz band and connect the computer to it. Keep the computer mobile hotspot off at the same time, because one Wi-Fi card hopping between two networks makes the robot drop. If the computer gets its internet from a cable, use the Windows mobile hotspot instead.
2. With the robot on USB, close the serial monitor and double-click `araclar/wifi_arayuzu.bat`.
3. In the Wi-Fi window, pick the network, enter its password and connect the robot.

There is no settings file to edit for Wi-Fi. The password is stored only on the board and is never printed back. The Wi-Fi window is only reachable from this computer and does not save the password. If the robot will not connect, the window says why. The most common cause is a hotspot that is not on 2.4 GHz.

## 5. Mobile app (optional)

The Android app is in `mobil/` (React Native with Expo). To run it with Expo Go:

```bash
cd mobil
npm ci
npx expo start --go --lan --port 8081
```

Scan the Metro QR code with Expo Go, then open `http://127.0.0.1:5000/uygulama/eslestir` in the laptop browser and scan the pairing QR code from the app connection screen. A ready-made Android APK is also published with the project releases.

## Turkish texts you will see

The robot speaks Turkish and its screens are Turkish. A few labels you may meet during setup:

- `Bağlantı`: connection
- `Durum`: status
- `Ayarlar`: settings
- `Köprü`: the voice bridge
- `Örnek modu dene`: try the example mode, a simulation without the robot

## Troubleshooting

- Robot does not join Wi-Fi: open the Wi-Fi window again and read the reason it gives. Check the hotspot band is 2.4 GHz.
- Bridge is open but the robot cannot connect, or gets a 403: the address can change after the phone restarts. Press the connect button in the Wi-Fi window again.
- Serial monitor shows nothing: check the baud rate is 115200 and that USB CDC On Boot is enabled.
