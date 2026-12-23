"""A classic Windows text box refuses a Thai mark without a consonant. Oh!Key must not count it when it deletes."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from ohkey_keys import kept_by_edit as k  # noqa: E402
ok = True
for before, typed, want in [("\u0e04\u0e23\u0e31\u0e1a ", "\u0e49\u0e33\u0e2a\u0e2a\u0e19", "\u0e33\u0e2a\u0e2a\u0e19"),   # hello
                            ("", "\u0e49\u0e33", "\u0e33"), ("", "\u0e17\u0e35\u0e48", "\u0e17\u0e35\u0e48"),
                            ("", "\u0e01\u0e47", "\u0e01\u0e47"), ("a ", "l;ylfu", "l;ylfu"), ("", "", "")]:
    if k(before, typed) != want:
        ok = False
        print("WRONG", ascii((before, typed, k(before, typed), want)))
print("RESULT: " + ("PASS" if ok else "FAIL"))
sys.exit(not ok)
