"""Battery reader: the level Windows itself knows (Settings > Bluetooth & devices).
Works for most Bluetooth mice, keyboards and headphones. One value per device."""
NAME = "windows"
PUSH = False


def read():
    """[{"device": name, "parts": {"main": pct}, "connected": bool}]
    Windows keeps the last level of a device that went away, so "connected" says whether it is here now."""
    on = classic_connected()
    return [{"device": n, "parts": {"main": p}, "connected": on.get(n, True), "via": "bluetooth"}
            for n, p in read_bluetooth().items()]


def classic_connected():
    """{name: connected} for classic Bluetooth devices (headphones, most keyboards). Bluetooth LE devices
    (many mice) are not in this list; they are taken as connected while Windows lists them."""
    import ctypes
    from ctypes import wintypes as wt

    class SYSTEMTIME(ctypes.Structure):
        _fields_ = [(f, wt.WORD) for f in ("y", "mo", "dw", "d", "h", "mi", "s", "ms")]

    class INFO(ctypes.Structure):
        _fields_ = [("dwSize", wt.DWORD), ("Address", ctypes.c_ulonglong), ("ulClassofDevice", wt.ULONG),
                    ("fConnected", wt.BOOL), ("fRemembered", wt.BOOL), ("fAuthenticated", wt.BOOL),
                    ("stLastSeen", SYSTEMTIME), ("stLastUsed", SYSTEMTIME), ("szName", wt.WCHAR * 248)]

    class PARAMS(ctypes.Structure):
        _fields_ = [("dwSize", wt.DWORD), ("fReturnAuthenticated", wt.BOOL), ("fReturnRemembered", wt.BOOL),
                    ("fReturnUnknown", wt.BOOL), ("fReturnConnected", wt.BOOL), ("fIssueInquiry", wt.BOOL),
                    ("cTimeoutMultiplier", ctypes.c_ubyte), ("hRadio", wt.HANDLE)]
    out = {}
    try:
        bt = ctypes.WinDLL("bthprops.cpl")
    except OSError:
        return out
    bt.BluetoothFindFirstDevice.restype = ctypes.c_void_p
    bt.BluetoothFindNextDevice.argtypes = [ctypes.c_void_p, ctypes.POINTER(INFO)]
    bt.BluetoothFindDeviceClose.argtypes = [ctypes.c_void_p]
    prm = PARAMS(ctypes.sizeof(PARAMS), True, True, False, True, False, 0, None)   # no search: instant
    info = INFO()
    info.dwSize = ctypes.sizeof(INFO)
    h = bt.BluetoothFindFirstDevice(ctypes.byref(prm), ctypes.byref(info))
    if not h:
        return out
    try:
        while True:
            out[info.szName.strip()] = bool(info.fConnected)
            info = INFO()
            info.dwSize = ctypes.sizeof(INFO)
            if not bt.BluetoothFindNextDevice(h, ctypes.byref(info)):
                break
    finally:
        bt.BluetoothFindDeviceClose(h)
    return out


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
