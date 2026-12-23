"""Oh!Key tool "Macropad Setup": CH57x macropads with the "fd" setup messages (USB 1189:8842 and 1189:8840, any size).
Some of these forget their keys when unplugged, so Oh!Key writes the keys again every time one is plugged in.
- tools/macropad-config.html is where the person chooses the keys. Oh!Key serves it on http://127.0.0.1 only
  (Edge/Chrome, WebHID); its Save button hands the layout to Oh!Key, which keeps it in macropad/config.yaml
  and writes it to the macropad at once. The person never picks or sees a file.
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

from ohkey_core import BASE, ini_get, ini_set, powershell, system_file

VID, PID = 0x1189, 0x8842
PIDS = (0x8842, 0x8840)        # same setup messages (the "fd" family); 8890 and 514c:* talk differently: page only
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
    return DEFAULT_CFG


def carry_over_v364():
    """v3.64 let people point Oh!Key at their own config.yaml (OhKey.ini MacropadConfig).
    From v3.65 Oh!Key keeps the layout itself: copy that file in once, so nobody loses their keys."""
    old = ini_get("MacropadConfig", "").strip()
    if old and os.path.exists(old) and not os.path.exists(DEFAULT_CFG):
        try:
            os.makedirs(os.path.dirname(DEFAULT_CFG), exist_ok=True)
            __import__("shutil").copyfile(old, DEFAULT_CFG)
        except OSError:
            traceback.print_exc()


def load_cfg(path=None):
    with open(path or config_path(), encoding="utf-8") as f:
        return yaml.safe_load(f)


_SEEN = {"v": None}


def find_path():
    devs = [i for pid in PIDS for i in hid.enumerate(VID, pid)]
    found = [(i.get("product_id"), i.get("usage_page"), i.get("interface_number"), i.get("path")) for i in devs]
    if found != _SEEN["v"]:
        _SEEN["v"] = found
        log("devices 1189:" + "/".join("%04x" % p for p in PIDS) + ": " +
            (", ".join(f"{p:04x} page {u:#06x} if {n}" for p, u, n, _ in found) if found else "none"))
    for i in devs:
        if i.get("usage_page") == 0xff00:           # the only interface that takes the setup messages
            return i["path"]
    return None


def write(path, cfg):
    msgs = messages(cfg)                             # build all first: a bad key never leaves the chip half done
    log(f"writing {len(msgs)} messages to {path!r}")
    with LOCK:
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


LOCK = threading.Lock()
LOG = os.path.join(BASE, "logs", "macropad.txt")
NAMES = {v: k for k, v in KEYS.items()}
NAMES_MEDIA = {v & 0xff: k for k, v in MEDIA.items()}


def log(text):
    """what the macropad tool did, so a problem can be found from the log alone (logs/macropad.txt, kept small)"""
    try:
        if os.path.exists(LOG) and os.path.getsize(LOG) > 200_000:
            os.replace(LOG, LOG + ".old")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    except OSError:
        pass


def _name(typ, k1, k2):
    if typ == 2:
        return NAMES_MEDIA.get(k1, f"media{k1:02x}")
    return NAMES.get(k2, "-" if k2 == 0 else f"key{k2:02x}")


def _read_cmd(layer):
    """ask the chip for the keys of one layer (0xFA), as write_chip.py does"""
    return [0x03, 0xfa, 12, 3, layer, 0x02, 0xe0, 0xcb, 0x80, 0x00, 0xa0, 0xcc, 0x80,
            0x00, 0x7c, 0xf2, 0x02, 0x69, 0x00, 0x00, 0x00, 0x00, 0x4d, 0x00, 0x2c, 0x02, 0xa0,
            0xcc, 0x80, 0x00, 0xe8, 0x00, 0x00, 0x00, 0xb9, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00,
            0x00, 0x90, 0xcc, 0x80, 0x00, 0x20, 0xcd, 0x80, 0x00, 0xc0, 0x84, 0x26, 0x02, 0xa0,
            0x62, 0x2f, 0x02, 0xc0, 0xcc, 0x80, 0x00, 0xc7, 0xb6, 0xc2]


def matches(path, cfg):
    """True = the 12 keys of layer 1 in the chip are the ones in cfg; False = they are not (the chip
    forgot them, e.g. it was unplugged and plugged in again quickly); None = the chip did not answer"""
    want = {}
    for m in messages(cfg):
        if m[1] == 0xfd and m[3] == 1 and 1 <= m[2] <= 12 and m[4] in (1, 2):
            want[m[2]] = (m[4], m[11], m[12])
    got = {}
    with LOCK:
        d = hid.device()
        d.open_path(path)
        try:
            while d.read(72, 50):
                pass
            d.write(_read_cmd(1))
            time.sleep(0.05)
            while True:
                r = d.read(72, 400)
                if not r:
                    break
                if len(r) > 12 and r[1] == 0xfa and r[3] == 1:
                    got[r[2]] = (r[4], r[11], r[12])
        finally:
            d.close()
    if not got:
        log("read back: the macropad did not answer")
        return None
    ok = all(got.get(pos) == v for pos, v in want.items())
    if not ok:
        log("read back layer 1: " + " ".join(f"{p}={_name(*got[p])}" for p in sorted(got)) +
            "  | wanted: " + " ".join(f"{p}={_name(*want[p])}" for p in sorted(want)))
    return ok


# ---- state for Settings > Tools (one line in OhKey.ini: MacropadState = <what>|<time>) ----
def set_state(what):
    ini_set("MacropadState", f"{what}|{time.strftime('%H:%M')}")


def state():
    """(what, time): set / unplugged / nolayout / busy / error:<text> / off"""
    v = ini_get("MacropadState", "")
    what, _, at = v.partition("|")
    return what or "off", at


def save_and_apply(text):
    """the setup page pressed Save: check the layout, keep it, write it to the macropad if it is plugged in.
    Returns (ok, message for the page, in the page's language: Thai)"""
    try:
        cfg = yaml.safe_load(text)
        messages(cfg)
        log("setup page saved a new layout")
    except Exception as e:
        return False, f"ผังปุ่มไม่ถูกต้อง: {e}"
    os.makedirs(os.path.dirname(DEFAULT_CFG), exist_ok=True)
    tmp = DEFAULT_CFG + ".new"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, DEFAULT_CFG)
    path = find_path() if READY else None
    if not path:
        set_state("unplugged")
        return True, "บันทึกแล้ว ✔ เสียบ macropad เมื่อไหร่ Oh!Key จะตั้งปุ่มให้เอง"
    try:
        write(path, cfg)
    except Exception as e:
        set_state("error:" + str(e))
        return False, f"บันทึกแล้ว แต่ส่งลงเครื่องไม่สำเร็จ: {e} (ลองถอดแล้วเสียบใหม่)"
    set_state("set")
    return True, "บันทึกแล้ว และตั้งปุ่มในเครื่องแล้ว ✔"


# ---- the setup page, served only to this computer (127.0.0.1) while the tool is on ----
PORT = 48843
SERVER = {"httpd": None}


def _server():
    import http.server

    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _ok_origin(self):
            # only our own page: other web sites can't send the X-OhKey header without a CORS answer we never give
            host = self.headers.get("Host", "")
            return host in (f"127.0.0.1:{PORT}",) and self.headers.get("X-OhKey") == "1"

        def _send(self, code, body, ctype):
            data = body.encode("utf-8") if isinstance(body, str) else body
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Frame-Options", "DENY")     # another web site must not show this page inside its own
            self.send_header("Content-Security-Policy", "frame-ancestors 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path in ("/", "/macropad"):
                if self.headers.get("Host", "") != f"127.0.0.1:{PORT}":
                    return self._send(403, "", "text/plain")
                with open(PAGE, "rb") as f:
                    return self._send(200, f.read(), "text/html; charset=utf-8")
            if self.path == "/config.yaml" and self._ok_origin():
                try:
                    with open(DEFAULT_CFG, encoding="utf-8") as f:
                        return self._send(200, f.read(), "text/plain; charset=utf-8")
                except OSError:
                    return self._send(404, "", "text/plain")
            self._send(404, "", "text/plain")

        def do_POST(self):
            if self.path != "/save" or not self._ok_origin():
                return self._send(403, "", "text/plain")
            n = int(self.headers.get("Content-Length") or 0)
            if not 0 <= n <= 200_000:
                return self._send(413, "", "text/plain")
            ok, msg = save_and_apply(self.rfile.read(n).decode("utf-8", "replace"))
            import json
            self._send(200, json.dumps({"ok": ok, "msg": msg}, ensure_ascii=False), "application/json")

    try:
        httpd = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H)
    except OSError:
        return None
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def page_url():
    return f"http://127.0.0.1:{PORT}/macropad"


# ---- the old stand-alone autoconfig (Startup shortcut "Macropad Autoconfig") ----
OLD_LNK = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup",
                       "Macropad Autoconfig.lnk")


def old_autoconfig():
    return sys.platform == "win32" and os.path.exists(OLD_LNK)


def _old_folder():
    try:
        out = subprocess.run([powershell(), "-NoProfile", "-Command",
                              "(New-Object -ComObject WScript.Shell).CreateShortcut($env:LNK).WorkingDirectory"],
                             env=dict(os.environ, LNK=OLD_LNK), capture_output=True, text=True, timeout=15,
                             creationflags=0x08000000)
        return out.stdout.strip()
    except Exception:
        return ""


def take_over_old():
    """Settings > Tools > "Remove the old one": keep its key layout, stop it, take it out of Startup"""
    folder = _old_folder()
    old_cfg = os.path.join(folder, "config.yaml") if folder else ""
    if old_cfg and os.path.exists(old_cfg) and not os.path.exists(DEFAULT_CFG):
        os.makedirs(os.path.dirname(DEFAULT_CFG), exist_ok=True)
        __import__("shutil").copyfile(old_cfg, DEFAULT_CFG)
    try:
        subprocess.run([powershell(), "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like '*autoconfig.pyw*' } | "
                        "ForEach-Object { Stop-Process -Id $_.ProcessId -Force }"],
                       capture_output=True, timeout=20, creationflags=0x08000000)
    except Exception:
        pass
    try:
        os.remove(OLD_LNK)
    except OSError:
        pass
    return not os.path.exists(OLD_LNK)


# ---- background: runs inside Oh!Key ----
def watch(enabled, notify):
    """while the tool is on: serve the setup page, and write the keys whenever a macropad is plugged in"""
    lock = None
    last = None
    next_check = 0.0
    while True:
        try:
            if not enabled():
                last = None
                if lock:
                    lock.close()
                    lock = None
                if SERVER["httpd"]:
                    SERVER["httpd"].shutdown()
                    SERVER["httpd"] = None
                time.sleep(2)
                continue
            if not SERVER["httpd"]:
                SERVER["httpd"] = _server()
            if lock is None:
                lock = socket.socket()
                try:
                    lock.bind(("127.0.0.1", LOCK_PORT))
                except OSError:                     # the old stand-alone autoconfig is still running
                    lock.close()
                    lock = None
                    set_state("busy")
                    time.sleep(10)
                    continue
            path = find_path()
            if path and not os.path.exists(DEFAULT_CFG):
                if state()[0] != "nolayout":
                    set_state("nolayout")
            elif path and (path != last or time.time() >= next_check):
                # plugged in, or time for a check: the chip forgets its keys when unplugged, and a quick
                # unplug/plug-in can happen between two looks, so read the keys back and write them if needed
                first = path != last
                if first:
                    time.sleep(1.0)                  # let Windows finish setting the device up
                cfg = load_cfg()
                same = None if first else matches(path, cfg)
                if not first and same is None:       # the chip does not answer reads: nothing to check
                    next_check = float("inf")
                elif same is not True:
                    for attempt in range(3):
                        write(path, cfg)
                        time.sleep(0.3)
                        same = matches(path, cfg)
                        if same is not False:        # True, or the chip does not answer reads: trust the write
                            break
                    log(f"{'plugged in' if first else 'check'}: keys written, read back = {same}")
                    if same is False:                # never write again and again: wait for the next plug-in
                        set_state("error:the macropad did not keep the keys")
                        next_check = float("inf")
                        last = path
                        time.sleep(1)
                        continue
                    set_state("set")
                    if first:
                        try:
                            numlock_for(cfg)
                        except Exception:
                            traceback.print_exc()
                        notify("Macropad keys set.")
                if next_check != float("inf") or first:
                    next_check = time.time() + 5
            elif not path and (last is not None or state()[0] in ("off", "busy")):
                set_state("unplugged" if os.path.exists(DEFAULT_CFG) else "nolayout")
            last = path
        except Exception:
            traceback.print_exc()
            last = None
            time.sleep(5)
        time.sleep(1)


def numlock_for(cfg):
    """keys set to numpad digits type nothing useful while NumLock is off (Windows often starts with it off):
    when the macropad is plugged in, or Oh!Key starts, and the layout uses them, turn NumLock on once.
    Only at those moments, so turning it off by hand later is respected."""
    uses = any(str(k or "").lower().replace(" ", "") in {f"numpad{d}" for d in "0123456789"} | {"numpaddot"}
               for layer in cfg.get("layers", []) for row in layer.get("buttons", []) for k in row)
    if not uses or sys.platform != "win32":
        return
    import ctypes
    u = ctypes.windll.user32
    if u.GetKeyState(0x90) & 1:
        return
    u.keybd_event(0x90, 0x45, 0x1, 0)                 # VK_NUMLOCK down (extended key)
    u.keybd_event(0x90, 0x45, 0x1 | 0x2, 0)           # up
    log("NumLock was off and the layout uses numpad keys: turned NumLock on")


def carry_over_old_autoconfig():
    """the old stand-alone autoconfig kept its layout next to itself: use it, so the setup page opens
    with the keys the person already had (nothing to redo, nothing to pick)"""
    if os.path.exists(DEFAULT_CFG) or not old_autoconfig():
        return
    folder = _old_folder()
    old_cfg = os.path.join(folder, "config.yaml") if folder else ""
    if old_cfg and os.path.exists(old_cfg):
        try:
            os.makedirs(os.path.dirname(DEFAULT_CFG), exist_ok=True)
            __import__("shutil").copyfile(old_cfg, DEFAULT_CFG)
        except OSError:
            traceback.print_exc()


def start(enabled, notify):
    if READY:
        carry_over_v364()
        threading.Thread(target=carry_over_old_autoconfig, daemon=True).start()
        threading.Thread(target=watch, args=(enabled, notify), daemon=True).start()


def open_page():
    """Edge (on every Windows 10/11) has WebHID; the page comes from Oh!Key itself"""
    try:
        subprocess.Popen([system_file("cmd.exe"), "/d", "/c", "start", "", "msedge", page_url()], creationflags=0x08000000,
                         cwd=system_file(""))
    except Exception:
        webbrowser.open(page_url())
