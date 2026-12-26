# Third-party licenses

The code in this repository is released under the [MIT License](LICENSE). It builds on libraries that keep their own licenses. None of the libraries below are copied into this repository; the build tools download them.

## Firmware

| Library | License |
|:---|:---|
| [FluxGarage RoboEyes](https://github.com/FluxGarage/RoboEyes) 1.1.1 | **GPL-3.0** |
| [eFLL](https://github.com/alvesoaj/eFLL) 1.5.1 | MIT |
| [ArduinoJson](https://arduinojson.org) 7.4.3 | MIT |
| Adafruit GFX 2.0.0, Adafruit SSD1306 2.5.18 | BSD |
| Adafruit BusIO 1.17.4 | MIT |
| [Arduino core for ESP32](https://github.com/espressif/arduino-esp32) 4.0.0 | LGPL-2.1 |

**What the GPL library means for you.** RoboEyes is linked into the robot firmware. You can use, change and share the source files here under MIT. If you share a *compiled* firmware image, that image as a whole has to follow GPL-3.0, so you must also offer its source code. This project does not publish images for the board. The [browser robot](https://nyancatgo.github.io/Pitircik/) is the same firmware compiled to WebAssembly, so that file (`kart.wasm`) is distributed under GPL-3.0; the page links to the exact commit it was built from. The bridge, the phone app and the tools do not use RoboEyes.

## Bridge and tools

Flask (BSD), openai (Apache-2.0), NumPy (BSD), SciPy (BSD), qrcode (BSD), edge-tts (LGPL-3.0). They are installed from PyPI through [`kopru/requirements.txt`](kopru/requirements.txt).

## Phone app

`mobil/` started from the Expo template, whose MIT notice is kept in [`mobil/LICENSE`](mobil/LICENSE). Its dependencies are listed in [`mobil/package.json`](mobil/package.json).

## Voice clips

The spoken clips in `firmware/pitircik_ana/phrases.h` and `ek_sesler.h` were generated with OpenAI text to speech. They are not recordings of a person.
