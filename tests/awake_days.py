"""Keep awake on chosen weekdays (src/ohkey_awake.py). Runs anywhere. Prints RESULT: PASS or fails."""
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import ohkey_awake as aw

ini = {"ToolsOn": "qr,awake", "AwakeOn": "1"}
aw.ini_get = lambda k, d="": ini.get(k, d)
aw.ini_set = lambda k, v: ini.__setitem__(k, v)
MON = time.mktime((2026, 12, 21, 12, 0, 0, 0, 0, -1))              # a Monday
at = lambda d: MON + d * 86400
assert [aw.works_now(at(d)) for d in range(7)] == [True] * 7        # nothing chosen yet (every older version): every day
aw.set_days({0, 1, 2, 3, 4})
assert ini["AwakeDays"] == "01234"
assert [aw.works_now(at(d)) for d in range(7)] == [True] * 5 + [False] * 2
assert aw.next_day(at(5)) == 0 and aw.next_day(at(6)) == 0 and aw.next_day(at(4)) == 0 and aw.next_day(at(0)) == 1
aw.set_days({2})
assert aw.next_day(at(2)) == 2 and aw.next_day(at(3)) == 2          # only Wednesdays: a week later
late = time.mktime((2026, 12, 23, 23, 59, 59, 0, 0, -1))
assert aw.works_now(late) and not aw.works_now(late + 1)            # until midnight
aw.set_days(set(range(7)))
assert ini["AwakeDays"] == ""
ini["AwakeDays"] = "xyz"
assert aw.days() == set(range(7))                                   # a damaged value never switches it off
ini["AwakeOn"] = "0"
assert not aw.works_now(MON)
# what the thread tells Windows, one round per case
class Stop(Exception):
    pass


import ctypes
import types
sent = []


def fake(flags):
    sent.append(flags & 0xFFFFFFFF)


def stop(_s):
    raise Stop


ctypes.windll = types.SimpleNamespace(kernel32=types.SimpleNamespace(SetThreadExecutionState=fake))
today = time.localtime().tm_wday
sleep, aw.time.sleep = time.sleep, stop
try:
    for chosen, want in ((set(range(7)), 0x80000001), ({today}, 0x80000001), (set(range(7)) - {today}, 0x80000000)):
        ini.update(AwakeOn="1", AwakeScreen="0")
        aw.set_days(chosen)
        try:
            aw._loop(lambda text: None)
        except Stop:
            pass
        assert sent[-1] == want, (chosen, sent)
        assert ini["AwakeOn"] == "1"                                # the switch stays on and waits
finally:
    aw.time.sleep = sleep
print("RESULT: PASS")
