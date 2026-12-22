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
# keys between Thai that only finish a Thai letter (uh = ี้) are Thai; an English word next to Thai stays (23 Dec 2026)
T2E = {v: k for k, v in ok.E2T.items()}
th = lambda t: "".join(T2E[c] for c in t)
for parts, want in (([(True, th("ดีกว่าน")), (False, "uh"), (True, th("มั้ย") + " ")], "ดีกว่านี้มั้ย "),
                    ([(True, th("ดีกว่าน")), (False, "uh ")], "ดีกว่านี้ "),
                    ([(True, th("ไป")), (False, "ok ")], "ไปok "),
                    ([(True, th("ใช้")), (False, "ok"), (True, th("ได้") + " ")], "ใช้okได้ "),
                    ([(True, th("ี้") + " ")], "ี้ ")):      # only ี + ้ typed inside a word after a click
    got = mixed(parts)
    if got != want:
        bad.append((want, 0, got))
print("FAIL", bad) if bad else print("RESULT: PASS")
sys.exit(1 if bad else 0)
