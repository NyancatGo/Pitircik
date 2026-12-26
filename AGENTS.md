# Notes for coding agents

Pıtırcık is a Turkish-speaking desk robot in three parts: `firmware/` (ESP32-S3, Arduino C++), `kopru/` (Python bridge to OpenAI), `mobil/` (Expo app, see `mobil/AGENTS.md`). `araclar/` holds tools and the virtual board, `web/` the page that runs the firmware in a browser. Code comments and user-facing text are in Turkish.

## Test what you change

```bash
python kopru/test_kopru.py --offline      # always with --offline: without it the test calls OpenAI and costs money
python kopru/test_yeni_surum.py
python kopru/test_karakter.py && python kopru/test_zeka.py
python araclar/test_sanal_kart.py         # real firmware on the PC, needs a C++ compiler
python araclar/web_robot.py && node araclar/test_web_robot.mjs   # the same in WebAssembly, needs Emscripten
cd mobil && npm run typecheck && npm run lint && npm test
```

## Rules

- Do not change the fuzzy sets or the 12 rules (`initFuzzy` in `firmware/pitircik_ana/pitircik_ana.ino`, `mobil/src/bulanik/motor.ts`) unless the issue asks for it. The two implementations must stay identical.
- `kayitlar/` is real user data. Never read, commit or delete it.
- Do not upload to a board, open a serial port or send requests to a running robot unless the user asks.
- Only `uiTask` changes the robot state. Other tasks send events through queues.
- Write what you tested and what you could not test. The virtual board does not prove audio, radio or timing on real hardware.
- `phrases.h` and `ek_sesler.h` are generated audio (6 MB of numbers). Do not open or edit them.
