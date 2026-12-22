"""Battery reader: Logitech mice and keyboards on a Unifying / Bolt / Lightspeed USB receiver (HID++ 2.0).
Reads only: asks the battery feature, never changes a setting."""
import time

NAME = "logitech"
PUSH = False


def log(text):
    import ohkey_battery
    ohkey_battery.log("logitech: " + text)


def read():
    return [{"device": n, "parts": {"main": p}, "via": "usb"} for n, p in read_logitech().items()]


def _hidpp(dev, idx, feat_index, fn, params=b""):
    """send one HID++ 2.0 long request, return the 16 bytes of the answer or None"""
    msg = bytes([0x11, idx, feat_index, (fn << 4) | 0x0A]) + params
    dev.write(list(msg + bytes(20 - len(msg))))
    end = time.time() + 1.0
    while time.time() < end:
        r = dev.read(20, 200)
        if not r:
            continue
        r = bytes(r)
        if r[0] in (0x10, 0x11) and r[1] == idx:
            if r[2] == 0xFF or (r[0] == 0x10 and r[2] == 0x8F):      # error: no such device / feature
                return None
            if r[2] == feat_index and (r[3] & 0x0F) == 0x0A:
                return r[4:]
    return None


def _feature(dev, idx, fid):
    r = _hidpp(dev, idx, 0x00, 0, bytes([fid >> 8, fid & 0xFF]))
    return r[0] if r and r[0] else None


def _name(dev, idx):
    fi = _feature(dev, idx, 0x0005)
    if not fi:
        return ""
    r = _hidpp(dev, idx, fi, 0)
    if not r:
        return ""
    n, text = r[0], b""
    while len(text) < n:
        p = _hidpp(dev, idx, fi, 1, bytes([len(text)]))
        if not p:
            break
        text += p[:n - len(text)]
    return text.decode("utf-8", "ignore").strip()


def read_logitech():
    """{name: pct} for Logitech devices on a USB receiver (or wired) that answer HID++ 2.0"""
    try:
        import hid
    except ImportError:
        return {}
    out = {}
    paths = [i["path"] for i in hid.enumerate(0x046D)
             if i.get("usage_page") == 0xFF00 and i.get("usage") == 0x0002]          # HID++ long reports
    for path in paths:
        dev = hid.device()
        try:
            dev.open_path(path)
        except Exception:
            continue
        try:
            for idx in (1, 2, 3, 4, 5, 6, 0xFF):
                pct = None
                fi = _feature(dev, idx, 0x1004)                                    # unified battery
                if fi:
                    r = _hidpp(dev, idx, fi, 1)
                    if r and r[0]:
                        pct = r[0]
                if pct is None:
                    fi = _feature(dev, idx, 0x1000)                                # older battery status
                    if fi:
                        r = _hidpp(dev, idx, fi, 0)
                        if r and r[0]:
                            pct = r[0]
                if pct is not None and 0 < pct <= 100:
                    out[_name(dev, idx) or "Logitech device %d" % idx] = pct
        except Exception as e:
            log("%r" % e)
        finally:
            try:
                dev.close()
            except Exception:
                pass
    return out


# ---------------- watching and warning ----------------
