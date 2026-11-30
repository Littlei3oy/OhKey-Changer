"""CI only (Windows runner): the real keyboard hook installs, and hook_check() runs without error."""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import ohkey_win as w

w.start_listener(lambda *a, **k: False, lambda: None)
time.sleep(2)
assert w.H["kb"], "no keyboard hook"
print("hook_check:", repr(w.hook_check()))
w.stop_listener()
print("hook smoke test: PASS")
