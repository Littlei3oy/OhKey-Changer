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
w.stop_listener()
os.environ["_PYI_APPLICATION_HOME_DIR"] = r"C:\gone"            # what a running OhKey.exe passes on
env = w.clean_env()
assert "_PYI_APPLICATION_HOME_DIR" not in env and env["PYINSTALLER_RESET_ENVIRONMENT"] == "1", "clean_env"
print("hook smoke test: PASS")
