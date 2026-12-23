<p align="center"><img src="docs/icon.png" width="96" alt=""></p>

<h1 align="center">Oh!Key</h1>

<p align="center"><b>Typed a whole line before you saw the keyboard was in the wrong language? Oh!Key fixes it.</b><br>
English with Thai, Russian, Ukrainian, Arabic, Hebrew, Korean, Japanese or Chinese. For Windows. Free, no ads, no account.</p>

<p align="center">
<a href="../../releases/latest"><img src="https://img.shields.io/github/v/release/Littlei3oy/OhKey-Changer?label=download&color=0F9488" alt="Download the latest version"></a>
<a href="LICENSE"><img src="https://img.shields.io/github/license/Littlei3oy/OhKey-Changer?color=7C3AED" alt="MIT license"></a>
<img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0369A1" alt="Windows 10 and 11">
</p>

<p align="center"><a href="README.th.md">อ่านภาษาไทย</a> · <a href="../../releases/latest">Download</a> · <a href="https://ohkey-tools.pages.dev">Free web tools</a> · <a href="../../issues">Ask or report a problem</a></p>

<p align="center"><img src="docs/media/demo.gif" width="632" alt="Notepad on Windows: hello, then a greeting typed on the wrong keyboard, fixed in eight languages"></p>

<p align="center"><sub>Real recordings in Notepad on Windows, with the long waits cut. Nobody touched the language key.</sub></p>

## Install

1. Download **`OhKey-Setup-vX.Y.exe`** from **[Releases](../../releases/latest)** and open it.
2. Windows may say *"Windows protected your PC"*, because Oh!Key is not code-signed yet. Click **More info → Run anyway**.
3. Done. Oh!Key sits next to the clock. Try typing `l;ylfu`.

It needs no administrator rights to install. New versions: right-click the icon → **Check for updates**.
Remove it in **Settings → Apps**, like any program.

<details>
<summary>macOS (beta), portable and Python versions</summary>

| Your computer | Download |
|---|---|
| macOS (beta) | `OhKey-vX.Y-mac.dmg`, when it is there. The first time: right-click Oh!Key → **Open**, then allow it in **System Settings → Privacy & Security → Accessibility** and **Input Monitoring** |
| Windows, no install | `OhKey-Changer_vX.Y-exe-x64.zip` (`-x86` for 32-bit): unzip and run `OhKey.exe` |
| Any computer with Python | `OhKey-Changer_vX.Y.zip`, then `pythonw OhKey.pyw` |

Linux is not supported.
</details>

## What it does

### Fixes the wrong keyboard language
You choose one language next to English in **Settings → Typing languages**. How the fix happens depends on the language:

| Language | You typed | You get | When |
|---|---|---|---|
| Thai | `l;ylfu` | สวัสดี | By itself, while you type |
| Russian, Ukrainian, Arabic, Hebrew (new) | `ghbdtn` | привет | By itself, when you press Space or Enter |
| Korean, Japanese, Chinese in Pinyin (new) | `nihao` | 你好 | When you press `Shift+Backspace` right after the word |

- **English too**: with Thai, Russian, Ukrainian, Arabic and Hebrew it also works the other way, `้ำสสน` → `hello`.
- **The keyboard switches with it**, so the next word comes out right.
- **Mixed Thai and English**: in `ไปเปิดexcel` only the part that is wrong is changed.
- **Learns from you**: when Oh!Key fixed a word by itself and it was wrong, press `Shift+Backspace` or click the popup.
  That word is never changed again.
- **Knows when to stay quiet**: password boxes in Windows programs, full-screen games and remote desktops are left alone.
  A browser does not say which box is a password, so press `Ctrl+Alt+Z` to stop fixing first.

### A pocket knife for your computer
The main blade is the typing fix: you use it every day without thinking about it. The others stay folded until you need one.
None of them is a new invention, but finding a good one that is free and safe, one by one, takes time.

| | |
|---|---|
| <img src="docs/media/awake-en.png" alt="Keep awake"><br>**Keep awake**: until you turn it off, daily at set times, only on one date, or every week | <img src="docs/media/battery-en.png" alt="Device batteries"><br>**Device batteries**: mice, keyboards and headphones in one place, with a warning before they run out |
| <img src="docs/media/network-en.png" alt="Network priority"><br>**Network priority**: see and choose whether cable or Wi-Fi is used first | <img src="docs/media/mouse-en.png" alt="Mouse buttons"><br>**Mouse buttons**: side buttons that copy, paste or press several keys in a row, in every program or only in some |

<sub>Real screenshots; the devices in them are examples.</sub>

Also: turn off a broken key or make it work as another one, stop Caps Lock, set up a CH57x macropad, and open
the [web tools](https://ohkey-tools.pages.dev) (QR codes, equal MP3 volume).
The program itself speaks English, ไทย, 中文, 日本語 and Tiếng Việt.

## How it decides

1. You press a key. Oh!Key looks at the word so far, on your computer only.
2. It asks two questions: *is this a possible word as it is?* and *is it a word on the other keyboard?*
3. It uses Thai spelling rules, word lists and how common each word is. Not sure means **no change**.
4. Before every version, [a test](tests/eval.py) types the 4,000 most common words of each language. Weighted by how often people
   use them, words typed right were changed **0% (English)** and **0.08% (Thai)** of the time; words typed on the wrong
   keyboard were fixed **99.6% (English)** and **96.9% (Thai)** of the time.

The rules are written down in [PRINCIPLES.md](PRINCIPLES.md).

## What it cannot do

- Other languages as well as Thai: they are new and being tried out.
- Korean, Japanese and Chinese by itself: many words, such as `women`, are good English and good Pinyin. Only from English
  to that language, and the keyboard of the language must be in Windows.
- Two-letter words that are real in both languages (`me` / `ทำ`): it leaves them. `Shift+Backspace` changes the last word.
- See password boxes inside a browser (see above).

## Privacy and safety

- **What you type stays on your computer.** No account, no ads, no usage data.
- The log is off by default and never leaves the computer.
- The internet is used to look for a new version. A download is installed only if its SHA-256 is the one GitHub gives.
- The whole program is here to read, and every release is built by [GitHub Actions](../../actions) from this code.

Details: [what Oh!Key sends](CODE_SIGNING_POLICY.md#privacy) · [report a security problem privately](.github/SECURITY.md)

## For developers

```
git clone https://github.com/Littlei3oy/OhKey-Changer
cd OhKey-Changer
python tests/eval.py        # must print PASS; works on any computer
pythonw OhKey.pyw           # run it (Windows, Python 3.12)
```

| Folder | What is in it |
|---|---|
| `src/ohkey_engine.py` | the decision: is this word typed in the wrong language? |
| `src/ohkey_win.py` | keyboard and mouse on Windows |
| `src/ohkey_settings.py` | the Settings window and the pages of the tools |
| `dict/`, `lang/` | word lists, and the texts in five languages |
| `tools/` | the Macropad page (the other [web tools](https://ohkey-tools.pages.dev) are a separate project) |
| `tests/` | run on real Windows before every release |

Build: `pip install pyinstaller pystray pillow`, then `python build.py`.
Read [PRINCIPLES.md](PRINCIPLES.md) before changing how words are fixed.
**Translate:** copy a file in `lang/`, translate the right-hand side, and open a pull request.

## Credits and license

Oh!Key is [MIT licensed](LICENSE). Thai words: [PyThaiNLP](https://github.com/PyThaiNLP/pythainlp) (CC0).
English words: [wordfreq](https://github.com/rspeer/wordfreq) (CC BY-SA 4.0). See [dict/SOURCES.txt](dict/SOURCES.txt).
What changed in each version, and why: [Releases](../../releases) and [README.txt](README.txt).
[Code signing policy](CODE_SIGNING_POLICY.md)

<!--
## Support / สนับสนุน

Oh!Key is free, with no ads and nothing sent from your computer.
If you like it, see [DONATE.md](docs/DONATE.md). ใช้ฟรีตลอด ถ้าชอบ สนับสนุนได้ที่ [DONATE.md](docs/DONATE.md)
-->
