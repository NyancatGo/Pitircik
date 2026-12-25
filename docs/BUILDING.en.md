# Building Pitircik (English guide)

Pitircik is a Turkish speaking ESP32-S3 desk robot. This guide explains, in English, how to build and run its three parts. It is a translation of the setup steps in the [README](../README.md) and `belgeler/Kurulum.md`. If this guide and the Turkish docs disagree, the Turkish docs win.

> Note: these steps were translated from the existing documentation. They were not re-tested on hardware for this guide.

## What you need

Hardware:

- An ESP32-S3 board (the reference build uses a Waveshare ESP32-S3 LCD 1.69 inch board).
- The sensors and parts listed in the README hardware table, such as the AHT20 temperature and humidity sensor, a MAX4466 microphone module, and an 8 ohm speaker.
- A Windows PC on the same local network.
- A 2.4 GHz Wi-Fi network. The ESP32-S3 cannot join 5 GHz only networks.

Software:

- Python 3.11 or newer.
- Arduino CLI, for building and uploading the firmware.
- An OpenAI API key, for the voice features.
- Node.js and Expo, only if you want to build the mobile app.

## How the parts fit together

- `firmware/` runs on the ESP32-S3. It reads sensors, shows the face and mood, and talks to the bridge over Wi-Fi.
- `kopru/` ("bridge" in Turkish) is a Python service on your PC. It receives audio from the robot, calls OpenAI for speech to text, chat, and text to speech, and sends the reply back.
- `mobil/` is a React Native (Expo) app for viewing mood, sensors, and chat history.

The robot and the PC must be on the same local network.

## 1. Set up the bridge (kopru)

Install the Python dependencies and set your OpenAI API key as an environment variable. Never commit the key to git.

```powershell
cd kopru
pip install -r requirements.txt
$env:OPENAI_API_KEY = "sk-..."
```

Then start the bridge using the launcher script in the `kopru` folder:

```powershell
.\kopruyu-baslat.bat
```

Leave this window open. The bridge listens on your local network for the robot. If Windows Firewall asks, allow Python on private networks.

## 2. Build and upload the firmware

Connect the board over USB and find its serial port (for example `COM5` in Device Manager). Then compile and upload with Arduino CLI. Use the exact board options (`$fqbn`) from the firmware section of the README, since the display, PSRAM, and USB settings must match the board:

```powershell
cd firmware
arduino-cli compile --fqbn $fqbn .
arduino-cli upload -p COM5 --fqbn $fqbn .
```

Replace `COM5` with your board's port. The `$fqbn` value starts with `esp32:esp32:esp32s3` and includes options such as `FlashSize=16M`, `PSRAM=opi`, and `USBMode=hwcdc`. Copy the full line from the README instead of typing it from memory.

## 3. Connect the robot to Wi-Fi

On first boot, or after a reset, the robot starts its own setup access point. Join that network from your phone or PC, open the setup page, and enter:

- Your home Wi-Fi name and password (2.4 GHz).
- The IP address of the PC running the bridge.

Save, and the robot restarts and joins your network. If it cannot connect, it returns to setup mode.

## 4. Talk to it

With the bridge running and the robot online, use the wake word or the touch button as described in the README, then speak in Turkish. The bridge transcribes your speech, gets a reply, and the robot speaks it back while showing its mood on screen.

## 5. Mobile app (optional)

```bash
cd mobil
npm install
npx expo start
```

Scan the QR code with Expo Go, or press `a` for an Android emulator. The app talks to the bridge, so the bridge must be running and reachable from the phone.

## Troubleshooting

- Robot stays in setup mode: check that the Wi-Fi network is 2.4 GHz, the password is correct, and the signal is strong enough.
- Robot connects but does not answer: confirm the bridge window is still open, `OPENAI_API_KEY` is set in that session, and Windows Firewall allows Python on private networks.
- Wrong bridge address: if your PC gets a new IP address from the router, update the bridge IP in the robot setup page, or reserve a fixed IP for the PC in the router.
- Upload fails: close any serial monitor using the port, check the USB cable supports data, and confirm the port name in Device Manager.
- No sound or very quiet sound: check the speaker wiring and the amplifier gain, and confirm the microphone module is powered from the correct pin.
- App cannot reach the bridge: put the phone on the same Wi-Fi network as the PC and check the bridge address in the app settings.

## Security notes

- Keep your OpenAI API key only in the environment variable. Do not paste it into code, issues, or screenshots.
- The bridge is meant for your trusted home network. Do not expose it directly to the internet.
- Voice recordings and chat history stay on your PC unless you share them. Review them before attaching logs to a bug report.

## Repository map

- `firmware/` ESP32-S3 firmware (Arduino).
- `kopru/` Python voice bridge.
- `mobil/` React Native app.
- `belgeler/` Turkish documentation, including `Kurulum.md` (setup).
- `araclar/` helper tools.
- `ciktilar/` generated outputs.
