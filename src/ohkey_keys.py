"""Oh!Key hotkeys and key remapping: turn "ctrl+alt+z" / "0x70:0xA2+0x43" into keys and back."""
import sys as _sys
IS_MAC = _sys.platform == "darwin"

HOTKEY_DEFAULTS = {"PauseKey": "ctrl+alt+z", "FixKey": "shift+backspace", "SelectKey": "ctrl+shift+backspace"}
KEY_NAMES = {0x08: "backspace", 0x0D: "enter", 0x20: "space", 0x09: "tab", 0x1B: "esc", 0xBA: ";", 0xBB: "=",
             0xBC: ",", 0xBD: "-", 0xBE: ".", 0xBF: "/", 0xC0: "`", 0xDB: "[", 0xDC: "\\", 0xDD: "]", 0xDE: "'"}
KEY_NAMES.update({0x41 + i: chr(97 + i) for i in range(26)})
KEY_NAMES.update({0x30 + i: str(i) for i in range(10)})
KEY_NAMES.update({0x70 + i: f"f{i + 1}" for i in range(12)})
MOD_ORDER = ("ctrl", "alt", "shift", "win")


def parse_hotkey(text):
    """"ctrl+alt+z" -> (frozenset({"ctrl","alt"}), 0x5A); None if not valid"""
    t = (text or "").lower().replace("command", "win").replace("cmd", "win").replace("option", "alt")
    parts = [p.strip() for p in t.replace("control", "ctrl").replace("delete", "backspace").split("+") if p.strip()]
    mods = frozenset(p for p in parts if p in MOD_ORDER)
    keys = [p for p in parts if p not in MOD_ORDER]
    vk = next((v for v, n in KEY_NAMES.items() if keys and n == keys[0]), None)
    return (mods, vk) if vk is not None and len(keys) == 1 and mods else None


def hotkey_text(combo):
    """how a hotkey is shown: Ctrl+Alt+Z on Windows, Control+Option+Z on Mac"""
    if not combo:
        return "(none)"
    mods, vk = combo
    names = {"ctrl": "Control", "alt": "Option", "shift": "Shift", "win": "Cmd"} if IS_MAC else \
            {"ctrl": "Ctrl", "alt": "Alt", "shift": "Shift", "win": "Win"}
    key = KEY_NAMES.get(vk, "?")
    key = {"backspace": "Delete" if IS_MAC else "Backspace"}.get(key, key.upper() if len(key) == 1 else key.title())
    return "+".join([names[m] for m in MOD_ORDER if m in mods] + [key])


# keys that can be turned off (Settings > Keys off): Windows virtual-key code -> name shown
KEY_OFF_NAMES = {0xA3: "Right Ctrl", 0xA2: "Left Ctrl", 0xA5: "Right Alt (AltGr)", 0xA4: "Left Alt",
                 0xA1: "Right Shift", 0xA0: "Left Shift", 0x5B: "Left Windows", 0x5C: "Right Windows",
                 0x5D: "Menu key", 0x14: "Caps Lock", 0x2D: "Insert", 0x2E: "Delete", 0x24: "Home", 0x23: "End",
                 0x21: "Page Up", 0x22: "Page Down", 0x90: "Num Lock", 0x91: "Scroll Lock", 0x13: "Pause/Break",
                 0x2C: "Print Screen", 0x1B: "Esc", 0x09: "Tab", 0xC0: "` ~ (language key)",
                 0x26: "Up", 0x28: "Down", 0x25: "Left", 0x27: "Right", 0x08: "Backspace", 0x0D: "Enter", 0x20: "Space"}
KEY_OFF_NAMES.update({0x70 + i: f"F{i + 1}" for i in range(12)})
KEY_OFF_NAMES.update({0x41 + i: chr(65 + i) for i in range(26)})
KEY_OFF_NAMES.update({0x30 + i: str(i) for i in range(10)})


def key_off_name(vk):
    return KEY_OFF_NAMES.get(vk, f"Key 0x{vk:02X}")


def parse_blocked(text):
    out = set()
    for x in (text or "").replace(" ", "").split(","):
        try:
            v = int(x, 16) if x.lower().startswith("0x") else int(x)
            if 0 < v < 256:
                out.add(v)
        except ValueError:
            pass
    return out


def _vk(x):
    return int(x, 16) if x.lower().startswith("0x") else int(x)


def parse_keymap(text, old_block=""):
    """KeyMap=0xA3:0,0x70:0xA2+0x43  ->  {0xA3: () off, 0x70: (0xA2, 0x43) = works as Left Ctrl + C}.
    BlockKeys (v3.35) is read too: those keys are off."""
    m = {v: () for v in parse_blocked(old_block)}
    for part in (text or "").replace(" ", "").split(","):
        if ":" not in part:
            continue
        a, b = part.split(":", 1)
        try:
            src = _vk(a)
            dst = tuple(v for v in (_vk(x) for x in b.split("+") if x) if v)
        except ValueError:
            continue
        if 0 < src < 256 and all(0 < v < 256 for v in dst) and dst != (src,):
            m[src] = dst
    return m


def is_steps(dst):
    """((0xA2, 0x43), (0xA2, 0x56)) = keys one after another; (0xA2, 0x43) = keys together"""
    return bool(dst) and isinstance(dst[0], tuple)


MAX_STEPS = 12


def parse_mousemap(text):
    """MouseMap: like KeyMap for the buttons 4, 5 and 6, and also steps with ">":
    0x05:0xA2+0x43>0xA2+0x56 = one click presses Ctrl+C, then Ctrl+V"""
    m = {k: v for k, v in parse_keymap(text).items() if k in (4, 5, 6)}
    for part in (text or "").replace(" ", "").split(","):
        a, _colon, b = part.partition(":")
        if ">" not in b:
            continue
        try:
            src, steps = _vk(a), tuple(tuple(_vk(x) for x in s.split("+")) for s in b.split(">"))
        except ValueError:
            continue
        if src in (4, 5, 6) and len(steps) <= MAX_STEPS and all(0 < v < 256 for s in steps for v in s):
            m[src] = steps
    return m


def mousemap_text(m):
    return ",".join("0x%02X:%s" % (a, ">".join("+".join("0x%02X" % v for v in s) for s in b)) if is_steps(b)
                    else keymap_text({a: b}) for a, b in sorted(m.items()))


def keymap_text(m):
    return ",".join(f"0x{a:02X}:" + ("+".join(f"0x{v:02X}" for v in b) or "0") for a, b in sorted(m.items()))


def keys_text(keys):
    """(0xA2, 0x43) -> "Left Ctrl + C";  () -> "" """
    if is_steps(keys):
        return "  \u203a  ".join(keys_text(s) for s in keys)
    return " + ".join(key_off_name(v) for v in keys)


def kept_by_edit(before, typed):
    """what a classic Windows text box (Notepad, many dialogs) keeps of the Thai letters typed: a tone mark or a vowel
    above / below with no consonant under it never appears there. "hello" typed in Thai starts with such a mark"""
    out = before[-1:]
    skip = len(out)
    for c in typed:
        last = out[-1:]
        if c in "\u0e48\u0e49\u0e4a\u0e4b\u0e4c\u0e4d\u0e47":                  # needs a consonant, or a consonant with a vowel
            ok = "\u0e01" <= last <= "\u0e2e" or last != "" and last in "\u0e31\u0e34\u0e35\u0e36\u0e37\u0e38\u0e39"
        elif c in "\u0e31\u0e34\u0e35\u0e36\u0e37\u0e38\u0e39\u0e3a":
            ok = "\u0e01" <= last <= "\u0e2e"
        else:
            ok = True
        if ok:
            out += c
    return out[skip:]
