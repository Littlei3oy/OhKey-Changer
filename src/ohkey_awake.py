"""Oh!Key tool "Keep awake" (like PowerToys Awake): while the tool is on, Windows does not go to sleep.
OhKey.ini: ToolsOn has "awake"; AwakeScreen=1 keeps the screen on too; AwakeUntil=<unix time> ends it
(0 = until the tool is turned off). When the time is up the tool turns itself off.
Works through SetThreadExecutionState from one thread that lives as long as Oh!Key, so quitting Oh!Key
always gives Windows its normal sleep back."""
import sys
import threading
import time

from ohkey_core import ini_get, ini_set

READY = sys.platform == "win32"
ES_CONTINUOUS, ES_SYSTEM, ES_DISPLAY = 0x80000000, 0x00000001, 0x00000002
STATE = {"on": False, "screen": False, "until": 0}


def _on():
    return "awake" in [x.strip() for x in ini_get("ToolsOn", "").split(",")]


def until():
    try:
        return float(ini_get("AwakeUntil", "0") or 0)
    except ValueError:
        return 0.0


def status_text():
    """one plain line for Settings and the panel"""
    if not STATE["on"]:
        return "Off: the computer sleeps as set in Windows"
    t = STATE["until"]
    end = "" if not t else " until " + time.strftime("%H:%M", time.localtime(t))
    return ("Keeping the computer and screen awake" if STATE["screen"] else "Keeping the computer awake") + end


def _loop(notify):
    import ctypes
    k = ctypes.windll.kernel32
    k.SetThreadExecutionState.argtypes = [ctypes.c_uint32]
    last = None
    while True:
        try:
            on, t = _on(), until()
            if on and t and time.time() >= t:          # time is up: turn the tool off
                ini_set("ToolsOn", ",".join(x for x in ini_get("ToolsOn", "").split(",") if x.strip() and x.strip() != "awake"))
                ini_set("AwakeUntil", "0")
                on = False
                notify("Keep awake has ended: the computer sleeps as normal again")
            screen = ini_get("AwakeScreen", "0") == "1"
            want = (on, screen)
            if want != last:
                flags = ES_CONTINUOUS | ((ES_SYSTEM | (ES_DISPLAY if screen else 0)) if on else 0)
                k.SetThreadExecutionState(flags)
                last = want
            STATE.update(on=on, screen=screen, until=t if on else 0)
        except Exception:
            pass
        time.sleep(5)


def start(notify=lambda text: None):
    if READY:
        threading.Thread(target=_loop, args=(notify,), daemon=True).start()
