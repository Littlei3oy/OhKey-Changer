"""Oh!Key tool "Keep awake": while its switch is on, Windows does not go to sleep.
OhKey.ini: ToolsOn has "awake" = the tool is in use (shown in Tools); AwakeOn=1 = its switch is on;
AwakeHours = the chosen length (0 = until switched off); AwakeUntil=<unix time> ends it (0 = never);
AwakeScreen=1 keeps the screen on too. AwakeDays = the weekdays it works on, 0 = Monday ... 6 = Sunday
("01234" = Monday to Friday; empty = every day). On other days the switch stays on and waits. When the time is up only the switch goes off: the tool stays in
Tools and Quick access (before v3.92 the whole tool turned off and vanished from Quick access).
Works through SetThreadExecutionState from one thread that lives as long as Oh!Key, so quitting Oh!Key
always gives Windows its normal sleep back."""
import sys
import threading
import time

from ohkey_core import ini_get, ini_set

READY = sys.platform == "win32"
ES_CONTINUOUS, ES_SYSTEM, ES_DISPLAY = 0x80000000, 0x00000001, 0x00000002


def _tool_on():
    return "awake" in [x.strip() for x in ini_get("ToolsOn", "").split(",")]


def is_active():
    """the switch is on (and the tool is in use)"""
    return ini_get("AwakeOn", "0") == "1" and _tool_on()


def days():
    """the chosen weekdays, 0 = Monday; nothing usable in the file = every day"""
    got = {int(c) for c in ini_get("AwakeDays", "") if c in "0123456"}
    return got or set(range(7))


def set_days(chosen):
    ini_set("AwakeDays", "" if len(chosen) == 7 else "".join(str(d) for d in sorted(chosen)))


def works_now(now=None):
    """really keeping the computer awake at this moment: the switch is on and today is a chosen day"""
    return is_active() and time.localtime(now).tm_wday in days()


def next_day(now=None):
    """the weekday it starts working again (after today)"""
    today = time.localtime(now).tm_wday
    return next(d % 7 for d in range(today + 1, today + 8) if d % 7 in days())


def switch(on, hours=None):
    """turn keeping awake on (hours: 0 = until switched off, None = as last chosen) or off"""
    if hours is None:
        hours = chosen_hours()
    ini_set("AwakeHours", str(hours))
    ini_set("AwakeUntil", str(int(time.time() + hours * 3600)) if on and hours else "0")
    ini_set("AwakeOn", "1" if on else "0")


def chosen_hours():
    try:
        return int(ini_get("AwakeHours", "0") or 0)
    except ValueError:
        return 0


def until():
    try:
        return float(ini_get("AwakeUntil", "0") or 0)
    except ValueError:
        return 0.0


def _loop(notify):
    import ctypes
    k = ctypes.windll.kernel32
    k.SetThreadExecutionState.argtypes = [ctypes.c_uint32]
    last = None
    while True:
        try:
            if ini_get("AwakeOn", "0") == "1" and not _tool_on():
                switch(False)                           # the tool was taken out of use: do not start by itself later
            on, t = is_active(), until()
            if on and t and time.time() >= t:           # time is up: the switch goes off, the tool stays
                switch(False)
                on = False
                notify("Keep awake has ended: the computer sleeps as normal again")
            screen = ini_get("AwakeScreen", "0") == "1"
            on = on and works_now()                     # not today: the computer sleeps as normal
            want = (on, screen)
            if want != last:
                flags = ES_CONTINUOUS | ((ES_SYSTEM | (ES_DISPLAY if screen else 0)) if on else 0)
                k.SetThreadExecutionState(flags)
                last = want
        except Exception:
            pass
        time.sleep(5)


def start(notify=lambda text: None):
    if READY:
        threading.Thread(target=_loop, args=(notify,), daemon=True).start()
