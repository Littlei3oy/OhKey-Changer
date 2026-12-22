"""Tools > Device batteries: battery levels of Bluetooth devices (what Windows knows) and Logitech
mice/keyboards on a USB receiver, shown in the tray Tools menu, with a warning when one runs low.

Nothing here writes to a device. Everything runs in one background thread, once a minute.
"""
import json
import os
import sys
import threading
import time

from ohkey_core import BASE, ini_get, ini_set

READY = sys.platform == "win32"
EVERY = 60                      # seconds between checks
LEVELS = {}                     # name -> {"pct": int, "seen": time, "src": "bt"/"logi"}
_STATE = os.path.join(BASE, "battery.json")     # last level, last warning, last change of battery per device


def low_at():
    try:
        return max(5, min(50, int(ini_get("BatteryLowAt", "20"))))
    except ValueError:
        return 20


def log(text):
    try:
        os.makedirs(os.path.join(BASE, "logs"), exist_ok=True)
        with open(os.path.join(BASE, "logs", "battery.txt"), "a", encoding="utf-8") as f:
            f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + text + "\n")
    except OSError:
        pass


# ---------------- Bluetooth: the level Windows shows in Settings > Bluetooth ----------------
def read_bluetooth():
    """{name: pct} for every device that tells Windows its battery level"""
    import ctypes
    from ctypes import wintypes as wt

    class GUID(ctypes.Structure):
        _fields_ = [("a", wt.DWORD), ("b", wt.WORD), ("c", wt.WORD), ("d", ctypes.c_ubyte * 8)]

    class DEVPROPKEY(ctypes.Structure):
        _fields_ = [("fmtid", GUID), ("pid", wt.ULONG)]

    class SP_DEVINFO_DATA(ctypes.Structure):
        _fields_ = [("cbSize", wt.DWORD), ("ClassGuid", GUID), ("DevInst", wt.DWORD), ("Reserved", ctypes.c_void_p)]

    def key(a, b, c, d, pid):
        g = GUID(a, b, c, (ctypes.c_ubyte * 8)(*d))
        return DEVPROPKEY(g, pid)

    BATTERY = key(0x104EA319, 0x6EE2, 0x4701, (0xBD, 0x47, 0x8D, 0xDB, 0xF4, 0x25, 0xBB, 0xE5), 2)
    NAME = key(0xA45C254E, 0xDF1C, 0x4EFD, (0x80, 0x20, 0x67, 0xD1, 0x46, 0xA8, 0x50, 0xE0), 14)    # FriendlyName
    DESC = key(0xA45C254E, 0xDF1C, 0x4EFD, (0x80, 0x20, 0x67, 0xD1, 0x46, 0xA8, 0x50, 0xE0), 2)     # DeviceDesc
    sa = ctypes.WinDLL("setupapi", use_last_error=True)
    sa.SetupDiGetClassDevsW.restype = ctypes.c_void_p
    sa.SetupDiGetClassDevsW.argtypes = [ctypes.c_void_p, wt.LPCWSTR, wt.HWND, wt.DWORD]
    sa.SetupDiEnumDeviceInfo.argtypes = [ctypes.c_void_p, wt.DWORD, ctypes.POINTER(SP_DEVINFO_DATA)]
    sa.SetupDiGetDevicePropertyW.argtypes = [ctypes.c_void_p, ctypes.POINTER(SP_DEVINFO_DATA), ctypes.POINTER(DEVPROPKEY),
                                             ctypes.POINTER(wt.ULONG), ctypes.c_void_p, wt.DWORD,
                                             ctypes.POINTER(wt.DWORD), wt.DWORD]
    sa.SetupDiDestroyDeviceInfoList.argtypes = [ctypes.c_void_p]
    h = sa.SetupDiGetClassDevsW(None, None, None, 0x02 | 0x04)      # DIGCF_PRESENT | DIGCF_ALLCLASSES
    if not h or h == ctypes.c_void_p(-1).value:
        return {}
    out = {}
    try:
        i = 0
        while True:
            d = SP_DEVINFO_DATA()
            d.cbSize = ctypes.sizeof(SP_DEVINFO_DATA)
            if not sa.SetupDiEnumDeviceInfo(h, i, ctypes.byref(d)):
                break
            i += 1
            t = wt.ULONG()
            b = ctypes.c_ubyte()
            if not sa.SetupDiGetDevicePropertyW(h, ctypes.byref(d), ctypes.byref(BATTERY), ctypes.byref(t),
                                                ctypes.byref(b), 1, None, 0):
                continue
            name = ""
            for k in (NAME, DESC):
                buf = ctypes.create_unicode_buffer(256)
                if sa.SetupDiGetDevicePropertyW(h, ctypes.byref(d), ctypes.byref(k), ctypes.byref(t),
                                                buf, ctypes.sizeof(buf), None, 0) and buf.value.strip():
                    name = buf.value.strip()
                    break
            for junk in (" Hands-Free AG", " Hands-Free", " Avrcp Transport", " Stereo", " LE"):
                if name.endswith(junk):
                    name = name[:-len(junk)].strip()
            if name and 0 <= b.value <= 100:
                out[name] = max(out.get(name, 0), b.value)
    finally:
        sa.SetupDiDestroyDeviceInfoList(h)
    return out


# ---------------- Logitech receivers (Unifying, Bolt, Lightspeed): HID++ battery ----------------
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
            log("logitech: %r" % e)
        finally:
            try:
                dev.close()
            except Exception:
                pass
    return out


# ---------------- watching and warning ----------------
def _load():
    try:
        with open(_STATE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save(st):
    try:
        with open(_STATE, "w", encoding="utf-8") as f:
            json.dump(st, f, ensure_ascii=False, indent=1)
    except OSError:
        pass


def check(notify):
    st = _load()
    now = time.time()
    found = {}
    for src, fn in (("bt", read_bluetooth), ("logi", read_logitech)):
        try:
            for n, p in fn().items():
                found[n] = (p, src)
        except Exception as e:
            log("%s: %r" % (src, e))
    limit = low_at()
    for name, (pct, src) in found.items():
        d = st.setdefault(name, {})
        old = d.get("pct")
        if old is not None and pct >= old + 30:                   # 10% -> 100%: new or charged battery
            d["changed"] = now
            d.pop("warned", None)
            log("%s: %s%% -> %s%% (new or charged battery)" % (name, old, pct))
        d.setdefault("changed", now)
        if pct != old:
            log("%s: %s%%" % (name, pct))
        d.update(pct=pct, seen=now, src=src)
        if pct <= limit:
            step = 5 if pct <= 5 else limit                        # warn at the limit, then again at 5%
            if d.get("warned", 101) > step:
                d["warned"] = step
                notify(("{name}: battery {pct}% - time to charge or change the battery", {"name": name, "pct": pct}))
    LEVELS.clear()
    for name, d in st.items():
        if "pct" in d:
            LEVELS[name] = d
    _save(st)


def summary():
    """lines for the tray menu: (name, pct, fresh, days on this battery)"""
    now = time.time()
    rows = []
    for name, d in sorted(LEVELS.items()):
        fresh = now - d.get("seen", 0) < EVERY * 3
        days = int((now - d.get("changed", now)) // 86400)
        rows.append((name, d["pct"], fresh, days, now - d.get("seen", now)))
    return rows


SHOW = [None]                  # set by OhKey: shows a message (Tools > Device batteries > Open)


def show():
    rows = summary()
    if not rows:
        text = ("No battery levels yet. Connect a Bluetooth device, or a Logitech mouse or keyboard, "
                "and wait a minute.", {})
    else:
        text = ("\n".join(line(r) for r in rows), {})
    if SHOW[0]:
        SHOW[0](text)


def line(r):
    name, pct, fresh, days, ago = r
    when = "" if fresh else (" (%d h ago)" % (ago // 3600) if ago >= 3600 else " (%d min ago)" % max(1, ago // 60))
    return "%s  %d%%%s" % (name, pct, when)


def watch(enabled, notify):
    while True:
        try:
            if enabled():
                check(notify)
        except Exception as e:
            log("check: %r" % e)
        time.sleep(EVERY)


def start(enabled, notify):
    if READY:
        if not LEVELS:
            for name, d in _load().items():
                if "pct" in d:
                    LEVELS[name] = d
        threading.Thread(target=watch, args=(enabled, notify), daemon=True).start()
