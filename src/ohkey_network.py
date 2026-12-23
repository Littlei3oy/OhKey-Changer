"""Oh!Key tool "Network priority": choose whether the wired network (LAN) or Wi-Fi is used first when both are
connected. Windows uses the connection with the lower interface metric.
Reading needs nothing; changing needs administrator rights, so the change runs through one UAC prompt."""
import os
import re
import subprocess
import sys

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


def interfaces():
    """[(name, metric, connected, "lan" / "wifi", Windows' number for the card)] of the real network cards"""
    try:
        out = subprocess.run(["netsh", "interface", "ipv4", "show", "interfaces"], capture_output=True,
                             encoding="oem", errors="replace", creationflags=_NO_WINDOW, timeout=10).stdout
    except Exception:
        return []
    return parse(out, _cards())


def parse(out, cards):
    rows = []
    for line in out.splitlines():
        m = re.match(r"\s*(\d+)\s+(\d+)\s+\d+\s+(\S+)\s+(.+?)\s*$", line)
        kind = m and kind_of(m.group(4), *cards.get(m.group(4), ()))
        if kind:
            rows.append((m.group(4), int(m.group(2)), m.group(3).lower() == "connected", kind, int(m.group(1))))
    return rows


def info(rows=None):
    """what the page shows, in words people know:
    lan / wifi: True connected, False not connected, None = this computer has none
    using: "lan" / "wifi" / "" - the one Windows uses now
    choice: "lan" / "wifi" / "auto" - what was chosen here (read back from Windows, so it is always true)"""
    rows = interfaces() if rows is None else rows
    kinds = {"lan": [], "wifi": []}
    for _name, metric, connected, kind, *_ in rows:
        kinds[kind].append((metric, connected))
    have = {k: any(c for _m, c in v) if v else None for k, v in kinds.items()}
    live = sorted((m, k) for k, v in kinds.items() for m, c in v if c)
    # one card is enough to know the choice: it was made before the other one was plugged in
    says = set()
    for k, other in (("lan", "wifi"), ("wifi", "lan")):
        ms = {m for m, _c in kinds[k]}
        if ms == {FIRST}:
            says.add(k)
        elif ms == {SECOND} or (ms == {OLD_SECOND} and {m for m, _c in kinds[other]} == {OLD_FIRST}):
            says.add(other)
    choice = says.pop() if len(says) == 1 else "auto"
    return {"lan": have["lan"], "wifi": have["wifi"], "using": live[0][1] if live else "", "choice": choice}


def commands(kind, rows):
    """the netsh lines for one choice. Works with only one kind of card too: the cable alone is put first or
    last, so a USB Wi-Fi plugged in later lands on the right side by itself, with no new permission.
    IPv6 gets the same order (Windows prefers it when a network has it)"""
    lines = []
    for _name, _m, _c, card, idx in rows:
        val = "automatic" if kind == "auto" else str(FIRST if card == kind else SECOND)
        for ip in ("ipv4", "ipv6"):
            lines.append("%s interface %s set interface %d metric=%s" % (_NETSH, ip, idx, val))
    return lines


def set_first(kind):
    """kind "lan" / "wifi" / "auto" (Windows decides again). Asks for administrator once (UAC).
    False when the person said No, or it could not start."""
    rows = interfaces()
    if not rows:
        return False
    # The commands go straight to Windows with the request. Never through a file in the Temp folder: another program
    # could change that file while the permission box is open, and would then run as administrator (v3.91-v3.95).
    # Card numbers, not names: a name could hold characters that mean something to cmd.
    import ctypes
    cmd = os.path.join(_SYS32, "cmd.exe")
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", cmd, "/d /c " + " & ".join(commands(kind, rows)), _SYS32, 0)
    return r > 32
