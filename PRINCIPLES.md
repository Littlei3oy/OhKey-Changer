# Oh!Key - principles

The rules every change must stay inside. If a change needs to break one of these, change this file
first, on purpose, in its own commit - never as a side effect.


## 0. Before any change (read first)
If a change would break any rule in this file, or would raise any limit in the quality gate, **stop and ask
the owner first**: say which rule, what it costs, and the options. Never change the rule or the limit on your
own and fix it afterwards - that is how the same bugs keep coming back.

## 1. What Oh!Key is

- It fixes text typed with the **wrong keyboard layout**, between the two layouts of the chosen pair
  (Thai Kedmanee <-> English US; since v4.1 also Russian, Ukrainian, Arabic and Hebrew, being tried out). It is not a spell checker and not an autocorrect for typos.
- It also manages small keyboard chores: Caps Lock, turning keys off / remapping them.
- **A pocket knife** (owner's idea, 23 Dec 2026). The main blade is the typing fix: used every day without a thought, and it
  comes first in every choice. The other tools are the small blades: nothing new, but hard to find in a good, free and safe
  form. They stay folded (off) until the person opens one. A new blade gets in only if all of this is true: ordinary people
  need it again and again; finding a good free one is a bother; it works without explaining; it does not make the main blade
  slower, bigger or harder to understand.
- Free for everyone. No ads in the program, no account, no telemetry, nothing typed ever leaves the computer.
  (Owner's decision, 7 Dec 2026: the separate Oh!Key Tools web site (its own private repo since 24 Dec 2026; only the Macropad page stays here) may show AdSense ads.
  The program only opens it when the person picks a tool; it never shows, mentions or nags about ads or money.)
  The app never mentions money or donations (that lives on the GitHub page only).
- **Made for ordinary people, not programmers.** Users have no Python, no command line, no
  developer tools and should never need them. Install = run the Setup. Update = one "Yes" when
  Oh!Key asks. Every message says what to do in plain words, every error has a way out that needs
  no technical step, and nothing ever asks the user to edit a file, run a command or read a log.
  If a feature needs that, it is not finished.
- Updating must never leave a user without a working Oh!Key. Every release is tested by CI the
  way Update runs it (Setup started from the running app) before it is published.

## 2. Which mistake is worse (the order of priorities)

1. **Never change text that was typed correctly.** A wrong change is far worse than a missed fix:
   it breaks what the person wrote and makes them distrust the tool.
2. **Fix common words typed in the wrong layout** - the words people actually type every day.
3. **Fix rare words.** Nice to have; never at the cost of 1 or 2.
4. **Speed** (fixing while typing instead of on Space). Only when it cannot conflict with 1.

When in doubt, do nothing. The person can always press the fix hotkey (Shift+Backspace).

## 3. How a word is decided (in this order)

1. **Hard no**: password boxes (also when the fix key is pressed: nothing is kept, changed, shown or learned), ignored apps, "Never change" words, URLs / e-mail / paths, numbers.
2. **The person said so**: "Always fix" words win; words they undid and kept are never changed.
3. **Both readings are real words** -> **word frequency decides** (Zipf scale, `dict/*_freq.txt`):
   the other reading wins only when it is clearly more common
   (`FREQ` in ohkey_engine.py: other >= 4.0 and at least 1.0 higher for English, 1.2 for Thai; 2.0 when the
   typed English is itself fairly common, Zipf >= 3.5). Close calls (me / ทำ) stay as typed.
   **Never for 2 letters typed on the English layout** (df, dy, dx, cd, sk): they are equations, short
   names and codes as often as Thai words, and a wrong change is worse than a missed one (section 2).
   The person fixes those with the hotkey.
   **What may be a special term is left alone** (owner, 24 Dec 2026): short English terms (cfo, ivf, spf; `dict/en_terms.txt`, and
   three-letter words of the English list) are never turned into Thai, Thai short forms (สส, สธ, ศธ; `dict/th_short.txt`) never into
   English. แรก, แฟน typed alone on the English layout therefore wait for the hotkey (cid, cao).
4. **One reading is a real word, the other is not** -> fix to the real word.
   **File extensions count as real words**: Thai-layout text that reads as "." + an extension from
   `dict/file_ext.txt` is fixed (ใทก -> .md, ใะปะ -> .txt) - but only when it does not split into Thai
   dictionary words, so ให้ (= .sh) stays ให้. Since v3.51.
   The other way round too: `.md`, `readme.md` typed on the English layout are never turned into Thai
   (they were, as ใทก, by the punct-inside shape rule) - again unless it is Thai words (.sh = ให้).
5. **Neither is a word** -> look at the shape: impossible Thai (e.g. starts with a vowel or tone mark),
   English with no vowel, Thai-only keys inside the word. Shape alone never overrides 1-4.
6. **Thai typed with no space is Thai.** While someone types Thai without a space, no part of it is
   turned into English while typing.
   This holds even when a piece of it is not in the dictionary (a name, slang, a typo): Thai that
   reads as Thai (possible letter order + a real 3+ letter Thai word in it) is never turned into English,
   whole or in part, while typing or on Space (`thai_run`, v3.73). Only an English part that is impossible
   Thai on its own (ส่ง + ำทฟรส = email) or a common long English word (google, password) is split off. Thai that went on with English-layout keys in the same word is
   fixed into Thai on Space (แค + jl'lyp -> แค่สงสัย).
   - A word that begins with a clear English word has nothing to fix (owner, 30 Dec 2026): user names and codes with a number
     (Daniel800v, player123, 99daniel) stay as typed (`code_name`, v4.27; 1 in 5 of them was broken at Space or Enter).
   - After a click, another window or an arrow key Oh!Key does not know what stands before the first letter
     (`S.at_start`). A first letter that can start a word counts as the start of one (owner, 28 Dec 2026). If it
     cannot, Thai is turned into English while typing only when it cannot be Thai with any letter before it, or is a
     whole common English word of 5+ letters (`surely_english`, v4.26), and letters no Thai word starts with
     (ะ า ำ, marks, tones) are the end of a word on screen, unless they are clearly English at Space (v4.25;
     ว่ากระทบ became วjkditทบ). Checked by tests/mixed_layout.py and tests/real_typing.py.
7. **Mixed words** (ไปเปิดexcel, testหน่อย) are split only on Space, at a real word boundary, and the
   English part must be a known word.
8. **Fix while typing** only when it is certain: the text cannot become a word in the layout it was
   typed in, and it already is (or clearly starts) a word in the other one. Otherwise wait for Space.

## 4. Learning

- Undo a fix and **keep typing** -> that word goes to "Never change". Undo and delete, or undo twice
  (holding Shift+Backspace) -> nothing is learned.
- What is learned is shown in Settings > Words and can be removed there.

## 5. The quality gate

Every change to the rules above must run:

    python tests/eval.py

It types thousands of words through the real engine (no Windows needed) and must print `PASS`:

| Metric (weighted by how common each word is) | Limit |
|---|---|
| Common English typed on English, changed | 0.0 % |
| Common Thai typed on Thai, changed | 0.08 % |
| Common Thai typed on English, not fixed | 3.34 % (2-letter words and special terms left alone on purpose, 3.3) |
| Common English typed on Thai, not fixed | 0.45 % |
| 1,500 Thai sentences typed with no spaces, changed | 0 |
| Every bug fixed so far (`CASES` etc.) | 0 wrong |

A new bug report becomes a line in `CASES` first, then the fix. Limits only ever get tighter:
when a change makes a metric better, lower its limit in `tests/eval.py` and in this table.
The only reason to raise a limit is a priority from section 2 (e.g. v3.48: leaving 2-letter English-layout
text alone raised "Thai typed on English, not fixed" from 1.07 to 3.06 %; v4.22: special terms left alone, owner's
decision of 24 Dec 2026, 3.06 to 3.34 % and 0.44 to 0.45 %) - written here with the reason.

## 6. Word lists

- `dict/th_words.txt` (PyThaiNLP, CC0) and `dict/en_words.txt` (wordfreq top 40,000, CC BY-SA 4.0):
  is it a word at all.
- `dict/th_freq.txt` (Thai National Corpus via PyThaiNLP, Apache-2.0) and `dict/en_freq.txt`
  (wordfreq): how common it is. Note: the Thai corpus is formal written Thai, so chat words
  (เนอะ, อ่ะ) are rare or missing in it, and short fragments (ระ, หน) look more common than they are.
- The person's own lists (`words/*.txt`, ignore, instant) always win over the built-in ones.

## 7. The interface

- One language per screen (English, or the chosen interface language - `lang/*.json`).
  Exception (owner, 23 Dec 2026): a tool's **name** stays English when people have no everyday word for it in that
  language (Network priority, Macropad Setup). Its description is always in the chosen language.
- **English is the original** (owner, 23 Dec 2026): every text is written in English first and must be clear by itself to someone
  who has never seen Oh!Key. The other languages say the same thing after it. Say what happens, not the term for it
  ("Stop fixing", not "Pause"; "wrong language", not "wrong layout"), and never two names for one thing.
- Help explains; it never changes a setting by itself.
- **Easy for the person who wants it, out of the way for the person who does not** (owner, 23 Dec 2026). A new option
  starts as it worked before, needs no answer, and its details (a calendar, days, numbers) show only after it is chosen.
  Think of real cases first: Keep awake offered weekdays, but people may want it for one day of the whole year.
- **What a tool changes in Windows itself, it offers to put back** (owner, 23 Dec 2026): when the tool is turned off, when Oh!Key is
  removed, and on the tool's page. It remembers what was there before its first change, asks only when there is something to
  undo, and never undoes it without a Yes. Now: the network order (`offer_put_back`); everything else ends with Oh!Key.
- Settings are few and plain; anything technical has a sensible default and no switch.
- Nothing pops up to ask for anything (donations, ratings, accounts).
- Every tool has a drawn icon (`ohkey_icon.tool_icon`) that says what it is at a glance, with no text:
  draw the thing itself as people know it (a QR code, a mouse with its side buttons, a coffee cup for
  "keep awake"). Test: show it small (36 px) to someone who has not read the name - if they
  can't guess the tool, redraw it. Each tool has its own colour; no two icons may be mistaken for each other
  or for a common app icon (e.g. a grid of squares reads as a calendar). Owner's rule, 23 Dec 2026.
  Icons are drawn big and scaled down (`_Pen` in ohkey_icon.py), never straight on the screen: smooth edges at 24 px.
- Every tool page answers three questions without a click, for someone who has never seen it (owner, 23 Dec 2026,
  after Keep awake and the network page in v3.91): **what is going on now** (top line, kept true by itself;
  for a setting of the computer: how it is set comes before what is used now, whoever set it - owner, v3.98),
  **what is chosen** (marked; never a row of buttons that all look the same), and **who each choice is for**.
  A choice that only matters later (a card not plugged in yet) can still be made now, with a line that says when
  it counts (v3.92 hid it, and people could not prepare). No file names, numbers or terms that need explaining
  (one exception: Network priority shows its numbers at the top, the owner asked for them in v3.99).
  Use `tool_page`, `switch_row`, `choice_rows`, `choice_chips` in ohkey_settings.py.

- A tool that asks for administrator rights says so **before it is turned on** (a shield on its card) and on its page,
  with when it needs them (`ADMIN` in ohkey_tools.py). Oh!Key itself never needs them. Owner's rule, 23 Dec 2026.


## 8. Installing and updating

- People get `OhKey-Setup-vX.Y.exe` from GitHub Releases (Inno Setup, per-user, no admin).
- Updates download the new Setup and run it silently; settings and word lists stay.
- Every release is built by GitHub Actions from a version tag - never by hand.

### Never break the update path (people already have Oh!Key installed)
Refactor anything else freely. These must stay the same, because every copy already out there
depends on them. Changing one needs the owner first (rule 0) **and** a bridge version that knows
both the old and the new way, released before the change.

| Keep | Why |
|---|---|
| Release file names `OhKey-Setup-vX.Y.exe`, `OhKey-Changer_vX.Y.zip`, `OhKey-Changer_vX.Y-exe-x64.zip` / `-x86.zip` | old copies look for these names (`zip_kind_ok` in `OhKey.pyw`) |
| Repo `Littlei3oy/OhKey-Changer`, releases marked Latest, tag `vX.Y` | old copies ask `releases/latest` of this repo |
| Version numbers only go up | a lower number never updates |
| Two digits after the dot since v4.21 (owner, 23 Dec 2026): 4.21, 4.22 ... 4.99, 5.00, 5.01. Never 4.3 or 5.1 | copies compare the part after the dot as a whole number: 4.3 is older than 4.21 |
| Install folder `%LOCALAPPDATA%\Programs\OhKey`, and `OhKey.ini`, `ignore_words.txt`, `instant_words.txt`, `logs\` next to OhKey.exe | settings and learned words must survive |
| Setup still runs with `/SILENT /SUPPRESSMSGBOXES /NORESTART` and starts Oh!Key again at the end | that is how the update finishes |
| Builds come only from GitHub Actions | code signing (when added) signs only what CI builds |


## 9. Tray menu (pystray) - mistakes that already crashed Oh!Key

Read before touching the tray menu. `tests/menu_rules.py` checks 1 and 2 and runs in CI before every build.

1. A menu action is called with (icon, item) only. A function used as an action takes **at most 2**
   arguments; for more, wrap it (`lambda i, _: show_settings("tools")`). v3.62 did not start.
2. Never rebuild the menu (`update_menu()`, `refresh_tray()`) from a background thread just because
   OhKey.ini changed: the menu may be open, and Windows then fails with "Invalid menu handle" and Oh!Key
   closes. Rebuild only when something the menu shows changed (`S.menu_sig`). v3.65.
3. OhKey.ini is written for many reasons (macropad status, Settings page, popups). Anything that writes it
   often must not trigger menu rebuilds, popups or reloads that are not needed.
4. After `icon.stop()` (update, restart) nothing may touch the menu again (`UPDATE["stopping"]`). v3.64.
5. A crashed Oh!Key can stay open behind its error box: the Setup closes every OhKey.exe before it
   installs (`PrepareToInstall` in installer/OhKey.iss), so Update still works from a broken version.
6. Before a release: open the tray menu, open every submenu, click Tools and Settings, with a tool on and off.

## 10. Releasing (owner's decision, 22 Dec 2026)

Five versions in one day (v3.79-v3.83) were too many: users get update notices over and over, nothing was
tried on a real PC first, and finding what broke gets hard. So:

1. **Batch the work.** Finish a set of changes, then make ONE version. Only a bug that stops Oh!Key from
   working may go out on its own, right away.
2. **Test version first, through the Update button** (owner, 22 Dec 2026). From v3.86 Oh!Key has
   Settings > Updates > Advanced > "Also get test versions" (ini UpdateTest=1), ticked on the owner's PC.
   Publish the new version as a **pre-release**: the owner gets it with the normal Update button, users don't.
   When it works, he edits the release and ticks "Set as the latest release". tests/eval.py and
   tests/menu_rules.py must pass, and new screens are checked on screen, before the release page is prepared.
3. **Every release says what changed AND why, in detail** (owner, 22 Dec 2026): one heading per change,
   a "why" line (the problem it solves) and a "now" line when it helps. English first, then the same in Thai
   below (owner: English is the main language, or both). The same goes into
   README.txt. A one-line summary is not enough. The release form gets this text before Publish.
4. **The owner presses Publish release, every time.** Claude prepares the release page and then says
   plainly, in the chat, that it is ready and waiting for him to press it. Never leave him to find out that
   something is waiting on him.

## Code map (v3.55; since v3.90 every .py file except OhKey.pyw is in src/)
| File | Does | May use |
|---|---|---|
| `ohkey_core.py` | version, folders, OhKey.ini, word lists, shared state `S` | `ohkey_lang` only |
| `ohkey_engine.py` | key map, Thai spelling, frequency, `decide(word)` - pure, no screen/keyboard | `ohkey_core` |
| `ohkey_keys.py` | hotkey and key-remap text <-> keys | nothing |
| `ohkey_win.py` / `ohkey_mac.py` | keyboard hook, layout switch, typing keys | nothing of ours |
| `ohkey_tray.py` | tray icon, tray messages, simple menu actions | core, lang, platform |
| `ohkey_update.py` | update check / download / Setup or zip, go back, restart | core, lang, platform, tray |
| `ohkey_tools.py` | Tools: optional extras (web tools, built-in tools like a macropad setup), every tool off until turned on, pin, only tools that work are shown | core, lang |
| `ohkey_macropad.py` | Tools > Macropad keys: writes the macropad's keys on every plug-in (only while that tool is on), Windows | core |
| `ohkey_camera.py` + `tools/camera.html` | Tools > Camera Viewer: a process of its own (`--camera`), its page on 127.0.0.1, go2rtc only while the window is open, sign-in locked by the system | core, lang |
| `OhKey.pyw` | glue: hook logic, popups, menu layout, install, main() | all of the above |
| `ohkey_settings.py`, `ohkey_icon.py`, `ohkey_lang.py` | Settings window, icon, interface text | |
| `dict/*.txt` | every word list (incl. `en_wins.txt`, `key_runs.txt`) - data never lives in code | |

A rule about *which word to change* goes in `ohkey_engine.py` and gets a line in `tests/eval.py`.


## 11. Security (owner asked, 23 Dec 2026)

Oh!Key reads every key, so one hole would hurt more than in most programs. `tests/security_rules.py` and `tests/guards.py` check these. A guard needs a
test that makes it work and looks at the result: taking the guard out must make the test fail.
- What people type never leaves the computer. A new address on the internet needs the owner's yes and a line in the
  privacy text.
- Commands that run as administrator go to Windows directly, never through a file others can change (v3.91-v3.95 did). The path
  of the program comes from Windows itself, not from an environment setting (v3.96 used SystemRoot).
- A tool that makes Windows ask for permission says what the real box shows (the publisher), not only "press Yes".
- An update runs only when it comes from this project's Releases and matches GitHub's SHA-256. No SHA-256 = no update.
- The local macropad page answers only this computer, and only our own page.
- The build uses exact versions with checksums (`.github/requirements/*.txt`, actions by commit) and may only write to GitHub
  in the steps that publish. New versions of these: `uv pip compile`, then a test version as always.
- **Nobody may turn Oh!Key against a person** (owner, 23 Dec 2026: no backdoor, never a way to attack anyone). OhKey.exe cannot write
  down every word (only the Python version can, for developers). Its update address is built in, not a setting. It has no way in
  from outside: it opens no port to the network, takes no orders from the internet, and has no hidden switch.
- Programs of Windows are started by their full path, never by name (`system_file`), so a planted copy is never run.
- A log that can hold passwords turns itself back down when Oh!Key starts.
- Old versions with a known hole are not offered. Once a version is Latest, the owner presses Actions > Tidy releases:
  the Releases page keeps only Latest and newer test versions. Tags and notes (docs/releases/) stay.
