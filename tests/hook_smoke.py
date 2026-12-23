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
# Settings > Layouts: our key maps are the same as the real Windows keyboards
import ohkey_pairs                                               # noqa: E402

wrong = []
for code, (name, lang, klid, _letters, _keys) in ohkey_pairs.PAIRS.items():
    if code == "ko":                                            # an input method: Windows gives no letters per key
        continue
    w.use_layout(lang, klid)
    assert (w.LAYOUT["hkl"] or 0) & 0xFFFF == lang, (name, w.LAYOUT)
    real, ours = w.layout_chars(), ohkey_pairs.key_map(code)
    diff = {k: (ours[k], v) for k, v in real.items() if ours[k] != v}
    print(ascii((name, len(real), diff)))
    wrong += [(code, k) for k in diff if k.isalpha() or k in ";',.[]`"]
assert not wrong, wrong
w.use_layout(0x041E, "0000041E")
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
