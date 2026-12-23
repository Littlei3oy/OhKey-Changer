"""Runs Oh!Key's typing engine without Windows: fake keyboard + fake layout switch.
Used by tests/eval.py. Import it with the app folder as argv[1]."""
import sys, types, importlib.util, os
APPDIR = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for m in ("pystray",):
    sys.modules[m] = types.ModuleType(m)
pil = types.ModuleType("PIL")
for n in ("Image","ImageDraw","ImageFont"): setattr(pil,n,types.SimpleNamespace()); sys.modules["PIL."+n]=getattr(pil,n)
sys.modules["PIL"]=pil
w = types.ModuleType("ohkey_win")
src = open(os.path.join(APPDIR,"src","ohkey_win.py"),encoding="utf-8").read()
import re
ex = eval(re.search(r"EXPORTS = (\[.*?\])", src, re.S).group(1))
state = {"thai": False}
for e in ex: setattr(w, e, lambda *a, **k: None)
w.EXPORTS = ex
w.IS_WIN, w.IS_MAC, w.OPT = True, False, {}
w.MODIFIERS = {0x10,0x11,0x12,0x14,0xA0,0xA1,0xA2,0xA3,0xA4,0xA5}
w.AUTOSTART_LABEL = w.TRAY_WHERE = w.MENU_LNK = ""
OUT = []
w.down = lambda vk: False
w.fg_is_thai = lambda: state["thai"]
w.switch_layout = lambda th: state.__setitem__("thai", th)
w.password_field = lambda: False
w.fg_exe = lambda: "notepad.exe"
w.send_bs = lambda n: OUT.__setitem__(slice(len(OUT)-n if n else len(OUT), len(OUT)), [])
w.on_screen = lambda before, typed: len(typed)
w.send_text = lambda t: OUT.extend(t)
w.send_enter = lambda: OUT.append("\n")
w.release_shift = lambda: None
VK = {}
for i in range(26): VK[chr(97+i)] = 0x41+i
for k,v in {";":0xBA,",":0xBC,".":0xBE,"/":0xBF,"'":0xDE,"[":0xDB,"]":0xDD," ":0x20,"-":0xBD,"=":0xBB,"`":0xC0,"\\":0xDC}.items(): VK[k]=v
for i in range(10): VK[str(i)]=0x30+i
RV = {v:k for k,v in VK.items()}
SHIFTED = {"(": "9", ")": "0", '"': "'", "!": "1", "?": "/", ":": ";", "<": ",", ">": ".", "_": "-", "+": "=", "~": "`", "@": "2", "#": "3", "$": "4", "%": "5", "^": "6",
           "&": "7", "*": "8", "{": "[", "}": "]", "|": "\\"}
SHIFTED.update({chr(65+i): chr(97+i) for i in range(26)})
RS = {v: k for k, v in SHIFTED.items()}
w.vk_char = lambda vk, shift: RS.get(RV.get(vk), RV.get(vk)) if shift else RV.get(vk)
sys.modules["ohkey_win"] = w
sys.path.insert(0, APPDIR)
sys.path.insert(0, os.path.join(APPDIR, "src"))
spec = importlib.util.spec_from_file_location("ok", os.path.join(APPDIR,"OhKey.pyw"), loader=None)
import importlib.machinery
loader = importlib.machinery.SourceFileLoader("ok", os.path.join(APPDIR,"OhKey.pyw"))
spec = importlib.util.spec_from_loader("ok", loader)
ok = importlib.util.module_from_spec(spec); ARGS=sys.argv[:]; sys.argv=[sys.argv[0]]; loader.exec_module(ok)
ok.S.mode="Auto"
if hasattr(ok,"S"):
    for f in ("load_config",):
        if hasattr(ok,f): getattr(ok,f)(); break
def run(keys, thai=False):
    OUT.clear(); state["thai"]=thai; ok.S.buf=""; ok.S.lay=""; ok.S.last_auto=""
    for ch in keys:
        if ch=="\n":
            if not ok.on_keydown(0x0D, False): OUT.append("\n")
            continue
        typed_th = state["thai"]
        if ch in SHIFTED:                      # Shift + key (e.g. "(" = Shift+9)
            real = ok.down
            ok.down = lambda vk: vk in (0x10, 0xA0)
            blocked = ok.on_keydown(VK[SHIFTED[ch]], False)
            ok.down = real
        else:
            blocked = ok.on_keydown(VK[ch], False)
        if not blocked:
            OUT.append(ok.E2T.get(ch,ch) if typed_th else ch)
    return "".join(OUT)
ok.load_hotkeys()
