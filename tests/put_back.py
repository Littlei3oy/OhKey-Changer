"""What Oh!Key changed in Windows can be put back (src/ohkey_network.py). Runs anywhere; the real change on a real Windows is
in tests/network_cards.py. Prints RESULT: PASS or fails."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ohkey_network as nw

store = {}
nw.ini_get, nw.ini_set = lambda k, d="": store.get(k, d), store.__setitem__


def card(name, metric, auto, idx=5, kind="lan"):
    return (name, metric, True, kind, idx, auto)


office = [card("Ethernet", 50, False), card("Wi-Fi", 35, True, 9, "wifi")]
assert not nw.changed(office)                                          # 50 was set by the office, not by us
nw.remember_before(office)
assert nw.before() == {"Ethernet": 50, "Wi-Fi": None}
ours = [card("Ethernet", 100, False), card("Wi-Fi", 3, False, 9, "wifi")]
assert nw.changed(ours)
nw.remember_before(ours)                                               # a second choice does not overwrite the first memory
assert nw.before() == {"Ethernet": 50, "Wi-Fi": None}
got = nw.back_commands(ours, nw.before())
assert [x.split("metric=")[1] for x in got] == ["50", "50", "automatic", "automatic"], got
nw.remember_before(ours + [card("Ethernet 2 & calc", 3, False, 12)])   # a new card, already with our number
assert nw.before()["Ethernet 2 & calc"] is None
assert all("calc" not in x for x in nw.back_commands([card("Ethernet 2 & calc", 3, False, 12)], nw.before()))   # names never reach cmd
nw.remember_before([card("Ethernet", 20, False)])                      # put back, then set by somebody else: a new "before"
assert nw.before() == {"Ethernet": 20}
store.clear()                                                          # chosen with v4.1 or older: nothing was remembered
assert nw.changed(ours) and all(x.endswith("automatic") for x in nw.back_commands(ours, nw.before()))
for bad in ("x", "[1]", '{"a": "1 & calc"}', '{"a": -1}', '{"a": 99999}', "null"):
    store["NetworkBefore"] = bad
    assert nw.before() == {}, bad
assert not nw.changed([])
print("RESULT: PASS")
