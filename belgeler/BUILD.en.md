# Building Pitircik (English guide)

Pitircik is a Turkish-speaking ESP32-S3 desk robot. This guide covers the parts, wiring and software setup in English, following the Turkish README. The robot itself speaks Turkish, and its on-device screens are Turkish. If anything here differs from the Turkish documents in this folder, the Turkish documents win.

## Parts list

| Part | GPIO |
| --- | --- |
| ESP32-S3 N16R8 development board, 16 MB flash and 8 MB PSRAM | USB to the computer |
| OLED display, SSD1306, 0.96 inch, 128x64 | SDA 41, SCL 42 |
| INMP441 microphone, records at 16 kHz | WS 4, SCK 5, SD 6 |
| Two push buttons. Button 1 is for talking, button 2 shows the mood | Button 1: 40, button 2: 39 |
| TTP223B touch sensor | 47 |
| MPU6050 (GY-521) accelerometer, also measures temperature | SDA 41, SCL 42 |
| MAX98357A amplifier | DIN 7, BCLK 15, LRC 16 |
| Speaker, 8 ohm, 3 W | To the amplifier |
| USB-C power input, gives the amplifier a separate 5 V | Amplifier only |
| 470 uF capacitor, covers the amplifier current peaks | Amplifier 5 V line |

The amplifier is powered from a separate USB cable, so the current the speaker draws does not restart the board. Connect all grounds together. Plug in the amplifier's cable first, then the board's.

## What you need on the computer

- A Windows computer
- Python 3.11
- An OpenAI API key
- A 2.4 GHz Wi-Fi network or a Windows mobile hotspot
- arduino-cli

The ESP32 cannot see 5 GHz networks and cannot join eduroam.

## 1. Start the voice bridge

Clone the repository and open PowerShell in its folder:

```powershell
git clone https://github.com/NyancatGo/Pitircik.git
cd Pitircik
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r kopru\requirements.txt
```

Add your OpenAI key as a Windows environment variable: Start, then "Edit environment variables for your account", then New, with the name `OPENAI_API_KEY`. The key lives only in that environment variable. Do not write it into code, a file or a chat, and never commit or share it.

Then start the bridge:

```powershell
.\kopru\kopru_baslat.bat
```

It is ready when you see `OPENAI_API_KEY: VAR` and `KOPRU HAZIR`. If the firewall asks, allow it on private networks, and leave the window open.

## 2. Flash the firmware

Skip this step if the board already has the current firmware. Close the serial monitor before uploading.

```powershell
$fqbn = 'esp32:esp32:esp32s3:FlashMode=qio,FlashSize=16M,PSRAM=opi,PartitionScheme=app3M_fat9M_16MB,USBMode=hwcdc,CDCOnBoot=cdc'
arduino-cli compile --fqbn $fqbn firmware\pitircik_ana
arduino-cli upload -p COM5 --fqbn $fqbn firmware\pitircik_ana
```

**First time on this computer?** Install the ESP32 core and the libraries before compiling:

```powershell
$esp = 'https://espressif.github.io/arduino-esp32/package_esp32_index.json'
arduino-cli core update-index --additional-urls $esp
arduino-cli core install esp32:esp32@4.0.0 --additional-urls $esp
arduino-cli lib install --no-deps "ArduinoJson@7.4.3" "eFLL@1.5.1" "Adafruit BusIO@1.17.4" "Adafruit GFX Library@2.0.0" "Adafruit SSD1306@2.5.18" "FluxGarage RoboEyes@1.1.1"
```

Replace `COM5` with the port shown by `arduino-cli board list`. The serial monitor runs at 115200 baud, with the line ending set to newline.

## 3. Connect the robot to Wi-Fi

1. Turn on your phone hotspot on the 2.4 GHz band and connect the computer to it. Keep the computer mobile hotspot off at the same time, because one Wi-Fi card hopping between two networks makes the robot drop now and then.
2. With the robot on USB, close the serial monitor and double-click `araclar/wifi_arayuzu.bat`. The Wi-Fi window opens with the network the computer is connected to already selected.
3. Enter the password and press `Robotu bağla` (connect the robot). If the robot already knows this network, no password is needed.
4. It is ready when the robot smiles and shows `Bağlandı!` (connected). If it does not connect, the window says why and what to do.
5. To check everything at once, type `/durum` in the serial monitor. It should print `WiFi=OK`, `Kopru=OK` and `openai=var`.

There is no settings file to edit for Wi-Fi and no example settings file to copy. The Wi-Fi password is stored only on the board and is never printed back, and the Wi-Fi window is only reachable from this computer.

## 4. Connect the phone (optional)

Install the Android app from the project releases, open `http://127.0.0.1:5000/uygulama/eslestir` in the computer browser, and scan the pairing QR code from the app. The phone, robot and computer must be on the same local network. The app screens are in Turkish, and `Örnek modu dene` (try the example mode) lets you explore every screen with sample data and no robot.

## Turkish texts you will see

- `Bağlandı!`: connected
- `Robotu bağla`: connect the robot
- `KOPRU HAZIR`: bridge ready
- `Örnek modu dene`: try the example mode
- `Konuşmak için Buton 1`: button 1 to talk

## Troubleshooting

- Robot does not join Wi-Fi: open the Wi-Fi window again, it says why. Most often the hotspot band is not 2.4 GHz.
- Robot keeps dropping: are the phone hotspot and the computer mobile hotspot both on? Turn one off.
- It always says ready-made sentences: is the bridge window open? In the `/durum` serial output, `Kopru=OK` and `openai=var` should appear.
- Bridge is open but the robot cannot connect, or gets a 403: the address changes when the phone restarts. Press `Robotu bağla` in the Wi-Fi window again.
- It looks like it is talking but there is no sound: is the amplifier separate USB cable plugged in? Try `/ses 85` in the serial monitor.
- Phone cannot find the bridge: are you on the same network, and is TCP 5000 open in the firewall?

## Talking and privacy

There is no wake word. Hold Button 1 and speak, then release it. Button 2 shows the mood.

Audio is not stored. Only text logs are kept, in `kayitlar/`.

