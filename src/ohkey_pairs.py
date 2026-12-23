"""Oh!Key: other language pairs than Thai <-> English (Settings > Layouts; OhKey.ini LayoutPair = "ru-en").
One simple rule for all of them (Korean adds one, reads_korean), on Space or Enter: the word is fixed when it means nothing (or next to nothing) as it
is, and is a real word on the other keyboard. No spelling rules and no fixing while typing: those exist only for Thai,
in ohkey_engine.py, which this file does not change. tests/pairs.py checks the rule and tests/hook_smoke.py the key
maps against the real Windows keyboards."""
import itertools
import re

ENG = "`1234567890-=qwertyuiop[]\\asdfghjkl;'zxcvbnm,./~!@#$%^&*()_+QWERTYUIOP{}|ASDFGHJKL:\"ZXCVBNM<>?"
_AR = ("\u0630 1 2 3 4 5 6 7 8 9 0 - = \u0636 \u0635 \u062b \u0642 \u0641 \u063a \u0639 \u0647 \u062e \u062d \u062c \u062f \\ "
       "\u0634 \u0633 \u064a \u0628 \u0644 \u0627 \u062a \u0646 \u0645 \u0643 \u0637 "
       "\u0626 \u0621 \u0624 \u0631 \u0644\u0627 \u0649 \u0629 \u0648 \u0632 \u0638 "
       "\u0651 ! @ # $ % ^ & * ) ( _ + \u064e \u064b \u064f \u064c \u0644\u0625 \u0625 \u2018 \u00f7 \u00d7 \u061b < > | "
       "\u0650 \u064d ] [ \u0644\u0623 \u0623 \u0640 \u060c / : \" ~ \u0652 } { \u0644\u0622 \u0622 \u2019 , . \u061f").split(" ")
# code: name, Windows language, keyboard to load when none is installed, letters, what each key of ENG types
PAIRS = {
    "ru": ("Russian", 0x0419, "00000419", "\u0400-\u04ff",
           "\u04511234567890-=йцукенгшщзхъ\\фывапролджэячсмитьбю.\u0401!\"\u2116;%:?*()_+ЙЦУКЕНГШЩЗХЪ/ФЫВАПРОЛДЖЭЯЧСМИТЬБЮ,"),
    "uk": ("Ukrainian", 0x0422, "00020422", "\u0400-\u04ff",
           "'1234567890-=йцукенгшщзхї\\фівапролджєячсмитьбю.\u20b4!\"\u2116;%:?*()_+ЙЦУКЕНГШЩЗХЇ/ФІВАПРОЛДЖЄЯЧСМИТЬБЮ,"),
    "ar": ("Arabic", 0x0401, "00000401", "\u0621-\u0652", _AR),
    "he": ("Hebrew", 0x040D, "0000040d", "\u05d0-\u05ea",
           ";1234567890-=/'קראטוןםפ][\\שדגכעיחלךף,זסבהנמצתץ.~!@#$%^&*)(_+QWERTYUIOP}{|ASDFGHJKL:\"ZXCVBNM><?"),
}
PAIRS_KO = re.compile("[\u3131-\u3163\uac00-\ud7a3]")


# Korean: a key types one part of a letter (jamo), and the parts make a block: d k s = \uc548. Windows does this with an input
# method; the rule has one answer only, so Oh!Key does the same and types the finished blocks.
_KO = "\u3141\u3160\u314a\u3147\u3137\u3139\u314e\u3157\u3151\u3153\u314f\u3163\u3161\u315c\u3150\u3154\u3142\u3131\u3134\u3145\u3155\u314d\u3148\u314c\u315b\u314b"   # a..z
_KO_UP = {"E": "\u3138", "O": "\u3152", "P": "\u3156", "Q": "\u3143", "R": "\u3132", "T": "\u3146", "W": "\u3149"}
LEADS = "\u3131\u3132\u3134\u3137\u3138\u3139\u3141\u3142\u3143\u3145\u3146\u3147\u3148\u3149\u314a\u314b\u314c\u314d\u314e"
VOWELS = "".join(chr(c) for c in range(0x314f, 0x3164))
TAILS = " \u3131\u3132\u3133\u3134\u3135\u3136\u3137\u3139\u313a\u313b\u313c\u313d\u313e\u313f\u3140\u3141\u3142\u3144\u3145\u3146\u3147\u3148\u314a\u314b\u314c\u314d\u314e"
TWO = {a + b: c for a, b, c in (                                        # two keys, one part
    "\u3157\u314f\u3158", "\u3157\u3150\u3159", "\u3157\u3163\u315a", "\u315c\u3153\u315d", "\u315c\u3154\u315e", "\u315c\u3163\u315f", "\u3161\u3163\u3162",
    "\u3131\u3145\u3133", "\u3134\u3148\u3135", "\u3134\u314e\u3136", "\u3139\u3131\u313a", "\u3139\u3141\u313b", "\u3139\u3142\u313c", "\u3139\u3145\u313d",
    "\u3139\u314c\u313e", "\u3139\u314d\u313f", "\u3139\u314e\u3140", "\u3142\u3145\u3144")}
SPLIT = {c: ab for ab, c in TWO.items()}
PAIRS["ko"] = ("Korean", 0x0412, "00000412", "\u3131-\u3163\uac00-\ud7a3",
               [dict(zip("abcdefghijklmnopqrstuvwxyz", _KO), **_KO_UP).get(c) or
                (_KO[ord(c) - 65] if "A" <= c <= "Z" else c) for c in ENG])

for _c, _p in PAIRS.items():
    assert len(_p[4]) == len(ENG), _c


def compose(jamo):
    """the parts, one per key, as Korean blocks - the way the Windows input method puts them together"""
    out, lead, vowel, tail = [], "", "", ""

    def done():
        nonlocal lead, vowel, tail
        if lead and vowel:
            out.append(chr(0xAC00 + (LEADS.index(lead) * 21 + VOWELS.index(vowel)) * 28 + (TAILS.index(tail) if tail else 0)))
        elif lead or vowel:
            out.append(lead or vowel)
        lead = vowel = tail = ""
    for c in jamo:
        if c in VOWELS:
            if tail:                                     # the last part belongs to the next block after all
                a, b = SPLIT.get(tail, ("", tail))
                tail = a
                done()
                lead, vowel = b, c
            elif vowel and vowel + c in TWO:
                vowel = TWO[vowel + c]
            elif vowel:
                done()
                vowel = c
            else:
                vowel = c
        elif c in LEADS:
            if lead and vowel and not tail and c in TAILS:
                tail = c
            elif tail and tail + c in TWO:
                tail = TWO[tail + c]
            else:
                done()
                lead = c
        else:
            done()
            out.append(c)
    done()
    return "".join(out)


def jamo_of(text):
    """Korean blocks -> one part per key"""
    out = []
    for c in text:
        n = ord(c) - 0xAC00
        for x in ((LEADS[n // 588], VOWELS[n % 588 // 28], TAILS[n % 28].strip()) if 0 <= n < 11172 else (c,)):
            out.extend(SPLIT.get(x, x))
    return "".join(out)


def code_of(setting):
    """"ru-en" -> "ru"; "" for Thai or anything unknown"""
    c = (setting or "").split("-")[0]
    return c if c in PAIRS else ""


RETIRED = ("ja-en", "zh-en")          # tried in v4.21 only: Oh!Key rests with these, it does not turn into Thai


def on_screen_ko(typed):
    """how many characters the keys of a Korean word really are in the text"""
    return len(compose(typed))


def erase_ko(buf, composing):
    """(buf, composing) after Backspace: the block being typed loses one part, a finished block goes as a whole"""
    b = compose(buf)
    if composing and b and PAIRS_KO.match(b[-1]):
        left = jamo_of(b[-1])[:-1]
        return b[:-1] + left, bool(left)
    return b[:-1], False


def key_map(code, real=None):
    """{US character: what the same key types on the other keyboard}. real = read from Windows for the keyboard that is
    really installed (a language can have several): it wins"""
    m = dict(zip(ENG, PAIRS[code][4]))
    m.update({k: v for k, v in (real or {}).items() if k in m and v})
    return m


class Pair:
    def __init__(self, code, real=None, en_zipf=None, zipf=None, ignore=()):
        self.code, self.name, self.langid = code, PAIRS[code][0], PAIRS[code][1]
        self.e2t = key_map(code, real)
        self.t2e = {}
        for e, t in sorted(self.e2t.items(), key=lambda x: x[0].isupper()) if code == "ko" else self.e2t.items():
            if code == "ko" and t in self.t2e:               # most keys type the same with Shift: the small letter
                continue
            if e.lower() in "abcdefghijklmnopqrstuvwxyz" or t not in self.t2e:       # letters win over signs
                self.t2e[t] = e
        self.letter = re.compile("[%s]" % PAIRS[code][3])
        self.word = re.compile("[%s]+(?:['\"\u2019-][%s]+)*['\"]?" % (PAIRS[code][3], PAIRS[code][3]))
        self.long = [t for t in self.t2e if len(t) > 1]      # Arabic: one key types two letters
        self.en_zipf, self.other_zipf = en_zipf, zipf
        self.korean = code == "ko"

    def is_other(self, s):
        return bool(self.letter.search(s))

    def zipf(self, w):
        w = w.lower().replace("\u2019", "'")
        return self.other_zipf(w) or (self.other_zipf(w.replace("\u0451", "\u0435")) if "\u0451" in w else 0.0)

    def back(self, s):
        """typed on the other keyboard -> the US keys. Two letters may be one key or two: the real English word wins"""
        if self.korean:
            return "".join(self.t2e.get(c, c) for c in jamo_of(s))
        parts = []
        i = 0
        while i < len(s):
            two = s[i:i + 2]
            if two in self.long:
                parts.append((self.t2e[two], "".join(self.t2e.get(c, c) for c in two)))
                i += 2
            else:
                parts.append((self.t2e.get(s[i], s[i]),))
                i += 1
        if sum(len(p) > 1 for p in parts) > 6:
            parts = [p[:1] for p in parts]
        every = ["".join(x) for x in itertools.product(*parts)]
        return max(every, key=lambda x: self.en_zipf(strip(x)[1])) if len(every) > 1 else every[0]

    def convert(self, s):
        other = len(self.letter.findall(s))
        if other and other >= sum(c.isascii() and c.isalpha() for c in s):
            return self.back(s)
        out = "".join(self.e2t.get(c, c) for c in s)
        return compose(out) if self.korean else out

    def decide(self, w):
        """(convert?, reason) for a finished word"""
        if self.korean and self.is_other(w):
            w = compose(w)
            if self.real(strip(w)[1]):
                return False, "korean word"
        if "://" in w or "@" in w or "\\" in w or re.search(r"\d", w):
            return False, "url/email/number"
        if re.search(r"(.)\1\1", w):
            return False, "repeat"
        conv = self.convert(w)
        a, b = strip(w)[1], strip(conv)[1]
        if len(b) < (1 if self.korean and len(a) > 1 else 2):
            return False, "short"
        if self.is_other(w):
            if not re.fullmatch(r"[A-Za-z]+(?:'[A-Za-z]+)?", b):
                return False, "conv-not-word"
            now, then = self.zipf(a), self.en_zipf(b)
        else:
            if not self.word.fullmatch(b):
                return False, "conv-not-word"
            if a.lower() in ("a", "i") or sum(self.is_other(self.e2t.get(c, c)) for c in w) < 2:
                return False, "one-letter"
            now, then = self.en_zipf(a), self.zipf(b)
            if a.isupper() and len(a) < 6:                   # PDF, NASA
                return False, "acronym"
        if self.korean and not self.is_other(w):
            return self.reads_korean(b, now), "korean"
        if now and len(a) > 1:                               # one letter is no word when the sign next to it is a letter too
            return then >= (5.5 if len(b) < 3 else 4.5) and then - now >= (2.4 if len(b) < 3 else 2.0), "freq"
        return then >= {2: 5.0, 3: 4.0}.get(len(b), 2.5), "word"


    def real(self, w):
        """a Korean word as it stands: never changed, even when the same keys are a common English word"""
        w = compose(w)
        z = self.zipf(w) if self.is_other(w) else 0
        return z >= 3.5 and (len(w) == 1 or self.en_zipf(self.back(w)) - z < 1.8)       # "work" typed in Korean is a rare word too

    def reads_korean(self, b, now):
        """b = the word as Korean blocks, now = how common the same letters are as an English word"""
        if not re.fullmatch("[\uac00-\ud7a3]+", b):               # a part left over: not Korean
            return False
        then = self.zipf(b)
        if not then and len(b) > 2:                          # word + ending (Korean writes them together): both known
            then = max([min(self.zipf(b[:i]), self.zipf(b[i:])) - 0.5 for i in range(1, len(b))])
        if now:
            return then >= 4.5 and then - now >= 1.6
        return then >= {1: 3.5, 2: 2.5, 3: 2.0}.get(len(b), 1.5)


def strip(s):
    """(before, the word, after): signs around a word do not count"""
    m = re.match(r"([\W_]*)(.*?)([\W_]*)$", s, re.S)
    return m.groups()
