"""Settings opened on a tool, then General, then another language: the window comes back on General, in the same place.
Needs Windows (a real window)."""
import importlib.machinery
import importlib.util
import os
import sys
import time
import tkinter as tk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
loader = importlib.machinery.SourceFileLoader("ohkey_app", os.path.join(ROOT, "OhKey.pyw"))
app = importlib.util.module_from_spec(importlib.util.spec_from_loader("ohkey_app", loader))
sys.modules["ohkey_app"] = app
loader.exec_module(app)
import ohkey_settings                                             # noqa: E402

app.ini_set("Language", "en")
app.ini_set("SettingsGoTo", "awake@1")
seen = []


def every(w):
    yield w
    for c in w.winfo_children():
        yield from every(c)


def find(root, text):
    return [w for w in every(root) if w.winfo_class() in ("Label", "Button") and w.cget("text") == text and w.winfo_ismapped()]


def wait(root, sec):
    end = time.time() + sec
    while time.time() < end:
        root.update()
        time.sleep(0.02)


def loop(root, *_a):
    wait(root, 1.5)
    chosen = [w.cget("text") for w in every(root) if w.winfo_class() == "Label" and w.cget("bg") == "#E0E7FF"]
    seen.append((chosen, root.winfo_x(), root.winfo_y()))
    if len(seen) == 1:
        root.geometry("+37+21")
        find(root, "General")[0].event_generate("<Button-1>")
        wait(root, 0.8)
        seen[0] += (root.winfo_x(), root.winfo_y())
        find(root, "\u0e44\u0e17\u0e22")[0].event_generate("<Button-1>")
    else:
        root.destroy()


tk.Tk.mainloop = tk.Misc.mainloop = loop
ohkey_settings.run(app)
print(ascii(seen))
first, second = seen
ok = first[0] == ["Tools"] and app.ini_get("Language", "") == "th" and second[0] == [app.tr("General")] and second[1:3] == first[3:5]
print("RESULT: " + ("PASS" if ok else "FAIL"))
os._exit(not ok)
