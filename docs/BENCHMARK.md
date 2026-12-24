# Typing benchmark, v4.22 (24 December 2026)

ฉบับภาษาไทยอยู่ท้ายหน้า

How well does Oh!Key fix a word typed on the wrong keyboard, and how often does it touch text that was right? Every number can be made
again on any computer with Python, no Windows needed:

    python tests/benchmark.py          (about 25 minutes)

Every key goes through the program's own key handling, one by one ([tests/sim.py](../tests/sim.py)); only the keyboard and the text box
are replaced. Nothing the program learns from a person is used.

**Tables 1 and 2 belong together.** A program that never fixes anything is perfect in the first, and one that changes everything is
perfect in the second.

## Before and after: Thai and English, typed right but changed by mistake

| | v4.21 | v4.22 | of |
|---|---|---|---|
| Thai words | 37 | **29** | 60,960 |
| Thai short forms after Thai (`ถาม สส`) | 21 | **0** | 148 |
| Thai with one key wrong | 503 | **204** | 10,000 |
| English words | 18 | **1** | 39,089 |
| English words with signs (`do?` `first:`) | 8,544 | **63** | 273,623 |
| English special terms (`cfo` `csv`) | 92 | **10** | 1,095 |
| English words with one key wrong | 1,430 | **130** | 15,000 |

What it cost: Thai words typed on the wrong keyboard and not fixed went from 322 to 397 of 60,960, because short special terms (`cid`, `cao`) are now left alone. English ones went from 425 to 311 of 39,089.

## 1. Typed right: how much was changed by mistake (0 is best)

| Next to English | Its own words | Phrases of 2 to 4 words | English words | English words with signs | English special terms | English words with one key wrong |
|---|---|---|---|---|---|---|
| Thai | 29 of 60,960 | 0 of 20,000 | 1 of 39,089 | 63 of 273,623 | 10 of 1,095 | 130 of 15,000 |
| Russian | 13 of 49,967 | 5 of 5,000 | 18 of 39,089 | 56 of 273,623 | 0 of 1,095 | 5 of 15,000 |
| Ukrainian | 15 of 49,947 | 4 of 5,000 | 20 of 39,089 | 65 of 273,623 | 0 of 1,095 | 7 of 15,000 |
| Arabic | 29 of 49,966 | 3 of 5,000 | 21 of 39,089 | 106 of 273,623 | 0 of 1,095 | 7 of 15,000 |
| Hebrew | 20 of 49,973 | 7 of 5,000 | 65 of 39,089 | 349 of 273,623 | 4 of 1,095 | 43 of 15,000 |
| Korean | 2 of 66,128 | 0 of 5,000 | 47 of 39,089 | 335 of 273,623 | 0 of 1,095 | 14 of 15,000 |

English sentences and chat (162 words), and code, web addresses and names (54): **0 changed** in every language. Thai sentences (16
stretches) and Thai with English in it (52): **0 changed**. These texts are short, so 0 means "none found here", not "never".

Thai short forms typed alone, with nothing in front: 6 of 148 changed (นพ, ทพ, กพ, รร, กฟน, พรก: the keys are also or, mr, dr, ii, dao, rid).

**Words of the Royal Society dictionary** (พจนานุกรม ฉบับราชบัณฑิตยสถาน), collected from five open lists on the web, one of which adds foreign
names: 50,773 words, 1,540 of them not in the program's own list.

| | Changed by mistake (typed right) | Not fixed (wrong keyboard) |
|---|---|---|
| All words | 35 of 50,773 | 537 of 50,773 |
| Only the words the program does not know | 3 of 1,540 | 148 of 1,540 |
| Example phrases from the dictionary | 5 of 14,695 | 129 of 14,695 |

Every single word that changed has two or three letters; two of the 35 are lines damaged in the lists. The words are not kept here. With a list
of your own: `python tests/benchmark.py --words FILE`.

## 2. Typed on the wrong keyboard: how much was not fixed (0 is best)

| Next to English | Its own words | Right, by how often people use the word | English words | Right, by how often people use the word |
|---|---|---|---|---|
| Thai | 397 of 60,960 | 96.11% | 311 of 39,089 | 99.50% |
| Russian | 1,333 of 49,967 | 96.51% | 2,468 of 39,089 | 98.11% |
| Ukrainian | 1,457 of 49,947 | 96.20% | 2,470 of 39,089 | 97.53% |
| Arabic | 3,412 of 49,966 | 91.56% | 2,490 of 39,089 | 96.78% |
| Hebrew | 2,552 of 49,973 | 92.47% | 2,617 of 39,089 | 92.94% |
| Korean | 212 of 66,128 | 98.61% | 2,473 of 39,089 | 94.73% |

The Thai sentences and the Thai with English, typed by someone who never switches the keyboard: **all fixed**.

## 3. On a real Windows

[tests/real_typing.py](../tests/real_typing.py) runs the real program and presses real keys in Notepad and in Chrome, in all six
languages: the wrong keyboard, going on in the right one, typing fast, English on the other keyboard, text that is right, taking a wrong
fix back, the fix key held down. **Every line came out exactly** (Actions > Real typing, every language).

## Where Oh!Key is still weak

- **Two letters.** `me` is ทำ and `fu` is ดี on the Thai keyboard. Two letters are too short to be sure, so they stay as typed. This is most
  of what is missing in table 2, in every language. Press Shift+Backspace.
- **Short words that are real in both languages.** Typed on the Thai keyboard, นา becomes `ok` and ระ becomes `it`, because English is far
  more common there.
- **Thai with one key wrong** still turns partly into English in about 2 of 100 cases.
- **Arabic and Hebrew** are the weakest: many of their everyday words are two letters.
- **A single digit** typed on the Thai keyboard (`5` = ถ) stays.
- Outside Thai, only our tests have typed these languages, not yet people who speak them. Tell us in [Issues](../../../issues).

## Where the words come from

The lists in [dict/](../dict/SOURCES.txt): PyThaiNLP, wordfreq and FrequencyWords. The rules use the same lists, so names and new words are
harder than these numbers show; the columns with one key wrong are words that are in no list. The special terms and the sentences are ours
([tests/texts/](../tests/texts/)); many of the special terms are also in the program's own list. "By how often people use the word" counts a
common word more than a rare one.

---

# ภาษาไทย

พิมพ์คำทั้งพจนานุกรมทีละปุ่มผ่านโค้ดจริงของโปรแกรม แล้วนับว่า **พิมพ์ถูกอยู่แล้วแต่โดนแก้กี่คำ** (ยิ่งน้อยยิ่งดี)

| | v4.21 | v4.22 | จากทั้งหมด |
|---|---|---|---|
| คำไทย | 37 | **29** | 60,960 |
| ตัวย่อไทยในประโยค (`ถาม สส`) | 21 | **0** | 148 |
| คำไทยที่พิมพ์พลาดหนึ่งปุ่ม | 503 | **204** | 10,000 |
| คำอังกฤษ | 18 | **1** | 39,089 |
| คำอังกฤษที่มีเครื่องหมาย (`do?` `first:`) | 8,544 | **63** | 273,623 |
| ศัพท์เฉพาะอังกฤษ (`cfo` `csv`) | 92 | **10** | 1,095 |
| คำอังกฤษที่พิมพ์พลาดหนึ่งปุ่ม | 1,430 | **130** | 15,000 |

พิมพ์ผิดแป้นแล้วยังไม่แก้ให้: คำไทย 397 จาก 60,960 คำ คำอังกฤษ 311 จาก 39,089 คำ

- ศัพท์เฉพาะอย่าง `cfo` `ivf` หรือ สส สธ จะไม่โดนแตะ แลกกับคำไทยสั้นบางคำ เช่น แรก แฟน ที่พิมพ์ผิดแป้นเดี่ยวๆ ต้องกด Shift+Backspace เอง
- คำจากพจนานุกรมราชบัณฑิตยสถาน 50,773 คำ: พิมพ์ถูกแล้วโดนแก้ 35 คำ พิมพ์ผิดแป้นแล้วไม่แก้ 537 คำ ตัวอย่างวลี 14,695 วลี โดนแก้ 5 วลี
- ทดสอบโปรแกรมจริงใน Notepad และ Chrome บน Windows จริง ครบ 6 ภาษา ผ่านทุกบรรทัด
- จุดที่ยังอ่อน: คำสองตัวอักษร (`me` = ทำ) คำสั้นที่ใช้ได้ทั้งสองภาษา ประโยคไทยที่พิมพ์พลาด (ประมาณ 2 ใน 100) ตัวเลขหลักเดียว และภาษาอาหรับกับฮีบรู
