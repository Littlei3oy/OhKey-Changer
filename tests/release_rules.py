"""Release mistakes that must not happen twice (PRINCIPLES.md sections 7 and 10). Runs anywhere, no Windows needed.
  1. the build made v3.91 the latest version for everyone, before the owner tried it
  2. v3.91 came out with an empty "what changed" page
  3. the program named another company's program in its own texts
Prints RESULT: PASS or exits with an error."""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


bad = []
v = re.search(r'VERSION = "([\d.]+)"', read("src/ohkey_core.py")).group(1)

if v != "4.2" and not re.fullmatch(r"\d+\.\d\d", v):        # 4.3 would be "older" than 4.21 for every copy out there
    bad.append(f"VERSION {v}: two digits after the dot (4.21, 5.00)")

w = read(".github/workflows/release.yml")
creates = re.findall(r"gh release create.*", w)
if len(creates) != 1 or "--prerelease" not in creates[0]:
    bad.append("release.yml: a new version must be created once, with --prerelease")
edits = re.findall(r"gh release edit.*", w)               # only the text, never test version / Latest
if re.search(r"action-gh-release|--latest|make_latest", w) or \
        any(not re.fullmatch(r'gh release edit \$tag --notes-file "docs/releases/\$tag\.md"', e.strip()) for e in edits):
    bad.append("release.yml: the build may not decide what is Latest (only the owner does)")

notes = f"docs/releases/v{v}.md"
if not os.path.exists(os.path.join(ROOT, notes)):
    bad.append(f"{notes} is missing (what changed and why, English then Thai)")
else:
    en, _, th = read(notes).partition("**\u0e20\u0e32\u0e29\u0e32\u0e44\u0e17\u0e22**")
    if "Why:" not in en or "\u0e17\u0e33\u0e44\u0e21:" not in th:
        bad.append(f"{notes}: needs English with 'Why:' first, then Thai with '\u0e17\u0e33\u0e44\u0e21:'")
r = read("README.txt")
if not r.startswith(f"Oh!Key v{v} ") or f"\nv{v} (" not in r:
    bad.append(f"README.txt: first line and change list must have v{v}")

for p in ["src/ohkey_tools.py", "src/ohkey_settings.py", "src/ohkey_panel.py", "OhKey.pyw", "README.txt", notes] + \
        ["lang/" + f for f in os.listdir(os.path.join(ROOT, "lang"))]:
    if os.path.exists(os.path.join(ROOT, p)) and re.search(r"(?i)powertoys|rightlang", read(p)):
        bad.append(f"{p}: names another program")
for f in os.listdir(os.path.join(ROOT, "lang")):
    json.loads(read("lang/" + f))

for p in ["src/ohkey_settings.py"] + ["lang/" + f for f in os.listdir(os.path.join(ROOT, "lang"))]:
    if re.search(r"(?i)autohotkey|\\.ahk", read(p)):    # old notes in README.txt may keep it
        bad.append(f"{p}: names another program")

tools = read("src/ohkey_tools.py")                       # a tool that asks for administrator rights must say so
listed = set(re.findall(r'"(\w+)":', re.search(r"^ADMIN = \{(.*?)\}", tools, re.S | re.M).group(1)))
asks = {f for f in os.listdir(os.path.join(ROOT, "src")) if f.endswith(".py") and '"runas"' in read("src/" + f)}
asks |= {"OhKey.pyw"} if '"runas"' in read("OhKey.pyw") else set()
if asks != {f"ohkey_{t}.py" for t in listed}:
    bad.append(f"ohkey_tools.ADMIN lists {sorted(listed)}, but these ask for administrator rights: {sorted(asks)}")

for b in bad:
    print("BAD ", b)
print("RESULT:", "FAIL" if bad else "PASS")
sys.exit(1 if bad else 0)
