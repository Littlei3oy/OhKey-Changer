"""Oh!Key tool "Camera Viewer": home cameras of different brands, live, in one window on this computer.
A process of its own (OhKey --camera), so it can never slow the typing fix down. It has three parts:
- a small page server on 127.0.0.1 (tools/camera.html), only for the window Oh!Key opened itself (a one-time key, then a cookie);
- go2rtc (MIT, github.com/AlexxIT/go2rtc), which talks to the cameras. It is not in OhKey.exe: it is downloaded once, when the person
  says so, in one fixed version that must match the SHA-256 below. It runs only while the window is open;
- the store: sign-in and camera list, locked by Windows (DPAPI) or in the Mac's Keychain, never next to OhKey.exe (that folder can
  be in a cloud drive). Oh!Key never keeps the password, only the sign-in key the camera's company gives back.
Never write a password, sign-in key, address or picture of a camera in a log. Uses ohkey_core and ohkey_lang only."""
import base64
import hashlib
import hmac
import http.client
import http.cookies
import http.server
import io
import json
import os
import platform
import re
import secrets
import shutil
import socket
import subprocess
import sys
import tarfile
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
import zipfile

from ohkey_core import BASE, LAUNCH
from ohkey_lang import tr

READY = sys.platform in ("win32", "darwin")
PAGE = os.path.join(BASE, "tools", "camera.html")
DATA = (os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "OhKey-Camera") if sys.platform == "win32"
        else os.path.expanduser("~/Library/Application Support/OhKey-Camera"))

# ---- go2rtc: one version, checked before it is unpacked and again before every start ----
ENGINE_VERSION = "1.11.0"
ENGINE_URL = "https://github.com/AlexxIT/go2rtc/releases/download/v" + ENGINE_VERSION + "/"
ENGINES = {  # computer: (file, size, SHA-256 of the file, SHA-256 of the program in it)
    "win-amd64": ("go2rtc_win64.zip", 8295611, "581e7d4974df534c6412bde40b60feca5ac26f38a0491b5be879e8b680626668",
                  "f2a9ab0f10f6e2fc998e320fda15d01edf5b3c66a5f834371e683c1d9bc899ba"),
    "win-x86": ("go2rtc_win32.zip", 8020174, "9485bec7144c41a6f6d6e4c0818bc52baf8cec1500152eb07b96cfa464f4dda4",
                "ce8c90929f4708ac0aaf5e4f1c0754bbce6c2abee35f458cfbf89c5fd9b9a35b"),
    "win-arm64": ("go2rtc_win_arm64.zip", 7375163, "99a4565001e43a0630d2fe57e97051618a6887340a794bc76a4335b3eb1999df",
                  "cd653f9c3f94bba87876c9aa4bafa902b45cf12c42f59dac0ef23b329c52e530"),
    "mac-amd64": ("go2rtc_darwin_amd64.tar.gz", 8338875, "b9103d0c3e1f95c08a6284dc37814acc7145460665f1876f6cf898f2b6ec9e89",
                  "290ad15ad945bf8ccea08fa8d0ebab468d5bef903d7391335ace6bc87f58dcff"),
    "mac-arm64": ("go2rtc_darwin_arm64.tar.gz", 7654709, "9f05e7997efe15305b4287894925d0c422a3b98b685f741be711f265d509dbaf",
                  "e0fd21aff24ce7ae52e7cfde2004c4d7959f52f188d895d47b417e93cdea6746"),
}
# The only parts of go2rtc that are switched on. Not here on purpose: exec, echo, expr, ffmpeg (they run commands), rtsp and webrtc
# (they would open ports to the whole home network), http (would fetch any address), ngrok.
MODULES = ["api", "ws", "mp4", "xiaomi"]
PATHS = ["/api", "/api/ws", "/api/xiaomi"]
REGIONS = ("sg", "cn", "de", "us", "i2", "ru", "tw", "in")       # Xiaomi keeps a camera in one of these; the person need not know which


def this_computer():
    m = platform.machine().lower()
    cpu = "arm64" if m in ("arm64", "aarch64") else "amd64" if m in ("amd64", "x86_64") else "x86"
    return ("mac-" if sys.platform == "darwin" else "win-") + cpu


def engine_path():
    return os.path.join(DATA, "go2rtc-" + ENGINE_VERSION, "go2rtc.exe" if sys.platform == "win32" else "go2rtc")


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def engine_ok():
    try:
        with open(engine_path(), "rb") as f:
            return _sha(f.read()) == ENGINES[this_computer()][3]
    except (OSError, KeyError):
        return False


def private_folder(path):
    os.makedirs(path, mode=0o700, exist_ok=True)


def unpack(data):
    """the checked download -> the one program in it, checked too. ValueError = not the file we know, nothing is kept"""
    name, _size, want, want_exe = ENGINES[this_computer()]
    if _sha(data) != want:
        raise ValueError("the download is not the file we know")
    if name.endswith(".zip"):
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            exe = z.read(z.namelist()[0])
    else:
        with tarfile.open(fileobj=io.BytesIO(data)) as t:
            exe = t.extractfile(next(m for m in t if m.isfile())).read()
    if _sha(exe) != want_exe:
        raise ValueError("the program is not the one we know")
    path = engine_path()
    private_folder(os.path.dirname(path))
    with open(path + ".new", "wb") as f:
        f.write(exe)
    os.chmod(path + ".new", 0o700)
    os.replace(path + ".new", path)


def download(progress):
    name, size = ENGINES[this_computer()][:2]
    data = b""
    with urllib.request.urlopen(ENGINE_URL + name, timeout=30) as r:
        while True:
            part = r.read(65536)
            if not part:
                break
            data += part
            if len(data) > size:                                   # longer than the file we know: stop
                raise ValueError("the download is not the file we know")
            progress(len(data) * 100 // size)
    unpack(data)


# ---- the store: {"accounts": {user id: sign-in key}, "cameras": [{id, name, brand, account, region, ip, did, model}]} ----
class WindowsStore:
    """a file only this Windows user on this computer can open (DPAPI)"""

    def _path(self):
        return os.path.join(DATA, "cameras.dat")

    @staticmethod
    def _crypt(name, data):
        import ctypes
        import ctypes.wintypes as wt

        class Blob(ctypes.Structure):
            _fields_ = [("n", wt.DWORD), ("p", ctypes.POINTER(ctypes.c_char))]
        crypt32, kernel32 = ctypes.WinDLL("crypt32", use_last_error=True), ctypes.WinDLL("kernel32")
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        buf = ctypes.create_string_buffer(data, len(data))
        src, out = Blob(len(data), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), Blob()
        if not getattr(crypt32, name)(ctypes.byref(src), None, None, None, None, 1, ctypes.byref(out)):    # 1 = never ask
            raise OSError("Windows could not open the camera list")
        try:
            return ctypes.string_at(out.p, out.n)
        finally:
            kernel32.LocalFree(out.p)

    def load(self):
        try:
            with open(self._path(), "rb") as f:
                return self._crypt("CryptUnprotectData", f.read())
        except FileNotFoundError:
            return b""

    def save(self, data):
        private_folder(DATA)
        with open(self._path() + ".new", "wb") as f:
            f.write(self._crypt("CryptProtectData", data))
        os.replace(self._path() + ".new", self._path())

    def clear(self):
        for p in (self._path(), self._path() + ".new"):
            if os.path.exists(p):
                os.remove(p)


class MacStore:
    """the Mac's Keychain, in pieces (the security program takes short lines only). The text goes in through its input, never on the
    command line, where other programs could read it"""
    NAME = "OhKey Camera Viewer"
    PIECE = 1500

    @staticmethod
    def _run(*args, text=None):
        return subprocess.run(["/usr/bin/security", *args], input=text, capture_output=True, text=True, timeout=60)

    def load(self):
        out = ""
        for i in range(100):
            r = self._run("find-generic-password", "-s", self.NAME, "-a", str(i), "-w")
            if r.returncode == 44 or not r.stdout.strip() and r.returncode == 0:      # 44 = there is no such item
                break
            if r.returncode:
                raise OSError("the Keychain did not open")
            out += r.stdout.strip()
        return base64.b64decode(out)

    def save(self, data):
        text = base64.b64encode(data).decode()
        parts = [text[i:i + self.PIECE] for i in range(0, len(text), self.PIECE)]
        for i, part in enumerate(parts):
            r = self._run("-i", text=f'add-generic-password -U -s "{self.NAME}" -a {i} -w "{part}"\n')
            if r.returncode or r.stderr.strip():
                raise OSError("the Keychain did not save")
        self.clear(len(parts))

    def clear(self, start=0):
        for i in range(start, 100):
            if self._run("delete-generic-password", "-s", self.NAME, "-a", str(i)).returncode:
                break


STORE = MacStore() if sys.platform == "darwin" else WindowsStore()


def load():
    raw = STORE.load()
    d = json.loads(raw) if raw else {}
    return {"accounts": d.get("accounts", {}), "cameras": d.get("cameras", [])}


def save(d):
    used = {c["account"] for c in d["cameras"]}
    d["accounts"] = {k: v for k, v in d["accounts"].items() if k in used}     # the last camera of an account takes its sign-in along
    if d["cameras"]:
        STORE.save(json.dumps(d).encode())
    else:
        STORE.clear()


# ---- go2rtc while the window is open ----
def camera_url(c):
    return "xiaomi://%s:%s@%s?did=%s&model=%s" % tuple(urllib.parse.quote(str(c[k]), safe="") for k in
                                                       ("account", "region", "ip", "did", "model"))


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def engine_config(port, cameras, accounts):
    """-> (text of the settings file, secrets for its environment). The file never holds a secret, only ${NAMES}"""
    env, lines = {"OHKEY_CAM_API": secrets.token_urlsafe(32)}, []
    q = json.dumps
    lines += ["app:", "  modules: " + q(MODULES), "api:", "  listen: " + q("127.0.0.1:%d" % port), "  username: ohkey",
              '  password: "${OHKEY_CAM_API}"', "  local_auth: true", "  allow_paths: " + q(PATHS),
              "log:", "  level: disabled", "streams:" if cameras else "streams: {}"]
    lines += ["  %s: %s" % (c["id"], q(camera_url(c))) for c in cameras]
    if accounts:
        lines.append("xiaomi:")
        for i, (uid, key) in enumerate(accounts.items()):
            env["OHKEY_CAM_%d" % i] = key
            lines.append('  "%s": "${OHKEY_CAM_%d}"' % (uid, i))
    return "\n".join(lines) + "\n", env


def _tie_to_us(p):
    """Windows: go2rtc ends with this process, also when this process is killed (a job that closes with its last handle)"""
    import ctypes
    import ctypes.wintypes as wt

    class Basic(ctypes.Structure):
        _fields_ = [("a", ctypes.c_int64), ("b", ctypes.c_int64), ("flags", wt.DWORD), ("c", ctypes.c_size_t), ("d", ctypes.c_size_t),
                    ("e", wt.DWORD), ("f", ctypes.c_size_t), ("g", wt.DWORD), ("h", wt.DWORD)]

    class Limits(ctypes.Structure):
        _fields_ = [("basic", Basic), ("io", ctypes.c_uint64 * 6), ("m", ctypes.c_size_t * 4)]
    k = ctypes.WinDLL("kernel32", use_last_error=True)
    k.CreateJobObjectW.restype = wt.HANDLE
    k.CreateJobObjectW.argtypes = [ctypes.c_void_p, wt.LPCWSTR]
    k.SetInformationJobObject.argtypes = [wt.HANDLE, ctypes.c_int, ctypes.c_void_p, wt.DWORD]
    k.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    job, lim = k.CreateJobObjectW(None, None), Limits()
    lim.basic.flags = 0x2000                                       # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    if not (job and k.SetInformationJobObject(job, 9, ctypes.byref(lim), ctypes.sizeof(lim))
            and k.AssignProcessToJobObject(job, int(p._handle))):
        p.kill()
        raise OSError("could not tie the camera program to Oh!Key")
    return job                                                     # kept open for as long as we live


class Engine:
    def __init__(self):
        self.p = self.job = None
        self.port, self.auth, self.cfg = 0, "", ""

    def running(self):
        return bool(self.p) and self.p.poll() is None

    def start(self, cameras, accounts):
        self.stop()
        if not engine_ok():
            raise OSError("no camera program")
        folder = os.path.join(DATA, "run")
        private_folder(folder)
        for _ in range(3):                                         # another program can take the port in between
            self.port = free_port()
            self.cfg = os.path.join(folder, "go2rtc.yaml")
            text, env = engine_config(self.port, cameras, accounts)
            with open(self.cfg, "w", encoding="utf-8") as f:
                f.write(text)
            self.auth = "Basic " + base64.b64encode(("ohkey:" + env["OHKEY_CAM_API"]).encode()).decode()
            keep = {k: v for k, v in os.environ.items() if k.upper() in ("SYSTEMROOT", "TEMP", "TMP", "HOME", "PATH", "HTTPS_PROXY", "SSL_CERT_FILE")}
            opt = {"cwd": folder, "env": {**keep, **env}, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
            if sys.platform == "win32":
                self.p = subprocess.Popen([engine_path(), "-c", self.cfg], stdin=subprocess.DEVNULL, creationflags=0x08000000, **opt)
                self.job = _tie_to_us(self.p)
            else:                                                  # a small shell waits on a pipe from us: we are gone = it ends go2rtc
                self.p = subprocess.Popen(["/bin/sh", "-c", '"$0" -c "$1" </dev/null & p=$!; trap "kill $p" TERM; read _; kill $p; wait $p',
                                           engine_path(), self.cfg], stdin=subprocess.PIPE, **opt)
            end = time.monotonic() + 10
            while time.monotonic() < end and self.running():
                try:
                    if self.ask("GET", "/api")[0] == 200:
                        os.remove(self.cfg)                        # it was read: it is not needed any more
                        return
                except OSError:
                    time.sleep(0.05)
            self.stop()
        raise OSError("the camera program did not start")

    def stop(self):
        p, self.p = self.p, None
        if p and p.poll() is None:
            if sys.platform == "win32":
                p.kill()
            else:
                p.stdin.close()
            try:
                p.wait(5)
            except subprocess.TimeoutExpired:
                p.kill()
        if self.job:
            __import__("ctypes").WinDLL("kernel32").CloseHandle(__import__("ctypes").c_void_p(self.job))
            self.job = None
        if self.cfg and os.path.exists(self.cfg):
            os.remove(self.cfg)

    def ask(self, method, path, form=None, timeout=60):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=timeout)
        try:
            head = {"Authorization": self.auth}
            if form is not None:
                head["Content-Type"] = "application/x-www-form-urlencoded"
            try:
                c.request(method, path, urllib.parse.urlencode(form) if form is not None else None, head)
                r = c.getresponse()
                return r.status, r.read()
            except http.client.HTTPException as e:
                raise OSError("no answer") from e
        finally:
            c.close()

    def take_sign_in(self):
        """after a sign-in go2rtc writes the new key in its settings file: take it out of there at once"""
        try:
            with open(self.cfg, encoding="utf-8") as f:
                text = f.read()
        finally:
            if os.path.exists(self.cfg):
                os.remove(self.cfg)
        m = re.search(r"^\s+[\"']?(\d+)[\"']?:\s*[\"']?(V\d:[^\s\"']+)", text, re.M)
        if not m:
            raise OSError("no sign-in key")
        return m.group(1), m.group(2)

    def cameras_of(self, account, region):
        """-> cameras of this account in this region. OSError("internet" / "signin") when Xiaomi did not answer"""
        code, body = self.ask("GET", "/api/xiaomi?" + urllib.parse.urlencode({"id": account, "region": region}), timeout=30)
        if code == 404:
            return []
        if code != 200:
            text = body.decode("utf-8", "replace").lower()
            raise OSError("internet" if re.search(r"dial|lookup|timeout|connection|no such host|eof|tls", text) else "signin")
        out = []
        for s in json.loads(body).get("sources") or []:
            u = urllib.parse.urlsplit(s["url"])
            g = dict(urllib.parse.parse_qsl(u.query))
            if re.fullmatch(r"\d+(\.\d+){3}", u.hostname or "") and g.get("did"):          # no address = not on Wi-Fi now
                out.append({"name": s.get("name") or "Camera", "brand": "Xiaomi", "account": account, "region": region,
                            "ip": u.hostname, "did": g["did"], "model": g.get("model", "")})
        return out


# ---- what the page can ask for ----
class Viewer:
    def __init__(self):
        self.engine, self.lock = Engine(), threading.RLock()
        self.data, self.fresh, self.found = load(), {}, {}         # fresh: sign-ins with no camera added yet; found: cameras to pick
        self.loading, self.windows, self.last_seen, self.quit = None, 0, time.monotonic() + 90, threading.Event()

    def restart(self):
        self.engine.start(self.data["cameras"], {**self.data["accounts"], **self.fresh})

    def state(self):
        try:
            size = ENGINES[this_computer()][1]
        except KeyError:
            return {"engine": "unsupported", "cameras": []}
        e = self.loading if self.loading is not None else "ready" if self.engine.running() else "stopped" if engine_ok() else "missing"
        return {"engine": e, "mb": round(size / 1e6, 1), "signedIn": bool(self.data["accounts"]),
                "cameras": [{"id": c["id"], "name": c["name"], "brand": c["brand"]} for c in self.data["cameras"]]}

    def do_download(self, _):
        with self.lock:
            if self.loading is not None:
                return {}
            self.loading = 0

        def run():
            err = None
            try:
                download(lambda n: setattr(self, "loading", n))
            except ValueError:
                err = "changed"
            except Exception:
                err = "internet"
            self.loading = "failed:" + err if err else None
            if not err:
                self.do_start({})
        threading.Thread(target=run, daemon=True).start()
        return {}

    def do_again(self, _):
        """after a failed download: back to the question"""
        if isinstance(self.loading, str):
            self.loading = None
        return {}

    def do_start(self, _):
        with self.lock:
            if not self.engine.running():
                self.restart()
        return {}

    def _choose(self, accounts):
        """look in every region: the person need not know where the camera is registered"""
        have = {c["did"] for c in self.data["cameras"]}
        self.found, wrong, answered = {}, "", False
        for a in accounts:
            for region in REGIONS:
                try:
                    cams = self.engine.cameras_of(a, region)
                    answered = True
                except OSError as e:
                    wrong = str(e) if str(e) in ("internet", "signin") else "internet"
                    continue
                for c in cams:
                    if c["did"] not in have and c["did"] not in {x["did"] for x in self.found.values()}:
                        self.found[secrets.token_hex(6)] = c
        if not answered:
            return {"error": wrong or "internet"}
        return {"step": "choose", "cameras": [{"key": k, "name": c["name"]} for k, c in self.found.items()], "had": bool(have)}

    def do_login(self, q):
        with self.lock:
            form = {k: str(q[k]) for k in ("username", "password", "captcha", "verify") if q.get(k)}
            if not form:
                return {"error": "empty"}
            code, body = self.engine.ask("POST", "/api/xiaomi", form)
            if code == 401:                                        # Xiaomi wants to know that it is really the owner
                d = json.loads(body)
                if d.get("captcha"):
                    return {"step": "captcha", "image": d["captcha"]}
                return {"step": "verify", "to": d.get("verify_phone") or d.get("verify_email") or ""}
            if code != 200:
                text = body.decode("utf-8", "replace").lower()
                return {"error": "internet" if re.search(r"dial tcp|lookup|timeout|no such host", text) else "wrong"}
            uid, key = self.engine.take_sign_in()
            if uid in self.data["accounts"]:                       # signed in again: the cameras are there already
                self.data["accounts"][uid] = key
                save(self.data)
                self.restart()
            else:
                self.fresh[uid] = key
            return self._choose([uid])

    def do_list(self, _):
        with self.lock:
            return self._choose(list(self.data["accounts"]))

    def do_add(self, q):
        with self.lock:
            for k in q.get("keys") or []:
                c = self.found.pop(k, None)
                if c:
                    self.data["cameras"].append({"id": "cam_" + secrets.token_hex(6), **c})
                    if c["account"] in self.fresh:
                        self.data["accounts"][c["account"]] = self.fresh[c["account"]]
            self.fresh, self.found = {}, {}
            save(self.data)
            self.restart()
        return {}

    def do_cancel(self, _):
        """the person closed "Add a camera": a sign-in without a camera is forgotten"""
        with self.lock:
            self.found = {}
            if self.fresh:
                self.fresh = {}
                self.restart()
        return {}

    def do_remove(self, q):
        with self.lock:
            self.data["cameras"] = [c for c in self.data["cameras"] if c["id"] != q.get("id")]
            save(self.data)
            self.restart()
        return {}

    def do_check(self, q):
        """a camera does not answer: the router may have given it a new address; if not, say what is wrong"""
        with self.lock:
            c = next((c for c in self.data["cameras"] if c["id"] == q.get("id")), None)
            if not c:
                return {"why": "camera"}
            if not self.engine.running():
                self.restart()
            try:
                now = next((x for x in self.engine.cameras_of(c["account"], c["region"]) if x["did"] == c["did"]), None)
            except OSError as e:
                return {"why": "signin" if str(e) == "signin" else "internet"}
            if now and now["ip"] != c["ip"]:
                c["ip"] = now["ip"]
                save(self.data)
                self.restart()
                return {"why": "moved"}
        return {"why": "camera"}

    # -- the window is open as long as its /alive request is --
    def alive(self, out):
        with self.lock:
            self.windows += 1
        try:
            while not self.quit.is_set():
                out.write(b": \n\n")
                out.flush()
                self.quit.wait(1.5)
        except OSError:
            pass
        finally:
            with self.lock:
                self.windows -= 1
                self.last_seen = time.monotonic()

    def wait(self, grace=5):
        """until the last window has been closed for a few seconds (a reload is not a close)"""
        while not self.quit.wait(0.5):
            if not self.windows and time.monotonic() - self.last_seen > grace:
                self.quit.set()


SAY = {"download", "again", "start", "login", "list", "add", "cancel", "remove", "check"}


class Pages:
    """the page server. Nothing is answered without our own name (Host) and the cookie of a window Oh!Key opened"""

    def __init__(self, viewer):
        self.v, self.session, self.master = viewer, secrets.token_urlsafe(32), secrets.token_urlsafe(32)
        self.once = set()
        me = self

        class H(http.server.BaseHTTPRequestHandler):
            timeout = 60

            def log_message(self, *a):
                pass

            def do_GET(self):
                me.get(self)

            def do_POST(self):
                me.post(self)
        self.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.host = "127.0.0.1:%d" % self.port
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def new_link(self):
        k = secrets.token_urlsafe(32)
        self.once = {k}
        return "http://%s/open?k=%s" % (self.host, k)

    def _send(self, h, code, body=b"", ctype="text/plain; charset=utf-8", more=()):
        h.send_response(code)
        for k, v in (("Content-Type", ctype), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("X-Frame-Options", "DENY"),
                     ("X-Content-Type-Options", "nosniff"), ("Referrer-Policy", "no-referrer"), *more):
            h.send_header(k, v)
        h.end_headers()
        h.wfile.write(body)

    def _ours(self, h):
        if h.headers.get("Host", "") != self.host:
            return False
        try:
            c = http.cookies.SimpleCookie(h.headers.get("Cookie", "")).get("ohkeycam")
        except http.cookies.CookieError:
            return False
        return bool(c) and hmac.compare_digest(c.value.encode(), self.session.encode())

    def get(self, h):
        path, _, query = h.path.partition("?")
        if path == "/open" and h.headers.get("Host", "") == self.host:
            k = urllib.parse.parse_qs(query).get("k", [""])[0]
            if k in self.once:
                self.once.discard(k)
                return self._send(h, 303, more=(("Location", "/"), ("Set-Cookie", "ohkeycam=%s; HttpOnly; SameSite=Strict; Path=/" % self.session)))
        if not self._ours(h):
            return self._send(h, 403, tr("Open Camera Viewer from Oh!Key.").encode())
        if path == "/":
            return self._page(h)
        if path == "/state":
            return self._send(h, 200, json.dumps(self.v.state()).encode(), "application/json")
        if path == "/alive":
            h.send_response(200)
            h.send_header("Content-Type", "text/event-stream")
            h.send_header("Cache-Control", "no-store")
            h.end_headers()
            h.close_connection = True
            return self.v.alive(h.wfile)
        if path.startswith("/live/"):
            return self._live(h, path[6:])
        self._send(h, 404)

    def _page(self, h):
        with open(PAGE, encoding="utf-8") as f:
            html = f.read()
        words = {t: tr(t) for t in set(re.findall(r'\bT\("((?:[^"\\]|\\.)*)"', html))}
        nonce = secrets.token_urlsafe(16)
        html = html.replace("/*WORDS*/{}", json.dumps(words, ensure_ascii=False).replace("<", "\\u003c")).replace("NONCE", nonce)
        csp = ("default-src 'none'; script-src 'nonce-%s'; style-src 'nonce-%s'; img-src data:; media-src blob:; "
               "connect-src 'self' ws://%s; form-action 'none'; base-uri 'none'; frame-ancestors 'none'" % (nonce, nonce, self.host))
        self._send(h, 200, html.encode(), "text/html; charset=utf-8", (("Content-Security-Policy", csp),))

    def post(self, h):
        if h.path in ("/window", "/quit") and h.headers.get("Host", "") == self.host and \
                hmac.compare_digest(h.headers.get("X-OhKey-Key", "").encode(), self.master.encode()):      # another OhKey.exe of this person
            if h.path == "/quit":
                self.v.quit.set()
                return self._send(h, 200)
            self.v.last_seen = time.monotonic() + 30
            return self._send(h, 200, self.new_link().encode())
        what = h.path[1:]
        if not self._ours(h) or h.headers.get("X-OhKey") != "1" or h.headers.get("Origin") != "http://" + self.host or what not in SAY:
            return self._send(h, 403)
        n = int(h.headers.get("Content-Length") or 0)
        if not 0 <= n <= 20_000:
            return self._send(h, 413)
        try:
            out = getattr(self.v, "do_" + what)(json.loads(h.rfile.read(n) or b"{}"))
        except Exception as e:                                     # its text can hold an address: only the kind goes in the log
            sys.stderr.write("camera viewer: %s failed (%s)\n" % (what, type(e).__name__))
            out = {"error": "failed"}
        self._send(h, 200, json.dumps(out).encode(), "application/json")

    def _live(self, h, cam):
        """the page's WebSocket goes on to go2rtc, for one of our cameras only and with the password the page never sees"""
        key = h.headers.get("Sec-WebSocket-Key", "")
        if h.headers.get("Origin") != "http://" + self.host or cam not in {c["id"] for c in self.v.data["cameras"]} or \
                not re.fullmatch(r"[A-Za-z0-9+/=]{20,30}", key):
            return self._send(h, 403)
        h.close_connection = True
        try:
            up = socket.create_connection(("127.0.0.1", self.v.engine.port), 5)
        except OSError:
            return self._send(h, 502)
        up.settimeout(None)
        h.connection.settimeout(None)
        up.sendall(("GET /api/ws?src=%s HTTP/1.1\r\nHost: 127.0.0.1:%d\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Version: 13\r\n"
                    "Sec-WebSocket-Key: %s\r\nAuthorization: %s\r\n\r\n" % (cam, self.v.engine.port, key, self.v.engine.auth)).encode())

        def pump(a, b):
            try:
                while True:
                    part = a.recv(65536)
                    if not part:
                        break
                    b.sendall(part)
            except OSError:
                pass
            for s in (a, b):
                try:
                    s.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        t = threading.Thread(target=pump, args=(h.connection, up), daemon=True)
        t.start()
        pump(up, h.connection)
        t.join(5)
        up.close()


# ---- the window ----
def open_window(url):
    """a window of its own in Chrome or Edge (they can show H.265, what most new cameras send); without them the usual browser"""
    if sys.platform == "win32":
        places = [os.environ.get(v, "") for v in ("ProgramFiles", "ProgramW6432", "ProgramFiles(x86)", "LOCALAPPDATA")]
        for rel in (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe"):
            for p in places:
                exe = os.path.join(p, rel)
                if p and os.path.exists(exe):
                    subprocess.Popen([exe, "--app=" + url, "--window-size=1200,760"], creationflags=0x00000008)
                    return
    elif os.path.exists("/Applications/Google Chrome.app"):
        subprocess.Popen(["/usr/bin/open", "-na", "Google Chrome", "--args", "--app=" + url, "--window-size=1200,760"])
        return
    webbrowser.open(url)


def _running_file():
    return os.path.join(DATA, "running.json")


def _tell(path):
    """ask the Camera Viewer that is open already ("/window" = one more link, "/quit"); None = there is none"""
    try:
        with open(_running_file(), encoding="utf-8") as f:
            r = json.load(f)
        c = http.client.HTTPConnection("127.0.0.1", int(r["port"]), timeout=5)
        c.request("POST", path, headers={"X-OhKey-Key": r["key"]})
        a = c.getresponse()
        return a.read().decode() if a.status == 200 else None
    except (OSError, ValueError, KeyError, http.client.HTTPException):
        return None


def run(first):
    """OhKey --camera. first = no other Camera Viewer is open"""
    if not first:
        for _ in range(20):                                        # a double-click: the other one is still starting
            link = _tell("/window")
            if link:
                return open_window(link)
            time.sleep(0.5)
        return
    private_folder(DATA)
    v = Viewer()
    pages = Pages(v)
    try:
        with open(os.open(_running_file(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            json.dump({"port": pages.port, "key": pages.master}, f)
        open_window(pages.new_link())
        v.wait()
    finally:
        v.engine.stop()
        if os.path.exists(_running_file()):
            os.remove(_running_file())


def launch():
    """from the tray, the panel or Settings"""
    __import__("ohkey_mac" if sys.platform == "darwin" else "ohkey_win").spawn(LAUNCH + ["--camera"], BASE)


def has_data():
    try:
        return bool(STORE.load())
    except Exception:
        return True                                                # something is there that did not open: still ask


def forget(cameras=True):
    """remove go2rtc from this computer, and the cameras with their sign-in when the person says so"""
    _tell("/quit")
    for _ in range(20):
        if not os.path.exists(_running_file()):
            break
        time.sleep(0.25)
    if cameras:
        STORE.clear()
    for d in ("go2rtc-" + ENGINE_VERSION, "run"):
        shutil.rmtree(os.path.join(DATA, d), ignore_errors=True)
    try:
        os.rmdir(DATA)                                             # only when it is empty
    except OSError:
        pass
