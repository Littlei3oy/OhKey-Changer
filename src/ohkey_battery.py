"""Tools > Device batteries: the core. It knows no brand: readers (battery_*.py) say which devices they can
read and give parts ("main", or "left" / "right" / "case"); this file merges them, keeps the history,
warns per part in 3 steps, and gives the Settings page and the tray menu what to show.

Add a brand = add one battery_<brand>.py with NAME, PUSH, read() (and start() if PUSH) and list it in READERS.
Nothing here writes to a device.
"""
import json
import os
import sys
import threading
import time

from ohkey_core import BASE, ini_get

READY = sys.platform == "win32"
EVERY = 60                      # seconds between checks
LEVELS = {}                     # device -> its saved state (see check)
_STATE = os.path.join(BASE, "battery.json")     # last level, last warning, last change of battery per device


def low_at():
    try:
        return max(5, min(50, int(ini_get("BatteryLowAt", "20"))))
    except ValueError:
        return 20


_WARN = os.path.join(BASE, "battery_warn.json")   # {device: level}; written only by Settings
_WARN_CACHE = {"mtime": None, "data": {}}


def own_levels():
    """per-device "warn me at" levels the person set (a device without one uses the general level)"""
    try:
        m = os.path.getmtime(_WARN)
        if m != _WARN_CACHE["mtime"]:
            with open(_WARN, encoding="utf-8") as f:
                _WARN_CACHE.update(mtime=m, data={k: int(v) for k, v in json.load(f).items()})
    except (OSError, ValueError, AttributeError):
        _WARN_CACHE.update(mtime=None, data={})
    return _WARN_CACHE["data"]


def low_for(name):
    return own_levels().get(name) or low_at()


def set_low_for(name, level):
    """level None = back to the general level"""
    d = dict(own_levels())
    if level:
        d[name] = int(level)
    else:
        d.pop(name, None)
    tmp = _WARN + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, _WARN)


def critical_at():
    """second warning level (the last one is always 5%)"""
    try:
        return max(5, min(low_at() - 1, int(ini_get("BatteryCriticalAt", "10"))))
    except ValueError:
        return 10


def hide_away():
    return ini_get("BatteryHideAway", "0") == "1"


def note_for(name):
    """a short reason when a reader could not get the full detail (e.g. Galaxy Buds held by another app)"""
    for r in READERS:
        f = getattr(r, "note", None)
        if f:
            try:
                n = f(name)
            except Exception:
                n = None
            if n:
                return n
    return None


def log(text):
    try:
        os.makedirs(os.path.join(BASE, "logs"), exist_ok=True)
        with open(os.path.join(BASE, "logs", "battery.txt"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    except OSError:
        pass



def readers():
    """the brand readers that load on this PC; one that fails to load is left out"""
    out = []
    for mod in ("battery_windows", "battery_logitech", "battery_galaxy", "battery_razer"):
        try:
            out.append(__import__(mod))
        except Exception as e:
            log("reader %s not loaded: %r" % (mod, e))
    return out


READERS = []
CONNECTED = set()               # devices Windows reported in the last check (push readers only try those)


_LAST = {}                      # last good copy: a half-written file never wipes the history


def _load():
    global _LAST
    try:
        with open(_STATE, encoding="utf-8") as f:
            st = json.load(f)
    except OSError:
        return json.loads(json.dumps(_LAST))
    except ValueError:
        log("battery.json could not be read; using the last good copy")
        return json.loads(json.dumps(_LAST))
    for name, d in st.items():                   # v3.79-v3.83 kept one level per device: make it the "main" part
        if "parts" not in d and "pct" in d:
            st[name] = {"seen": d.get("seen", 0), "parts": {"main": {
                "pct": d["pct"], "seen": d.get("seen", 0), "full_at": d.get("changed"),
                "warned": d.get("warned")}}}
    for d in st.values():                        # before v3.94 the first 100% ever seen counted as "just charged"
        for p in d.get("parts", {}).values():
            if p.get("full_at") and not p.get("full_seen"):
                p["full_at"] = None
    _LAST = st
    return json.loads(json.dumps(st))


def _save(st):
    """write a new file, then swap it in: Settings (another program) never reads half a file"""
    global _LAST
    tmp = _STATE + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
        os.replace(tmp, _STATE)
        _LAST = st
    except OSError:
        pass


def kind_of(name):
    """what the device is, from its name: mouse / keyboard / headphones / other (icon and group)"""
    n = name.lower()
    for k, words in (("headphones", ("bud", "head", "ear", "pods", "wh-", "wf-", "jbl", "audio", "speaker",
                                     "pill", "play2d", "moondrop", "kraken", "barracuda", "blackshark", "nari",
                                     "hammerhead", "arctis")),
                     ("mouse", ("mouse", "mx master", "mx anywhere", "trackball", "pebble", "viper", "deathadder",
                                "basilisk", "naga", "orochi", "cobra", "mamba", "atheris", "lancehead", "pro click")),
                     ("keyboard", ("keyboard", "keys", "kb", "blackwidow", "huntsman", "ornata", "deathstalker",
                                   "cynosa"))):
        if any(w in n for w in words):
            return k
    return "other"


def group_of(name):
    return "audio" if kind_of(name) == "headphones" else "input" if kind_of(name) in ("mouse", "keyboard") else "other"


def charges(name, d):
    """True only when known: headphones always charge; or Oh!Key saw the level climb while connected"""
    return kind_of(name) == "headphones" or bool(d.get("seen_charging"))


def steps(name=None):
    """warning levels, high to low: the device's level (or the general one), the urgent level, and 5%"""
    low = low_for(name) if name else low_at()
    return sorted({low, min(critical_at(), low - 1), 5}, reverse=True)


def days_left(p, now=None):
    """rough days until empty from how fast it went down since it was last full; None without 2 days of data"""
    now = now or time.time()
    at = p.get("full_at")
    if not at or now - at < 2 * 86400 or p["pct"] >= 100:
        return None
    per_day = (100 - p["pct"]) / ((now - at) / 86400)
    return max(0, int(p["pct"] / per_day)) if per_day > 0 else None


PART_NAMES = {"left": "left", "right": "right", "case": "case"}   # shown through tr()


def label(name, part):
    from ohkey_lang import tr
    return name if part == "main" else "%s (%s)" % (name, tr(PART_NAMES.get(part, part)))


def merge(found_lists):
    """[[{device, parts, part_seen?}], ...] in reader order -> {device: entry}; a later (brand) reader wins"""
    out = {}
    for lst in found_lists:
        for e in lst:
            out[e["device"]] = e
    return out


def check(notify, busy=lambda: False):
    """notify((text, kwargs), urgent) -- urgent = the last step, stays on screen.
    busy() true (a full-screen game): warnings wait until it is false."""
    st = _load()
    now = time.time()
    lists = []
    for r in READERS:
        try:
            got = r.read()
            if r.NAME == "windows":
                CONNECTED.clear()
                CONNECTED.update(e["device"] for e in got if e.get("connected", True))
            lists.append(got)
        except Exception as e:
            log("%s: %r" % (getattr(r, "NAME", r), e))
    for name, e in merge(lists).items():
        if not e.get("connected", True):
            continue                                 # gone: Windows only repeats its last level, keep ours
        d = st.setdefault(name, {"parts": {}})
        if set(e["parts"]) - {"main"}:
            d["parts"].pop("main", None)             # split parts known now: drop the single value
        d["seen"] = now
        if e.get("via"):
            d["via"] = e["via"]               # bluetooth / usb (receiver or cable)
        if e.get("charging"):
            d["seen_charging"] = True             # a reader that knows (Razer) said it is charging
        for part, pct in e["parts"].items():
            p = d["parts"].setdefault(part, {})
            old = p.get("pct")
            seen = e.get("part_seen", {}).get(part, now)
            if old is not None and pct > old and now - p.get("seen", 0) < EVERY * 3 and pct - old < 30:
                d["seen_charging"] = True            # climbing while connected = it charges
            if old is not None and pct >= 95 and old <= pct - 30:
                if p.get("full_at"):
                    p["last_lasted_days"] = int((now - p["full_at"]) // 86400)
                p["full_at"], p["full_seen"] = now, True
                p.pop("warned", None)
                log("%s: %s%% -> %s%% (full again)" % (label(name, part), old, pct))
            p.setdefault("full_at", None)            # 100% the first time it is seen says nothing about when: the
                                                     # batteries may be months old
            if pct != old:
                log("%s: %s%%" % (label(name, part), pct))
            p.update(pct=pct, seen=seen)
            hit = [s for s in steps(name) if pct <= s]
            if hit and (p.get("warned") or 101) > hit[-1]:
                p["due"] = hit[-1]
            if pct > max(steps(name)):
                p.pop("warned", None)
    if not busy():
        for name, d in st.items():
            for part, p in d.get("parts", {}).items():
                step = p.pop("due", None)
                if step is None or p.get("seen", 0) < now - 15 * 60:   # gone since: no warning from an old level
                    continue
                p["warned"] = step
                urgent = step == min(steps(name))
                who = label(name, part)
                if charges(name, d):
                    text = ("{name}: {pct}% left. Plug it in to charge.", {"name": who, "pct": p["pct"]})
                else:
                    left = days_left(p, now)
                    text = (("{name}: {pct}% left. About {n} days to go - charge it or change the batteries.",
                             {"name": who, "pct": p["pct"], "n": left}) if left is not None and not urgent else
                            ("{name}: {pct}% left. Charge it or change the batteries.", {"name": who, "pct": p["pct"]}))
                notify(text, urgent)
    _set_levels(st)
    _save(st)


def summary():
    """[(name, parts {part: (pct, seen)}, fresh, seconds since seen)], connected first, lowest first"""
    now = time.time()
    rows = []
    for name, d in list(LEVELS.items()):
        fresh = now - d.get("seen", 0) < EVERY * 3
        parts = {k: v for k, v in d["parts"].items() if "pct" in v}
        if parts and (fresh or not hide_away()):
            rows.append((name, parts, fresh, now - d.get("seen", now)))
    rows.sort(key=lambda r: (not r[2], min(p["pct"] for p in r[1].values())))
    return rows


def short(r):
    """one line for the tray menu: "Galaxy Buds Live  L 100 · R 99 · case 85" or "MX Master  15%"."""
    name, parts, fresh, ago = r
    low = fresh and any(p["pct"] <= low_for(name) for p in parts.values())
    if set(parts) == {"main"}:
        val = "%d%%" % parts["main"]["pct"]
    else:
        val = "  ".join("%s %d" % ({"left": "L", "right": "R", "case": "case"}.get(k, k), parts[k]["pct"])
                        for k in ("left", "right", "case") if k in parts)
    when = "" if fresh else ("  (%dh ago)" % (ago // 3600) if ago >= 3600 else "  (%dm ago)" % max(1, ago // 60))
    return "%s%s   %s%s" % ("\u26a0 " if low else "", name, val, when)


def _set_levels(st):
    """replace LEVELS in one step (the panel and the menu read it from other threads)"""
    global LEVELS
    LEVELS = {k: v for k, v in st.items() if v.get("parts")}


def reload():
    _set_levels(_load())


def watch(enabled, notify, busy):
    while True:
        try:
            if enabled():
                if not READERS:
                    READERS.extend(readers())
                for r in READERS:                        # every check: buds paired since are picked up too
                    if getattr(r, "PUSH", False):
                        r.KICK = KICK.set
                        r.start(lambda n: n in CONNECTED)
                check(notify, busy)
        except Exception as e:
            log("check: %r" % e)
        KICK.wait(EVERY)                             # a push reader (Galaxy Buds) wakes us as soon as levels change
        KICK.clear()


KICK = threading.Event()


def start(enabled, notify, busy=lambda: False):
    if READY:
        if not LEVELS:
            reload()
        threading.Thread(target=watch, args=(enabled, notify, busy), daemon=True).start()
