"""Oh!Key tool "Macropad keys": 12-key / 3-knob CH57x macropads (USB 1189:8842, model ch57x-1).
Some of these forget their keys when unplugged, so Oh!Key writes the keys again every time one is plugged in.
- tools/macropad-config.html (opens in Edge/Chrome, WebHID) is where the person chooses the keys; it saves
  config.yaml. Oh!Key reads that file (default: macropad/config.yaml next to Oh!Key, Settings > Tools can change it).
- Writing the keys: the chip's own protocol (0xFB device type, 0xFD key messages, 0xFE end of layer),
  as worked out by the open-source macropad tools (kamaaina/macropad_tool) and the owner's write_chip.py.
Only used while the tool is turned on in Settings > Tools. Windows only for now.
Uses ohkey_core only (no tray, no windows)."""
import os
import re
import socket
import subprocess
import sys
import threading
import time
import traceback
import webbrowser

from ohkey_core import BASE, ini_get, ini_set

VID, PID = 0x1189, 0x8842
PAGE = os.path.join(BASE, "tools", "macropad-config.html")
DEFAULT_CFG = os.path.join(BASE, "macropad", "config.yaml")
LOCK_PORT = 48842            # same port as the old stand-alone autoconfig.pyw: never two writers at once

try:
    import hid               # pip: hidapi
    import yaml              # pip: pyyaml
    READY = sys.platform == "win32"
except Exception:            # missing on a Python copy without them, or another OS: the tool is not shown
    hid = yaml = None
    READY = False

KEYS = {"0": 39, "1": 30, "2": 31, "3": 32, "4": 33, "5": 34, "6": 35, "7": 36, "8": 37, "9": 38, "a": 4, "b": 5, "c": 6,
        "d": 7, "e": 8, "f": 9, "g": 10, "h": 11, "i": 12, "j": 13, "k": 14, "l": 15, "m": 16, "n": 17, "o": 18, "p": 19,
        "q": 20, "r": 21, "s": 22, "t": 23, "u": 24, "v": 25, "w": 26, "x": 27, "y": 28, "z": 29, "enter": 40,
        "escape": 41, "backspace": 42, "tab": 43, "space": 44, "minus": 45, "equal": 46, "leftbracket": 47,
        "rightbracket": 48, "backslash": 49, "nonushash": 50, "semicolon": 51, "quote": 52, "grave": 53, "comma": 54,
        "dot": 55, "slash": 56, "capslock": 57, "f1": 58, "f2": 59, "f3": 60, "f4": 61, "f5": 62, "f6": 63, "f7": 64,
        "f8": 65, "f9": 66, "f10": 67, "f11": 68, "f12": 69, "printscreen": 70, "scrolllock": 71, "pause": 72,
        "insert": 73, "home": 74, "pageup": 75, "delete": 76, "end": 77, "pagedown": 78, "right": 79, "left": 80,
        "down": 81, "up": 82, "numlock": 83, "numpadslash": 84, "numpadasterisk": 85, "numpadminus": 86,
        "numpadplus": 87, "numpadenter": 88, "numpad1": 89, "numpad2": 90, "numpad3": 91, "numpad4": 92,
        "numpad5": 93, "numpad6": 94, "numpad7": 95, "numpad8": 96, "numpad9": 97, "numpad0": 98, "numpaddot": 99,
        "nonusbackslash": 100, "application": 101, "power": 102, "numpadequal": 103, "f13": 104, "f14": 105,
        "f15": 106, "f16": 107, "f17": 108, "f18": 109, "f19": 110, "f20": 111, "f21": 112, "f22": 113, "f23": 114,
        "f24": 115}
MEDIA = {"volumeup": 233, "volumedown": 234, "mute": 226, "play": 205, "next": 181, "prev": 182, "previous": 182,
         "stop": 183, "screenbrightnessup": 111, "screenbrightnessdown": 112, "calculator": 402, "screenlock": 414,
         "favorites": 386, "webpagehome": 547, "webpageback": 548, "webpageforward": 549}
MODS = {"ctrl": 1, "shift": 2, "alt": 4, "win": 8, "rctrl": 16, "rshift": 32, "ralt": 64, "rwin": 128}
BTN = {"left": 1, "right": 2, "middle": 4}

DEVICE_TYPE = [
    0x03, 0xfb, 0xfb, 0xfb, 0x1f, 0x02, 0x3c, 0xd0, 0x80, 0x00, 0xec, 0xcf, 0x80, 0x00,
    0xcc, 0xd2, 0x9b, 0x00, 0xf0, 0xcf, 0x80, 0x00, 0x3c, 0xd0, 0x80, 0x00, 0x56, 0x83,
    0xd2, 0x7b, 0xd0, 0x0d, 0x48, 0x00, 0x0c, 0xd0, 0x80, 0x00, 0xa8, 0x3d, 0x34, 0x02,
    0x48, 0xd0, 0x80, 0x00, 0x70, 0xf5, 0x1e, 0x62, 0x98, 0xda, 0x11, 0x62, 0x0c, 0x80,
    0x00, 0x00, 0x00, 0x82, 0x26, 0x02, 0xff, 0xff, 0xff,
]
END = [0x03, 0xfd, 0xfe, 0xff] + [0] * 61


def key_msg(spec, layer, pos):
    """one key or knob action from config.yaml -> the chip's 0xFD message(s).
    ~ / "numpad7" / "ctrl-shift-a,b" / "{delay(100)}a,b" / "volumeup" / "click(left)" / "wheel(1)" """
    spec = (spec or "").strip()
    delay = 0
    md = re.match(r"\{delay\((\d+)\)\}(.*)", spec)
    if md:
        delay, spec = int(md.group(1)), md.group(2)
    low = spec.lower()
    m = [0x03, 0xfd, pos, layer, 0x01, 0, 0, 0, 0, 0]
    mod, base = 0, low
    for name, bit in MODS.items():                       # ctrl-click(left)
        if base.startswith(name + "-") and "(" in base:
            mod |= bit
            base = base[len(name) + 1:]
    if low in MEDIA:
        v = MEDIA[low]
        m[4] = 0x02
        m += [(v >> 8) or 0x02, v & 0xff, v >> 8]
    elif base.startswith("click("):
        m[4] = 0x03
        m += [1, mod, sum(BTN[x] for x in base[6:-1].split("+") if x in BTN) or 1]
    elif base.startswith("wheel("):
        m[4] = 0x03
        m += [1, mod, 0]
        m += [0] * (16 - len(m))
        m[15] = 1 if int(base[6:-1]) > 0 else 0xff
    elif base.startswith(("move(", "drag(")):
        raise ValueError(f"this macropad can't do {spec}")
    else:
        seq = [x for x in low.split(",") if x] if low else []
        if len(seq) > 17:
            raise ValueError("a key can hold at most 17 presses")
        m.append(len(seq) or 1)
        if not seq:
            m += [0, 0]
        for chord in seq:
            mods, code = 0, 0
            for part in chord.split("-"):
                if part in MODS:
                    mods |= MODS[part]
                elif part in KEYS:
                    code = KEYS[part]
                elif part.startswith("<") and part.endswith(">"):
                    code = int(part[1:-1])
                else:
                    raise ValueError(f"unknown key '{part}'")
            m += [mods, code]
    m = (m + [0] * 65)[:65]
    out = [m]
    if delay and m[4] == 0x01:
        d = m[:]
        d[4], d[5], d[6] = 5, delay & 0xff, delay >> 8
        out.append(d)
    return out


def messages(cfg):
    """every message for one config, in order (no device needed: also used by the tests)"""
    out = [DEVICE_TYPE]
    for li, layer in enumerate(cfg["layers"], 1):
        pos = 1
        for row in layer["buttons"]:
            for k in row:
                out += key_msg(k, li, pos)
                pos += 1
        pos = 0x10
        for kn in layer.get("knobs") or []:
            for act in ("ccw", "press", "cw"):
                out += key_msg((kn or {}).get(act), li, pos)
                pos += 1
        out.append(END)
    return out


def config_path():
    return ini_get("MacropadConfig", "").strip() or DEFAULT_CFG


def load_cfg(path=None):
    with open(path or config_path(), encoding="utf-8") as f:
        return yaml.safe_load(f)


def find_path():
    for i in hid.enumerate(VID, PID):
        if i.get("usage_page") == 0xff00:           # the only interface that takes the setup messages
            return i["path"]
    return None


def write(path, cfg):
    msgs = messages(cfg)                             # build all first: a bad key never leaves the chip half done
    d = hid.device()
    d.open_path(path)
    try:
        d.write(msgs[0])
        time.sleep(0.05)
        while d.read(72, 200):
            pass
        for m in msgs[1:]:
            d.write(m)
            time.sleep(0.2 if m is END else 0.03)
    finally:
        d.close()


def status(text):
    ini_set("MacropadStatus", time.strftime("%d %b %H:%M  ") + text)


def apply_now():
    """write the keys now (Settings > Tools > Apply now); returns a message for the person"""
    if not READY:
        return "Macropad keys need Windows."
    path = find_path()
    if not path:
        return "No macropad found. Plug it in and try again."
    try:
        write(path, load_cfg())
    except FileNotFoundError:
        return "No key layout yet. Open the setup page, choose the keys and save."
    except Exception as e:
        return f"Could not set up the macropad: {e}"
    status("keys written")
    return "Macropad keys are set."


def watch(enabled, notify):
    """runs in Oh!Key's background: when a macropad is plugged in (or at start), write its keys.
    enabled() = is the tool turned on; notify(text) = short tray message."""
    lock = None
    last = None
    while True:
        try:
            if not enabled():
                last = None
                if lock:
                    lock.close()
                    lock = None
                time.sleep(3)
                continue
            if lock is None:
                lock = socket.socket()
                try:
                    lock.bind(("127.0.0.1", LOCK_PORT))
                except OSError:                     # the old stand-alone autoconfig is running: let it be
                    lock.close()
                    lock = None
                    status("another macropad program is running - Oh!Key waits for it to stop")
                    time.sleep(30)
                    continue
            path = find_path()
            if path and path != last:
                time.sleep(1.0)                      # let Windows finish setting the device up
                try:
                    write(path, load_cfg())
                    status("keys written")
                    notify("Macropad keys set.")
                except FileNotFoundError:
                    status("no key layout yet")
                except Exception as e:
                    status(f"error: {e}")
                    traceback.print_exc()
            last = path
        except Exception:
            traceback.print_exc()
            last = None
            time.sleep(5)
        time.sleep(2)


def start(enabled, notify):
    if READY:
        threading.Thread(target=watch, args=(enabled, notify), daemon=True).start()


def open_page():
    """the setup page needs Edge or Chrome (WebHID); Edge is on every Windows 10/11"""
    os.makedirs(os.path.dirname(DEFAULT_CFG), exist_ok=True)
    url = "file:///" + PAGE.replace("\\", "/")
    try:
        subprocess.Popen(["cmd", "/c", "start", "", "msedge", url], creationflags=0x08000000)
    except Exception:
        webbrowser.open(url)
