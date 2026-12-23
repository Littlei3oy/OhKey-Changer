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
assert nw.info(rows) == {"lan": True, "wifi": False, "using": "lan", "choice": "lan"}, nw.info(rows)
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
print("RESULT: PASS")
