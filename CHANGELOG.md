# Changelog · Değişiklik günlüğü

Newest first. The robot and the app have separate version numbers; a project release (`vX.Y.Z`) carries the robot's number. Dates are from the git history.

## 2.5.2 · app 1.5.1 · unreleased

**Robot** (virtual board only, not yet tried on the real robot)

- The mood screen shows every active rule. With seven or more rules the line was cut and `R12` read as `R`.
- A sleeping robot wakes up and plays a melody sent from the phone instead of refusing it.
- The yawn and the heart eyes are visible while their sound plays.
- `/soyle` shows its own text when no sound can be fetched, not an old reminder.
- Long Turkish text is no longer cut in the middle of a letter, which made the bridge reject it.
- A bridge that fails the signature check gets no text from the robot.
- After a finished to-do item the robot celebrates first and listens afterwards. The heart eyes never appeared when the answer ended with a question.
- On a slow network the robot kept downloading the sound of an answer it had already given up on, and Button 1 did nothing until that finished. It now stops at once. Found by the random-use test below.

**Bridge**

- Ready for 6 January 2027, when OpenAI retires the current voice model. The replacement opened a new connection for every sentence and took 4.1 s; connections now stay open and a sentence takes 1.1 s (median of 10, 1.5 s with the old model). From that day the bridge starts with the new voice.
- If the model fails after an alarm or timer was set, the robot says it is done instead of "ask me again".
- A second alarm at the same time keeps its new message.
- A to-do list or pairing key that cannot be read for a moment is no longer overwritten.
- Other websites cannot open the pairing page or renew the key.
- `round(10/3,2)` is 3.33, not 3.
- An empty question is refused instead of being asked as "None".
- "How many kilometres is one nautical mile?" works. `deniz mili` is a distance or a speed depending on the other unit. Thanks to [@piyushkumarr16](https://github.com/piyushkumarr16).

**App**

- A wrong QR code or address shows the reason instead of "unexpected error".
- The 24-hour happiness chart fits its card.

**Try it anywhere**

- [The robot in your browser](https://nyancatgo.github.io/Pitircik/): the unmodified firmware compiled to WebAssembly, with its real face, voice and fuzzy rules. Pet it, shake it, turn it over, clap, or leave it alone for a minute.
- The virtual board runs other ESP32 sketches as well. It finds their libraries, writes the missing function declarations and supports interrupts, output pins and binary semaphores. An example sketch and its test are included.
- `python araclar/demo.py` starts the real bridge, a fake OpenAI and a virtual robot with one command. The phone app can pair with it, so no robot and no key are needed.

**Tools and project**

- An English [build guide](belgeler/BUILD.en.md). Thanks to [@zaiduuxd](https://github.com/zaiduuxd).
- A random-use test pets, shakes, talks to and unplugs the real firmware for hours of virtual time, against a bridge that is sometimes slow or wrong. About 200 hours have run so far, part of them with memory and overflow checks.
- Wi-Fi window and one-click shortcuts to move the robot between networks without typing commands. One of them moves the robot to whichever hotspot the laptop is on, such as a friend's phone.
- OpenAI connections stay open between questions; the first sound starts about 0.3 s earlier.
- A busy serial port or a very wide network no longer disconnects a working robot.
- `robot_eslestir.py` no longer restarts the board while pairing.
- MIT license, contributing guide, issue templates, and CI for the bridge, the app and the firmware.

## 2.5.1 · app 1.5.0 · 2026-12-23

- Ask by voice from the phone: hold the microphone in the chat, speak, release.
- Livelier face and scene in the app (1.4.2), game and chat animations.
- The robot no longer mistakes speech for a double clap, and short button presses are not lost (2.5).
- Shaking is detected from changes of direction (2.4.1), and petting never delays Button 1.
- The bridge recognises an empty OpenAI balance and answers at once instead of waiting.
- First version tried end to end on the real robot and phone: [measurements](belgeler/ROBOT_DOGRULAMA.md#23-aralık-2026-gerçek-robot) (Turkish).

## 2.4 · app 1.4.1 · 2026-12-20

- Sensor values reach the phone unrounded, so the app and the robot show the same rules.
- New app design, profile protection when two phones edit at once (1.4.0).

## 2.3 · app 1.3.0 · 2026-12-18

- Experiment and Character screens: compare fuzzy logic with thresholds, teach the robot your name.
- Android package built by GitHub Actions.

## 2.0 to 2.2 · 2026-12-08 to 2026-12-12

- Gesture faces, games, chat mode without a button, opening animation (2.0).
- Phone app: live face, chat, assistant and settings.
- Persistent alarms, timers on the screen, command acknowledgement between phone, bridge and robot.
- Weather, news, Wikipedia, currency, date and unit tools.

## First version · 2026-12-07

- Voice questions through the bridge, eyes, touch, shaking and the fuzzy mood engine.
