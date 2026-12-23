"""Makes dict/key_model.txt: how much more a run of three keys looks like Thai typed on the English layout than like English.
Learned from the word lists in dict/ only (th_words, en_freq), so a word with one key wrong still looks like its own language.
Run it again after a word list changes:  python tests/make_key_model.py"""
import collections
import math
import os
import random
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))
import ohkey_core as core                                            # noqa: E402

core.BASE = ROOT
import ohkey_engine as en                                            # noqa: E402


def train(words):
    three, two = collections.Counter(), collections.Counter()
    for w, z in words:
        k = "^^" + w
        for i in range(2, len(k)):
            three[k[i - 2:i + 1]] += z
            two[k[i - 2:i]] += z
    return three, two


def main():
    with open(os.path.join(ROOT, "dict", "th_words.txt"), encoding="utf-8") as f:
        th = sorted({x.strip() for x in f if re.fullmatch("[\u0e01-\u0e4e]{2,}", x.strip())})
    freq = en._freq("en")
    keys = ["".join(en.T2E.get(c, c) for c in w) for w in th]
    rnd = random.Random(3)
    pairs = [a + b for a, b in zip(rnd.sample(keys, 30000), rnd.sample(keys, 30000))]        # Thai is typed with no spaces
    t3, t2 = train([(k, 2) for k in keys + pairs])
    e3, e2 = train([(w, 1 + freq[w]) for w in sorted(freq) if w.isascii() and w.isalpha() and len(w) > 1])
    A, V = 0.3, 60

    def p(three, two, g):
        return math.log((three[g] + A) / (two[g[:2]] + A * V))
    out = {}
    for two in sorted(set(t2) | set(e2)):
        out[two] = p(collections.Counter(), t2, two + "\0") - p(collections.Counter(), e2, two + "\0")
    for g in sorted(set(t3) | set(e3)):
        out[g] = p(t3, t2, g) - p(e3, e2, g)
    with open(os.path.join(ROOT, "dict", "key_model.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("# made by tests/make_key_model.py: keys, then how much more they look like Thai (+) than English (-)\n")
        for g, v in out.items():
            if g[0] != "#" and re.fullmatch(r"(\^\^|\^[A-Za-z]|[A-Za-z]{2})[A-Za-z]?", g):
                f.write("%s\t%.1f\n" % (g, v))


main()
