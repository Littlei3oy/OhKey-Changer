"""The web site shows the same tool icons as the program (owner, 23 Dec 2026). Needs Pillow.
Prints RESULT: PASS or exits with an error."""
import base64
import io
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
from PIL import Image, ImageChops, ImageStat
import ohkey_icon


def same(im, tool):
    want = ohkey_icon.tool_picture(tool, 144)
    im = im.convert("RGB")
    if im.size != want.size:
        return False
    return max(ImageStat.Stat(ImageChops.difference(im, want)).mean) < 3    # edges round a little differently in
                                                         # another Pillow version; another picture is 10 or more


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


bad = [t for t in ohkey_icon._TOOL_ICONS if not same(Image.open(os.path.join(ROOT, "site/assets/tools", t + ".png")), t)]
data = re.search(r'id="toolIcon"[^>]*base64,([^"]+)"', read("tools/macropad-config.html")).group(1)
if not same(Image.open(io.BytesIO(base64.b64decode(data))), "macropad"):
    bad.append("macropad page")
home = read("site/index.html")
bad += [t + " on the home page" for t in ("qr", "macropad", "volume") if f'assets/tools/{t}.png' not in home]
if same(ohkey_icon.tool_picture("mouse", 144), "macropad") or same(Image.new("RGB", (144, 144), "#2563EB"), "mouse"):
    bad.append("this test can't tell two icons apart")
if bad:
    sys.exit("old icon on the web site, run python src/ohkey_icon.py: " + ", ".join(bad))
print("RESULT: PASS")
