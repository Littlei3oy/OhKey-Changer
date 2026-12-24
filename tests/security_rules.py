"""Security rules that must stay true (PRINCIPLES.md section 11). Runs anywhere, no Windows needed.
Prints RESULT: PASS or exits with an error."""
import hashlib
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


bad = []
SRC = ["OhKey.pyw"] + ["src/" + f for f in sorted(os.listdir(os.path.join(ROOT, "src"))) if f.endswith(".py")]

# 1. administrator: no file in between
for p in SRC:
    s = read(p)
    if '"runas"' in s and re.search(r"gettempdir|mkstemp|mkdtemp|NamedTemporary|\.bat\"", s):
        bad.append(f"{p}: runs something as administrator and writes temporary files")
if "environ" in read("src/ohkey_network.py"):
    bad.append("ohkey_network.py: the path of an administrator program comes from a setting others can change")
import ohkey_network as nw
odd = [('x" & calc & "', 25, True, "lan", 12), ("Wi-Fi", 35, True, "wifi", 7)]
for c in nw.commands("lan", odd):
    if not re.fullmatch(r"\S+netsh\.exe interface ipv[46] set interface \d+ metric=\w+", c):
        bad.append(f"unsafe administrator command: {c}")

# 2. internet: only the addresses in the privacy text
allowed = {"github.com", "api.github.com", "ohkey-tools.pages.dev", "littlei3oy.github.io", "discord.gg", "discord.com", "127.0.0.1"}
for p in SRC:
    for host in re.findall(r"https?://([A-Za-z0-9.\-]+)", read(p)):
        if host.lower() not in allowed:
            bad.append(f"{p}: new internet address {host}")

for p in ["tools/" + f for f in sorted(os.listdir(os.path.join(ROOT, "tools"))) if f.endswith((".html", ".js", ".css"))]:
    if re.search(r"""(?:src=|url\(|@import|<link[^>]*href=)\s*["']?https?://""", read(p)):       # a link to click is fine
        bad.append(f"{p}: loads something from another web site when it opens")

# 3. updates: from this project only, and the file must match (the real functions, taken out of ohkey_update.py)
u = read("src/ohkey_update.py")
part = u[u.index("DIGESTS = {}"):u.index("def find_update():")]
S = type("S", (), {"update_repo": "Littlei3oy/OhKey-Changer"})
ns = {"S": S, "os": os, "hashlib": hashlib, "_sys": sys}
exec(part, ns)
good = "https://github.com/Littlei3oy/OhKey-Changer/releases/download/v9/OhKey-Setup-v9.exe"
data = b"installer"
ns["_asset_url"]({"browser_download_url": good, "digest": "sha256:" + hashlib.sha256(data).hexdigest()})
for url in ("https://evil.example/OhKey-Setup-v9.exe", "http://github.com/Littlei3oy/OhKey-Changer/releases/download/v9/a.exe",
            "https://github.com/other/OhKey-Changer/releases/download/v9/a.exe"):
    try:
        ns["_asset_url"]({"browser_download_url": url})
        bad.append(f"update accepted from {url}")
    except ValueError:
        pass
for body, ok in ((data, True), (b"changed", False)):
    f = os.path.join(tempfile.mkdtemp(), "u.exe")
    with open(f, "wb") as h:
        h.write(body)
    try:
        ns["check_file"](f, good)
        passed = True
    except ValueError:
        passed = False
    if passed != ok or os.path.exists(f) != ok:
        bad.append("update file check does not work")
if u.count("_asset_url(asset)") != 2 or not 0 < u.index("check_file(tmp, src)") < u.index("subprocess.Popen("):
    bad.append("ohkey_update.py: the file must be checked before it runs")

# 4. the macropad page
m = read("src/ohkey_macropad.py")
if 'ThreadingHTTPServer(("127.0.0.1"' not in m or "Access-Control-Allow" in m or m.count("self._ok_origin()") < 2:
    bad.append("ohkey_macropad.py: the local page must answer only this computer and our own page")

if "X-Frame-Options" not in m:
    bad.append("ohkey_macropad.py: another web site could show the local page inside its own")

# 4b. programs of Windows by their full path, never by name; no shell; and nothing in OhKey.ini can turn OhKey.exe on people
for p in SRC:
    s = read(p)
    if p == "src/ohkey_mac.py":
        continue
    if re.search(r"""\[\s*["'](powershell|cmd|netsh|ping|taskkill)(\.exe)?["']|["']cmd /c|shell=True""", s):
        bad.append(f"{p}: starts a Windows program by name, a planted one could run instead")
core = read("src/ohkey_core.py")
if not re.search(r"if FROZEN:.*\n\s+S\.update_repo = OWN_REPO", core) or 'OWN_REPO = "Littlei3oy/OhKey-Changer"' not in core:
    bad.append("ohkey_core.py: OhKey.exe must take updates from our own address only")
if not re.search(r"if FROZEN:.*\n\s+S\.log_level = min\(S\.log_level, 1\)", core):
    bad.append("ohkey_core.py: OhKey.exe must never write down every word")

# 5. the build
for f in os.listdir(os.path.join(ROOT, ".github/workflows")):
    w = read(".github/workflows/" + f)
    for use in re.findall(r"uses: (\S+)", w):
        if not re.search(r"@[0-9a-f]{40}$", use):
            bad.append(f"{f}: {use} is not fixed to a commit")
    for need in re.findall(r"-r (\S+\.txt)", w):
        if subprocess.run(["git", "ls-files", "--error-unmatch", need], cwd=ROOT, capture_output=True).returncode:
            bad.append(f"{f}: {need} is not in the repository")
    for line in re.findall(r"pip install.*", w):
        if "--require-hashes" not in line:
            bad.append(f"{f}: {line} installs without checksums")
    if "contents: write" in w.split("jobs:")[0]:
        bad.append(f"{f}: every step may write to GitHub")

for b in bad:
    print("BAD ", b)
print("RESULT:", "FAIL" if bad else "PASS")
sys.exit(1 if bad else 0)
