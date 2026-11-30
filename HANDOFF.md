# Oh!Key - handoff for a new chat (v3.52, 30 Nov 2026)

Attach this file and `OhKey-repo-v3.52.zip` in the new chat, then say what you want next.

## What Oh!Key is
A free tray app (Python, Windows first, macOS beta) that fixes text typed in the wrong keyboard layout,
Thai Kedmanee <-> US English. It replaces RightLang. It also turns keys off or remaps them (multi-key combos),
has a Settings window with a sidebar, 5 interface languages (en base, th, zh, ja, vi), and updates itself.
It stays free: donations only on GitHub (prepared, switched off), nothing shown in the app.

## Rules for whoever works on it (read PRINCIPLES.md first)
- **Rule 0:** if a change would break any rule in PRINCIPLES.md or raise a quality-gate limit,
  **stop and ask the owner first**: which rule, what it costs, the options. Never change it and fix it afterwards.
- Priorities: 1. never change correct text, 2. common words, 3. rare words, 4. speed.
- **2-letter text typed on the English layout is never changed** (df, dy, dx, cd, sk). Since v3.48.
- File extensions typed on the Thai layout are fixed (ใทก -> .md), list in `dict/file_ext.txt`, unless it is Thai words (ให้). And `.md`/`readme.md` typed on the English layout are never turned into Thai. Since v3.51.
- Undo (Shift+Backspace right after a fix, also after the Space) changes only that word and learns it at once. Since v3.52.
- `dict/en_wins.txt` always wins, on both layouts and while typing (pdmo stays pdmo). Since v3.52.
- Popups next to the cursor show on the display the cursor is on (`monitor_rect`, Windows only). Since v3.52.
- Open question for the owner: `.sh` typed on the English layout still becomes ให้ (very common Thai word). Keep it, or protect .sh?
- Continuous Thai typing never gets switched to English in the middle.
- Every bug report becomes a line in `tests/eval.py` CASES first, then the fix.
  `python tests/eval.py` must print `RESULT: PASS`.
- Word lists live in `dict/`, never in code.
- Owner works in Thai; answer in Thai, short, no unnecessary English.

## Code map
| File | Does |
|---|---|
| `ohkey_core.py` | VERSION, folders, OhKey.ini, word lists, shared state `S` |
| `ohkey_engine.py` | key map, Thai spelling, word frequency (Zipf), `decide(word)` - pure |
| `ohkey_keys.py` | hotkey / key-remap text <-> keys |
| `ohkey_win.py` / `ohkey_mac.py` | keyboard hook, layout switch, sending keys |
| `OhKey.pyw` | glue: hook logic, popups, tray, update, install |
| `ohkey_settings.py`, `ohkey_icon.py`, `ohkey_lang.py`, `lang/*.json` | Settings window, icon (7C design), interface text |
| `dict/` | th/en word lists, th_freq/en_freq (Zipf), en_wins.txt, key_runs.txt, file_ext.txt |
| `tests/sim.py`, `tests/eval.py` | runs the real engine without Windows; quality gate |
| `build.py`, `build_exe.bat`, `build_mac.sh`, `installer/OhKey.iss` | builds |
| `.github/workflows/release.yml` | on tag `v*`: test, build Win x64 + x86 + mac, one Setup, publish Release |

## Release files (what users download)
- `OhKey-Setup-vX.Y.exe` - every Windows PC (installs the 64- or 32-bit exe by itself). The in-app Update uses this.
- `OhKey-vX.Y-mac.dmg` - macOS beta. Never tested on a real Mac. Oh!Key.app cannot update itself yet.
- `OhKey-Changer_vX.Y-exe-x64.zip` / `-x86.zip` - portable builds.
- `OhKey-Changer_vX.Y.zip` - Python files (the Python version updates from this).
- Linux: not supported (no keyboard-hook layer yet). Ask the owner before starting it.

## Where things are
- Owner's PC: `M:\My Drive\MyProjects` holds the zips (up to v3.49; **v3.50 to v3.52 are not there yet**, the PC was offline)
  and `OhKey-repo\` (there, `.github` is named `dot-github`, because the folder bridge can't write `.github`).
  Home test PC "littleboy": `M:\My Drive\0Project\OhKey`.
- Plan: GitHub is the one master copy; each PC clones to a local folder (GitHub Desktop), not to Google Drive.
- The zip attached here is the full repo, with a real `.github` folder.

## Next steps (in order)
1. **Done 30 Nov 2026:** repo https://github.com/Littlei3oy/OhKey-Changer (still **Private**), Actions = Read and write,
   Release v3.52 built green with all 5 files, topics + issue templates added.
   Note: a Claude session cannot push tags (HTTP 403). Make a release in the browser instead:
   Releases > Draft new release > new tag `vX.Y` on `main` > Publish. That runs the workflow and fills in the files.
2. Make the repo **Public** (owner decides) - until then the in-app Update and downloads do not work for others.
3. Discord link -> `DISCORD_URL` in `ohkey_core.py` (Settings > Help shows it).
4. Install OhKey-Setup-v3.52.exe by hand once (the old v3.42 exe can't update itself to the Setup way).
5. Each PC: GitHub Desktop > Clone `Littlei3oy/OhKey-Changer` to a local folder (not Google Drive).
6. Still open:
   - Make "fix while typing" off by default, or stricter? (asked, not answered yet)
   - Tech debt: move update/tray out of OhKey.pyw, go through about 40 `except` blocks.
   - Actions use Node 20 versions (warning only): move to newer checkout/setup-python/artifact actions some day.
   - Native-speaker check of the zh/ja/vi translations.
   - The owner checks Settings > Words > Never change for wrongly learned words.

## Quality gate now (tests/eval.py LIMITS)
EN typed on EN changed 0.0 % · TH on TH changed 0.08 % · TH on EN not fixed 3.06 % (raised on purpose in v3.48,
2-letter rule) · EN on TH not fixed 0.44 % · Thai sentences broken 0 · cases wrong 0.
