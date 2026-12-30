"""
Oh!Key - fix text typed in the wrong keyboard layout (Thai Kedmanee <-> US English).
Silent tray app, same launch style as Power Logger:
double-click OhKey.pyw (first run installs pystray + pillow by itself).

Hotkeys
Hotkeys (defaults, same on Windows and macOS; change them in Settings > Hotkeys)
  Shift+Backspace       convert the word/phrase just typed      (Mac: Shift+Delete)
  Ctrl+Shift+Backspace  convert the selected text               (Mac: Control+Shift+Delete)
  Ctrl+Alt+Z            pause / resume, e.g. before a password  (Mac: Control+Option+Z)
  Right-click the icon  menu (Pause, modes, Settings); left-click opens Settings
Auto mode: fixes while typing (as soon as a word clearly belongs to the other layout) and checks again on Space.
"""
import os
import sys as _sys
if not getattr(_sys, "frozen", False):            # the program's modules live in src/ (OhKey.exe has them inside)
    _sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))
import queue
import re
import shutil
import subprocess
import threading
import time
import traceback
import zipfile
import json
import tempfile
from bisect import bisect_left
from datetime import datetime, date

_NEEDED = ["pystray", "pillow"] + (["pyobjc-framework-Quartz", "pyobjc-framework-Cocoa"] if _sys.platform == "darwin" else [])
try:
    import pystray
    from PIL import Image, ImageDraw, ImageFont
    if _sys.platform == "darwin":
        import Quartz, AppKit  # noqa: F401
except ImportError:   # first run: install libraries automatically
    _py = _sys.executable.replace("pythonw.exe", "python.exe")
    subprocess.run([_py, "-m", "pip", "install", "--user"] + _NEEDED,
                   **({"creationflags": 0x08000000} if _sys.platform == "win32" else {}))
    import site, importlib
    importlib.reload(site)
    import pystray
    from PIL import Image, ImageDraw, ImageFont

from ohkey_lang import tr, set_language, LANGUAGES  # noqa: E402  (interface languages: lang/*.json)

from ohkey_core import *      # noqa: F401,F403  version, folders, OhKey.ini, word lists, state S
from ohkey_core import _sys, _os  # noqa: F401
from ohkey_engine import _freq, _has_prefix  # noqa: F401  (used by tests)
from ohkey_engine import *    # noqa: F401,F403  key map + the wrong-layout decision (pure)
from ohkey_keys import *      # noqa: F401,F403  hotkey / key-remap text

load_config()
S.last_mode = S.mode if S.mode != "Off" else (ini_get("LastMode", "Auto").capitalize() if ini_get("LastMode", "Auto").capitalize() in ("Auto", "Manual") else "Auto")

# ---------------- platform layer: Windows (ohkey_win.py) or macOS (ohkey_mac.py) ----------------
# Both files offer the same functions; everything above and below this line is shared.
if _sys.platform == "darwin":
    import ohkey_mac as plat
else:
    import ohkey_win as plat
plat.APP = APP
globals().update({k: getattr(plat, k) for k in plat.EXPORTS})
from ohkey_tray import *      # noqa: F401,F403  tray icon, tray messages, simple menu actions
from ohkey_update import *    # noqa: F401,F403  update check / download / install, restart
import ohkey_tools            # noqa: E402  Tools menu: links to the free web tools


def use_pair():
    """Settings > Layouts: the chosen pair of languages, with the keys of the keyboard that is really installed"""
    if IS_WIN:
        import ohkey_pairs
        lang, klid = ohkey_pairs.PAIRS[S.pair][1:3] if S.pair else (0x041E, "0000041E")
        use_layout(lang, klid)
        set_pair(S.pair, layout_chars() if S.pair and S.pair != "ko" else None)


use_pair()


# ---------------- work queue: Q lives in ohkey_core.py ----------------


def log(kind, before, after="", why=""):
    if S.log_level == 0 or (kind == "SKIP" and S.log_level < 2):
        return
    Q.put(("log", datetime.now(), kind, fg_exe(), before, after, why))


def counted(conv):
    if S.count_day != date.today():
        S.count_day, S.count = date.today(), 0
    S.count += 1
    S.last_fix = datetime.now().strftime("%H:%M")


def in_password_box():
    """a password box of a Windows program: nothing typed there is kept, changed, shown or learned (PRINCIPLES 3.1)"""
    if not password_field():
        return False
    S.buf = S.lay = S.last_auto = S.pending_learn = ""
    S.force_thai = S.thai_word = S.fixed_in_run = S.ime_open = False
    Q.put(("hint", "password", tr("Password box: Oh!Key skips it\nIn a browser it can't tell - press {key} before typing a password.", key=pause_text())))
    return True


def should_convert(w):
    """decide() plus the one check that needs the screen: never touch a password box"""
    if in_password_box():
        return False, "password-field"
    if MARKS_TAIL.fullmatch(w):  # ี้ typed on its own: it finishes a Thai letter that is already
        return False, "thai-marks-only"           # on screen (typing inside a word after a click) - never English
    return decide(w)


# ---------------- hook logic (runs in the hook thread; must stay fast) ----------------
def active():
    return S.mode != "Off" and not S.excluded and not S.in_game and not S.retired


def lay_of(text):
    return ("t" if has_thai(text) else "e") * len(text)


def word_start():
    """index before the current word: after the last space, or where the keyboard language changed"""
    if len(S.lay) != len(S.buf):                       # resync after a trim or reset
        S.lay = (S.lay + lay_of(S.buf))[:len(S.buf)] if len(S.lay) < len(S.buf) else S.lay[:len(S.buf)]
    b = S.buf.rfind("(")
    if b >= 0 and S.lay[b] == "t":                    # on the Thai keyboard ( is the key Z: (นนท = Zoom
        b = -1
    p = max(S.buf.rfind(" "), b)       # "(" typed on the English layout starts a word too:
    i = len(S.buf)                                     # (shv'l,6f) -> (ห้องสมุด)
    while i - 1 > p and S.lay[i - 1] == S.lay[-1]:
        i -= 1
    return i - 1


def apply_fix(p, old, conv, keep_layout=False):
    """screen: delete the old text after position p (already typed), type conv; update buffer"""
    send_bs(on_screen(S.buf[:p + 1], old))
    send_text(conv)
    S.fixed_in_run = not conv.endswith((" ", "\n")) and conv != ""
    S.buf = (S.buf[:p + 1] + conv)[-200:]
    S.lay = (S.lay[:p + 1] + lay_of(conv))[-200:]
    if not keep_layout:
        switch_layout(has_thai(conv))
        # some apps (Electron / browser chat boxes) keep the English layout or switch back: until the next
        # space, keys typed on the English layout go on as Thai, so the rest of the word is not left in English
        S.force_thai = has_thai(conv) and not conv.endswith((" ", "\n"))
        S.thai_word = S.force_thai
        S.forced_switch_tried = False
    counted(conv)
    if S.show_fixes:
        Q.put(("fixed", old, conv.strip()))


def thai_continued():
    """(thai, the rest as typed, position, the rest in Thai) when the word being typed is Thai that went on with
    English-layout keys and the whole thing reads as Thai (แค + jl'lypgCpq = แค่สงสัยเฉยๆ); else ("", "", -1, "").
    Also English keys between two Thai parts (ดีกว่าน + uh + มั้ย = ดีกว่านี้มั้ย): with Thai on both sides
    and no space, the keys are Thai even when they spell an English word ("uh"). And the same more than once in a
    word, when the keyboard jumps to English and back by itself (บjk'=jวงทyh'q = บ่างช่วงทั้งๆ, v4.24).
    Looks at everything since the last space, because ' and other keys can split it into "words"."""
    none = "", "", -1, ""
    r = S.buf.rfind(" ")
    run = S.buf[r + 1:]
    if not re.fullmatch(r"[\u0e00-\u0e7f]+[\x21-\x7e][\u0e00-\u0e7f\x21-\x7e]*", run) or thai_number(run):
        return none
    parts = [(m.group(), m.start()) for m in re.finditer(r"[\x21-\x7e]+|[\u0e00-\u0e7f]+", run)]
    whole, cuts = "", 0
    for part, at in parts:
        if has_thai(part):
            whole += part
            continue
        if not re.search(r"[A-Za-z0-9;,./'\[\]=-]", part) or "e" not in S.lay[r + 1 + at:r + 1 + at + len(part)]:
            return none                              # a number (0.912), only a sign (คำสำคัญ:), or - and / typed on
        conv = convert(part)                         # the Thai layout itself (ไป-กลับ): nothing went on in English
        cut = conv[:1] in "\u0e31\u0e34\u0e35\u0e36\u0e37\u0e38\u0e39\u0e47\u0e48\u0e49\u0e4a\u0e4b\u0e4c\u0e30\u0e32\u0e33"
        cuts += cut
        if en_like(part) and (not cut or len(part) > 3) or not has_thai(conv) or re.fullmatch(r"\d[\d.,:/-]*", part):   # ไปtest, ไปok, ใช้okได้: an English word next to Thai
            return none                              # stays. But keys whose Thai begins with a vowel or tone mark
        whole += conv                                # (uh = ี้) can only finish the Thai letter before them
    if sum(not has_thai(part) for part, _ in parts) > 1 and not cuts:
        return none                                  # several pieces: at least one must finish a Thai letter
    if not thai_valid(whole):                        # Thai with no space before it: Thai is far more likely
        return none
    n = parts[1][1]
    return run[:n], run[n:], r + n, whole[n:]


def pair_on_space(end):
    """auto_on_space for the pairs other than Thai: the whole word is fixed or left alone"""
    word_start()                                     # keeps S.lay as long as S.buf
    p = S.buf.rfind(" ")
    word = S.buf[p + 1:]
    if not word or len(set(S.lay[p + 1:])) > 1:      # the keyboard was changed inside the word: on purpose
        return False
    ok, why = should_convert(word)
    conv = convert(word)
    log("AUTO" if ok else "SKIP", word, conv, why)
    if not ok:
        return False
    Q.put(("hint", "fix", tr("Fixed: {old} -> {new}\nWrong? Press {key} to undo. Oh!Key will remember.", old=word, new=conv, key=hotkey_text(S.hot.get('FixKey')))))
    if korean():
        korean_type(shown("", word), conv + end, enter=not end)
        S.buf = (S.buf[:p + 1] + conv + end)[-200:]
        S.lay = (S.lay[:p + 1] + lay_of(conv + end))[-200:]
        counted(conv)
        if S.show_fixes:
            Q.put(("fixed", __import__("ohkey_pairs").compose(word), conv))
        S.last_auto = conv + end
        if not end:
            S.buf, S.lay, S.last_auto = "", "", ""
        return True
    apply_fix(p, word, conv + end)
    S.force_thai = False
    S.last_auto = conv + end
    if not end:
        send_enter()
        S.buf, S.lay, S.last_auto = "", "", ""
    return True


MIDDLE = re.compile(r"[\u0e30-\u0e3a\u0e45-\u0e4e\u0e2f]|[\u0e01-\u0e2e]\u0e4c")   # no Thai word starts with these: vowels after / above
                                                     # / below, tones, ๆ ฯ, a silent letter (ท์)


def has_ascii(t):
    return any(c < "\x7f" for c in t)


def surely_english(t):
    """typed on the Thai layout, starts with a letter no Thai word starts with, and we do not know what stands before it: can it be fixed at once, without waiting for Space?
    Yes when it is no Thai with any letter before it either (พำทนะำ = remote: ะำ is impossible), or when it is a whole common
    English word of five letters or more (v4.26; in v4.25 everything waited for Space)"""
    t = t.rstrip("".join(PRE))
    if len(t) < 3 or has_ascii(t):
        return False
    if not any(thai_valid(before + t) for before in ("", "ก", "กก", "เก", "กา")):
        return True
    conv = convert(t)
    return len(t) >= 5 and conv.isascii() and conv.isalpha() and en_known(conv) and en_zipf(conv) >= 3.5 and not th_covered(t)


def auto_on_space(end=" "):
    """called when Space (end=" ") or Enter (end="") is pressed in Auto mode; True = key was handled:
    the fix is typed, then the space - or the Enter key - is sent after it"""
    if PAIR["now"]:
        return pair_on_space(end)
    p = word_start()
    word = S.buf[p + 1:]
    if not word:
        return False
    s = S.buf.rfind(" ")
    run = S.buf[s + 1:]
    if s < 0 and not S.at_start and MIDDLE.match(run) and not has_ascii(run):
        conv = convert(run)                          # starts with a vowel or tone mark, and we do not know what is before it:
        real = len(run) > 2 and en_known(conv) and (len(run) > 4 or en_zipf(conv) >= 4.5 or not thai_valid("ก" + run))
        if not real:                                 # the end of a Thai word, unless it is clearly English (ะ้ำ = the)
            log("SKIP", run, conv, "end of a word on screen")
            return False
    m = re.fullmatch(r"([\u0e00-\u0e7f]{1,3})([A-Za-z][A-Za-z0-9_'-]+)", run)
    if m and S.lay[s + 1:s + 1 + len(m.group(1))] == "t" * len(m.group(1)) and S.lay[-1:] == "e":
        th, rest = m.groups()                    # พemote: the first key(s) went out on the Thai layout, the rest
        fixed = convert(th) + rest               # on English -> "remote", when that is an English word and the
        if fixed.isascii() and (en_known(fixed) or SNAKE.fullmatch(fixed)) and not (th_zipf(th) >= 3 and en_known(rest)):  # Thai bit isn't a
            log("AUTO", run, fixed, "thai-first-keys")                                      # common word glued on
            apply_fix(s, run, fixed + end)
            S.last_auto = fixed + end
            if not end:
                send_enter()
                S.buf, S.lay, S.last_auto = "", "", ""
            return True
    head, tail, q, conv = thai_continued()
    if tail:                                     # แค + jl'lypgCpq: Thai, then the layout went English mid-word
        log("AUTO", head + tail, head + conv, "thai-continued")
        apply_fix(q, tail, conv + end)
        S.last_auto = conv + end
        if not end:                              # the Enter that was pressed got lost here before v4.24
            send_enter()
            S.buf, S.lay, S.last_auto = "", "", ""
        return True
    if len(word) > 1 and word.endswith(")") and not has_thai(word):     # (shv'l,6f) : the ")" stays ")"
        ok, why = should_convert(word[:-1])
        if ok:
            conv = convert(word[:-1]) + ")"
            log("AUTO", word, conv, "brackets:" + why)
            Q.put(("hint", "fix", tr("Fixed: {old} -> {new}\nWrong? Press {key} to undo. Oh!Key will remember.", old=word, new=conv, key=hotkey_text(S.hot.get('FixKey')))))
            apply_fix(p, word, conv + end)
            S.last_auto = conv + end
            if not end:
                send_enter()
                S.buf, S.lay, S.last_auto = "", "", ""
            return True
    ok, why = should_convert(word)
    if not ok and has_thai(word) and convert(word) in UNITS and word not in S.th_dict and re.search(r"(?:^| )[\d.,]+ $", S.buf[:p + 1]):
        ok, why = True, "unit after a number"
    if ok and has_thai(word) and has_thai(S.buf[:p + 1].rstrip().rsplit(" ", 1)[-1]) and (
            word in S.th_short_after or why.startswith("freq") and word in S.th_dict and len(word) == 2):
        ok, why = False, "thai short form after thai"      # ถาม สส, ไป รร: not ll, ii
    if ok and has_thai(word) and not en_like(convert(word)) and not short_thai_then_english(word, at_space=True) \
            and split_point(word, at_space=True) > 0:
        ok = False                                   # ไปเปิดexcel: Thai words + an English word -> fix only "excel"
    if not ok:
        k = split_point(word, at_space=True)
        conv = inner_english(word) if not k and has_thai(word) and "e" not in S.lay[p + 1:] else ""
        if conv:                                     # เปิดfileแล้ว, all on the Thai keyboard
            log("AUTO", word, conv, "english inside thai")
            Q.put(("hint", "fix", tr("Fixed: {old} -> {new}\nWrong? Press {key} to undo. Oh!Key will remember.", old=word, new=conv, key=hotkey_text(S.hot.get('FixKey')))))
            apply_fix(p, word, conv + end, keep_layout=True)
            S.last_auto = conv + end
            if not end:
                send_enter()
                S.buf, S.lay, S.last_auto = "", "", ""
            return True
        if k < 0:                                    # Thai part first, English word after it
            k = -k
            conv = convert(word[:k]) + word[k:]
            log("AUTO", word, conv, "split-first:" + should_convert(word[:k])[1])
            apply_fix(p, word, conv + end, keep_layout=True)
            S.last_auto = conv + end
            if not end:
                send_enter()    # Enter after the fix (Shift still held = Shift+Enter)
            return True
        if not k:
            log("SKIP", word, convert(word), why + (" [layout TH]" if fg_is_thai() else " [layout EN]"))
            return False
        p += k                                       # keep the real first part, fix only the rest
        word = word[k:]
        why = "split:" + should_convert(word)[1]
    conv = convert(word)
    log("AUTO", word, conv, why)
    neutral = why == "number"                        # 30 ปี: a number says nothing about the next word, so the keyboard stays
    Q.put(("hint", "fix", tr("Fixed: {old} -> {new}\nWrong? Press {key} to undo. Oh!Key will remember.", old=word, new=conv, key=hotkey_text(S.hot.get('FixKey')))))
    apply_fix(p, word, conv + end, keep_layout=neutral)
    S.last_auto = conv + end
    if not end:
        send_enter()        # Enter after the fix (Shift still held = Shift+Enter)
        S.buf, S.lay, S.last_auto = "", "", ""
    return True


def korean():
    return PAIR["now"] is not None and PAIR["now"].korean


def shown(before, typed):
    """how many characters of `typed` are on screen"""
    if korean():
        import ohkey_pairs
        return ohkey_pairs.on_screen_ko(typed)
    return on_screen(before, typed)


KO_JOBS = []


def korean_type(n, conv, enter=False):
    """delete n characters, type conv, and switch the Korean input method. Windows needs a moment for that, so it happens
    outside the keyboard hook; keys pressed meanwhile wait and are played back in order"""
    KO_JOBS.append((n, conv, enter, fg_is_thai()))
    S.ime_open = False
    if S.ime_busy:                                   # a key played back asked for it: the thread below is still there
        return
    S.ime_keys, S.ime_busy = [], True

    def one(n, conv, enter, was_ko):
        if was_ko:                                   # a block still being put together: a space finishes it, and goes too
            send_space()
            time.sleep(0.03)
        send_bs(n + (1 if was_ko else 0))
        if not has_thai(conv):
            ime_set(False)
        send_text(conv)
        if enter:
            send_enter()
        if has_thai(conv) and not ime_set(True):
            log("SKIP", conv, "", "the Korean input method did not switch on")

    def work():
        while True:
            try:
                while KO_JOBS or S.ime_keys:
                    if KO_JOBS:
                        one(*KO_JOBS.pop(0))
                    else:
                        replay(*S.ime_keys.pop(0))
                S.ime_busy = False
                return
            except Exception:
                traceback.print_exc()
    threading.Thread(target=work, daemon=True).start()


NO_SCREEN = {"excel.exe", "explorer.exe"}            # Shift+Left selects cells or files there, not letters


def fix_on_screen(word):
    """the fix key after a click, an arrow key or another window: Oh!Key no longer knows what stands before the caret, so it reads
    as many letters as the last word had and fixes them only when they are that word. Else the key deletes one letter, as always.
    Keys pressed meanwhile wait (S.ime_keys). v4.26: before, the key only deleted a letter and the word stayed wrong"""
    try:
        release_shift()
        got = read_left(len(word))
        if got is None:
            send_bs(1)
        elif not got:                                # no answer: is something selected? Delete nothing
            unselect_right()
        elif got.endswith(word):
            conv = convert(word)
            log("MANUAL", word, conv, "read on screen")
            unselect_right()
            time.sleep(0.02)
            send_bs(len(word))
            send_text(conv)
            S.buf, S.lay, S.last_auto, S.typed_win = conv, lay_of(conv), "", fg_id()
            switch_layout(has_thai(conv))
            counted(conv)
            if S.show_fixes:
                Q.put(("fixed", word, conv.strip(), True))
        else:
            unselect_right()
            time.sleep(0.02)
            send_bs(1)
    except Exception:
        traceback.print_exc()
    finally:
        while S.ime_keys:
            time.sleep(0.02)
            replay(*S.ime_keys.pop(0))
        S.ime_busy = False


def manual_convert():
    t = S.buf.rstrip()
    if not t and IS_WIN and S.forgot and not S.ime_busy and not korean() and not OPT.get("selected") and S.forgot_win == fg_id() \
            and (fg_exe() or "").lower() not in NO_SCREEN and "google sheets" not in (fg_title() or "").lower():
        word, S.forgot = S.forgot, ""
        S.ime_keys, S.ime_busy = [], True
        threading.Thread(target=fix_on_screen, args=(word,), daemon=True).start()
        return
    if not t:
        release_shift()
        send_bs(1)
        return
    run = t.split(" ")[-1]                          # only the last word: a space ends it (step xt -> step ปะ,
                                                    # never the words before it)
    seg = S.buf[len(t) - len(run):]                 # includes trailing spaces
    undo = bool(S.last_auto and S.buf.rstrip().endswith(S.last_auto.rstrip()))   # also after the Space
    if undo:                                         # undo: only the word Oh!Key just changed, never the words before it
        seg = S.buf[len(t) - len(S.last_auto.rstrip()):]
    conv = convert(seg)
    log("UNDO" if undo else "MANUAL", seg, conv)
    if S.pending_learn:
        S.pending_learn = ""                     # undo pressed again (e.g. holding Shift+Backspace): not a real undo
    elif undo and S.learn:
        S.pending_learn = conv.strip()           # learned when you type on (see confirm_learn)
    elif S.learn and seg.strip() and " " not in seg.strip():
        Q.put(("learn_fix", seg.strip()))        # a miss: fixed by hand twice -> Oh!Key fixes it by itself
    S.last_auto = ""
    release_shift()
    if korean():
        korean_type(shown("", seg), conv)
    else:
        send_bs(on_screen(S.buf[:len(S.buf) - len(seg)], seg))
        send_text(conv)
    S.buf = S.buf[:len(S.buf) - len(seg)] + conv
    S.lay = S.lay[:len(S.buf) - len(conv)] + lay_of(conv)
    if not korean():
        switch_layout(has_thai(conv))
    counted(conv)
    if S.show_fixes:
        Q.put(("fixed", __import__("ohkey_pairs").compose(seg) if korean() else seg, conv.strip(), True))


# ---------------- hotkeys: parsing lives in ohkey_keys.py ----------------

def load_hotkeys():
    S.hot = {}
    for name, default in HOTKEY_DEFAULTS.items():
        S.hot[name] = parse_hotkey(ini_get(name, default)) or parse_hotkey(default)
    S.popup_style = {"cursor": "cursor", "tray": "tray"}.get(ini_get("PopupStyle", "windows").lower(), "windows")
    S.show_fixes = ini_get("ShowFixes", "1") != "0"                          # popup for each fix
    S.block_caps = IS_WIN and ini_get("BlockCapsLock", "0") == "1"           # stop Caps Lock from switching on
    S.legacy_caps = IS_WIN and ini_get("CapsLockKeys", "1") != "0"     # Ctrl/Shift+CapsLock shortcuts
    OPT["read_injected"] = ini_get("ReadRemoteKeys", "1") != "0"      # keys sent by AnyDesk, TeamViewer...
    OPT["keymap"] = parse_keymap(ini_get("KeyMap", ""), ini_get("BlockKeys", ""))   # Settings > Keys
    mouse_on = IS_WIN and "mouse" in [x.strip() for x in ini_get("ToolsOn", "").split(",")]   # Tools > Mouse buttons
    OPT["mousemap"] = parse_mousemap(ini_get("MouseMap", "")) if mouse_on else {}
    OPT["mouse_apps"] = {x.strip().lower() for x in ini_get("MouseApps", "").split(",") if x.strip()}


def held_mods(alt):
    m = set()
    if down(0x11):
        m.add("ctrl")
    if alt or down(0x12):
        m.add("alt")
    if down(0x10):
        m.add("shift")
    if down(0x5B) or down(0x5C):
        m.add("win")
    return frozenset(m)


def pause_text():
    return hotkey_text(S.hot.get("PauseKey"))


LANGUAGE_KEYS = {0x11, 0x12, 0x14, 0x5B, 0x5C, 0xA2, 0xA3, 0xA4, 0xA5, 0xC0, 0x15}    # Ctrl, Alt, Caps Lock, Win, ` and Korean


def on_keydown(vk, alt, packet=None, again=False):
    """return True to block the key. packet = a character a remote-desktop app sent directly (VK_PACKET)"""
    win = fg_id()
    if S.buf and win != S.typed_win:                 # another window. Asked at every key (v4.26): the watch thread notices it up to
        forget()                                     # 0.3 s late, in the middle of a word typed there. And a popup that came and
    if not S.buf:                                    # went changes nothing: same window, no click, the caret did not move
        S.typed_win = win
    shift, ctrl = down(0x10), down(0x11)
    if vk in LANGUAGE_KEYS or alt:                   # the person may be changing the keyboard: that always wins
        S.thai_word = False
    if vk in MODIFIERS and vk != 0x14:              # Caps Lock goes on: it has its own keys below
        return False
    if S.ime_busy and not again and packet is None and not (ctrl or alt or down(0x5B) or down(0x5C)):
        if vk != OPT.get("held"):
            S.ime_keys.append((vk, shift))
        return True
    if OPT.get("held") == vk and not again:          # the fix key is still held down and repeats: once is enough
        if time.time() - OPT["held_at"] < 1.5:       # (its release is seen by the hook; the time is only a safety net)
            OPT["held_at"] = time.time()
            return True
        OPT["held"] = None
    combo = (held_mods(alt), vk)
    if S.capture:                                    # "Change ..." waits for the new key combination
        if vk == 0x1B:
            Q.put(("capture_done", S.capture, None))
        elif combo[0] and vk in KEY_NAMES:
            Q.put(("capture_done", S.capture, combo))
        else:
            return True                              # need a modifier + key; keep waiting
        S.capture = None
        return True
    if combo == S.hot.get("PauseKey"):
        Q.put(("toggle",))
        return True
    if active() and combo in (S.hot.get("SelectKey"), S.hot.get("FixKey")) and in_password_box():
        return False                                 # the keys do what they always do there (Shift+Backspace deletes)
    if active() and combo == S.hot.get("SelectKey"):
        Q.put(("selection",))
        return True
    if active() and combo == S.hot.get("FixKey"):
        if OPT.get("sees_release") and packet is None:
            OPT["held"], OPT["held_at"] = vk, time.time()
        manual_convert()
        return True
    if vk == 0x14:                                   # Windows extra: CapsLock combos
        if S.legacy_caps and ctrl and not shift:
            Q.put(("toggle",))
            return True
        if S.block_caps and down(0x12):              # Alt+CapsLock: let it through, then say ON / OFF
            def _say():
                time.sleep(0.2)
                import ctypes
                on = bool(ctypes.windll.user32.GetKeyState(0x14) & 1)
                note(tr("Caps Lock ON") if on else tr("Caps Lock OFF"))
            threading.Thread(target=_say, daemon=True).start()
            return False
        if S.block_caps and not ctrl and not down(0x12):   # Alt+CapsLock = real Caps Lock  # Caps Lock off: the key does nothing
            Q.put(("note", tr("Caps Lock is disabled - Alt+CapsLock to turn it on")))   # every time: easy to forget
            return True
        return False
    if not active():
        return False
    if vk == 0x08:                                   # Backspace
        S.pending_learn = ""                         # deleting the undone word: don't learn it
        if korean() and not ctrl:
            import ohkey_pairs
            S.buf, S.ime_open = ohkey_pairs.erase_ko(S.buf, S.ime_open)
        else:
            S.forgot = S.forgot if S.buf else ""     # the text before the caret is changed: no longer what we saw
            S.buf = "" if ctrl else S.buf[:-1]
        S.at_start = S.at_start and bool(S.buf)      # everything we knew is deleted: what stands before is unknown
        S.lay = "" if ctrl else S.lay[:len(S.buf)]   # keep the layout record in step with the text
        return False
    confirm_learn()
    OPT["selected"] = False                          # typing replaces what was selected
    if ctrl or alt or down(0x5B) or down(0x5C):
        forget()
        OPT["selected"] = ctrl and vk == 0x41 or shift and vk in NAV_KEYS
        S.force_thai = False
        return False
    if in_password_box():
        return False
    if vk == 0x0D and S.mode == "Auto" and auto_on_space(end=""):
        S.at_start = True
        return True                                  # last word before Enter fixed (e.g. chat messages)
    if packet is not None:                           # remote desktop typed a character: take it as it is
        th_char = has_thai(packet)
        ch = T2E.get(packet, packet) if th_char else packet
        if not (ch.isprintable() and len(ch) == 1 and (ch.isascii() or th_char)):
            S.buf, S.last_auto, S.at_start = "", "", packet in "\r\n\t"
            return False
        S.packet_thai = th_char
    else:
        ch = vk_char(vk, shift)
        S.packet_thai = None
    if korean() and vk == 0x15:                                   # the Korean/English key: ask Windows again at the next letter
        ime_forget()
    if ch is None:                                   # arrows, Enter, Tab, numpad ... -> start over
        forget(vk in (0x0D, 0x09))                   # Enter, Tab: the next letter starts a word
        if vk in NAV_KEYS:
            OPT["selected"] = bool(shift)
        S.force_thai = False
        return False
    if ch == " ":
        S.fixed_in_run = False
        S.force_thai = S.thai_word = False
    th_now = S.packet_thai if S.packet_thai is not None else fg_is_thai()
    if S.thai_word and not th_now and has_thai(S.buf[-1:]):
        S.force_thai = True                          # fixed into Thai, and in the same word the program fell back to
    if S.force_thai and ch != " " and S.mode == "Auto":    # English without anybody asking: go on in Thai
        if th_now:
            S.force_thai = False                     # the layout did switch: nothing to do
        elif ch in E2T:
            t = E2T[ch]                              # the app kept English: type the Thai letter ourselves
            send_text(t)
            S.buf = (S.buf + t)[-200:]
            S.lay = (S.lay + "t")[-200:]
            if not S.forced_switch_tried:
                S.forced_switch_tried = True
                log("LAYOUT", ch, t, "app kept the English layout after a Thai fix: typing Thai for it")
                switch_layout(True)
            return True
    if ch == " " and S.mode == "Auto" and auto_on_space():
        return True
    if ch != " ":
        S.last_auto = ""
    th_now = S.packet_thai if S.packet_thai is not None else fg_is_thai()
    typed = E2T.get(ch, ch) if th_now else ch
    S.ime_open = korean() and has_thai(typed)
    lay_now = "t" if th_now else "e"
    if ch != " " and S.mode == "Auto" and not PAIR["now"]:
        word_start()                                 # sync S.lay
        p = S.buf.rfind(" ") if (not S.lay or S.lay[-1] != lay_now) else word_start()
        if S.lay and S.lay[-1] != lay_now:
            p = len(S.buf) - 1                       # keyboard language just changed: a new word starts
        prev = S.buf[p + 1:]
        word = prev + typed
        run = S.buf[S.buf.rfind(" ") + 1:] + typed
        if th_now and not S.at_start and " " not in S.buf and MIDDLE.match(run) \
                and not surely_english(run):
            # ไหมว|่า after a click or another window: "่า" is the end of ว่า, not the English "jk": Space decides.
            # A first letter that can start a word counts as the start of one (the owner's idea, 28 Dec 2026)
            S.buf = (S.buf + typed)[-200:]
            S.lay = (S.lay + lay_now)[-200:]
            return False
        if th_now and not S.fixed_in_run and has_thai(S.buf[S.buf.rfind(" ") + 1:p + 1]):   # Thai BEFORE this word
            word_start()                             # Thai typed with no space so far: it is Thai, never
            S.buf = (S.buf + typed)[-200:]           # turn part of it into English while typing
            S.lay = (S.lay + lay_now)[-200:]
            return False
        if not th_now and re.fullmatch(r"[\u0e00-\u0e7f]+[\x21-\x7e]+", run):
            word_start()                             # Thai, then English-layout keys in the same word:
            S.buf = (S.buf + typed)[-200:]           # decided on Space (thai_continued / split_point),
            S.lay = (S.lay + lay_now)[-200:]         # never cut in pieces while typing
            return False
        if S.buf[p:p + 1] == "(" or word.endswith(")"):    # in brackets: decide on Space, not while typing
            S.buf = (S.buf + typed)[-200:]                 # (a fix now switches to Thai and ")" would come
            S.lay = (S.lay + lay_now)[-200:]               # out as ๗)
            return False
        ok, why = live_check(word)
        k = split_point(word)
        if k < 0:                                    # Thai part first, English word after it: fix the first part
            k = -k
            conv = convert(word[:k]) + word[k:]
            log("AUTO", word, conv, "split-first [live]")
            apply_fix(p, prev, conv, keep_layout=True)
            S.last_auto = ""
            return True
        if ok and k and not (th_pieces(convert(word[k:])) < th_pieces(convert(word)) and en_known(word[:k])):
            k = 0                                    # whole-word fix is better (ok8iy[ -> ok + ครับ, not นาครับ)
        if ok or k:
            if k:                                    # keep the real first part, fix only the rest
                p += k
                word, prev = word[k:], prev[k:]
                why = "split:" + live_check(word)[1]
            conv = convert(word)
            log("AUTO", word, conv, why + (" [layout TH]" if fg_is_thai() else " [layout EN]"))
            Q.put(("hint", "fix", tr("Fixed: {old} -> {new}\nWrong? Press {key} to undo. Oh!Key will remember.", old=word, new=conv, key=hotkey_text(S.hot.get('FixKey')))))
            apply_fix(p, prev, conv)
            S.last_auto = conv                       # so Shift+Backspace right after counts as undo (and learns)
            return True
    word_start()
    S.buf = (S.buf + typed)[-200:]
    S.lay = (S.lay + lay_now)[-200:]
    return False


REMOTE_TITLES = ("chrome remote desktop", "remote desktop connection", "anydesk", "teamviewer", "rustdesk")


def is_remote_window(title):
    """a remote-desktop window in a browser tab or app (e.g. "MyPC - Chrome Remote Desktop - Google Chrome")"""
    t = (title or "").lower()
    return any(r in t for r in REMOTE_TITLES)


NAV_KEYS = range(0x21, 0x29)                         # Page Up/Down, End, Home and the arrows


def forget(new_word=False):
    """the caret may be somewhere else now: what was typed is no longer what stands before it. The last word is kept apart for
    the fix key, which looks on the screen whether it is still there (fix_on_screen)"""
    if new_word:
        S.forgot = ""
    elif S.buf.strip():
        S.forgot, S.forgot_win = re.search(r"\S+\s*$", S.buf).group(), S.typed_win
    S.buf, S.last_auto, S.at_start = "", "", new_word


def on_mouse():
    """mouse click = the caret may have moved: start a new word"""
    forget()


def watch_thread():
    """foreground window change -> reset; excluded apps; periodic hook re-install (self-heal)"""
    last_hwnd, last_reinstall, last_check, last_fs = None, time.time(), time.time(), 0
    watched = [INI] + [os.path.join(BASE, n) for n in ("instant_words.txt", "always_fix.txt", "ignore_words.txt")] + \
        [os.path.join(WORDS_DIR, c + ".txt") for c in ("en", "th")]

    def stamps():
        return [os.path.getmtime(f) if os.path.exists(f) else 0 for f in watched]
    last_stamps = stamps()
    S.test_seen = ini_get("TestPopup", "")
    last_files = 0.0
    while True:
        try:
            now = stamps() if time.time() - last_files > 1.5 else last_stamps   # files: every 1.5 s is plenty
            if now is not last_stamps:
                last_files = time.time()
            if now != last_stamps:                   # Settings window saved something -> use it
                last_stamps = now
                old_mode, old_pair = S.mode, S.pair
                load_config()
                if S.pair != old_pair:
                    S.buf = S.lay = S.last_auto = ""
                    use_pair()
                load_hotkeys()
                upd = ini_get("UpdateNow", "")
                if upd and upd != getattr(S, "update_seen", "") and S.icon and not UPDATE["busy"]:
                    S.update_seen = upd                   # Settings > Updates > "Update now"
                    ini_set("UpdateNow", "")
                    threading.Thread(target=do_update, args=(S.icon, None), daemon=True).start()
                act = ini_get("SettingsAction", "")
                if act and act != getattr(S, "action_seen", "") and S.icon:
                    S.action_seen = act                   # Settings > Updates "Go back" / Help "Uninstall"
                    ini_set("SettingsAction", "")
                    what = act.split("@")[0]
                    if what == "goback":
                        threading.Thread(target=go_back, args=(S.icon, None), daemon=True).start()
                    elif what == "uninstall":
                        threading.Thread(target=uninstall, args=(S.icon, None), daemon=True).start()
                test = ini_get("TestPopup", "")
                if test and test != S.test_seen:          # Settings > Popup style > "Show it for real"
                    S.test_seen = test
                    Q.put(("test_popup",))
                if S.mode != "Off":
                    S.last_mode = S.mode
                if S.mode != old_mode:
                    S.buf = ""
                # rebuild the tray menu only when something it shows changed: OhKey.ini is also written for
                # other reasons (macropad status, Settings page), and rebuilding the menu from this thread
                # while it is open crashes pystray on Windows ("Invalid menu handle", v3.65)
                sig = (S.mode, S.log_level, ini_get("ToolsOn", ""), ini_get("ToolsPinned", ""), ini_get("Language", ""))
                if sig != getattr(S, "menu_sig", None):
                    S.menu_sig = sig
                    refresh_tray()
            h = fg_id()
            if h != last_hwnd:
                last_hwnd = h
                S.fg_changed = True
                S.excluded = fg_exe() in S.excludes or (S.skip_remote and is_remote_window(fg_title()))
                S.in_game = False
                last_fs = 0
            if S.pause_fullscreen and time.time() - last_fs > 1:  # a game going full screen: Oh!Key rests
                last_fs = time.time()
                g = fg_fullscreen()
                if g != S.in_game:
                    S.in_game = g
                    log("GAME", fg_exe(), "full screen: paused" if g else "back: working")
            if time.time() - last_check > 2:                      # is the keyboard hook still there?
                last_check = time.time()
                did = hook_check()
                if did:
                    _sys.stderr.write(f"{datetime.now():%H:%M:%S} {did}\n")
            if time.time() - last_reinstall > REINSTALL_HOOK_MIN * 60:
                request_reinstall()
                last_reinstall = time.time()
        except Exception:
            traceback.print_exc()
        time.sleep(0.3)


# ---------------- worker (slow things off the hook thread) ----------------
def convert_selection():
    old = clip_get()
    clip_set("")
    release_shift()
    press_copy()                                   # Ctrl+C (Cmd+C on Mac)
    txt = ""
    for _ in range(30):
        time.sleep(0.02)
        txt = clip_get() or ""
        if txt:
            break
    if not txt:
        clip_set(old or "")
        return
    conv = convert(txt)
    log("SELECT", txt, conv)
    clip_set(conv)
    press_paste()                                  # Ctrl+V (Cmd+V on Mac)
    time.sleep(0.25)
    clip_set(old or "")
    switch_layout(has_thai(conv))
    counted(conv)


def write_log(ts, kind, app, before, after, why):
    try:
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 2_000_000:
            os.replace(LOG_FILE, LOG_FILE + ".old")
        new = not os.path.exists(LOG_FILE)
        with open(LOG_FILE, "a", encoding="utf-8-sig" if new else "utf-8") as f:
            if new:
                f.write("time\ttype\tapp\tbefore\tafter\trule\n")
            f.write(f"{ts:%Y-%m-%d %H:%M:%S}\t{kind}\t{app}\t{before}\t{after}\t{why}\n")
    except OSError:
        traceback.print_exc()


def confirm_learn():
    """you undid a fix and then kept typing: that word is what you meant - never auto-change it again"""
    if S.pending_learn:
        S.ignore = S.ignore | {S.pending_learn.lower()}   # now, so the Space you just pressed doesn't fix it again
        Q.put(("learn", S.pending_learn))
        S.pending_learn = ""


def learn_fix(w):
    """a word Auto missed and you fixed by hand: the 2nd time, add it to always_fix.txt"""
    if len(w) < 3 or w.lower() in S.always or w.lower() in S.ignore:
        return
    S.miss_count = getattr(S, "miss_count", {})
    S.miss_count[w] = S.miss_count.get(w, 0) + 1
    if S.miss_count[w] < 2:
        return
    try:
        with open(os.path.join(BASE, "always_fix.txt"), "a", encoding="utf-8") as f:
            f.write(w + "\n")
        S.always = S.always | {w.lower()}
        tray_msg(tr("Learned: will fix \"{a}\" to \"{b}\" by itself from now on", a=w, b=convert(w)))
    except OSError:
        traceback.print_exc()


def learn_word(w):
    if not w or w.lower() in S.ignore:
        return
    try:
        path = os.path.join(BASE, "ignore_words.txt")
        with open(path, "a", encoding="utf-8") as f:
            f.write(("\n" if os.path.exists(path) and os.path.getsize(path) and not open(path, "rb").read()[-1:] == b"\n" else "") + w + "\n")
        S.ignore = S.ignore | {w.lower()}
        tray_msg(tr("Learned: will not auto-change this word again\n(edit: Settings > Words > Never change)"))
    except OSError:
        traceback.print_exc()


HOTKEY_LABEL = {"PauseKey": "switch fixing on or off", "FixKey": "fix the last word, or undo a fix", "SelectKey": "fix selected text"}


def finish_capture(name, combo):
    if not combo:
        tray_msg(tr("Shortcut not changed"), 2.5)
        return
    others = [n for n, c in S.hot.items() if n != name and c == combo]
    if others:
        tray_msg(tr("{key} is already used for {what} - not changed", key=hotkey_text(combo), what=tr(HOTKEY_LABEL[others[0]])), 4)
        return
    text = "+".join([m for m in MOD_ORDER if m in combo[0]] + [KEY_NAMES[combo[1]]])
    ini_set(name, text)
    load_hotkeys()
    refresh_tray()
    tray_msg(f"{tr(HOTKEY_LABEL[name]).capitalize()}: {hotkey_text(combo)}", 4)


FIXMSG = {"t": 0.0, "n": 0}


def start_bubble():
    if not IS_WIN:
        return
    def run():
        BUBBLE_ON["ok"] = True
        try:
            bubble_loop()
        except Exception:
            BUBBLE_ON["ok"] = False                  # no Tk: fall back to Windows notifications
            traceback.print_exc()
    threading.Thread(target=run, daemon=True).start()


def bubble_loop():
    """Correction box next to the text cursor: title, old >> new, how to undo.
    Own window (Windows toasts get hidden by Do Not Disturb). Never takes the keyboard focus,
    fades out by itself, stays while the mouse is on it, click = undo the fix."""
    import tkinter as tk
    import tkinter.font as tkfont
    root = tk.Tk()
    root.withdraw()
    window_icon(root)
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    win.attributes("-topmost", True)
    fam = "Leelawadee UI" if "Leelawadee UI" in tkfont.families(root) else "Tahoma"
    BORDER, BG, BLUE, GREY = "#9aa4b2", "#ffffff", "#004dbb", "#5b6573"
    win.configure(bg=BORDER)
    box = tk.Frame(win, bg=BG, padx=12, pady=8)
    box.pack(padx=1, pady=1)
    title = tk.Label(box, bg=BG, fg=BLUE, font=(fam, 9, "bold"), anchor="w", justify="left")
    body = tk.Label(box, bg=BG, fg="#111111", font=(fam, 12), anchor="w", justify="left")
    foot = tk.Label(box, bg=BG, fg=GREY, font=(fam, 8), anchor="w", justify="left")
    for w in (title, body, foot):
        w.pack(fill="x", anchor="w")
    win.withdraw()
    win.update_idletasks()
    try:
        no_activate(int(win.wm_frame(), 16))
    except Exception:
        traceback.print_exc()
    REST = 0.85                                      # see-through a little
    st = {"job": None, "alpha": REST, "hover": False, "undo": False}

    def hide():
        st["job"] = None
        win.withdraw()

    def fade():
        if st["hover"]:
            st["job"] = root.after(300, fade)
            return
        st["alpha"] -= 0.1
        if st["alpha"] <= 0.05:
            hide()
            return
        win.attributes("-alpha", st["alpha"])
        st["job"] = root.after(40, fade)

    def restart_timer(ms):
        if st["job"]:
            root.after_cancel(st["job"])
            st["job"] = None
        st["alpha"] = REST
        win.attributes("-alpha", REST)
        if ms > 0:                                   # 0 = stays until clicked (battery almost empty)
            st["job"] = root.after(ms, fade)

    def enter(_):
        st["hover"] = True
        st["alpha"] = 1.0                            # mouse on it: solid, and it stays
        win.attributes("-alpha", 1.0)

    def leave(_):
        st["hover"] = False
        st["alpha"] = REST

    def click(_):
        if st["undo"]:
            Q.put(("undo_click",))
        elif st.get("action"):
            Q.put((st["action"],))                   # e.g. a battery warning: open Device batteries
        hide()
    for w in (win, box, title, body, foot):
        w.bind("<Enter>", enter)
        w.bind("<Leave>", leave)
        w.bind("<Button-1>", click)

    m_seen = [False]
    import ohkey_panel                               # left click on the tray icon: the home panel
    panel = ohkey_panel.Panel(root, panel_app())

    def poll():
        try:
            while True:
                ohkey_panel.PANEL.get_nowait()
                panel.toggle()
        except queue.Empty:
            pass
        except Exception:
            traceback.print_exc()
        try:
            while True:
                m = BUBBLE.get_nowait()
                m_seen[0] = True
                title.config(text=m.get("title") or "")
                body.config(text=m["body"])
                foot.config(text=m.get("foot") or "")
                for w, on in ((title, m.get("title")), (foot, m.get("foot"))):
                    if on and not w.winfo_ismapped():
                        w.pack(fill="x", anchor="w", before=body if w is title else None)
                    elif not on:
                        w.pack_forget()
                st["undo"] = bool(m.get("undo"))
                st["action"] = m.get("action")
                win.update_idletasks()
                sw, sh = win.winfo_screenwidth(), win.winfo_screenheight()
                ww, wh = win.winfo_reqwidth(), win.winfo_reqheight()
                pos = m["pos"]
                if pos == "tray":
                    pos = (sw - ww - 12, sh - wh - 56)
                x, y = pos
                try:
                    l, t, r, b = monitor_rect(x, y) or (0, 0, sw, sh)   # the display the cursor is on
                except Exception:
                    l, t, r, b = 0, 0, sw, sh
                x = max(l, min(x, r - ww - 4))
                if y + wh > b - 8:
                    y -= wh + 34                     # no room below the line: show it above
                y = max(t, y)
                win.geometry(f"+{x}+{y}" if x >= 0 and y >= 0 else f"{ww}x{wh}{x:+d}{y:+d}")
                win.deiconify()
                win.lift()
                restart_timer(m.get("ms", 2500))
        except queue.Empty:
            pass
        # quick while popups are coming (a fix shows at once), slow when nothing happened for 5 s:
        # waking 20x a second all day cost CPU for nothing
        st["busy"] = time.time() if m_seen[0] else st.get("busy", 0)
        m_seen[0] = False
        root.after(50 if time.time() - st.get("busy", 0) < 5 else 250, poll)
    poll()
    root.mainloop()


def head_line(_=None):
    """what Oh!Key is doing right now (top of the tray menu and of the panel)"""
    if S.mode == "Off":
        return tr("Oh!Key: not fixing")
    return tr("Oh!Key: Auto") if S.mode == "Auto" else tr("Oh!Key: Manual")      # what each mode does: the line
                                                                                  # under the panel's switch


def panel_app():
    """what the left-click panel (ohkey_panel) may read and do; actions go through the worker queue"""
    import ohkey_battery
    return {
        "tr": tr, "mode": lambda: S.mode, "head": head_line, "count": lambda: status_line(None),
        "pause": lambda: Q.put(("toggle",)),
        "manual": lambda: (S.last_mode if S.mode == "Off" else S.mode) == "Manual",
        "set_manual": lambda m: Q.put(("mode", "Manual" if m else "Auto")),
        "fixkey": lambda: hotkey_text(S.hot.get("FixKey")),
        "pinned": lambda: [t[:3] for t in ohkey_tools.pinned()],
        "status": lambda: [t[:3] for t in ohkey_tools.status_tools()],
        "active": lambda tid: tid == "awake" and __import__("ohkey_awake").works_now(),
        "battery_rows": ohkey_battery.summary, "battery_low": ohkey_battery.low_at, "battery_note": ohkey_battery.note_for, "battery_low_for": ohkey_battery.low_for,
        "battery_page": lambda: show_settings("battery"),
        "update": update_news, "check_update": check_soon, "do_update": lambda: do_update(S.icon, None),
        "macropad_state": lambda: __import__("ohkey_macropad").state()[0],
        "open_tool": lambda tid: Q.put(("open_tool", tid)),
        "tools": lambda: show_settings("tools"), "settings": lambda: show_settings(""),
    }


def popup_pos():
    if S.popup_style == "tray":
        return "tray"
    try:
        return caret_pos()
    except Exception:
        traceback.print_exc()
        return None


def note(text):
    """short message next to the text cursor (own box); Windows notification if that is not possible"""
    pos = popup_pos()
    if pos and BUBBLE_ON["ok"]:
        BUBBLE.put({"body": text, "pos": pos, "ms": 1800})
    else:
        tray_msg(text, 2.5)


def fixed_later(old, new, manual=False):
    try:
        cur = re.split(r"\s", S.buf.rstrip())[-1] if S.buf.strip() else ""
        if new and cur.startswith(new) and len(cur) > len(new):
            old, new = convert(cur), cur                # whole word now: l;ylfu -> สวัสดี, not l; -> สวั
        show_fixed(old, new, manual)
    except Exception:
        traceback.print_exc()


def show_notice(text):
    """a short message in the same place and style as the fix messages (Settings > Popups)"""
    pos = popup_pos() if S.popup_style != "windows" and BUBBLE_ON["ok"] else None
    if pos:
        title, _, rest = text.partition("\n")
        BUBBLE.put({"title": "Oh!Key  -  " + title, "body": rest, "pos": pos, "ms": 4000})
    else:
        tray_msg(text, 5.0)


def show_fixed(old, new, manual=False):
    """Box for each fix, so you can see it working; quick fixes in a row = one box"""
    now = time.time()
    if now - FIXMSG["t"] < 2.0:
        FIXMSG["n"] += 1
    else:
        FIXMSG["n"] = 1
    FIXMSG["t"] = now
    key = hotkey_text(S.hot["FixKey"])
    head = tr("Manual fix") if manual else tr("Automatic fix")
    if FIXMSG["n"] > 1:
        head += "  " + tr("({n} words in a row)", n=FIXMSG["n"])
    if S.popup_style == "windows" or not BUBBLE_ON["ok"]:
        tray_msg(f"{old} \u00bb {new}\n" + tr("[{key}] to undo.", key=key), 0, title=f"{APP} - {head}")
        return
    pos = popup_pos()
    if pos:
        BUBBLE.put({"title": "Oh!Key  -  " + head, "body": f"{old}  \u00bb  {new}",
                    "foot": tr("[{key}] or click here to undo", key=key), "pos": pos, "undo": True, "ms": 2500})
    else:
        tray_msg(f"{old} -> {new}\n" + tr("Wrong? {key} = undo", key=key), 5.0)


def worker():
    while True:
        job = Q.get()
        try:
            if job[0] == "log":
                write_log(*job[1:])
            elif job[0] == "selection":
                convert_selection()
            elif job[0] == "capture_done":
                finish_capture(job[1], job[2])
            elif job[0] == "undo_click":
                if S.last_auto:
                    manual_convert()
            elif job[0] == "open_battery":
                show_settings("battery")
            elif job[0] == "mode":
                set_mode(job[1])
            elif job[0] == "open_tool":
                if not ohkey_tools.open_tool(job[1]):
                    tray_msg(tr("Could not open the web browser.\nAddress: {url}", url=ohkey_tools.tool_url(job[1])), 6)
            elif job[0] == "test_popup":
                show_fixed("l;ylfu", "สวัสดี")
            elif job[0] == "note":
                note(job[1])
            elif job[0] == "fixed":                  # wait a moment: a fix while typing has only part of the word
                threading.Timer(0.8, fixed_later, args=tuple(job[1:])).start()
            elif job[0] == "hint":
                hint(job[1], job[2])
            elif job[0] == "learn":
                learn_word(job[1])
            elif job[0] == "learn_fix":
                learn_fix(job[1])
            elif job[0] == "toggle":
                set_mode(S.last_mode if S.mode == "Off" else "Off")
        except Exception:
            traceback.print_exc()


# ---------------- tray actions that need the hook logic (the rest: ohkey_tray.py) ----------------
def set_mode(m):
    S.mode, S.buf = m, ""
    if m != "Off":
        S.last_mode = m
        ini_set("LastMode", m)
    ini_set("Mode", m)
    refresh_tray()
    tray_msg(tr("Fixing is off\nPress {key} to switch it on again (or right-click the icon > Start fixing)", key=pause_text()) if m == "Off"
             else tr("Mode: {mode}", mode=tr(m)), 2.5)


def autostart_default():
    """first run: turn Start with Windows on (once). Later runs: keep the shortcut pointing at this folder
    (e.g. after moving the Oh!Key folder)."""
    try:
        in_temp = os.path.normcase(tempfile.gettempdir()) in os.path.normcase(BASE)   # run from inside a zip
        if ini_get("AutoStartSet", "0") != "1":
            if in_temp:
                return
            make_startup_link()
            ini_set("AutoStartSet", "1")
            if "--installed" in _sys.argv:
                i = _sys.argv.index("--installed")
                dl = _sys.argv[i + 1] if len(_sys.argv) > i + 1 else ""
                msgbox(tr("Oh!Key is installed and running.") + "\n\n" + tr("Installed in:\n{path}", path=BASE) + "\n\n"
                       + (tr("You can delete the downloaded file:\n{path}", path=dl) + "\n\n" if dl else "")
                       + tr("{key} = stop or start fixing (e.g. before passwords)", key=pause_text()) + "\n"
                       + tr("Tray icon (purple keyboard next to the clock) = settings, Open Oh!Key folder, Uninstall"))
            else:
                tray_msg(tr("Oh!Key is on and fixes words typed in the wrong language") + "\n" + tr("{key} = stop or start fixing (e.g. before passwords)", key=pause_text())
                         + "\n" + tr("Start with Windows is on (tray menu to change)"), 6)
        elif autostart_on() and not in_temp:
            make_startup_link()                   # refresh target in case the folder moved
        if S.icon:
            S.icon.update_menu()
    except Exception:
        traceback.print_exc()



# update: ohkey_update.py

def status_line(_):
    if S.count_day != date.today():
        return "Fixed today: 0"
    return tr("Fixed today: {n}", n=S.count) + ("  " + tr("(last {time})", time=S.last_fix) if S.last_fix else "")


# ---------------- one-file install (OhKey.exe downloaded on its own) ----------------
INSTALL_DIR = os.path.join(os.environ.get("LOCALAPPDATA", BASE), "Programs", "OhKey")
def bundled(rel):
    """a file packed inside OhKey.exe (PyInstaller --add-data)"""
    return os.path.join(getattr(_sys, "_MEIPASS", BASE), rel)


def self_install():
    """OhKey.exe run on its own (e.g. from Downloads, no dict folder next to it): copy itself to
    %LocalAppData%\\Programs\\OhKey with its word lists, add a Start Menu shortcut, start that copy.
    Returns True when this copy should exit. A folder from the zip (has dict\\) runs where it is."""
    if not (FROZEN and IS_WIN) or os.path.isdir(os.path.join(BASE, "dict")):
        return False
    if os.path.normcase(BASE) == os.path.normcase(INSTALL_DIR) or os.path.exists(os.path.join(BASE, "OhKey.ini")):
        return False                                            # already installed / set up here
    target = INSTALL_DIR
    while True:
        a = msgbox(tr("Install Oh!Key to this folder?") + f"\n\n{target}\n\n"
                   + tr("Yes  = install here (recommended)\nNo   = choose another folder\nCancel = don't install"), 0x23)                # Yes/No/Cancel + question icon
        if a == 6:                                              # Yes
            break
        if a == 7:                                              # No -> choose
            d = choose_folder("Choose where to install Oh!Key (a Oh!Key folder is made inside)", os.path.dirname(target))
            if d:
                target = d if os.path.basename(d).lower() == "ohkey" else os.path.join(d, "OhKey")
            continue
        return True                                             # Cancel: exit, change nothing
    try:
        os.makedirs(target, exist_ok=True)
        exe = os.path.join(target, "OhKey.exe")
        with open(_sys.executable, "rb") as src:
            _write(exe, src)                                   # renames a running old copy if needed
        src_root = bundled("")
        for root, _d, files in os.walk(src_root):
            rel_root = os.path.relpath(root, src_root)
            if rel_root != "." and not rel_root.startswith("dict"):
                continue                                       # only our data, not Python's own files
            for f in files:
                if rel_root == "." and not (f.endswith(".default") or f == "README.txt"):
                    continue
                dest = os.path.join(target, rel_root, f) if rel_root != "." else os.path.join(target, f)
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                shutil.copyfile(os.path.join(root, f), dest)
        make_shortcut(MENU_LNK, exe, "", target)
        spawn([exe, "--installed", _sys.executable], target)
        return True
    except Exception as e:
        traceback.print_exc()
        msgbox(tr("Could not install to {path}:", path=target) + f"\n{type(e).__name__}: {e}\n\n" + tr("Oh!Key will run from here instead."), 0x30)
        return False


def offer_put_back(parent=None):
    """a tool goes (turned off, or all of Oh!Key is removed): ask to undo what it changed in Windows itself.
    Only the network order outlives Oh!Key; everything else ends with it. Nothing changed = no question"""
    if not IS_WIN:
        return
    import ohkey_network
    if not ohkey_network.changed():
        return
    if msgbox(tr("Oh!Key changed which network this computer uses first.\n\nPut it back to how it was before?\n\n"
                 "Yes = put it back (Windows asks for permission)\nNo = keep it as it is now"), 0x24) != 6:
        return
    if not ohkey_network.put_back():
        msgbox(tr("Not changed: Windows needs a Yes to change it."), 0x30)


def offer_forget_cameras():
    """Camera Viewer is turned off, or all of Oh!Key is removed: ask whether its cameras and sign-in go too.
    Nothing kept = no question. The program it downloaded always goes"""
    import ohkey_camera
    if not ohkey_camera.READY or not os.path.isdir(ohkey_camera.DATA):
        return
    ohkey_camera.forget(cameras=ohkey_camera.has_data() and msgbox(
        tr("Camera Viewer: also remove your cameras and the sign-in from this computer?\n\n"
           "Yes = remove them\nNo = keep them for the next time"), 0x24) == 6)


def uninstall(icon, _):
    unins = os.path.join(BASE, "unins000.exe")
    if IS_WIN and os.path.exists(unins):        # installed with OhKey-Setup: use its uninstaller (Settings > Apps)
        spawn([unins], BASE)
        return
    if msgbox(tr("Uninstall Oh!Key?") + "\n\n" + tr("This removes the program, its word lists and settings\n({path})\nand the Start with Windows / Start Menu shortcuts.", path=BASE), 0x24) != 6:   # 6 = Yes
        return
    offer_put_back()
    offer_forget_cameras()
    autostart_disable()
    try:
        os.remove(MENU_LNK)
    except OSError:
        pass
    release_instance()
    delete_folder_after_exit(BASE)                # a running program cannot delete its own folder
    stop_listener()
    icon.stop()


def main():
    if "--settings" in _sys.argv:                 # Settings window only (opened from the tray menu)
        set_language(ini_get("Language", "en"), BASE)
        if not single_instance("OhKey_settings"):    # already open (double-click): bring that one to the front
            focus_window(f"{APP} - " + tr("Settings"))
            return
        if IS_WIN:
            set_app_id(app_ico())                    # taskbar: Oh!Key icon, not Python's
        import ohkey_settings
        ohkey_settings.run(_sys.modules[__name__])
        return
    if "--before-uninstall" in _sys.argv:            # started by the uninstaller, before it removes anything
        set_language(ini_get("Language", "en"), BASE)
        offer_put_back()
        offer_forget_cameras()
        return
    if "--camera" in _sys.argv:                      # Tools > Camera Viewer: a process of its own, ends with its window
        set_language(ini_get("Language", "en"), BASE)
        import ohkey_camera
        ohkey_camera.run(single_instance("OhKey_camera"))
        return
    if self_install():
        return
    for _ in range(20):                             # after an update the old copy may need a moment to exit
        if single_instance("OhKey_single_instance"):
            break
        if "--restarted" not in _sys.argv:
            _sys.stderr.write("already running -> exit\n")
            if "--autostart" not in _sys.argv:
                msgbox(tr("Oh!Key is already running.\nLook for the purple keyboard icon {where}.", where=tr(TRAY_WHERE)))
            return
        time.sleep(0.25)
    else:
        return
    if S.log_level >= 2:                             # "every word" is for a short test: it can hold passwords
        ini_set("LogLevel", "1")
        S.log_level = 1
    _sys.stderr.write(f"started OK v{VERSION} ({'exe' if FROZEN else 'pyw'})\n")
    if IS_WIN:                                       # notifications and windows say "Oh!Key", not "Python"
        set_app_id(app_ico())
    for f in os.listdir(BASE):                       # leftovers from an update of the running exe
        if f.lower().endswith(".old"):
            try:
                os.remove(os.path.join(BASE, f))
            except OSError:
                pass
    load_hotkeys()
    start_listener(on_keydown, on_mouse)
    threading.Thread(target=watch_thread, daemon=True).start()
    threading.Thread(target=worker, daemon=True).start()
    import ohkey_macropad                            # Tools > Macropad Setup: writes the keys on every plug-in
    ohkey_macropad.start(lambda: ohkey_tools.is_on("macropad"), lambda text: tray_msg(tr(text), 3))
    import ohkey_battery                             # Tools > Device batteries: levels in the menu, low warning
    ohkey_tools.register("battery", lambda: show_settings("battery"))   # its window lives in Settings
    if IS_WIN:
        ohkey_tools.register("mouse", lambda: show_settings("mouse"))
        ohkey_tools.register("awake", lambda: show_settings("awake"))   # Tools > Keep awake
        ohkey_tools.register("network", lambda: show_settings("network"))   # Tools > Network priority
        import ohkey_awake
        ohkey_awake.start(lambda text: tray_msg(tr(text), 3))   # Tools > Mouse buttons, also in Settings
    def battery_warning(t, urgent):
        text = tr(t[0], **t[1])
        if urgent and BUBBLE_ON["ok"]:              # almost empty: a box that stays until clicked, no focus taken
            BUBBLE.put({"title": "Oh!Key  -  " + tr("Device batteries"), "body": text,
                        "foot": tr("Click to see all batteries"), "pos": "tray", "ms": 0, "action": "open_battery"})
        tray_msg(text, 10)                           # also in Windows notifications, to find later
    ohkey_battery.start(lambda: ohkey_tools.is_on("battery"), battery_warning, lambda: S.in_game)

    def T(text):
        """menu text in the chosen language (looked up each time the menu opens)"""
        if "\t" in text:
            a, b = text.split("\t", 1)
            return lambda _: tr(a) + "\t" + b
        return lambda _: tr(text)

    def mode_item(m, label):
        return pystray.MenuItem(T(label), lambda i, _: set_mode(m), radio=True,
                                checked=lambda _: (S.last_mode if S.mode == "Off" else S.mode) == m)

    def log_item(n, label):
        return pystray.MenuItem(T(label), lambda i, _: set_log(n), checked=lambda _: S.log_level == n, radio=True)

    def on_quit(icon, _):
        stop_listener()
        icon.stop()

    def open_tool(path):
        def run(icon, _):
            if not ohkey_tools.open_tool(path):
                tray_msg(tr("Could not open the web browser.\nAddress: {url}", url=ohkey_tools.tool_url(path)), 6)
        return run

    def left_click(icon, _):
        """the home panel (pinned tools, batteries); Settings when the panel can't run (no Tk, Mac)"""
        if BUBBLE_ON["ok"]:
            __import__("ohkey_panel").PANEL.put("toggle")
        else:
            open_settings(icon, _)

    def toggle_manual(icon, _):
        set_mode("Auto" if (S.last_mode if S.mode == "Off" else S.mode) == "Manual" else "Manual")

    # v3.83+: what is used most on top, no submenus; Options / update source / uninstall live in Settings
    menu = pystray.Menu(
        pystray.MenuItem(head_line, about),
        pystray.MenuItem(status_line, None, enabled=False),
        pystray.MenuItem(lambda _: (tr("Start fixing") if S.mode == "Off" else tr("Stop fixing")) + f"\t{pause_text()}",
                         lambda i, _: Q.put(("toggle",))),
        pystray.MenuItem(lambda _: tr("Fix only when I press {key}", key=hotkey_text(S.hot.get("FixKey"))), toggle_manual,
                         checked=lambda _: (S.last_mode if S.mode == "Off" else S.mode) == "Manual"),
        pystray.MenuItem(T("Settings"), left_click, default=True, visible=False),   # left click = the home panel
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(T("Tools"), open_tools_page),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(update_label, lambda i, _: menu_update(i, show_notice)),
        pystray.MenuItem(T("Settings"), open_settings),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(T("Exit"), on_quit),
    )
    S.icon = pystray.Icon("OhKey", make_icon(S.mode), tooltip(), menu)

    def setup(icon):
        icon.visible = True
        if version_changed_msg():
            pass
        elif "--restarted" in _sys.argv:
            tray_msg(tr("Restarted - v{v}", v=VERSION), 3)
        elif "--autostart" not in _sys.argv and ini_get("AutoStartSet", "0") == "1":
            tray_msg(tr("Running - {mode} mode", mode=tr(S.mode)), 2.5)     # opened by hand; silent when Windows starts it
        threading.Thread(target=update_watch, args=(show_notice,), daemon=True).start()
        start_bubble()
        threading.Thread(target=autostart_default, daemon=True).start()

    S.icon.run(setup=setup)


if __name__ == "__main__":
    main()
