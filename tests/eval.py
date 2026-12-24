"""Oh!Key quality gate - run before every change to the fixing rules (see PRINCIPLES.md, section 5).
    python tests/eval.py            (from the Oh!Key folder; works on any OS, no keyboard needed)
Prints every metric and PASS/FAIL against the limits below. A change that fails is not shipped.
Limits are the results of v3.47; tighten them when a change makes a metric better."""
import os
import random
import sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")   # Thai examples on a Windows console (CI)

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.dirname(HERE)
sys.argv = [sys.argv[0], APP]
sys.path.insert(0, HERE)
exec(open(os.path.join(HERE, "sim.py"), encoding="utf-8").read())

# metric -> highest allowed value (percent, weighted by word frequency unless noted)
LIMITS = {
    "common EN typed on EN (changed!)": 0.0,     # priority 1: never change correct text
    "common TH typed on TH (changed!)": 0.08,
    "common TH typed on EN (not fixed)": 3.34,    # raised on purpose in v3.48 and v4.22 (PRINCIPLES 5)
    "common EN typed on TH (not fixed)": 0.45,
    "Thai sentences, no spaces (count)": 0,
    "Thai with unknown words, no spaces (count)": 2,   # names / slang / typos in a Thai run (v3.73)
    "fixed cases (count wrong)": 0,
}
SH = set('~!@#$%^&*()_+{}|:"<>?QWERTYUIOPASDFGHJKLZXCVBNM')


def typeable(w):
    return all(ok.T2E.get(c, c) in VK and ok.T2E.get(c, c) not in SH for c in w)


def keys_of(th):
    return "".join(ok.T2E.get(c, c) for c in th)


def weighted():
    thf, enf = ok._freq("th"), ok._freq("en")
    thw = [w for w, _ in sorted(thf.items(), key=lambda x: -x[1])
           if w in ok.S.th_dict and len(w) > 1 and typeable(w) and not any(x in w for x in ". ")][:4000]
    enw = [w for w, _ in sorted(enf.items(), key=lambda x: -x[1]) if w.isalpha() and len(w) > 1][:4000]
    out = {}
    for name, words, freq, thai, on_th in (
            ("common EN typed on EN (changed!)", enw, enf, False, False),
            ("common TH typed on TH (changed!)", thw, thf, True, True),
            ("common TH typed on EN (not fixed)", thw, thf, True, False),
            ("common EN typed on TH (not fixed)", enw, enf, False, True)):
        tot = bad = 0.0
        worst = []
        for w in words:
            r = run((keys_of(w) if thai else w) + " ", on_th).strip()
            wt = 10 ** (freq[w] - 4)
            tot += wt
            if r != w:
                bad += wt
                worst.append((wt, w, r))
        worst.sort(reverse=True)
        out[name] = (round(100 * bad / tot, 2), worst[:5])
    return out


def sentences():
    random.seed(7)
    ws = [w for w in ok.S.th_dict if 1 < len(w) < 7 and typeable(w) and not any(x in w for x in ". ๆ/")]
    ws.sort()
    bad = []
    for _ in range(1500):
        s = "".join(random.sample(ws, 3))
        r = run(keys_of(s) + " ", True).strip()
        if r != s:
            bad.append((s, r))
    return len(bad), bad[:5]


def sentences_unknown():
    """Thai typed with no space where one piece is NOT in the dictionary (a name, slang, a typo).
    Before v3.73 a piece of it often came out as English (ขนมขิงหัน้สักที -> ขนมขิงหันhlydmu)."""
    random.seed(3)
    ws = [w for w in ok.S.th_dict if 1 < len(w) < 7 and typeable(w) and not any(x in w for x in ". ๆ/")]
    ws.sort()
    cons, vow = "กขคงจฉชซดตถทธนบปผพฟมยรลวสหอฮ", ["า", "ิ", "ี", "ุ", "ู", "ั", "เ", "แ", "โ", "ไ", "ำ"]

    def syl():
        c, v = random.choice(cons), random.choice(vow)
        s = v + c if v in "เแโไ" else c + v + random.choice("นมงกดบ") if v == "ั" else c + v
        return s + random.choice(["", "่", "้", ""])
    bad = []
    for _ in range(1500):
        parts = random.sample(ws, 2) + ["".join(syl() for _ in range(random.randint(1, 2)))]
        random.shuffle(parts)
        s = "".join(parts)
        if not typeable(s) or not ok.thai_valid(s):
            continue
        r = run(keys_of(s) + " ", True).strip()
        if r != s:
            bad.append((s, r))
    return len(bad), bad[:5]


# (what you type, typed on Thai layout?, expected) - every bug fixed so far stays fixed
CASES = [
    ("l;ylfu ", False, "สวัสดี"), ("testsojvpmew, ", False, "testหน่อยทำไม"), ("ok ", True, "ok"),
    ("avcamera ", False, "avcamera"), ("avcamera ", True, "avcamera"), ("w'test ", False, "ไงtest"),
    ("cooldown ", True, "cooldown"), ("if ", True, "if"), ("fixed\n", False, "fixed"),
    ("luc9j]tlu0t[vd=j;'g;]k cooldown ", False, "สีแต่ละสีจะบอกช่วงเวลา cooldown"),
    ("discord", True, "discord"), ("spacebar", True, "spacebar"), ("gdkt ", False, "เกาะ"),
    # 2 letters typed on the English layout stay as typed (equations, short names): PRINCIPLES 3.3
    ("df ", False, "df"), (".md ", True, ".md"), (".txt ", True, ".txt"), (".sh ", True, "ให้"), (".md ", False, ".md"), (".py ", False, ".py"), ("readme.md ", False, "readme.md"), ("notes.txt ", False, "notes.txt"), ("dy ", False, "dy"), ("dx ", False, "dx"), ("cd ", False, "cd"), ("sk ", False, "sk"),
    ("pdmo ", True, "pdmo"),
    (keys_of("เป็นข้อมูลจากในที่ประชุมหนะ "), True, "เป็นข้อมูลจากในที่ประชุมหนะ"),   # หนะ stays Thai, not sot (owner 2 Dec 2026)
    (keys_of("ในที่ประชุมหนะ "), True, "ในที่ประชุมหนะ"), (keys_of("หนะ "), True, "หนะ"),
    ("(shv'l,6f) ", False, "(ห้องสมุด)"),   # brackets typed on the English layout stay brackets (owner 1 Dec 2026)
    ("(hello) ", False, "(hello)"), ("print(len) ", False, "print(len)"), ("f(x) ", False, "f(x)"),
    ("(df) ", False, "(df)"), ("pdmo ", False, "pdmo"), ("pdmo", False, "pdmo"),   # ยกทน = PDMO typed on the Thai layout (owner bug 30 Nov 2026)
    ("m751 ", True, "m751"),   # model code typed on the Thai layout (ทึถๅ, owner 22 Dec 2026)
    # v4.22: signs after English words, joined words, codes and numbers (all were changed before)
    ("do? ", False, "do?"), ("first: ", False, "first:"), ("it! ", False, "it!"), ('"it" ', False, '"it"'), ("w,j? ", False, "ไม่?"),
    ("bag-of-words ", False, "bag-of-words"), ("feature/login ", False, "feature/login"), ("localhost:8080 ", False, "localhost:8080"),
    ("run.sh ", False, "run.sh"), ("A100 ", False, "A100"),
    (keys_of("ไป") + "3" + keys_of("กลับ "), True, "ไป-กลับ"), ("12,480 ", True, "12,480"), ("0.912 ", True, "0.912"), ("081-234-5678 ", True, "081-234-5678"),
    ("20% ", True, "20%"), ("8:30-16:30 ", True, "8:30-16:30"), ("Windows ", True, "Windows"), ("file_name ", True, "file_name"), ("arbitrary ", True, "arbitrary"),
    ("cfo ", False, "cfo"), ("ivf ", False, "ivf"), ("ok, ", False, "ok,"), ("csv. ", False, "csv."), ("lug-up; ", False, "สีเขียว"),
    (keys_of("สส "), True, "สส"), (keys_of("ไป รร "), True, "ไป รร"), (keys_of("คำสำคัญ") + ": ", True, "คำสำคัญ:"), ("Zoom ", True, "Zoom"),
    ("ok 8iy[ ", False, "ok ครับ"), ("go, ", False, "go,"),
    (keys_of("ทุจ "), True, "ทุจ"),   # a Thai-looking syllable stays Thai (m60 is too short to be a model code)
]
MIXED = ["ไปเปิดexcel", "ส่งemail", "ใช้google", "เปิดyoutube", "ลองcooldown", "เข้าfacebook", "กดlogin",
         "ลองdownload", "กดupload", "ตั้งpassword", "เล่นgameplay"]
# keys, Thai layout at start, then Shift+Backspace (undo), then these keys -> want. Bug: undo then Space fixed it again.
UNDO = [("step |xt", True, "", "step ปะ"),   # Shift+Backspace: only the last word (owner 1 Dec 2026)
         ("vpkd", False, " ", "vpkd"), ("vpkd ", False, " ", "vpkd"), (keys_of("ไปประชุม") + " |vpkd", True, " ", "ไปประชุม vpkd")]   # | = switch to the English layout   # any made-up word, like pdmo was before v3.52
KEEPS_EN = [("]v'rb, ", "ลองพิม"), ("]v'rb,f^c]h;,yo[y8 ", "ลองพิมดูแล้วมันบัค"), ("]v' ok ", "ลอง ok")]
CONTINUED = [("แค", "jl'lyp", "แค่สงสัย"), ("สวั", "lfu", "สวัสดี")]


def continued(th, en):
    OUT.clear(); state["thai"] = True; ok.S.buf = ok.S.lay = ok.S.last_auto = ""
    for ch in keys_of(th):
        if not ok.on_keydown(VK[ch], False):
            OUT.append(ok.E2T.get(ch, ch))
    state["thai"] = False
    for ch in en + " ":
        t = state["thai"]
        if not ok.on_keydown(VK[ch], False):
            OUT.append(ok.E2T.get(ch, ch) if t else ch)
    return "".join(OUT).strip()


def cases():
    bad = []
    for keys, th, want in CASES:
        got = run(keys, th).strip()
        if got != want:
            bad.append((keys, want, got))
    for m in MIXED:
        got = run(keys_of(m) + " ", True).strip()
        if got != m:
            bad.append((m, m, got))
    for th, en, want in CONTINUED:
        got = continued(th, en)
        if got != want:
            bad.append((th + en, want, got))
    real = ok.switch_layout                      # an app (chat box) that keeps the English layout after a fix:
    ok.switch_layout = lambda th: None           # the rest of the word must still come out Thai (v3.74)
    try:
        for keys, want in KEEPS_EN:
            ok.S.force_thai = False
            got = run(keys, False).strip()
            if got != want:
                bad.append(("app keeps EN: " + keys, want, got))
    finally:
        ok.switch_layout = real
        ok.S.force_thai = False
    for keys, th, after, want in UNDO:
        keep = ok.S.ignore
        run(keys.split("|")[0], th)
        if "|" in keys:
            state["thai"] = False
            for ch in keys.split("|")[1]:
                t = state["thai"]
                if not ok.on_keydown(VK[ch], False):
                    OUT.append(ok.E2T.get(ch, ch) if t else ch)
        real = ok.down
        ok.down = lambda vk: vk == 0x10
        ok.on_keydown(0x08, False)
        ok.down = real
        for ch in after:
            t = state["thai"]
            if not ok.on_keydown(VK[ch], False):
                OUT.append(ok.E2T.get(ch, ch) if t else ch)
        got = "".join(OUT).strip()
        ok.S.ignore, ok.S.pending_learn = keep, ""
        if got != want:
            bad.append((keys + "+undo" + after, want, got))
    return len(bad), bad


def main():
    res = weighted()
    res["Thai sentences, no spaces (count)"] = sentences()
    res["Thai with unknown words, no spaces (count)"] = sentences_unknown()
    res["fixed cases (count wrong)"] = cases()
    failed = False
    for name, limit in LIMITS.items():
        val, examples = res[name]
        ok_ = val <= limit
        failed |= not ok_
        print(f"{'PASS' if ok_ else 'FAIL'}  {name:38} {val:>6}  (limit {limit})")
        for e in examples[:3]:
            print("        e.g.", e)
    print("\nRESULT:", "FAIL - do not ship" if failed else "PASS")
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
