"""CI only (a throw-away Windows, after the build): what the uninstaller starts first, OhKey.exe --before-uninstall.
Nothing changed = it ends without a word. Our number in Windows = it asks, and No changes nothing, Yes puts it back.
    python tests/uninstall_ask.py dist/x64/OhKey.exe"""
import ctypes
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import ohkey_network as nw

u = ctypes.windll.user32
u.FindWindowW.restype = ctypes.c_void_p
u.PostMessageW.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_size_t, ctypes.c_size_t]
EXE = os.path.abspath(sys.argv[1])
idx = nw.interfaces()[0][4]


def number(n):
    subprocess.run([nw._NETSH, "interface", "ipv4", "set", "interface", str(idx), "metric=%s" % n], check=True)
    time.sleep(1)


def run(answer):
    """-> was there a question?"""
    p, asked, end = subprocess.Popen([EXE, "--before-uninstall"]), False, time.time() + 90
    while p.poll() is None and time.time() < end:
        titles = []
        cb = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(lambda h, _l: titles.append(h) or True)
        u.EnumWindows(cb, None)
        for h in titles:
            name, cls = ctypes.create_unicode_buffer(200), ctypes.create_unicode_buffer(50)
            u.GetWindowTextW(ctypes.c_void_p(h), name, 200)
            u.GetClassNameW(ctypes.c_void_p(h), cls, 50)
            if cls.value == "#32770" and name.value.startswith("Oh!Key") and u.IsWindowVisible(ctypes.c_void_p(h)):
                asked = True
                u.PostMessageW(h, 0x0111, answer, 0)            # WM_COMMAND: 6 = Yes, 7 = No
        time.sleep(0.3)
    assert p.poll() is not None, "still open after 90 s"
    return asked


number("automatic")
assert run(7) is False, "asked although nothing was changed"
number(nw.FIRST)
assert run(7) is True and nw.interfaces()[0][1] == nw.FIRST, nw.interfaces()
assert run(6) is True
end = time.time() + 30
while time.time() < end and nw.interfaces()[0][5] is not True:
    time.sleep(0.5)
assert nw.interfaces()[0][5] is True, nw.interfaces()
print("RESULT: PASS")
