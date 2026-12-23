"""Keep awake > When? (src/ohkey_awake.py): always, one date or more, every week. Runs anywhere.
Prints RESULT: PASS or fails."""
import ctypes
import os
import sys
import time
import types
from datetime import date, datetime, timedelta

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


def start_day(now=None):
    t = aw.next_start(now)
    return t and t.date()


MON = date(2026, 12, 21)
fresh()                                                             # settings of v3.99 and older
assert aw.when() == "always" and aw.works_now()
fresh(AwakeHours="4")
assert aw.when() == "always" and aw.works_now()                     # hours were taken out in v4.0
# one day of the whole year
fresh()
aw.set_when("dates")
assert not aw.works_now() and start_day() is None and not aw.over()   # nothing chosen yet: waits, does not go off
day = date(2027, 6, 5)
aw.set_dates([day])
assert ini["AwakeDates"] == "2027-06-05"
assert not aw.works_now(at(day) - 86400) and aw.works_now(at(day, 0)) and aw.works_now(at(day, 23, 59, 59))
assert not aw.works_now(at(day, 23, 59, 59) + 1) and aw.over(at(day, 23, 59, 59) + 1) and not aw.over(at(day))
assert start_day(at(MON)) == day and start_day(at(day)) is None
aw.set_dates([day, date(2027, 1, 1)])
assert start_day(at(MON)) == date(2027, 1, 1) and start_day(at(date(2027, 1, 1))) == day and not aw.over(at(date(2027, 2, 1)))
ini["AwakeDates"] = "x,,2027-13-99"
assert aw.dates() == []
# every week
fresh()
aw.set_when("weekly")
assert [aw.works_now(at(MON + timedelta(d))) for d in range(7)] == [True] * 5 + [False] * 2     # Monday to Friday to start with
aw.set_days({2})
assert start_day(at(MON + timedelta(2))) == MON + timedelta(9)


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
# from - to, every day, more than one, and past midnight
TUE = MON + timedelta(1)
fresh(AwakeWhen="daily")
assert aw.times() == [(480, 1020)]                                  # to start with: 08:00 to 17:00
aw.set_times([(780, 1020), (480, 720), (1320, 360)])
assert ini["AwakeTimes"] == "08:00-12:00,13:00-17:00,22:00-06:00"
for h, m, want in ((5, 59, True), (6, 0, False), (7, 59, False), (8, 0, True), (11, 59, True), (12, 0, False), (13, 0, True),
                   (17, 0, False), (22, 0, True), (23, 59, True)):
    assert aw.works_now(at(TUE, h, m)) == want, (h, m)
assert aw.ends(at(TUE, 9)) == datetime(2026, 12, 22, 12) and aw.next_start(at(TUE, 9)) == datetime(2026, 12, 22, 13)
assert aw.ends(at(TUE, 23)) == datetime(2026, 12, 23, 6) and aw.next_start(at(TUE, 23)) == datetime(2026, 12, 23, 8)
aw.set_times([(480, 720), (720, 1020), (600, 780)])                 # touching and overlapping parts count as one
assert aw.ends(at(TUE, 9)) == datetime(2026, 12, 22, 17)
ini["AwakeTimes"] = "x,25:00-26:00,08:00-08:00,9-10.30"
assert aw.times() == [(540, 630)]
assert [aw.minutes(x) for x in ("8", "8:30", "8.30", "0830", "830", "24:00", "8:60", "", "abc")] == \
    [480, 510, 510, 510, 510, None, None, None, None]
# one date at a set time: goes off after it, also when the night ends the next morning
fresh(AwakeWhen="dates", AwakeDates="2027-01-05", AwakeAllDay="0", AwakeTimes="22:00-06:00")
D = date(2027, 1, 5)
assert [aw.works_now(at(D, h)) for h in (5, 21, 22)] == [False, False, True] and aw.works_now(at(D + timedelta(1), 5))
assert not aw.over(at(D + timedelta(1), 5)) and aw.over(at(D + timedelta(1), 6)) and aw.next_start(at(D, 23)) is None
fresh(AwakeWhen="dates", AwakeDates="2027-01-05", AwakeAllDay="0", AwakeTimes="08:00-09:00")
assert not aw.over(at(D, 10)) and aw.over(at(D + timedelta(1), 0))  # stays until midnight, so another time can still be chosen
# every week, all day: Monday to Friday is one part; a night from Friday still ends on Saturday
fresh(AwakeWhen="weekly")
assert aw.ends(at(TUE)) == datetime(2026, 12, 26) and aw.next_start(at(TUE)) == datetime(2026, 12, 28)
aw.set_days(set(range(7)))
assert aw.works_now(at(TUE)) and aw.ends(at(TUE)) is None           # every day, all day: no end to talk about
aw.set_days({4})
aw.set_all_day(False)
aw.set_times([(1320, 360)])
assert aw.works_now(at(MON + timedelta(5), 5)) and not aw.works_now(at(MON + timedelta(4), 5))
# a countdown started in v3.99 still ends as promised, also after an update; the next time there is none
fresh(AwakeHours="4", AwakeUntil=str(int(time.time()) + 600))
assert round_() == AWAKE and ini["AwakeOn"] == "1"
ini["AwakeUntil"] = str(int(time.time()) - 5)
assert round_() == SLEEPS and ini["AwakeOn"] == "0"
aw.switch(True)
assert aw.until() == 0 and round_() == AWAKE
print("RESULT: PASS")
