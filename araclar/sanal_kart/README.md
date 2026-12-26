# The virtual board

An ESP32 sketch, unmodified, running as a program on your computer or in a browser tab. A thin layer replaces the hardware; everything above it is the real code. Tests press the buttons, shake the robot, talk into its microphone and cut its network, then check what it does.

We built it because the whole team shares one robot. It also lets anyone without the hardware contribute, and it runs in [CI](../../.github/workflows/test.yml) on every pull request.

**[Try the robot in your browser](https://nyancatgo.github.io/Pitircik/)** · nothing to install

## Run it

You need Python 3.11+, a C++ compiler (g++, clang++ or `pip install ziglang`), `arduino-cli`, and the libraries listed in the [README](../../README.md#try-it-without-hardware).

```bash
python araclar/sanal_kart.py              # boots the robot, prints its log and its eyes as text
python araclar/test_sanal_kart.py         # all scenarios, about 90 seconds
python araclar/test_sanal_kart.py demo    # one scenario
python araclar/demo.py                    # robot + real bridge + fake OpenAI; the phone app can connect to it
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
| `pin(no, value)`, `cikis(no)` | Set any input pin, read what the sketch wrote to an output pin |
| `salla(ms, hz, g)`, `don(x, y, z)` | Shake the board, turn it |
| `konus(pcm)` | Speak into the microphone (16 kHz, 16-bit) |
| `seri("/durum")` | Type a line into the serial port |
| `durum()`, `d`, `ekran()`, `ses()` | State, internal values, screen, sound played so far |
| `gunluk()`, `yazdi(text)`, `bekle(condition)` | Serial log with times, search it, wait for something |
| `komut("ag 0")` | Drop the Wi-Fi. `kara 1` loses packets, `gecikme 500` adds 500 ms, `saat_kaydir` moves the clock |

`SanalKart(..., hiz=3)` runs three times faster than real time. `kopru_port` connects it to a bridge; [`demo_koprusu.py`](demo_koprusu.py) starts the real bridge code with a fake OpenAI.

## Your own sketch

```bash
python araclar/sanal_kart.py path/to/my_sketch/my_sketch.ino      # runs it for 3 seconds, prints serial output and OLED
```

Libraries are found from your `#include` lines, the way the Arduino IDE does it, and functions may be used before they are defined. [`ornek/ornek.ino`](ornek/ornek.ino) is a small example with a button interrupt, a queue, two tasks, an OLED and saved settings. Its test is a dozen lines:

```python
exe = vb.derle("araclar/sanal_kart/ornek/ornek.ino")
with vb.SanalKart(exe) as board:
    board.bekle(lambda: board.yazdi("ready"), 5)
    for _ in range(10):
        board.bas(4)                         # press the button on GPIO 4
        board.uyu(0.1)
    assert "Count 10" in board.ekran()[0]
    assert board.cikis(2) == 1               # the LED is on
```

| Works | Not there |
|:---|:---|
| Tasks, queues, mutexes, binary semaphores, notifications | Software timers, event groups, `esp_timer` |
| `digitalRead/Write`, `analogRead/Write`, `attachInterrupt`, `millis`, `delay` | LEDC, touch pins, sleep modes |
| `Serial`, `String`, `Preferences`, `ps_malloc` | SPIFFS, LittleFS, SD |
| SSD1306 128×64 through Adafruit GFX, an MPU6050 on I²C, I²S in and out | Any other I²C or SPI device |
| `WiFi` as a station, `HTTPClient` over `http://` | HTTPS, web servers, MQTT, Bluetooth |

It is made for testing logic: tasks, state machines, screens and what happens when the network goes away. If your sketch needs something from the right column, the compiler tells you what is missing; [`kart.h`](kart.h) and [`kart.cpp`](kart.cpp) are about 1,300 lines and meant to be read. To test real peripherals bit by bit, use [Wokwi](https://wokwi.com) or QEMU.

To see your own variables in `board.d`, put a `sanal_durum.h` next to the sketch; [`pitircik_durum.h`](pitircik_durum.h) shows how.

## What is real and what is not

| Real code | Simulated |
|:---|:---|
| Your `.ino` and its headers, line for line | Pins, millis, NVS, FreeRTOS tasks, queues and mutexes |
| Fuzzy engine (eFLL), eyes (RoboEyes), drawing (Adafruit GFX), JSON (ArduinoJson) | SSD1306 and MPU6050 on I²C, I²S microphone and speaker |
| HTTP to the bridge, over real sockets | Wi-Fi joining, signal strength, lost packets |

**It cannot tell you** how the speaker sounds, how radio behaves in a crowded room, how much stack a task really uses, or exact timing on the chip. Signed bridge messages are switched off because the crypto chip is not simulated. Try those on a robot, and say in your pull request if you could not.

## In the browser

```bash
python araclar/web_robot.py --ac          # needs Emscripten; builds web/cikti and opens it
node araclar/test_web_robot.mjs           # the same firmware, tested in virtual time
node araclar/zorla_web_robot.mjs          # random use for hours of robot life; prints the seed if something breaks
```

Browsers have no threads to give to FreeRTOS, so [`tarayici.h`](tarayici.h) runs every task as a fiber on one thread and keeps its own clock. That has a pleasant side effect: a run is repeatable to the pixel, and six hours of robot life pass in seconds. `zorla_web_robot.mjs` uses this to press, shake and unplug the robot at random against a bridge that is sometimes slow or wrong. It found a real bug on its first day: on a slow network the talk button stopped working until an abandoned answer had finished downloading. The page in [`web/`](../../web) only draws the screen, plays the sound and moves the pins. It is published by [`pages.yml`](../../.github/workflows/pages.yml) and never does any mood math itself.
