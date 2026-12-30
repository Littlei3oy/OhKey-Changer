"""First key(s) of a word went out on the Thai layout, the rest on English (พemote) -> fixed to the English word.
A Thai word glued to an English one (ไปexcel) stays as typed. Run: python tests/mixed_layout.py"""
import os, sys
sys.argv = [sys.argv[0], os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sim
ok = sim.ok


def mixed(parts):
    sim.OUT.clear(); ok.S.buf = ""; ok.S.lay = ""; ok.S.last_auto = ""
    for th, keys in parts:
        sim.state["thai"] = th
        for ch in keys:
            t = sim.state["thai"]
            real = ok.down
            if ch in sim.SHIFTED:                    # Shift + key
                ok.down = lambda vk: vk in (0x10, 0xA0)
            blocked = ok.on_keydown(sim.VK[sim.SHIFTED.get(ch, ch)], False)
            ok.down = real
            if not blocked:
                sim.OUT.append(ok.E2T.get(ch, ch) if t else ch)
    return "".join(sim.OUT)


bad = []
for w in ("remote", "hello", "claude", "meeting", "excel"):
    for n in (1, 2):
        got = mixed([(True, w[:n]), (False, w[n:] + " ")])
        if got != w + " ":
            bad.append((w, n, got))
got = mixed([(True, "xy"), (False, "excel ")])
if got.endswith("excel ") is False or got.isascii():
    bad.append(("thai+excel", 0, got))
# keys between Thai that only finish a Thai letter (uh = ี้) are Thai; an English word next to Thai stays (23 Dec 2026)
T2E = {v: k for k, v in ok.E2T.items()}
th = lambda t: "".join(T2E[c] for c in t)
for parts, want in (([(True, th("ดีกว่าน")), (False, "uh"), (True, th("มั้ย") + " ")], "ดีกว่านี้มั้ย "),
                    ([(True, th("ดีกว่าน")), (False, "uh ")], "ดีกว่านี้ "),
                    ([(True, th("ไป")), (False, "ok ")], "ไปok "),
                    ([(True, th("ใช้")), (False, "ok"), (True, th("ได้") + " ")], "ใช้okได้ "),
                    ([(True, th("ี้") + " ")], "ี้ ")):      # only ี + ้ typed inside a word after a click
    got = mixed(parts)
    if got != want:
        bad.append((want, 0, got))
# the keyboard jumped to English and back twice inside one word (the owner's own message, 27 Dec 2026)
broken = [(True, th("ให้เป็นบ")), (False, "jk'=j"), (True, th("วงท")), (False, "yh'q ")]
for parts, want in ((broken, "ให้เป็นบ่างช่วงทั้งๆ "),
                    ([(True, th("ใช้")), (False, "ok"), (True, th("ได้")), (False, "test"), (True, th("แล้ว") + " ")], "ใช้okได้testแล้ว "),
                    ([(True, th("ปี")), (False, "2569"), (True, th("ถึง")), (False, "2570 ")], "ปี2569ถึง2570 "),
                    ([(True, th("ราคา")), (False, "100"), (True, th("บาท") + " ")], "ราคา100บาท "),
                    ([(True, th("เปิด")), (False, "excel"), (True, th("แล้ว")), (False, "save "), ], "เปิดexcelแล้วsave ")):
    got = mixed(parts)
    if got != want:
        bad.append((want, 0, got))
# Enter after such a word is still an Enter
sim.VK["\n"] = 0x0D
got = mixed([(True, th("แค")), (False, "jl'lyp\n")])
if got != "แค่สงสัย\n":
    bad.append(("enter", 0, got))
# Oh!Key made the word Thai, then the program falls back to English in the middle of it: Thai goes on
got = mixed([(False, ".shg"), (True, th("ป็นบ")), (False, "jk'=j;'myh'q ")])
if got != "ให้เป็นบ่างช่วงทั้งๆ ":
    bad.append(("falls back", 0, got))
# ... but a language key pressed by the person wins
sim.OUT.clear(); ok.S.buf = ok.S.lay = ok.S.last_auto = ""
mixed([(False, ".sh")]); ok.on_keydown(0xC0, False) if ok.S.thai_word else bad.append(("not kept", 0, ""))
if ok.S.thai_word:
    bad.append(("language key", 0, ""))
# Oh!Key does not know what stands before the letters (a click, another window): the end of a Thai word is never made English
for a, b, want in (("ลองโฟกัสดูไหมว", "่ากระทบยังไง ", None), ("ให้เป็นบ", "่างช่วงท", None), ("ช", "าย ", None), ("กร", "ะเตื้อง ", None),
                   ("พิม", "พ์ ", None), ("", "ะ้ำ ", "the "), ("", "้ำสสน ", "hello "), ("", "ัน ", None)):
    sim.OUT.clear(); ok.S.buf = ok.S.lay = ok.S.last_auto = ""; ok.S.at_start = True
    first = mixed([(True, th(a))]); ok.on_mouse(); sim.state["thai"] = True
    for ch in "".join(T2E.get(c, c) for c in b):
        real, was = ok.down, sim.state["thai"]
        if ch in sim.SHIFTED:
            ok.down = lambda vk: vk in (0x10, 0xA0)
        blocked = ok.on_keydown(sim.VK[sim.SHIFTED.get(ch, ch)], False); ok.down = real
        if not blocked:
            sim.OUT.append(ok.E2T.get(ch, ch) if was else ch)
    if "".join(sim.OUT) != (want or a + b):
        bad.append((a + "|" + b, 0, "".join(sim.OUT)))
# after a click, clear English on the Thai keyboard is fixed at once, not only at Space (the owner, 28 Dec 2026: remote)
for w in ("remote", "computer", "download", "password", "meeting", "hello", "install", "abdication", "abbreviated"):
    sim.OUT.clear(); ok.S.buf = ok.S.lay = ok.S.last_auto = ""; ok.on_mouse()
    got = mixed([(True, w)])
    if got != w:
        bad.append(("at once after a click", w, got))
# user names and codes with a number stay as typed (the owner, 30 Dec 2026: Daniel800v), and Thai with number keys is still fixed
sim.VK["\n"] = 0x0D
for w in ("Daniel800v", "daniel800v", "Daniel800", "player123", "john2024x", "boss87l", "Trimmings54", "nieces4df", "99daniel", "opm643tv"):
    for end in (" ", "\n", ""):
        ok.S.at_start = True
        got = mixed([(False, w + end)])
        if got != w + end:
            bad.append(("name", w + end, got))
for w in ("กระจาย", "บุคคล", "ปัจจุบัน", "ธนาคาร", "วัตถุ", "สำนึก", "กระตุ้น"):
    ok.S.at_start = True
    got = mixed([(False, th(w) + " ")])
    if got != w + " ":
        bad.append(("number keys", w, got))
print("FAIL", bad) if bad else print("RESULT: PASS")
sys.exit(1 if bad else 0)
