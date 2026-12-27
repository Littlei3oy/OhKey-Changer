"""Shift+Backspace in every situation: right after the word, after a click, an arrow key, another window; and it must
delete one letter as always when the word on screen is not the one that was typed. The screen is sim.OUT.
Prints RESULT: PASS or the failures."""
import os
import sys
import time

sys.argv = sys.argv[:1] + [os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim

ok, bad, win = sim.ok, [], {"id": 1}
ok.fg_id = lambda: win["id"]
ok.fg_title = lambda: "Notepad"
ok.unselect_right = lambda: None
answer = {"as": "text"}
ok.read_left = lambda n: {"text": "".join(sim.OUT[-n:]), "nothing": "", "picture": None}[answer["as"]]
ok.S.mode, ok.S.learn = "Manual", False
ok.held_mods = lambda alt: frozenset({"shift"}) if shift["on"] else frozenset()
shift = {"on": False}
FIX = ok.S.hot.setdefault("FixKey", (frozenset({"shift"}), 8))


def key(vk):
    ok.OPT["held"] = None
    return ok.on_keydown(vk, False)


def run(thai, typed, event, want, again=None):
    sim.OUT.clear(); ok.S.buf = ok.S.lay = ok.S.last_auto = ok.S.forgot = ""; ok.S.at_start = True; ok.OPT["selected"] = False
    sim.state["thai"], win["id"], answer["as"] = thai, 1, "text"
    for ch in typed:
        if not key(sim.VK[ch]):
            sim.OUT.append(ok.E2T.get(ch, ch) if thai else ch)
    if event:
        event()
    for _ in range(2 if again else 1):
        shift["on"] = True
        key(FIX[1])
        shift["on"] = False
        end = time.time() + 3
        while ok.S.ime_busy and time.time() < end:
            time.sleep(0.005)
    got = "".join(sim.OUT)
    if got != want:
        bad.append((typed, getattr(event, "__name__", ""), got, want))


def click(): ok.on_mouse()
def arrow(): key(0x25); key(0x27)
def ctrl_s():
    real, ok.down = ok.down, lambda vk: vk == 0x11
    key(0x53); ok.down = real
def popup(): ok.S.fg_changed = True                              # a window came and went
def other_window(): win["id"] = 2
def moved(): ok.on_mouse(); sim.OUT[:] = list("something else")    # the click was in another place
def no_answer(): ok.on_mouse(); answer["as"] = "nothing"
def picture(): ok.on_mouse(); answer["as"] = "picture"
def selected(): ok.on_mouse(); ok.OPT["selected"] = True


for ev in (None, click, arrow, ctrl_s, popup):
    run(False, "l;ylfu", ev, "\u0e2a\u0e27\u0e31\u0e2a\u0e14\u0e35")
    run(True, "hello", ev, "hello")
    run(False, "ok cfo ", ev, "ok \u0e41\u0e14\u0e19 ")
    run(False, "cfo", ev, "cfo", again=True)                      # twice = back
run(False, "cfo", other_window, "cf")                            # never reads in a window it was not typed in
run(False, "cfo", moved, "something els")
run(False, "cfo", no_answer, "cfo")                              # nothing deleted when the program does not answer
run(False, "cfo", picture, "cf")                                 # a copied picture is never lost
run(False, "cfo", selected, "cf")                                # (deletes the selection, as Backspace does)
run(False, "", None, "")

# another window: the letters typed there are never mixed with the ones before, even before the watch thread notices
sim.OUT.clear(); ok.S.buf = ok.S.lay = ""; win["id"] = 1; sim.state["thai"] = False
key(sim.VK["a"]); win["id"] = 2; key(sim.VK["b"])
if ok.S.buf != "b":
    bad.append(("window", "", ok.S.buf, "b"))
print("FAIL", bad) if bad else print("RESULT: PASS")
sys.exit(bool(bad))
