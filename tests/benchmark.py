"""Oh!Key typing benchmark: every language it fixes, key by key through the program's own key handling (tests/sim.py; the same code
that runs on Windows, only the keyboard and the text box are replaced). Results: docs/BENCHMARK.md.

    python tests/benchmark.py                 all languages (about 10 minutes)
    python tests/benchmark.py ru              one language
    python tests/benchmark.py --words f       Thai words from a file, one per line, as the Royal Society dictionary (not kept here)
    python tests/benchmark.py th --article f  a Thai/English text file, typed by someone who never switches the keyboard

Two questions for each language, because only both together say something:
  kept   text typed right that stays as it was  (a program that never fixes anything gets 100% here)
  fixed  text typed on the wrong keyboard that becomes what was meant  (one that always changes gets 100% here)
Weighted = each word counts as often as people really use it. Nothing is random except where a seed is given."""
import json
import os
import random
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LANGS = ("th", "ru", "uk", "ar", "he", "ko")
SIGNS = ("%s?", "%s:", "%s,", "%s.", "%s!", '"%s"', "(%s)")


def one(code, article=""):
    sys.argv = [sys.argv[0], ROOT]
    sys.path.insert(0, HERE)
    import sim
    import ohkey_engine as en
    import ohkey_pairs as P
    ok = sim.ok
    for name in ("eng", "pair_words", "ignore", "always"):             # nothing this computer has learned
        if hasattr(ok.S, name):
            setattr(ok.S, name, set())
    ok.S.learn = False
    en.set_pair("" if code == "th" else code)
    ko, st, OUT = code == "ko", sim.state, sim.OUT
    if ko:                                                             # the Korean work is done at once, not in a thread
        class T:
            def __init__(self, target, daemon=None, args=()):
                self.start = target
        ok.threading = type("T", (), {"Thread": T, "Timer": lambda *a, **k: type("N", (), {"start": lambda s: None})()})
        ok.send_space, ok.ime_set = (lambda: OUT.append(" ")), (lambda on: st.__setitem__("thai", on) or True)
        ok.fg_is_thai = lambda: st["thai"]

        def bs(n):                                                     # the screen holds blocks, the list holds keys
            t = P.compose("".join(OUT))
            OUT[:] = list(t[:len(t) - n]) if n else OUT
        ok.send_bs = bs
    sign = {v: k for k, v in reversed(list(ok.E2T.items())) if len(v) == 1}

    def keys_of(w):                                                    # the keys for a word on its own keyboard
        return en.PAIR["now"].back(w) if en.PAIR["now"] else "".join(ok.T2E.get(c, c) for c in w)

    def can(k):
        return all(c in sim.VK or c in sim.SHIFTED for c in k)

    def typed(keys, other):
        r = sim.run(keys + " ", other)
        return (P.compose(r) if ko else r)[:-1]
    freq, enf = en._freq(code), en._freq("en")
    own = sorted(freq, key=lambda w: (-freq[w], w))
    if code == "th":
        own = sorted((w for w in ok.S.th_dict if re.fullmatch("[\u0e01-\u0e4e]+", w)), key=lambda w: (-freq.get(w, 0), w))
    own = [w for w in own if (len(w) > 1 or ko) and can(keys_of(w)) and (code != "ar" or typed_ok(en, w, keys_of))]
    eng = sorted((w for w in enf if w.isascii() and w.isalpha() and len(w) > 1), key=lambda w: (-enf[w], w))
    res = {"code": code, "own words": len(own), "English words": len(eng)}

    def test(name, words, fr, make):
        bad, wbad, wall = [], 0.0, 0.0
        for w in words:
            k, other, want = make(w)
            z = 10 ** fr.get(w, 0)
            wall += z
            got = typed(k, other)
            if got != want:
                bad.append((w, got))
                wbad += z
        res[name] = {"n": len(words), "wrong": len(bad), "weighted": round(100 * (1 - wbad / wall), 3), "examples": bad[:8]}
    if not article:
        test("kept: own words", own, freq, lambda w: (keys_of(w), True, w))
        test("kept: English words", eng, enf, lambda w: (w, False, w))
        n = 0
        bad = []
        for f in SIGNS:
            for w in eng:
                n += 1
                got = typed(f % w, False)
                if got != f % w:
                    bad.append((f % w, got))
        res["kept: English with signs"] = {"n": n, "wrong": len(bad), "examples": bad[:8]}
        rnd = random.Random(7)
        phr = ["".join(rnd.sample(own, rnd.randint(2, 4))) for _ in range(20000)] if code == "th" else \
            [" ".join(rnd.sample(own[:20000], rnd.randint(2, 4))) for _ in range(5000)]
        bad = [(p, g) for p in phr for g in [typed(keys_of(p), True)] if g != p]
        res["kept: phrases"] = {"n": len(phr), "wrong": len(bad), "examples": bad[:8]}
        test("fixed: own words", own, freq, lambda w: (keys_of(w), False, w))
        test("fixed: English words", eng, enf, lambda w: (w, True, w))
        rows = "qwertyuiop asdfghjkl zxcvbnm".split()                   # one key slipped: must not turn into another language
        slips, src = [], [w for w in eng[:20000] if len(w) > 3]
        while len(slips) < 15000:
            w = rnd.choice(src)
            i = rnd.randrange(len(w))
            row = next(r for r in rows if w[i] in r) if w[i].islower() else ""
            j = row.find(w[i]) + rnd.choice((-1, 1))
            if row and 0 <= j < len(row):
                t = w[:i] + row[j] + w[i + 1:]
                if t not in enf:
                    slips.append(t)
        bad = [(t, g) for t in slips for g in [typed(t, False)] if g != t]
        res["kept: English with a slip"] = {"n": len(slips), "wrong": len(bad), "examples": bad[:8]}

    def short(name):
        with open(os.path.join(HERE, "texts", name), encoding="utf-8") as f:
            return list(dict.fromkeys(f.read().split()))

    def same(name, texts, other):                                      # typed right: must stay
        bad = [(t, g) for t in texts for g in [typed(keys_of(t) if other else t, other)] if g != t]
        res[name] = {"n": len(texts), "wrong": len(bad), "examples": bad[:12]}
    if not article:
        terms = short("short_en.txt")
        same("kept: English special terms", terms + [w.upper() for w in terms] + [w + c for w in terms for c in ".,?"], False)
        if code == "th":
            terms = [w for w in short("short_th.txt") if can(keys_of(w))]
            same("kept: Thai short forms, alone", terms, True)
            same("kept: Thai short forms, in a sentence", ["ถาม " + w for w in terms], True)
            letters, slips = "กขคงจชดตถทนบปผพฟมยรลวสหอ่้ิีัาเแ", []
            src = [w for w in own if len(w) > 3]
            while len(slips) < 10000:
                w = "".join(rnd.sample(src, rnd.choice((1, 1, 2, 3))))
                i = rnd.randrange(len(w))
                t = w[:i] + rnd.choice(letters) + w[i + 1:]
                if t != w and can(keys_of(t)) and not ok.th_covered(t):
                    slips.append(t)
            same("kept: Thai with a slip", slips, True)

    def lines(name):
        with open(os.path.join(HERE, "texts", name), encoding="utf-8") as f:
            return [x for x in f.read().split("\n") if x]

    def text(t, other, switch):
        """the person means t; every word is typed on the keys of its language; switch=False: never changes the keyboard"""
        OUT.clear()
        st["thai"], ok.S.buf, ok.S.lay, ok.S.last_auto, ok.S.force_thai = other, "", "", "", False
        for tok in re.findall(r"\S+|\s+", t):
            mine = any(en.has_thai(c) for c in tok)
            for part in ([tok] if mine and all(en.has_thai(c) or c in sign for c in tok) else re.findall("[\u0e00-\u0e7f]+|[^\u0e00-\u0e7f]+", tok)):
                is_own = any(en.has_thai(c) for c in part)
                if switch and not part.isspace():
                    st["thai"] = is_own
                for c in part:
                    k = (ok.T2E.get(c) or sign.get(c, c)) if is_own else c
                    k = " " if k in "\n\t" else k
                    if k not in sim.VK and k not in sim.SHIFTED:
                        OUT.append(c)
                        ok.S.buf = ok.S.lay = ""
                        continue
                    was, down = st["thai"], ok.down
                    if k in sim.SHIFTED:
                        ok.down = lambda v: v in (0x10, 0xA0)
                    blocked = ok.on_keydown(sim.VK[sim.SHIFTED.get(k, k)], False)
                    ok.down = down
                    if not blocked:
                        OUT.extend(ok.E2T.get(k, k) if was else k)
        return "".join(OUT)

    def count(name, ls, other, switch):
        n, bad = 0, []
        for t in ls:
            a, b = t.split(), text(t + " ", other, switch).split()
            n += len(a)
            bad += [(x, y) for x, y in zip(a, b) if x != y] if len(a) == len(b) else [(t, " ".join(b))]
        res[name] = {"n": n, "wrong": len(bad), "examples": bad[:12]}
    if article:
        with open(article, encoding="utf-8") as f:
            t = [re.sub(r"\s+", " ", f.read()).strip()]
        count("kept: article", t, True, True)
        count("fixed: article, never switches", t, True, False)
    else:
        count("kept: English sentences and chat", lines("en.txt"), False, True)
        count("kept: code, addresses, names", lines("code.txt"), False, True)
        if code == "th":
            count("kept: Thai sentences", lines("th.txt"), True, True)
            count("kept: Thai and English together", lines("mixed.txt"), True, True)
            count("fixed: Thai sentences", lines("th.txt"), False, False)
            count("fixed: Thai and English, never switches", lines("mixed.txt"), True, False)
    print("JSON" + json.dumps(res, ensure_ascii=False))


def typed_ok(en, w, keys_of):
    return en.PAIR["now"].convert(keys_of(w)) == w                      # Arabic: some letter pairs have a key of their own


def words(path):
    """each line typed on the right keyboard, then on the wrong one"""
    sys.argv = [sys.argv[0], ROOT]
    sys.path.insert(0, HERE)
    import sim
    import ohkey_engine as en
    for name in ("eng", "pair_words", "ignore", "always"):
        if hasattr(sim.ok.S, name):
            setattr(sim.ok.S, name, set())
    sim.ok.S.learn = False
    en.set_pair("")
    with open(path, encoding="utf-8-sig") as f:
        todo = sorted({x.strip() for x in f if re.fullmatch("[\u0e01-\u0e4e]+(?: [\u0e01-\u0e4e]+)*", x.strip()) and len(x.strip()) > 1})
    for name, right in (("kept", True), ("fixed", False)):
        bad = [(w, g) for w in todo for g in [sim.run("".join(en.T2E.get(c, c) for c in w) + " ", right)[:-1]] if g != w]
        print("%s: %d of %d wrong, %d of them longer than 3 letters  %s" % (name, len(bad), len(todo), sum(len(w) > 3 for w, _ in bad), bad[:40]))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if "--words" in a:
        words(a[a.index("--words") + 1])
        sys.exit()
    if "--one" in a:
        one(a[1], a[3] if len(a) > 3 else "")
        sys.exit()
    art = a[a.index("--article") + 1] if "--article" in a else ""
    todo = [x for x in a if x in LANGS] or LANGS
    run = [subprocess.Popen([sys.executable, __file__, "--one", c] + (["--article", art] if art else []), stdout=subprocess.PIPE, encoding="utf-8")
           for c in todo]
    out = [json.loads(next(x for x in p.communicate()[0].split("\n") if x.startswith("JSON"))[4:]) for p in run]
    for r in out:
        print("==", r.pop("code"), "|", r.pop("own words"), "own words,", r.pop("English words"), "English words")
        for k, v in r.items():
            print("  %-42s %7d of %7d wrong%s  %s" % (k, v["wrong"], v["n"], "  (weighted %.2f%% right)" % v["weighted"] if "weighted" in v else "",
                                                       v["examples"][:6]))
