"""Oh!Key tool "Keep awake": while its switch is on, Windows does not go to sleep.
OhKey.ini: ToolsOn has "awake" = the tool is in use (shown in Tools); AwakeOn=1 = its switch is on;
AwakeUntil=<unix time> ends it (0 = never): only a countdown started in v3.99 or older still has one, and it ends
as promised. Choosing hours was taken out in v4.0: it counted from the click, not from when the computer was
turned on, and nobody could guess that;
AwakeScreen=1 keeps the screen on too. AwakeWhen = the answer to "When?":
  always = until switched off
  daily  = every day, only at AwakeTimes ("08:00-12:00,13:00-17:00"; "22:00-06:00" ends the next morning)
  dates  = only on AwakeDates ("2027-01-05,2027-01-06"); after the last one the switch goes off by itself
  weekly = every week on AwakeDays, 0 = Monday ... 6 = Sunday ("01234" = Monday to Friday)
  dates and weekly keep awake all day (midnight to midnight), or only at AwakeTimes when AwakeAllDay=0.
Outside the chosen days and times the switch stays on and waits.
When the time is up only the switch goes off: the tool stays in
Tools and Quick access (before v3.92 the whole tool turned off and vanished from Quick access).
Works through SetThreadExecutionState from one thread that lives as long as Oh!Key, so quitting Oh!Key
always gives Windows its normal sleep back."""
import re
import sys
import threading
import time
from datetime import date, datetime, timedelta

from ohkey_core import ini_get, ini_set

READY = sys.platform == "win32"
ES_CONTINUOUS, ES_SYSTEM, ES_DISPLAY = 0x80000000, 0x00000001, 0x00000002


def _tool_on():
    return "awake" in [x.strip() for x in ini_get("ToolsOn", "").split(",")]


def is_active():
    """the switch is on (and the tool is in use)"""
    return ini_get("AwakeOn", "0") == "1" and _tool_on()


WHEN = ("always", "daily", "dates", "weekly")


def when():
    w = ini_get("AwakeWhen", "")
    return w if w in WHEN else "always"                  # no line yet: set by v3.99 or older


def set_when(w):
    ini_set("AwakeWhen", w)
    if is_active():
        switch(True)                                     # a countdown from an older version ends here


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


def minutes(text):
    """"8", "8:30", "8.30" or "0830" as minutes after midnight; None = not a time"""
    m = re.fullmatch(r"\s*(\d{1,2})(?:[:.]?(\d{2}))?\s*", text)
    h, n = (int(m[1]), int(m[2] or 0)) if m else (99, 0)
    return h * 60 + n if h < 24 and n < 60 else None


def clock(m):
    return "%02d:%02d" % (m // 60 % 24, m % 60)


def times():
    """the chosen times as [(from, to)] in minutes, earliest first. Nothing chosen yet = 08:00 to 17:00"""
    out = set()
    for x in ini_get("AwakeTimes", "").split(","):
        a, _dash, b = x.partition("-")
        a, b = minutes(a), minutes(b)
        if a is not None and b is not None and a != b:
            out.add((a, b))
    return sorted(out) or [(480, 1020)]


def set_times(chosen):
    ini_set("AwakeTimes", ",".join(clock(a) + "-" + clock(b) for a, b in sorted(set(chosen))))


def all_day():
    return when() in ("dates", "weekly") and ini_get("AwakeAllDay", "1") != "0"


def set_all_day(on):
    ini_set("AwakeAllDay", "1" if on else "0")


def _spans(now):
    """when it works, from yesterday on (a night may have begun then), as [[start, end]]; what touches is joined"""
    first, w = now.date() - timedelta(1), when()
    if w == "dates":
        on = [d for d in dates() if d >= first]
    else:
        on = [first + timedelta(n) for n in range(10)]
        if w == "weekly":
            on = [d for d in on if d.weekday() in days()]
    parts = []
    for d in on:
        base = datetime(d.year, d.month, d.day)
        for a, b in [(0, 1440)] if all_day() else times():
            parts.append([base + timedelta(minutes=a), base + timedelta(minutes=b if b > a else b + 1440)])
    out = []
    for a, b in sorted(parts):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def _now(now):
    return datetime.fromtimestamp(time.time() if now is None else now)


def works_now(now=None):
    """really keeping the computer awake at this moment: the switch is on and this day and time count"""
    if not is_active():
        return False
    t = _now(now)
    return when() == "always" or any(a <= t < b for a, b in _spans(t))


def ends(now=None):
    """when the part it is in now ends; None = not working now, or no end within a week"""
    t = _now(now)
    if when() == "always":
        return None
    end = next((b for a, b in _spans(t) if a <= t < b), None)
    return end if end and end - t < timedelta(7) or when() == "dates" else None


def next_start(now=None):
    """when it starts working again after now; None = nothing is left"""
    t = _now(now)
    return None if when() == "always" else next((a for a, b in _spans(t) if a > t), None)


def over(now=None):
    """the last chosen date is behind us, and so is a night that began on it"""
    d, t = dates(), _now(now)
    return when() == "dates" and bool(d) and d[-1] < t.date() and not any(b > t for a, b in _spans(t))


def switch(on):
    """turn keeping awake on or off"""
    ini_set("AwakeUntil", "0")
    if on and over():
        set_dates([])                                    # old dates: ask again instead of going off at once
    ini_set("AwakeOn", "1" if on else "0")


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
            if on and over():                           # the last day is past: off, and next time it starts as a plain switch
                switch(False)
                set_dates([])
                ini_set("AwakeWhen", "always")
                on = False
                notify("Keep awake has ended: the computer sleeps as normal again")
            screen = ini_get("AwakeScreen", "0") == "1"
            on = on and works_now()                     # not this day or time: the computer sleeps as normal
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
