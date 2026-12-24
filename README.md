<p align="center"><img src="docs/icon.png" width="96" alt=""></p>

<h1 align="center">Oh!Key</h1>

<p align="center"><b>Typed a whole line before you saw the keyboard was in the wrong language? Oh!Key fixes it.</b><br>
English with Thai, Russian, Ukrainian, Arabic, Hebrew or Korean. For Windows. Free, no ads, no account.</p>

<p align="center">
<a href="../../releases/latest"><img src="https://img.shields.io/github/v/release/Littlei3oy/OhKey-Changer?label=download&color=0F9488" alt="Download the latest version"></a>
<a href="LICENSE"><img src="https://img.shields.io/github/license/Littlei3oy/OhKey-Changer?color=7C3AED" alt="MIT license"></a>
<img src="https://img.shields.io/badge/Windows-10%20%7C%2011-0369A1" alt="Windows 10 and 11">
</p>

<p align="center"><a href="README.th.md">อ่านภาษาไทย</a> · <a href="../../releases/latest">Download</a> · <a href="https://ohkey-tools.pages.dev">Free web tools</a> · <a href="../../issues">Ask or report a problem</a></p>

<p align="center"><img src="docs/media/six-languages.gif" width="632" alt="Notepad on Windows: hello, then a greeting typed on the wrong keyboard, fixed in six languages"></p>

<p align="center"><sub>Real recordings in Notepad on Windows, with the long waits cut. Nobody touched the language key.</sub></p>

## Install

1. Download **`OhKey-Setup-vX.Y.exe`** from **[Releases](../../releases/latest)** and open it.
2. Windows may say *"Windows protected your PC"*, because Oh!Key is not code-signed yet. Click **More info → Run anyway**.
3. Done. Oh!Key sits next to the clock. It starts with Thai; pick your own language in **Settings → Typing languages**.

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
You choose one language next to English in **Settings → Typing languages**. Each one is fixed by itself:

| Language | You typed | You get | When |
|---|---|---|---|
| Thai | `l;ylfu` | สวัสดี | While you type |
| Russian, Ukrainian, Arabic, Hebrew (new) | `ghbdtn` | привет | When you press Space or Enter |
| Korean (new) | `dkssud` | 안녕 | When you press Space or Enter |

<p align="center"><img src="docs/media/v422-languages-en.png" width="560" alt="Settings, Typing languages: one of six languages next to English"></p>

- **English too**: it also works the other way, `้ำสสน` → `hello`.
- **The keyboard switches with it**, so the next word comes out right.
- **Mixed Thai and English**: in `ไปเปิดexcel` only the part that is wrong is changed.
- **Learns from you**: when Oh!Key fixed a word by itself and it was wrong, press `Shift+Backspace` or click the popup.
  That word is never changed again.
- **Knows when to stay quiet**: standard password boxes in Windows programs, full-screen games and remote desktops are left alone.
  A browser, and some newer programs, do not say which box is a password, so press `Ctrl+Alt+Z` to stop fixing first.

### A pocket knife for your computer
The main blade is the typing fix: you use it every day without thinking about it. The others stay folded until you need one.
None of them is a new invention, but finding a good one that is free and safe, one by one, takes time.

Every tool is off until you turn it on.

#### Keep awake
The computer does not go to sleep in the middle of a long download or copy. Until you turn it off, every day at set times, on one date only, or every week. It can keep the screen on too.

<p align="center"><img src="docs/media/v421-awake-en.png" width="560" alt="Keep awake"></p>

#### Device batteries
Your mouse, keyboard and headphones in one list, so none of them dies without a warning. You choose at how many percent it warns you, for each one if you like.

<p align="center"><img src="docs/media/v421-battery-en.png" width="560" alt="Device batteries"></p>

#### Network priority
With the cable and Wi-Fi both connected, it shows which one Windows uses and lets you choose. It can put everything back as it was before. The only tool that asks for administrator permission, and only when you change the order.

<p align="center"><img src="docs/media/v421-network-en.png" width="560" alt="Network priority"></p>

#### Mouse buttons
Copy and paste with the side buttons, or press several keys with one click. In every program, or only in the ones you pick.

<p align="center"><img src="docs/media/v421-mouse-en.png" width="560" alt="Mouse buttons"></p>

<sub>Real pictures of v4.21. The devices in them are examples.</sub>

Also: turn off a broken key or make it work as another one, stop Caps Lock, set up a CH57x macropad, and open
the [web tools](https://ohkey-tools.pages.dev) (QR codes, equal MP3 volume).
The program itself speaks English and ไทย, and partly 中文, 日本語 and Tiếng Việt.

## How it decides

1. You press a key. Oh!Key looks at the word so far, on your computer only.
2. It asks two questions: *is this a possible word as it is?* and *is it a word on the other keyboard?*
3. It uses word lists and how common each word is, and for Thai the spelling rules too. Not sure means **no change**.

A test types every word of our lists, about 50,000 in each language and 39,000 in English. First number: words of that language,
second: English words. "Fixed" is weighted by how often people use a word:

| Next to English | Wrong keyboard: fixed | Typed right: left alone |
|---|---|---|
| Thai | 96.1%, 99.5% | 99.95%, 100.00% |
| Russian | 96.5%, 98.1% | 99.97%, 99.95% |
| Ukrainian | 96.2%, 97.5% | 99.97%, 99.95% |
| Arabic | 91.6%, 96.8% | 99.94%, 99.95% |
| Hebrew | 92.5%, 92.9% | 99.96%, 99.83% |
| Korean | 98.6%, 94.7% | 100.00%, 99.88% |

The full results, also where Oh!Key is weak: **[docs/BENCHMARK.md](docs/BENCHMARK.md)**.

These are single words from a list, not whole texts written by people. Another test types whole lines in Notepad and Chrome
on a real Windows, in [all six languages](tests/real_typing.py).

The rules are written down in [PRINCIPLES.md](PRINCIPLES.md).

## What it cannot do

- Other languages as well as Thai: they are new, and only our tests have typed them, not yet people who speak them. Tell us how it goes in
  [Issues](../../issues).
- Chinese, Japanese and Vietnamese: you choose the characters or add the marks yourself as you type, so there is no single right
  answer for Oh!Key to put in.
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
| `src/ohkey_pairs.py` | the languages other than Thai |
| `src/ohkey_win.py` | keyboard, mouse and input methods on Windows |
| `src/ohkey_settings.py` | the Settings window and the pages of the tools |
| `dict/`, `lang/` | word lists, and the texts in five languages |
| `tools/` | the Macropad page (the other [web tools](https://ohkey-tools.pages.dev) are a separate project) |
| `tests/` | the tests; most run on real Windows for every release, the typing in six languages and the word lists are started by hand |

Build: `pip install pyinstaller pystray pillow`, then `python build.py`.
Read [PRINCIPLES.md](PRINCIPLES.md) before changing how words are fixed.
**Want to help?** Reporting a wrong word is enough: [how to help](.github/CONTRIBUTING.md).

## Who makes it

One person, [Littlei3oy](https://github.com/Littlei3oy), who decides what goes in, tries it on his own computers and publishes every version.
Most of the code is written with an AI, Claude, which is why that name stands on most commits. That is also why there are so many tests,
and why the notes of each version say what changed and why.

## Credits and license

Oh!Key is [MIT licensed](LICENSE). Thai words: [PyThaiNLP](https://github.com/PyThaiNLP/pythainlp) (CC0).
English words: [wordfreq](https://github.com/rspeer/wordfreq) (CC BY-SA 4.0). See [dict/SOURCES.txt](dict/SOURCES.txt).
What changed in each version, and why: [Releases](../../releases) and [README.txt](README.txt).
[Code signing policy](CODE_SIGNING_POLICY.md)
