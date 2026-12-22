"""Oh!Key tool "Network priority": choose whether the wired network (LAN) or Wi-Fi is used first when both are
connected. Windows uses the connection with the lower interface metric.
Reading needs nothing; changing needs administrator rights, so the change runs through one UAC prompt."""
import os
import re
import subprocess
import sys
import tempfile

READY = sys.platform == "win32"
FIRST, SECOND = 5, 50                                  # the two numbers this tool writes
_NO_WINDOW = 0x08000000


def interfaces():
    """[(name, metric, connected)] for Ethernet* and Wi-Fi, from netsh"""
    try:
        out = subprocess.run(["netsh", "interface", "ipv4", "show", "interfaces"], capture_output=True,
                             text=True, creationflags=_NO_WINDOW, timeout=10).stdout
    except Exception:
        return []
    rows = []
    for line in out.splitlines():
        m = re.match(r"\s*\d+\s+(\d+)\s+\d+\s+(\S+)\s+(.+?)\s*$", line)
        if m and re.match(r"(?i)ethernet|wi-?fi", m.group(3)):
            rows.append((m.group(3), int(m.group(1)), m.group(2).lower() == "connected"))
    return rows


def info(rows=None):
    """what the page shows, in words people know:
    lan / wifi: True connected, False not connected, None = this computer has none
    using: "lan" / "wifi" / "" - the one Windows uses now
    choice: "lan" / "wifi" / "auto" - what was chosen here (read back from Windows, so it is always true)"""
    rows = interfaces() if rows is None else rows
    kinds = {"lan": [], "wifi": []}
    for name, metric, connected in rows:
        kinds["lan" if name.lower().startswith("ethernet") else "wifi"].append((metric, connected))
    have = {k: any(c for _m, c in v) if v else None for k, v in kinds.items()}
    live = sorted((m, k) for k, v in kinds.items() for m, c in v if c)
    choice = "auto"
    for k, other in (("lan", "wifi"), ("wifi", "lan")):
        if kinds[k] and kinds[other] and all(m == FIRST for m, _c in kinds[k]) and all(m == SECOND for m, _c in kinds[other]):
            choice = k
    return {"lan": have["lan"], "wifi": have["wifi"], "using": live[0][1] if live else "", "choice": choice}


def set_first(kind):
    """kind "lan" / "wifi" / "auto" (Windows decides again). Asks for administrator once (UAC).
    False when the person said No, or it could not start."""
    rows = interfaces()
    if not rows:
        return False
    lines = ["@echo off"]
    for name, _, _ in rows:
        lan = name.lower().startswith("ethernet")
        if kind == "auto":
            val = "metric=automatic"
        else:
            val = "metric=%d" % (FIRST if (lan == (kind == "lan")) else SECOND)
        lines.append('netsh interface ipv4 set interface "%s" %s >nul' % (name, val))
    bat = os.path.join(tempfile.gettempdir(), "ohkey_network_order.bat")
    with open(bat, "w", encoding="mbcs" if READY else "utf-8") as f:
        f.write("\r\n".join(lines) + "\r\n")
    import ctypes
    r = ctypes.windll.shell32.ShellExecuteW(None, "runas", "cmd.exe", '/c "%s"' % bat, None, 0)
    return r > 32
