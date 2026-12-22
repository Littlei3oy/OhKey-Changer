"""Oh!Key interface languages. English is written in the code; other languages are lang/<code>.json:
{"English text": "translated text", ...}. A missing line falls back to English, so a partly
translated file still works. Add a language: copy lang/th.json, translate the right-hand side,
add the code to LANGUAGES. Chosen in Settings > General > Language (OhKey.ini: Language=th)."""
import json
import os

LANGUAGES = {"en": "English", "th": "ไทย", "zh": "中文 (简体)", "ja": "日本語", "vi": "Tiếng Việt"}
_BASE = os.path.dirname(os.path.abspath(__file__))       # OhKey.exe: the unpacked bundle (lang/ is there)
if not getattr(__import__("sys"), "frozen", False):
    _BASE = os.path.dirname(_BASE)                         # from source: the app folder, one up from src/
_STATE = {"code": "en", "table": {}}


def set_language(code, base=None):
    code = code if code in LANGUAGES else "en"
    table = {}
    if code != "en":
        import sys
        for b in (base, getattr(sys, "_MEIPASS", None), _BASE):    # program folder, inside OhKey.exe, next to this file
            if not b:
                continue
            try:
                with open(os.path.join(b, "lang", code + ".json"), encoding="utf-8") as f:
                    table = json.load(f)
                break
            except FileNotFoundError:
                continue
            except (OSError, ValueError) as e:       # broken translation file: English is used instead
                sys.stderr.write(f"lang/{code}.json: {e}\n")
                continue
    _STATE["code"], _STATE["table"] = code, table


def language():
    return _STATE["code"]


def tr(text, **values):
    """translate one English text; {name} parts are filled from values after translating"""
    out = _STATE["table"].get(text) or text
    if values:
        try:
            out = out.format(**values)
        except (KeyError, IndexError, ValueError):
            out = text.format(**values)
    return out
