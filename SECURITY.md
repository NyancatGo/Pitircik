# Security policy

## Supported versions

Only the latest state of `main` and the newest release get fixes.

## Reporting a vulnerability

Please do not open a public issue. Use [Report a vulnerability](https://github.com/NyancatGo/Pitircik/security/advisories/new); only the maintainers can read it. Tell us what you can do with the problem, the steps to repeat it and the version. This is a small student project: expect a first answer within two weeks.

## What we protect

| Asset | How |
|:---|:---|
| OpenAI key | Stays in an environment variable on your computer. The robot and the phone never receive it. |
| Bridge | Accepts requests only from known local networks. Phones also need a pairing key. |
| Wi-Fi password | Stored on the board, never printed back. |
| Conversations | Text logs stay in `kayitlar/` on your computer, which git ignores. Audio is not stored. |

Known limits: traffic between robot, bridge and phone is plain HTTP on the local network, so use a network you trust. The Android package is signed with the public debug key of the Expo template; install it only from this repository's releases.

---

**Türkçe.** Güvenlik açığını herkese açık issue olarak yazma. [Bu özel formu](https://github.com/NyancatGo/Pitircik/security/advisories/new) kullan: ne yapılabildiğini, nasıl tekrarlandığını ve sürümü yaz. İki hafta içinde ilk cevabı vermeye çalışırız.
