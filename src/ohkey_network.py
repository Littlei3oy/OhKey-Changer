"""Oh!Key tool "Cable or Wi-Fi": choose whether the wired network (LAN) or Wi-Fi is used first when both are
connected (replaces network_priority.bat). Windows uses the connection with the lower interface metric.
Reading needs nothing; changing needs administrator rights, so the change runs through one UAC prompt."""
import os
import re
import subprocess
import sys
import tempfile

READY = sys.platform == "win32"
FIRST, SECOND = 5, 50                                  # same numbers as network_priority.bat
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


def first():
    """"lan", "wifi" or "" (not set / unknown): which kind has the lower metric"""
    rows = interfaces()
    lan = [m for n, m, _ in rows if n.lower().startswith("ethernet")]
    wifi = [m for n, m, _ in rows if not n.lower().startswith("ethernet")]
    if not lan or not wifi:
        return ""
    return "lan" if min(lan) < min(wifi) else ("wifi" if min(wifi) < min(lan) else "")


def set_first(kind):
    """kind "lan" / "wifi" / "auto" (Windows decides again). Asks for administrator once (UAC).
    True when the request was started (the person may still say No)."""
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
