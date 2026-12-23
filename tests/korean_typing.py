"""Whole lines typed with Korean chosen, through the real key handling (fake keyboard: tests/sim.py). The text must come out as
the person meant it, also when the next word is typed before Windows has switched the input method. Runs anywhere."""
import os
import sys

sys.argv = [sys.argv[0]]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim                                                           # noqa: E402
import ohkey_pairs as P                                              # noqa: E402
import ohkey_engine as en                                            # noqa: E402

ok, OUT, st = sim.ok, sim.OUT, sim.state
en.set_pair("ko")
box = {"done": "", "open": "", "pending": [], "slow": False}         # finished text, keys of the word being put together


def flush():
    box["done"], box["open"] = box["done"] + P.compose(box["open"]), ""


def put(ch):                                                         # the text box with the Korean input method of Windows
    if st["thai"] and P.PAIRS_KO.match(ok.E2T.get(ch, ch)):
        box["open"] += ok.E2T[ch]
    else:
        flush()
        box["done"] += ch


def bs(n):
    for _ in range(n):
        if box["open"]:
            t = P.compose(box["open"])
            box["done"], box["open"] = box["done"] + t[:-1], P.jamo_of(t[-1])[:-1]
        else:
            box["done"] = box["done"][:-1]


def text(t):
    flush()
    box["done"] += t


class Thread:                                                        # the work waits until the test lets it run
    def __init__(self, target, daemon=None, args=()):
        self.run = target

    def start(self):
        box["pending"].append(self.run) if box["slow"] else self.run()


ok.threading = type("T", (), {"Thread": Thread, "Timer": ok.threading.Timer})
ok.send_bs, ok.send_text, ok.send_space, ok.send_enter = bs, text, lambda: put(" "), lambda: text("\n")
ok.ime_set = lambda on: st.__setitem__("thai", on) or True
ok.fg_is_thai = lambda: st["thai"]


def press(ch, again=False):
    vk = sim.VK.get(ch.lower(), 0x0D if ch == "\n" else 0x08)
    down, ok.down = ok.down, (lambda v: v == 0x10 and ch.isupper())
    blocked = ok.on_keydown(vk, False, None, again)
    ok.down = down
    if not blocked:
        bs(1) if ch == "\b" else put(ch)


ok.replay = lambda vk, shift: press({v: k for k, v in sim.VK.items()}.get(vk, "\n" if vk == 0x0D else "\b"), True)


def line(keys, korean=False, late=0):
    """late = the next so many keys come before Windows is ready"""
    box.update(done="", open="", pending=[], slow=bool(late))
    st["thai"], ok.S.buf, ok.S.lay, ok.S.last_auto = korean, "", "", ""
    wait = late
    for ch in keys:
        if ch == "~":                                                # the fix key
            ok.manual_convert()
        else:
            press(ch)
        if box["pending"]:
            wait -= 1
            if wait < 0:
                while box["pending"]:
                    box["pending"].pop(0)()
                wait = late
    while box["pending"]:
        box["pending"].pop(0)()
    flush()
    return box["done"]


for late in (0, 1, 3, 9, 40):
    for keys, start, want in (
            ("hello dkssud ", False, "hello \uc548\ub155 "),
            ("dkssud ", False, "\uc548\ub155 "),
            ("dkssudgktpdy gksrnr tkfkdgo ", False, "\uc548\ub155\ud558\uc138\uc694 \ud55c\uad6d \uc0ac\ub791\ud574 "),   # fast: the next words come in Korean
            ("hello world ", True, "hello world "),                  # typed in Korean, meant English
            ("dkssud hello dkssud ", True, "\uc548\ub155 hello \uc548\ub155 "),
            ("dkssud\n", False, "\uc548\ub155\n"),
            ("dkssux\bd ", False, "\uc548\ub155 "),
            ("women can work ", False, "women can work "),
            ("so work tkfka ", True, "\ub0b4 work \uc0ac\ub78c ")):
        got = line(keys, start, late)
        assert got == want, (late, keys, ascii(got), ascii(want))
assert line("dkssud ~") == "dkssud ", line("dkssud ~")               # wrong fix: the fix key puts it back
assert line("ok dkssud~") == "ok \uc548\ub155", ascii(line("ok dkssud~"))  # and does it by hand, before Space
print("RESULT: PASS")
