"""Tools > Mouse buttons: keys together and keys one after another are saved and read back the same. Runs anywhere.
Prints RESULT: PASS or fails. Sending them for real is in tests/hook_smoke.py (Windows)."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "src"))
from ohkey_keys import is_steps, keys_text, mousemap_text, parse_keymap, parse_mousemap

CTRL, ALT, A, B, C, V = 0xA2, 0xA4, 0x41, 0x42, 0x43, 0x56
for m in ({5: (ALT, A, B)}, {5: ((CTRL, C), (CTRL, V))}, {4: (), 5: (CTRL, C), 6: ((A,), (B,), (A,))}):
    assert parse_mousemap(mousemap_text(m)) == m, m
assert mousemap_text({5: ((CTRL, C), (CTRL, V))}) == "0x05:0xA2+0x43>0xA2+0x56"
assert parse_mousemap("0x05:0xA2+0x43") == {5: (CTRL, C)}                       # settings of v4.0 and older
assert parse_mousemap("0x41:0x42>0x43,0x05:0x41>,0x06:x>0x41,0x04:0x41>0x999") == {}     # not a mouse button, or not keys
assert parse_mousemap("0x05:" + ">".join(["0x41"] * 13)) == {}
assert parse_keymap("0x05:0x41>0x42,0x70:0x43") == {0x70: (C,)}                 # v4.0 skips the new form and keeps the rest
assert is_steps(((A,), (B,))) and not is_steps((A, B)) and not is_steps(())
assert keys_text((ALT, A, B)) == "Left Alt + A + B" and keys_text(((CTRL, C), (B,))) == "Left Ctrl + C  \u203a  B"
print("RESULT: PASS")
