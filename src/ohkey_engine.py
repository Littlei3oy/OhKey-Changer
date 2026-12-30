"""Oh!Key engine: Kedmanee <-> US key map, Thai spelling rules, word-frequency and the decision
whether a word was typed in the wrong layout. Rules are in PRINCIPLES.md; tests/eval.py checks them."""
import re
import sys
from bisect import bisect_left
from ohkey_core import S, BASE, os


def _list(name):
    """a word list from dict/ (one per line, # = comment)"""
    try:
        with open(os.path.join(BASE, "dict", name), encoding="utf-8") as f:
            return {l.strip() for l in f if l.strip() and not l.startswith("#")}
    except OSError as e:                      # a missing dictionary makes fixes worse: say so in error.txt
        sys.stderr.write(f"word list dict/{name} not loaded: {e}\n")
        return set()

# ---------------- key map: US QWERTY <-> Thai Kedmanee ----------------
ENG = "`1234567890-=qwertyuiop[]\\asdfghjkl;'zxcvbnm,./~!@#$%^&*()_+QWERTYUIOP{}|ASDFGHJKL:\"ZXCVBNM<>?"
THA = "_ๅ/-ภถุึคตจขชๆไำพะัีรนยบลฃฟหกดเ้่าสวงผปแอิืทมใฝ%+๑๒๓๔ู฿๕๖๗๘๙๐\"ฎฑธํ๊ณฯญฐ,ฅฤฆฏโฌ็๋ษศซ.()ฉฮฺ์?ฒฬฦ"
assert len(ENG) == len(THA)
E2T = dict(zip(ENG, THA))
T2E = {t: e for e, t in E2T.items() if "฀" <= t <= "๿"}
THAI_MAPS = dict(E2T), dict(T2E)
ALL_BACK = {t: e for e, t in reversed(list(E2T.items()))}      # every key, signs too
PAIR = {"now": None}                                 # None = Thai <-> English; else an ohkey_pairs.Pair


def set_pair(code, real=None):
    """use another language pair ("" = Thai). real = the key map read from Windows"""
    import ohkey_pairs
    if (PAIR["now"].code if PAIR["now"] else "") == code:
        return
    p = ohkey_pairs.Pair(code, real, en_zipf, lambda w: _freq(code).get(w, 0.0)) if code else None
    for old, new in zip((E2T, T2E), (p.e2t, p.t2e) if p else THAI_MAPS):
        old.clear()
        old.update(new)
    PAIR["now"] = p


def has_thai(s):
    """has letters of the other language: Thai, or the one of the chosen pair"""
    if PAIR["now"]:
        return PAIR["now"].is_other(s)
    return any("฀" <= c <= "๿" for c in s)


DIGIT_ROW = {"ๅ": "1", "/": "2", "-": "3", "ภ": "4", "ถ": "5", "ุ": "6", "ึ": "7", "ค": "8", "ต": "9", "จ": "0"}


SIGN_ROW = {"ม": ",", "ใ": ".", "ซ": ":", "ข": "-", "ฝ": "/", "ำ": "e", "๔": "%", ",": ",", ".": "."}
NUMBER = re.compile(r"\d{1,3}(?:,\d{3})+(?:\.\d+)?%?|\d+\.\d+%?|\d+(?:\.\d+)?e-?\d+|\d{1,2}[:.]\d\d(?:-\d{1,2}[:.]\d\d)?|\d+(?:-\d+)+|\d+/\d+|\d+%|\d{1,4}([-/])\d{1,2}\1\d{1,4}|\d{3,}%?|\d+(?:\.\d+){2,3}")


def used_end(s):
    """the text is Thai words and ends in one that people use (คำสำคัญ), not a word with one key wrong (สะอึ + ซ)"""
    return len(s) > 3 and th_covered(s) and any(th_zipf(s[i:]) >= 3.5 for i in range(max(0, len(s) - 12), len(s) - 2))


def thai_underscore(s):
    """สถานะ_รอ typed on the Thai keyboard comes out as สถานะ๘รอ: the Thai digit 8 never stands between two Thai words"""
    x = s.split("๘")
    return len(x) > 1 and all(len(a) > 1 and not a.isascii() and th_covered(a) for a in x)


def inner_english(w):
    """Thai, English and Thai again, all typed on the Thai keyboard with no space (เปิดfileแล้ว). Returns the whole word with only
    the English part changed, or "". Only when that part is no possible Thai, and its keys follow each other as in English"""
    if len(w) < 7 or thai_valid(w) or th_covered(w):
        return ""
    best = None
    for i in range(0, len(w) - 4):
        if i and (i < 2 or not th_covered(w[:i])):
            continue
        for j in range(i + 3, len(w) - 1):
            x = convert(w[i:j])
            if not re.fullmatch("[A-Za-z]{3,}", x) or not en_known(x) or en_zipf(x) < 4.0 or x[1:] != x[1:].lower() or thai_valid(w[i:j]) or not th_covered(w[j:]):
                continue
            score = looks_thai(x.lower()) - (6 if en_known(x) else 0) + 3 * (th_pieces(w[:i]) + th_pieces(w[j:]))
            if looks_thai(x.lower()) - (6 if en_known(x) else 0) < (-6 if len(x) > 3 else -9) and (best is None or score < best[0]):
                best = (score, i, j, x)
    return w[:best[1]] + best[3] + w[best[2]:] if best else ""


def thai_number(s):
    """a number typed on the Thai layout: ๅ/มภคจ = 12,480. The keys 2 and 3 type / and - there, so the whole has to be read as
    one number, or 2 and 3 come out wrong (v4.22). "" = not a number"""
    if s in ("-/", "/-"):
        return "32" if s == "-/" else "23"
    if len(s) > 1 and s[-1] == "ใ" and all(c in DIGIT_ROW for c in s[:-1]) and s not in S.th_dict:
        return "".join(DIGIT_ROW[c] for c in s[:-1]) + "."                   # -ใ = 3. at the start of a list; no Thai word ends in ใ
    if len(s) < 3 or not all(c in DIGIT_ROW or c in SIGN_ROW for c in s) or s in S.th_dict or not any("฀" <= c <= "๿" for c in s):
        return ""
    n = "".join(DIGIT_ROW.get(c) or SIGN_ROW[c] for c in s)
    return n if NUMBER.fullmatch(n) else ""


def convert(s):
    if PAIR["now"]:
        return PAIR["now"].convert(s)
    n = thai_number(s)
    if n:
        return n
    if s[:1] == "." and len(s) >= 4 and has_thai(s) and not th_covered(s.strip(".")):          # "not" typed on the Thai layout: .ืนะ.
        inner = "".join(T2E.get(c, c) for c in s.strip("."))
        if en_like(inner) or en_joined(inner):
            return '"' + inner + ('"' if s[-1] == "." else "")
    if len(s) >= 3 and (s[-1] == "ฦ" and th_covered(s[:-1]) or s[-1] == "ซ" and used_end(s[:-1])) and not th_covered(s):     # ไม่? and คำสำคัญ: with the ? and : keys of
        return s[:-1] + ("?" if s[-1] == "ฦ" else ":")          # the English layout; no unknown Thai word ends in ฦ or ซ
    if len(s) >= 3 and s[-1] in "?!:" and not has_thai(s):      # Thai word + sign, both typed on the English layout: the sign stays
        t = "".join(E2T.get(c, c) for c in s.rstrip("?!:"))
        if thai_valid(t) and th_covered(t):
            return t + s[len(t):]
    if thai_underscore(s):
        return s.replace("๘", "_")
    if has_thai(s) and len(s) >= 4 and any(c in '()"?,' for c in s):  # Word, Zoom, XLM-RoBERTa: some capitals are signs there
        full = "".join(ALL_BACK.get(c, c) for c in s)
        if clear_name(full) or (full.isalpha() and en_known(full) and (full.istitle() or full.isupper())):
            return full
    if s[:1] == "๖" or s[-1:] == "๗":                                # (วันละครั้ง): brackets of the English layout around Thai
        inner = s[s[0] == "๖":len(s) - (s[-1] == "๗")]
        if len(inner) >= 2 and has_thai(inner) and not set(inner) & set("๐๑๒๓๔๕๖๗๘๙") and th_covered(inner):
            return ("(" if s[0] == "๖" else "") + inner + (")" if s[-1] == "๗" else "")
    if len(s) >= 2 and has_thai(s) and all(c in DIGIT_ROW or c in ".," for c in s):
        return "".join(DIGIT_ROW.get(c, c) for c in s)        # /ค -> 28 (number keys on the Thai layout)
    nt = sum("฀" <= c <= "๿" for c in s)
    nl = sum(c.isascii() and c.isalpha() for c in s)
    if nt and nt >= nl:
        return "".join(T2E.get(c, c) for c in s)
    return "".join(E2T.get(c, c) for c in s)


LEAD = set("ะัำิีึืุู็่้๊๋์ํฺๆฯๅ")     # cannot start a word
VOW = set("ัิีึืุูํฺ็")                  # above/below vowels
TONE = set("่้๊๋์")
PRE = set("เแโใไ")                      # leading vowels


def is_cons(c):
    return "ก" <= c <= "ฮ"


def thai_valid(t):
    """is this a possible Thai letter order? (rules, not a dictionary)"""
    if not t or t[0] in LEAD or t[-1] in PRE:
        return False
    prev = ""
    for c in t:
        if "๐" <= c <= "๙" or c == "฿":
            return False
        if prev:
            if prev in PRE and not is_cons(c):
                return False
            if c in VOW and not is_cons(prev):
                return False
            if c in TONE and not (is_cons(prev) or prev in VOW):
                return False
            if c in "ะำ" and not (is_cons(prev) or prev in TONE or (c == "ะ" and prev == "า")):
                return False                          # เกาะ, เปาะ: า + ะ is a real vowel form
        prev = c
    i = t.find("ฯ")                                   # ไปยาลน้อย: only after a real word (กรุงเทพฯ, ฯลฯ)
    while i != -1:
        if (i < 2 and t[:3] != "ฯลฯ") or t[i - 1] in "ฤฦ" or (i + 1 < len(t) and t[i + 1] not in "ล "):
            return False
        i = t.find("ฯ", i + 1)
    return True


def th_covered(t):
    """can this Thai text be split completely into dictionary words? (Thai has no spaces between words)"""
    if not S.th_dict or not t:
        return False
    n = len(t)
    ok = [True] + [False] * n
    for i in range(n):
        if ok[i]:
            for j in range(i + 1, min(n, i + S.th_maxlen) + 1):
                if (j - i >= 2 or t[i] in "ณฯ") and t[i:j] in S.th_dict:   # 1-letter "words" make noise pass
                    ok[j] = True
    return ok[n]


def _has_prefix(sorted_words, p):
    i = bisect_left(sorted_words, p)
    return i < len(sorted_words) and sorted_words[i].startswith(p)


def en_prefix_ok(w):
    """could this still become an English word?"""
    return _has_prefix(S.en_sorted, w.lower())


def th_prefix_ok(t):
    """could this still become Thai text? (dictionary words + the start of one more word)"""
    if not S.th_sorted:
        return True
    n = len(t)
    ok = [True] + [False] * n
    for i in range(n):
        if ok[i]:
            if _has_prefix(S.th_sorted, t[i:]):
                return True
            for j in range(i + 2, min(n, i + S.th_maxlen) + 1):
                if t[i:j] in S.th_dict:
                    ok[j] = True
    return ok[n]


def risky_english(w, conv):
    """English-layout text that must not become Thai unless it is clearly a Thai word"""
    if re.search(r"(.)\1\1", w) and not (thai_valid(conv) and th_covered(conv)):   # kkkk, zzz, hmmm - repeated keys
        return "repeat"                                   # (but เออออ / ไอออน are real Thai words)
    if re.search(r"[\x00-\x2d\x2f-\x7f]", conv):          # r2d2 -> พ/ก/ : result is not all Thai (dots ok: ส.ก.)
        return "not-all-thai"
    if re.fullmatch(r"[A-Z][a-z]+", w) and conv not in S.th_dict and not (len(w) >= 7 and thai_valid(conv) and th_covered(conv) and th_pieces(conv) <= 2) \
            and not (len(w) >= 5 and w[0] in "CF" and thai_valid(conv) and th_covered(conv) and looks_thai(w) > (-3.0 if w[0] == "C" else 0.5)):   # ฉันรัก, ฉากหนี
        # Siriporn: looks like a name
        return "name-like"
    if w.lower() in KEY_RUNS:
        return "key-run"
    return ""


KEY_RUNS = _list("key_runs.txt")


def ignored(w):
    """learned / ignore list - also blocks fixing while a learned word is still being typed"""
    lw = w.lower()
    return lw in S.ignore or any(x.startswith(lw) for x in S.ignore) if len(lw) >= 3 else lw in S.ignore


EN_START = re.compile(r"[aeiouy]|.[aeiouy]|bl|br|ch|cl|cr|dr|fl|fr|gl|gr|kn|ph|pl|pr|sc|sh|sk|sl|sm|sn|sp|st|sw|th|tr|tw|wh|wr")


def thai_run(w):
    """Thai typed on with no space that reads as Thai: a possible Thai letter order, 6+ letters, with a real
    Thai word of 3+ letters in it. Never turned into English, whole or in part, while typing or on Space -
    even when a piece of it (a name, slang, a typo) is not in the dictionary (PRINCIPLES 3.6, v3.73).
    English typed on the Thai layout almost never reads like this (ฟำกำ... has no 3-letter Thai word)."""
    if len(w) < 6 or not has_thai(w) or not thai_valid(w) or not S.th_dict:
        return False
    c = convert(w)                                    # แสฟีกำ = claude: a common English word and not Thai words
    if len(c) >= 7 and en_known(c) and not th_covered(w):
        return False                                  # ฟพิระพฟพั = arbitrary: seven letters do not spell an English word by chance
    if en_known(c) and en_zipf(c) >= 3.0 and not any(
            w[i:j] in S.th_dict for i in range(len(w)) for j in range(i + 4, len(w) + 1)):
        return False                                  # only 2-3 letter scraps of Thai (แส ฟีก กำ): English wins
    for k in range(2, len(w) - 2):                    # ส่ง + email: the English part alone is impossible Thai
        suf = w[k:]                                   # (ำทฟรส) -> a real mixed word, not a Thai run
        c = convert(suf)
        if th_covered(w[:k]) and en_known(c) and (not thai_valid(suf) or (len(c) >= 5 and en_zipf(c) >= 3.0)):
            return False
    for i in range(len(w)):
        for j in range(min(len(w), i + S.th_maxlen), i + 2, -1):
            if w[i:j] in S.th_dict:
                return True
    return False


def short_thai_then_english(w, at_space=False):
    """ฟอcamera case: 1-2 Thai letters, then an English word = one English word typed on the Thai layout
    (avcamera), not a Thai word + an English word. True = fix the WHOLE word."""
    for k in (1, 2):
        suf = convert(w[k:])
        if k == 2 and w[:2] in S.th_dict and not EN_START.match(convert(w[:2]).lower()):
            continue                                  # กดlogin: กด is Thai and "df" can't start an English word
        if len(suf) >= 3 and re.fullmatch(r"[A-Za-z]+", suf) and re.fullmatch(r"[A-Za-z]+", convert(w[:k])):
            if en_known(suf) if at_space else en_prefix_ok(suf):
                return True
    return False


HELD = re.compile(r"(.)\1{3,}")                     # the same key 4+ times in a row


# what is left to type when finishing a letter already on screen: a vowel above/below, then maybe a tone mark
# (ี้ ั่ ู้ ่) - never an English word typed on the Thai layout (by = ิั, he = ้ำ: not Thai orders)
MARKS_TAIL = re.compile(r"[\u0e31\u0e34-\u0e39]?[\u0e48-\u0e4b]|[\u0e31\u0e34-\u0e39\u0e47\u0e4c]")


PUNCT_WORD = re.compile(r"""["'(\[]*([A-Za-z]+(?:['-][A-Za-z]+)*)[.,!?:;'")\]]+""")


def en_punct(w, conv):
    """an English word with signs around it (do? first: "it"): on the Thai layout those signs are letters, so it can look like
    the start of Thai (do? = กนฦ). It stays, unless the keys are a Thai word as they are (mew, = ทำไม). v4.22"""
    m = PUNCT_WORD.fullmatch(w)
    return bool(m) and len(m.group(1)) > 1 and (en_known(m.group(1)) or en_known(m.group(1).split("'")[0]) and "'" in m.group(1)) and (conv not in S.th_dict or w[-1] in ",.?!" and en_zipf(m.group(1)) >= max(4.5, th_zipf(conv)))     # ok, is not นาม


JOINED = re.compile(r"""["'(\[]*([A-Za-z0-9]+(?:[-/._:+&=][A-Za-z0-9]+)+)[.,!?:;'")\]]*""")


def en_joined(w, typing=False):
    """English words joined by signs: bag-of-words, feature/login, localhost:8080, run.sh. On the Thai layout - / . : are common
    letters, so the second half often reads as Thai. typing=True: the last part may still be unfinished"""
    if re.fullmatch(r"[A-Za-z][\w.-]+:\d{0,5}(?:/[\w./-]*)?", w) and not re.fullmatch(r"[A-Za-z]{1,2}:\d*", w):       # localhost:8080
        return True
    m = JOINED.fullmatch(w) or (typing and JOINED.fullmatch(w + "x") if w[-1:] in "-/._:+&=" else None)
    if not m:
        return False
    parts = re.split(r"[-/._:+&=]", m.group(1))
    last = parts.pop() if typing else ""
    known = [x for x in parts if len(x) >= 2 and en_known(x)]
    t = convert(w)
    if not has_thai(w) and thai_valid(t) and (th_covered(t) or typing and th_prefix_ok(t)) \
            and min([en_zipf(x) for x in parts if x and not x.isdigit()] or [0]) < 4.0:
        return False                                  # lug-up; = สีเขียว: Thai words, and "lug-up" is hardly English
    if not typing and len(parts) > 1 and len(known) == len(parts) and all(en_zipf(x) >= 5.5 for x in parts):              # so-so, up-to
        return True
    if "=" in w and re.fullmatch(r"[a-z]{2,8}=[\w./-]*", w) and en_known(w.split("=")[0]):       # if=a, size=20
        return True
    rest = [x for x in parts if x not in known and not x.isdigit() and not (len(x) <= 3 and (x.isupper() or x[0].isdigit() or x[-1].isdigit()))
            and not (len(x) >= 2 and (x.isupper() or CAMEL.fullmatch(x)))
            and not (x is parts[-1] and x.lower() in FILE_EXT)]
    if rest or not any(len(x) >= 3 and (x in known or CAMEL.fullmatch(x)) for x in parts):
        return False
    return not typing or not last or last == "x" or last.isdigit() or en_prefix_ok(last) or en_known(last)


CODE_NAME = re.compile(r"[A-Z]{1,5}-?[0-9]{1,4}[A-Za-z]?")                        # A100, F1, RTX-4090, H2O is left to the person
CAMEL = re.compile(r"[A-Z]+[a-z]+(?:[A-Z]+[a-z]*)+")                              # PyThaiNLP: capitals inside


SNAKE = re.compile(r"[A-Za-z][A-Za-z0-9]*(?:_[A-Za-z0-9]+)+")                        # user_id, MAX_LEN: _ is a Thai digit on the Thai layout
UNITS = {"mb", "lb", "cm", "mm", "ml", "km", "kg", "pt", "id", "cc", "cl"}           # after a number


NAME_NUMBER = re.compile(r"([A-Za-z]{2,})([0-9]+)[A-Za-z]{0,3}[0-9]{0,4}|([0-9]+)([A-Za-z]{4,})")


def code_name(w):
    """a code (A100, RTX-4090) or a user name with a number (Daniel800v, player123, 99daniel): stays as typed (v4.27).
    8 9 0 6 7 are Thai letters too (ค ต จ ุ ึ), so a word that is Thai in the dictionary is not a name (dit0kp = กระจาย)"""
    if CODE_NAME.fullmatch(w):
        return True
    m = NAME_NUMBER.fullmatch(w)
    if not m:
        return False
    name, digits = m[1] or m[4], m[2] or m[3]
    if len(name) >= 4 and en_known(name):
        return True
    conv = convert(w)
    if th_covered(conv):
        return False
    return len(digits) >= 3 or en_known(name) and len(name) == 3 or len(name) >= 4 and not thai_valid(conv)


def clear_name(w):
    """a name with capitals inside, alone or joined: WangchanBERTa, XLM-RoBERTa"""
    if SNAKE.fullmatch(w):
        return True
    dots = w.split(".")                               # self.user_id, cfg.max_len
    if len(dots) > 1 and any(SNAKE.fullmatch(x) for x in dots) and all(SNAKE.fullmatch(x) or re.fullmatch("[a-z]{2,8}", x) for x in dots):
        return True
    parts = w.split("-")
    bits = re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+|.", w)        # isValidEmail, file_name, MAX_RETRIES: known words, joined
    words = [b for b in bits if b != "_"]
    if len(words) >= 2 and "".join(bits) == w and all(b.isdigit() or len(b) >= 2 and en_known(b) for b in words) and re.fullmatch(r"\w+", w) \
            and any(len(b) >= 4 and en_known(b) for b in words) and (w.lower() != w or "_" in w):
        return True
    return any(CAMEL.fullmatch(x) and len(x) >= 5 for x in parts) and all(CAMEL.fullmatch(x) or x.isupper() or en_known(x) for x in parts)


def odd_case(w):
    """capitals no one types: duD, iNFo, dpiI. HELLO, Hello and hELLO (Caps Lock) are fine"""
    return not (w[1:].islower() or w.isupper() or w[1:].isupper() or CAMEL.fullmatch(w))


def meant_english(conv):
    """keys pressed on the Thai layout that spell clear English with signs: (training "not" F1-score"""
    m = PUNCT_WORD.fullmatch(conv + ".")
    if m and conv[-1:].isalpha() and len(m.group(1)) >= 3 and en_like(m.group(1)):
        return True
    m = PUNCT_WORD.fullmatch(conv)
    return bool(m) and len(m.group(1)) >= 3 and en_like(m.group(1)) or en_joined(conv)


KEY_MODEL = {}


def looks_thai(w):
    """letters typed on the English layout: do the keys follow each other as in Thai (+) or as in English (-)? An English word with one
    key wrong (despide, realky) is in no list, but it still looks like English. dict/key_model.txt, tests/make_key_model.py. v4.22"""
    if not KEY_MODEL:
        KEY_MODEL[""] = 0.0
        try:
            with open(os.path.join(BASE, "dict", "key_model.txt"), encoding="utf-8") as f:
                KEY_MODEL.update((a, float(b)) for a, b in (x.rstrip("\n").split("\t") for x in f if "\t" in x))
        except (OSError, ValueError) as e:
            sys.stderr.write(f"dict/key_model.txt not loaded: {e}\n")
    if len(KEY_MODEL) < 2:
        return 9.0
    k = "^^" + (w[0].lower() + w[1:] if w[1:].islower() else w)
    return sum(KEY_MODEL.get(k[i - 2:i + 1], KEY_MODEL.get(k[i - 2:i], 0.0)) for i in range(2, len(k)))


def live_check(w):
    """fix while typing: True only when the word clearly cannot be the layout it is typed in"""
    if not S.live or HELD.search(w) or len(set(w)) == 1 or ignored(w) or any(c in w for c in "@:\\") or re.fullmatch(r"[\d.,/\-+%]+", w):
        return False, ""
    conv = convert(w)
    if w.lower() in getattr(S, "always", ()):
        return True, conv
    if MARKS_TAIL.fullmatch(w):
        return False, ""                               # only vowel / tone marks (ี้): typed inside a word that is on
                                                       # screen already (after a click) - they finish that letter
    if has_thai(w):
        typing = w.rstrip("".join(PRE))                        # เ แ โ ใ ไ at the end: the next letter is on its way
        if thai_run(w) or (len(typing) >= 3 and thai_valid(typing) and not en_known(conv)):
            return False, ""                           # reads as Thai: decide on Space, never cut it while typing
        if th_prefix_ok(w) or th_zipf(w) > 0:          # a Thai word people use (หนะ): decide on Space, not now
            return False, ""
        if len(w) >= 5 and re.fullmatch(r"[A-Za-z]+", conv) and looks_thai(conv.lower()) < -1.0 and short_thai_then_english(w):
            return True, "live:short-thai+english"
        if len(w) >= 3 or w[0] in LEAD:
            if re.fullmatch(r"[A-Za-z]+", conv) and en_prefix_ok(conv) and conv[1:] in (conv[1:].lower(), conv[1:].upper()) \
                    and (len(conv) < 3 or looks_thai(conv.lower()) < -1.0):        # else a Thai word with a key wrong: wait for Space
                return True, "live:en-prefix"
        return False, ""
    if not re.fullmatch(r"[A-Za-z0-9;,./\[\]'=\-:<>{}|\"?_+()^&*%$#!~]+", w) or en_prefix_ok(w):   # whole word incl. digits/symbols (5hk is not English)
        return False, ""
    if re.fullmatch(r"[A-Za-z]+", w) and len(w) < 4:
        return False, ""                     # short plain letters: wait for more
    if w.lower() in EN_WINS:
        return False, ""                     # listed English word (pdmo): never turned into Thai while typing
    if risky_english(w, conv) or en_punct(w, conv) or code_name(w) or en_joined(w, typing=True):
        return False, ""
    if w.lower() in S.en_terms or len(w) == 3 and w.isalpha() and w != "sou" and en_zipf(w) >= SHORT_FORM:
        return False, ""
    if w[-1] in ".?!:," and w[:-1].isalpha() and (w[-1] in ".?!" or looks_thai(w[:-1]) < LOOKS["live"]):
        return False, ""                               # a sign or a Thai letter? the next key tells
    if w.isalpha() and looks_thai(w) < LOOKS["live"]:
        return False, ""                               # could be English with a key wrong: decide on Space
    if len(w) >= 3 and thai_valid(conv) and th_prefix_ok(conv):
        return True, "live:th-prefix"
    return False, ""


# Common English words that also spell a rare Thai word on the Thai layout (if = รด, it = ระ ...).
# Typed on the Thai layout + Space, the English word wins. Common Thai words (me = ทำ, sk = หา) are NOT here.
EN_WINS = _list("en_wins.txt")
FILE_EXT = _list("file_ext.txt")

THAI_KEYS = set(";,./'[]-=\\0123456789:<>{}|")   # keys that type Thai letters but are rare inside English words


def thai_tail(suf, en):
    """the end of a Thai run that is itself a used Thai word, at least as common as the English
    reading (ประชุมหนะ: หนะ 2.8 vs sot 2.7), stays Thai: continuous Thai must never get an English
    word stuck on its end. Also Thai when it reads as Thai and the English word is rare (no space
    before it: the person was most likely still typing Thai). กดlogin still splits (สนเรื is not Thai)."""
    zt, ze = th_zipf(suf), en_zipf(en)
    if zt > 0 and zt >= ze:
        return True
    return thai_valid(suf) and 0 < ze < 3.0          # reads as Thai and the English word is rare: not sure -> Thai


def split_point(w, at_space=False):
    """Two languages with no space between them (hello,yof^ = hello + มันดู): return k so that
    w[:k] stays as typed and only w[k:] is fixed; 0 = no split. Strict, because a wrong split breaks a word."""
    check = decide if at_space else live_check
    if has_thai(w):                                   # Thai first, then English typed on the Thai layout
        if thai_run(w):
            return 0                                  # reads as Thai: never cut an English word off it
        if th_covered(w) or (not at_space and th_prefix_ok(w)):
            return 0                                  # it is (or can still become) real Thai: never split
        c = convert(w)
        if clear_name(c) or thai_underscore(w):
            return 0                                  # file_name, loadMoreItems: one name
        if re.fullmatch(r"[A-Za-z]+", c) and (en_compound(c) or (not at_space and en_compound(c, prefix=True))):
            return 0                                  # one English word (cooldown), not Thai + "own": fix it whole
        if not at_space:
            return 0                                  # while typing: wait for Space (Thai+English in one word is rare)
        slip = c.isalpha() and looks_thai(c.lower()) < 0            # the whole could be one English word with a key wrong:
        # then only after a Thai word people really use (กดlogin, not เพรีping)
        for k in range(2, len(w) - 2):                # longest English part first: ลองcooldown = ลอง + cooldown,
            pre, suf = w[:k], w[k:]                   # never ลองแนนสก + own
            c = convert(suf)
            if slip and th_zipf(pre) < 3.0 or len(c) < 4 and (en_zipf(c) < 4.0 or c != c.lower() and c != c.upper() or th_zipf(pre) < 3.0 and not used_end(pre)):
                continue
            if has_thai(suf) and th_covered(pre) and re.fullmatch(r"[A-Za-z]+", c) and en_like(c) and not odd_case(c) and check(suf)[0] \
                    and not thai_tail(suf, c):
                return k
        for k in range(len(w) - 3, 1, -1):            # (old rule, for English parts not in the word list)
            pre, suf = w[:k], w[k:]
            c = convert(suf)
            if re.fullmatch(r"[A-Za-z]+", convert(w[k - 3:k] if k >= 3 else pre)) and en_compound(convert(w[max(0, k - 6):])):
                continue                              # this English part is only the end of a longer word
            if len(c) < 5 and not en_like(c) or len(c) < 4 and (en_zipf(c) < 4.0 or c != c.lower() and c != c.upper() or th_zipf(pre) < 3.0 and not used_end(pre)) or slip and th_zipf(pre) < 3.0:
                continue                              # โอ + ๊ยย: a slip, not an English word
            if odd_case(c) or not en_like(c) and not (c[1:].islower() and c.isalpha() and re.search("[aeiouy]", c.lower()) and looks_thai(c.lower()) < -6.0):
                continue                              # Thai with one key wrong (ระแื้น), not Thai + "itcnho"
            if has_thai(suf) and th_covered(pre) and check(suf)[0] and not thai_tail(suf, convert(suf)):
                return k
        return 0                                  # while typing: never split (Thai+English in one word is rare)
        for k in range(len(w) - 4, 2, -1):            # on Space only, and only when both halves are clear:
            pre, suf = w[:k], w[k:]                   # 3+ Thai letters of real words, 4+ letters of a known English word
            c = convert(suf)
            if has_thai(suf) and th_covered(pre) and th_pieces(pre) <= max(1, len(pre) // 4) \
                    and re.fullmatch(r"[A-Za-z]+", c) and en_known(c) and check(suf)[0]:
                return k
        return 0
    if en_prefix_ok(w):                               # still could be one English word: never split
        return 0
    whole = convert(w)
    if en_punct(w, whole) or code_name(w) or en_joined(w, typing=not at_space):
        return 0                                      # first: is not fi + a Thai word
    still_thai = thai_valid(whole) and (th_covered(whole) or (not at_space and th_prefix_ok(whole)))
    for k in range(len(w) - 2, 1, -1):                # Thai typed on English keys, THEN a real English word
        pre, suf = w[:k], w[k:]                       # w'test = ไง + test  -> returns -k (fix the first part)
        if still_thai:
            break                                     # the whole thing is (or can become) Thai: ปากแห... not ปา + dcs
        if not re.fullmatch(r"[A-Za-z]+", suf) or en_known(pre) or not re.search("[aeiouy]", suf, re.I):
            continue
        if len(suf) < 3 and w.isalpha() or not (en_known(suf) if at_space else (len(suf) >= 3 and en_prefix_ok(suf))):
            continue
        c = convert(pre)
        if pre.isalpha() and looks_thai(pre) < LOOKS["split"]:
            continue                                  # griuping is not เพรี + ping
        if (set(pre) & THAI_KEYS or c in S.th_dict) and not risky_english(pre, c) and thai_valid(c) and th_covered(c):
            return -k
    for k in range(len(w) - 4, 2, -1):                # English word, then Thai typed with letter keys only
        pre, suf = w[:k], w[k:]                       # testsojv = test + หน่อ  (no , ; ' [ to give it away)
        if not (re.fullmatch(r"[A-Za-z]+", pre) and en_known(pre)):
            continue
        if not re.fullmatch(r"[A-Za-z]+", suf) or en_prefix_ok(suf):
            continue                                  # the rest could still be English: leave it
        if en_zipf(pre) < 4.5 and looks_thai(w.lower()) < 0:
            continue                                  # stuoid: stupid with a key wrong, not stu + นรก
        c = convert(suf)
        if thai_valid(c) and th_pieces(c) == 1 and not risky_english(suf, c) and check(suf)[0]:
            return k
    fk = next((i for i, c in enumerate(w) if c in THAI_KEYS), -1)   # first Thai-only key
    if not at_space and (fk < 0 or len(w) - fk < 3):
        return 0                                      # while typing: wait for 3 keys after it, then decide
    best = None
    for k in range(len(w) - 3, 1, -1):                # English first, then Thai typed on the English layout
        if not at_space and k < fk - 3:
            break                                     # a Thai word starts at most 3 letters before that key
        pre, suf = w[:k], w[k:]
        if not re.fullmatch(r"[A-Za-z]+", pre):
            continue
        if not (en_known(pre) or not th_covered(convert(pre))):
            continue                                  # first part must look English, not Thai
        strong = bool(set(suf) & THAI_KEYS) or (at_space and len(pre) >= 3 and en_known(pre) and convert(suf) in S.th_dict)
        if not (strong and check(suf)[0]):
            continue
        score = (th_pieces(convert(suf)), not en_known(pre), -k)   # fewest Thai words, a real English word, longest
        if best is None or score < best[0]:
            best = (score, k)
    return best[1] if best else 0


def th_pieces(t):
    """fewest dictionary words that make up t (the last one may still be unfinished); 99 = not Thai"""
    n = len(t)
    INF = 99
    cost = [0] + [INF] * n
    best = INF
    for i in range(n):
        if cost[i] >= INF:
            continue
        if _has_prefix(S.th_sorted, t[i:]):
            best = min(best, cost[i] + 1)
        for j in range(i + 2, min(n, i + S.th_maxlen) + 1):
            if t[i:j] in S.th_dict:
                cost[j] = min(cost[j], cost[i] + 1)
    return min(best, cost[n])


def en_known(w):
    w = w.lower()
    return w in S.eng or w in S.en_dict or (w in S.en_terms and convert(w) not in S.th_dict)


def en_compound(w, prefix=False):
    """two English words joined (cooldown = cool + down, middleware = middle + ware); both parts 3+ letters.
    prefix=True: the second part may still be unfinished (cooldo -> cool + do...)"""
    w = w.lower()
    if len(w) < 6 or not w.isalpha():
        return False
    for i in range(3, len(w) - 2):
        a, b = w[:i], w[i:]
        if en_known(a) and (en_known(b) or (b.endswith("s") and en_known(b[:-1])) or (prefix and en_prefix_ok(b))):
            return True
    return False


def en_like(w):
    """a known English word, or two of them joined"""
    return en_known(w) or en_compound(w)


# the far more common reading wins - the way a search engine guesses a typo.
FREQ = {"on": True, "min": 4.0, "en_margin": 1.0, "th_margin": 1.2}   # tuned on the 4,000 most common words of each language
FREQ_TABLE = {"th": None, "en": None}


def _freq(code):
    if FREQ_TABLE.get(code) is None:
        t = {}
        try:
            with open(os.path.join(BASE, "dict", code + "_freq.txt"), encoding="utf-8") as f:
                for line in f:
                    if "\t" in line and not line.startswith("#"):
                        a, b = line.rstrip("\n").split("\t", 1)
                        t[a] = float(b)
        except OSError as e:
            sys.stderr.write(f"word frequency dict/{code}_freq.txt not loaded: {e}\n")
        FREQ_TABLE[code] = t
    return FREQ_TABLE[code]


def th_zipf(w):
    return _freq("th").get(w, 0.0)


def en_zipf(w):
    return _freq("en").get(w.lower(), 0.0)


SHORT_FORM = 2.5         # owner, 24 Dec 2026: what may be a special term is left alone (cfo, ivf, spf). PRINCIPLES 3.3 and 5
LOOKS = {"live": 4.5, "space": 2.0, "split": 4.0, "thai": 7.0, "thai+signs": 3.0, "english": -4.0}                              # tuned on English slips and unknown Thai (docs/BENCHMARK.md)
MODEL_CODE = re.compile(r"[a-z]\d{3,5}|[a-z]{2,4}\d{2,5}")   # a model or code: m751, mx103, gt7100 (not ทุจ = m60)


def decide(w):
    """(convert?, reason) for a finished word - checked when Space is pressed in Auto mode.
    Pure: looks only at the text and the word lists (the password check is done by the caller)."""
    if len(w) < 2 and not (PAIR["now"] and PAIR["now"].korean and "\uac00" <= w <= "\ud7a3") or w.lower() in S.ignore:
        return False, "short/ignored"
    if HELD.search(w):                                # wwwwww: a key held down (a game, not typing)
        return False, "held-key"
    if w.lower() in getattr(S, "always", ()):                 # you fixed this word by hand twice: fix it from now on
        return True, "learned-fix"
    if "://" in w or "@" in w or "\\" in w:
        return False, "url/email/path"
    if PAIR["now"]:                                   # another pair than Thai: ohkey_pairs.py
        conv = PAIR["now"].convert(w).lower()
        if w.lower() in S.pair_words or w.lower() in S.eng:
            return False, "my-words"
        if PAIR["now"].korean and PAIR["now"].real(w):    # before the Always-fix list, which is made for Thai: "so" = \ub0b4
            return False, "korean word"
        if conv in S.instant or conv in S.pair_words or conv in S.eng:
            return True, "my-words"
        if w.strip(".,?!:;").lower() in S.en_terms:
            return False, "short form"                # npv, tls, csv: could be a special term (PRINCIPLES 3.3)
        return PAIR["now"].decide(w)
    conv = convert(w)
    if has_thai(w):                                   # typed on Thai layout - meant English?
        if w in S.th_stay:
            return False, "stays Thai"                # แนท is a person, not com
        if w.replace(".", "") in S.th_short and conv.lower() not in EN_WINS and conv.lower() not in S.instant:
            return False, "thai short form"           # ศธ, ตค., ค.ค.: not LT, 98
        if re.search('.["?].', w) and all(len(x) > 1 and th_covered(x) for x in re.split('["?]', w)):
            return False, "thai-quote"                # two Thai pieces with a " between them, not domeWok
        if thai_underscore(w):
            return True, "underscore"
        if conv.lower() in S.instant and len(conv) >= 2:   # Always-fix list wins over Thai words: ok typed on Thai keys = นา
            return True, "instant"
        if conv.lower() in EN_WINS:                   # listed in dict/en_wins.txt: English wins (pdmo = ยกทน)
            return True, "en-wins"
        if FREQ["on"] and re.fullmatch(r"[a-z]+|[A-Z][a-z]+|[A-Z]{2,}", conv):
            zt, ze = th_zipf(w), en_zipf(conv)
            if ze >= FREQ["min"] and ze - zt >= FREQ["en_margin"]:   # if (6.5) vs รด (4.4): English by far
                return True, "freq: english more common"
        if w in S.th_dict:
            return False, "th-dict"
        if thai_number(w):
            return True, "number"
        if w[0] == "๖" and conv[:1] == "(" and has_thai(conv) or w[-1] == "๗" and conv[-1:] == ")" and has_thai(conv):
            return True, "brackets"
        if re.fullmatch(r"(?:[a-z]\.){2,}[a-z]", conv) and not thai_valid(w):
            return True, "dotted letters"             # a.b.c
        if clear_name(conv) and not th_covered(w) and (not thai_valid(w) or "_" in conv or len(conv) >= 8 and looks_thai(re.sub("[^A-Za-z]", "", conv).lower()) < LOOKS["english"]):    # not ธัญญา = TyPPk
            return True, "joined name"
        if any(c in w for c in '()"?,') and re.fullmatch(r"[A-Z][A-Za-z]+", conv) and en_known(conv):
            return True, "en-dict (capital)"
        if conv != w and conv[-1:] in ("?", ":") and w[-1] in "ฦซ" and has_thai(conv):
            return True, "question mark"
        if MODEL_CODE.fullmatch(conv) and not th_covered(w) and ("ๅ" in w or not thai_valid(w)):   # ทึถๅ = m751: letters + digits, no Thai word
            return True, "model-code"
        if thai_run(w):
            return False, "thai-run"
        en_ok = re.fullmatch(r"[A-Za-z]+(?:'[A-Za-z]+)?", conv) and en_like(conv) and not (thai_valid(w) and odd_case(conv))      # กีฏ is not duD
        if th_covered(w):                             # splits into Thai words
            if en_ok and len(conv) >= 3:
                return True, "en-dict(beats thai split)"
            return False, "th-dict(split)"
        m = re.fullmatch(r"[A-Za-z0-9_\-]*\.([A-Za-z0-9]{1,5})", conv)
        if m and m.group(1).lower() in FILE_EXT:       # ใทก = .md - only when it is not Thai words (ให้ = .sh stays ให้)
            return True, "file-ext"
        if conv.lower() in S.instant:
            return True, "instant"
        if len(w) >= 5 and re.fullmatch(r"[A-Za-z]+", conv) and short_thai_then_english(w, at_space=True) and looks_thai(conv) < 0:
            return True, "short-thai+english"
        if len(conv) >= 2 and re.fullmatch(r"\d[\d.,:/\-+%]*", conv):
            return True, "number"                     # 100 typed on Thai layout = ๅจจ
        if en_ok and 0 < th_zipf(w) >= en_zipf(conv):
            return False, "thai-as-common"            # หนะ (2.8) is used at least as much as sot (2.7): keep Thai
        if en_ok:
            return True, "en-dict"
        if meant_english(conv) and not th_covered(w) and not re.search("[a-z0-9][A-Z]", conv) \
                and not (thai_valid(w) and re.search("=|[0-9][a-z]|[a-z][0-9]", conv)) and (not thai_valid(w) or looks_thai(re.sub("[^A-Za-z]", "", conv).lower()) < 0):
            return True, "en-dict+signs"
        if clear_name(conv) and len(conv) >= 8 and looks_thai(re.sub("[^A-Za-z]", "", conv).lower()) < LOOKS["english"] and not any(w[i:i + 4] in S.th_dict for i in range(len(w) - 3)):
            return True, "camel-case name"
        if re.fullmatch(r"[A-Z]{3,6}", conv) and not th_zipf(w):
            return True, "acronym"                    # ฌญธ = GPT: three or more letters that all need Shift, and no Thai word
        if len(conv) >= 5 and conv[1:].islower() and conv.isalpha() and looks_thai(conv.lower()) < LOOKS["english"] and not th_covered(w) \
                and not any(th_zipf(w[i:j]) >= 3.0 for i in range(len(w)) for j in range(i + 4, len(w) + 1)):
            return True, "looks-english"              # griuping, half of it already turned into Thai while typing
        if len(w) < 3 or thai_valid(w):
            return False, "thai-valid"
        if not re.match(r"^[A-Za-z][A-Za-z'\-]*[A-Za-z]$", conv):
            return False, "conv-not-word"
        if not (re.fullmatch(r"[A-Z]?[a-z'\-]+|[A-Z]+", conv)) or any(w[i:j] in S.th_dict for i in range(len(w)) for j in range(i + 3, len(w) + 1)):
            return False, "thai with a slip"          # เพโื่อนสนิท: Thai with one key wrong, not "gFnjvolobm"
        return bool(re.search("[aeiouy]", conv, re.I)), "thai-invalid"
    # typed on English layout - meant Thai?
    if w[-1] in "?!:" and len(w.rstrip("?!:")) >= 2 and has_thai(conv) and conv[-1] == w[-1]:
        return decide(w.rstrip("?!:"))
    if w[-1] in ".?!:," and len(w) >= 3 and w[:-1].isalnum() and conv not in S.th_dict and not decide(w[:-1])[0] \
            and (w[-1] in ".?!" or looks_thai(w[:-1]) < 1.0 or en_known(w[:-1])):
        return False, "word+sign"                     # csv, ppt? mongodb: the word stays, so the sign does too
    if w.lower() in EN_WINS:
        return False, "en-wins"                       # pdmo stays pdmo (ยกทน is ยก + ทน, but you meant pdmo)
    m = re.fullmatch(r"[A-Za-z0-9_\-]*\.([A-Za-z0-9]{1,5})", w)
    if m and m.group(1).lower() in FILE_EXT and not (thai_valid(conv) and th_covered(conv)):
        return False, "file-ext"                      # .md / readme.md stay (.sh = ให้ is Thai words: decided below)
    if w[-1] in ",.?!" and conv in S.th_dict and en_punct(w, conv):
        return False, "english-word+punct"            # go, an, are far more common than เนม ฟืม
    if len(w) >= 3 and w.isalpha() and conv not in S.instant and (w.lower() in S.en_terms or len(w) == 3 and en_zipf(w) >= SHORT_FORM and w != "sou"):
        return False, "short form"                    # cfo, ivf, lbo: could be a special term
    if FREQ["on"] and len(w) >= 3 and has_thai(conv) and thai_valid(conv):   # never on 2 letters: df, dy, dx, cd...
        zt, ze = th_zipf(conv), en_zipf(w)
        if zt >= FREQ["min"] and zt - ze >= (FREQ["th_margin"] if ze < 3.5 else 2.0):   # common Thai word, rare as English
            return True, "freq: thai more common"
    if en_known(w):
        return False, "english-word"
    if re.fullmatch(r"[\d.,:/\-+%]+", w) or not re.search(r"[A-Za-z;\[\]',./]", w):
        return False, "number"
    if re.match(r"(?i)^[a-z]+'(t|s|m|d|ll|re|ve)$", w):
        return False, "contraction"
    if re.fullmatch(r"[A-Z0-9]+", w):
        return False, "acronym"
    if conv in S.instant:
        return True, "instant"
    why = risky_english(w, conv)
    if why:
        return False, why
    if code_name(w) or en_joined(w) and conv not in S.th_dict:
        return False, "english-joined"
    if en_punct(w, conv) and not (th_covered(conv) and en_zipf(PUNCT_WORD.fullmatch(w).group(1)) < 3.0 and w[-1] in ",;'."):
        return False, "english-word+punct"
    if w.isalpha() and conv not in S.th_dict and looks_thai(w) < LOOKS["space"]:
        return False, "looks-english"
    if thai_valid(conv) and th_covered(conv):
        return True, "th-dict"
    core = re.sub(r"""[.,!?:;'")\]]+$""", "", w)
    if en_known(core):
        return False, "english-word+punct"
    if not thai_valid(conv):
        return False, "conv-not-thai"
    if len(w) >= 3 and re.search(r"[;\[\]',./]", w[:-1]):
        return True, "punct-inside"
    if len(w) >= 5 and w.isalnum() and re.search(r"[a-z].*[A-Z0-9]", w) and re.search(r"[A-Z]", w) and not CAMEL.fullmatch(w) and not re.fullmatch(r"[A-Za-z]+\d+|[a-z]+(?:[A-Z][a-z]+)+", w):
        return True, "capitals-inside"                # TyPPk = ธัญญา: a Thai name; English has no capitals in the middle of a word
    if len(w) >= 4 and not re.search("[aeiouy]", w, re.I):
        return True, "no-vowel"
    if len(w) >= 4 and not (w[-1] in ",.?!:;" and w[:-1].isalpha()) and looks_thai(w) >= LOOKS["thai" if w.isalpha() else "thai+signs"]:
        return True, "looks-thai"                     # ซานดรา, กอร์กอน: a name in no list, but the keys follow each other as in Thai
    return False, "no-signal"

