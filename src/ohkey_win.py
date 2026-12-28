"""Oh!Key - Windows layer: keyboard hook, typing, layout switch, clipboard, dialogs, shortcuts.
ohkey_mac.py offers the same names for macOS."""
import ctypes
import ctypes.wintypes as wt
import os
import subprocess
import sys as _sys
import threading
import time
import traceback
from datetime import datetime

from ohkey_core import powershell, system_file

IS_WIN, IS_MAC = True, False
APP = "Oh!Key"
AUTOSTART_LABEL = "Start with Windows"
TRAY_WHERE = "next to the clock (click ^ if hidden)"
ENGINE = {"keydown": lambda vk, alt, ch=None: False, "mouse": lambda: None}
OPT = {"read_injected": True,  # read keys that remote-desktop apps (AnyDesk, TeamViewer...) send
       "keymap": {},
       "mousemap": {},         # Tools > Mouse buttons: {0x04 middle / 0x05 back / 0x06 forward: keys or () = off}
       "mouse_apps": set()}    # ... only while one of these programs (exe names) is in front; empty = everywhere           # Settings > Keys: {key: (keys it works as) or () = off}; works even when paused
H = {"kb": None, "ms": None, "tid": 0, "seen": 0, "thread": None, "fixed": 0, "last_fix": 0.0}

# ---------------- Win32 ----------------
user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long), ("mouseData", wt.DWORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


LRESULT = ctypes.c_ssize_t
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wt.WPARAM, wt.LPARAM)


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wt.DWORD), ("scanCode", wt.DWORD), ("flags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wt.WORD), ("wScan", wt.WORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wt.LONG), ("dy", wt.LONG), ("mouseData", wt.DWORD), ("dwFlags", wt.DWORD),
                ("time", wt.DWORD), ("dwExtraInfo", ctypes.c_size_t)]


class _INPUTU(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wt.DWORD), ("u", _INPUTU)]


user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wt.HINSTANCE, wt.DWORD]
user32.SetWindowsHookExW.restype = ctypes.c_void_p
user32.UnhookWindowsHookEx.argtypes = [ctypes.c_void_p]
user32.CallNextHookEx.argtypes = [ctypes.c_void_p, ctypes.c_int, wt.WPARAM, wt.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.GetForegroundWindow.restype = wt.HWND
user32.GetWindowThreadProcessId.argtypes = [wt.HWND, ctypes.POINTER(wt.DWORD)]
user32.GetWindowThreadProcessId.restype = wt.DWORD
user32.GetKeyboardLayout.argtypes = [wt.DWORD]
user32.GetKeyboardLayout.restype = ctypes.c_void_p
user32.LoadKeyboardLayoutW.argtypes = [wt.LPCWSTR, wt.UINT]
user32.LoadKeyboardLayoutW.restype = ctypes.c_void_p
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.PostThreadMessageW.argtypes = [wt.DWORD, wt.UINT, wt.WPARAM, wt.LPARAM]
user32.SendInput.argtypes = [wt.UINT, ctypes.POINTER(INPUT), ctypes.c_int]
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetKeyState.restype = ctypes.c_short
user32.GetClipboardData.restype = ctypes.c_void_p
user32.SetClipboardData.argtypes = [wt.UINT, ctypes.c_void_p]
user32.SetClipboardData.restype = ctypes.c_void_p
user32.OpenClipboard.argtypes = [wt.HWND]
kernel32.GetModuleHandleW.restype = ctypes.c_void_p
kernel32.GlobalAlloc.argtypes = [wt.UINT, ctypes.c_size_t]
kernel32.GlobalAlloc.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [ctypes.c_void_p]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
kernel32.OpenProcess.restype = ctypes.c_void_p
kernel32.OpenProcess.argtypes = [wt.DWORD, wt.BOOL, wt.DWORD]
kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
kernel32.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, wt.DWORD, wt.LPWSTR, ctypes.POINTER(wt.DWORD)]
kernel32.CreateMutexW.restype = ctypes.c_void_p

HKL_EN = user32.LoadKeyboardLayoutW("00000409", 0)
WM_REINSTALL = 0x8001
WM_QUIT = 0x0012
KEYUP, UNICODE = 0x0002, 0x0004


MAGIC = 0x0E4B1          # put on every key Oh!Key sends, so its own typing is never read back


def _ki(vk=0, scan=0, flags=0):
    i = INPUT(type=1)
    i.u.ki = KEYBDINPUT(vk, scan, flags, 0, MAGIC)
    return i


def send(inputs):
    if inputs:
        arr = (INPUT * len(inputs))(*inputs)
        user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))


def send_text(s):
    send([x for c in s for x in (_ki(0, ord(c), UNICODE), _ki(0, ord(c), UNICODE | KEYUP))])


def send_bs(n):
    send([x for _ in range(n) for x in (_ki(0x08), _ki(0x08, 0, KEYUP))])


def on_screen(before, typed):
    """how many letters of `typed` are really in the text box: what has to be deleted. A classic Windows text box
    refuses a Thai mark without a consonant; deleting it anyway took the space before the word (found in Notepad, v4.2)"""
    from ohkey_keys import kept_by_edit
    kept = kept_by_edit(before, typed)
    if kept == typed:
        return len(typed)
    try:
        h, name = input_hwnd(), ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, name, 64)
        if "edit" not in name.value.lower():
            return len(typed)

        def ask(msg, w=0, l=None):                         # never wait for a program that hangs
            r = ctypes.c_size_t()
            ok = user32.SendMessageTimeoutW(h, msg, w, l, 2, 60, ctypes.byref(r))
            return r.value if ok else None
        n = ask(0x000E)                                    # WM_GETTEXTLENGTH
        if n is None or n > 60000:
            return len(typed)
        buf = ctypes.create_unicode_buffer(n + 1)
        ask(0x000D, n + 1, ctypes.cast(buf, ctypes.c_void_p))
        caret = ((ask(0x00B0) or 0) >> 16) & 0xFFFF         # EM_GETSEL
        return len(kept) if not buf.value[:caret].endswith(typed) and buf.value[:caret].endswith(kept) else len(typed)
    except Exception:
        traceback.print_exc()
        return len(typed)


user32.SendMessageTimeoutW.argtypes = [wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_void_p, wt.UINT, wt.UINT, ctypes.c_void_p]


def release_shift():
    send([_ki(vk, 0, KEYUP) for vk in (0xA0, 0xA1, 0x10) if user32.GetAsyncKeyState(vk) & 0x8000])


def send_combo(mod, vk):
    send([_ki(mod), _ki(vk), _ki(vk, 0, KEYUP), _ki(mod, 0, KEYUP)])


def down(vk):
    return bool(user32.GetAsyncKeyState(vk) & 0x8000)


class GUITHREADINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.DWORD), ("flags", wt.DWORD), ("hwndActive", wt.HWND), ("hwndFocus", wt.HWND),
                ("hwndCapture", wt.HWND), ("hwndMenuOwner", wt.HWND), ("hwndMoveSize", wt.HWND),
                ("hwndCaret", wt.HWND), ("rcCaret", wt.RECT)]


user32.GetKeyboardLayoutList.argtypes = [ctypes.c_int, ctypes.c_void_p]
user32.MapVirtualKeyExW.argtypes = [wt.UINT, wt.UINT, ctypes.c_void_p]
user32.ToUnicodeEx.argtypes = [wt.UINT, wt.UINT, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, wt.UINT, ctypes.c_void_p]
user32.GetGUIThreadInfo.argtypes = [wt.DWORD, ctypes.POINTER(GUITHREADINFO)]


def input_hwnd():
    """the window that really receives typing (focus control), not just the top-level window"""
    fg = user32.GetForegroundWindow()
    gi = GUITHREADINFO(cbSize=ctypes.sizeof(GUITHREADINFO))
    tid = user32.GetWindowThreadProcessId(fg, None)
    if tid and user32.GetGUIThreadInfo(tid, ctypes.byref(gi)) and gi.hwndFocus:
        return gi.hwndFocus
    return fg


def caret_pos():
    """screen point just under the text cursor; the mouse pointer when the app does not report its caret"""
    fg = user32.GetForegroundWindow()
    gi = GUITHREADINFO(cbSize=ctypes.sizeof(GUITHREADINFO))
    tid = user32.GetWindowThreadProcessId(fg, None)
    if tid and user32.GetGUIThreadInfo(tid, ctypes.byref(gi)) and gi.hwndCaret:
        pt = wt.POINT(gi.rcCaret.left, gi.rcCaret.bottom)
        if user32.ClientToScreen(gi.hwndCaret, ctypes.byref(pt)) and (pt.x or pt.y):
            return pt.x, pt.y + 4
    pt = wt.POINT()
    user32.GetCursorPos(ctypes.byref(pt))
    return pt.x + 12, pt.y + 20


def monitor_rect(x, y):
    """(left, top, right, bottom) work area of the display that holds point x, y (any display, not only the main one)"""
    class MONITORINFO(ctypes.Structure):
        _fields_ = [("cbSize", wt.DWORD), ("rcMonitor", wt.RECT), ("rcWork", wt.RECT), ("dwFlags", wt.DWORD)]
    user32.MonitorFromPoint.restype = wt.HMONITOR
    user32.MonitorFromPoint.argtypes = [wt.POINT, wt.DWORD]
    hm = user32.MonitorFromPoint(wt.POINT(int(x), int(y)), 2)     # 2 = nearest display
    mi = MONITORINFO(cbSize=ctypes.sizeof(MONITORINFO))
    if not hm or not user32.GetMonitorInfoW(hm, ctypes.byref(mi)):
        return None
    r = mi.rcWork
    return r.left, r.top, r.right, r.bottom


def no_activate(hwnd):
    """make a popup window that never takes the keyboard focus and stays out of Alt+Tab"""
    GWL_EXSTYLE = -20
    style = user32.GetWindowLongW(hwnd, GWL_EXSTYLE)
    user32.SetWindowLongW(hwnd, GWL_EXSTYLE, style | 0x08000000 | 0x00000080 | 0x00000008)  # NOACTIVATE|TOOLWINDOW|TOPMOST


user32.GetWindowLongW.argtypes = [wt.HWND, ctypes.c_int]
user32.SetWindowLongW.argtypes = [wt.HWND, ctypes.c_int, ctypes.c_long]
user32.GetClassNameW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]


def password_field():
    """True for classic Windows password boxes (ES_PASSWORD). Browsers cannot be detected - use Ctrl+CapsLock."""
    try:
        h = input_hwnd()
        buf = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, buf, 64)
        return "edit" in buf.value.lower() and bool(user32.GetWindowLongW(h, -16) & 0x0020)
    except Exception:
        traceback.print_exc()                       # could not tell: treated as a normal box
        return False


LAYOUT = {"lang": 0x041E, "hkl": None}                # the other keyboard of the pair: Thai unless Settings > Layouts says so


def installed_layouts():
    """the keyboards this person has in Windows, as handles; the low 16 bits are the language"""
    n = user32.GetKeyboardLayoutList(0, None)
    arr = (ctypes.c_void_p * n)()
    user32.GetKeyboardLayoutList(n, arr)
    return [h or 0 for h in arr]


def layout_installed(lang):
    return any(h & 0xFFFF == lang for h in installed_layouts())


def use_layout(lang, klid):
    """work between English and this keyboard: the one that is installed for the language, else Windows' standard one"""
    LAYOUT["lang"] = lang
    own = [h for h in installed_layouts() if h & 0xFFFF == lang] if lang != 0x041E else []
    LAYOUT["hkl"] = own[0] if own else user32.LoadKeyboardLayoutW(klid, 0)


def layout_chars():
    """{US character: what the same key types on that keyboard}, asked from Windows. Accent keys are left out"""
    out, hkl = {}, LAYOUT["hkl"]
    keys = {vk: pair for vk, pair in VK_CHARS.items() if vk != 0x20}
    keys.update({vk: (chr(vk).lower(), chr(vk)) for vk in range(0x41, 0x5B)})
    en = HKL_EN
    for vk, pair in keys.items():
        scan = user32.MapVirtualKeyExW(vk, 0, en)            # the key in the same place, whatever the language calls it
        other = user32.MapVirtualKeyExW(scan, 1, hkl) or vk
        for shift, us in enumerate(pair):
            state, buf = (ctypes.c_ubyte * 256)(), ctypes.create_unicode_buffer(8)
            state[0x10] = state[0xA0] = 0x80 if shift else 0
            n = user32.ToUnicodeEx(other, scan, state, buf, 8, 4, hkl)   # 4 = do not disturb what is being typed
            if n > 0 and buf.value[:n].isprintable():
                out[us] = buf.value[:n]
    return out


imm32 = ctypes.WinDLL("imm32")
imm32.ImmGetDefaultIMEWnd.restype = wt.HWND
imm32.ImmGetDefaultIMEWnd.argtypes = [wt.HWND]


def _ime(hwnd, what, value=0):
    """ask or tell the input method of that window (WM_IME_CONTROL); None = no answer"""
    w, r = imm32.ImmGetDefaultIMEWnd(hwnd), ctypes.c_size_t()
    ok = w and user32.SendMessageTimeoutW(w, 0x0283, what, value, 2, 80, ctypes.byref(r))
    return r.value if ok else None


KO = 0x0412
IME_SEEN = {"h": None, "at": 0.0, "on": False}


def ime_on():
    """the window in front writes Korean now (Korean keyboard, and the input method not in its English mode)"""
    h = input_hwnd()
    if h == IME_SEEN["h"] and time.time() - IME_SEEN["at"] < 0.4:       # asked for every key: the answer is kept for a moment
        return IME_SEEN["on"]
    now = (user32.GetKeyboardLayout(user32.GetWindowThreadProcessId(h, None)) or 0) & 0xFFFF
    on = now == KO and bool((_ime(h, 1) or 0) & 1)
    IME_SEEN.update(h=h, at=time.time(), on=on)
    return on


def ime_forget():
    IME_SEEN["h"] = None


def ime_set(on):
    """Korean input method on or off in the window in front. It takes Windows a moment. True = done"""
    h = input_hwnd()
    tid = user32.GetWindowThreadProcessId(h, None)

    def korean():
        return ((user32.GetKeyboardLayout(tid) or 0) & 0xFFFF) == KO
    ime_forget()
    if not on:
        if korean():
            _ime(h, 2, (_ime(h, 1) or 0) & ~1)
        ime_forget()
        return True
    if not korean():
        if not layout_installed(KO):
            return False
        user32.PostMessageW(h, 0x0050, 0, LAYOUT["hkl"])
    end = time.time() + 1.5
    while time.time() < end and input_hwnd() == h:
        if korean():
            _ime(h, 6, 1)
            _ime(h, 2, (_ime(h, 1) or 0) | 1)
            ime_forget()
            if ime_on():
                return True
            ime_forget()
        time.sleep(0.02)
    ime_forget()
    return False


def replay(vk, shift):
    """a key the person pressed while Oh!Key was typing: press it again, and let the hook see it"""
    def ki(v, flags=0):
        i = _ki(v, user32.MapVirtualKeyW(v, 0), flags)
        i.u.ki.dwExtraInfo = MAGIC + 1
        return i
    held = down(0x10)
    send(([ki(0x10)] if shift and not held else []) + [ki(vk), ki(vk, KEYUP)] + ([ki(0x10, KEYUP)] if shift and not held else []))


def send_space():
    send([_ki(0x20, 57), _ki(0x20, 57, KEYUP)])


def fg_is_thai():
    """the program in front uses the other keyboard of the pair (Thai, or the chosen language)"""
    if LAYOUT["lang"] == KO:
        return ime_on()
    tid = user32.GetWindowThreadProcessId(input_hwnd(), None)
    return ((user32.GetKeyboardLayout(tid) or 0) & 0xFFFF) == LAYOUT["lang"]


def switch_layout(thai):
    if LAYOUT["lang"] == KO:
        ime_set(thai)
        return
    user32.PostMessageW(input_hwnd(), 0x0050, 0, LAYOUT["hkl"] if thai else HKL_EN)


def fg_exe():
    pid = wt.DWORD()
    user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), ctypes.byref(pid))
    h = kernel32.OpenProcess(0x1000, False, pid.value)   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(520)
        n = wt.DWORD(520)
        if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            return os.path.basename(buf.value).lower()
        return ""
    finally:
        kernel32.CloseHandle(h)


def clip_open():
    for _ in range(20):
        if user32.OpenClipboard(None):
            return True
        time.sleep(0.02)
    return False


def clip_get():
    if not clip_open():
        return None
    try:
        h = user32.GetClipboardData(13)          # CF_UNICODETEXT
        if not h:
            return ""
        p = kernel32.GlobalLock(h)
        try:
            return ctypes.wstring_at(p) if p else ""
        finally:
            kernel32.GlobalUnlock(h)
    finally:
        user32.CloseClipboard()


def clip_set(s):
    if not clip_open():
        return
    try:
        user32.EmptyClipboard()
        if s:
            data = (s + "\0").encode("utf-16-le")
            h = kernel32.GlobalAlloc(0x0002, len(data))   # GMEM_MOVEABLE
            p = kernel32.GlobalLock(h)
            ctypes.memmove(p, data, len(data))
            kernel32.GlobalUnlock(h)
            user32.SetClipboardData(13, h)
    finally:
        user32.CloseClipboard()


# ---------------- keyboard: virtual key -> US character ----------------
VK_CHARS = {0x20: (" ", " "), 0xBA: (";", ":"), 0xBB: ("=", "+"), 0xBC: (",", "<"), 0xBD: ("-", "_"),
            0xBE: (".", ">"), 0xBF: ("/", "?"), 0xC0: ("`", "~"), 0xDB: ("[", "{"), 0xDC: ("\\", "|"),
            0xDD: ("]", "}"), 0xDE: ("'", '"')}
for _i, _s in enumerate(")!@#$%^&*("):
    VK_CHARS[0x30 + _i] = (str(_i), _s)
MODIFIERS = {0x10, 0x11, 0x12, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C, 0x14, 0x90, 0x91}


def vk_char(vk, shift):
    if 0x41 <= vk <= 0x5A:
        caps = bool(user32.GetKeyState(0x14) & 1)
        c = chr(vk).lower()
        return c.upper() if shift != caps else c
    pair = VK_CHARS.get(vk)
    return pair[1 if shift else 0] if pair else None




def send_enter():
    send([_ki(0x0D), _ki(0x0D, 0, KEYUP)])      # Shift still held = Shift+Enter


def press_copy():
    send_combo(0x11, 0x43)                       # Ctrl+C


user32.GetClipboardSequenceNumber.restype = wt.DWORD


def _nav(vk, n=1, shift=False):
    keys = [x for _ in range(n) for x in (_ki(vk, user32.MapVirtualKeyW(vk, 0), 1), _ki(vk, user32.MapVirtualKeyW(vk, 0), 1 | KEYUP))]
    send(([_ki(0x10)] if shift else []) + keys + ([_ki(0x10, 0, KEYUP)] if shift else []))


def read_left(n):
    """the n characters before the caret, read by selecting and copying them; they stay selected. None = could not be read.
    Ctrl+Insert, not Ctrl+C: that one stops the running program in a terminal. The clipboard gets its text back"""
    if user32.CountClipboardFormats() and not user32.IsClipboardFormatAvailable(13):
        return None                                  # a picture or files are copied: never lose them for this
    old = clip_get()
    if old is None:
        return None
    seq = user32.GetClipboardSequenceNumber()
    _nav(0x25, n, True)                              # Shift+Left
    send([_ki(0x11), _ki(0x2D, 0x52, 1), _ki(0x2D, 0x52, 1 | KEYUP), _ki(0x11, 0, KEYUP)])
    for _ in range(30):
        time.sleep(0.015)
        if user32.GetClipboardSequenceNumber() != seq:
            break
    else:
        return ""
    time.sleep(0.03)
    txt = clip_get()
    clip_set(old)
    return txt or ""


def unselect_right():
    _nav(0x27)                                       # Right: the caret goes back behind the text


def press_paste():
    send_combo(0x11, 0x56)                       # Ctrl+V


def fg_id():
    return user32.GetForegroundWindow()


user32.GetWindowTextW.argtypes = [wt.HWND, wt.LPWSTR, ctypes.c_int]


def fg_title():
    buf = ctypes.create_unicode_buffer(512)
    user32.GetWindowTextW(user32.GetForegroundWindow(), buf, 512)
    return buf.value


# ---------------- listener ----------------
import queue as _queue
REMAP_Q = _queue.Queue()
EXTENDED = {0xA3, 0xA5, 0x5B, 0x5C, 0x5D, 0x2D, 0x2E, 0x24, 0x23, 0x21, 0x22, 0x25, 0x26, 0x27, 0x28, 0x2C, 0x90, 0x6F}


def _remap_sender():
    """sends the replacement key for Settings > Keys (outside the hook, so the hook stays fast)"""
    while True:
        keys, up = REMAP_Q.get()                     # a combination: press in order, release in reverse
        try:
            order = reversed(keys) if up else keys
            send([_ki(vk, user32.MapVirtualKeyW(vk, 0), (0x0002 if up else 0) | (0x0001 if vk in EXTENDED else 0))
                  for vk in order])
        except Exception:
            traceback.print_exc()


threading.Thread(target=_remap_sender, daemon=True).start()

STEP_Q = _queue.Queue(maxsize=3)                      # clicks waiting for their steps: a few, so fast clicking never piles up


def _step_sender():
    """one click = several keys one after another (Tools > Mouse buttons). Every step is let go before the next one,
    with a short wait: many programs, games above all, miss keys that come in the same instant"""
    while True:
        steps = STEP_Q.get()
        for keys in steps:
            for up in (False, True):
                try:
                    send([_ki(vk, user32.MapVirtualKeyW(vk, 0), (0x0002 if up else 0) | (0x0001 if vk in EXTENDED else 0))
                          for vk in (reversed(keys) if up else keys)])
                except Exception:
                    traceback.print_exc()
                time.sleep(0.03)


threading.Thread(target=_step_sender, daemon=True).start()


@HOOKPROC
def kb_proc(n, wparam, lparam):
    H["seen"] = kernel32.GetTickCount()              # the hook is alive (see hook_check)
    try:
        if n == 0 and OPT["keymap"] and wparam in (0x0100, 0x0101, 0x0104, 0x0105):
            k = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            if k.vkCode in OPT["keymap"] and k.dwExtraInfo != MAGIC:
                to = OPT["keymap"][k.vkCode]         # () = off, (vk, ...) = works as these keys together
                if to:                               # sent from its own thread
                    REMAP_Q.put((to, wparam in (0x0101, 0x0105)))
                return 1                             # the real key never reaches Windows
        if n == 0 and wparam in (0x0101, 0x0105) and OPT.get("held"):
            k = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            if k.vkCode == OPT["held"] and k.dwExtraInfo != MAGIC:
                OPT["held"] = None                   # the fix key is let go
        if n == 0 and wparam in (0x0100, 0x0104):  # WM_KEYDOWN / WM_SYSKEYDOWN
            k = ctypes.cast(lparam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
            injected = bool(k.flags & 0x10)
            if k.dwExtraInfo == MAGIC:
                pass                                 # our own typing
            elif k.dwExtraInfo == MAGIC + 1:         # a key the person pressed during a Korean fix, played back
                if ENGINE["keydown"](k.vkCode, False, None, True):
                    return 1
            elif injected and not OPT["read_injected"]:
                pass                                 # keys sent by other programs: off in Settings
            elif k.vkCode == 0xE7:                   # VK_PACKET: a character sent directly (Chrome Remote Desktop, RDP...)
                if ENGINE["keydown"](0xE7, False, chr(k.scanCode)):
                    return 1
            elif ENGINE["keydown"](k.vkCode, wparam == 0x0104):
                return 1
    except Exception:
        traceback.print_exc()
    return user32.CallNextHookEx(None, n, wparam, lparam)


_MS_HELD = {}                                        # button -> keys pressed for it (so its "up" matches)


def _mouse_button(wparam, lparam):
    """(button as a Windows key code, is_up) for middle / side buttons, else None"""
    if wparam in (0x0207, 0x0208):
        return 0x04, wparam == 0x0208
    if wparam in (0x020B, 0x020C):
        data = ctypes.cast(lparam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents.mouseData >> 16
        return {1: 0x05, 2: 0x06}.get(data), wparam == 0x020C
    return None


@HOOKPROC
def ms_proc(n, wparam, lparam):
    H["seen"] = kernel32.GetTickCount()
    try:
        if n == 0 and (OPT["mousemap"] or _MS_HELD):
            b = _mouse_button(wparam, lparam)
            if b and b[0]:
                btn, up = b
                if up:
                    if btn in _MS_HELD:
                        to = _MS_HELD.pop(btn)
                        if to:
                            REMAP_Q.put((to, True))
                        return 1
                elif btn in OPT["mousemap"] and (not OPT["mouse_apps"] or (fg_exe() or "").lower() in OPT["mouse_apps"]):
                    to = OPT["mousemap"][btn]
                    steps = bool(to) and isinstance(to[0], tuple)
                    _MS_HELD[btn] = () if steps else to      # steps are over by themselves: nothing to let go
                    if steps:
                        if not STEP_Q.full():
                            STEP_Q.put_nowait(to)
                    elif to:
                        REMAP_Q.put((to, False))
                    return 1                         # the real click never reaches the program
    except Exception:
        traceback.print_exc()
    if n == 0 and wparam in (0x0201, 0x0202):           # a double click, Shift+click or dragging selects text
        m = ctypes.cast(lparam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
        x, y, t = m.x, m.y, m.time
        px, py, pt = H.get("press", (x, y, 0))
        near = abs(x - px) < 5 and abs(y - py) < 5
        if wparam == 0x0201:
            OPT["selected"] = bool(near and 0 < t - pt < 600 or down(0x10))
            H["press"] = (x, y, t)
        elif not near:
            OPT["selected"] = True
    if n == 0 and wparam in (0x0201, 0x0204, 0x0207):   # mouse button down -> caret moved
        ENGINE["mouse"]()
    return user32.CallNextHookEx(None, n, wparam, lparam)


def install_hooks():
    for h in (H["kb"], H["ms"]):
        if h:
            user32.UnhookWindowsHookEx(h)
    OPT["sees_release"] = True
    mod = kernel32.GetModuleHandleW(None)
    H["kb"] = user32.SetWindowsHookExW(13, kb_proc, mod, 0)   # WH_KEYBOARD_LL
    H["ms"] = user32.SetWindowsHookExW(14, ms_proc, mod, 0)   # WH_MOUSE_LL
    if not H["kb"]:
        _sys.stderr.write(f"{datetime.now():%H:%M:%S} keyboard hook failed, error {ctypes.get_last_error()}\n")


def hook_thread():
    H["tid"] = kernel32.GetCurrentThreadId()
    install_hooks()
    msg = wt.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == WM_REINSTALL:
            install_hooks()
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))



def start_listener(keydown, mouse):
    ENGINE["keydown"], ENGINE["mouse"] = keydown, mouse
    H["thread"] = threading.Thread(target=hook_thread, daemon=True)
    H["thread"].start()


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [("cbSize", wt.UINT), ("dwTime", wt.DWORD)]


kernel32.GetTickCount.restype = wt.DWORD


def hook_check():
    """Windows silently removes a low-level hook that answers too slowly, and then Oh!Key stops fixing
    without any sign. Called every 2 s: if Windows saw keys or mouse after our hooks last saw anything,
    the hooks are gone - put them back. Also restarts the hook thread if it died.
    Returns what it did ("" = all fine), for the log."""
    if H["thread"] is not None and not H["thread"].is_alive():
        start_listener(ENGINE["keydown"], ENGINE["mouse"])
        return "hook thread had stopped - started again"
    li = LASTINPUTINFO(cbSize=ctypes.sizeof(LASTINPUTINFO))
    if not H["seen"] or not user32.GetLastInputInfo(ctypes.byref(li)):
        return ""
    gap = (li.dwTime - H["seen"]) & 0xFFFFFFFF       # ms; tick counts wrap after 49 days
    if 3000 < gap < 0x80000000 and time.time() - H["last_fix"] > 30 and li.dwTime != H.get("told"):
        H["told"] = li.dwTime                        # the same input as last time: nothing new was missed (v4.26)
        # typing in a window run as administrator also hides input from us (Windows rule) -
        # then this reinstall is harmless, and the 30 s gap keeps it rare
        H["last_fix"] = time.time()
        H["fixed"] += 1
        request_reinstall()
        return f"keyboard hook was gone ({gap // 1000} s of input we did not see) - put back (#{H['fixed']})"
    return ""


def request_reinstall():
    if H["tid"]:
        user32.PostThreadMessageW(H["tid"], WM_REINSTALL, 0, 0)


def stop_listener():
    H["thread"] = None                               # stopped on purpose: hook_check must not start it again
    if H["tid"]:
        user32.PostThreadMessageW(H["tid"], WM_QUIT, 0, 0)


# ---------------- single instance ----------------
_MUTEX = {"h": None}


def single_instance(name):
    """True if we are the only copy (named mutex)"""
    h = kernel32.CreateMutexW(None, False, "Local\\" + name)
    if ctypes.get_last_error() == 183:          # ERROR_ALREADY_EXISTS
        kernel32.CloseHandle(h)
        return False
    _MUTEX["h"] = h
    return True


def release_instance():
    if _MUTEX["h"]:
        kernel32.CloseHandle(_MUTEX["h"])
        _MUTEX["h"] = None


def other_running(name):
    h = kernel32.CreateMutexW(None, False, "Local\\" + name)
    busy = ctypes.get_last_error() == 183
    kernel32.CloseHandle(h)
    return busy




# ---------------- dialogs, files, shortcuts ----------------
user32.MessageBoxW.argtypes = [wt.HWND, wt.LPCWSTR, wt.LPCWSTR, wt.UINT]


def msgbox(text, flags=0x40):            # 0x40 info, 0x30 warning, 0x24 Yes/No, 0x23 Yes/No/Cancel -> 6 yes, 7 no, 2 cancel
    return user32.MessageBoxW(None, text, APP, flags | 0x00010000)   # MB_SETFOREGROUND


def choose_folder(title, start):
    """Windows' own folder dialog (via PowerShell) - works from any thread. "" = cancelled."""
    title, start = title.replace("'", "''"), (start or "").replace("'", "''")
    ps = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
          "Add-Type -AssemblyName System.Windows.Forms;"
          "$d=New-Object System.Windows.Forms.FolderBrowserDialog;"
          f"$d.Description='{title}';$d.ShowNewFolderButton=$true;"
          f"$d.SelectedPath='{start}';"
          "$o=New-Object System.Windows.Forms.Form -Property @{TopMost=$true};"
          "if($d.ShowDialog($o) -eq 'OK'){$d.SelectedPath}")
    try:
        r = subprocess.run([powershell(), "-NoProfile", "-STA", "-Command", ps], capture_output=True,
                           creationflags=0x08000000, timeout=600)
        if r.returncode != 0:
            _sys.stderr.write(f"folder dialog failed: {r.stderr.decode('utf-8', 'replace')[:300]}\n")
        d = r.stdout.decode("utf-8-sig", "replace").strip()
        return d if d and os.path.isdir(d) else ""
    except Exception:
        traceback.print_exc()
        return ""


def open_path(p):
    os.startfile(p)


STARTUP_LNK = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup\Oh!Key.lnk")
MENU_LNK = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Oh!Key.lnk")


def make_shortcut(lnk, target, args, workdir):
    lnk, target, args, workdir = (x.replace("'", "''") for x in (lnk, target, args, workdir))      # C:\\Users\\O'Brien
    ps = (f"$s=(New-Object -ComObject WScript.Shell).CreateShortcut('{lnk}');"
          f"$s.TargetPath='{target}';$s.Arguments='{args}';"
          f"$s.WorkingDirectory='{workdir}';$s.Save()")
    subprocess.run([powershell(), "-NoProfile", "-Command", ps], creationflags=0x08000000, timeout=60)


def autostart_on():
    return os.path.exists(STARTUP_LNK)


def autostart_enable(launch, workdir):
    """launch = [program, args...]; Windows passes --autostart so Oh!Key starts silently"""
    args = " ".join(f'"{a}"' for a in launch[1:]) + (" " if len(launch) > 1 else "") + "--autostart"
    make_shortcut(STARTUP_LNK, launch[0], args, workdir)


def autostart_disable():
    try:
        os.remove(STARTUP_LNK)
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
    subprocess.Popen(cmd, cwd=cwd, env=clean_env(), creationflags=0x00000008 | 0x00000200)   # detached, new group


def delete_folder_after_exit(path):
    subprocess.Popen(f'"{system_file("cmd.exe")}" /d /c {system_file("ping.exe")} 127.0.0.1 -n 3 >nul & rmdir /s /q "{path}"',
                     env=clean_env(), creationflags=0x08000000 | 0x00000008, cwd=system_file(""))


def running_apps():
    """exe names of programs that have a window (for Settings > Apps)"""
    try:
        r = subprocess.run([powershell(), "-NoProfile", "-Command",
                            "Get-Process | ? { $_.MainWindowTitle } | % { $_.ProcessName + '.exe' } | Sort-Object -Unique"],
                           capture_output=True, text=True, creationflags=0x08000000, timeout=20)
        return [l.strip() for l in r.stdout.splitlines() if l.strip()]
    except Exception:
        return []



def notify_blocked():
    """why Windows will not show a notification right now ("" = it will). Do not disturb / Focus,
    a full-screen game or app, presentation mode, or notifications turned off for the whole system."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\PushNotifications") as k:
            if winreg.QueryValueEx(k, "ToastEnabled")[0] == 0:
                return "notifications are off in Windows"
    except OSError:
        pass
    try:
        state = ctypes.c_int(0)
        if ctypes.windll.shell32.SHQueryUserNotificationState(ctypes.byref(state)) == 0:
            return {1: "the screen is locked", 2: "a full-screen app is open", 3: "a full-screen game is running",
                    4: "presentation mode is on", 6: "Do not disturb is on", 7: "a full-screen app is open"}.get(state.value, "")
    except Exception:
        traceback.print_exc()
    return ""


APP_ID = "OhKey.Changer"


def set_app_id(icon_ico=""):
    """Windows notifications say "Oh!Key" with its icon instead of "Python" (pythonw.exe):
    register an app id under HKCU (no admin needed) and use it for this process.
    Must run before the tray icon is created."""
    try:
        import winreg
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, "Software\\Classes\\AppUserModelId\\" + APP_ID) as k:
            winreg.SetValueEx(k, "DisplayName", 0, winreg.REG_SZ, "Oh!Key")
            if icon_ico:
                winreg.SetValueEx(k, "IconUri", 0, winreg.REG_SZ, icon_ico)
            winreg.SetValueEx(k, "ShowInSettings", 0, winreg.REG_DWORD, 1)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(ctypes.c_wchar_p(APP_ID))
    except Exception:
        traceback.print_exc()


def focus_window(title):
    """bring an open window with this exact title to the front (used for the Settings window)"""
    try:
        h = user32.FindWindowW(None, title)
        if h:
            user32.ShowWindow(h, 9)                  # SW_RESTORE (if minimised)
            user32.SetForegroundWindow(h)
            return True
    except Exception:
        traceback.print_exc()
    return False


NOT_GAMES = {"chrome.exe", "msedge.exe", "firefox.exe", "brave.exe", "opera.exe", "vivaldi.exe", "explorer.exe",
             "vlc.exe", "mpc-hc64.exe", "mpc-hc.exe", "potplayermini64.exe", "potplayermini.exe", "wmplayer.exe",
             "powerpnt.exe", "winword.exe", "excel.exe", "acrord32.exe", "acrobat.exe", "zoom.exe", "ms-teams.exe",
             "teams.exe", "applicationframehost.exe", "code.exe", "windowsterminal.exe", "claude.exe"}


class _RECT(ctypes.Structure):
    _fields_ = [("l", ctypes.c_long), ("t", ctypes.c_long), ("r", ctypes.c_long), ("b", ctypes.c_long)]


class _MINFO(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("mon", _RECT), ("work", _RECT), ("flags", wt.DWORD)]


user32.MonitorFromWindow.restype = ctypes.c_void_p
user32.MonitorFromWindow.argtypes = [wt.HWND, wt.DWORD]
user32.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]


def fg_fullscreen():
    """is the app in front covering its whole screen, and not a browser/player/office app? (= a game)"""
    try:
        h = user32.GetForegroundWindow()
        if not h:
            return False
        cls = ctypes.create_unicode_buffer(64)
        user32.GetClassNameW(h, cls, 64)
        if cls.value in ("Progman", "WorkerW", "Shell_TrayWnd"):
            return False
        r = _RECT()
        if not user32.GetWindowRect(h, ctypes.byref(r)):
            return False
        mi = _MINFO()
        mi.cb = ctypes.sizeof(_MINFO)
        if not user32.GetMonitorInfoW(user32.MonitorFromWindow(h, 2), ctypes.byref(mi)):
            return False
        m = mi.mon
        if not (r.l <= m.l and r.t <= m.t and r.r >= m.r and r.b >= m.b):
            return False
        return fg_exe() not in NOT_GAMES
    except Exception:
        return False


EXPORTS = ["ime_set", "ime_forget", "replay", "send_space", "on_screen", "use_layout", "layout_chars", "layout_installed", "fg_fullscreen", "clean_env", "hook_check", "monitor_rect", "focus_window", "set_app_id", "notify_blocked", "caret_pos", "no_activate", "fg_title", "OPT", "running_apps", "IS_WIN", "IS_MAC", "AUTOSTART_LABEL", "TRAY_WHERE", "send_text", "send_bs", "send_enter", "release_shift",
           "press_copy", "press_paste", "read_left", "unselect_right", "down", "fg_is_thai", "switch_layout", "password_field", "fg_exe", "fg_id",
           "clip_get", "clip_set", "vk_char", "MODIFIERS", "start_listener", "request_reinstall", "stop_listener",
           "single_instance", "release_instance", "other_running", "msgbox", "choose_folder",
           "open_path", "autostart_on", "autostart_enable", "autostart_disable", "make_shortcut", "MENU_LNK",
           "spawn", "delete_folder_after_exit"]
