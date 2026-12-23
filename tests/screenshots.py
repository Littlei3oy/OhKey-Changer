"""Pictures for the GitHub page, taken from the real program on a real Windows (Actions > Release > Run workflow >
"pictures"). Batteries and network cards are made-up examples. The pictures go to shots/ and, as base64, to the log."""
import base64
import ctypes
import importlib.machinery
import importlib.util
import io
import os
import subprocess
import sys
import time
import tkinter as tk
from ctypes import wintypes as wt

from PIL import Image, ImageGrab

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "shots")
INI = os.path.join(ROOT, "OhKey.ini")
u = ctypes.windll.user32
ctypes.windll.shcore.SetProcessDpiAwareness(1)


def ini(lang, **more):
    d = {"Language": lang, "Mode": "Auto", "ToolsOn": "qr,volume,awake,network,mouse,battery", "ToolsPinned": "qr,battery,awake,network,mouse",
         "PopupStyle": "cursor", "ReadRemoteKeys": "1", "PauseFullscreen": "0", "AutoStartSet": "1", "UpdateSource": "folder", **more}
    with open(INI, "w", encoding="utf-8") as f:
        f.write("[General]\n" + "".join("%s=%s\n" % x for x in d.items()))


def out(name, data):
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "wb") as f:
        f.write(data)
    b = base64.b64encode(data).decode()
    print("PICTURE %s %d" % (name, len(b)))
    for i in range(0, len(b), 4000):
        print("PIC|%s|%s" % (name, b[i:i + 4000]))


def frame(hwnd):
    r = wt.RECT()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(wt.HWND(hwnd), 9, ctypes.byref(r), ctypes.sizeof(r))
    return r.left, r.top, r.right, r.bottom


def png(img):
    b = io.BytesIO()
    img.save(b, "PNG", optimize=True)
    return b.getvalue()


# GitHub keeps showing the old picture for hours when the name stays the same: docs/media/ gets a new name (v421-...)
CROP = {"awake": ("awake", (196, 76, 858, 624)), "battery": ("battery", (196, 76, 858, 536)),
        "network": ("network", (196, 76, 858, 590)), "mouse": ("mouse", (196, 76, 858, 470)),
        "typing languages": ("languages", (196, 44, 858, 444))}


def pages(lang):
    """one Settings page in one process: python screenshots.py page <lang> <page>"""
    want = sys.argv[3]
    more = {"awake": {"AwakeOn": "1", "AwakeWhen": "daily", "AwakeTimes": "09:00-12:00,13:00-17:00"},
            "typing languages": {"LayoutPair": "ko-en"},
            "mouse": {"MouseMap": "0x05:0xA2+0x43,0x06:0xA2+0x56"}}.get(want, {})
    ini(lang, SettingsGoTo=want + "@1", **more)
    loader = importlib.machinery.SourceFileLoader("ohkey_app", os.path.join(ROOT, "OhKey.pyw"))
    app = importlib.util.module_from_spec(importlib.util.spec_from_loader("ohkey_app", loader))
    sys.modules["ohkey_app"] = app
    loader.exec_module(app)
    app.APP = "Oh!Key"                               # no version in the title: the pictures stay true longer
    import ohkey_battery as bt
    import ohkey_network as nw
    import ohkey_settings
    bt.reload = lambda: None
    bt.summary = lambda: [("Office mouse", {"main": {"pct": 62}}, True, 0), ("Keyboard", {"main": {"pct": 18}}, True, 0),
                          ("Earbuds", {"left": {"pct": 80}, "right": {"pct": 76}, "case": {"pct": 50}}, True, 0)]
    nw.interfaces = lambda: [("Ethernet", 3, True, "lan"), ("Wi-Fi", 100, True, "wifi")]

    def loop(root, *_a):
        root.attributes("-topmost", True)
        root.geometry("+60+8")                       # above the taskbar
        end = time.time() + 4
        while time.time() < end:
            root.update()
            time.sleep(0.03)
        hwnd = u.GetParent(root.winfo_id())
        pic = ImageGrab.grab(frame(hwnd))
        name, box = CROP.get(want, (want, None))                     # only the part that matters: readable on the page
        out("%s-%s.png" % (name, lang), png(pic.crop(box) if box else pic))
        root.destroy()
    tk.Tk.mainloop = tk.Misc.mainloop = loop
    ohkey_settings.run(app)


def key(vk, shift=False):
    for v, up in ([(0x10, 0)] if shift else []) + [(vk, 0), (vk, 2)] + ([(0x10, 2)] if shift else []):
        u.keybd_event(v, u.MapVirtualKeyW(v, 0), up, 0)


# the same story in every language (owner, 24 Dec): "hello" typed right is left alone, then a greeting typed on the wrong
# keyboard. Language: the keys, what they must become, the font. Korean, Japanese and Chinese need the language in Windows
# (.github/workflows/ime.yml) and the fix key.
DEMOS = {"th": ("l;ylfu", "\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35", "Leelawadee UI"),
         "ru": ("ghbdtn", "\u043f\u0440\u0438\u0432\u0435\u0442", "Segoe UI"),
         "uk": ("ghbdsn", "\u043f\u0440\u0438\u0432\u0456\u0442", "Segoe UI"),
         "ar": ("lvpfh", "\u0645\u0631\u062d\u0628\u0627", "Segoe UI"),
         "he": ("akuo", "\u05e9\u05dc\u05d5\u05dd", "Segoe UI"),
         "ko": ("dkssud", "\uc548\ub155", "Malgun Gothic"),
         "ja": ("konnichiha", "\u3053\u3093\u306b\u3061\u306f", "Yu Gothic UI"),
         "zh": ("nihao", "\u4f60\u597d", "Microsoft YaHei UI")}
IME_END = {"ko": (0x20,), "ja": (0x20, 0x0D), "zh": (0x20,)}         # choose the word, as the person does


def demo(code="th"):
    """a plain text window, the real Oh!Key running, and keys pressed one by one"""
    typed, meant, face = DEMOS[code]
    ini("en", ShowFixes="1", LayoutPair=code + "-en")
    app = subprocess.Popen([sys.executable, os.path.join(ROOT, "OhKey.pyw"), "--autostart"], cwd=ROOT)
    time.sleep(12)
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Notepad") as k:        # the real Notepad, big letters
        winreg.SetValueEx(k, "lfFaceName", 0, winreg.REG_SZ, face)
        winreg.SetValueEx(k, "iPointSize", 0, winreg.REG_DWORD, 260)
        winreg.SetValueEx(k, "StatusBar", 0, winreg.REG_DWORD, 0)
    note = subprocess.Popen(["notepad.exe"])
    time.sleep(3)
    u.FindWindowW.restype = u.FindWindowExW.restype = wt.HWND
    u.FindWindowExW.argtypes = [wt.HWND, wt.HWND, wt.LPCWSTR, wt.LPCWSTR]
    u.SendMessageW.argtypes = [wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_void_p]
    hwnd = u.FindWindowW("Notepad", None)
    edit = u.FindWindowExW(hwnd, None, "Edit", None)
    u.MoveWindow(hwnd, 120, 120, 650, 280, True)
    u.SetForegroundWindow(hwnd)
    u.SetCursorPos(520, 300)                                        # a real click gives the window the keyboard
    u.mouse_event(2, 0, 0, 0, 0)
    u.mouse_event(4, 0, 0, 0, 0)
    u.SetCursorPos(900, 600)
    u.LoadKeyboardLayoutW.restype = ctypes.c_void_p
    u.PostMessageW.argtypes = [wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_void_p]
    u.PostMessageW(edit, 0x50, 0, u.LoadKeyboardLayoutW("00000409", 0))        # start in English
    time.sleep(1)
    shots, state = [], {"next": 0.0}
    box = frame(hwnd)
    box = (box[0] + 2, box[1] + 2, box[2] - 2, box[3] - 3)            # without the rim, where the desktop shows through

    def run(sec):
        end = time.time() + sec
        while time.time() < end:
            if time.time() >= state["next"]:
                shots.append((time.time(), ImageGrab.grab(box)))
                state["next"] = time.time() + 0.09
            time.sleep(0.004)
    vks = {";": 0xBA, "[": 0xDB, "]": 0xDD, "'": 0xDE, ",": 0xBC, ".": 0xBE, "/": 0xBF, "-": 0xBD, " ": 0x20}
    run(0.8)
    for c in "hello " + typed + ("" if code in IME_END else " "):
        key(vks.get(c) or ord(c.upper()))
        run(0.17 if c != " " else 0.5)
    if code in IME_END:
        run(0.7)
        u.keybd_event(0x10, 42, 0, 0)                               # Shift+Backspace
        time.sleep(0.06)
        key(8)
        time.sleep(0.03)
        u.keybd_event(0x10, 42, 2, 0)
        run(2.4)
        for vk in IME_END[code]:
            key(vk)
            run(0.7)
    run(1.6)
    buf = ctypes.create_unicode_buffer(200)
    u.SendMessageW(edit, 0x000D, 200, ctypes.cast(buf, ctypes.c_void_p))
    got = buf.value
    app.kill()
    note.kill()
    print("DEMO", code, "OK" if got.strip() == "hello " + meant else "WRONG", ascii(got))
    t0 = shots[0][0]
    imgs, times = [], []
    for when, im in shots:
        im = im.convert("RGB")
        if imgs and im.tobytes() == imgs[-1].tobytes():
            continue
        imgs.append(im)
        times.append(when - t0)
    dur = [int(1000 * (b - a)) for a, b in zip(times, times[1:])] + [1800]
    pal = imgs[len(imgs) // 2].quantize(64)
    b = io.BytesIO()
    q = [i.quantize(palette=pal, dither=Image.Dither.NONE) for i in imgs]
    q[0].save(b, "GIF", save_all=True, append_images=q[1:], duration=dur, loop=0, optimize=True)
    out("demo.gif" if code == "th" else "demo-%s.gif" % code, b.getvalue())


def step(*a):
    print("==", *a, flush=True)
    try:
        subprocess.run([sys.executable, "-u", __file__, *a], timeout=70)
    except subprocess.TimeoutExpired:
        print("timed out", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["page"]:
        pages(sys.argv[2])
    elif sys.argv[1:2] == ["demo"]:
        demo(*sys.argv[2:])
    else:
        for lang in ("en", "th"):
            for name in ("tools", "awake", "battery", "network", "mouse", "general", "typing languages"):
                step("page", lang, name)
        for code in [c for c in DEMOS if c not in IME_END]:
            step("demo", code)
