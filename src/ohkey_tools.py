"""Oh!Key Tools: extra tools in one place (web tools and tools built into Oh!Key, e.g. a macropad setup later).
Every tool is optional and OFF until the person turns it on in Settings > Tools (nothing is forced on anyone).
Tools that are on appear in the tray menu > Tools; pinned ones sit at its top. OhKey.ini: ToolsOn, ToolsPinned.
Web tools open in the person's own browser; Oh!Key sends nothing to them (no typed text, no files).
A tool that can't work yet (web tools while TOOLS_URL is empty, a local tool with no code) is never shown.
Uses ohkey_core (OhKey.ini) and ohkey_lang."""
import webbrowser

from ohkey_lang import tr
from ohkey_core import ini_get, ini_set

# Address of the tools website, e.g. "https://littlei3oy.github.io/ohkey-tools/". Empty = web tools hidden.
TOOLS_URL = "https://ohkey-tools.pages.dev"   # Cloudflare Pages; a bought domain can later forward from here
WEB_LIVE = {"qr", "volume"}                           # web tools that exist on the site; the rest stay hidden

# id, group, name, kind ("web" = page on TOOLS_URL, "local" = built in), one-line description
# (English; translations in lang/*.json)
TOOLS = [
    ("count", "Text", "Word and character count", "web", "Count words, characters and lines in any text."),
    ("baht-text", "Text", "Number to Thai words (baht)", "web", "Turn 1,250.50 into Thai words for documents and receipts."),
    ("pdf-merge", "PDF", "Merge PDF", "web", "Join several PDF files into one."),
    ("pdf-split", "PDF", "Split PDF", "web", "Take pages out of a PDF or cut it into parts."),
    ("pdf-compress", "PDF", "Compress PDF", "web", "Make a PDF smaller so it is easy to send."),
    ("image-resize", "Images", "Resize image", "web", "Make pictures smaller for chat, e-mail or the web."),
    ("image-convert", "Images", "Convert image (JPG, PNG, WEBP)", "web", "Change a picture to another file type."),
    ("qr", "QR", "QR code maker", "web", "Make a QR code for a link, PromptPay, a file, Wi-Fi or a contact card."),
    ("volume", "Audio", "MP3 volume", "web", "Make every MP3 song equally loud, without losing quality. The original files are not changed."),
    ("year-convert", "Dates", "Thai year <-> Western year", "web", "Switch between the Buddhist year and the Western year."),
    ("workdays", "Dates", "Count working days", "web", "Count working days between two dates, without weekends."),
    ("battery", "Devices", "Device batteries", "local", "See the battery of your Bluetooth and Logitech mice, keyboards and headphones, and get a warning when one runs low."),
    ("mouse", "Devices", "Mouse buttons", "local", "Make the side buttons and middle button of your mouse do something else, e.g. only while a game is open. Turn this tool off and the mouse works as normal."),
    ("macropad", "Devices", "Macropad Setup", "local", "Choose what each key and knob of your macropad does. Oh!Key sets it up again every time you plug it in."),
    ("camera", "Devices", "Camera Viewer", "local", "Watch your home cameras live in one window. Xiaomi cameras for now. The first time it downloads one more program."),
    ("network", "Computer", "Network priority", "local", "When both are connected, choose whether the computer uses the cable (LAN) or Wi-Fi first."),
    ("awake", "Computer", "Keep awake", "local", "Stop the computer from going to sleep, for a while or until you turn it off. The screen can stay on too."),
]

# One rule for every tool (owner, 23 Dec 2026): the star puts its icon in Quick access. Tools in STATUS also have
# something live to show; that is a card above Quick access with its own show / hide switch, on from the start.
# OhKey.ini: ToolsPinned = the stars in order, ToolsHidden = status cards switched off
STATUS = ("battery", "macropad")

# Tools that ask Windows for administrator rights, and when (owner, 23 Dec 2026: always say so, before the tool is
# turned on). Shown on the tool's card and page; tests/release_rules.py checks that none is missing here
ADMIN = {"network": "Windows allows only an administrator to change the network order, so it asks for permission when you change it. Looking at this page needs no permission."}

# local tools: id -> function that opens it. A local tool with no entry here is not shown.
LOCAL = {}


def register(tool_id, run):
    """a built-in tool adds itself here (e.g. the macropad setup)"""
    LOCAL[tool_id] = run


def _ids(key):
    return [x.strip() for x in ini_get(key, "").split(",") if x.strip()]


def works(t):
    return (bool(TOOLS_URL.strip()) and t[0] in WEB_LIVE) if t[3] == "web" else t[0] in LOCAL


def all_tools():
    """every tool that can work now, hidden ones too (Settings > Tools lists these)"""
    return [t for t in TOOLS if works(t)]


def any_tools():
    return bool(all_tools())


def any_on():
    return bool(shown())


def is_on(tool_id):
    return tool_id in _ids("ToolsOn")


def is_pinned(tool_id):
    return tool_id in _ids("ToolsPinned")


def status_shown(tool_id):
    return tool_id in STATUS and is_on(tool_id) and tool_id not in _ids("ToolsHidden")


def set_status(tool_id, on):
    _set("ToolsHidden", tool_id, not on)


def _set(key, tool_id, on):
    ini_set(key, ",".join([x for x in _ids(key) if x != tool_id] + ([tool_id] if on else [])))


def set_on(tool_id, on):
    _set("ToolsOn", tool_id, on)
    if not on:
        _set("ToolsPinned", tool_id, False)          # a tool that is off is not pinned either
        _set("ToolsHidden", tool_id, False)          # turned on again: it starts as new


def set_pinned(tool_id, on):
    _set("ToolsPinned", tool_id, on)
    if on:
        _set("ToolsOn", tool_id, True)


def move_pinned(tool_id, step):
    """Quick access order: swap one tool with the one shown before it (step -1) or after it (+1)"""
    ids, seen = _ids("ToolsPinned"), [t[0] for t in pinned()]
    if tool_id in seen and 0 <= seen.index(tool_id) + step < len(seen):
        other = seen[seen.index(tool_id) + step]
        i, j = ids.index(tool_id), ids.index(other)
        ids[i], ids[j] = ids[j], ids[i]
        ini_set("ToolsPinned", ",".join(ids))


def shown():
    """tools that are on and work now (the tray menu shows these)"""
    return [t for t in all_tools() if is_on(t[0])]


def pinned():
    """Quick access tools, in the order the person chose (the panel shows exactly this order)"""
    by_id = {t[0]: t for t in shown()}
    return [by_id[i] for i in _ids("ToolsPinned") if i in by_id]


def status_tools():
    """the live cards above Quick access"""
    by_id = {t[0]: t for t in shown()}
    return [by_id[i] for i in STATUS if i in by_id and status_shown(i)]


def groups(tools=None):
    """[(group, [tool, ...]), ...] in the order of TOOLS"""
    out = []
    for t in (shown() if tools is None else tools):
        if not out or out[-1][0] != t[1]:
            out.append((t[1], []))
        out[-1][1].append(t)
    return out


def tool_url(tool_id=""):
    return TOOLS_URL.strip().rstrip("/") + "/" + tool_id + ("/" if tool_id else "")


def open_tool(tool_id=""):
    """open one tool ("" = the tools home page); False if it could not be opened"""
    try:
        if tool_id in LOCAL:
            LOCAL[tool_id]()
            return True
        if not TOOLS_URL.strip():
            return False
        return bool(webbrowser.open(tool_url(tool_id)))
    except Exception:
        return False


try:                                              # built-in tools add themselves when they can work here
    import ohkey_macropad
    if ohkey_macropad.READY:
        register("macropad", ohkey_macropad.open_page)
except Exception:
    pass
try:
    import ohkey_battery
    if ohkey_battery.READY:
        register("battery", lambda: None)              # OhKey.pyw replaces it: opens Settings > Device batteries
except Exception:
    pass
try:
    import ohkey_camera
    if ohkey_camera.READY:
        register("camera", ohkey_camera.launch)        # a process of its own, a window in the browser
except Exception:
    pass
if __import__("sys").platform == "win32":
    register("mouse", lambda: None)                    # OhKey.pyw replaces it: opens Settings > Mouse buttons
    register("awake", lambda: None)                    # ... and Settings > Keep awake
    register("network", lambda: None)                  # ... and Settings > Network priority
