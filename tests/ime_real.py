"""The real Oh!Key with the real Korean input method of Windows, in Notepad and Chrome (needs Korean in Windows: ime.yml, by hand).
Every line must come out exactly. python tests/ime_real.py"""
import ctypes, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import screenshots as s
from ctypes import wintypes as wt
u = s.u
s.ini("en", LayoutPair="ko-en", ToolsOn="", ToolsPinned="")
app = subprocess.Popen([sys.executable, os.path.join(s.ROOT, "OhKey.pyw"), "--autostart"], cwd=s.ROOT); time.sleep(12)
u.FindWindowW.restype = u.FindWindowExW.restype = wt.HWND
u.FindWindowExW.argtypes = [wt.HWND, wt.HWND, wt.LPCWSTR, wt.LPCWSTR]
u.SendMessageW.argtypes = u.PostMessageW.argtypes = [wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_void_p]
u.LoadKeyboardLayoutW.restype = ctypes.c_void_p
u.GetKeyboardLayout.restype = ctypes.c_void_p
imm = ctypes.WinDLL("imm32"); imm.ImmGetDefaultIMEWnd.restype = wt.HWND; imm.ImmGetDefaultIMEWnd.argtypes = [wt.HWND]
good = []
HI, HI2, LOVE, PERSON, MY = "\uc548\ub155", "\uc548\ub155\ud558\uc138\uc694", "\uc0ac\ub791\ud574", "\uc0ac\ub78c", "\ub0b4"


def press(vk, hold=0.02, gap=0.08):
    u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), 0, 0); time.sleep(hold); u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), 2, 0); time.sleep(gap)


def fix():
    u.keybd_event(0x10, 42, 0, 0); time.sleep(.08)
    for _ in range(4): u.keybd_event(8, 14, 0, 0); time.sleep(.04)          # held: the key repeats
    u.keybd_event(8, 14, 2, 0); time.sleep(.03); u.keybd_event(0x10, 42, 2, 0); time.sleep(1.5)


def layout(h, korean, on=False):
    u.PostMessageW(h, 0x50, 0, u.LoadKeyboardLayoutW("00000412" if korean else "00000409", 0)); time.sleep(1)
    if korean:
        w = imm.ImmGetDefaultIMEWnd(h); u.SendMessageW(w, 0x283, 6, 1); u.SendMessageW(w, 0x283, 2, 1 if on else 0); time.sleep(.5)


def cases(where, hwnd, read, clear):
    for what, start, keys, gap, want in (
            ("English keyboard", (False,), "hello dkssud ", .1, "hello " + HI),
            ("goes on in Korean", (False,), "dkssud tkfkdgo ", .1, HI + " " + LOVE),
            ("typed fast", (False,), "dkssudgktpdy tkfkdgo tkfka ", .02, HI2 + " " + LOVE + " " + PERSON),
            ("Korean keyboard in English mode", (True, False), "hello dkssud tkfka ", .1, "hello " + HI + " " + PERSON),
            ("English typed in Korean", (True, True), "dkssud hello world ", .1, HI + " hello world"),
            ("Korean typed right", (True, True), "so tkfka dkssud ", .1, MY + " " + PERSON + " " + HI),
            ("English typed right", (False,), "women can work on this ", .05, "women can work on this"),
            ("wrong fix, undone", (False,), "ok dkssud ~", .1, "ok dkssud"),
            ("fix key before Space", (False,), "ok dkssud~", .1, "ok " + HI)):
        clear(); layout(hwnd, *start)
        for c in keys:
            fix() if c == "~" else press(0x20 if c == " " else ord(c.upper()), gap=gap)
        time.sleep(1.8)
        got = read(); ok = got.strip() == want; good.append(ok)
        print("KO", where, "|", what, "|", "OK" if ok else "WRONG", ascii((got, want)), flush=True)


subprocess.Popen(["notepad.exe"]); time.sleep(3)
W = u.FindWindowW("Notepad", None); E = u.FindWindowExW(W, None, "Edit", None)


def text():
    b = ctypes.create_unicode_buffer(300); u.SendMessageW(E, 0xD, 300, ctypes.cast(b, ctypes.c_void_p)); return b.value


def click(x, y): u.SetCursorPos(x, y); u.mouse_event(2, 0, 0, 0, 0); u.mouse_event(4, 0, 0, 0, 0); time.sleep(.6)


def clear():
    press(0x1B); u.keybd_event(0x11, 29, 0, 0); press(0x41); u.keybd_event(0x11, 29, 2, 0); press(0x2E); click(400, 330)


u.MoveWindow(W, 100, 100, 700, 300, True); u.SetForegroundWindow(W); click(400, 330)
cases("Notepad", E, text, clear)
subprocess.run(["taskkill", "/f", "/im", "notepad.exe"], capture_output=True)
page = os.path.join(s.ROOT, "ime.html")
open(page, "w", encoding="utf-8").write("<!doctype html><meta charset=utf-8><title>T:</title><textarea autofocus style='width:95vw;height:80vh;font-size:30px' oninput=\"document.title='T:'+this.value\"></textarea>")
subprocess.Popen([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--no-first-run", "--no-default-browser-check", "--user-data-dir=" + os.path.join(s.ROOT, "cp"), "--window-position=100,100", "--window-size=800,500", "--app=file:///" + page.replace("\\", "/")]); time.sleep(9)
C = u.FindWindowW(None, "T:"); print("chrome window", C); u.SetForegroundWindow(C); click(400, 330)


def title():
    b = ctypes.create_unicode_buffer(300); u.GetWindowTextW(C, b, 300); return b.value.split("T:", 1)[-1]


cases("Chrome", C, title, clear)
app.kill()
for n in ("error.txt",):
    p = os.path.join(s.ROOT, "logs", n)
    if os.path.exists(p): print(open(p, encoding="utf-8", errors="replace").read()[-3000:])
print("RESULT:", "PASS" if all(good) else "FAIL")
sys.exit(0 if all(good) else 1)
