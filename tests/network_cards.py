"""Network priority: which cards count as cable or Wi-Fi (src/ohkey_network.py). The rules run anywhere; on
Windows it also reads this computer's real cards. Prints RESULT: PASS or exits with an error."""
import os
import sys
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
import ohkey_network as nw

PCI, USB = "PCI\\VEN_10EC&DEV_8168", "USB\\VID_0BDA&PID_8153"
for want, args in [("lan", ("Ethernet", None, PCI)), ("wifi", ("Wi-Fi", 2, PCI)), ("lan", ("Office", None, USB)),
                   ("wifi", ("Home net", 2, USB)), ("wifi", ("Wireless Network Connection", None, "")),
                   (None, ("Ethernet 3", None, "ROOT\\NET\\0000")), (None, ("vEthernet (WSL)",)), ("lan", ("Ethernet", None, "VMBUS\\{f8615163}")),
                   (None, ("Wi-Fi 2", None, "{5d624f94-8850-40c3-a3fa-a4fd2080baf3}\\vwifimp_wfd")),
                   (None, ("Local Area Connection* 1",)), (None, ("Loopback Pseudo-Interface 1",)),
                   (None, ("Bluetooth Network Connection", 7, "BTH\\MS_BTHPAN")), ("lan", ("Ethernet",))]:
    assert nw.kind_of(*args) == want, (args, nw.kind_of(*args), want)
OUT = """
Idx     Met         MTU          State                Name
---  ----------  ----------  ------------  ---------------------------
  1          75  4294967295  connected     Loopback Pseudo-Interface 1
 12           5        1500  connected     Office
 15          50        1500  disconnected  Home net
 20           1        1500  connected     Ethernet 3
"""
rows = nw.parse(OUT, {"Office": (None, PCI), "Home net": (2, PCI), "Ethernet 3": (None, "ROOT\\NET\\0000")})
assert rows == [("Office", 5, True, "lan", 12), ("Home net", 50, False, "wifi", 15)], rows
assert {k: v for k, v in nw.info(rows).items() if k not in ("cards", "weak", "away")} == {"lan": True, "wifi": False, "using": "lan", "choice": "lan", "own": []}, nw.info(rows)
# chosen with only the cable there, then a USB Wi-Fi is plugged in with Windows' own number (25-75)
cable = ("Ethernet", 25, True, "lan", 12)
assert nw.info([cable])["choice"] == "auto"
for kind, metric in (("wifi", nw.SECOND), ("lan", nw.FIRST)):
    cmds = nw.commands(kind, [cable])
    assert sum(c.endswith("metric=%d" % metric) for c in cmds) == 2, cmds          # IPv4 and IPv6
    after = [("Ethernet", metric, True, "lan")]
    assert nw.info(after)["choice"] == kind
    for auto in (25, 35, 50, 75):
        i = nw.info(after + [("Wi-Fi", auto, True, "wifi")])
        assert i["choice"] == kind and i["using"] == kind, (kind, auto, i)
assert nw.info([("Ethernet", 5, True, "lan")])["choice"] == "auto"              # a very fast card: Windows' own 5
assert nw.info([cable, ("Wi-Fi", 50, True, "wifi")])["choice"] == "auto"      # Windows' own 50 is not a choice
# Windows also says who set the number (True = Windows itself): an order made with another program is shown too
L, W = (lambda m, c=True, a=False: ("Ethernet", m, c, "lan", 12, a)), (lambda m, c=True, a=False: ("Wi-Fi", m, c, "wifi", 15, a))
for want, own, cards in [
        ("auto", [], [L(25, a=True), W(35, a=True)]), ("auto", [], [L(5, a=True)]), ("auto", [], [L(5, a=True), W(50, a=True)]),
        ("lan", [("lan", 10)], [L(10)]), ("lan", [("lan", 10)], [L(10), W(5, False, True)]),       # Wi-Fi off: its 5 means nothing
        ("lan", [("lan", 10), ("wifi", 20)], [L(10), W(20)]), ("wifi", [("wifi", 1)], [L(25, a=True), W(1)]),
        ("wifi", [("lan", 200)], [L(200)]), ("own", [("lan", 30)], [L(30)]), ("lan", [("lan", 30)], [L(30), W(35, a=True)]),
        ("lan", [], [L(5)]), ("wifi", [], [L(50)]), ("lan", [], [L(5), W(50)]), ("lan", [], [L(3)]), ("wifi", [], [L(100), W(3, False)])]:
    got = nw.info(cards)
    assert (got["choice"], got["own"]) == (want, own), (cards, got)
# real answer of the owner's computer (23 Dec 2026), plus a USB Wi-Fi that was taken out
SAVED = """
  0     Default     Default  disconnected  Ethernet (Kernel Debugger)
  0          50     Default  disconnected  Ethernet
  0     Default     Default  disconnected  Bluetooth Network Connection
  0          10     Default  disconnected  USB net
"""
saved = nw.remembered(SAVED, {"Ethernet": (None, PCI), "USB net": (2, USB)})
assert saved == [("Ethernet", "lan", 50), ("USB net", "wifi", 10)], saved
assert nw.info([L(50)], saved)["away"] == [("USB net", "wifi", 10)]
# his other computer: two cables and a Wi-Fi, set with his own older program
three = [("Ethernet", 50, True, "lan", 5, False), ("Ethernet 2", 36, True, "lan", 6, False), ("Wi-Fi", 5, True, "wifi", 7, False)]
assert nw.info(three)["choice"] == "wifi" and nw.info(three)["using"] == "wifi", nw.info(three)
two = nw.info(three[:1], [("Ethernet", "lan", 50), ("Wi-Fi", "wifi", 5), ("Ethernet 2", "lan", 36)])
assert two["choice"] == "wifi" and two["away"] == [("Wi-Fi", "wifi", 5), ("Ethernet 2", "lan", 36)], two
# the same computer with the Wi-Fi taken out: its saved 5 still wins
out = nw.info([three[0], three[1]], [("Ethernet", "lan", 50), ("Wi-Fi", "wifi", 5), ("Ethernet 2", "lan", 36)])
assert out["choice"] == "wifi" and out["using"] == "lan" and not out["weak"], out
# every choice must be confirmed after the change, also while a card with a saved number is away (only the cards
# that are here are changed)
for kind, now in (("auto", 25), ("lan", nw.FIRST), ("wifi", nw.SECOND)):
    for saved_number in (5, 36, 50, 200):
        got = nw.info([L(now, a=kind == "auto")], [("Wi-Fi", "wifi", saved_number)])
        assert got["choice"] == kind and not got["weak"], (kind, saved_number, got)
assert nw.info([L(25, a=True)], [])["choice"] == "auto"
assert nw.info([L(50)])["weak"] and not nw.info([L(100)])["weak"] and not nw.info([L(3)])["weak"]
assert not nw.info([L(50), W(5)])["weak"] and not nw.info([L(25, a=True)])["weak"]
if sys.platform == "win32":
    import subprocess
    fake = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, %r); import ohkey_network as n; print(n._SYS32)"
                           % os.path.dirname(os.path.abspath(nw.__file__))], env={**os.environ, "SystemRoot": os.environ["SystemRoot"],
                           "windir": "C:\\fake"}, capture_output=True, text=True).stdout.strip()
    os.environ["SystemRoot"], real = "C:\\fake", os.environ["SystemRoot"]
    try:
        assert nw._system_dir() == nw._SYS32 == fake, (nw._system_dir(), nw._SYS32, fake)      # a changed setting is ignored
    finally:
        os.environ["SystemRoot"] = real
    assert os.path.isfile(nw._NETSH) and os.path.isfile(os.path.join(nw._SYS32, "cmd.exe")), nw._SYS32
    print("system folder:", nw._SYS32)
    print("cards:", nw._cards())
    print("found:", nw.interfaces())
    assert nw._cards(), "no network card could be read from Windows"
    if os.environ.get("GITHUB_ACTIONS"):              # a throw-away computer: really change the order, and back
        import subprocess
        assert nw.interfaces(), "Windows is online but no card was found"
        for kind in ("wifi", "lan", "auto"):
            # exactly what the button does, with the administrator request (this computer says Yes by itself)
            got = []
            threading.Thread(target=lambda: got.append(nw.set_first(kind)), daemon=True).start()
            end = time.time() + 60
            while time.time() < end and not (got and nw.info()["choice"] == kind):
                time.sleep(0.5)
            print("button:", kind, got, "after %.1f s" % (time.time() - end + 60))
            assert got == [True], (kind, got)
            print(kind, nw.interfaces())
            assert nw.info()["choice"] == kind, (kind, nw.info())
            assert {r[5] for r in nw.interfaces()} == {kind == "auto"}, nw.interfaces()
        # put back: a number somebody else had set comes back exactly, and so does "Windows chooses"
        store = {}
        nw.ini_get, nw.ini_set = lambda k, d="": store.get(k, d), store.__setitem__
        name, idx = nw.interfaces()[0][0], nw.interfaces()[0][4]
        for had in (77, None):
            store.clear()
            subprocess.run([nw._NETSH, "interface", "ipv4", "set", "interface", str(idx), "metric=%s" % (had or "automatic")], check=True)
            time.sleep(1)
            assert not nw.changed()
            for act, want in ((lambda: nw.set_first("wifi"), True), (nw.put_back, False)):
                threading.Thread(target=act, daemon=True).start()
                end = time.time() + 60
                while time.time() < end and nw.changed() != want:
                    time.sleep(0.5)
                assert nw.changed() == want, (had, want, nw.interfaces(), store)
            row = nw.interfaces()[0]
            print("put back:", had, row, store)
            assert row[0] == name and (row[5] is True if had is None else (row[1], row[5]) == (77, False)), row
        idx = nw.interfaces()[0][4]                   # now with another program, as people do
        subprocess.run([nw._NETSH, "interface", "ipv4", "set", "interface", str(idx), "metric=10"], check=True)
        time.sleep(1)
        print("set outside:", nw.interfaces(), nw.info())
        assert nw.info()["choice"] == nw.interfaces()[0][3] and nw.info()["own"], nw.info()
        print("saved:", nw.remembered())
        assert (nw.interfaces()[0][0], nw.interfaces()[0][3], 10) in nw.remembered() and not nw.info()["away"], nw.remembered()
        subprocess.run([nw._NETSH, "interface", "ipv4", "set", "interface", str(idx), "metric=automatic"], check=True)
print("RESULT: PASS")
