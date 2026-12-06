"""Tray-menu rules that crashed Oh!Key before (PRINCIPLES.md section 9). Runs without Windows.
  1. a menu action takes at most 2 arguments (icon, item)        - v3.62 would not start
  2. update_menu() / refresh_tray() is never called from the watch loop
     without checking that something the menu shows changed       - v3.65 "Invalid menu handle"
Prints RESULT: PASS or exits with an error."""
import ast
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES = ["OhKey.pyw", "ohkey_tray.py", "ohkey_update.py", "ohkey_tools.py"]
src = {f: open(os.path.join(ROOT, f), encoding="utf-8").read() for f in FILES}
bad = []

# 1. every function passed as a MenuItem action takes <= 2 positional arguments
defs = {}
for f, s in src.items():
    for n in ast.walk(ast.parse(s)):
        if isinstance(n, ast.FunctionDef):
            defs[n.name] = len(n.args.args)
for f, s in src.items():
    for n in ast.walk(ast.parse(s)):
        if isinstance(n, ast.Call) and getattr(n.func, "attr", getattr(n.func, "id", "")) == "MenuItem" and len(n.args) > 1:
            a = n.args[1]
            if isinstance(a, ast.Name) and defs.get(a.id, 0) > 2:
                bad.append(f"{f}: menu action {a.id}() takes {defs[a.id]} arguments (pystray allows 2)")

# 2. in watch_thread, refresh_tray()/update_menu() only inside an 'if sig != ...' check
s = src["OhKey.pyw"]
w = s[s.index("def watch_thread"):]
w = w[:w.index("\ndef ", 5)]
for m in re.finditer(r"(refresh_tray\(\)|update_menu\(\))", w):
    before = w[:m.start()].splitlines()[-3:]
    if not any("menu_sig" in line or "sig !=" in line for line in before):
        bad.append("OhKey.pyw watch_thread: tray menu rebuilt without checking that it changed")

for b in bad:
    print("FAIL:", b)
print("RESULT:", "FAIL" if bad else "PASS")
sys.exit(1 if bad else 0)
