"""The real Oh!Key on a real Windows: whole lines typed in Notepad and Chrome, in every language it fixes. The owner can only try
Thai himself, so a language is offered only when every line here comes out exactly (Actions > ime.yml, by hand; Korean is
installed there first).   python tests/real_typing.py th|ru|uk|ar|he|ko"""
import ctypes, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import screenshots as s
from ctypes import wintypes as wt
u = s.u
CODE = sys.argv[1]
# the first word: keys, text; another word: keys, text; keyboard
HI_K, HI, W2_K, W2, KLID = {
    "th": ("l;ylfu", "\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35", "vtwi", "\u0e2d\u0e30\u0e44\u0e23", "0000041e"),
    "ru": ("ghbdtn", "\u043f\u0440\u0438\u0432\u0435\u0442", "cgfcb,j", "\u0441\u043f\u0430\u0441\u0438\u0431\u043e", "00000419"),
    "uk": ("ghbdsn", "\u043f\u0440\u0438\u0432\u0456\u0442", "lzre.", "\u0434\u044f\u043a\u0443\u044e", "00020422"),
    "ar": ("lvpfh", "\u0645\u0631\u062d\u0628\u0627", "a;vh", "\u0634\u0643\u0631\u0627", "00000401"),
    "he": ("akuo", "\u05e9\u05dc\u05d5\u05dd", ",usv", "\u05ea\u05d5\u05d3\u05d4", "0000040d"),
    "ko": ("dkssudgktpdy", "\uc548\ub155\ud558\uc138\uc694", "tkfkdgo", "\uc0ac\ub791\ud574", "00000412")}[CODE]
s.ini("en", LayoutPair=CODE + "-en", ToolsOn="", ToolsPinned="")
app = subprocess.Popen([sys.executable, os.path.join(s.ROOT, "OhKey.pyw"), "--autostart"], cwd=s.ROOT); time.sleep(12)
u.FindWindowW.restype = u.FindWindowExW.restype = wt.HWND
u.FindWindowExW.argtypes = [wt.HWND, wt.HWND, wt.LPCWSTR, wt.LPCWSTR]
u.SendMessageW.argtypes = u.PostMessageW.argtypes = [wt.HWND, wt.UINT, ctypes.c_size_t, ctypes.c_void_p]
u.LoadKeyboardLayoutW.restype = ctypes.c_void_p
u.GetKeyboardLayout.restype = ctypes.c_void_p
imm = ctypes.WinDLL("imm32"); imm.ImmGetDefaultIMEWnd.restype = wt.HWND; imm.ImmGetDefaultIMEWnd.argtypes = [wt.HWND]
good = []
VKS = {";": 0xBA, "[": 0xDB, "]": 0xDD, "'": 0xDE, ",": 0xBC, ".": 0xBE, "/": 0xBF, " ": 0x20, "-": 0xBD, "?": 0xBF, ":": 0xBA, "=": 0xBB}


def press(vk, hold=0.02, gap=0.08):
    u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), 0, 0); time.sleep(hold); u.keybd_event(vk, u.MapVirtualKeyW(vk, 0), 2, 0); time.sleep(gap)


def fix():
    u.keybd_event(0x10, 42, 0, 0); time.sleep(.08)
    for _ in range(4): u.keybd_event(8, 14, 0, 0); time.sleep(.04)          # held: the key repeats
    u.keybd_event(8, 14, 2, 0); time.sleep(.03); u.keybd_event(0x10, 42, 2, 0); time.sleep(1.5)


def layout(h, other, on=True):
    u.PostMessageW(h, 0x50, 0, u.LoadKeyboardLayoutW(KLID if other else "00000409", 0)); time.sleep(1)
    if other and CODE == "ko":
        w = imm.ImmGetDefaultIMEWnd(h); u.SendMessageW(w, 0x283, 6, 1); u.SendMessageW(w, 0x283, 2, 1 if on else 0); time.sleep(.5)


def cases(where, hwnd, read, clear):
    todo = [("English keyboard", (False,), "hello %s " % HI_K, .1, "hello " + HI),
            ("goes on in the language", (False,), "%s %s " % (HI_K, W2_K), .1, HI + " " + W2),
            ("typed fast", (False,), "%s %s %s " % (HI_K, W2_K, HI_K), .03, HI + " " + W2 + " " + HI),
            ("English typed on the other keyboard", (True,), "%s hello world " % HI_K, .1, HI + " hello world"),
            ("the language typed right", (True,), "%s %s " % (W2_K, HI_K), .1, W2 + " " + HI),
            ("English typed right", (False,), "women can work on this ", .05, "women can work on this"),
            ("wrong fix, undone", (False,), "ok %s ~" % HI_K, .1, "ok " + HI_K)]
    if CODE != "th":                                                        # Thai is fixed while typing: nothing left to do by hand
        todo.append(("fix key before Space", (False,), "ok %s~" % HI_K, .1, "ok " + HI))
    if CODE == "th":                                                        # found by tests/benchmark.py, v4.22
        todo += [("signs after English", (False,), "is it ok? do: first: go, now ", .1, "is it ok? do: first: go, now"),
                 ("a sign inside Thai", (True,), "wx3d]y[ ", .1, "\u0e44\u0e1b-\u0e01\u0e25\u0e31\u0e1a"),        # the - of that keyboard is the key 3
                 ("numbers on the Thai keyboard", (True,), "12,480 0.912 081-234-5678 ", .1, "12,480 0.912 081-234-5678"),
                 ("joined English words", (False,), "bag-of-words feature/login run.sh ", .1, "bag-of-words feature/login run.sh"),
                 ("English with a slip", (False,), "despide realky ", .1, "despide realky"),
                 # < and > = the keyboard jumps to English / to Thai by itself, in the middle of a word (v4.24)
                 ("the keyboard jumps twice", (True,), "[<jk'=j>;'m<yh'q ", .1, "\u0e1a\u0e48\u0e32\u0e07\u0e0a\u0e48\u0e27\u0e07\u0e17\u0e31\u0e49\u0e07\u0e46"),
                 ("falls back after a fix", (False,), "l;ylfu<[k' ", .1, HI + "\u0e1a\u0e32\u0e07"),
                 # * = the arrows Left and Right, ~ = the fix key (Shift+Backspace): the word stays "cfo" by itself, the key makes it Thai
                 ("fix key after a click", (False,), "ok cfo|~", .1, "ok \u0e41\u0e14\u0e19"),
                 ("fix key after an arrow", (False,), "ok cfo*~", .1, "ok \u0e41\u0e14\u0e19"),
                 # | = a mouse click behind the text, in the middle of a word: "\u0e48\u0e32" must not become "jk" (v4.25, the owner's words)
                 ("a click inside a Thai word", (True,), ";|jkditm[ ", .1, "\u0e27\u0e48\u0e32\u0e01\u0e23\u0e30\u0e17\u0e1a"),
                 ("English after a click, without Space", (True,), "|remote", .1, "remote"),
                 ("English on the Thai keyboard after a click", (True,), "|hello ", .1, "hello"),
                 ("a user name with a number", (False,), "daniel800v ", .1, "daniel800v"),
                 ("a number inside Thai", (True,), "ik8k<100>[km ", .1, "\u0e23\u0e32\u0e04\u0e32100\u0e1a\u0e32\u0e17"),
                 # last: a word fixed by hand twice is learned, and then no longer waits for the key
                 ("fix key twice = back", (False,), "ok cfo|~~", .1, "ok cfo"),
                 ("fix key", (False,), "cfo~", .1, "\u0e41\u0e14\u0e19")]
    if CODE == "ko":
        todo += [("Korean keyboard in English mode", (True, False), "hello %s %s " % (HI_K, W2_K), .1, "hello " + HI + " " + W2),
                 ("a Korean word that is English too", (True,), "so %s " % W2_K, .1, "\ub0b4 " + W2)]
    for what, start, keys, gap, want in todo:
        for f in ("ignore_words.txt",):                                     # what an earlier line taught it
            if os.path.exists(os.path.join(s.ROOT, f)): open(os.path.join(s.ROOT, f), "w").close()
        time.sleep(2.2); clear(); layout(hwnd, *start)
        for c in keys:
            if c == "|": time.sleep(.6); click(400, 330); continue
            if c == "*":
                for v in (0x25, 0x27): u.keybd_event(v, 0, 1, 0); u.keybd_event(v, 0, 3, 0); time.sleep(.1)
                continue
            if c == "~":
                u.keybd_event(0x10, 0, 0, 0); u.keybd_event(0x08, 0, 0, 0); u.keybd_event(0x08, 0, 2, 0); u.keybd_event(0x10, 0, 2, 0)
                time.sleep(1.2); continue
            if c in "<>": time.sleep(.6); layout(hwnd, c == ">"); continue
            if c in "?:": u.keybd_event(0x10, 42, 0, 0); time.sleep(.03)
            fix() if c == "~" else press(VKS.get(c) or ord(c.upper()), gap=gap)
            if c in "?:": u.keybd_event(0x10, 42, 2, 0); time.sleep(.05)
        time.sleep(1.8)
        got = read(); ok = got.strip() == want; good.append(ok)
        print("TYPED", CODE, where, "|", what, "|", "OK" if ok else "WRONG", ascii((got, want)), flush=True)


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


def password_box():
    """a standard password box of a Windows program: every key does what it always does, and nothing is learned (v4.23)"""
    import threading
    box = {}

    def window():
        u.CreateWindowExW.restype = wt.HWND
        u.CreateWindowExW.argtypes = [wt.DWORD, wt.LPCWSTR, wt.LPCWSTR, wt.DWORD] + [ctypes.c_int] * 4 + [wt.HWND, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
        box["h"] = u.CreateWindowExW(8, "EDIT", "", 0x10CF0000 | 0x20 | 0x80, 100, 100, 600, 200, None, None, None, None)     # ES_PASSWORD, on top
        m = wt.MSG()
        while u.GetMessageW(ctypes.byref(m), None, 0, 0) > 0:
            u.TranslateMessage(ctypes.byref(m)); u.DispatchMessageW(ctypes.byref(m))
    threading.Thread(target=window, daemon=True).start(); time.sleep(2)
    h = box["h"]; u.SetForegroundWindow(h); click(400, 200); layout(h, False)
    for turn, (keys, want) in enumerate([("l;ylfu ", "l;ylfu "), ("l;ylfu~", "l;"), ("l;ylfu~", "l;")]):       # ~ = the fix key held: four letters go
        u.SendMessageW(h, 0xC, 0, ctypes.cast(ctypes.c_wchar_p(""), ctypes.c_void_p))
        for c in keys: fix() if c == "~" else press(VKS.get(c) or ord(c.upper()), gap=.1)
        time.sleep(1)
        b = ctypes.create_unicode_buffer(100); u.SendMessageW(h, 0xD, 100, ctypes.cast(b, ctypes.c_void_p))
        good.append(b.value == want); print("TYPED", CODE, "password box", turn, "OK" if good[-1] else "WRONG", ascii((b.value, want)), flush=True)
    p = os.path.join(s.ROOT, "always_fix.txt")
    good.append(not os.path.exists(p) or "l;ylfu" not in open(p, encoding="utf-8").read()); print("nothing learned:", good[-1], flush=True)
    u.PostMessageW(h, 0x10, 0, None); time.sleep(1)


if CODE == "th":
    password_box()
page = os.path.join(s.ROOT, "ime.html")
open(page, "w", encoding="utf-8").write("<!doctype html><meta charset=utf-8><title>T:</title><textarea autofocus style='width:95vw;height:80vh;font-size:30px' oninput=\"document.title='T:'+this.value\"></textarea>")


def titles():
    out = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, wt.HWND, wt.LPARAM)
    def each(h, _l):
        b = ctypes.create_unicode_buffer(200); u.GetWindowTextW(h, b, 200)
        if u.IsWindowVisible(h) and b.value: out.append((h, b.value))
        return True
    u.EnumWindows(each, 0); return out


C, BROWSER = None, ""
for BROWSER, exe in (("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"), ("Chrome", r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
                     ("Edge", r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")):
    subprocess.Popen([exe, "--no-first-run", "--no-default-browser-check", "--disable-gpu", "--user-data-dir=" + os.path.join(s.ROOT, "cp-" + BROWSER),
                      "--window-position=100,100", "--window-size=800,500", "--app=file:///" + page.replace("\\", "/")])
    end = time.time() + 45
    while not C and time.time() < end:
        time.sleep(1); C = next((h for h, t in titles() if t.startswith("T:")), None)
    print("browser", BROWSER, C, ascii([t for _h, t in titles()]), flush=True)
    if C: break
    s.out("no-window.png", s.png(s.ImageGrab.grab()))
    subprocess.run(["taskkill", "/f", "/im", os.path.basename(exe)], capture_output=True); time.sleep(2)
time.sleep(4); u.SetForegroundWindow(C); click(400, 330)


def title():
    b = ctypes.create_unicode_buffer(300); u.GetWindowTextW(C, b, 300); return b.value.split("T:", 1)[-1]


cases(BROWSER, C, title, clear)
app.kill()
for n in ("error.txt",):
    p = os.path.join(s.ROOT, "logs", n)
    if os.path.exists(p): print(open(p, encoding="utf-8", errors="replace").read()[-3000:])
print("RESULT:", "PASS" if all(good) else "FAIL")
sys.exit(0 if all(good) else 1)
