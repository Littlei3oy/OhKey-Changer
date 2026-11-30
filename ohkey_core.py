"""Oh!Key core: version, folders, settings file (OhKey.ini), word lists and the shared state S.
No keyboard, no tray, no windows - every other module builds on this one."""
import os as _os
import sys as _sys

FROZEN = bool(getattr(_sys, "frozen", False))          # running as OhKey.exe (PyInstaller)
BASE = _os.path.dirname(_sys.executable if FROZEN else _os.path.abspath(__file__))
if FROZEN and _sys.platform == "darwin":       # Oh!Key.app: keep settings outside the app bundle
    BASE = _os.path.expanduser("~/Library/Application Support/OhKey")
    _os.makedirs(BASE, exist_ok=True)
if FROZEN:
    # word lists packed in OhKey.exe / Oh!Key.app -> copied next to it when missing or changed (first run,
    # after an update, or after OhKey-Setup put only OhKey.exe there)
    _src = getattr(_sys, "_MEIPASS", "")
    for _root, _dirs, _files in _os.walk(_src):
        _rel = _os.path.relpath(_root, _src)
        if _rel != "." and not _rel.startswith("dict"):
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
            except OSError:
                pass
LOG_DIR = _os.path.join(BASE, "logs")
_os.makedirs(LOG_DIR, exist_ok=True)
# pythonw has no console -> errors would vanish; write them to logs/error.txt instead
if "pythonw" in _sys.executable.lower() or _sys.stderr is None or FROZEN:
    _sys.stderr = open(_os.path.join(LOG_DIR, "error.txt"), "a", encoding="utf-8", buffering=1)
    _sys.stderr.write(f"\n--- start {__import__('datetime').datetime.now():%Y-%m-%d %H:%M:%S} ({_sys.executable}) ---\n")

import os
import re
import shutil
import traceback
from bisect import bisect_left
from datetime import datetime, date

from ohkey_lang import tr, set_language, LANGUAGES  # noqa: E402  (interface languages: lang/*.json)

VERSION = "3.54"
APP = f"Oh!Key v{VERSION}"
INI = os.path.join(BASE, "OhKey.ini")
LOG_FILE = os.path.join(LOG_DIR, "OhKey.log")
REINSTALL_HOOK_MIN = 10      # re-install the keyboard hook every N minutes (Windows can silently drop it)

# ---------------- moving over from ThaiFix (the old name, up to v2.15) ----------------
OLD_STARTUP_LNK = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup\ThaiFix.lnk")



def _find_old_thaifix():
    """folder of an old ThaiFix install: this folder, a ThaiFix folder next to it, the default install
    folder, or the one its Start-with-Windows shortcut points to"""
    cands = [BASE, os.path.join(os.path.dirname(BASE), "ThaiFix"),
             os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "ThaiFix")]
    try:
        raw = open(OLD_STARTUP_LNK, "rb").read()
        for txt in (raw.decode("utf-16-le", "ignore"), raw.decode("latin-1", "ignore")):
            for m in re.finditer(r"([A-Za-z]:\\[^\x00\"<>|?*]*?)\\ThaiFix\.(?:pyw|exe)", txt):
                cands.insert(0, m.group(1))
    except OSError:
        pass
    for d in cands:
        if d and os.path.exists(os.path.join(d, "ThaiFix.ini")):
            return d
    return None


def migrate_from_thaifix():
    """first run of Oh!Key: copy settings and word lists from ThaiFix (nothing is deleted there)"""
    if os.path.exists(os.path.join(BASE, "OhKey.ini")):
        return None
    old = _find_old_thaifix()
    if not old:
        return None
    try:
        with open(os.path.join(old, "ThaiFix.ini"), encoding="utf-8-sig") as f:
            ini = f.read().replace("Littlei3oy/ThaiFix", "Littlei3oy/OhKey-Changer")
        with open(os.path.join(BASE, "OhKey.ini"), "w", encoding="utf-8") as f:
            f.write(ini)
        for name in ("english_words.txt", "instant_words.txt", "ignore_words.txt"):
            src, dst = os.path.join(old, name), os.path.join(BASE, name)
            if os.path.exists(src) and (os.path.normcase(src) != os.path.normcase(dst)) and not os.path.exists(dst):
                shutil.copyfile(src, dst)
        _sys.stderr.write(f"settings moved from ThaiFix: {old}\n")
        return old
    except Exception:
        traceback.print_exc()
        return None


MIGRATED_FROM = migrate_from_thaifix()


# ---------------- config files (.default -> real file, so updates never overwrite your edits) ----------------
for _f in ("OhKey.ini", "english_words.txt", "instant_words.txt", "ignore_words.txt"):
    _p = os.path.join(BASE, _f)
    if not os.path.exists(_p) and os.path.exists(_p + ".default"):
        shutil.copyfile(_p + ".default", _p)


def ini_get(key, default):
    """value from OhKey.ini; a key that is missing there (added in a newer version) comes from OhKey.ini.default"""
    for path in (INI, INI + ".default"):
        try:
            with open(path, encoding="utf-8-sig") as f:
                m = re.search(rf"(?mi)^[ \t]*{key}[ \t]*=[ \t]*(.*?)[ \t]*$", f.read())   # never past the line end
            if m:
                return m.group(1)
        except OSError:
            pass
    return default


def ini_set(key, value):
    """change one value, keep comments/layout of the file"""
    try:
        with open(INI, encoding="utf-8-sig") as f:
            s = f.read()
    except OSError:
        s = "[General]\n"
    if re.search(rf"(?mi)^[ \t]*{key}[ \t]*=", s):
        s = re.sub(rf"(?mi)^([ \t]*{key}[ \t]*=).*$", lambda m: m.group(1) + str(value), s, count=1)
    else:
        s = s.rstrip("\n") + f"\n{key}={value}\n"
    with open(INI, "w", encoding="utf-8") as f:
        f.write(s)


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
    except OSError:
        pass
    return out


class S:   # shared state (buffer is only touched by the hook thread)
    mode = "Auto"
    log_level = 0
    excludes = set()
    eng = instant = ignore = set()
    en_dict = th_dict = set()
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
    update = None          # (version tuple, zip path) when a newer zip is found
    buf = ""
    lay = ""               # per character of buf: "t" typed on the Thai layout, "e" on English
    last_auto = ""
    pending_learn = ""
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
    S.excludes = {x.strip().lower() for x in ini_get("ExcludeApps", "").split(",") if x.strip()}
    S.skip_remote = ini_get("SkipRemoteWindows", "1") != "0"
    if S.skip_remote:                                  # the remote computer does the fixing, not this one
        S.excludes |= {"mstsc.exe", "anydesk.exe", "teamviewer.exe", "rustdesk.exe", "vmconnect.exe", "parsecd.exe"}
    S.eng = load_words(user_words_file("en"))         # (load_words joins BASE, but an absolute path wins)
    S.instant = load_words("instant_words.txt")
    S.ignore = load_words("ignore_words.txt")
    S.en_dict = load_words(os.path.join("dict", "en_words.txt"))
    S.th_dict = load_words(os.path.join("dict", "th_words.txt")) | load_words(user_words_file("th"))
    S.th_maxlen = max((len(w) for w in S.th_dict), default=1)
    S.en_sorted = sorted(S.en_dict | S.eng)
    S.th_sorted = sorted(S.th_dict)
    S.live = ini_get("LiveFix", "1") != "0"
    S.learn = ini_get("LearnFromUndo", "1") != "0"
    S.update_dir = ini_get("UpdateFolder", "")      # chosen by the user on first update (no fixed path)
    if S.update_dir.startswith("["):                  # v2.5-2.10 bug read the next [Section] as the folder
        S.update_dir = ""
    S.update_repo = ini_get("UpdateRepo", "").strip().strip("/")    # owner/repo on GitHub
    try:
        with open(INI, encoding="utf-8-sig") as f:
            own = f.read()
    except OSError:
        own = ""
    if not re.search(r"(?mi)^[ \t]*UpdateSource[ \t]*=", own) and S.update_dir:
        S.update_src = "folder"                          # you already chose a folder (v2.5-2.6): keep it
    else:
        S.update_src = ini_get("UpdateSource", "github" if S.update_repo else "folder").lower()




# Contact links shown in Settings > Help (empty = not shown yet). GitHub falls back to UpdateRepo.
GITHUB_URL = ""
DISCORD_URL = ""


def contact_links():
    gh = GITHUB_URL or (f"https://github.com/{S.update_repo}" if getattr(S, "update_repo", "") else "")
    return [(name, url) for name, url in (("GitHub", gh), ("Discord", DISCORD_URL)) if url]


# Word frequency (Zipf: 3 = rare, 5 = common, 7 = "the"): when a typed word is a word in BOTH languages,
