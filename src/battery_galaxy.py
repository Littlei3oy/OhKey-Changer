"""Battery reader: Samsung Galaxy Buds, left / right / case.

The buds talk over a Bluetooth serial (RFCOMM) channel and send their status by themselves right after a
connection opens and again on every change, so this reader only listens (it sends nothing to the buds).
Protocol notes: the open-source GalaxyBudsClient project; proven on Galaxy Buds Live, 22 Dec 2026.

Only one program can hold that channel. If another one has it, this reader steps back and tries again later.
It only tries while Windows says the buds are connected, so it never wakes buds that are in their case.
"""
import socket
import threading
import time

NAME = "galaxy"
PUSH = True
CHANNEL = 1
STATE = {}                      # device name -> {"parts": {...}, "seen": time}
_LOCK = threading.Lock()
_THREADS = {}


def log(text):
    import ohkey_battery
    ohkey_battery.log("galaxy: " + text)


def paired():
    """{name: "AA:BB:CC:DD:EE:FF"} for paired Galaxy Buds, from the list Windows keeps"""
    import winreg
    out = {}
    try:
        k = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Services\BTHPORT\Parameters\Devices")
    except OSError:
        return out
    i = 0
    while True:
        try:
            mac = winreg.EnumKey(k, i)
        except OSError:
            break
        i += 1
        try:
            raw = winreg.QueryValueEx(winreg.OpenKey(k, mac), "Name")[0]
            name = bytes(raw).rstrip(b"\0").decode("utf-8", "ignore").strip()
        except OSError:
            continue
        if "galaxy buds" in name.lower() and len(mac) == 12:
            out[name] = ":".join(mac[j:j + 2] for j in range(0, 12, 2)).upper()
    return out


def frames(buf):
    """split Samsung frames out of buf: FD, 2-byte header (size in the low 10 bits), id, payload, crc(2), DD.
    returns ([(id, payload)], what is left over)"""
    out = []
    i = 0
    while True:
        j = buf.find(b"\xfd", i)
        if j < 0 or j + 3 > len(buf):
            return out, buf[j:] if j >= 0 else b""
        size = (buf[j + 1] | (buf[j + 2] << 8)) & 0x3FF
        end = j + 3 + size
        if end >= len(buf):
            return out, buf[j:]                     # not all here yet
        if buf[end] == 0xDD and size >= 3:
            out.append((buf[j + 3], buf[j + 4:end - 2]))
            i = end + 1
        else:
            i = j + 1


def levels(mid, p):
    """battery parts from a status message, or None. 0x60 status, 0x61 extended status (one byte more first)"""
    o = {0x60: 0, 0x61: 1}.get(mid)
    if o is None or len(p) < 7 + o:
        return None
    parts = {}
    for part, idx in (("left", 1 + o), ("right", 2 + o), ("case", 6 + o)):
        v = p[idx]
        if 0 < v <= 100:                            # 0 / >100 = not known right now (bud or case away)
            parts[part] = v
    return parts or None


def _listen(name, addr, connected):
    """one thread per pair of buds: connect while Windows says they are connected, then listen"""
    wait, fails, was_on = 0, 0, False
    while True:
        slept = 0
        while slept < wait:                          # wake early when the buds have just connected
            time.sleep(5)
            slept += 5
            on = connected(name)
            if on and not was_on:
                fails, wait = 0, 0
            was_on = on
        wait = 30
        if not connected(name):
            fails = 0
            was_on = False
            with _LOCK:
                BLOCKED.discard(name)
            continue
        s = None
        try:
            s = socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM)
            s.settimeout(8)
            s.connect((addr, CHANNEL))
        except OSError as e:
            fails += 1                               # another app may hold the channel: wait longer each time
            wait = min(600, 120 * 2 ** min(fails - 1, 2))       # 2, 4, 8, then every 10 minutes
            with _LOCK:
                BLOCKED.add(name)
            if fails == 1 or fails % 10 == 0:
                log("%s: could not connect (%s) - another app may have it; next try in %d min"
                    % (name, e, wait // 60))
            if s:
                s.close()
            continue
        fails = 0
        with _LOCK:
            BLOCKED.discard(name)
        log("%s: listening" % name)
        buf = b""
        s.settimeout(90)
        try:
            while connected(name):
                try:
                    part = s.recv(1024)
                except socket.timeout:
                    continue
                if not part:
                    break
                found, buf = frames(buf + part)
                for mid, payload in found:
                    lv = levels(mid, payload)
                    if lv:
                        with _LOCK:
                            st = STATE.setdefault(name, {"parts": {}, "part_seen": {}})
                            st["parts"].update(lv)
                            st["part_seen"].update({k: time.time() for k in lv})
                            st["live"] = True
                        if KICK:
                            KICK()
        except OSError as e:
            log("%s: connection ended (%s)" % (name, e))
        finally:
            s.close()
            with _LOCK:
                if name in STATE:
                    STATE[name]["live"] = False


KICK = None              # set by the core: call it when levels change, so they show right away
BLOCKED = set()          # buds we could not reach while Windows says they are connected


def note(name):
    with _LOCK:
        return "busy" if name in BLOCKED else None


def start(connected):
    """connected(name) -> True while Windows reports the buds as connected"""
    for name, addr in paired().items():
        if name not in _THREADS:
            t = threading.Thread(target=_listen, args=(name, addr, connected), daemon=True)
            _THREADS[name] = t
            t.start()


def read():
    """only while the connection is open: closed = the buds are away, Windows' value takes over"""
    with _LOCK:
        return [{"device": n, "parts": dict(st["parts"]), "part_seen": dict(st["part_seen"]), "via": "bluetooth"}
                for n, st in STATE.items() if st.get("live") and st.get("parts")]
