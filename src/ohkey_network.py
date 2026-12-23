"""Oh!Key tool "Network priority": choose whether the wired network (LAN) or Wi-Fi is used first when both are
connected. Windows uses the connection with the lower interface metric.
Reading needs nothing; changing needs administrator rights, so the change runs through one UAC prompt."""
import json
import os
import re
import subprocess
import sys

from ohkey_core import ini_get, ini_set

READY = sys.platform == "win32"
FIRST, SECOND = 3, 100                                 # the numbers this tool writes. Windows' own are 5-75, so
OLD_FIRST, OLD_SECOND = 5, 50                          # a choice is never mistaken for Windows' own number, and 100
                                                       # loses to any card added later (v3.92 and before: 5 and 50)


def _system_dir():
    """the Windows System32 folder, asked from Windows itself. Not from the SystemRoot setting: whoever starts
    Oh!Key can change that one, and the program found there runs as administrator"""
    if os.name != "nt":
        return r"C:\Windows\System32"                                   # tests on other systems
    import ctypes
    buf = ctypes.create_unicode_buffer(260)
    if not 0 < ctypes.windll.kernel32.GetSystemDirectoryW(buf, 260) < 260:
        raise OSError("Windows did not give its system folder")
    return buf.value


_SYS32 = _system_dir()
_NETSH = os.path.join(_SYS32, "netsh.exe")
_NO_WINDOW = 0x08000000


_NET_KEY = r"SYSTEM\CurrentControlSet\Control\Network\{4D36E972-E325-11CE-BFC1-08002BE10318}"


def kind_of(name, media=None, device=""):
    """"lan", "wifi" or None (not a real network card: VPN, virtual machine, Bluetooth).
    media / device: what Windows itself says about the card (see _cards), so a renamed card or a Windows in
    another language is still found; the name is only used when Windows says nothing"""
    if device.upper().startswith(("ROOT\\", "SWD\\", "BTH", "COMPOSITEBUS\\", "{")):    # made by software, or Bluetooth
        return None
    if media == 2:
        return "wifi"
    if re.match(r"(?i)wi-?fi|wireless|wlan", name):
        return "wifi"
    if device or re.match(r"(?i)ethernet|local area connection(?!\*)", name):
        return "lan"
    return None


def _cards():
    """{name: (media type, device id)} of the network cards, from the registry (no administrator needed)"""
    out = {}
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _NET_KEY) as top:
            for i in range(winreg.QueryInfoKey(top)[0]):
                try:
                    with winreg.OpenKey(top, winreg.EnumKey(top, i) + r"\Connection") as k:
                        got = {}
                        for field in ("Name", "MediaSubType", "PnPInstanceId"):
                            try:
                                got[field] = winreg.QueryValueEx(k, field)[0]
                            except OSError:
                                pass
                        if got.get("Name"):
                            out[got["Name"]] = (got.get("MediaSubType"), got.get("PnPInstanceId") or "")
                except OSError:
                    continue
    except (ImportError, OSError):
        pass
    return out


def is_auto(idx):
    """does Windows itself choose the number of this card? True / False (somebody set it, with any program),
    None = could not be read. No administrator needed"""
    try:
        import ctypes
        api = ctypes.windll.iphlpapi
        row = (ctypes.c_ubyte * 512)()                         # MIB_IPINTERFACE_ROW is 168 bytes
        api.InitializeIpInterfaceEntry(row)
        row[0:2] = (2).to_bytes(2, "little")                   # Family: IPv4
        row[16:20] = idx.to_bytes(4, "little")                 # InterfaceIndex
        if api.GetIpInterfaceEntry(row):
            return None
        return bool(row[44])                                   # UseAutomaticMetric
    except Exception:
        return None


def interfaces():
    """[(name, metric, connected, "lan" / "wifi", Windows' number for the card, is_auto)] of the real network cards"""
    try:
        out = subprocess.run([_NETSH, "interface", "ipv4", "show", "interfaces"], capture_output=True,
                             encoding="oem", errors="replace", creationflags=_NO_WINDOW, timeout=10).stdout
    except Exception:
        return []
    return [r + (is_auto(r[4]),) for r in parse(out, _cards())]


def remembered(out=None, cards=None):
    """[(name, "lan" / "wifi", number)] every number Windows has saved, also for a card that is not plugged in now
    (the list in interfaces() has only the cards that are here). Reading needs no administrator"""
    if out is None:
        try:
            out = subprocess.run([_NETSH, "interface", "ipv4", "show", "interfaces", "store=persistent"], capture_output=True,
                                 encoding="oem", errors="replace", creationflags=_NO_WINDOW, timeout=10).stdout
        except Exception:
            return []
    cards = _cards() if cards is None else cards
    rows = []
    for line in out.splitlines():
        m = re.match(r"\s*\d+\s+(\d+)\s+\S+\s+\S+\s+(.+?)\s*$", line)       # "Default" = no number was set
        kind = m and kind_of(m.group(2), *cards.get(m.group(2), ()))
        if kind:
            rows.append((m.group(2), kind, int(m.group(1))))
    return rows


def parse(out, cards):
    rows = []
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)\s+(\d+)\s+\d+\s+(\S+)\s+(.+?)\s*$", line)
        kind = m and kind_of(m.group(4), *cards.get(m.group(4), ()))
        if kind:
            rows.append((m.group(4), int(m.group(2)), m.group(3).lower() == "connected", kind, int(m.group(1))))
    return rows


def info(rows=None, away=None):
    """what the page shows, in words people know:
    lan / wifi: True connected, False not connected, None = this computer has none
    using: "lan" / "wifi" / "" - the one Windows uses now
    choice: "lan" / "wifi" / "auto" - the order now, read back from Windows, so it is always true. It also counts
        when it was set with another program. "own" = somebody set numbers, but which one wins is not certain yet
    weak: a choice was made, but with a number that a card added later could beat (Windows gives 15-75)
    away: [(name, "lan" / "wifi", number)] cards that are not plugged in now, with the number saved for them
    cards: [(name, "lan" / "wifi", connected, number, is_auto)]
    own: [("lan" / "wifi", number)] set by something other than this tool"""
    away = remembered() if rows is None else away or []
    rows = interfaces() if rows is None else rows
    here = {r[0] for r in rows}
    kinds = {"lan": [], "wifi": []}
    for _name, metric, connected, kind, *rest in rows:
        kinds[kind].append((metric, connected, rest[1] if len(rest) > 1 else None))
    have = {k: any(c for _m, c, _a in v) if v else None for k, v in kinds.items()}
    every = {k: v + [(n, False, False) for name, kind, n in away if kind == k and name not in here] for k, v in kinds.items()}
    choice = _choice(kinds)
    if choice == "own":
        choice = _choice(every)                         # the number saved for a card that is away decides it
    live = sorted((m, k) for k, v in kinds.items() for m, c, _a in v if c)
    return {"lan": have["lan"], "wifi": have["wifi"], "using": live[0][1] if live else "", "choice": choice, "weak": _weak(choice, every),
            "away": [c for c in away if c[0] not in here],
            "cards": [(r[0], r[3], r[2], r[1], r[5] if len(r) > 5 else None) for r in rows],
            "own": sorted({(k, m) for k, v in kinds.items() for m, _c, a in v
                           if a is False and m not in (FIRST, SECOND, OLD_FIRST, OLD_SECOND)})}


def _weak(choice, kinds):
    if choice not in ("lan", "wifi") or all(kinds.values()):
        return False                                    # both cards are here: their numbers are compared as they are
    return any(a is False and 15 <= m <= 75 for v in kinds.values() for m, _c, a in v)


def _choice(kinds):
    every = [a for v in kinds.values() for _m, _c, a in v]
    if every and all(a is True for a in every):
        return "auto"
    # the numbers this tool writes. One card is enough to know: it was chosen before the other one was plugged in
    says = set()
    for k, other in (("lan", "wifi"), ("wifi", "lan")):
        ms = {m for m, _c, a in kinds[k] if a is not True}
        theirs = {m for m, _c, _a in kinds[other]}
        sure = False in [a for _m, _c, a in kinds[k]]           # certainly set by somebody, not Windows' own 5 or 50
        if ms == {FIRST} or (sure and ms == {OLD_FIRST}):
            says.add(k)
        elif ms == {SECOND} or (ms == {OLD_SECOND} and (theirs == {OLD_FIRST} or (sure and not theirs))):
            says.add(other)
    if len(says) == 1:
        return says.pop()
    if False not in every:
        return "auto"
    # set with another program: who wins? A card that is away gets its number from Windows later (15-75)
    low, high = {}, {}
    for k, v in kinds.items():
        spans = [(m, m) if c or a is False else (15, 75) for m, c, a in v] or [(15, 75)]
        low[k], high[k] = min(a for a, _b in spans), min(b for _a, b in spans)
    return "lan" if high["lan"] < low["wifi"] else "wifi" if high["wifi"] < low["lan"] else "own"


def commands(kind, rows):
    """the netsh lines for one choice. Works with only one kind of card too: the cable alone is put first or
    last, so a USB Wi-Fi plugged in later lands on the right side by itself, with no new permission.
    IPv6 gets the same order (Windows prefers it when a network has it)"""
    lines = []
    for _name, _m, _c, card, idx, *_ in rows:
        val = "automatic" if kind == "auto" else str(FIRST if card == kind else SECOND)
        for ip in ("ipv4", "ipv6"):
            lines.append("%s interface %s set interface %d metric=%s" % (_NETSH, ip, idx, val))
    return lines


# ---- what Oh!Key changed in Windows stays there without Oh!Key, so it can be put back (owner's rule, 23 Dec 2026) ----
def before():
    """{card name: number, or None = Windows chose it} from before Oh!Key first changed the order; {} = not known"""
    try:
        got = json.loads(ini_get("NetworkBefore", "") or "{}")
        return {str(k): v if v is None else int(v) for k, v in got.items() if v is None or 0 < int(v) < 10000}
    except (ValueError, TypeError, AttributeError):
        return {}


def remember_before(rows):
    """called just before a change. Only the first change counts, until it is put back; a card seen for the first time later is added.
    Our own number on a card we know nothing about came from an older Oh!Key: Windows chose before that"""
    old = before() if changed(rows) else {}         # nothing of ours is there: what is there now is the "before"
    for name, metric, _c, _kind, _idx, auto in rows:
        if name not in old:
            old[name] = metric if auto is False and metric not in (FIRST, SECOND) else None
    ini_set("NetworkBefore", json.dumps(old, ensure_ascii=False))


def changed(rows=None):
    """is a number that Oh!Key wrote still in Windows, and not what was there before?"""
    old = before()
    return any(auto is False and metric in (FIRST, SECOND) and old.get(name) != metric
               for name, metric, _c, _kind, _idx, auto in (interfaces() if rows is None else rows))


def back_commands(rows, old):
    return ["%s interface %s set interface %d metric=%s" % (_NETSH, ip, idx, old.get(name) or "automatic")
            for name, _m, _c, _kind, idx, _a in rows for ip in ("ipv4", "ipv6")]


def put_back():
    """every card gets the number it had before Oh!Key, or Windows chooses again. Asks for administrator once.
    False when the person said No"""
    rows = interfaces()
    return bool(rows) and _run(back_commands(rows, before()))


def set_first(kind):
    """kind "lan" / "wifi" / "auto" (Windows decides again). Asks for administrator once (UAC).
    False when the person said No, or it could not start."""
    rows = interfaces()
    if not rows:
        return False
    remember_before(rows)
    return _run(commands(kind, rows))


def _run(lines):
    # The commands go straight to Windows with the request. Never through a file in the Temp folder: another program
    # could change that file while the permission box is open, and would then run as administrator (v3.91-v3.95).
    # Card numbers, not names: a name could hold characters that mean something to cmd.
    import ctypes
    cmd = os.path.join(_SYS32, "cmd.exe")
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", cmd, "/d /c " + " & ".join(lines), _SYS32, 0)
    return r > 32
