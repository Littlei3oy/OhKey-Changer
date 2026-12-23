"""Oh!Key update: check GitHub Releases (or a folder), download, run the Setup or copy a zip, go back, restart.
Uses ohkey_core, ohkey_lang, the platform layer and ohkey_tray (for messages).
PRINCIPLES.md 8: release file names, repo and install folder must never change."""
import os
import re
import shutil
import hashlib
import subprocess
import tempfile
import threading
import time
import traceback
import json
import zipfile
import urllib.request
import webbrowser
from datetime import datetime

from ohkey_lang import tr
from ohkey_core import *      # noqa: F401,F403
from ohkey_core import _sys   # noqa: F401
if _sys.platform == "darwin":
    import ohkey_mac as plat
else:
    import ohkey_win as plat
globals().update({k: getattr(plat, k) for k in plat.EXPORTS})
from ohkey_tray import tray_msg


UPDATE = {"busy": False}
PREV_DIR = os.path.join(BASE, "previous")      # copy of the version before the last update (for "Go back")


def vtuple(v):
    return tuple(int(x) for x in re.findall(r"\d+", v))


def vstr(t):
    if len(t) == 2 and t >= (4, 20):                 # two digits after the dot since v4.21: 5.01, not 5.1
        return f"{t[0]}.{t[1]:02d}"
    return ".".join(map(str, t))


def pick_update_folder():
    """ask with the folder dialog; saved to OhKey.ini as UpdateFolder"""
    d = choose_folder("Folder where new OhKey-Changer_vX.Y.zip files are kept", S.update_dir or os.path.dirname(BASE))
    if not d:
        return False
    S.update_dir = os.path.normpath(d)
    ini_set("UpdateFolder", S.update_dir)
    S.update_src = "folder"
    ini_set("UpdateSource", "folder")
    return True


def change_update_folder(icon, _):
    def job():                                   # off the tray thread, so the menu never freezes
        if pick_update_folder():
            up = find_update()
            icon.update_menu()
            tray_msg(tr("Updates now come from folder:\n{path}", path=S.update_dir) + "\n"
                     + (tr("Found v{v} - Update > Update to v{v}", v=vstr(up[0])) if up else tr("No newer zip than v{v} there", v=VERSION)))
    threading.Thread(target=job, daemon=True).start()


def use_github(icon, _):
    if not S.update_repo:
        tray_msg(tr("Set UpdateRepo=owner/repo in OhKey.ini first"))
        return
    S.update_src = "github"
    ini_set("UpdateSource", "github")
    threading.Thread(target=lambda: (find_update(), icon.update_menu()), daemon=True).start()


def http_get(url, timeout=15):
    req = urllib.request.Request(url, headers={"User-Agent": f"OhKey/{VERSION}", "Accept": "application/vnd.github+json"})
    return urllib.request.urlopen(req, timeout=timeout)


def zip_kind_ok(name):
    """an update file of the right kind (regex match, group 1 = version), else None:
    OhKey.exe takes OhKey-Setup-vX.Y.exe (the installer - the standard way) or OhKey-Changer_vX.Y-exe.zip;
    the Python version takes OhKey-Changer_vX.Y.zip (has OhKey.pyw)."""
    name = name or ""
    if FROZEN and IS_WIN:      # one OhKey-Setup for all PCs; a portable zip only for this PC's bitness
        arch = "x64" if __import__("struct").calcsize("P") == 8 else "x86"
        return re.fullmatch(r"OhKey-Setup-v(\d+(?:\.\d+)*)\.exe", name, re.I) or \
            re.fullmatch(r"OhKey(?:-Changer)?_v(\d+(?:\.\d+)*)-exe(?:-%s)?\.zip" % arch, name, re.I)
    if FROZEN:                 # Oh!Key.app: update by downloading the new .dmg (no self-update yet)
        return None
    return re.fullmatch(r"OhKey(?:-Changer)?_v(\d+(?:\.\d+)*)\.zip", name, re.I)


DIGESTS = {}                                            # download address -> the SHA-256 GitHub gives for that file


def _asset_url(a):
    """the download address, only when it is a file of this project's own releases on GitHub"""
    url = a["browser_download_url"]
    if not url.lower().startswith(f"https://github.com/{S.update_repo}/releases/download/".lower()):
        raise ValueError("update file is not from this project")
    DIGESTS[url] = (a.get("digest") or "").lower()
    return url


def check_file(path, url):
    """the downloaded file must be exactly the one GitHub has; anything else is deleted and never run"""
    want = DIGESTS.get(url, "")
    if not want.startswith("sha256:"):
        _sys.stderr.write("update: GitHub gave no checksum for this file\n")
        return
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    if h.hexdigest() != want[7:]:
        os.remove(path)
        raise ValueError("the downloaded file is damaged or was changed")


def find_update():
    """newest version newer than this one -> (version tuple, zip path or URL); None if up to date"""
    best = None
    CHECKED["error"] = False
    try:
        if S.update_src == "github" and S.update_repo:
            # "Also get test versions" (Settings > Updates): pre-releases count too, so the owner can try a
            # version through this same Update button before it is set as the latest release for everyone.
            test = ini_get("UpdateTest", "0") == "1"
            TEST_VERSION["v"] = None
            url = f"https://api.github.com/repos/{S.update_repo}/releases" + ("?per_page=10" if test else "/latest")
            with http_get(url) as r:
                rels = json.load(r)
            for rel in (rels if test else [rels]):
                if rel.get("draft"):
                    continue
                ver = vtuple(rel.get("tag_name", "0"))
                assets = [a for a in rel.get("assets", []) if zip_kind_ok(a.get("name", ""))]
                asset = next((a for a in assets if a["name"].lower().endswith(".exe")), None) or (assets[0] if assets else None)
                if asset and ver > vtuple(VERSION) and (not best or ver > best[0]):
                    best = (ver, _asset_url(asset))
                    TEST_VERSION["v"] = ver if rel.get("prerelease") else None
                elif asset and not test and ver < vtuple(VERSION):
                    # running a test version, and test versions are turned off again: offer the latest
                    # finished version, so trying a test version can always be undone with the same button
                    best = (ver, _asset_url(asset))
        elif S.update_dir:
            for f in os.listdir(S.update_dir):
                m = zip_kind_ok(f)
                if m and vtuple(m.group(1)) > vtuple(VERSION) and (not best or vtuple(m.group(1)) > best[0]
                                                                    or (vtuple(m.group(1)) == best[0] and f.lower().endswith(".exe"))):
                    best = (vtuple(m.group(1)), os.path.join(S.update_dir, f))
    except Exception as e:
        CHECKED["error"] = True
        _sys.stderr.write(f"{datetime.now():%H:%M:%S} update check failed: {type(e).__name__}: {e}\n")
        return S.update            # keep last known result when offline
    S.update = best
    return best


CHECKED = {"at": 0.0, "busy": False, "error": False}      # error: the last check could not reach the source


def check_soon(every=600):
    """the panel was opened: ask again in the background, at most every 10 minutes. The menu is rebuilt only when
    the answer changed (PRINCIPLES.md section 9)"""
    if CHECKED["busy"] or UPDATE["busy"] or time.time() - CHECKED["at"] < every:
        return

    def job():
        try:
            was = S.update
            CHECKED["at"] = time.time()
            find_update()
            if S.update != was and S.icon and not UPDATE.get("stopping"):
                S.icon.update_menu()
        except Exception as e:
            _sys.stderr.write(f"update check: {e!r}\n")
        finally:
            CHECKED["busy"] = False
    CHECKED["busy"] = True
    threading.Thread(target=job, daemon=True).start()


def update_news():
    """for the panel: (text, button text) when a newer version is ready, (text, None) while updating, else None.
    Going back to an older version is not news: that stays in Settings > Updates"""
    if UPDATE["busy"]:
        return tr("Updating... Oh!Key closes and starts again by itself in about half a minute."), None
    if not S.update or S.update[0] <= vtuple(VERSION):
        return None
    v = vstr(S.update[0])
    return (tr("v{v} is ready (test version)", v=v) if is_test(S.update[0]) else tr("v{v} is ready", v=v)), tr("Update")


TEST_VERSION = {"v": None}     # the version offered is a pre-release (test version)


def is_test(v):
    return v is not None and TEST_VERSION["v"] == v


def update_label(_):
    if UPDATE["busy"]:
        return tr("Updating...")
    if not S.update:
        return tr("Check for updates")
    if S.update[0] < vtuple(VERSION):
        return tr("Go back to v{v}, the finished version (restarts by itself)", v=vstr(S.update[0]))
    if is_test(S.update[0]):
        return tr("Update to v{v} - test version (restarts by itself)", v=vstr(S.update[0]))
    return tr("Update to v{v} (restarts by itself)", v=vstr(S.update[0]))


def source_label(_):
    if S.update_src == "github" and S.update_repo:
        return tr("Source: GitHub {repo}", repo=S.update_repo)
    return tr("Source: folder {path}", path=S.update_dir or tr("(not set)"))


def _write(dest, data_src):
    """write a file; if it is in use (the running OhKey.exe) rename it to .old first - Windows allows that"""
    try:
        with open(dest, "wb") as out:
            shutil.copyfileobj(data_src, out)
    except PermissionError:
        old = dest + ".old"
        if os.path.exists(old):
            os.remove(old)
        os.replace(dest, old)
        with open(dest, "wb") as out:
            shutil.copyfileobj(data_src, out)


def apply_zip(path):
    """copy the program files from the zip into our folder; keep a copy of what was there in previous/"""
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if not n.endswith("/")]
        if not any(n.lower().endswith("ohkey.exe" if FROZEN and IS_WIN else ("ohkey.pyw", "ohkey.exe")) for n in names):
            raise ValueError("zip has no OhKey.exe" if FROZEN else "zip has no OhKey.pyw / OhKey.exe")
        shutil.rmtree(PREV_DIR, ignore_errors=True)
        for name in names:
            rel = name.split("/", 1)[1] if "/" in name else name      # strip the "OhKey/" folder
            dest = os.path.normpath(os.path.join(BASE, rel))
            if not os.path.normcase(dest).startswith(os.path.normcase(BASE) + os.sep):
                continue                                              # never write outside our folder
            if os.path.exists(dest):                                  # backup for "Go back"
                bk = os.path.join(PREV_DIR, rel)
                os.makedirs(os.path.dirname(bk), exist_ok=True)
                shutil.copy2(dest, bk)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with z.open(name) as src:
                _write(dest, src)


def _update_job(icon):
    UPDATE["busy"] = True
    icon.update_menu()
    try:
        if S.update_src != "github" and not S.update_dir:
            tray_msg(tr("Choose the folder that has the OhKey-Changer_vX.Y.zip files"))
            if not pick_update_folder():
                return
        up = find_update()
        if not up:
            tray_msg(tr("Up to date (v{v}).", v=VERSION) + f"\n{source_label(None)}")
            return
        src = up[1]
        if IS_MAC and FROZEN:                     # an .app cannot replace itself here: open the download page
            webbrowser.open(f"https://github.com/{S.update_repo}/releases/latest")
            tray_msg(tr("v{v} is out - download OhKey-mac.zip and replace Oh!Key in Applications", v=vstr(up[0])))
            return
        setup = src.lower().split("?")[0].endswith(".exe")
        if src.startswith("http"):
            tray_msg(tr("Downloading v{v}...", v=vstr(up[0])))
            tmp = os.path.join(tempfile.mkdtemp(prefix="OhKey-update-"), (f"OhKey-Setup-v{vstr(up[0])}.exe" if setup else f"OhKey-Changer_v{vstr(up[0])}.zip"))
            with http_get(src, timeout=120) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f)
            check_file(tmp, src)
            src = tmp
        if setup:                                # the standard way: the installer updates us and starts us again
            _sys.stderr.write(f"updating to v{vstr(up[0])} with {src}\n")
            subprocess.Popen(f'"{system_file("cmd.exe")}" /d /c {system_file("ping.exe")} 127.0.0.1 -n 3 >nul & "{src}" /SILENT '
                             "/SUPPRESSMSGBOXES /NORESTART", env=clean_env(), cwd=os.path.dirname(src), creationflags=0x08000000 | 0x00000008)
            release_instance()
            stop_listener()
            UPDATE["stopping"] = True                # no menu rebuild after this (PRINCIPLES.md section 9)
            icon.stop()
            return
        apply_zip(src)
        _sys.stderr.write(f"updated to v{vstr(up[0])} from {up[1]} -> restarting\n")
        restart(icon)
    except Exception as e:
        traceback.print_exc()
        tray_msg(tr("Update failed: {err}\nSee logs\\error.txt", err=type(e).__name__))
    finally:
        UPDATE["busy"] = False
        if not UPDATE.get("stopping"):               # the icon is gone: rebuilding its menu crashed v3.64
            try:
                icon.update_menu()
            except Exception:
                pass


def menu_update(icon, notice):
    """right-click > "Check for updates": looks where Settings > Updates says (finished versions, test versions too,
    or a folder) and tells the result. It never installs by itself: when a new version is known the same line reads
    "Update to vX", and that one installs"""
    if UPDATE["busy"] or CHECKED["busy"]:
        return
    if S.update or (S.update_src != "github" and not S.update_dir):      # known already / the folder must be chosen first
        do_update(icon, None)
        return

    def job():
        try:
            CHECKED["at"] = time.time()
            up = find_update()
            if CHECKED["error"]:
                notice(tr("Could not check right now (no internet?). Try again later."))
            elif up and up[0] > vtuple(VERSION):
                ini_set("UpdateAsked", vstr(up[0]))              # told now: not a second time by the 6-hour check
                icon.update_menu()                               # the line changed to "Update to vX"
                notice(tr("New version v{v} available\nClick the Oh!Key icon, then Update", v=vstr(up[0])))
            else:
                if up:
                    icon.update_menu()                           # "Go back to vX"
                where = source_label(None) if S.update_src != "github" else \
                    tr("Test versions included") if ini_get("UpdateTest", "0") == "1" else ""
                notice(tr("Up to date (v{v}).", v=VERSION) + ("\n" + where if where else ""))
        except Exception as e:
            _sys.stderr.write(f"update check: {e!r}\n")
        finally:
            CHECKED["busy"] = False
    CHECKED["busy"] = True
    threading.Thread(target=job, daemon=True).start()


def do_update(icon, _):
    if not UPDATE["busy"]:
        threading.Thread(target=_update_job, args=(icon,), daemon=True).start()


def go_back(icon, _):
    """restore the files saved before the last update, then restart"""
    if not os.path.isdir(PREV_DIR):
        tray_msg(tr("No previous version saved"))
        return
    try:
        for root, _d, files in os.walk(PREV_DIR):
            for f in files:
                srcp = os.path.join(root, f)
                dest = os.path.join(BASE, os.path.relpath(srcp, PREV_DIR))
                with open(srcp, "rb") as src:
                    _write(dest, src)
        shutil.rmtree(PREV_DIR, ignore_errors=True)
    except Exception as e:
        traceback.print_exc()
        tray_msg(tr("Go back failed: {err}", err=type(e).__name__))
        return
    restart(icon)


def whats_new(v):
    """first change lines of version v from README.txt (short, for the notification)"""
    try:
        with open(os.path.join(BASE, "README.txt"), encoding="utf-8") as f:
            lines = f.read().splitlines()
        i = next(n for n, l in enumerate(lines) if l.startswith(f"v{v} ("))
        out = []
        for l in lines[i + 1:]:
            if not l.strip() or re.match(r"v\d", l):
                break
            if l.lstrip().startswith("- "):
                t = l.strip()[2:]
                out.append("- " + (t if len(t) <= 80 else t[:77].rstrip() + "..."))
        return "\n".join(out[:2])
    except Exception:
        return ""


def version_changed_msg():
    """after any update (in-app, or a new zip extracted over the old one) say so once; True if shown"""
    last = ini_get("LastVersion", "")
    if last == VERSION:
        return False
    ini_set("LastVersion", VERSION)
    if not last:                                      # first run, or updated from a version before v3.11
        if "--restarted" in _sys.argv:
            tray_msg(tr("Updated to v{v}", v=VERSION) + "\n" + whats_new(VERSION), 8)
            return True
        return False
    if vtuple(VERSION) > vtuple(last):
        msg = f"Updated: v{last} -> v{VERSION}"
        new = whats_new(VERSION)
        tray_msg(msg + ("\n" + new if new else "") + "\nFull list: README.txt", 8)
    else:
        tray_msg(tr("Went back: v{old} -> v{new}", old=last, new=VERSION), 4)
    return True


def restart(icon):
    release_instance()                             # let the new copy start
    spawn(LAUNCH + ["--restarted"], BASE)
    stop_listener()
    UPDATE["stopping"] = True
    icon.stop()


def update_watch(notice=None):
    """check at start and every 6 hours; once per new version show a small message, the same kind as a fix
    message (no question box: the person updates from the tray menu when they want)"""
    told = None
    for _ in range(60):                                  # the tray icon is needed to run the update
        if S.icon:
            break
        time.sleep(1)
    while True:
        up = find_update()
        if up and up[0] != told:
            told = up[0]
            if S.icon:
                S.icon.update_menu()                     # the menu now shows "Update to vX" (it changed)
            if up[0] > vtuple(VERSION) and ini_get("UpdateAsked", "") != vstr(up[0]) and not UPDATE["busy"]:
                ini_set("UpdateAsked", vstr(up[0]))        # once per version; the tray menu keeps offering it
                text = tr("New version v{v} available\nClick the Oh!Key icon, then Update", v=vstr(up[0]))
                (notice or tray_msg)(text)
        time.sleep(6 * 3600)
