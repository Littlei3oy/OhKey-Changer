"""Keep awake > When? (src/ohkey_awake.py): always, one date or more, every week. Runs anywhere.
Prints RESULT: PASS or fails."""
import ctypes
import os
import sys
import time
import types
from datetime import date, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import ohkey_awake as aw

ini = {}
aw.ini_get = lambda k, d="": ini.get(k, d)
aw.ini_set = lambda k, v: ini.__setitem__(k, v)


def fresh(**more):
    ini.clear()
    ini.update({"ToolsOn": "qr,awake", "AwakeOn": "1"}, **more)


def at(d, h=12, m=0, s=0):
    return time.mktime((d.year, d.month, d.day, h, m, s, 0, 0, -1))


MON = date(2026, 12, 21)
fresh()                                                             # settings of v3.99 and older
assert aw.when() == "always" and aw.works_now()
fresh(AwakeHours="4")
assert aw.when() == "always" and aw.works_now()                     # hours were taken out in v4.0
# one day of the whole year
fresh()
aw.set_when("dates")
assert not aw.works_now() and aw.next_day() is None and not aw.over()   # nothing chosen yet: waits, does not go off
day = date(2027, 6, 5)
aw.set_dates([day])
assert ini["AwakeDates"] == "2027-06-05"
assert not aw.works_now(at(day) - 86400) and aw.works_now(at(day, 0)) and aw.works_now(at(day, 23, 59, 59))
assert not aw.works_now(at(day, 23, 59, 59) + 1) and aw.over(at(day, 23, 59, 59) + 1) and not aw.over(at(day))
assert aw.next_day(at(MON)) == day and aw.next_day(at(day)) is None
aw.set_dates([day, date(2027, 1, 1)])
assert aw.next_day(at(MON)) == date(2027, 1, 1) and aw.next_day(at(date(2027, 1, 1))) == day and not aw.over(at(date(2027, 2, 1)))
ini["AwakeDates"] = "x,,2027-13-99"
assert aw.dates() == []
# every week
fresh()
aw.set_when("weekly")
assert [aw.works_now(at(MON + timedelta(d))) for d in range(7)] == [True] * 5 + [False] * 2     # Monday to Friday to start with
aw.set_days({2})
assert aw.next_day(at(MON + timedelta(2))) == MON + timedelta(9)


class Stop(Exception):
    pass


def stop(_s):
    raise Stop


sent, said = [], []
ctypes.windll = types.SimpleNamespace(kernel32=types.SimpleNamespace(SetThreadExecutionState=lambda f: sent.append(f & 0xFFFFFFFF)))
aw.time = types.SimpleNamespace(time=time.time, sleep=stop)         # one round of the real thread per case


def round_():
    try:
        aw._loop(said.append)
    except Stop:
        pass
    return sent[-1]


AWAKE, SLEEPS = 0x80000001, 0x80000000
today = date.today()
for dates, want, on in (([today], AWAKE, "1"), ([today + timedelta(1)], SLEEPS, "1"), ([], SLEEPS, "1"),
                        ([today - timedelta(1)], SLEEPS, "0"), ([today - timedelta(1), today], AWAKE, "1")):
    fresh(AwakeWhen="dates")
    aw.set_dates(dates)
    said.clear()
    assert round_() == want and ini["AwakeOn"] == on and bool(said) == (on == "0"), (dates, sent, ini, said)
assert ini["AwakeOn"] == "1"
fresh(AwakeWhen="dates")
aw.set_dates([today - timedelta(3)])
round_()
assert aw.when() == "always" and aw.dates() == []                   # next time: a plain switch again
fresh(AwakeWhen="weekly", AwakeDays="".join(str(d) for d in range(7) if d != today.weekday()))
assert round_() == SLEEPS and ini["AwakeOn"] == "1"
# a countdown started in v3.99 still ends as promised, also after an update; the next time there is none
fresh(AwakeHours="4", AwakeUntil=str(int(time.time()) + 600))
assert round_() == AWAKE and ini["AwakeOn"] == "1"
ini["AwakeUntil"] = str(int(time.time()) - 5)
assert round_() == SLEEPS and ini["AwakeOn"] == "0"
aw.switch(True)
assert aw.until() == 0 and round_() == AWAKE
print("RESULT: PASS")
