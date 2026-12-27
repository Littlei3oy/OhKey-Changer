"""Oh!Key - macOS layer (EXPERIMENTAL: written without a Mac to test on).
Same names as ohkey_win.py. Uses a Quartz event tap to watch keys, posts its own key events,
reads/switches the input source with the Text Input Sources (TIS) API.

Needs (installed automatically on first run): pyobjc-framework-Quartz, pyobjc-framework-Cocoa.
The first time, macOS asks for permission: System Settings > Privacy & Security >
Accessibility AND Input Monitoring -> turn on Oh!Key (or Terminal / Python when run from a .pyw).
"""
import ctypes
import ctypes.util
import fcntl
import os
import plistlib
import subprocess
import sys as _sys
import threading
import traceback

import Quartz
from AppKit import NSWorkspace

IS_WIN, IS_MAC = False, True
APP = "Oh!Key"
AUTOSTART_LABEL = "Start at login"
TRAY_WHERE = "in the menu bar at the top of the screen"
ENGINE = {"keydown": lambda vk, alt, ch=None: False, "mouse": lambda: None}
OPT = {"read_injected": True}
T = {"tap": None, "loop": None, "flags": 0}
MAGIC = 0x0E4B1                              # marks key events we post ourselves (ignored by our tap)
SUPPORT_DIR = os.path.expanduser("~/Library/Application Support/OhKey")

# ---------------- macOS key codes -> the Windows virtual-key codes the shared engine uses ----------------
KC2VK = {0: 0x41, 11: 0x42, 8: 0x43, 2: 0x44, 14: 0x45, 3: 0x46, 5: 0x47, 4: 0x48, 34: 0x49, 38: 0x4A, 40: 0x4B,
         37: 0x4C, 46: 0x4D, 45: 0x4E, 31: 0x4F, 35: 0x50, 12: 0x51, 15: 0x52, 1: 0x53, 17: 0x54, 32: 0x55,
         9: 0x56, 13: 0x57, 7: 0x58, 16: 0x59, 6: 0x5A,
         29: 0x30, 18: 0x31, 19: 0x32, 20: 0x33, 21: 0x34, 23: 0x35, 22: 0x36, 26: 0x37, 28: 0x38, 25: 0x39,
         41: 0xBA, 24: 0xBB, 43: 0xBC, 27: 0xBD, 47: 0xBE, 44: 0xBF, 50: 0xC0, 33: 0xDB, 42: 0xDC, 30: 0xDD,
         39: 0xDE, 49: 0x20, 51: 0x08, 36: 0x0D, 76: 0x0D, 48: 0x09, 53: 0x1B, 57: 0x14,
         123: 0x25, 126: 0x26, 124: 0x27, 125: 0x28, 115: 0x24, 119: 0x23, 116: 0x21, 121: 0x22, 117: 0x2E,
         122: 0x70, 120: 0x71, 99: 0x72, 118: 0x73, 96: 0x74, 97: 0x75, 98: 0x76, 100: 0x77,
         101: 0x78, 109: 0x79, 103: 0x7A, 111: 0x7B}
SHIFT, CTRL, ALT, CMD, CAPS = (Quartz.kCGEventFlagMaskShift, Quartz.kCGEventFlagMaskControl,
                               Quartz.kCGEventFlagMaskAlternate, Quartz.kCGEventFlagMaskCommand,
                               Quartz.kCGEventFlagMaskAlphaShift)
VK_CHARS = {0x20: (" ", " "), 0xBA: (";", ":"), 0xBB: ("=", "+"), 0xBC: (",", "<"), 0xBD: ("-", "_"),
            0xBE: (".", ">"), 0xBF: ("/", "?"), 0xC0: ("`", "~"), 0xDB: ("[", "{"), 0xDC: ("\\", "|"),
            0xDD: ("]", "}"), 0xDE: ("'", '"')}
for _i, _s in enumerate(")!@#$%^&*("):
    VK_CHARS[0x30 + _i] = (str(_i), _s)
MODIFIERS = set()                            # on macOS modifier keys arrive as flagsChanged, never as keydown


def down(vk):
    f = T["flags"]
    return bool({0x10: f & SHIFT, 0x11: f & CTRL, 0x12: f & ALT, 0x5B: f & CMD, 0x5C: 0}.get(vk, 0))


def vk_char(vk, shift):
    if 0x41 <= vk <= 0x5A:
        caps = bool(T["flags"] & CAPS)
        c = chr(vk).lower()
        return c.upper() if shift != caps else c
    pair = VK_CHARS.get(vk)
    return pair[1 if shift else 0] if pair else None


# ---------------- posting our own key events ----------------
def _post(ev):
    Quartz.CGEventSetIntegerValueField(ev, Quartz.kCGEventSourceUserData, MAGIC)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)


def _key(kc, flags=None):
    for is_down in (True, False):
        ev = Quartz.CGEventCreateKeyboardEvent(None, kc, is_down)
        if flags is not None:
            Quartz.CGEventSetFlags(ev, flags)
        _post(ev)


def send_text(s):
    for ch in s:
        for is_down in (True, False):
            ev = Quartz.CGEventCreateKeyboardEvent(None, 0, is_down)
            Quartz.CGEventSetFlags(ev, 0)
            Quartz.CGEventKeyboardSetUnicodeString(ev, len(ch.encode("utf-16-le")) // 2, ch)
            _post(ev)


def send_bs(n):
    for _ in range(n):
        _key(51, 0)                          # delete (backspace), no modifiers


def send_enter():
    _key(36)                                 # keeps the current flags: Shift held = Shift+Return


def release_shift():
    pass                                     # our events carry their own flags (0)


def read_left(n):
    return None                                      # Windows only for now: the fix key needs the word it saw typed


def unselect_right():
    pass


def press_copy():
    _key(8, CMD)                             # Cmd+C


def press_paste():
    _key(9, CMD)                             # Cmd+V


# ---------------- input sources (Thai / English) via Carbon TIS ----------------
_carbon = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Carbon.framework/Carbon")
_cf = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
_vp = ctypes.c_void_p
for _n, _r, _a in (("TISCopyCurrentKeyboardInputSource", _vp, []), ("TISGetInputSourceProperty", _vp, [_vp, _vp]),
                   ("TISCreateInputSourceList", _vp, [_vp, ctypes.c_bool]), ("TISSelectInputSource", ctypes.c_int32, [_vp]),
                   ("IsSecureEventInputEnabled", ctypes.c_bool, [])):
    getattr(_carbon, _n).restype, getattr(_carbon, _n).argtypes = _r, _a
_cf.CFArrayGetCount.restype, _cf.CFArrayGetCount.argtypes = ctypes.c_long, [_vp]
_cf.CFArrayGetValueAtIndex.restype, _cf.CFArrayGetValueAtIndex.argtypes = _vp, [_vp, ctypes.c_long]
_cf.CFStringGetCString.restype, _cf.CFStringGetCString.argtypes = ctypes.c_bool, [_vp, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]
_cf.CFRelease.argtypes = [_vp]
_ID_KEY = _vp.in_dll(_carbon, "kTISPropertyInputSourceID")
_SELECTABLE_KEY = _vp.in_dll(_carbon, "kTISPropertyInputSourceIsSelectCapable")


def _cfstr(ref):
    if not ref:
        return ""
    buf = ctypes.create_string_buffer(512)
    return buf.value.decode("utf-8", "replace") if _cf.CFStringGetCString(ref, buf, 512, 0x08000100) else ""


def _source_id(src):
    return _cfstr(_carbon.TISGetInputSourceProperty(src, _ID_KEY))


def fg_is_thai():
    src = _carbon.TISCopyCurrentKeyboardInputSource()
    try:
        return "thai" in _source_id(src).lower()
    finally:
        if src:
            _cf.CFRelease(src)


def switch_layout(thai):
    """select the first enabled Thai (or non-Thai Latin) keyboard layout"""
    lst = _carbon.TISCreateInputSourceList(None, False)
    if not lst:
        return
    try:
        for i in range(_cf.CFArrayGetCount(lst)):
            src = _cf.CFArrayGetValueAtIndex(lst, i)
            sid = _source_id(src).lower()
            if not sid.startswith("com.apple.keylayout."):
                continue
            if ("thai" in sid) == bool(thai):
                _carbon.TISSelectInputSource(src)
                return
    finally:
        _cf.CFRelease(lst)


def password_field():
    """macOS turns on Secure Input in password fields (then no app can read the keys anyway)"""
    try:
        return bool(_carbon.IsSecureEventInputEnabled())
    except Exception:
        traceback.print_exc()
        return False


def fg_exe():
    try:
        app = NSWorkspace.sharedWorkspace().frontmostApplication()
        url = app.executableURL()
        return (url.lastPathComponent() if url else app.localizedName()).lower()
    except Exception:
        return ""


def fg_title():
    return ""                                # window titles need Screen Recording permission on macOS: skip


def fg_id():
    try:
        return NSWorkspace.sharedWorkspace().frontmostApplication().processIdentifier()
    except Exception:
        return 0


# ---------------- clipboard ----------------
_ENV = dict(os.environ, LANG="en_US.UTF-8")


def clip_get():
    try:
        return subprocess.run(["pbpaste"], capture_output=True, env=_ENV, timeout=5).stdout.decode("utf-8", "replace")
    except Exception:
        return None


def clip_set(s):
    try:
        subprocess.run(["pbcopy"], input=(s or "").encode("utf-8"), env=_ENV, timeout=5)
    except Exception:
        traceback.print_exc()


# ---------------- listener (Quartz event tap) ----------------
def _callback(proxy, etype, event, refcon):
    try:
        if etype in (Quartz.kCGEventTapDisabledByTimeout, Quartz.kCGEventTapDisabledByUserInput):
            Quartz.CGEventTapEnable(T["tap"], True)          # macOS switched us off: switch back on
            return event
        if Quartz.CGEventGetIntegerValueField(event, Quartz.kCGEventSourceUserData) == MAGIC:
            return event                                       # our own typing
        T["flags"] = Quartz.CGEventGetFlags(event)
        if etype == Quartz.kCGEventKeyDown:
            kc = Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventKeycode)
            if ENGINE["keydown"](KC2VK.get(kc, 0xFF), bool(T["flags"] & ALT)):
                return None                                    # blocked (handled by Oh!Key)
        elif etype == Quartz.kCGEventFlagsChanged:
            kc = Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventKeycode)
            if kc == 57 and T["flags"] & (CTRL | SHIFT):      # Ctrl/Shift + Caps Lock combos
                ENGINE["keydown"](0x14, False)
        elif etype in (Quartz.kCGEventLeftMouseDown, Quartz.kCGEventRightMouseDown, Quartz.kCGEventOtherMouseDown):
            ENGINE["mouse"]()
    except Exception:
        traceback.print_exc()
    return event


def _listen():
    mask = 0
    for t in (Quartz.kCGEventKeyDown, Quartz.kCGEventFlagsChanged, Quartz.kCGEventLeftMouseDown,
              Quartz.kCGEventRightMouseDown, Quartz.kCGEventOtherMouseDown):
        mask |= Quartz.CGEventMaskBit(t)
    tap = Quartz.CGEventTapCreate(Quartz.kCGSessionEventTap, Quartz.kCGHeadInsertEventTap,
                                  Quartz.kCGEventTapOptionDefault, mask, _callback, None)
    if not tap:
        msgbox("Oh!Key needs permission to read the keyboard.\n\n"
               "System Settings > Privacy & Security >\n"
               "  - Accessibility: turn on Oh!Key\n"
               "  - Input Monitoring: turn on Oh!Key\n\n"
               "(When run from OhKey.pyw, allow Terminal or Python instead.)\n"
               "Then quit and open Oh!Key again.", 0x30)
        subprocess.run(["open", "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"])
        return
    T["tap"] = tap
    src = Quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
    T["loop"] = Quartz.CFRunLoopGetCurrent()
    Quartz.CFRunLoopAddSource(T["loop"], src, Quartz.kCFRunLoopCommonModes)
    Quartz.CGEventTapEnable(tap, True)
    Quartz.CFRunLoopRun()


def start_listener(keydown, mouse):
    ENGINE["keydown"], ENGINE["mouse"] = keydown, mouse
    threading.Thread(target=_listen, daemon=True).start()


def request_reinstall():
    if T["tap"] and not Quartz.CGEventTapIsEnabled(T["tap"]):
        Quartz.CGEventTapEnable(T["tap"], True)


def hook_check():
    """macOS turns the event tap off when it answers too slowly: turn it back on ("" = all fine)"""
    if T["tap"] and not Quartz.CGEventTapIsEnabled(T["tap"]):
        Quartz.CGEventTapEnable(T["tap"], True)
        return "event tap was off - turned back on"
    return ""


def stop_listener():
    if T["loop"]:
        Quartz.CFRunLoopStop(T["loop"])


# ---------------- single instance (lock file) ----------------
_LOCKS = {}


def _lock(name):
    os.makedirs(SUPPORT_DIR, exist_ok=True)
    fd = open(os.path.join(SUPPORT_DIR, name + ".lock"), "w")
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fd
    except OSError:
        fd.close()
        return None


def single_instance(name):
    fd = _lock(name)
    if fd:
        _LOCKS[name] = fd
    return bool(fd)


def release_instance():
    for fd in _LOCKS.values():
        try:
            fd.close()
        except OSError:
            pass
    _LOCKS.clear()


def other_running(name):
    fd = _lock(name)
    if fd:
        fd.close()
    return not fd




# ---------------- dialogs, files, login item ----------------
def _osa(script):
    return subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=600)


def _q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"') + '"'


def msgbox(text, flags=0x40):
    """same codes as Windows: returns 6 Yes / 7 No / 2 Cancel / 1 OK"""
    kind = flags & 0x0F
    buttons = {4: ["No", "Yes"], 3: ["Cancel", "No", "Yes"]}.get(kind, ["OK"])
    icon = "caution" if flags & 0x30 == 0x30 else "note"
    r = _osa(f"display dialog {_q(text)} with title {_q(APP)} buttons {{{', '.join(_q(b) for b in buttons)}}} "
             f"default button {_q(buttons[-1])} with icon {icon}")
    if r.returncode != 0:
        return 2
    picked = r.stdout.split("button returned:")[-1].strip()
    return {"Yes": 6, "No": 7, "Cancel": 2}.get(picked, 1)


def notify(text, title=APP):
    _osa(f"display notification {_q(text)} with title {_q(title)}")


def choose_folder(title, start):
    loc = f" default location POSIX file {_q(start)}" if start and os.path.isdir(start) else ""
    r = _osa(f"POSIX path of (choose folder with prompt {_q(title)}{loc})")
    d = r.stdout.strip().rstrip("/") if r.returncode == 0 else ""
    return d if d and os.path.isdir(d) else ""


def open_path(p):
    subprocess.run(["open", p])


AGENT = os.path.expanduser("~/Library/LaunchAgents/com.ohkey.changer.plist")
MENU_LNK = ""                                # no Start Menu on macOS


def make_shortcut(lnk, target, args, workdir):
    pass


def autostart_on():
    return os.path.exists(AGENT)


def autostart_enable(launch, workdir):
    os.makedirs(os.path.dirname(AGENT), exist_ok=True)
    with open(AGENT, "wb") as f:
        plistlib.dump({"Label": "com.ohkey.changer", "ProgramArguments": list(launch) + ["--autostart"],
                       "WorkingDirectory": workdir, "RunAtLoad": True}, f)


def autostart_disable():
    try:
        os.remove(AGENT)
    except OSError:
        pass


def clean_env():
    """environment for a program we start (the Setup, a new Oh!Key, cmd): without the PyInstaller variables
    of this running OhKey.exe. If a new OhKey.exe inherits them it looks for python312.dll in OUR temp
    folder, which is gone once we exit -> "Failed to load Python DLL" (the v3.52 -> v3.53 update)."""
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("_MEI", "_PYI"))}
    env["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    return env


def spawn(cmd, cwd):
    subprocess.Popen(cmd, cwd=cwd, env=clean_env(), start_new_session=True)


def delete_folder_after_exit(path):
    subprocess.Popen(["/bin/sh", "-c", f"sleep 2; rm -rf {_q(path)}"], start_new_session=True)


def running_apps():
    try:
        out = set()
        for a in NSWorkspace.sharedWorkspace().runningApplications():
            if a.activationPolicy() == 0 and a.executableURL():       # regular apps with a window
                out.add(a.executableURL().lastPathComponent().lower())
        return sorted(out)
    except Exception:
        return []


def monitor_rect(x, y):
    """not done on macOS yet: None = use the main display"""
    return None


def caret_pos():
    return None                                   # macOS: no fix bubble yet (Notification Center is used)


def no_activate(hwnd):
    pass



def notify_blocked():
    return ""        # macOS: Notification Center handles Focus by itself


def set_app_id(icon_ico=""):
    pass


def focus_window(title):
    return False

def fg_fullscreen():
    return False


def on_screen(before, typed):
    return len(typed)


EXPORTS = ["on_screen", "fg_fullscreen", "monitor_rect", "focus_window", "set_app_id", "notify_blocked", "caret_pos", "no_activate", "fg_title", "OPT", "running_apps", "IS_WIN", "IS_MAC", "AUTOSTART_LABEL", "TRAY_WHERE", "send_text", "send_bs", "send_enter", "release_shift",
           "press_copy", "press_paste", "read_left", "unselect_right", "down", "fg_is_thai", "switch_layout", "password_field", "fg_exe", "fg_id",
           "clip_get", "clip_set", "vk_char", "MODIFIERS", "start_listener", "request_reinstall", "hook_check", "clean_env", "stop_listener",
           "single_instance", "release_instance", "other_running", "msgbox", "choose_folder",
           "open_path", "autostart_on", "autostart_enable", "autostart_disable", "make_shortcut", "MENU_LNK",
           "spawn", "delete_folder_after_exit"]
