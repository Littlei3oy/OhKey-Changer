"""Oh!Key: other language pairs than Thai <-> English (Settings > Layouts; OhKey.ini LayoutPair = "ru-en").
One simple rule for all of them, on Space or Enter: the word is fixed when it means nothing (or next to nothing) as it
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
for _c, _p in PAIRS.items():
    assert len(_p[4]) == len(ENG), _c


# Languages typed through an input method of Windows (IME). Oh!Key does not convert these itself: when the person presses the
# fix key, it deletes the English letters, turns the input method on and presses the same keys again, so the input method's
# own words come up. Never by itself: "women", "can" and "me" are good English and good pinyin.
# code: name, Windows language, conversion mode to add, a word typed in English, what it becomes
IMES = {
    "ko": ("Korean", 0x0412, 0x01, "dkssud", "\uc548\ub155"),
    "ja": ("Japanese", 0x0411, 0x19, "konnichiha", "\u3053\u3093\u306b\u3061\u306f"),   # hiragana, typed in roman letters
    "zh": ("Chinese (Pinyin)", 0x0804, 0x01, "nihao", "\u4f60\u597d"),
}


def ime_of(setting):
    c = (setting or "").split("-")[0]
    return c if c in IMES else ""


def retype_part(buf):
    """the end of what was typed that goes through the input method again: the last word, with the spaces after it"""
    m = re.search(r"[!-~]+ *$", buf or "")
    return m.group(0) if m and re.search(r"[A-Za-z]", m.group(0)) else ""


def code_of(setting):
    """"ru-en" -> "ru"; "" for Thai or anything unknown"""
    c = (setting or "").split("-")[0]
    return c if c in PAIRS else ""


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
        for e, t in self.e2t.items():
            if e.lower() in "abcdefghijklmnopqrstuvwxyz" or t not in self.t2e:       # letters win over signs
                self.t2e[t] = e
        self.letter = re.compile("[%s]" % PAIRS[code][3])
        self.word = re.compile("[%s]+(?:['\"\u2019-][%s]+)*['\"]?" % (PAIRS[code][3], PAIRS[code][3]))
        self.long = [t for t in self.t2e if len(t) > 1]      # Arabic: one key types two letters
        self.en_zipf, self.other_zipf = en_zipf, zipf

    def is_other(self, s):
        return bool(self.letter.search(s))

    def zipf(self, w):
        w = w.lower().replace("\u2019", "'")
        return self.other_zipf(w) or (self.other_zipf(w.replace("\u0451", "\u0435")) if "\u0451" in w else 0.0)

    def back(self, s):
        """typed on the other keyboard -> the US keys. Two letters may be one key or two: the real English word wins"""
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
        return "".join(self.e2t.get(c, c) for c in s)

    def decide(self, w):
        """(convert?, reason) for a finished word"""
        if "://" in w or "@" in w or "\\" in w or re.search(r"\d", w):
            return False, "url/email/number"
        if re.search(r"(.)\1\1", w):
            return False, "repeat"
        conv = self.convert(w)
        a, b = strip(w)[1], strip(conv)[1]
        if len(b) < 2:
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
        if now and len(a) > 1:                               # one letter is no word when the sign next to it is a letter too
            return then >= (5.5 if len(b) < 3 else 4.5) and then - now >= (2.4 if len(b) < 3 else 2.0), "freq"
        return then >= {2: 5.0, 3: 4.0}.get(len(b), 2.5), "word"


def strip(s):
    """(before, the word, after): signs around a word do not count"""
    m = re.match(r"([\W_]*)(.*?)([\W_]*)$", s, re.S)
    return m.groups()
