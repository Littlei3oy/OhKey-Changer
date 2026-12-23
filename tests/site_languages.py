"""The web home page: every English text has a translation in every language of the menu, and the placeholders are there."""
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(p):
    with open(os.path.join(ROOT, p), encoding="utf-8") as f:
        return f.read()


page, js = read("site/index.html"), read("site/assets/site.js")
words = json.loads(read("site/assets/i18n.js").split("window.OKT_I18N = ")[1].rstrip().rstrip(";"))
menu = re.findall(r'\["([a-z]{2})", "', js)
assert set(menu) == set(words) | {"en", "th"}, (menu, list(words))
texts = set(re.findall(r'data-en="([^"]*)"', page)) | set(re.findall(r"data-en='([^']*)'", page))
texts |= set(re.findall(r'say\("([^"]*)"', read("site/assets/demo.js"))) | set(re.findall(r'\ben: "([^"]*)"', js))
same = {"Oh!Key Tools", "CHROME / EDGE"}                              # names
bad = [(lang, t[:50]) for lang, d in words.items() for t in texts - same if not d.get(t)]
bad += [(lang, "placeholder", t[:40]) for lang, d in words.items() for t, v in d.items() for m in ('id="demo-typed"', 'id="demo-meant"') if (m in t) != (m in v)]
assert not bad, bad
assert page.count("data-en=") == page.count("data-th="), "a text without Thai"
print("RESULT: PASS")
