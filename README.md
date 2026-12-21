<p align="center"><img src="docs/icon.png" width="128" alt=""></p>

<h1 align="center">Oh!Key</h1>

<p align="center">Fixes text typed with the wrong keyboard layout - automatically.<br>
แก้คำที่พิมพ์ผิดแป้นภาษาให้อัตโนมัติ</p>

<p align="center"><b><a href="../../releases/latest">Download for Windows · macOS</a></b> &nbsp;·&nbsp; free, no ads, what you type stays on your computer</p>

---

You type `l;ylfu` and meant `สวัสดี`? Oh!Key notices and fixes it as you type, then switches the
keyboard to the right language.

## Download

Open **[Releases](../../releases/latest)** and pick your computer:

| Your computer | Download | |
|---|---|---|
| **Windows** 10 / 11 (64- or 32-bit) | `OhKey-Setup-vX.Y.exe` | Recommended - picks the right version by itself |
| **macOS** (beta) | `OhKey-vX.Y-mac.dmg` | Open it, drag **Oh!Key** to Applications |
| Windows, no install | `OhKey-Changer_vX.Y-exe-x64.zip` (`-x86` for 32-bit) | Portable: unzip and run OhKey.exe |
| Any computer with Python | `OhKey-Changer_vX.Y.zip` | For developers: `pythonw OhKey.pyw` |

Not sure if your Windows is 64-bit? Just take `OhKey-Setup` - it works it out for you.

**Windows:** if it shows *"Windows protected your PC"*, click **More info → Run anyway** (Oh!Key is not
code-signed yet). Oh!Key starts next to the clock. Updates: right-click the icon → **Update**.
Uninstall from **Settings → Apps**, like any program.

**macOS:** the first time, right-click Oh!Key → **Open** (not signed yet), then allow it in
**System Settings → Privacy & Security → Accessibility** and **Input Monitoring** so it can read keys.
Linux is not supported yet.

## What it does

- **Fixes wrong-layout typing** between Thai (Kedmanee) and English (US) - whole words, mixed
  Thai + English (`ไปเปิดexcel`), and Thai that went on with the wrong layout mid-word.
- **Learns**: undo a fix with `Shift+Backspace` and keep typing, and that word is never changed again.
- **Keys**: turn a broken key off, or make one key work as another key or a combination
  (`F1 → Ctrl + C`).
- **Caps Lock**: optionally turn it off (Alt+CapsLock for real capitals).
- **Popups**: a small note for each fix - Windows notification, Oh!Key's own box, or next to the cursor.
- **Your words**: lists of words never to change, always to fix, and your own real words per language.
- **Macropad keys** (optional, off until you turn it on in Settings → Tools): choose what each key and knob of
  a small USB macropad does. Oh!Key sets it up again every time you plug it in. Windows only.
- **Interface languages**: English, ไทย, 中文, 日本語, Tiếng Việt.

## Privacy

Oh!Key reads the keys you press so it can fix them - so it is built to keep them to itself:
no ads, no account, no telemetry. What you type stays on your computer, unless you choose
**Report a wrong fix**: that opens a GitHub page filled in with your recent wrong fixes, which you can edit
before you submit it. By itself, Oh!Key only checks this page for a new version (Settings → Updates).
Logging is off by default and stays on your computer. Details: [Privacy](CODE_SIGNING_POLICY.md#privacy).

## Build from source

Windows, Python 3.12:

```
pip install pyinstaller pystray pillow
python build.py
```

Gives `dist/OhKey.exe`, the update zips, and `dist/OhKey-Setup-vX.Y.exe` if
[Inno Setup 6](https://jrsoftware.org/isinfo.php) is installed. Or double-click `build_exe.bat`.
Run without building: `pythonw OhKey.pyw`.

**Before changing how words are fixed:** read [PRINCIPLES.md](PRINCIPLES.md) and run
`python tests/eval.py` - it must print `PASS` (works on any OS).

**Release:** set `VERSION` in `ohkey_core.py`, add a line to `README.txt`, then
`git tag vX.Y && git push origin vX.Y` - GitHub Actions builds everything and publishes the release.

## Help translate

Interface texts are in `lang/<code>.json` (`"English": "your language"`). Copy one, translate the
right-hand side, add the code to `LANGUAGES` in `ohkey_lang.py`, and open a pull request.
A missing line falls back to English.

## Code signing policy

Free code signing provided by [SignPath.io](https://about.signpath.io/), certificate by
[SignPath Foundation](https://signpath.org/). (Application in progress - downloads are not signed yet.)

See the [Code signing policy](CODE_SIGNING_POLICY.md) - which files are signed, who approves them, and what
Oh!Key sends over the network.

## ภาษาไทย

Oh!Key แก้คำที่พิมพ์ผิดแป้น ไทย ↔ อังกฤษ ให้เองตอนพิมพ์ แล้วสลับแป้นให้ถูกภาษา
ดาวน์โหลด `OhKey-Setup` จากหน้า [Releases](../../releases/latest) แล้วติดตั้ง (ถ้า Windows เตือน ให้กด
More info → Run anyway) ไม่ต้องมี Python อัปเดตได้จากเมนูคลิกขวาไอคอน > Update
ใช้ฟรี ไม่มีโฆษณา ไม่ส่งข้อมูลการพิมพ์ออกจากเครื่อง ยกเว้นเมื่อคุณเลือกแจ้งคำที่แก้ผิด (Report a wrong fix) เอง

## Credits & license

Oh!Key is MIT licensed ([LICENSE](LICENSE)). Word lists: Thai from
[PyThaiNLP](https://github.com/PyThaiNLP/pythainlp) (CC0), English from
[wordfreq](https://github.com/rspeer/wordfreq) (CC BY-SA 4.0) - see `dict/SOURCES.txt`.

<!--
## Support / สนับสนุน

Oh!Key is free, with no ads and nothing sent from your computer.
If you like it, see [DONATE.md](DONATE.md). ใช้ฟรีตลอด ถ้าชอบ สนับสนุนได้ที่ [DONATE.md](DONATE.md)
-->
