"""
Oh!Key v3.51 - fix text typed in the wrong keyboard layout (Thai Kedmanee <-> US English).
Silent tray app, same launch style as Power Logger:
double-click OhKey.pyw (first run installs pystray + pillow by itself).

Hotkeys
Hotkeys (defaults, same on Windows and macOS; change them in Settings > Hotkeys)
  Shift+Backspace       convert the word/phrase just typed      (Mac: Shift+Delete)
  Ctrl+Shift+Backspace  convert the selected text               (Mac: Control+Shift+Delete)
  Ctrl+Alt+Z            pause / resume, e.g. before a password  (Mac: Control+Option+Z)
  Right-click the icon  menu (Pause, modes, Settings...); left-click opens Settings
Auto mode: fixes while typing (as soon as a word clearly belongs to the other layout) and checks again on Space.
"""
import os
import sys as _sys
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
import urllib.parse
import urllib.request
import webbrowser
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
from ohkey_core import _sys, _os, _find_old_thaifix  # noqa: F401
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


# ---------------- work queue (log writing, clipboard, tray updates) ----------------
Q = queue.Queue()


def log(kind, before, after="", why=""):
    if S.log_level == 0 or (kind == "SKIP" and S.log_level < 2):
        return
    Q.put(("log", datetime.now(), kind, fg_exe(), before, after, why))


def counted(conv):
    if S.count_day != date.today():
        S.count_day, S.count = date.today(), 0
    S.count += 1
    S.last_fix = datetime.now().strftime("%H:%M")


def should_convert(w):
    """decide() plus the one check that needs the screen: never touch a password box"""
    if len(w) >= 2 and w.lower() not in S.ignore and password_field():
        Q.put(("hint", "password", tr("Password box: Oh!Key skips it\nIn a browser it can't tell - press {key} before typing a password.", key=pause_text())))
        return False, "password-field"
    return decide(w)


# ---------------- hook logic (runs in the hook thread; must stay fast) ----------------
def active():
    return S.mode != "Off" and not S.excluded


def lay_of(text):
    return ("t" if has_thai(text) else "e") * len(text)


def word_start():
    """index before the current word: after the last space, or where the keyboard language changed"""
    if len(S.lay) != len(S.buf):                       # resync after a trim or reset
        S.lay = (S.lay + lay_of(S.buf))[:len(S.buf)] if len(S.lay) < len(S.buf) else S.lay[:len(S.buf)]
    p = S.buf.rfind(" ")
    i = len(S.buf)
    while i - 1 > p and S.lay[i - 1] == S.lay[-1]:
        i -= 1
    return i - 1


def apply_fix(p, old, conv, keep_layout=False):
    """screen: delete the old text after position p (already typed), type conv; update buffer"""
    send_bs(len(old))
    send_text(conv)
    S.fixed_in_run = not conv.endswith((" ", "\n")) and conv != ""
    S.buf = (S.buf[:p + 1] + conv)[-200:]
    S.lay = (S.lay[:p + 1] + lay_of(conv))[-200:]
    if not keep_layout:
        switch_layout(has_thai(conv))
    counted(conv)
    if S.show_fixes:
        Q.put(("fixed", old, conv.strip()))


def thai_continued():
    """(thai, english keys, position) when the word being typed is Thai that went on with English-layout
    keys and the whole thing reads as Thai (แค + jl'lypgCpq = แค่สงสัยเฉยๆ); else ("", "", -1).
    Looks at everything since the last space, because ' and other keys can split it into "words"."""
    r = S.buf.rfind(" ")
    m = re.fullmatch(r"([\u0e00-\u0e7f]+)([\x21-\x7e]+)", S.buf[r + 1:])
    if not m or en_like(m.group(2)):
        return "", "", -1
    head, tail = m.groups()
    conv = convert(tail)
    whole = head + conv
    if has_thai(conv) and thai_valid(whole):        # Thai with no space before it: Thai is far more likely
        return head, tail, r + len(head)
    return "", "", -1


def auto_on_space(end=" "):
    """called when Space (end=" ") or Enter (end="") is pressed in Auto mode; True = key was handled:
    the fix is typed, then the space - or the Enter key - is sent after it"""
    p = word_start()
    word = S.buf[p + 1:]
    if not word:
        return False
    head, tail, q = thai_continued()
    if tail:                                     # แค + jl'lypgCpq: Thai, then the layout went English mid-word
        conv = convert(tail)
        log("AUTO", head + tail, head + conv, "thai-continued")
        apply_fix(q, tail, conv + end)
        S.last_auto = conv + end
        return True
    ok, why = should_convert(word)
    if ok and has_thai(word) and not en_like(convert(word)) and not short_thai_then_english(word, at_space=True) \
            and split_point(word, at_space=True) > 0:
        ok = False                                   # ไปเปิดexcel: Thai words + an English word -> fix only "excel"
    if not ok:
        k = split_point(word, at_space=True)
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
    Q.put(("hint", "fix", tr("Fixed: {old} -> {new}\nWrong? Press {key} to undo. Oh!Key will remember.", old=word, new=conv, key=hotkey_text(S.hot.get('FixKey')))))
    apply_fix(p, word, conv + end)
    S.last_auto = conv + end
    if not end:
        send_enter()        # Enter after the fix (Shift still held = Shift+Enter)
        S.buf, S.lay, S.last_auto = "", "", ""
    return True


def manual_convert():
    t = S.buf.rstrip()
    if not t:
        release_shift()
        send_bs(1)
        return
    words = t.split(" ")
    sc = has_thai(words[-1])
    i = len(words) - 1
    while i > 0 and words[i - 1] != "" and has_thai(words[i - 1]) == sc:   # same-language tail only
        i -= 1
    run = " ".join(words[i:])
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
    S.last_auto = ""
    release_shift()
    send_bs(len(seg))
    send_text(conv)
    S.buf = S.buf[:len(S.buf) - len(seg)] + conv
    S.lay = S.lay[:len(S.buf) - len(conv)] + lay_of(conv)
    switch_layout(has_thai(conv))
    counted(conv)
    if S.show_fixes:
        Q.put(("fixed", seg, conv.strip(), True))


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


def on_keydown(vk, alt, packet=None):
    """return True to block the key. packet = a character a remote-desktop app sent directly (VK_PACKET)"""
    if S.fg_changed:
        S.fg_changed, S.buf, S.last_auto = False, "", ""
    shift, ctrl = down(0x10), down(0x11)
    if vk in MODIFIERS and vk != 0x14:              # Caps Lock goes on: it has its own keys below
        return False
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
    if active() and combo == S.hot.get("SelectKey"):
        Q.put(("selection",))
        return True
    if active() and combo == S.hot.get("FixKey"):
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
        S.buf = "" if ctrl else S.buf[:-1]
        S.lay = "" if ctrl else S.lay[:len(S.buf)]   # keep the layout record in step with the text
        return False
    confirm_learn()
    if ctrl or alt or down(0x5B) or down(0x5C):
        S.buf = ""
        return False
    if vk == 0x0D and S.mode == "Auto" and not password_field() and auto_on_space(end=""):
        return True                                  # last word before Enter fixed (e.g. chat messages)
    if packet is not None:                           # remote desktop typed a character: take it as it is
        th_char = "\u0e00" <= packet <= "\u0e7f"
        ch = T2E.get(packet, packet) if th_char else packet
        if not (ch.isprintable() and len(ch) == 1 and (ch.isascii() or th_char)):
            S.buf, S.last_auto = "", ""
            return False
        S.packet_thai = th_char
    else:
        ch = vk_char(vk, shift)
        S.packet_thai = None
    if ch is None:                                   # arrows, Enter, Tab, numpad ... -> start over
        S.buf, S.last_auto = "", ""
        return False
    if ch == " ":
        S.fixed_in_run = False
    if ch == " " and S.mode == "Auto" and auto_on_space():
        return True
    if ch != " ":
        S.last_auto = ""
    th_now = S.packet_thai if S.packet_thai is not None else fg_is_thai()
    typed = E2T.get(ch, ch) if th_now else ch
    lay_now = "t" if th_now else "e"
    if ch != " " and S.mode == "Auto" and not password_field():
        word_start()                                 # sync S.lay
        p = S.buf.rfind(" ") if (not S.lay or S.lay[-1] != lay_now) else word_start()
        if S.lay and S.lay[-1] != lay_now:
            p = len(S.buf) - 1                       # keyboard language just changed: a new word starts
        prev = S.buf[p + 1:]
        word = prev + typed
        run = S.buf[S.buf.rfind(" ") + 1:] + typed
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


def on_mouse():
    """mouse click = the caret may have moved: start a new word"""
    S.buf, S.last_auto = "", ""


def watch_thread():
    """foreground window change -> reset; excluded apps; periodic hook re-install (self-heal)"""
    last_hwnd, last_reinstall, last_check = None, time.time(), time.time()
    watched = [INI] + [os.path.join(BASE, n) for n in ("instant_words.txt", "ignore_words.txt")] + \
        [os.path.join(WORDS_DIR, c + ".txt") for c in ("en", "th")]

    def stamps():
        return [os.path.getmtime(f) if os.path.exists(f) else 0 for f in watched]
    last_stamps = stamps()
    S.test_seen = ini_get("TestPopup", "")
    while True:
        try:
            now = stamps()
            if now != last_stamps:                   # Settings window saved something -> use it
                last_stamps = now
                old_mode = S.mode
                load_config()
                load_hotkeys()
                test = ini_get("TestPopup", "")
                if test and test != S.test_seen:          # Settings > Popup style > "Show it for real"
                    S.test_seen = test
                    Q.put(("test_popup",))
                if S.mode != "Off":
                    S.last_mode = S.mode
                if S.mode != old_mode:
                    S.buf = ""
                refresh_tray()
            h = fg_id()
            if h != last_hwnd:
                last_hwnd = h
                S.fg_changed = True
                S.excluded = fg_exe() in S.excludes or (S.skip_remote and is_remote_window(fg_title()))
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


HOTKEY_LABEL = {"PauseKey": "pause / resume", "FixKey": "fix / undo the last word", "SelectKey": "fix selected text"}


def finish_capture(name, combo):
    if not combo:
        tray_msg(tr("Hotkey not changed"), 2.5)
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
BUBBLE = queue.Queue()


BUBBLE_ON = {"ok": False}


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
        st["alpha"] = REST
        win.attributes("-alpha", REST)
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
        hide()
    for w in (win, box, title, body, foot):
        w.bind("<Enter>", enter)
        w.bind("<Leave>", leave)
        w.bind("<Button-1>", click)

    def poll():
        try:
            while True:
                m = BUBBLE.get_nowait()
                title.config(text=m.get("title") or "")
                body.config(text=m["body"])
                foot.config(text=m.get("foot") or "")
                for w, on in ((title, m.get("title")), (foot, m.get("foot"))):
                    if on and not w.winfo_ismapped():
                        w.pack(fill="x", anchor="w", before=body if w is title else None)
                    elif not on:
                        w.pack_forget()
                st["undo"] = bool(m.get("undo"))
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
        root.after(50, poll)
    poll()
    root.mainloop()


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
            elif job[0] == "toggle":
                set_mode(S.last_mode if S.mode == "Off" else "Off")
        except Exception:
            traceback.print_exc()


# ---------------- tray ----------------
COLORS = {"Auto": (30, 158, 74), "Manual": (224, 138, 0), "Off": (136, 136, 136)}


def make_icon(mode):
    """tray icon: teal/violet = Auto, green/blue = Manual, grey = paused (drawn in ohkey_icon.py)"""
    import ohkey_icon
    return ohkey_icon.draw_icon(64, mode)


def tooltip():
    return f"{APP} - " + (tr("Paused") if S.mode == "Off" else tr(S.mode)) + (f" [LOG {S.log_level}]" if S.log_level else "")


def refresh_tray():
    if S.icon:
        S.icon.icon = make_icon(S.mode)
        S.icon.title = tooltip()
        S.icon.update_menu()


NOTE = {"timer": None}


def tray_msg(text, secs=None, title=None):
    """Windows notification that hides itself after a few seconds (so nothing looks stuck).
    Default time grows with length: about 3 s for one line, up to 6 s."""
    if secs is None:
        secs = min(6.0, 2.5 + 0.03 * len(text))
    if IS_MAC:                                # macOS: Notification Center (hides by itself)
        threading.Thread(target=plat.notify, args=(text,), daemon=True).start()
        return
    why = notify_blocked() if BUBBLE_ON["ok"] else ""
    if why:                                   # Windows would hide it (Do not disturb, full screen...): own box instead
        BUBBLE.put({"title": title or APP, "body": text, "pos": "tray", "ms": int((secs or 4) * 1000)})
        if why == "Do not disturb is on":
            Q.put(("hint", "dnd", tr("Windows Do not disturb is on, so Oh!Key shows its own box.\n"
                                     "Popups: right-click the Oh!Key icon > Options > Popups not showing?")))
        return
    try:
        if not S.icon:
            return
        if NOTE["timer"]:
            NOTE["timer"].cancel()
        S.icon.remove_notification()          # a new message replaces the old one at once
        S.icon.notify(text, title or APP)
        if secs > 0:                              # 0 = leave it to Windows (never removed early)
            t = threading.Timer(secs, lambda: S.icon and S.icon.remove_notification())
            t.daemon = True
            NOTE["timer"] = t
            t.start()
    except Exception:
        traceback.print_exc()                 # tray message failed: keep the reason in logs/error.txt


def hint(key, text, secs=5):
    """a tip shown once ever per key (remembered in OhKey.ini as HintsShown)"""
    shown = {x for x in ini_get("HintsShown", "").split(",") if x}
    if key in shown:
        return
    shown.add(key)
    ini_set("HintsShown", ",".join(sorted(shown)))
    tray_msg(text, secs)


def set_mode(m):
    S.mode, S.buf = m, ""
    if m != "Off":
        S.last_mode = m
        ini_set("LastMode", m)
    ini_set("Mode", m)
    refresh_tray()
    tray_msg(tr("Paused\nPress {key} again to resume (or right-click the icon > Pause)", key=pause_text()) if m == "Off"
             else tr("Mode: {mode}", mode=tr(m)), 2.5)


def set_log(n):
    S.log_level = n
    ini_set("LogLevel", n)
    refresh_tray()


PYW = _sys.executable.replace("python.exe", "pythonw.exe")
SCRIPT = _sys.executable if FROZEN else os.path.abspath(__file__)
LAUNCH = [_sys.executable] if FROZEN else [PYW, SCRIPT]        # how to start this same copy again


def make_startup_link():
    autostart_enable(LAUNCH, BASE)


POPUP_HELP = """Fix popups not showing?

Usual cause: Windows "Do not disturb" is on
(the bell next to the clock shows a "z").

To fix it in Windows settings:
1. turn Do not disturb off
2. Turn on do not disturb automatically > untick everything

Other choices (right-click the icon > Settings > Popups):
•  Oh!Key box - Do not disturb can't hide it
•  No sound: Windows settings > Notifications > Oh!Key > sound off
•  No popups at all: untick "Show a popup for each fix"

Open Windows notification settings now?"""


def popup_help(icon, _):
    """own thread: a message box on the tray icon's thread blocks the tray (and can freeze the box)"""
    def run():
        try:
            if msgbox(tr(POPUP_HELP), 0x24 | 0x40000) == 6:   # Yes/No, always on top; changes no Oh!Key setting
                open_notification_settings()
        except Exception:
            traceback.print_exc()
    threading.Thread(target=run, daemon=True).start()


def open_notification_settings():
    try:
        os.startfile("ms-settings:notifications")
    except Exception:
        traceback.print_exc()


def toggle_show_fixes(icon, _):
    S.show_fixes = not S.show_fixes
    ini_set("ShowFixes", "1" if S.show_fixes else "0")
    tray_msg(tr("Fix popups on") if S.show_fixes else tr("Fix popups off\nTurn on again: right-click > Options"), 2.5)
    icon.update_menu()


def toggle_block_caps(icon, _):
    S.block_caps = not S.block_caps
    ini_set("BlockCapsLock", "1" if S.block_caps else "0")
    tray_msg(tr("Caps Lock disabled\nNeed capitals? Alt+CapsLock") if S.block_caps else tr("Caps Lock works normally"), 2.5)
    icon.update_menu()


def toggle_autostart(icon, _):
    if autostart_on():
        autostart_disable()
    else:
        make_startup_link()
    ini_set("AutoStartSet", "1")                # you chose yourself: never turn it back on by itself
    icon.update_menu()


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
                       + tr("{key} = pause (e.g. before passwords)", key=pause_text()) + "\n"
                       + tr("Tray icon (purple keyboard next to the clock) = settings, Open Oh!Key folder, Uninstall"))
            else:
                tray_msg(tr("Oh!Key is ON - fixes wrong-layout typing") + "\n" + tr("{key} = pause (e.g. before passwords)", key=pause_text())
                         + "\n" + tr("Start with Windows is on (tray menu to change)"), 6)
        elif autostart_on() and not in_temp:
            make_startup_link()                   # refresh target in case the folder moved
        if S.icon:
            S.icon.update_menu()
    except Exception:
        traceback.print_exc()


def delete_log(icon, _):
    for p in (LOG_FILE, LOG_FILE + ".old"):
        try:
            os.remove(p)
        except OSError:
            pass
    tray_msg(tr("Log deleted."))


SETTINGS_OPENED = {"t": 0.0}


def app_ico():
    """OhKey.ico next to the program (made from ohkey_icon.py); "" if it can't be written"""
    ico = os.path.join(BASE, "OhKey.ico")
    try:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ohkey_icon.py")
        if not os.path.exists(ico) or (os.path.exists(src) and os.path.getmtime(ico) < os.path.getmtime(src)):
            import ohkey_icon                        # (re)make it when missing or the drawing changed
            ohkey_icon.save_ico(ico)
    except Exception:
        traceback.print_exc()
        return ico if os.path.exists(ico) else ""
    return ico


def window_icon(tk_root):
    """every Tk window gets the Oh!Key icon instead of Tk's feather"""
    try:
        ico = app_ico()
        if ico and IS_WIN:
            tk_root.iconbitmap(default=ico)
    except Exception:
        traceback.print_exc()


def open_settings(icon=None, _=None):
    """the Settings window runs as its own process, so it can never freeze the tray or the keyboard hook.
    Only one at a time: a double-click (or a second click) brings the open window to the front."""
    if time.time() - SETTINGS_OPENED["t"] < 2.0:
        return                                       # the second click of a double-click
    SETTINGS_OPENED["t"] = time.time()
    if not focus_window(f"{APP} - " + tr("Settings")):
        spawn(LAUNCH + ["--settings"], BASE)


def about(icon, _):
    tray_msg(tr("Folder: {path}", path=BASE) + f"\n{tr('Mode')}: {tr(S.mode)}   Log: {S.log_level}   ({'exe' if FROZEN else 'Python ' + _sys.version.split()[0]})", 6)


# ---------------- update (GitHub Releases or a folder) - no manual close needed ----------------
UPDATE = {"busy": False}
PREV_DIR = os.path.join(BASE, "previous")      # copy of the version before the last update (for "Go back")


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v))


def vstr(t):
    return ".".join(map(str, t))


def pick_update_folder():
    """ask with the folder dialog; saved to OhKey.ini as UpdateFolder"""
    d = choose_folder("Folder where new OhKey-Changer_vX.Y.zip files are kept", S.update_dir or os.path.dirname(BASE))
    if not d:
        return False
    S.update_dir = os.path.normpath(d)
    ini_set("UpdateFolder", S.update_dir)
    S.update_src = "folder"
    ini_set("UpdateSource", "folder")
    return True


def change_update_folder(icon, _):
    def job():                                   # off the tray thread, so the menu never freezes
        if pick_update_folder():
            up = find_update()
            icon.update_menu()
            tray_msg(tr("Updates now come from folder:\n{path}", path=S.update_dir) + "\n"
                     + (tr("Found v{v} - Update > Update to v{v}", v=vstr(up[0])) if up else tr("No newer zip than v{v} there", v=VERSION)))
    threading.Thread(target=job, daemon=True).start()


def use_github(icon, _):
    if not S.update_repo:
        tray_msg(tr("Set UpdateRepo=owner/repo in OhKey.ini first"))
        return
    S.update_src = "github"
    ini_set("UpdateSource", "github")
    threading.Thread(target=lambda: (find_update(), icon.update_menu()), daemon=True).start()


def http_get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": f"OhKey/{VERSION}", "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def zip_kind_ok(name):
    """an update file of the right kind (regex match, group 1 = version), else None:
    OhKey.exe takes OhKey-Setup-vX.Y.exe (the installer - the standard way) or OhKey-Changer_vX.Y-exe.zip;
    the Python version takes OhKey-Changer_vX.Y.zip (has OhKey.pyw)."""
    name = name or ""
    if FROZEN and IS_WIN:      # one OhKey-Setup for all PCs; a portable zip only for this PC's bitness
        arch = "x64" if __import__("struct").calcsize("P") == 8 else "x86"
        return re.fullmatch(r"OhKey-Setup-v(\d+(?:\.\d+)*)\.exe", name, re.I) or \
            re.fullmatch(r"OhKey(?:-Changer)?_v(\d+(?:\.\d+)*)-exe(?:-%s)?\.zip" % arch, name, re.I)
    if FROZEN:                 # Oh!Key.app: update by downloading the new .dmg (no self-update yet)
        return None
    return re.fullmatch(r"OhKey(?:-Changer)?_v(\d+(?:\.\d+)*)\.zip", name, re.I)


def find_update():
    """newest version newer than this one -> (version tuple, zip path or URL); None if up to date"""
    best = None
    try:
        if S.update_src == "github" and S.update_repo:
            with http_get(f"https://api.github.com/repos/{S.update_repo}/releases/latest") as r:
                rel = json.load(r)
            ver = vtuple(rel.get("tag_name", "0"))
            assets = [a for a in rel.get("assets", []) if zip_kind_ok(a.get("name", ""))]
            asset = next((a for a in assets if a["name"].lower().endswith(".exe")), None) or (assets[0] if assets else None)
            if asset and ver > vtuple(VERSION):
                best = (ver, asset["browser_download_url"])
        elif S.update_dir:
            for f in os.listdir(S.update_dir):
                m = zip_kind_ok(f)
                if m and vtuple(m.group(1)) > vtuple(VERSION) and (not best or vtuple(m.group(1)) > best[0]
                                                                    or (vtuple(m.group(1)) == best[0] and f.lower().endswith(".exe"))):
                    best = (vtuple(m.group(1)), os.path.join(S.update_dir, f))
    except Exception as e:
        _sys.stderr.write(f"{datetime.now():%H:%M:%S} update check failed: {type(e).__name__}: {e}\n")
        return S.update            # keep last known result when offline
    S.update = best
    return best


def update_label(_):
    if UPDATE["busy"]:
        return "Updating..."
    return tr("Update to v{v} (restarts by itself)", v=vstr(S.update[0])) if S.update else tr("Check for updates")


def source_label(_):
    if S.update_src == "github" and S.update_repo:
        return tr("Source: GitHub {repo}", repo=S.update_repo)
    return tr("Source: folder {path}", path=S.update_dir or tr("(not set)"))


def _write(dest, data_src):
    """write a file; if it is in use (the running OhKey.exe) rename it to .old first - Windows allows that"""
    try:
        with open(dest, "wb") as out:
            shutil.copyfileobj(data_src, out)
    except PermissionError:
        old = dest + ".old"
        if os.path.exists(old):
            os.remove(old)
        os.replace(dest, old)
        with open(dest, "wb") as out:
            shutil.copyfileobj(data_src, out)


def apply_zip(path):
    """copy the program files from the zip into our folder; keep a copy of what was there in previous/"""
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        if not any(n.lower().endswith("ohkey.exe" if FROZEN and IS_WIN else ("ohkey.pyw", "ohkey.exe")) for n in names):
            raise ValueError("zip has no OhKey.exe" if FROZEN else "zip has no OhKey.pyw / OhKey.exe")
        shutil.rmtree(PREV_DIR, ignore_errors=True)
        for name in names:
            rel = name.split("/", 1)[1] if "/" in name else name      # strip the "OhKey/" folder
            dest = os.path.normpath(os.path.join(BASE, rel))
            if not os.path.normcase(dest).startswith(os.path.normcase(BASE) + os.sep):
                continue                                              # never write outside our folder
            if os.path.exists(dest):                                  # backup for "Go back"
                bk = os.path.join(PREV_DIR, rel)
                os.makedirs(os.path.dirname(bk), exist_ok=True)
                shutil.copy2(dest, bk)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with z.open(name) as src:
                _write(dest, src)


def _update_job(icon):
    UPDATE["busy"] = True
    icon.update_menu()
    try:
        if S.update_src != "github" and not S.update_dir:
            tray_msg(tr("Choose the folder that has the OhKey-Changer_vX.Y.zip files"))
            if not pick_update_folder():
                return
        up = find_update()
        if not up:
            tray_msg(tr("Up to date (v{v}).", v=VERSION) + f"\n{source_label(None)}")
            return
        src = up[1]
        if IS_MAC and FROZEN:                     # an .app cannot replace itself here: open the download page
            webbrowser.open(f"https://github.com/{S.update_repo}/releases/latest")
            tray_msg(tr("v{v} is out - download OhKey-mac.zip and replace Oh!Key in Applications", v=vstr(up[0])))
            return
        setup = src.lower().split("?")[0].endswith(".exe")
        if src.startswith("http"):
            tray_msg(tr("Downloading v{v}...", v=vstr(up[0])))
            tmp = os.path.join(tempfile.gettempdir(), (f"OhKey-Setup-v{vstr(up[0])}.exe" if setup else f"OhKey-Changer_v{vstr(up[0])}.zip"))
            with http_get(src, timeout=120) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f)
            src = tmp
        if setup:                                # the standard way: the installer updates us and starts us again
            _sys.stderr.write(f"updating to v{vstr(up[0])} with {src}\n")
            subprocess.Popen(f'cmd /c ping 127.0.0.1 -n 3 >nul & "{src}" /SILENT /SUPPRESSMSGBOXES /NORESTART', env=clean_env(),
                             shell=True, cwd=os.path.dirname(src), creationflags=0x08000000 | 0x00000008)
            release_instance()
            stop_listener()
            icon.stop()
            return
        apply_zip(src)
        _sys.stderr.write(f"updated to v{vstr(up[0])} from {up[1]} -> restarting\n")
        restart(icon)
    except Exception as e:
        traceback.print_exc()
        tray_msg(tr("Update failed: {err}\nSee logs\\error.txt", err=type(e).__name__))
    finally:
        UPDATE["busy"] = False
        try:
            icon.update_menu()
        except Exception:
            pass


def do_update(icon, _):
    if not UPDATE["busy"]:
        threading.Thread(target=_update_job, args=(icon,), daemon=True).start()


def go_back(icon, _):
    """restore the files saved before the last update, then restart"""
    if not os.path.isdir(PREV_DIR):
        tray_msg(tr("No previous version saved"))
        return
    try:
        for root, _d, files in os.walk(PREV_DIR):
            for f in files:
                srcp = os.path.join(root, f)
                dest = os.path.join(BASE, os.path.relpath(srcp, PREV_DIR))
                with open(srcp, "rb") as src:
                    _write(dest, src)
        shutil.rmtree(PREV_DIR, ignore_errors=True)
    except Exception as e:
        traceback.print_exc()
        tray_msg(tr("Go back failed: {err}", err=type(e).__name__))
        return
    restart(icon)


def whats_new(v):
    """first change lines of version v from README.txt (short, for the notification)"""
    try:
        with open(os.path.join(BASE, "README.txt"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        i = next(n for n, l in enumerate(lines) if l.startswith(f"v{v} ("))
        out = []
        for l in lines[i + 1:]:
            if not l.strip() or re.match(r"v\d", l):
                break
            if l.lstrip().startswith("- "):
                t = l.strip()[2:]
                out.append("- " + (t if len(t) <= 80 else t[:77].rstrip() + "..."))
        return "\n".join(out[:2])
    except Exception:
        return ""


def version_changed_msg():
    """after any update (in-app, or a new zip extracted over the old one) say so once; True if shown"""
    last = ini_get("LastVersion", "")
    if last == VERSION:
        return False
    ini_set("LastVersion", VERSION)
    if not last:                                      # first run, or updated from a version before v3.11
        if "--restarted" in _sys.argv:
            tray_msg(tr("Updated to v{v}", v=VERSION) + "\n" + whats_new(VERSION), 8)
            return True
        return False
    if vtuple(VERSION) > vtuple(last):
        msg = f"Updated: v{last} -> v{VERSION}"
        new = whats_new(VERSION)
        tray_msg(msg + ("\n" + new if new else "") + "\nFull list: README.txt", 8)
    else:
        tray_msg(tr("Went back: v{old} -> v{new}", old=last, new=VERSION), 4)
    return True


def restart(icon):
    release_instance()                             # let the new copy start
    spawn(LAUNCH + ["--restarted"], BASE)
    stop_listener()
    icon.stop()


def update_watch():
    """check at start and every 6 hours; once per new version ask "Update now?" (Yes = update right away)"""
    told = None
    for _ in range(60):                                  # the tray icon is needed to run the update
        if S.icon:
            break
        time.sleep(1)
    while True:
        up = find_update()
        if up and up[0] != told:
            told = up[0]
            if S.icon:
                S.icon.update_menu()
            if ini_get("UpdateAsked", "") != vstr(up[0]) and not UPDATE["busy"]:
                ini_set("UpdateAsked", vstr(up[0]))        # ask once per version; the tray menu keeps offering it
                if msgbox(tr("Oh!Key v{v} is out (you have v{cur}).", v=vstr(up[0]), cur=VERSION) + "\n\n"
                          + tr("Update now? It takes about half a minute and Oh!Key starts again by itself."),
                          0x24 | 0x40000) == 6:            # Yes/No, always on top
                    do_update(S.icon, None)
                    continue
            tray_msg(tr("New version v{v} available\nTray menu > Update", v=vstr(up[0])))
        time.sleep(6 * 3600)


# ---------------- report a wrong fix ----------------
def report_wrong_fix(icon, _):
    """collect the last UNDO / MANUAL rows from the log; open a pre-filled GitHub issue (you review it
    before sending) and also copy the report to the clipboard (to paste in LINE etc.)"""
    rows = []
    try:
        with open(LOG_FILE, encoding="utf-8-sig") as f:
            rows = [l.rstrip("\n").split("\t") for l in f if "\tUNDO\t" in l or "\tMANUAL\t" in l]
    except OSError:
        pass
    if not rows:
        tray_msg(tr("Nothing to report yet.\nSettings > Help & logs > Log: Conversions only, use Oh!Key, then report again."))
        return
    rows = rows[-15:]
    lines = [f"Oh!Key v{VERSION} - wrong fix report", "",
             "UNDO = auto fix was wrong (you pressed the fix key right after it). MANUAL = auto missed it.", "",
             "| time | type | app | typed | became |", "|---|---|---|---|---|"]
    for r in rows:
        r += [""] * 6
        lines.append(f"| {r[0][5:16]} | {r[1]} | {r[2]} | `{r[3]}` | `{r[4]}` |")
    lines += ["", "(Check this list before sending - delete any line you do not want to share.)"]
    body = "\n".join(lines)
    clip_set(body)
    if S.update_repo:
        url = (f"https://github.com/{S.update_repo}/issues/new?"
               + urllib.parse.urlencode({"title": f"Wrong fix report (v{VERSION})", "body": body[:6000]}))
        webbrowser.open(url)
        tray_msg(tr("Report opened in your browser - review it, then press Submit.\nAlso copied to clipboard."))
    else:
        tray_msg(tr("Report copied to clipboard - paste it to the developer."))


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


def uninstall(icon, _):
    unins = os.path.join(BASE, "unins000.exe")
    if IS_WIN and os.path.exists(unins):        # installed with OhKey-Setup: use its uninstaller (Settings > Apps)
        spawn([unins], BASE)
        return
    if msgbox(tr("Uninstall Oh!Key?") + "\n\n" + tr("This removes the program, its word lists and settings\n({path})\nand the Start with Windows / Start Menu shortcuts.", path=BASE), 0x24) != 6:   # 6 = Yes
        return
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
    _sys.stderr.write(f"started OK v{VERSION} ({'exe' if FROZEN else 'pyw'})\n")
    if IS_WIN:                                       # notifications and windows say "Oh!Key", not "Python"
        set_app_id(app_ico())
    if IS_WIN and other_running("ThaiFix_single_instance"):    # old ThaiFix still running: both would fix the same keys
        if "--autostart" in _sys.argv or msgbox(tr("ThaiFix (the old name of Oh!Key) is still running.\nClose it now? (Recommended - two copies would fight.)"), 0x24) == 6:
            kill_old_thaifix()
    if IS_WIN and os.path.exists(OLD_STARTUP_LNK):             # ThaiFix started with Windows -> Oh!Key does now instead
        try:
            os.remove(OLD_STARTUP_LNK)
            make_startup_link()
            ini_set("AutoStartSet", "1")
        except Exception:
            traceback.print_exc()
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

    menu = pystray.Menu(
        pystray.MenuItem(APP, about),
        pystray.MenuItem(lambda _: (tr("Paused - click to resume") if S.mode == "Off" else tr("Pause")) + f"\t{pause_text()}",
                         lambda i, _: Q.put(("toggle",)), checked=lambda _: S.mode == "Off"),
        pystray.MenuItem(status_line, None, enabled=False),
        pystray.Menu.SEPARATOR,
        mode_item("Auto", "Auto mode"),
        mode_item("Manual", "Manual mode"),
        pystray.MenuItem(T("Settings"), open_settings, default=True, visible=False),   # left click = Settings (harmless if clicked by mistake)
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(T("Options"), pystray.Menu(
            pystray.MenuItem(T(AUTOSTART_LABEL), toggle_autostart, checked=lambda _: autostart_on()),
            pystray.MenuItem(T("Show fix popups"), toggle_show_fixes, checked=lambda _: S.show_fixes),
            pystray.MenuItem(T("Popups not showing? (help)"), popup_help, visible=IS_WIN),
            pystray.MenuItem(T("Disable Caps Lock\tAlt+CapsLock"), toggle_block_caps,
                             checked=lambda _: S.block_caps, visible=IS_WIN),
        )),
        pystray.MenuItem(T("Settings..."), open_settings),
        pystray.MenuItem(T("Update"), pystray.Menu(
            pystray.MenuItem(update_label, do_update),
            pystray.MenuItem(source_label, None, enabled=False),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(T("Get updates from GitHub"), use_github,
                             checked=lambda _: S.update_src == "github", radio=True, enabled=lambda _: bool(S.update_repo)),
            pystray.MenuItem(T("Get updates from a folder..."), change_update_folder,
                             checked=lambda _: S.update_src != "github", radio=True),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(T("Go back to previous version"), go_back, enabled=lambda _: os.path.isdir(PREV_DIR)),
        )),
        pystray.MenuItem(T("Report a wrong fix..."), report_wrong_fix),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(T("Exit Oh!Key"), on_quit),
        pystray.MenuItem(T("Uninstall Oh!Key..."), uninstall, visible=FROZEN and IS_WIN),
    )
    S.icon = pystray.Icon("OhKey", make_icon(S.mode), tooltip(), menu)

    def setup(icon):
        icon.visible = True
        if MIGRATED_FROM:
            tray_msg(tr("ThaiFix is now Oh!Key\nYour settings and word lists were moved over."), 5)
        elif version_changed_msg():
            pass
        elif "--restarted" in _sys.argv:
            tray_msg(tr("Restarted - v{v}", v=VERSION), 3)
        elif "--autostart" not in _sys.argv and ini_get("AutoStartSet", "0") == "1":
            tray_msg(tr("Running - {mode} mode", mode=tr(S.mode)), 2.5)     # opened by hand; silent when Windows starts it
        threading.Thread(target=update_watch, daemon=True).start()
        start_bubble()
        threading.Thread(target=autostart_default, daemon=True).start()

    S.icon.run(setup=setup)


if __name__ == "__main__":
    main()
