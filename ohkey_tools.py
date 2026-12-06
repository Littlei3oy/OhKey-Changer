"""Oh!Key Tools: links to small free web tools (PDF, images, QR, text, dates), so people find them in one place.
Each tool opens in the person's own web browser. Oh!Key sends nothing to it (no typed text, no files).
TOOLS_URL empty = the Tools menu and the Tools page in Settings are hidden (the web tools are not online yet).
Uses ohkey_lang only."""
import webbrowser

from ohkey_lang import tr

# Address of the tools website, e.g. "https://littlei3oy.github.io/ohkey-tools/". Empty = Tools hidden.
TOOLS_URL = ""

# (group, tool name, page on the tools website) - English; translations live in lang/*.json
TOOLS = [
    ("Text", "Word and character count", "count"),
    ("Text", "Number to Thai words (baht)", "baht-text"),
    ("PDF", "Merge PDF", "pdf-merge"),
    ("PDF", "Split PDF", "pdf-split"),
    ("PDF", "Compress PDF", "pdf-compress"),
    ("Images", "Resize image", "image-resize"),
    ("Images", "Convert image (JPG, PNG, WEBP)", "image-convert"),
    ("QR", "PromptPay QR", "qr-promptpay"),
    ("QR", "QR for a link", "qr-link"),
    ("Dates", "Thai year <-> Western year", "year-convert"),
    ("Dates", "Count working days", "workdays"),
]


def tools_on():
    return bool(TOOLS_URL.strip())


def tool_url(path=""):
    return TOOLS_URL.strip().rstrip("/") + "/" + path


def open_tool(path=""):
    """open one tool (or the tools home page) in the default browser; False if it could not be opened"""
    if not tools_on():
        return False
    try:
        return bool(webbrowser.open(tool_url(path)))
    except Exception:
        return False


def groups():
    """[(group, [(name, path), ...]), ...] in the order of TOOLS"""
    out = []
    for g, name, path in TOOLS:
        if not out or out[-1][0] != g:
            out.append((g, []))
        out[-1][1].append((name, path))
    return out

