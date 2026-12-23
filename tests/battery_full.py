"""Device batteries: "full" only when the level was seen going up (src/ohkey_battery.py). Runs anywhere.
Prints RESULT: PASS or exits with an error."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import ohkey_battery as bt

tmp = tempfile.mkdtemp()
bt._STATE, bt._WARN, bt.log = os.path.join(tmp, "b.json"), os.path.join(tmp, "w.json"), lambda t: None


class Fake:
    NAME, level = "fake", 100

    def read(self):
        return [{"device": "UGREEN BLE Mouse", "parts": {"main": self.level}}]


fake = Fake()
bt.READERS[:] = [fake]
clock = [1_000_000.0]
bt.time = type("T", (), {"time": staticmethod(lambda: clock[0]), "strftime": staticmethod(lambda *a: "")})


def step(level, days=0):
    clock[0] += 60 + days * 86400
    fake.level = level
    bt.check(lambda *a: None)
    return bt.LEVELS["UGREEN BLE Mouse"]["parts"]["main"]


assert not step(100).get("full_at"), "first seen at 100% is not 'just charged'"
p = step(40, 30)
assert bt.days_left(p, clock[0]) is None, "no guess of days left without a known start"
p = step(100, 1)
assert p["full_at"] == clock[0], "a jump up is a new battery"
assert "last_lasted_days" not in p
p = step(60, 20)
assert bt.days_left(p, clock[0]) == 30, bt.days_left(p, clock[0])
p = step(100, 10)
assert p["last_lasted_days"] == 30, p
with open(bt._STATE, "w") as f:                          # a file from v3.93, with a wrong "full" day
    json.dump({"M": {"seen": 1, "parts": {"main": {"pct": 100, "seen": 1, "full_at": 5}}}}, f)
assert bt._load()["M"]["parts"]["main"]["full_at"] is None
print("RESULT: PASS")
