"""Oh!Key tray: icon, tooltip, tray messages and the simple menu actions (toggles, help, about, Settings).
Uses ohkey_core, ohkey_lang and the platform layer. Menu layout itself is built in OhKey.pyw main()."""
import os
import re
import shutil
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


COLORS = {"Auto": (30, 158, 74), "Manual": (224, 138, 0), "Off": (136, 136, 136)}


def make_icon(mode):
    """tray icon: teal/violet = Auto, green/blue = Manual, grey = paused (drawn in ohkey_icon.py)"""
    import ohkey_icon
    return ohkey_icon.draw_icon(64, mode)


def tooltip():
    return f"{APP} - " + (tr("Fixing is off") if S.mode == "Off" else tr(S.mode)) + (f" [LOG {S.log_level}]" if S.log_level else "")


def refresh_tray():
    if S.icon:
        S.icon.icon = make_icon(S.mode)
        S.icon.title = tooltip()
        S.icon.update_menu()


NOTE = {"timer": None}


def tray_msg(text, secs=None, title=None):
    """Windows notification that hides itself after a few seconds (so nothing looks stuck).
    Default time grows with length: about 3 s for one line, up to 6 s."""
    if secs is None:
        secs = min(6.0, 2.5 + 0.03 * len(text))
    if IS_MAC:                                # macOS: Notification Center (hides by itself)
        threading.Thread(target=plat.notify, args=(text,), daemon=True).start()
        return
    why = notify_blocked() if BUBBLE_ON["ok"] else ""
    if why:                                   # Windows would hide it (Do not disturb, full screen...): own box instead
        BUBBLE.put({"title": title or APP, "body": text, "pos": "tray", "ms": int((secs or 4) * 1000)})
        if why == "Do not disturb is on":
            Q.put(("hint", "dnd", tr("Windows Do not disturb is on, so Oh!Key shows its own box.\n"
                                     "Popups: right-click the Oh!Key icon > Options > Popups not showing?")))
        return
    try:
        if not S.icon:
            return
        if NOTE["timer"]:
            NOTE["timer"].cancel()
        S.icon.remove_notification()          # a new message replaces the old one at once
        S.icon.notify(text, title or APP)
        if secs > 0:                              # 0 = leave it to Windows (never removed early)
            t = threading.Timer(secs, lambda: S.icon and S.icon.remove_notification())
            t.daemon = True
            NOTE["timer"] = t
            t.start()
    except Exception:
        traceback.print_exc()                 # tray message failed: keep the reason in logs/error.txt


def hint(key, text, secs=5):
    """a tip shown once ever per key (remembered in OhKey.ini as HintsShown)"""
    shown = {x for x in ini_get("HintsShown", "").split(",") if x}
    if key in shown:
        return
    shown.add(key)
    ini_set("HintsShown", ",".join(sorted(shown)))
    tray_msg(text, secs)


def set_log(n):
    S.log_level = n
    ini_set("LogLevel", n)
    refresh_tray()




def make_startup_link():
    autostart_enable(LAUNCH, BASE)


POPUP_HELP = """Fix popups not showing?

Usual cause: Windows "Do not disturb" is on
(the bell next to the clock shows a "z").

To fix it in Windows settings:
1. turn Do not disturb off
2. Turn on do not disturb automatically > untick everything

Other choices (right-click the icon > Settings > Popups):
•  Oh!Key box - Do not disturb can't hide it
•  No sound: Windows settings > Notifications > Oh!Key > sound off
•  No popups at all: untick "Show a popup for each fix"

Open Windows notification settings now?"""


def popup_help(icon, _):
    """own thread: a message box on the tray icon's thread blocks the tray (and can freeze the box)"""
    def run():
        try:
            if msgbox(tr(POPUP_HELP), 0x24 | 0x40000) == 6:   # Yes/No, always on top; changes no Oh!Key setting
                open_notification_settings()
        except Exception:
            traceback.print_exc()
    threading.Thread(target=run, daemon=True).start()


def open_notification_settings():
    try:
        os.startfile("ms-settings:notifications")
    except Exception:
        traceback.print_exc()


def toggle_show_fixes(icon, _):
    S.show_fixes = not S.show_fixes
    ini_set("ShowFixes", "1" if S.show_fixes else "0")
    tray_msg(tr("Fix popups on") if S.show_fixes else tr("Fix popups off\nTurn on again: right-click > Options"), 2.5)
    icon.update_menu()


def toggle_block_caps(icon, _):
    S.block_caps = not S.block_caps
    ini_set("BlockCapsLock", "1" if S.block_caps else "0")
    tray_msg(tr("Caps Lock disabled\nNeed capitals? Alt+CapsLock") if S.block_caps else tr("Caps Lock works normally"), 2.5)
    icon.update_menu()


def toggle_autostart(icon, _):
    if autostart_on():
        autostart_disable()
    else:
        make_startup_link()
    ini_set("AutoStartSet", "1")                # you chose yourself: never turn it back on by itself
    icon.update_menu()


def delete_log(icon, _):
    for p in (LOG_FILE, LOG_FILE + ".old"):
        try:
            os.remove(p)
        except OSError:
            pass
    tray_msg(tr("Log deleted."))


SETTINGS_OPENED = {"t": 0.0}


def app_ico():
    """OhKey.ico next to the program (made from ohkey_icon.py); "" if it can't be written"""
    ico = os.path.join(BASE, "OhKey.ico")
    try:
        src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ohkey_icon.py")
        if not os.path.exists(ico) or (os.path.exists(src) and os.path.getmtime(ico) < os.path.getmtime(src)):
            import ohkey_icon                        # (re)make it when missing or the drawing changed
            ohkey_icon.save_ico(ico)
    except Exception:
        traceback.print_exc()
        return ico if os.path.exists(ico) else ""
    return ico


def window_icon(tk_root):
    """every Tk window gets the Oh!Key icon instead of Tk's feather"""
    try:
        ico = app_ico()
        if ico and IS_WIN:
            tk_root.iconbitmap(default=ico)
    except Exception:
        traceback.print_exc()


def open_settings(icon=None, _=None):
    """tray menu: Settings (pystray checks how many arguments a menu action takes: keep it to two)"""
    show_settings()


def show_settings(page=""):
    """the Settings window runs as its own process, so it can never freeze the tray or the keyboard hook.
    Only one at a time: a double-click (or a second click) brings the open window to the front.
    page = which page to show ("tools"); an open window switches to it too."""
    if page:
        ini_set("SettingsGoTo", f"{page}@{time.time():.0f}")
    elif time.time() - SETTINGS_OPENED["t"] < 2.0:
        return                                       # the second click of a double-click
    else:
        ini_set("SettingsGoTo", "")                  # plain Settings opens on General
    SETTINGS_OPENED["t"] = time.time()
    if not focus_window(f"{APP} - " + tr("Settings")):
        spawn(LAUNCH + ["--settings"], BASE)


def open_tools_page(icon=None, _=None):
    show_settings("tools")


def about(icon, _):
    tray_msg(tr("Folder: {path}", path=BASE) + f"\n{tr('Mode')}: {tr(S.mode)}   Log: {S.log_level}   ({'exe' if FROZEN else 'Python ' + _sys.version.split()[0]})", 6)
