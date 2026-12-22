"""Battery reader: Razer wireless mice, keyboards and headsets on their USB receiver (or cable).
Reads only: sends the "get battery level" and "get charging" requests (class 0x07, ids 0x80 / 0x84) from the
OpenRazer project's documentation of the Razer protocol, never a "set" request.
Not yet tried on a real Razer device: a device that does not answer is simply left out (and logged once)."""
import time

NAME = "razer"
PUSH = False
VID = 0x1532
_TRIED = {}                   # path -> transaction id that answered, or None if none did (don't ask again)
_LOGGED = set()


def log(text):
    import ohkey_battery
    ohkey_battery.log("razer: " + text)


def _report(tid, cls, cid, size):
    """90-byte Razer report: status, transaction id, remaining packets (2), protocol, size, class, id, 80 args, crc, 0"""
    r = bytearray(90)
    r[1], r[5], r[6], r[7] = tid, size, cls, cid
    crc = 0
    for b in r[2:88]:
        crc ^= b
    r[88] = crc
    return bytes(r)


def _ask(dev, tid, cls, cid):
    """send one get request as a feature report; return the 80 argument bytes, or None"""
    dev.send_feature_report(b"\x00" + _report(tid, cls, cid, 0x02))
    time.sleep(0.06)
    for _ in range(3):
        got = dev.get_feature_report(0, 91)
        r = bytes(got[1:] if len(got) == 91 else got)
        if len(r) < 90 or r[6] != cls or r[7] != cid:
            return None
        if r[0] == 0x02:                      # successful
            return r[8:88]
        if r[0] != 0x01:                      # anything but "busy": no answer
            return None
        time.sleep(0.05)
    return None


def read():
    try:
        import hid
    except ImportError:
        return []
    out, seen = [], set()
    for info in hid.enumerate(VID):
        path = info["path"]
        name = (info.get("product_string") or "Razer device").strip()
        if name in seen or _TRIED.get(path, 0) is None:
            continue
        dev = hid.device()
        try:
            dev.open_path(path)
        except (OSError, IOError):
            continue
        try:
            tids = [_TRIED[path]] if _TRIED.get(path) else (0x1F, 0x3F, 0xFF)   # newer, some, older devices
            for tid in tids:
                try:
                    a = _ask(dev, tid, 0x07, 0x80)
                except (OSError, IOError, ValueError):
                    a = None
                if a is not None:
                    _TRIED[path] = tid
                    pct = round(a[1] * 100 / 255)
                    try:
                        c = _ask(dev, tid, 0x07, 0x84)
                    except (OSError, IOError, ValueError):
                        c = None
                    e = {"device": name, "parts": {"main": pct}, "via": "usb"}
                    if c is not None:
                        e["charging"] = bool(c[1])
                    out.append(e)
                    seen.add(name)
                    break
            else:
                _TRIED[path] = None
                if name not in _LOGGED:
                    _LOGGED.add(name)
                    log("%s (%04X): no battery answer on this connection" % (name, info.get("product_id", 0)))
        finally:
            dev.close()
    return out
