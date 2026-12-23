"""CI only (Windows runner): the real keyboard hook installs, and hook_check() runs without error."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import ohkey_win as w

w.start_listener(lambda *a, **k: False, lambda: None)
time.sleep(2)
assert w.H["kb"], "no keyboard hook"
print("hook_check:", repr(w.hook_check()))
# Tools > Mouse buttons: a real side-button click goes through the hook and comes out as the chosen keys
sent, real = [], w.send
w.send = lambda inputs: (sent.append([(i.u.ki.wVk, bool(i.u.ki.dwFlags & 2)) for i in inputs]), real(inputs))


def click():
    del sent[:]
    for flag in (0x0080, 0x0100):                               # XDOWN, XUP of the first side button
        w.user32.mouse_event(flag, 0, 0, 1, 0)
        time.sleep(0.2)
    time.sleep(0.6)
    return [x for part in sent for x in part]


w.OPT["mousemap"] = {5: (0x10, 0x87, 0x86)}                     # together (Shift, F24, F23): held until the click ends
assert click() == [(0x10, False), (0x87, False), (0x86, False), (0x86, True), (0x87, True), (0x10, True)], sent
w.OPT["mousemap"] = {5: ((0x10, 0x87), (0x86,))}                # one after another: each let go before the next
assert click() == [(0x10, False), (0x87, False), (0x87, True), (0x10, True), (0x86, False), (0x86, True)], sent
w.OPT["mousemap"] = {}
assert click() == []
w.stop_listener()
os.environ["_PYI_APPLICATION_HOME_DIR"] = r"C:\gone"            # what a running OhKey.exe passes on
env = w.clean_env()
assert "_PYI_APPLICATION_HOME_DIR" not in env and env["PYINSTALLER_RESET_ENVIRONMENT"] == "1", "clean_env"
print("hook smoke test: PASS")
