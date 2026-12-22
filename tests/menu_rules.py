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
FILES = ["OhKey.pyw", "src/ohkey_tray.py", "src/ohkey_update.py", "src/ohkey_tools.py"]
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

# 3. every name the tray menu uses exists (v3.84 shipped a menu action that was never defined:
#    Oh!Key would not start). Names inside main() must be defined in main() or at module level.
import builtins
sys.path[:0] = [os.path.join(ROOT, "tests"), ROOT]
try:
    import sim                                       # loads OhKey.pyw with Windows parts stubbed
    mod = sim.ok
    tree = ast.parse(src["OhKey.pyw"])
    main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    local = {n.name for n in ast.walk(main) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    local |= {t.id for n in ast.walk(main) if isinstance(n, (ast.Assign, ast.For, ast.With, ast.comprehension))
              for t in ast.walk(n) if isinstance(t, ast.Name) and isinstance(t.ctx, ast.Store)}
    local |= {a.arg for n in ast.walk(main) if isinstance(n, (ast.FunctionDef, ast.Lambda)) for a in n.args.args}
    local |= {a.asname or a.name.split(".")[0] for n in ast.walk(main) if isinstance(n, (ast.Import, ast.ImportFrom))
              for a in n.names}
    for n in ast.walk(main):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load) and n.id not in local \
                and not hasattr(mod, n.id) and not hasattr(builtins, n.id):
            bad.append(f"OhKey.pyw main(): '{n.id}' is used but never defined (line {n.lineno})")
except Exception as e:
    bad.append(f"could not load OhKey.pyw to check names: {e!r}")

for b in bad:
    print("FAIL:", b)
print("RESULT:", "FAIL" if bad else "PASS")
sys.exit(1 if bad else 0)
