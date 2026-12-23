# Typing benchmark, v4.22 (24 December 2026)

ผลทดสอบการพิมพ์ ฉบับย่อภาษาไทยอยู่ท้ายหน้า

How well does Oh!Key fix a word typed on the wrong keyboard, and how often does it touch text that was right? Every number here can be
made again on any computer with Python, no Windows needed:

    python tests/benchmark.py          (about 20 minutes)

Every key goes through the program's own key handling, one by one ([tests/sim.py](../tests/sim.py)). Only the keyboard and the text box
are replaced. Nothing the program learns from a person is used.

**Both tables belong together.** A program that never fixes anything is perfect in the first one, and one that changes everything is
perfect in the second.

## 1. Text typed right: how much was changed by mistake (0 is best)

| Next to English | Its own words | Phrases of 2 to 4 words | English words | English words with signs (`do?` `"it"` `(ok)`) | English words with one key wrong |
|---|---|---|---|---|---|
| Thai | 37 of 60,960 | 0 of 20,000 | 18 of 39,089 | 323 of 273,623 | 132 of 15,000 |
| Russian | 13 of 49,967 | 5 of 5,000 | 19 of 39,089 | 58 of 273,623 | 5 of 15,000 |
| Ukrainian | 15 of 49,947 | 4 of 5,000 | 21 of 39,089 | 67 of 273,623 | 7 of 15,000 |
| Arabic | 29 of 49,966 | 3 of 5,000 | 21 of 39,089 | 106 of 273,623 | 7 of 15,000 |
| Hebrew | 20 of 49,973 | 7 of 5,000 | 70 of 39,089 | 366 of 273,623 | 43 of 15,000 |
| Korean | 2 of 66,128 | 0 of 5,000 | 50 of 39,089 | 350 of 273,623 | 14 of 15,000 |

English sentences and chat (162 words), and code, web addresses and names (54): **0 changed** in every language. Thai sentences (16
stretches) and Thai with English in it (52): **0 changed**. These texts are short, so 0 means "none found here", not "never".

## 2. Text typed on the wrong keyboard: how much was not fixed (0 is best)

| Next to English | Its own words | Right, by how often people use the word | English words | Right, by how often people use the word |
|---|---|---|---|---|
| Thai | 371 of 60,960 | 96.36% | 301 of 39,089 | 99.51% |
| Russian | 1,323 of 49,967 | 97.55% | 2,468 of 39,089 | 98.11% |
| Ukrainian | 1,447 of 49,947 | 97.06% | 2,470 of 39,089 | 97.53% |
| Arabic | 3,395 of 49,966 | 91.68% | 2,490 of 39,089 | 96.78% |
| Hebrew | 2,519 of 49,973 | 92.80% | 2,617 of 39,089 | 92.94% |
| Korean | 205 of 66,128 | 98.64% | 2,473 of 39,089 | 94.73% |

The 16 Thai sentences and the 52 words of Thai with English, typed by someone who never switches the keyboard: **all fixed**.

## 3. On a real Windows

[tests/real_typing.py](../tests/real_typing.py) runs the real program and presses real keys in Notepad and in Chrome, in all six
languages: the wrong keyboard, going on in the right one, typing fast, English on the other keyboard, text that is right, taking a wrong
fix back, the fix key held down. **Every line came out exactly** (Actions > Real typing, every language).

## Where Oh!Key is still weak

- **Two letters.** `me` is ทำ and `fu` is ดี on the Thai keyboard. Two letters are too short to be sure, so they stay as typed. This is most
  of what is missing in the second table, in every language. Press Shift+Backspace.
- **Short words that are real in both languages.** Typed on the Thai keyboard, นา becomes `ok` and ระ becomes `it`, because English is far
  more common there. The other way, `cfo` becomes แดน.
- **Arabic and Hebrew** are the weakest: many of their everyday words are two letters.
- **A single digit** typed on the Thai keyboard (`5` = ถ) stays.
- Outside Thai, only our tests have typed these languages, not yet people who speak them. Tell us in [Issues](../../../issues).

## Where the words come from

The lists in [dict/](../dict/SOURCES.txt): PyThaiNLP, wordfreq and FrequencyWords. The rules use the same lists, so names and new words are
harder than these numbers show. That is why there is a column with words that are in no list (one key wrong). The sentences are ours, in
[tests/texts/](../tests/texts/), written after the rules were made. "By how often people use the word" counts a common word more than a rare one.

---

## ภาษาไทย ฉบับย่อ

พิมพ์คำทั้งพจนานุกรมทีละปุ่มผ่านโค้ดจริงของโปรแกรม แล้วถามสองข้อ ซึ่งต้องดูคู่กันเสมอ

| ไทย-อังกฤษ | ผล |
|---|---|
| คำไทยที่พิมพ์ถูก แต่โดนแก้ | 37 of 60,960 |
| วลีไทยที่พิมพ์ถูก แต่โดนแก้ | 0 of 20,000 |
| คำอังกฤษที่พิมพ์ถูก แต่โดนแก้ | 18 of 39,089 |
| คำอังกฤษที่พิมพ์ผิดหนึ่งตัว แล้วกลายเป็นไทย | 132 of 15,000 |
| คำไทยที่พิมพ์ผิดแป้น แต่ไม่แก้ให้ | 371 of 60,960 |
| คำอังกฤษที่พิมพ์ผิดแป้น แต่ไม่แก้ให้ | 301 of 39,089 |

จุดที่ยังอ่อน: คำสองตัวอักษร (`me` = ทำ) คำสั้นที่ใช้ได้ทั้งสองภาษา ตัวเลขหลักเดียว และภาษาอาหรับกับฮีบรู
