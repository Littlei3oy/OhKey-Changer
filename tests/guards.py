"""The guards that keep people safe, tried for real: each one is made to do its work and the result is looked at, not the text of
the code. Take a guard out of the program and this test must fail. Runs anywhere, no Windows needed. Prints RESULT: PASS or fails."""
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import sim                                                       # Windows parts stubbed
import ohkey_core as core
import ohkey_macropad as mp
import ohkey_update as up

ok, S, bad = sim.ok, sim.ok.S, []


def check(name, good):
    print("ok  " if good else "BAD ", name)
    if not good:
        bad.append(name)


def queue():
    out = []
    while not ok.Q.empty():
        out.append(ok.Q.get())
    return out


def hold_shift(vk):
    real, ok.down = ok.down, lambda k: k == 0x10
    try:
        return ok.on_keydown(vk, False)
    finally:
        ok.down = real


def type_(text, thai=False):
    """-> what stands in the box, and what went to the worker (popups, learned words, log)"""
    queue()
    return sim.run(text, thai), queue()


# 1. password boxes: nothing changed, kept, shown, learned or written down - by itself or with the keys
FIXABLE = "l;ylfu"                                               # is fixed everywhere else (the test of the test)
check("outside a password box the word is fixed", "สวัสดี" in type_(FIXABLE + " ")[0])
ok.password_field, S.log_level = (lambda: True), 1
for mode in ("Auto", "Manual"):
    S.mode = mode
    for text in (FIXABLE + " ", FIXABLE + "\n", "secretpw"):
        out, q = type_(text)
        check(f"password box, {mode}: {text!r} stays", out == text and not S.buf and all(x[0] == "hint" for x in q))
    check(f"password box, {mode}: Shift+Backspace is a normal key", hold_shift(0x08) is False and all(x[0] == "hint" for x in queue()))
ok.password_field = lambda: False
S.mode = "Auto"
type_("secretpw")                                                # typed outside, then the cursor goes into a password box
ok.password_field = lambda: True
check("the fix key inside does not touch the word from before", hold_shift(0x08) is False and "secretpw" in "".join(sim.OUT))
ok.password_field, S.log_level = (lambda: False), 0

# 2. where Oh!Key must be quiet
for flag in ("excluded", "in_game", "retired"):
    was = getattr(S, flag)
    setattr(S, flag, True)
    check(f"nothing is changed while S.{flag}", type_(FIXABLE + " ")[0] == FIXABLE + " ")
    check(f"the fix key does nothing while S.{flag}", hold_shift(0x08) is False)
    setattr(S, flag, was)

# 3. a fix that was taken back is learned
out, _ = type_("g0k ")                                        # changed on Space
hold_shift(0x08)
ok.on_keydown(sim.VK["a"], False)
check("a fix taken back is learned", any(x[0] == "learn" for x in queue()))

# 4. updates: the real job, with a pretend GitHub. Only the right file may start
started, said = [], []


class Icon:
    def update_menu(self):
        pass

    def stop(self):
        pass


REPO = "Littlei3oy/OhKey-Changer"
URL = f"https://github.com/{REPO}/releases/download/v99.00/OhKey-Setup-v99.00.exe"
BODY = b"the real installer"
RIGHT = "sha256:" + hashlib.sha256(BODY).hexdigest()


def update(body, digest, url=URL):
    started.clear(), said.clear()
    a = {"name": "OhKey-Setup-v99.00.exe", "browser_download_url": url}
    if digest is not None:
        a["digest"] = digest
    files = []

    def get(u, timeout=0):
        if "api.github.com" in u:
            return io.BytesIO(json.dumps({"tag_name": "v99.00", "assets": [a]}).encode())
        return io.BytesIO(body)

    def popen(cmd, **k):
        started.append(cmd)
    up.FROZEN, up.IS_WIN, up.IS_MAC = True, True, False
    up.S.update_repo, up.S.update = REPO, None
    up.http_get, up.tray_msg = get, lambda t, *x, **k: said.append(t)
    up.system_file, up.clean_env = (lambda n: n), (lambda: {})
    up.release_instance = up.stop_listener = lambda: None
    up.subprocess = type("P", (), {"Popen": staticmethod(popen)})
    up.UPDATE.clear(), up.UPDATE.update(busy=False)
    tmp = tempfile.mkdtemp()
    up.tempfile = type("T", (), {"mkdtemp": staticmethod(lambda prefix="": tmp)})
    err, sys.stderr = sys.stderr, io.StringIO()
    try:
        up._update_job(Icon())
    finally:
        sys.stderr = err
    files = os.listdir(tmp)
    return bool(started), files


check("the right update file starts", update(BODY, RIGHT) == (True, ["OhKey-Setup-v99.00.exe"]))
check("a changed update file is deleted and never starts", update(b"changed", RIGHT) == (False, []))
check("... and the person is told", any("could not be checked" in t for t in said))
check("no checksum from GitHub: deleted, never starts", update(BODY, None) == (False, []))
check("an update from another address never starts", update(BODY, RIGHT, "https://evil.example/OhKey-Setup-v99.00.exe")[0] is False)
up.S.update_src, up.S.update_dir = "folder", tempfile.mkdtemp()
with open(os.path.join(up.S.update_dir, "OhKey-Setup-v99.99.exe"), "wb") as f:
    f.write(b"planted")
update(b"changed", RIGHT)
check("a file planted in a folder is never an update", not up.S.update or "99.99" not in str(up.S.update[1]))
up.IS_WIN, up.IS_MAC = False, True
check("the Mac app sees its own new version", bool(up.zip_kind_ok("OhKey-v99.00-mac.dmg")) and not up.zip_kind_ok("OhKey-Setup-v99.00.exe"))

# 5. a zip can only write inside the program folder
top = tempfile.mkdtemp()
up.FROZEN, up.IS_WIN, up.IS_MAC = False, True, False
up.BASE, up.PREV_DIR = os.path.join(top, "app"), os.path.join(top, "app", "previous")
os.makedirs(up.BASE)
z = os.path.join(top, "u.zip")
with zipfile.ZipFile(z, "w") as f:
    f.writestr("OhKey/OhKey.pyw", "x")
    f.writestr("OhKey/../../out.txt", "x")
    f.writestr("OhKey/../app-next-door/out.txt", "x")
up.apply_zip(z)
check("a zip never writes outside the program folder", sorted(os.listdir(top)) == ["app", "u.zip"] and os.listdir(up.BASE) == ["OhKey.pyw"])

# 6. the macropad page answers only itself
saved = []
mp.save_and_apply = lambda text: (saved.append(text), (True, "ok"))[1]
mp.PORT = 48943
httpd = mp._server()


def ask(path, data=None, **head):
    r = urllib.request.Request(f"http://127.0.0.1:{mp.PORT}{path}", data=data, headers={k.replace("_", "-"): v for k, v in head.items()})
    try:
        with urllib.request.urlopen(r, timeout=5) as a:
            return a.status
    except urllib.error.HTTPError as e:
        return e.code


check("our own page can save", ask("/save", b"x", X_OhKey="1") == 200 and saved == ["x"])
check("another web site cannot save", ask("/save", b"x") == 403 and ask("/save", b"x", X_OhKey="1", Host="evil.example") == 403 and len(saved) == 1)
check("another name for this computer gets nothing", ask("/", Host="evil.example") == 403)
httpd.shutdown()

# 7. removing Oh!Key asks first, and No means no
gone = []
ok.shutil = type("Sh", (), {"rmtree": staticmethod(lambda *a, **k: gone.append(a))})
ok.autostart_disable = ok.spawn = ok.stop_listener = ok.release_instance = lambda *a, **k: gone.append(a)
ok.BASE = tempfile.mkdtemp()
asked = []
ok.msgbox = lambda *a, **k: (asked.append(a), 7)[1]               # 7 = No
ok.uninstall(type("I", (), {"stop": lambda self: gone.append("stop")})(), None)
check("uninstall asks, and No removes nothing", len(asked) == 1 and not gone and os.path.isdir(ok.BASE))


# 8. the settings file: Settings (a program of its own) and the tray part write at the same time, nothing may get lost
WRITER = """import sys; sys.path.insert(0, sys.argv[1]); import ohkey_core as c; c.INI = sys.argv[2]
sys.stdout.write("ready"); sys.stdout.flush(); sys.stdin.readline()
for i in range(150): c.ini_set(sys.argv[3], str(i))"""
ini = os.path.join(tempfile.mkdtemp(), "OhKey.ini")
with open(ini, "w", encoding="utf-8") as f:
    f.write("[General]\nLayoutPair=ru-en\nToolsOn=mouse\n" + "; a comment\n" * 200)
ps = [subprocess.Popen([sys.executable, "-c", WRITER, os.path.join(ROOT, "src"), ini, k], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
      for k in ("Mode", "HintsShown", "UpdateAsked")]
for p in ps:
    p.stdout.read(5)
for p in ps:
    p.stdin.write(b"\n"), p.stdin.flush()
half = 0
while any(p.poll() is None for p in ps):                          # a reader at the same time never sees half a file
    try:
        with open(ini, encoding="utf-8") as f:
            half += f.read().count("; a comment") != 200
    except PermissionError:
        pass
with open(ini, encoding="utf-8") as f:
    t = f.read()
check("three programs write the settings at once: nothing lost", not any(p.returncode for p in ps) and t.count("; a comment") == 200
      and all(w in t for w in ("LayoutPair=ru-en", "ToolsOn=mouse", "Mode=149", "HintsShown=149", "UpdateAsked=149")))
check("nobody reads half a settings file", not half)
print("RESULT:", "FAIL" if bad else "PASS")
sys.exit(1 if bad else 0)
