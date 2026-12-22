"""First key(s) of a word went out on the Thai layout, the rest on English (พemote) -> fixed to the English word.
A Thai word glued to an English one (ไปexcel) stays as typed. Run: python tests/mixed_layout.py"""
import os, sys
sys.argv = [sys.argv[0], os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim
ok = sim.ok


def mixed(parts):
    sim.OUT.clear(); ok.S.buf = ""; ok.S.lay = ""; ok.S.last_auto = ""
    for th, keys in parts:
        sim.state["thai"] = th
        for ch in keys:
            t = sim.state["thai"]
            if not ok.on_keydown(sim.VK[ch], False):
                sim.OUT.append(ok.E2T.get(ch, ch) if t else ch)
    return "".join(sim.OUT)


bad = []
for w in ("remote", "hello", "claude", "meeting", "excel"):
    for n in (1, 2):
        got = mixed([(True, w[:n]), (False, w[n:] + " ")])
        if got != w + " ":
            bad.append((w, n, got))
got = mixed([(True, "xy"), (False, "excel ")])
if got.endswith("excel ") is False or got.isascii():
    bad.append(("thai+excel", 0, got))
print("FAIL", bad) if bad else print("RESULT: PASS")
sys.exit(1 if bad else 0)
