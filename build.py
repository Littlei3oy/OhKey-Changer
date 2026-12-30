"""Build Oh!Key for release. Used by build_exe.bat (Windows), build_mac.sh (macOS) and GitHub Actions.
  python build.py              Windows: dist/<arch>/OhKey.exe, the portable zip for that arch, the source zip,
                               and OhKey-Setup-vX.Y.exe (Inno Setup 6) with every arch built so far in dist/
                               macOS:   dist/OhKey-vX.Y-mac.dmg (Oh!Key.app inside)
  python build.py --setup-only Windows: only OhKey-Setup + source zip + portable zips, from dist/x64 and/or dist/x86
                               (CI: runs after OhKey.exe is signed, so the zips and the Setup hold the signed exe)
One OhKey-Setup for all Windows PCs: it installs the 64-bit OhKey.exe on 64-bit Windows, the 32-bit one on 32-bit.
Needs: pip install pyinstaller pystray pillow hidapi pyyaml   (+ Inno Setup 6 for the installer)"""
import os
import re
import shutil
import struct
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
V = re.search(r'VERSION = "([\d.]+)"', open("src/ohkey_core.py", encoding="utf-8").read()).group(1)
MAC = sys.platform == "darwin"
ARCH = "mac" if MAC else ("x64" if struct.calcsize("P") == 8 else "x86")   # bitness of the Python that builds
SOURCE = ["OhKey.pyw", "src/ohkey_core.py", "src/ohkey_engine.py", "src/ohkey_pairs.py", "src/ohkey_keys.py", "src/ohkey_win.py", "src/ohkey_mac.py", "src/ohkey_settings.py", "src/ohkey_icon.py", "src/ohkey_lang.py", "src/ohkey_tray.py", "src/ohkey_update.py", "src/ohkey_tools.py", "src/ohkey_macropad.py", "src/ohkey_battery.py", "src/battery_windows.py", "src/battery_logitech.py", "src/battery_galaxy.py", "src/battery_razer.py", "src/ohkey_awake.py", "src/ohkey_network.py", "src/ohkey_camera.py", "src/ohkey_panel.py",
          "README.txt", "build.py", "installer/build_exe.bat", "installer/build_mac.sh", "installer/make_build_files.py",
          "installer/version_info.txt",
          "installer/OhKey.iss", "PRINCIPLES.md", "tests/sim.py", "tests/eval.py"]
DATA_DIRS = ["dict", "lang", "tools"]
# defaults/ in the repo; next to OhKey.exe (and in the source zip) they stay in the app folder, as in every older version
DEFAULTS = ["OhKey.ini.default", "english_words.txt.default", "instant_words.txt.default", "ignore_words.txt.default"]


def default_file(f):
    return f"defaults/{f}" if os.path.exists(f"defaults/{f}") else f      # building from the source zip: app folder


def step(t):
    print("\n== " + t, flush=True)


def pyinstaller():
    step(f"Oh!Key v{V} for {ARCH}")
    subprocess.check_call([sys.executable, "installer/make_build_files.py"])
    sep = ":" if MAC else ";"
    mods = ["ohkey_core", "ohkey_engine", "ohkey_pairs", "ohkey_keys", "ohkey_settings", "ohkey_icon", "ohkey_lang", "ohkey_tray", "ohkey_update", "ohkey_tools", "ohkey_macropad", "ohkey_battery", "battery_windows", "battery_logitech", "battery_galaxy", "battery_razer", "ohkey_awake", "ohkey_network", "ohkey_camera", "ohkey_panel"]
    if MAC:
        args = ["--noconfirm", "--windowed", "--name", "Oh!Key", "--icon", "OhKey.icns",
                "--osx-bundle-identifier", "com.ohkey.changer", "--exclude-module", "ohkey_win"]
        mods.append("ohkey_mac")
    else:
        args = ["--noconfirm", "--onefile", "--noconsole", "--name", "OhKey", "--icon", "OhKey.ico",
                "--version-file", "version_build.txt",
                "--exclude-module", "ohkey_mac", "--exclude-module", "Quartz", "--exclude-module", "AppKit"]
        mods += ["ohkey_win", "hid", "yaml"]
    args += ["--paths", "src"]                        # the program's modules live in src/
    for m in mods:
        args += ["--hidden-import", m]
    for d in DATA_DIRS:
        args += ["--add-data", f"{d}{sep}{d}"]
    for f in [default_file(f) for f in DEFAULTS] + ["README.txt"]:
        args += ["--add-data", f"{f}{sep}."]
    subprocess.check_call([sys.executable, "-m", "PyInstaller"] + args + ["OhKey.pyw"])


def portable_zip(arch):
    step(f"portable zip ({arch})")
    with zipfile.ZipFile(f"dist/OhKey-Changer_v{V}-exe-{arch}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.write(f"dist/{arch}/OhKey.exe", "OhKey/OhKey.exe")
        z.write("README.txt", "OhKey/README.txt")


def windows_files():
    os.makedirs(f"dist/{ARCH}", exist_ok=True)
    shutil.move("dist/OhKey.exe", f"dist/{ARCH}/OhKey.exe")
    portable_zip(ARCH)


def source_zip():
    step("source zip (Python version)")
    os.makedirs("dist", exist_ok=True)
    with zipfile.ZipFile(f"dist/OhKey-Changer_v{V}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for f in SOURCE:
            if os.path.exists(f):
                z.write(f, "OhKey/" + f)
        for f in DEFAULTS:
            z.write(default_file(f), "OhKey/" + f)
        for d in DATA_DIRS:
            for root, _, files in os.walk(d):
                for f in files:
                    p = os.path.join(root, f)
                    z.write(p, "OhKey/" + p.replace(os.sep, "/"))


def setup():
    step("installer")
    have = [a for a in ("x64", "x86") if os.path.exists(f"dist/{a}/OhKey.exe")]
    iscc = shutil.which("iscc") or next((p for p in (r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe",
                                                     r"C:\Program Files\Inno Setup 6\ISCC.exe") if os.path.exists(p)), None)
    if not have:
        print("no OhKey.exe in dist/x64 or dist/x86 - skipped OhKey-Setup")
    elif not iscc:
        print("Inno Setup not found - skipped OhKey-Setup (get it free: https://jrsoftware.org/isdl.php)")
    else:
        if not os.path.exists("OhKey.ico"):
            subprocess.check_call([sys.executable, "installer/make_build_files.py"])
        subprocess.check_call([iscc, f"/DAppVersion={V}"] + [f"/DHave{a.upper()}" for a in have] + [r"installer\OhKey.iss"])
        print("OhKey-Setup has: " + ", ".join(have))


def mac_dmg():
    step("dmg")
    stage = "dist/dmg"
    shutil.rmtree(stage, ignore_errors=True)
    os.makedirs(stage)
    shutil.copytree("dist/Oh!Key.app", f"{stage}/Oh!Key.app", symlinks=True)
    os.symlink("/Applications", f"{stage}/Applications")          # drag Oh!Key onto Applications
    out = f"dist/OhKey-v{V}-mac.dmg"
    subprocess.check_call(["hdiutil", "create", "-volname", "Oh!Key", "-srcfolder", stage, "-ov", "-format", "UDZO", out])


def main():
    if MAC:
        pyinstaller()
        mac_dmg()
    else:
        if "--setup-only" not in sys.argv:
            pyinstaller()
            windows_files()
        else:
            for arch in ("x64", "x86"):
                if os.path.exists(f"dist/{arch}/OhKey.exe"):
                    portable_zip(arch)
        source_zip()
        setup()
    if "--copy-to-parent" in sys.argv:            # local build inside the update folder: put the updates there
        for f in os.listdir("dist"):
            if f.startswith(("OhKey-Setup-v", "OhKey-Changer_v")) and V in f:
                shutil.copyfile(os.path.join("dist", f), os.path.join("..", f))
                print("copied to the update folder: " + f)
    step("done: " + os.path.abspath("dist"))


if __name__ == "__main__":
    main()
