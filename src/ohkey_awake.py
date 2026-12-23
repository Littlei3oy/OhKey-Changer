"""Oh!Key tool "Keep awake": while its switch is on, Windows does not go to sleep.
OhKey.ini: ToolsOn has "awake" = the tool is in use (shown in Tools); AwakeOn=1 = its switch is on;
AwakeHours = the chosen length (0 = until switched off); AwakeUntil=<unix time> ends it (0 = never);
AwakeScreen=1 keeps the screen on too. AwakeWhen = the answer to "When?":
  always = until switched off     hours  = for AwakeHours hours (ends at AwakeUntil)
  dates  = only on AwakeDates ("2027-01-05,2027-01-06"); after the last one the switch goes off by itself
  weekly = every week on AwakeDays, 0 = Monday ... 6 = Sunday ("01234" = Monday to Friday)
On a day that is not chosen the switch stays on and waits. A day is from midnight to midnight.
When the time is up only the switch goes off: the tool stays in
Tools and Quick access (before v3.92 the whole tool turned off and vanished from Quick access).
Works through SetThreadExecutionState from one thread that lives as long as Oh!Key, so quitting Oh!Key
always gives Windows its normal sleep back."""
import sys
import threading
import time
from datetime import date, timedelta

from ohkey_core import ini_get, ini_set

READY = sys.platform == "win32"
ES_CONTINUOUS, ES_SYSTEM, ES_DISPLAY = 0x80000000, 0x00000001, 0x00000002


def _tool_on():
    return "awake" in [x.strip() for x in ini_get("ToolsOn", "").split(",")]


def is_active():
    """the switch is on (and the tool is in use)"""
    return ini_get("AwakeOn", "0") == "1" and _tool_on()


WHEN = ("always", "hours", "dates", "weekly")


def when():
    w = ini_get("AwakeWhen", "")
    return w if w in WHEN else "hours" if chosen_hours() else "always"       # no line yet: set by v3.99 or older


def set_when(w):
    ini_set("AwakeWhen", w)
    if w == "hours" and not chosen_hours():
        ini_set("AwakeHours", "2")
    if is_active():
        switch(True)                                     # a new choice starts counting now


def days():
    """weekly: the chosen weekdays. Nothing chosen yet = Monday to Friday"""
    return {int(c) for c in ini_get("AwakeDays", "") if c in "0123456"} or {0, 1, 2, 3, 4}


def set_days(chosen):
    ini_set("AwakeDays", "".join(str(d) for d in sorted(chosen)))


def dates():
    """dates: the chosen dates, first one first"""
    out = set()
    for x in ini_get("AwakeDates", "").split(","):
        try:
            out.add(date.fromisoformat(x.strip()))
        except ValueError:
            pass
    return sorted(out)


def set_dates(chosen):
    ini_set("AwakeDates", ",".join(d.isoformat() for d in sorted(chosen)))


def works_now(now=None):
    """really keeping the computer awake at this moment: the switch is on and today counts"""
    if not is_active():
        return False
    today, w = date.fromtimestamp(time.time() if now is None else now), when()
    return today in dates() if w == "dates" else today.weekday() in days() if w == "weekly" else True


def next_day(now=None):
    """the date it starts working again after today; None = no date is left"""
    today, w = date.fromtimestamp(time.time() if now is None else now), when()
    if w == "dates":
        return next((d for d in dates() if d > today), None)
    return next(today + timedelta(n) for n in range(1, 8) if (today + timedelta(n)).weekday() in days())


def over(now=None):
    """the last chosen date is behind us"""
    d = dates()
    return when() == "dates" and bool(d) and d[-1] < date.fromtimestamp(time.time() if now is None else now)


def switch(on, hours=None):
    """turn keeping awake on (hours: as chosen when left out) or off"""
    if hours is not None:
        ini_set("AwakeHours", str(hours))
        ini_set("AwakeWhen", "hours" if hours else "always")
    timed = on and when() == "hours" and chosen_hours()
    ini_set("AwakeUntil", str(int(time.time() + chosen_hours() * 3600)) if timed else "0")
    if on and over():
        set_dates([])                                    # old dates: ask again instead of going off at once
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
            if on and over():                           # the day is past: off, and next time it starts as a plain switch
                switch(False)
                set_dates([])
                ini_set("AwakeWhen", "always")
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
