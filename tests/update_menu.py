"""Right-click > Update (src/ohkey_update.py menu_update): one press looks and installs a newer version, follows Settings > Updates,
and never installs an older one or anything when there is no answer. Uses the real functions with a pretend GitHub. Prints RESULT: PASS or fails."""
import io
import json
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src")]
import sim                                                       # noqa: F401  Windows parts stubbed
import ohkey_update as up

ini, asked, installed, said = {}, [], [], []
up.ini_get = lambda k, d="": ini.get(k, d)
up.ini_set = lambda k, v: ini.__setitem__(k, v)
up.do_update = lambda icon, _: installed.append(1)
up.VERSION = "4.0"
up.S.update_repo, up.S.update_check = "o/r", True


class Icon:
    menus = 0

    def update_menu(self):
        Icon.menus += 1


def rel(v, pre):
    names = [f"OhKey-Setup-v{v}.exe", f"OhKey-Changer_v{v}.zip", f"OhKey-Changer_v{v}-exe-x64.zip"]
    return {"tag_name": "v" + v, "prerelease": pre, "draft": False, "assets": [
        {"name": n, "digest": "sha256:0", "browser_download_url": f"https://github.com/o/r/releases/download/v{v}/{n}"} for n in names]}


def web(latest, all_):
    def get(url, timeout=0):
        asked.append(url)
        if latest is None:
            raise OSError("no internet")
        return io.BytesIO(json.dumps(all_ if "per_page" in url else latest).encode())
    return get


up.zip_kind_ok = lambda n: __import__("re").match(r"OhKey-Setup-v([0-9.]+)\.exe$", n)
for name, latest, all_, test, known, want, url, menus in [
        ("newest", rel("4.0", False), [], "0", None, "4.0", "/latest", 0),
        ("found", rel("4.1", False), [], "0", None, "4.1", "/latest", 1),
        ("a test version, not ticked", rel("4.0", False), [rel("4.2", True)], "0", None, "4.0", "/latest", 0),
        ("a test version, ticked", rel("4.0", False), [rel("4.2", True), rel("4.0", False)], "1", None, "4.2", "per_page", 1),
        ("no internet", None, None, "0", None, None, "/latest", 0)]:
    ini.clear(); ini["UpdateTest"] = test
    asked.clear(); said.clear(); installed.clear(); Icon.menus = 0
    up.S.update = known
    up.http_get = web(latest, all_)
    up.menu_update(Icon(), said.append)
    end = time.time() + 5
    while up.CHECKED["busy"] and time.time() < end:
        time.sleep(0.01)
    print(name, "->", said)
    newer = menus > 0                                            # found: installed with the same press, nothing more to click
    assert len(installed) == newer and len(said) == (not newer), (name, said, installed)
    assert url in asked[0], (name, asked)
    if newer:
        assert up.vstr(up.S.update[0]) == want, (name, up.S.update)
        continue
    assert (want in said[0]) if want else up.CHECKED["error"] and "v4" not in said[0], (name, said)
up.S.update = ((4, 1), "x")                                       # known: the line reads "Update to v4.1" and installs
up.menu_update(Icon(), said.append)
assert installed == [1]
up.S.update, up.VERSION = None, "4.2"                               # a test version, test versions unticked: an older one is only offered
ini["UpdateTest"] = "0"; installed.clear(); said.clear(); up.http_get = web(rel("4.1", False), [])
up.menu_update(Icon(), said.append)
end = time.time() + 5
while up.CHECKED["busy"] and time.time() < end:
    time.sleep(0.01)
assert not installed and up.S.update[0] == (4, 1), (installed, up.S.update)
print("RESULT: PASS")
