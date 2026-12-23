"""The other language pairs (src/ohkey_pairs.py): common words typed on the wrong keyboard are fixed, words typed right
are left alone, and Thai comes back exactly as it was. Runs anywhere. Prints RESULT: PASS or fails."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ohkey_core as core                                            # noqa: E402

core.BASE = ROOT
import ohkey_engine as en                                            # noqa: E402
import ohkey_pairs                                                   # noqa: E402

THAI = [(w, en.convert(w), en.decide(w)) for w in ("l;ylfu", "hello", "\u0e49\u0e33\u0e2a\u0e2a\u0e19", "pdmo")]
CASES = {                                                            # typed, what it must become (None = left alone)
    "ru": [("ghbdtn", "привет"), ("Ghbdtn", "Привет"), ("cgfcb,j", "спасибо"), ("yt", "не"), ("руддщ", "hello"), ("ещ", "to"),
           ("привет", None), ("hello", None), ("PDF", None), ("don't", None), ("привет,", None), ("a@b.ru", None), ("https://ya.ru", None)],
    "uk": [("ghbdsn", "привіт"), ("lzre.", "дякую"), ("руддщ", "hello"), ("привіт", None), ("hello", None)],
    "ar": [("lvpfh", "مرحبا"), ("a;vh", "شكرا"), ("اثممخ", "hello"), ("مرحبا", None), ("hello", None), ("i,", None)],
    "he": [("akuo", "שלום"), (",usv", "תודה"), ("יקךךם", "hello"), ("שלום", None), ("hello", None)],
    "ko": [("dkssud", "안녕"), ("dkssudgktpdy", "안녕하세요"), ("rkatkgkqslek", "감사합니다"), ("tkfkdgo", "사랑해"), ("ㅗ디ㅣㅐ", "hello"), ("솓", "the"),
           ("안녕", None), ("내", None), ("hello", None), ("women", None), ("world", None), ("ok", None)],
}
for code, cases in CASES.items():
    en.set_pair(code)
    for typed, want in cases:
        ok, why = en.decide(typed)
        assert ok == (want is not None) and (want is None or en.convert(typed) == want), (code, typed, ok, why, en.convert(typed))
    # the 3,000 most common words of both languages, weighted by how often people type them
    top = sorted(en._freq(code).items(), key=lambda x: -x[1])[:3000]
    eng = sorted(((w, z) for w, z in en._freq("en").items() if w.isalpha() and w.isascii()), key=lambda x: -x[1])[:3000]
    p = en.PAIR["now"]

    def share(words, good):
        words = [x for x in words if len(x[0]) > 1 or "\uac00" <= x[0]]      # one Korean block is a whole word
        return sum(10 ** z for w, z in words if good(w)) / sum(10 ** z for _, z in words)
    fixed = share(top, lambda w: en.decide(p.back(w))[0]), share(eng, lambda w: en.decide(p.convert(w))[0])
    kept = share(top, lambda w: not en.decide(w)[0]), share(eng, lambda w: not en.decide(w)[0])
    print("%s: fixed %.1f%% / %.1f%%, left alone %.2f%% / %.2f%%" % ((code,) + tuple(100 * x for x in fixed + kept)))
    assert min(fixed) > 0.88 and min(kept) > 0.999, code
    if code == "ko":                                                 # blocks and keys: there and back, for the whole list
        assert all(p.convert(p.back(w)) == w for w in en._freq("ko")), "Korean blocks"
        assert ohkey_pairs.erase_ko("안ㄴㅕㅇ", True) == ("안ㄴㅕ", True) and ohkey_pairs.erase_ko("안녕", False) == ("안", False)
en.set_pair("")
assert THAI == [(w, en.convert(w), en.decide(w)) for w, _c, _d in THAI] and len(en.T2E) == len(en.THAI_MAPS[1])
assert ohkey_pairs.code_of("ru-en") == "ru" and ohkey_pairs.code_of("th-en") == ohkey_pairs.code_of("xx") == ohkey_pairs.code_of("") == ""
print("RESULT: PASS")
