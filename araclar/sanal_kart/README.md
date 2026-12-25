# The virtual board

Pıtırcık's firmware, unmodified, running as a program on your computer. A thin layer replaces the hardware; everything above it is the real code. The tests press the buttons, shake the robot, talk into its microphone and cut its network, then check what it does.

We built it because the whole team shares one robot. It also lets anyone without the hardware contribute, and it runs in [CI](../../.github/workflows/test.yml) on every pull request.

## Run it

You need Python 3.11+, a C++ compiler (g++, clang++ or `pip install ziglang`), `arduino-cli`, and the libraries listed in the [README](../../README.md#try-it-without-hardware).

```bash
python araclar/sanal_kart.py              # boots the robot, prints its log and its eyes as text
python araclar/test_sanal_kart.py         # all scenarios, about 90 seconds
python araclar/test_sanal_kart.py demo    # one scenario
```

## Drive it from Python

```python
import sys
sys.path.insert(0, "araclar")
import sanal_kart as vb

with vb.SanalKart(vb.derle()) as robot:      # compile the sketch, start it
    robot.hazir()                            # wait until the opening animation is over
    for _ in range(4):
        robot.dokun()                        # tap the touch sensor
        robot.uyu(0.5)                       # let 0.5 s pass
    robot.uyu(1.5)
    robot.bas(vb.DUGME_2)                    # press Button 2: the mood screen
    robot.uyu(0.6)
    print(robot.durum(), robot.d["m"])       # IDLE 83.67  (state and happiness)
    print(robot.ekran()[0])                  # text on the OLED, with the active fuzzy rules
    robot.ekran_png("mood.png")              # or the pixels
```

| Call | What it does |
|:---|:---|
| `dokun()`, `bas(pin)`, `dugme1(True)` | Touch, press a button, hold Button 1 |
| `salla(ms, hz, g)`, `don(x, y, z)` | Shake the board, turn it |
| `konus(pcm)` | Speak into the microphone (16 kHz, 16-bit) |
| `seri("/durum")` | Type a serial command |
| `durum()`, `d`, `ekran()`, `ses()` | State, internal values, screen, sound played so far |
| `gunluk()`, `yazdi(text)`, `bekle(condition)` | Serial log with times, search it, wait for something |
| `komut("ag 0")` | Drop the Wi-Fi. `kara 1` loses packets, `gecikme 500` adds 500 ms, `saat_kaydir` moves the clock |

`SanalKart(..., hiz=3)` runs three times faster than real time. `kopru_port` connects it to a bridge; [`demo_koprusu.py`](demo_koprusu.py) starts the real bridge code with a fake OpenAI.

## What is real and what is not

| Real code | Simulated |
|:---|:---|
| `pitircik_ana.ino` and its headers, line for line | Pins, millis, NVS, FreeRTOS tasks, queues and mutexes (as threads) |
| Fuzzy engine (eFLL), eyes (RoboEyes), drawing (Adafruit GFX), JSON (ArduinoJson) | SSD1306 and MPU6050 on I²C, I²S microphone and speaker |
| HTTP to the bridge, over real sockets | Wi-Fi joining, signal strength, lost packets |

**It cannot tell you** how the speaker sounds, how radio behaves in a crowded room, how much stack a task really uses, or exact timing on the chip. Signed bridge messages are switched off because the crypto chip is not simulated. Try those on a robot, and say in your pull request if you could not.

## Using it for another sketch

[`kart.h`](kart.h) and [`kart.cpp`](kart.cpp), about 1,200 lines, cover the parts of the ESP32 Arduino core that this sketch uses, not all of it. To try your own sketch, point `INO` in [`sanal_kart.py`](../sanal_kart.py) at it, replace the state printed by [`yazilim.cpp`](yazilim.cpp), and add the functions the compiler reports as missing. If you do, we would like to hear how it went.
