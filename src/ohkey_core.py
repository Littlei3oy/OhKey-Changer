"""Oh!Key core: version, folders, settings file (OhKey.ini), word lists and the shared state S.
No keyboard, no tray, no windows - every other module builds on this one."""
import os as _os
import sys as _sys

FROZEN = bool(getattr(_sys, "frozen", False))          # running as OhKey.exe (PyInstaller)
BASE = _os.path.dirname(_sys.executable if FROZEN else _os.path.dirname(_os.path.abspath(__file__)))   # app folder (src/ is inside it)
if FROZEN and _sys.platform == "darwin":       # Oh!Key.app: keep settings outside the app bundle
    BASE = _os.path.expanduser("~/Library/Application Support/OhKey")
    _os.makedirs(BASE, exist_ok=True)
if FROZEN:
    # word lists packed in OhKey.exe / Oh!Key.app -> copied next to it when missing or changed (first run,
    # after an update, or after OhKey-Setup put only OhKey.exe there)
    _src = getattr(_sys, "_MEIPASS", "")
    for _root, _dirs, _files in _os.walk(_src):
        _rel = _os.path.relpath(_root, _src)
        if _rel != "." and not _rel.startswith(("dict", "tools")):
            continue
        for _f in _files:
            if _rel == "." and not (_f.endswith(".default") or _f == "README.txt"):
                continue
            _dst = _os.path.join(BASE, _rel, _f) if _rel != "." else _os.path.join(BASE, _f)
            _from = _os.path.join(_root, _f)
            try:
                if _os.path.exists(_dst) and _os.path.getsize(_dst) == _os.path.getsize(_from):
                    continue
                _os.makedirs(_os.path.dirname(_dst), exist_ok=True)
                __import__("shutil").copyfile(_from, _dst)
            except OSError as _e:                    # word lists stay old: worth knowing
                _sys.stderr.write(f"could not copy {_f}: {_e}\n")
LOG_DIR = _os.path.join(BASE, "logs")
_os.makedirs(LOG_DIR, exist_ok=True)
# pythonw has no console -> errors would vanish; write them to logs/error.txt instead
if "pythonw" in _sys.executable.lower() or _sys.stderr is None or FROZEN:
    _sys.stderr = open(_os.path.join(LOG_DIR, "error.txt"), "a", encoding="utf-8", buffering=1)
    _sys.stderr.write(f"\n--- start {__import__('datetime').datetime.now():%Y-%m-%d %H:%M:%S} ({_sys.executable}) ---\n")

import os
import queue
import re
import shutil
import threading
import time as _time
import traceback
from bisect import bisect_left
from datetime import datetime, date

from ohkey_lang import tr, set_language, LANGUAGES  # noqa: E402  (interface languages: lang/*.json)

VERSION = "4.27"
APP = f"Oh!Key v{VERSION}"
INI = os.path.join(BASE, "OhKey.ini")
LOG_FILE = os.path.join(LOG_DIR, "OhKey.log")
REINSTALL_HOOK_MIN = 10      # re-install the keyboard hook every N minutes (Windows can silently drop it)

# ---------------- shared queues and how to start this copy again ----------------
Q = queue.Queue()            # work for the worker thread (logs, clipboard, popups...)
BUBBLE = queue.Queue()       # Oh!Key's own popup box (Windows)
BUBBLE_ON = {"ok": False}
_HERE = _os.path.dirname(_os.path.abspath(__file__))     # OhKey.exe: the unpacked bundle (data folders are there)
if not FROZEN:
    _HERE = _os.path.dirname(_HERE)                        # from source: the app folder, one up from src/
PYW = _sys.executable.replace("python.exe", "pythonw.exe")
SCRIPT = _sys.executable if FROZEN else os.path.join(_HERE, "OhKey.pyw")
LAUNCH = [_sys.executable] if FROZEN else [PYW, SCRIPT]        # how to start this same copy again



# ---------------- config files (.default -> real file, so updates never overwrite your edits) ----------------
def default_of(path):
    """X.default is next to X; run straight from the GitHub code it is in defaults/"""
    near = path + ".default"
    repo = os.path.join(os.path.dirname(path), "defaults", os.path.basename(near))
    return repo if not FROZEN and not os.path.exists(near) else near


for _f in ("OhKey.ini", "english_words.txt", "instant_words.txt", "ignore_words.txt"):
    _p = os.path.join(BASE, _f)
    if not os.path.exists(_p) and os.path.exists(default_of(_p)):
        shutil.copyfile(default_of(_p), _p)


def ini_get(key, default):
    """value from OhKey.ini; a key that is missing there (added in a newer version) comes from OhKey.ini.default"""
    for path in (INI, default_of(INI)):
        try:
            with open(path, encoding="utf-8-sig") as f:
                m = re.search(rf"(?mi)^[ \t]*{key}[ \t]*=[ \t]*(.*?)[ \t]*$", f.read())   # never past the line end
            if m:
                return m.group(1)
        except OSError:
            pass
    return default


class IniLock:
    """one writer at a time: Settings is a program of its own and writes the same file. Windows / macOS let go of the lock by
    themselves when a program ends. No lock after 8 seconds: go on without it (key presses never come here:
    the keyboard thread does not write settings). It was 2 until v4.25: a busy computer could lose a setting"""
    inside = threading.Lock()

    def __enter__(self):
        self.mine, self.f = self.inside.acquire(timeout=8), None
        end = _time.time() + 8
        try:
            self.f = open(INI + ".lock", "a+b")
        except OSError:
            return self
        while _time.time() < end:
            try:
                self.f.seek(0)
                if _sys.platform == "win32":
                    import msvcrt
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_NBLCK, 1)
                else:
                    import fcntl
                    fcntl.flock(self.f, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                _time.sleep(0.01)
        return self

    def __exit__(self, *_):
        if self.f:
            try:
                self.f.seek(0)
                if _sys.platform == "win32":
                    import msvcrt
                    msvcrt.locking(self.f.fileno(), msvcrt.LK_UNLCK, 1)
            except OSError:
                pass                                 # it was not ours (8 seconds were over)
            self.f.close()
        if self.mine:
            self.inside.release()


def _swap_in(path, text):
    """write the whole new file next to the old one, then swap: nobody ever reads half a file"""
    new = f"{path}.{os.getpid()}-{threading.get_ident()}.new"
    with open(new, "w", encoding="utf-8") as f:
        f.write(text)
    for _ in range(50):
        try:
            os.replace(new, path)
            return
        except PermissionError:                      # Windows: somebody is reading the old file at this moment
            _time.sleep(0.01)
    with open(path, "w", encoding="utf-8") as f:     # a program that never lets go: the old way
        f.write(text)
    try:
        os.remove(new)
    except OSError:
        pass


def ini_set(key, value):
    """change one value, keep comments/layout of the file"""
    with IniLock():
        _ini_set(key, value)


def _ini_set(key, value):
    try:
        for again in range(50, -1, -1):
            try:
                with open(INI, encoding="utf-8-sig") as f:
                    s = f.read()
                break
            except PermissionError:          # Windows: another program is swapping the file at this moment
                if not again:
                    raise
                _time.sleep(0.01)
    except FileNotFoundError:
        s = "[General]\n"
    except OSError as e:                     # exists but unreadable: do not overwrite the user's settings
        _sys.stderr.write(f"ini_set {key}: cannot read OhKey.ini: {e}\n")
        return
    if re.search(rf"(?mi)^[ \t]*{key}[ \t]*=", s):
        s = re.sub(rf"(?mi)^([ \t]*{key}[ \t]*=).*$", lambda m: m.group(1) + str(value), s, count=1)
    else:
        s = s.rstrip("\n") + f"\n{key}={value}\n"
    _swap_in(INI, s)


WORDS_DIR = os.path.join(BASE, "words")          # Settings > Words > My words: words/<language>.txt


def user_words_file(code):
    """the user's own real words for one language (they are never converted to the other layout).
    v3.41 and before kept English ones in english_words.txt: copied over once."""
    path = os.path.join(WORDS_DIR, code + ".txt")
    if not os.path.exists(path):
        try:
            os.makedirs(WORDS_DIR, exist_ok=True)
            old = os.path.join(BASE, "english_words.txt") if code == "en" else ""
            if old and os.path.exists(old):
                shutil.copyfile(old, path)
            else:
                with open(path, "w", encoding="utf-8") as f:
                    f.write("# My words - real words in this language; Oh!Key never changes them (one per line)\n")
        except OSError:
            traceback.print_exc()
    return path


def load_words(name):
    out = set()
    try:
        with open(os.path.join(BASE, name), encoding="utf-8-sig") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    out.add(line.lower())
    except FileNotFoundError:
        pass                                 # no own list yet: normal
    except OSError as e:
        _sys.stderr.write(f"cannot read {name}: {e}\n")
    return out


OWN_REPO = "Littlei3oy/OhKey-Changer"               # OhKey.exe updates from here and nowhere else (a fork changes this line)


def system_file(rel):
    r"""a program of Windows itself, by its full path. Never by name alone: Windows then looks in the folder Oh!Key was
    started from first, and a "powershell.exe" somebody got into Downloads would run instead of the real one"""
    import ctypes
    buf = ctypes.create_unicode_buffer(260)
    if not 0 < ctypes.windll.kernel32.GetSystemDirectoryW(buf, 260) < 260:
        raise OSError("Windows did not give its system folder")
    return os.path.join(buf.value, rel)


def powershell():
    return system_file(r"WindowsPowerShell\v1.0\powershell.exe")


class S:   # shared state (buffer is only touched by the hook thread)
    mode = "Auto"
    log_level = 0
    excludes = set()
    eng = instant = ignore = always = set()
    en_dict = th_dict = set()
    en_terms = th_short = th_short_after = th_stay = set()
    th_maxlen = 1
    en_sorted = th_sorted = []
    live = True
    mutex = None
    hot = {}
    capture = None         # name of the hotkey being changed (Hotkeys > Change...)
    legacy_caps = False
    block_caps = False
    show_fixes = True
    popup_style = "windows"
    test_seen = ""
    caps_hinted = False
    packet_thai = None
    skip_remote = True
    pause_fullscreen = True
    in_game = False
    update = None          # (version tuple, zip path) when a newer zip is found
    buf = ""
    lay = ""               # per character of buf: "t" typed on the Thai layout, "e" on English
    pair = ""              # "" = Thai <-> English; "ru", "uk", "ar", "he" = that language instead (ohkey_pairs.py)
    ime_busy = False
    ime_keys = []          # Korean: keys pressed while a fix is being typed, played back after it
    ime_open = False       # Korean: the last block is still being put together
    retired = False
    pair_words = set()     # My words in that language
    last_auto = ""
    pending_learn = ""
    forced_switch_tried = False
    at_start = True        # nothing stands before the first letter of S.buf. False after a click, another window, an arrow key ...:
                           # then the first letters may be the end of a word that is on screen already (v4.25)
    forgot = ""            # the last word typed before a click / another window / an arrow key, for the fix key (v4.26)
    forgot_win = typed_win = None    # the windows S.forgot and S.buf were typed in
    thai_word = False      # until the next space: Oh!Key made this word Thai, and nobody touched a language key since
    force_thai = False     # a word was just fixed into Thai but the app kept the English layout: type Thai for it
    fixed_in_run = False   # Oh!Key changed something since the last space (then the Thai is not all yours)     # undone word: learned only once you go on typing (not if you delete it or undo again)
    excluded = False
    fg_changed = False
    hook_tid = 0
    kb_hook = ms_hook = None
    count = 0
    count_day = date.today()
    last_fix = ""
    icon = None


def load_config():
    set_language(ini_get("Language", "en"), BASE)
    S.mode = ini_get("Mode", "Auto").capitalize()
    if S.mode not in ("Auto", "Manual", "Off"):
        S.mode = "Auto"
    try:
        S.log_level = int(ini_get("LogLevel", "0"))
    except ValueError:
        S.log_level = 0
    if FROZEN:                                         # "every word" can hold passwords and could be used to spy on somebody:
        S.log_level = min(S.log_level, 1)              # it exists only for developers who run the Python files
    S.excludes = {x.strip().lower() for x in ini_get("ExcludeApps", "").split(",") if x.strip()}
    S.skip_remote = ini_get("SkipRemoteWindows", "1") != "0"
    S.pause_fullscreen = ini_get("PauseFullscreen", "1") != "0"   # games in full screen: Oh!Key rests
    if S.skip_remote:                                  # the remote computer does the fixing, not this one
        S.excludes |= {"mstsc.exe", "anydesk.exe", "teamviewer.exe", "rustdesk.exe", "vmconnect.exe", "parsecd.exe"}
    S.eng = load_words(user_words_file("en"))         # (load_words joins BASE, but an absolute path wins)
    S.instant = load_words("instant_words.txt")
    S.ignore = load_words("ignore_words.txt")
    S.always = load_words("always_fix.txt")           # words you fixed by hand twice (Settings > Words)
    S.en_dict = set(load_words(os.path.join("dict", "en_words.txt")))
    S.en_terms = {w for w in load_words(os.path.join("dict", "en_terms.txt"))}      # csv, smtp: joined in ohkey_engine.add_terms
    short = load_words(os.path.join("dict", "th_short.txt"))
    S.th_short, S.th_short_after, S.th_stay = {w for w in short if w[-1] not in "*!"}, {w[:-1] for w in short if w[-1] == "*"}, {w[:-1] for w in short if w[-1] == "!"}
    S.th_dict = load_words(os.path.join("dict", "th_words.txt")) | load_words(user_words_file("th"))
    S.th_maxlen = max((len(w) for w in S.th_dict), default=1)
    import ohkey_pairs
    S.pair = ohkey_pairs.code_of(ini_get("LayoutPair", "th-en")) if _sys.platform == "win32" else ""
    S.retired = _sys.platform == "win32" and ini_get("LayoutPair", "") in ohkey_pairs.RETIRED
    S.pair_words = load_words(user_words_file(S.pair)) if S.pair else set()
    S.en_sorted = sorted(S.en_dict | S.eng)
    S.th_sorted = sorted(S.th_dict)
    S.live = ini_get("LiveFix", "1") != "0"
    S.learn = ini_get("LearnFromUndo", "1") != "0"
    S.update_repo = ini_get("UpdateRepo", "").strip().strip("/")    # owner/repo on GitHub
    if FROZEN:                                         # another program must not be able to send updates elsewhere by
        S.update_repo = OWN_REPO                       # editing OhKey.ini
    # UpdateSource=folder (until v4.22) also meant "do not ask the internet": that wish stays
    ask = ini_get("UpdateCheck", "")
    S.update_check = ask != "0" and not (ask == "" and ini_get("UpdateSource", "").lower() == "folder")




# Contact links shown in Settings > Help (empty = not shown yet). GitHub falls back to UpdateRepo.
GITHUB_URL = ""
DISCORD_URL = ""


def contact_links():
    gh = GITHUB_URL or (f"https://github.com/{S.update_repo}" if getattr(S, "update_repo", "") else "")
    return [(name, url) for name, url in (("GitHub", gh), ("Discord", DISCORD_URL)) if url]


# Word frequency (Zipf: 3 = rare, 5 = common, 7 = "the"): when a typed word is a word in BOTH languages,
