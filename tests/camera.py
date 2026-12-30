"""Camera Viewer (src/ohkey_camera.py): the guards tried for real. No camera and no Xiaomi account needed.
    python tests/camera.py            anywhere, without the internet
    python tests/camera.py --real     Windows or Mac: also downloads go2rtc, uses the system's own password store, and kills
                                      the program to see that go2rtc ends with it
    python tests/camera.py --exe OhKey.exe     after the build: OhKey.exe --camera opens, gives its page, and ends when told
Prints RESULT: PASS or fails."""
import http.client
import io
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ohkey_camera as cam

REAL = "--real" in sys.argv
CHILD = "--child" in sys.argv
if CHILD:                                                        # started by the kill test below: go2rtc on, then wait to be killed
    cam.DATA = sys.argv[-1]
    e = cam.Engine()
    e.start([], {})
    print(e.port, flush=True)
    time.sleep(120)
    sys.exit()

bad = []


def check(name, good):
    print("ok  " if good else "BAD ", name)
    if not good:
        bad.append(name)


if "--exe" in sys.argv:
    p = subprocess.Popen([os.path.abspath(sys.argv[-1]), "--camera"])
    end, link = time.time() + 90, None
    while time.time() < end and not link and p.poll() is None:
        link = cam._tell("/window")
        time.sleep(0.5)
    check("OhKey.exe --camera opens", bool(link))
    if link:
        host, path = re.fullmatch(r"http://([^/]+)(/.*)", link).groups()
        c = http.client.HTTPConnection(host, timeout=10)
        c.request("GET", path)
        r = c.getresponse()
        r.read()
        c.request("GET", "/", headers={"Cookie": r.headers["Set-Cookie"].split(";")[0]})
        r = c.getresponse()
        check("the page is in OhKey.exe", r.status == 200 and b"Camera Viewer" in r.read())
        cam._tell("/quit")
        try:
            check("it ends when told", p.wait(30) == 0)
        except subprocess.TimeoutExpired:
            check("it ends when told", False)
        check("nothing says it is still open", not os.path.exists(cam._running_file()))
    print("RESULT:", "FAIL" if bad else "PASS")
    sys.exit(1 if bad else 0)


class Memory:
    data = b""

    def load(self):
        return self.data

    def save(self, data):
        self.data = data

    def clear(self):
        self.data = b""


system_store, cam.STORE, cam.DATA = cam.STORE, Memory(), tempfile.mkdtemp()
CAMS = [{"id": "cam_1", "name": "A", "brand": "Xiaomi", "account": "11", "region": "sg", "ip": "192.168.1.5", "did": "5&x=1", "model": "m"},
        {"id": "cam_2", "name": "B", "brand": "Xiaomi", "account": "22", "region": "sg", "ip": "192.168.1.6", "did": "6", "model": "m"}]
KEYS = {"11": "V1:secret-one", "22": "V1:secret-two"}

# 1. what go2rtc is told
text, env = cam.engine_config(5000, CAMS, KEYS)
check("no secret in its settings file", not any(s in text for s in env.values()) and set(KEYS.values()) <= set(env.values()))
check("listens on this computer only", re.findall(r"listen: (.*)", text) == ['"127.0.0.1:5000"'] and "local_auth: true" in text)
check("nothing that runs commands or opens a port to the network", set(cam.MODULES) == {"api", "ws", "mp4", "xiaomi"} and "modules: " in text)
check("it writes no log", "level: disabled" in text)
check("a camera cannot add to its own address", "did=5%26x%3D1&model=m" in text)

# 2. the download
for data in (b"", b"other file"):
    try:
        cam.unpack(data)
        check("a wrong download is refused", False)
    except (ValueError, KeyError):
        check("a wrong download is refused", not os.path.exists(cam.engine_path()))
os.makedirs(os.path.dirname(cam.engine_path()), exist_ok=True)
with open(cam.engine_path(), "wb") as f:
    f.write(b"changed later")
try:
    cam.Engine().start([], {})
    check("a changed program is not started", False)
except OSError:
    check("a changed program is not started", True)
os.remove(cam.engine_path())

# 3. forgetting
cam.save({"accounts": dict(KEYS), "cameras": CAMS[:1]})
check("the last camera of an account takes the sign-in along", cam.load()["accounts"] == {"11": KEYS["11"]})
cam.save({"accounts": dict(KEYS), "cameras": []})
check("no cameras: nothing is kept", cam.STORE.data == b"")
cam.save({"accounts": dict(KEYS), "cameras": CAMS})

# 4. the page answers only the window Oh!Key opened
v = cam.Viewer()
v.do_boom = lambda q: 1 / 0
pages = cam.Pages(v)


def ask(method, path, cookie=True, host=None, **head):
    c = http.client.HTTPConnection("127.0.0.1", pages.port, timeout=5)
    h = {"Host": host or pages.host, **{k.replace("_", "-"): x for k, x in head.items()}}
    if cookie:
        h["Cookie"] = "ohkeycam=" + (pages.session if cookie is True else cookie)
    c.request(method, path, body=b"{}" if method == "POST" else None, headers=h)
    r = c.getresponse()
    return r.status, r.read().decode("utf-8", "replace"), r.headers


ME = {"X_OhKey": "1", "Origin": "http://" + pages.host}
WS = {"Origin": ME["Origin"], "Sec_WebSocket_Key": "dGhlIHNhbXBsZSBub25jZQ=="}
link = pages.new_link().split(pages.host)[1]
check("a link opens once", ask("GET", link, cookie=False)[0] == 303 and ask("GET", link, cookie=False)[0] == 403)
check("a link does not open under another name", ask("GET", pages.new_link().split(pages.host)[1], cookie=False, host="evil.example")[0] == 403)
code, page, head = ask("GET", "/")
check("our window gets the page", code == 200 and "NONCE" not in page and "/*WORDS*/" not in page)
csp = head["Content-Security-Policy"]
check("the page loads nothing from the internet and nobody can put it in theirs",
      "default-src 'none'" in csp and "frame-ancestors 'none'" in csp and "unsafe" not in csp and "http" not in csp)
for path in ("/", "/state", "/alive", "/live/cam_1"):
    check(path + ": without the cookie, with a wrong one, or under another name: nothing",
          {ask("GET", path, cookie=False, **WS)[0], ask("GET", path, cookie="x", **WS)[0], ask("GET", path, host="evil.example", **WS)[0]} == {403})
check("no sign-in, address or number of a camera in what the page gets", not re.search(r"V1:|192\.168|\bdid\b", ask("GET", "/state")[1]))
check("another web site cannot give orders", {ask("POST", "/remove", X_OhKey="1", Origin="http://evil.example")[0], ask("POST", "/remove", X_OhKey="1")[0],
                                              ask("POST", "/remove", Origin=ME["Origin"])[0], ask("POST", "/remove", cookie=False, **ME)[0]} == {403})
check("only the orders on the list", ask("POST", "/boom", **ME)[0] == 403 and ask("POST", "/window")[0] == 403 and ask("POST", "/quit")[0] == 403)
check("another web site cannot watch", ask("GET", "/live/cam_1", **{**WS, "Origin": "http://evil.example"})[0] == 403)
check("only our cameras", ask("GET", "/live/exec:calc", **WS)[0] == 403)
check("our own address only", pages.httpd.server_address[0] == "127.0.0.1")
cam.SAY.add("boom")
err, sys.stderr = sys.stderr, io.StringIO()
v.do_boom = lambda q: (_ for _ in ()).throw(OSError("192.168.1.5 V1:secret-one"))
ask("POST", "/boom", **ME)
log, sys.stderr = sys.stderr.getvalue(), err
check("an error writes no address and no secret in the log", "OSError" in log and "192" not in log and "secret" not in log)

# 5. a sign-in without a camera is forgotten, and the key is taken out of go2rtc's file
e = cam.Engine()
e.cfg = os.path.join(cam.DATA, "x.yaml")
with open(e.cfg, "w") as f:
    f.write('xiaomi:\n  "123": V1:abc+/=\n')
check("the new sign-in is read and its file is gone", e.take_sign_in() == ("123", "V1:abc+/=") and not os.path.exists(e.cfg))
v.engine.start, v.fresh = (lambda *a: None), {"123": "V1:abc"}
v.do_cancel({})
check("a cancelled sign-in is forgotten", v.fresh == {} and "123" not in cam.load()["accounts"])

# 6. the window closes: it ends by itself
v.last_seen = time.monotonic()
t = threading.Thread(target=v.wait, args=(1,), daemon=True)
s = socket.create_connection(("127.0.0.1", pages.port))
s.sendall(("GET /alive HTTP/1.1\r\nHost: %s\r\nCookie: ohkeycam=%s\r\n\r\n" % (pages.host, pages.session)).encode())
s.recv(100)
t.start()
time.sleep(3)
check("stays while the window is open", not v.quit.is_set())
s.close()
t.join(15)
check("ends after the window is closed", v.quit.is_set())

# 7. for real
if REAL:
    a = json.dumps({"t": "\u0e01" * 3000}).encode()             # longer than one piece in the Mac's Keychain
    system_store.save(a)
    check("the system's store gives back what went in", system_store.load() == a)
    if sys.platform == "win32":
        with open(system_store._path(), "rb") as f:
            check("the file cannot be read as it is", b"0e01" not in f.read())
    system_store.save(b"short")
    check("a shorter list leaves nothing of the longer one", system_store.load() == b"short")
    system_store.clear()
    check("cleared", system_store.load() == b"")

    cam.download(lambda n: None)
    check("go2rtc was downloaded and is the right one", cam.engine_ok())
    e = cam.Engine()
    e.start(CAMS, KEYS)
    check("it runs, and its settings file is gone", e.running() and not os.path.exists(e.cfg))
    auth, e.auth = e.auth, ""
    check("without the password it says nothing", e.ask("GET", "/api")[0] == 401)
    e.auth = auth
    check("its other pages are off", {e.ask("GET", p)[0] for p in ("/api/config", "/api/streams", "/api/log", "/api/exit", "/")} == {404})
    for ip in {x[4][0] for x in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)} - {"127.0.0.1", "127.0.1.1"}:
        with socket.socket() as s:
            s.settimeout(3)
            check("other computers cannot reach it", s.connect_ex((ip, e.port)) != 0)
    out = subprocess.run(["netstat", "-ano" if sys.platform == "win32" else "-anv"], capture_output=True, text=True, errors="replace").stdout
    check("the old open ports are not there", not re.search(r"[:.](1984|8554|8555)\s+\S+\s+LISTEN", out))
    e.stop()
    check("stopped", not e.running())
    p = subprocess.Popen([sys.executable, os.path.abspath(__file__), "--child", cam.DATA], stdout=subprocess.PIPE)
    port = int(p.stdout.readline())
    with socket.socket() as s:
        check("the test of the kill test: it runs", s.connect_ex(("127.0.0.1", port)) == 0)
    p.kill()
    p.wait()
    time.sleep(2)
    with socket.socket() as s:
        s.settimeout(5)
        check("Oh!Key is killed: go2rtc ends with it", s.connect_ex(("127.0.0.1", port)) != 0)
    cam.forget()
    check("forgotten: nothing left on the computer", not os.path.exists(cam.DATA))

print("RESULT:", "FAIL" if bad else "PASS")
sys.exit(1 if bad else 0)
