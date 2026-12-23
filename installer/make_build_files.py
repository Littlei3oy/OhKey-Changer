"""Used by build_exe.bat: makes OhKey.ico and version_build.txt (exe icon + name/version in file details)."""
import re
import sys as _s, os as _o
_s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.dirname(_o.path.abspath(__file__))), "src"))   # modules live in src/ since v3.90
import ohkey_icon

import sys
if len(sys.argv) == 1:
    ohkey_icon.save_ico("OhKey.ico")
    if sys.platform == "darwin":                        # macOS app icon (Pillow writes .icns)
        ohkey_icon.draw_icon(1024, "Auto").save("OhKey.icns")
v = re.search(r'VERSION = "([\d.]+)"', open("src/ohkey_core.py", encoding="utf-8").read()).group(1)
nums = ([str(int(n)) for n in v.split(".")] + ["0", "0", "0"])[:4]    # 5.01 -> 5, 1 (Python has no number 01)
t = open("installer/version_info.txt", encoding="utf-8").read()
t = re.sub(r"\(\d+, \d+, 0, 0\)", "(" + ", ".join(nums) + ")", t)
t = re.sub(r"'(File|Product)Version', '[\d.]+'", lambda m: f"'{m.group(1)}Version', '{v}'", t)
if len(sys.argv) == 1:
    open("version_build.txt", "w", encoding="utf-8").write(t)
    print("icon + file details for v" + v)

