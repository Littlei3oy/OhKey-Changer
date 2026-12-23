"""The real Oh!Key with a real input method (needs the language installed in Windows, 12 minutes on GitHub: run by hand).
python tests/ime_real.py ko|ja|zh"""
import ctypes, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import screenshots as s
import ohkey_pairs
from ctypes import wintypes as wt
u, code = s.u, sys.argv[1]
name, lang, mode, typed, meant = ohkey_pairs.IMES[code]
after = {"ko": (0x20,), "ja": (0x20, 0x0D), "zh": (0x20,)}[code]
s.ini("en", LayoutPair=code + "-en", ToolsOn="", ToolsPinned="")
app = subprocess.Popen([sys.executable, os.path.join(s.ROOT, "OhKey.pyw"), "--autostart"], cwd=s.ROOT); time.sleep(12)
u.FindWindowW.restype = u.FindWindowExW.restype = wt.HWND
u.FindWindowExW.argtypes = [wt.HWND, wt.HWND, wt.LPCWSTR, wt.LPCWSTR]
u.SendMessageW.argtypes = u.PostMessageW.argtypes = [wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_void_p]
u.LoadKeyboardLayoutW.restype = ctypes.c_void_p
imm = ctypes.WinDLL("imm32"); imm.ImmGetDefaultIMEWnd.restype = wt.HWND; imm.ImmGetDefaultIMEWnd.argtypes = [wt.HWND]
good = []

def press(vk, hold=0.03):
    u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), 0, 0); time.sleep(hold); u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), 2, 0); time.sleep(.08)

def fix():
    u.keybd_event(0x10, 42, 0, 0); time.sleep(.08)
    for _ in range(4): u.keybd_event(8, 14, 0, 0); time.sleep(.04)          # held: the key repeats
    u.keybd_event(8, 14, 2, 0); time.sleep(.03); u.keybd_event(0x10, 42, 2, 0); time.sleep(2.5)

def case(what, hwnd, read):
    for c in "ok " + typed: press(0x20 if c == " " else ord(c.upper()))
    time.sleep(.5); a = read(); fix()
    for v in after: press(v); time.sleep(.6)
    time.sleep(.5); b = read(); ok = b.strip() == "ok " + meant; good.append(ok)
    print("IME", code, what, "OK" if ok else "WRONG", ascii((a, b)), flush=True)

subprocess.Popen(["notepad.exe"]); time.sleep(3)
W = u.FindWindowW("Notepad", None); E = u.FindWindowExW(W, None, "Edit", None)
def text():
    b = ctypes.create_unicode_buffer(300); u.SendMessageW(E, 0xD, 300, ctypes.cast(b, ctypes.c_void_p)); return b.value
def click(x, y): u.SetCursorPos(x, y); u.mouse_event(2, 0, 0, 0, 0); u.mouse_event(4, 0, 0, 0, 0); time.sleep(.6)
u.MoveWindow(W, 100, 100, 700, 300, True); u.SetForegroundWindow(W); click(400, 250)
u.PostMessageW(E, 0x50, 0, u.LoadKeyboardLayoutW("00000409", 0)); time.sleep(1)
case("notepad, English keyboard", E, text)
u.SendMessageW(E, 0xC, 0, ctypes.cast(ctypes.c_wchar_p(""), ctypes.c_void_p)); click(400, 250)
im = imm.ImmGetDefaultIMEWnd(E)                                              # the input method itself, switched to English
u.SendMessageW(im, 0x283, 2, 0 if code != "ja" else 0); u.SendMessageW(im, 0x283, 6, 0) if code != "zh" else None; time.sleep(.6)
case("notepad, input method in English mode", E, text)
subprocess.run(["taskkill", "/f", "/im", "notepad.exe"], capture_output=True)
page = os.path.join(s.ROOT, "ime.html")
open(page, "w", encoding="utf-8").write("<!doctype html><meta charset=utf-8><title>T:</title><textarea autofocus style='width:95vw;height:80vh;font-size:30px' oninput=\"document.title='T:'+this.value\"></textarea>")
subprocess.Popen([r"C:\Program Files\Google\Chrome\Application\chrome.exe", "--no-first-run", "--no-default-browser-check", "--user-data-dir=" + os.path.join(s.ROOT, "cp"), "--window-position=100,100", "--window-size=800,500", "--app=file:///" + page.replace("\\", "/")]); time.sleep(9)
C = u.FindWindowW(None, "T:"); print("chrome window", C); u.SetForegroundWindow(C); click(400, 350)
def title():
    b = ctypes.create_unicode_buffer(300); u.GetWindowTextW(C, b, 300); return b.value.split("T:", 1)[-1]
u.PostMessageW(C, 0x50, 0, u.LoadKeyboardLayoutW("00000409", 0)); time.sleep(1)
case("chrome", C, title)
s.out("ime-%s-chrome.png" % code, s.png(s.ImageGrab.grab((0, 0, 1000, 700))))
app.kill()
print("RESULT:", "PASS" if all(good) else "FAIL")
