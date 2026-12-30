Oh!Key v4.27 - fixes text typed in the wrong keyboard layout (Thai <-> English).

Windows: download OhKey-Setup-vX.Y.exe and open it. No administrator rights needed. It starts with Windows.
        (Windows SmartScreen may warn: More info > Run anyway.)
        Remove: Windows Settings > Apps > Oh!Key > Uninstall.
Zip:    or extract OhKey-Changer_vX.Y-exe-x64.zip anywhere and double-click "OhKey.exe" there (runs from that folder)
        or the zip without "exe" and "OhKey.pyw" if you have Python (first run installs libraries by itself, ~1 minute)
Use:    right-click the purple keyboard icon at bottom-right (if hidden, click ^ next to the clock)
        - Auto / Manual / Off mode
        - Start with Windows (ticked = on; turned on by itself the first time you open Oh!Key)
        - Word lists, Log, Settings, Exit
If it does not open, see logs\error.txt

Before extracting: right-click the zip > Properties > tick Unblock > OK
(stops Smart App Control blocking the files)

macOS (experimental): download OhKey-vX.Y-mac.dmg, open it, drag Oh!Key to Applications,
        right-click > Open the first time (Gatekeeper), then allow Accessibility + Input Monitoring.
        Hotkeys are the same; the icon sits in the menu bar at the top of the screen.

Hotkeys (same on Windows and macOS; change them: Settings > Hotkeys > Change)
  Shift+Backspace        convert / undo the word just typed      Mac: Shift+Delete
  Ctrl+Shift+Backspace   convert the selected text               Mac: Control+Shift+Delete
  Ctrl+Alt+Z             pause / resume (before a password)      Mac: Control+Option+Z
  Right-click the icon   menu (Pause, modes, Settings);  left-click opens Settings
  Windows also accepts Ctrl+CapsLock = pause / resume (CapsLockKeys=0 turns it off).
  Alt+CapsLock = real Caps Lock, when "Turn off the Caps Lock key" is ticked (Settings > General).

Tray icon: teal/violet keyboard = Auto, green/blue = Manual, grey = Off.
Version: hover over the tray icon, or the first line of the tray menu.

Words it should not touch
  - Undo a wrong auto fix with Shift+Backspace right after it: Oh!Key learns that word and never
    changes it again (saved in ignore_words.txt; turn off with LearnFromUndo=0).
  - Standard password boxes of Windows programs are left alone. In browsers and some newer programs it cannot
    tell a password box, so press Ctrl+Alt+Z before typing a password.
  - Name-like words (Siriporn), repeated keys (kkkk), key runs (asdf) and codes (r2d2) are left alone.

Auto mode fixes WHILE you type: as soon as the letters cannot be the layout you are typing in,
it converts and switches the keyboard language, so the rest of the word comes out right.
It checks once more when you press Space, using built-in dictionaries
(dict\th_words.txt 62,000 Thai words, dict\en_words.txt 40,000 English words - see dict\SOURCES.txt).
A real word in the language you typed it in is never converted.
  Wrong conversion?  Shift+Backspace right after it, or Settings > Words > Never change
  Short words to always convert (e.g. www): add the target word to instant_words.txt
  Then tray menu > Reload settings and word lists.

Updating
  Right-click the icon > Update, or Settings > Updates > Update: one press. It downloads the new version from GitHub, compares it with
  the checksum GitHub gives, installs it and starts again. Oh!Key looks for new versions at start and every 6 hours
  (Settings > Updates > "Look for new versions by itself" turns that off).
  Something wrong with a new version?  Settings > Updates > Go back.
  Manual way: exit Oh!Key, extract the new zip over the old Oh!Key folder.
  The zip only contains *.default files, so your OhKey.ini and *.txt lists are kept.
  Delete a file to reset it; it is recreated from .default on next start.

Log (development, off by default): tray menu > Log, or LogLevel in OhKey.ini
  logs\OhKey.log (tab-separated, opens in Excel): time | type | app | before | after | rule
  AUTO   auto-converted
  UNDO   you pressed Shift+Backspace right after AUTO (= auto was wrong)
  MANUAL you converted by hotkey (= auto missed it)
  SELECT converted selected text
  SKIP   checked but not converted (level 2 only)
  Level 2 (almost every word you type, including passwords) works only in the Python version, never in OhKey.exe.

Limits
  - Apps running as Administrator are not affected unless Oh!Key also runs as admin.
  - Exclude apps (games, terminals, password managers) with ExcludeApps in OhKey.ini.
  - Keyboard layouts: US English + Thai Kedmanee.

v3.0 (26 Nov 2026)
  - New name: Oh!Key (was ThaiFix). Files: OhKey.exe / OhKey.pyw, repo OhKey-Changer.
    First start copies your ThaiFix settings and word lists, moves Start with Windows over,
    and offers to close the old ThaiFix if it is still running. Nothing in the old folder is deleted.
  - Shifted Thai keys count as Thai (:hegpvt -> ซ้ำเยอะ)
  - Numbers typed on the Thai layout are fixed (/ค -> 28)
  - The last word is also fixed when you press Enter (chat messages): ทำอะไรdyo + Enter -> ทำอะไรกัน

Make OhKey.exe yourself (for friends without Python): double-click installer\build_exe.bat
  (needs Python on your computer once). The file appears in the dist folder.

Fix popups not showing? / แจ้งเตือนไม่เด้ง?
  Turn popups on/off: right-click the icon > Options > Show fix popups
  Help + quick fix: right-click the icon > Options > Popups not showing? (help)
  Usual cause: Windows "Do not disturb" (bell with a "z" next to the clock). Windows also turns it on
  by itself while you play a game or use a full-screen app:
    Settings > System > Notifications > Do not disturb = Off, and
    "Turn on do not disturb automatically" > untick "When playing a game" / "full-screen mode".
  No sound, popup only: same page > click Python (or Oh!Key) > turn the sound off.
  Windows notifications appear on the MAIN display only (Settings > System > Display).
  While Windows hides notifications, Oh!Key shows its own box at the bottom-right of the main display.

v4.27 (30 Dec 2026)
  - User names and codes with a number stay as you typed them (Daniel800v, player123, 99daniel).
    WHY: 8, 0 and other number keys are also Thai letters, so at Space or Enter Daniel800v became ฏฟืรำสคจจอ, and searching for
    a person found nobody. In a test with 5,000 such names 965 were changed before, now 15.
    Thai words typed with number keys (กระจาย, บุคคล) are still fixed.

  ภาษาไทย
  - ชื่อผู้ใช้และรหัสที่มีตัวเลขอยู่ตามที่พิมพ์ (Daniel800v, player123, 99daniel)
    ทำไม: ปุ่มเลข เช่น 8 และ 0 เป็นตัวอักษรไทยด้วย พอกด Space หรือ Enter คำว่า Daniel800v จึงกลายเป็น ฏฟืรำสคจจอ
    แล้วค้นหาคนไม่เจอ ทดสอบชื่อแบบนี้ 5,000 ชื่อ เดิมโดนแก้ 965 ตอนนี้ 15
    คำไทยที่ใช้ปุ่มเลข (กระจาย, บุคคล) ยังแก้ให้เหมือนเดิม

v4.26 (27 Dec 2026)
  - Shift+Backspace also works after a click, an arrow key or another window: Oh!Key reads the last word from the screen, and
    fixes it if it is the word you just typed. Else the key deletes one letter, as before.
    WHY: Oh!Key had forgotten the word, so the key only deleted a letter and the word stayed wrong.
    How: it selects and copies those few letters for a moment and gives the clipboard its text back. A copied picture or file
    is never touched. Not in Excel, Google Sheets and File Explorer. The word can appear in the Windows clipboard history (Win+V).
  - After a click, clear English typed on the Thai keyboard is fixed while you type again (พำทนะำ = remote).
    WHY: v4.25 waited for Space with every word after a click, to leave Thai words alone. That was too much: many of these
    letters cannot be Thai at all. Now the first letter you type counts as the start of the word; only a vowel or tone
    mark that cannot start a Thai word means the middle of one.
  - Typing right after changing the window: Oh!Key notices the new window at the first key.
    WHY: it noticed up to 0.3 seconds late and could forget half a word.

  ภาษาไทย
  - Shift+Backspace ใช้ได้หลังคลิกเมาส์ กดลูกศร หรือสลับหน้าต่างด้วย Oh!Key จะอ่านคำล่าสุดจากหน้าจอ ถ้าเป็นคำที่คุณเพิ่งพิมพ์
    จะแก้ให้ ถ้าไม่ใช่ ปุ่มจะลบหนึ่งตัวเหมือนเดิม
    ทำไม: เดิม Oh!Key ลืมคำนั้นไปแล้ว ปุ่มจึงแค่ลบไปหนึ่งตัว และคำยังผิดอยู่
    วิธี: เลือกและก๊อปตัวอักษรไม่กี่ตัวนั้นแวบเดียว แล้วคืนข้อความที่คุณก๊อปไว้ ถ้าก๊อปรูปหรือไฟล์ไว้จะไม่แตะเลย
    ไม่ทำใน Excel, Google Sheets และ File Explorer คำนั้นอาจไปอยู่ในประวัติคลิปบอร์ดของ Windows (Win+V)
  - หลังคลิกเมาส์ คำอังกฤษชัดๆ ที่พิมพ์ด้วยแป้นไทยถูกแก้ระหว่างพิมพ์เหมือนเดิมแล้ว (พำทนะำ = remote)
    ทำไม: v4.25 รอ Space กับทุกคำหลังคลิก เพื่อไม่ให้ยุ่งกับคำไทย ซึ่งกว้างเกินไป เพราะหลายคำเป็นภาษาไทยไม่ได้อยู่แล้ว
    ตอนนี้นับตัวแรกที่พิมพ์เป็นต้นคำ เว้นแต่เป็นสระหรือวรรณยุกต์ที่ขึ้นต้นคำไทยไม่ได้ จึงถือว่าอยู่กลางคำ
  - พิมพ์ทันทีหลังสลับหน้าต่าง: Oh!Key รู้ตั้งแต่กดปุ่มแรก
    ทำไม: เดิมรู้ช้าได้ถึง 0.3 วินาที จึงอาจลืมไปครึ่งคำ

v4.25 (27 Dec 2026)
  - A Thai word is no longer turned into English in the middle (ว่ากระทบ became วjkditทบ).
    WHY: after a click or a change of window Oh!Key forgets the letters before. It then took the rest of the word, ่า, for the
    English "jk". Now it knows that no Thai word starts with such a letter, and waits for Space. In a test with 12,000 Thai words
    cut in the middle, 1,791 were changed before, now 70.
    After a click, English typed on the Thai keyboard is therefore fixed at Space, not while typing.
  - Update is one press: right-click > Update (or Settings > Updates > Update) looks for a new version and installs it at once.
    Nothing new: it says that you have the newest version. Oh!Key still never updates without your press.
    WHY: you had to press once to look and once more to install.
  - Settings are written more safely when several programs write at the same time.
    WHY: a test on a slow computer lost a setting: Oh!Key stopped waiting for its turn after 2 seconds.

  ภาษาไทย
  - คำไทยไม่ถูกแก้เป็นอังกฤษกลางคำอีก (เดิม ว่ากระทบ กลายเป็น วjkditทบ)
    ทำไม: หลังคลิกเมาส์หรือสลับหน้าต่าง Oh!Key จะลืมตัวอักษรที่อยู่ข้างหน้า เลยนึกว่า ่า ที่พิมพ์ต่อคือคำอังกฤษ "jk"
    ตอนนี้รู้แล้วว่าไม่มีคำไทยไหนขึ้นต้นด้วยตัวแบบนี้ และจะรอจนกด Space ทดสอบตัดคำไทยกลางคำ 12,000 คำ
    เดิมแก้ผิด 1,791 คำ ตอนนี้ 70 คำ
    หลังคลิก ถ้าพิมพ์อังกฤษด้วยแป้นไทย จึงจะแก้ให้ตอนกด Space ไม่ใช่ระหว่างพิมพ์
  - อัปเดตกดครั้งเดียว: คลิกขวา > อัปเดต (หรือ ตั้งค่า > อัปเดต > อัปเดต) จะหารุ่นใหม่แล้วติดตั้งให้เลย
    ถ้าไม่มีรุ่นใหม่ จะบอกว่าใช้รุ่นล่าสุดอยู่ และ Oh!Key ยังไม่อัปเดตเองถ้าคุณไม่กด
    ทำไม: เดิมต้องกดหาหนึ่งครั้ง แล้วกดติดตั้งอีกครั้ง
  - บันทึกค่าที่ตั้งไว้ได้แน่นขึ้นเมื่อหลายโปรแกรมเขียนพร้อมกัน
    ทำไม: เทสบนเครื่องที่ช้าทำค่าหาย เพราะ Oh!Key เลิกรอคิวหลัง 2 วินาที

v4.24 (27 Dec 2026)
  - A Thai word is no longer left half in English when the keyboard jumps to English and back by itself: at Space or Enter
    the whole word is put right (บjk'=jวงทyh'q becomes บ่างช่วงทั้งๆ). And when Oh!Key has just turned a word into Thai and
    the program falls back to English, the rest of the word goes on in Thai. A language key you press yourself always wins.
    WHY: Oh!Key repaired one English piece in a word, not two, so such a word stayed broken.
  - Numbers and longer English words inside a Thai word stay as typed (ราคา100บาท). WHY: they could turn into Thai letters.
  - Enter is no longer lost after such a repair. WHY: you had to press it twice.

  ภาษาไทย
  - คำไทยไม่ค้างเป็นอังกฤษครึ่งคำอีก เมื่อแป้นพิมพ์กระโดดไปอังกฤษแล้วกลับมาเอง: พอกด Space หรือ Enter จะแก้ให้ถูกทั้งคำ
    (บjk'=jวงทyh'q เป็น บ่างช่วงทั้งๆ) และถ้า Oh!Key เพิ่งแก้คำเป็นไทย แล้วโปรแกรมนั้นเด้งกลับเป็นอังกฤษ ตัวที่เหลือของคำจะเป็นไทยต่อ
    ถ้าคุณกดเปลี่ยนภาษาเอง จะเป็นไปตามที่คุณกดเสมอ
    ทำไม: เดิม Oh!Key ซ่อมท่อนอังกฤษในคำได้แค่ท่อนเดียว ถ้ามีสองท่อน คำนั้นจะค้างอยู่
  - ตัวเลขและคำอังกฤษยาวๆ ที่ติดกับคำไทยอยู่ตามที่พิมพ์ (ราคา100บาท) ทำไม: เดิมอาจกลายเป็นตัวอักษรไทย
  - ปุ่ม Enter ไม่หายหลังแก้คำแบบนี้ ทำไม: เดิมต้องกดสองครั้ง

v4.23 (24 Dec 2026)
  - Password boxes of Windows programs are left alone completely, also by the fix key: nothing is kept, changed, shown or learned.
    WHY: Shift+Backspace still worked there and could show the password in the popup or keep it in a word list on this computer.
    Please look once in Settings > Words > "Learned fixes" (new) and "Never change", and delete a password if you find one.
  - Updates: a file without a checksum from GitHub is deleted, not installed. Updates from a folder are gone.
    WHY: both could run a file nobody had checked. To try a version early: "Also get test versions".
  - New: Settings > Updates > "Look for new versions by itself". WHY: the folder was the only way to turn the check off.
  - Settings cannot get lost when the Settings window and Oh!Key write at the same moment. WHY: they could overwrite each other.
  - The Mac app notices new versions. WHY: it always said "newest version".
  - The Macropad page loads no fonts from Google. WHY: opening it told Google your internet address.
  - tests/guards.py tries each safety guard for real. WHY: some tests still passed when a guard was taken out.

  ภาษาไทย
  - ช่องรหัสผ่านของโปรแกรม Windows จะไม่ถูกยุ่งเลย รวมถึงตอนกดปุ่มแก้: ไม่เก็บ ไม่แก้ ไม่โชว์ ไม่จำ
    ทำไม: เดิม Shift+Backspace ยังทำงานในช่องนั้น รหัสอาจโชว์ในกล่องแจ้ง หรือถูกจำไว้ในรายการคำในเครื่องนี้
    ช่วยดูหนึ่งครั้งที่ ตั้งค่า > รายการคำ > "แก้ที่จำไว้" (ใหม่) และ "ห้ามเปลี่ยน" ถ้าเจอรหัสผ่านให้ลบออก
  - อัปเดต: ไฟล์ที่ GitHub ไม่มีค่าตรวจให้จะถูกลบ ไม่ติดตั้ง และเอาการอัปเดตจากโฟลเดอร์ออก
    ทำไม: ทั้งสองทางอาจรันไฟล์ที่ไม่มีใครตรวจ ถ้าอยากลองรุ่นใหม่ก่อน ใช้ "รับเวอร์ชันทดสอบด้วย"
  - ใหม่: ตั้งค่า > อัปเดต > "เช็กเวอร์ชันใหม่ให้เอง" ทำไม: เดิมโฟลเดอร์เป็นทางเดียวที่ปิดการเช็กได้
  - ค่าที่ตั้งไว้ไม่หายเมื่อหน้าตั้งค่ากับ Oh!Key เขียนพร้อมกัน ทำไม: เดิมเขียนทับกันได้
  - แอปบน Mac รู้ว่ามีเวอร์ชันใหม่ ทำไม: เดิมบอกว่าใหม่ล่าสุดเสมอ
  - หน้า Macropad ไม่โหลดฟอนต์จาก Google ทำไม: การเปิดหน้านั้นทำให้ Google เห็นที่อยู่อินเทอร์เน็ตของคุณ
  - tests/guards.py ลองตัวป้องกันแต่ละจุดจริงๆ ทำไม: เทสเดิมบางข้อยังผ่านทั้งที่ถอดตัวป้องกันออก

v4.22 (24 Dec 2026)
  - Fewer wrong changes: English with signs (do? first:), joined words (bag-of-words, feature/login, run.sh), codes (A100), ไป-กลับ
    typed on the Thai keyboard, and English words with one key wrong stay as typed.
    WHY: a new benchmark types whole dictionaries and found text that was typed right and still changed (docs/BENCHMARK.md).
  - Special terms (cfo, ivf, csv) and Thai short forms (สส, สธ, ททท) are left alone. WHY: Oh!Key cannot know the special words of
    every job. The price: a few short Thai words typed alone on the wrong keyboard (แรก, แฟน) need Shift+Backspace.
  - Thai names and rare words stay (แนท is not com; คัตซินา, บอร์โน). WHY: found by typing 50,773 words of the Royal Society
    dictionary and similar lists.
  - Fixed now: numbers typed on the Thai keyboard with 2 or 3 in them (12,480), names with capitals (Windows), file_name, "ไม่?".
    WHY: the keys 2 and 3 type / and - on the Thai keyboard, so such numbers came out half right.
  - Korean is fixed by itself on Space or Enter, with a popup, in both directions ("dkssud" -> "안녕").
    WHY: in v4.21 you had to know a key and press it after every word, and nothing on the screen said so.
  - Chinese and Japanese are out of Settings > Typing languages. If one of them was chosen, Oh!Key fixes nothing until you
    choose another language. WHY: you must choose the characters yourself every time, so Oh!Key cannot fix these by itself.
  - Holding the fix key (Shift+Backspace) counts as one press. WHY: a key held a little too long deleted letters before the word.
  - A test types whole lines in Notepad and Chrome on a real Windows in all six languages.
    WHY: nobody on this project types the other five every day. A language that fails is not offered.

  ภาษาไทย
  - แก้ผิดน้อยลง: อังกฤษที่มีเครื่องหมาย (do? first:) คำที่ต่อกัน (bag-of-words, feature/login, run.sh) รหัส (A100) ไป-กลับ ที่พิมพ์ด้วยแป้นไทย
    และคำอังกฤษที่พิมพ์ผิดหนึ่งตัว จะอยู่เหมือนที่พิมพ์
    ทำไม: ชุดวัดผลใหม่พิมพ์คำทั้งพจนานุกรม และพบข้อความที่พิมพ์ถูกแต่โดนแก้ (docs/BENCHMARK.md)
  - ไม่แตะศัพท์เฉพาะ (cfo, ivf, csv) และตัวย่อไทย (สส, สธ, ททท) ทำไม: Oh!Key ไม่มีทางรู้ศัพท์ของทุกอาชีพ
    แลกกับคำไทยสั้นบางคำที่พิมพ์ผิดแป้นเดี่ยวๆ (แรก, แฟน) ต้องกด Shift+Backspace เอง
  - ชื่อและคำไทยที่ไม่ค่อยพบอยู่เหมือนเดิม (แนท ไม่ใช่ com, คัตซินา, บอร์โน)
    ทำไม: เจอจากการพิมพ์คำในพจนานุกรมราชบัณฑิตยสถานและรายการใกล้เคียง 50,773 คำ
  - แก้ให้เพิ่ม: ตัวเลขที่มี 2 หรือ 3 ตอนแป้นเป็นไทย (12,480) ชื่อที่มีตัวใหญ่ (Windows) file_name และ "ไม่?"
    ทำไม: ปุ่ม 2 กับ 3 บนแป้นไทยพิมพ์เป็น / กับ - ตัวเลขแบบนี้จึงแก้ได้แค่ครึ่งเดียว
  - เกาหลีแก้ให้เองเมื่อกด Space หรือ Enter มีกล่องแจ้ง และแก้ได้ทั้งสองทาง ("dkssud" -> "안녕")
    ทำไม: ใน v4.21 ต้องรู้ว่ามีปุ่มแก้และต้องกดหลังทุกคำ แต่หน้าจอไม่บอกอะไรเลย
  - เอาจีนกับญี่ปุ่นออกจาก ตั้งค่า > ภาษาที่พิมพ์ ถ้าเคยเลือกไว้ Oh!Key จะไม่แก้อะไรจนกว่าจะเลือกภาษาอื่น
    ทำไม: สองภาษานี้ต้องเลือกตัวอักษรเองทุกครั้ง Oh!Key จึงแก้ให้เองไม่ได้
  - กดปุ่มแก้ (Shift+Backspace) ค้างนับเป็นครั้งเดียว ทำไม: เดิมค้างนานไปนิดเดียวก็ลบตัวอักษรก่อนหน้าคำนั้นด้วย
  - มีชุดทดสอบพิมพ์ทั้งบรรทัดใน Notepad และ Chrome บน Windows จริงครบ 6 ภาษา
    ทำไม: ทีมนี้ไม่มีใครพิมพ์อีก 5 ภาษาเป็นประจำ ภาษาที่ไม่ผ่านจะไม่เปิดให้ใช้

v4.21 (24 Dec 2026)
  - Korean, Japanese and Chinese (Pinyin), new and being tried out: Settings > Typing languages. Typed "nihao" in English? Press
    Shift+Backspace right after it: Oh!Key deletes it, turns on the input method of Windows and types the same keys again.
    WHY: these languages are typed through an input method, so changing letter for letter cannot work. Oh!Key does not do it
    by itself, because "women", "can" and "me" are good English and good pinyin.
  - Fixed: in Notepad and other classic text boxes the space before a word could disappear ("hello" typed in Thai).
    WHY: such a box refuses a tone mark without a consonant, but Oh!Key counted it and deleted one letter too many.
  - Settings > General: after you choose another language the window stays on that page, in the same place.
    WHY: it could jump to a tool, and a wrong choice was hard to change back in a language you cannot read.
  - Tools > Not in use shows only tools you can turn on. WHY: the list was full of "Coming soon" cards nobody could use.
  - Version numbers have two digits after the dot from now on (4.21, 4.22). WHY: easier to put in order.

  ภาษาไทย
  - เกาหลี ญี่ปุ่น และจีน (พินอิน) ใหม่ กำลังลองใช้: ตั้งค่า > ภาษาที่พิมพ์ พิมพ์ "nihao" ไปเป็นอังกฤษ กด Shift+Backspace ทันที
    Oh!Key จะลบคำเดิม เปิดตัวช่วยพิมพ์ของ Windows แล้วพิมพ์ปุ่มเดิมซ้ำให้
    ทำไม: ภาษาเหล่านี้พิมพ์ผ่านตัวช่วยพิมพ์ แก้ทีละตัวอักษรไม่ได้ และไม่แก้เองเพราะ "women", "can", "me" ถูกทั้งอังกฤษและพินอิน
  - แก้แล้ว: ใน Notepad และช่องพิมพ์แบบเก่า ช่องว่างหน้าคำอาจหายไป (พิมพ์ hello ตอนแป้นเป็นไทย)
    ทำไม: ช่องแบบนี้ไม่รับวรรณยุกต์ที่ไม่มีพยัญชนะ แต่ Oh!Key ยังนับ จึงลบเกินไปหนึ่งตัว
  - ตั้งค่า > ทั่วไป: เลือกภาษาแล้วยังอยู่หน้าเดิม ตำแหน่งเดิม
    ทำไม: เดิมอาจเด้งไปหน้าเครื่องมือ ถ้าเลือกผิดเป็นภาษาที่อ่านไม่ออกจะเปลี่ยนกลับยาก
  - เครื่องมือ > ไม่ได้ใช้ แสดงเฉพาะอันที่กดเปิดได้ ทำไม: เดิมเต็มไปด้วย "เร็วๆ นี้" ที่ไม่มีใครใช้ได้
  - เลขรุ่นมีสองหลักหลังจุดตั้งแต่รุ่นนี้ (4.21, 4.22) ทำไม: เรียงลำดับง่ายกว่า

v4.2 (23 Dec 2026)
  - Safer: OhKey.exe can no longer write down every word, only the words it fixes. Its update address is built in. Programs of
    Windows are started by their full path. Other web sites cannot show the macropad page inside their own.
    WHY: Oh!Key reads the keyboard, so nobody may be able to use it against the person at the computer.
  - Network priority: "Put it back to how it was before Oh!Key". Oh!Key also asks when you turn the tool off or remove Oh!Key.
    WHY: the order is a setting of Windows and stayed there after Oh!Key was removed, without a word.
  - Settings > General looks like the tools: one question first (fix automatically, only when I press a key, do nothing),
    then switches. The interface language is at the top. WHY: "Paused" was a separate box next to "Auto", so both could look on.
  - Clearer words everywhere: "Stop fixing" / "Start fixing" (was Pause / Resume), "Typing languages" (was Layouts),
    "Shortcuts" (was Hotkeys), "Change keys" (was Keys).
    WHY: "Pause" sounded as if all of Oh!Key stopped, but only the fixing does; Keys and Hotkeys were easy to mix up.

  ภาษาไทย
  - ปลอดภัยขึ้น: OhKey.exe บันทึกทุกคำที่พิมพ์ไม่ได้อีกแล้ว ได้แค่คำที่มันแก้ ที่อยู่อัปเดตฝังไว้ในโปรแกรม เรียกโปรแกรมของ
    Windows ด้วยที่อยู่เต็ม และเว็บอื่นเอาหน้า macropad ไปซ้อนในหน้าตัวเองไม่ได้
    ทำไม: Oh!Key อ่านแป้นพิมพ์ จึงต้องไม่มีใครเอาไปใช้ทำร้ายคนที่นั่งหน้าเครื่องได้
  - Network priority: กด "คืนค่าเหมือนก่อนมี Oh!Key" ได้ และ Oh!Key จะถามเมื่อปิดเครื่องมือนี้หรือลบ Oh!Key
    ทำไม: ลำดับเน็ตเป็นค่าของ Windows เดิมจะค้างอยู่หลังลบ Oh!Key โดยไม่บอก
  - ตั้งค่า > ทั่วไป หน้าตาเหมือนเครื่องมือ: ถามข้อเดียวก่อน (แก้ให้อัตโนมัติ, แก้เมื่อกดปุ่ม, ไม่ต้องทำอะไร) แล้วเป็นสวิตช์
    และภาษาของโปรแกรมอยู่บนสุด ทำไม: "หยุดชั่วคราว" เคยเป็นช่องแยกข้าง "อัตโนมัติ" จึงดูเหมือนเปิดพร้อมกันได้
  - ใช้คำที่ชัดขึ้น: "หยุดแก้คำ" / "เริ่มแก้คำ" (เดิม Pause / Resume), "ภาษาที่พิมพ์" (เดิม แป้นภาษา), "คีย์ลัด", "เปลี่ยนปุ่ม"
    ทำไม: "หยุดชั่วคราว" ฟังเหมือน Oh!Key หยุดทั้งโปรแกรม ทั้งที่หยุดแค่การแก้คำ

v4.1 (23 Dec 2026)
  - Right-click menu: "Exit Oh!Key" is now "Exit". WHY: the menu already starts with the name.
    "Tools..." and "Settings..." lose their dots. WHY: they told nobody anything.
  - "Report a wrong fix..." is gone. WHY: nobody could tell what it was for, and the person using Oh!Key does not need it:
    undo a wrong fix (Shift+Backspace, or click the box) and Oh!Key never changes that word again. It was also the only thing
    that could send typed words out of the computer.
  - Settings > Layouts: Russian, Ukrainian, Arabic and Hebrew with English (new, being tried out). Fixed on Space or Enter.
    Thai works exactly as before. WHY: the same mistake happens on every computer with two keyboards.
  - Mouse buttons: one click can press several keys one after another, e.g. Ctrl+C, then Ctrl+V. Keys together (Alt+A+B)
    can also be picked from a list. WHY: some things take two shortcuts, and a list helps when a key cannot be pressed.

  ภาษาไทย
  - เมนูคลิกขวา: "ปิด Oh!Key" เหลือแค่ "ออก" ทำไม: บรรทัดบนสุดของเมนูบอกชื่ออยู่แล้ว
    "เครื่องมือ..." และ "ตั้งค่า..." ไม่มีจุดแล้ว ทำไม: จุดไม่ได้บอกอะไรใคร
  - เอา "รายงานคำที่แก้ผิด..." ออก ทำไม: ดูไม่ออกว่ามีไว้ทำอะไร และคนใช้ไม่จำเป็นต้องใช้ แค่ย้อนกลับคำที่แก้ผิด
    (Shift+Backspace หรือคลิกกล่อง) Oh!Key ก็จะไม่แก้คำนั้นอีก และมันเป็นอย่างเดียวที่ส่งคำที่พิมพ์ออกจากเครื่องได้
  - ตั้งค่า > แป้นภาษา: รัสเซีย ยูเครน อาหรับ และฮีบรู คู่กับอังกฤษ (ใหม่ กำลังลองใช้) แก้ตอนกด Space หรือ Enter
    ภาษาไทยทำงานเหมือนเดิม ทำไม: คอมที่มีสองแป้นภาษาพลาดแบบเดียวกันทุกที่
  - ปุ่มเมาส์: คลิกเดียวกดหลายปุ่มตามลำดับได้ เช่น Ctrl+C แล้ว Ctrl+V และปุ่มที่กดพร้อมกัน (Alt+A+B) เลือกจากรายการได้
    ทำไม: บางงานต้องใช้สองคีย์ลัด และรายการช่วยได้เมื่อกดปุ่มนั้นไม่ได้

v4.0 (23 Dec 2026)
  - Right-click the Oh!Key icon > Check for updates. It looks where Settings > Updates says (test versions too, if ticked)
    and tells the result. A new version is installed only when you then choose Update.
    WHY: the line appeared only after Oh!Key had found a version by itself, so checking meant opening Settings.
  - Keep awake asks "When?": until I turn it off, every day at set times (from - to, as many
    as you want, also past midnight), only on a date (from a calendar, even one day a year:
    after it, it goes off by itself), or every week on chosen days.
    Dates and weeks can be all day or only at set times.
    WHY: people often need it for one day only, and had to remember to switch it on and off.
    The choice of 1, 2, 4 or 8 hours is gone; set times take its place. WHY: it counted from the click,
    not from when the computer was turned on, so the end time was hard to guess.
  - Settings > Updates: the Update button no longer appears in the place of "Check again".
    WHY: a click on "Check again" could land on Update and start it.
  - No internet: the check says so. WHY: it said "You have the newest version".
  - Panel: a long device name no longer runs into its battery bar. Tools: a fast turn of the mouse wheel scrolls further.

  ภาษาไทย
  - คลิกขวาที่ไอคอน Oh!Key > ตรวจหาอัปเดต โดยตรวจตามที่เลือกไว้ใน Settings > Updates (รวมรุ่นทดสอบถ้าติ๊กไว้) แล้วบอกผล
    จะติดตั้งเมื่อคุณกดอัปเดตเองเท่านั้น
    ทำไม: เดิมบรรทัดนี้ขึ้นเฉพาะตอนที่ Oh!Key เจอรุ่นใหม่เอง จะตรวจเองต้องเข้า Settings
  - Keep awake ถามว่า "ใช้เมื่อไร": จนกว่าจะปิดเอง, ทุกวันตามเวลา (กี่โมงถึงกี่โมง มีได้หลายช่วง
    ข้ามเที่ยงคืนได้), เฉพาะวันที่เลือกจากปฏิทิน (วันเดียวทั้งปีก็ได้ พ้นวันแล้วปิดเอง)
    หรือทุกสัปดาห์ในวันที่เลือก โดยวันที่เลือกใช้ทั้งวันหรือเฉพาะช่วงเวลาก็ได้
    ทำไม: หลายครั้งอยากใช้แค่วันเดียว เดิมต้องจำมาเปิดปิดเอง
    ตัวเลือก 1, 2, 4, 8 ชั่วโมงเอาออกแล้ว ใช้ช่วงเวลาแทน ทำไม: มันนับจากตอนกด ไม่ใช่ตอนเปิดคอม จึงเดายากว่าจะปิดเมื่อไร
  - Settings > Updates: ปุ่มอัปเดตไม่ขึ้นมาแทนที่ปุ่ม "ตรวจอีกครั้ง" แล้ว
    ทำไม: กดตรวจอยู่ดีๆ อาจไปโดนปุ่มอัปเดต
  - ถ้าไม่มีเน็ตจะบอกว่าตรวจไม่ได้ ทำไม: เดิมบอกว่าเป็นรุ่นล่าสุดแล้ว
  - หน้าต่างเล็ก: ชื่ออุปกรณ์ยาวๆ ไม่ทับแถบแบตแล้ว และหน้าเครื่องมือหมุนล้อเมาส์เร็วๆ เลื่อนได้ไกลขึ้น

v3.99 (23 Dec 2026)
  - Network priority is simpler: one card at the top with each connection, its number and which one is in use. The same
    thing is no longer said twice, the smallest number comes first, and the log appears only after a check or a change.
    WHY: the page said too much, and the number the computer is set to was at the very bottom.
  - It also shows the number saved for a card that is not plugged in now, and says when no number was ever set.
    WHY: Windows lists only the cards that are plugged in, so a USB Wi-Fi disappeared from the page with its number.
  - When the number set earlier could lose to a new network card, the page says so. Press the same choice again to fix it.
    WHY: older versions of Oh!Key and other programs wrote 50. Windows can give a new card a lower number than that, or a higher one.

  ภาษาไทย
  - Network priority อ่านง่ายขึ้น: มีกรอบเดียวด้านบน บอกการ์ดแต่ละแบบ เรียงจากเลขน้อยไปมาก และอันไหนใช้อยู่ ตัดข้อความซ้ำออก
    และบันทึกจะขึ้นเมื่อกดเช็กหรือเปลี่ยนแล้วเท่านั้น
    ทำไม: เดิมหน้านี้บอกหลายเรื่องเกินไป และเลขที่ตั้งไว้อยู่ล่างสุด
  - แสดงเลขของการ์ดที่ไม่ได้เสียบอยู่ด้วย และบอกถ้ายังไม่เคยตั้งเลข
    ทำไม: Windows บอกเฉพาะการ์ดที่เสียบอยู่ พอถอด USB Wi-Fi เลขของมันจึงหายไปจากหน้านี้
  - ถ้าเลขที่ตั้งไว้เดิมอาจแพ้การ์ดเน็ตตัวใหม่ หน้านี้จะบอก กดตัวเลือกเดิมซ้ำเพื่อแก้ได้
    ทำไม: Oh!Key รุ่นเก่าและโปรแกรมอื่นตั้งไว้ที่ 50 ซึ่ง Windows อาจให้เลขการ์ดใหม่น้อยกว่าหรือมากกว่านั้นก็ได้

v3.98 (23 Dec 2026)
  - Network priority says first how this computer is set, then what it uses now. New: a "Check again" button, the numbers
    Windows gives for each card, and a short log of what was read and changed.
    WHY: "Using now: Cable" does not tell which order is set, and nobody could see whether a change really worked.
  - Network priority shows an order that was set with another program, and says so.
    WHY: it knew only its own numbers and wrongly said "Let Windows choose" on such a computer.
  - Fixed: the mouse wheel stopped working in the list of tools after Device batteries was opened.

  ภาษาไทย
  - Network priority บอกก่อนว่าเครื่องนี้ตั้งไว้แบบไหน แล้วค่อยบอกว่าตอนนี้ใช้อะไร เพิ่มปุ่ม "เช็กอีกครั้ง" ค่าที่ Windows
    ตอบของการ์ดแต่ละใบ และบันทึกสั้นๆ ว่าอ่านและเปลี่ยนอะไรไป
    ทำไม: "ตอนนี้ใช้: สายแลน" ไม่ได้บอกว่าตั้งลำดับไว้แบบไหน และดูไม่ออกว่าเปลี่ยนสำเร็จจริงไหม
  - Network priority แสดงลำดับที่ตั้งไว้ด้วยวิธีอื่นได้ถูกต้อง และบอกว่าไม่ได้ตั้งจาก Oh!Key
    ทำไม: เดิมรู้จักเฉพาะเลขที่ตัวเองตั้ง จึงขึ้นว่า "ให้ Windows เลือกเอง" ทั้งที่เครื่องนั้นตั้งลำดับไว้แล้ว
  - แก้: ล้อเมาส์เลื่อนรายการเครื่องมือไม่ได้หลังเปิดหน้า Device batteries

v3.97 (23 Dec 2026)
  - Network priority finds the Windows programs it runs as administrator more safely: it asks Windows itself.
    WHY: v3.96 read the folder from a setting that another program could change before starting Oh!Key.
  - Network priority says what the real Windows box looks like: publisher Microsoft Windows. Anything else: press No.
    It also says why administrator rights are needed: Windows requires them to change the network order.
    WHY: "press Yes" alone teaches people to accept any box.

  ภาษาไทย
  - Network priority หาโปรแกรมของ Windows ที่ต้องรันด้วยสิทธิ์ผู้ดูแลได้ปลอดภัยขึ้น โดยถามจาก Windows โดยตรง
    ทำไม: v3.96 อ่านที่อยู่โฟลเดอร์จากค่าที่โปรแกรมอื่นอาจแก้ได้ก่อนเปิด Oh!Key
  - Network priority บอกวิธีดูกล่องขออนุญาตของจริง: ผู้เผยแพร่ต้องเป็น Microsoft Windows ถ้าเป็นชื่ออื่นให้กด No
    และบอกเหตุผลที่ต้องใช้สิทธิ์ผู้ดูแล: Windows กำหนดไว้สำหรับการเปลี่ยนลำดับเน็ต
    ทำไม: ถ้าบอกแค่ "กด Yes" คนจะชินกับการกดรับทุกกล่อง

v3.96 (23 Dec 2026)
  - Changing the network order is safer: the commands go straight to Windows, with no file in between.
    WHY: the commands that need administrator rights went through a small file in the Temp folder. Another
    program on the computer could have changed that file while the Windows permission box was open.
  - Updates are checked before they run: the file must come from this project on GitHub and match GitHub's
    SHA-256 checksum. If not, it is deleted and nothing runs.
    WHY: Oh!Key trusted whatever it downloaded.
  - Macropad settings files are checked: a .json file from someone else can no longer run code in the page.
    WHY: the page showed values from the file as they were.
  - The "every word" log turns itself down: it goes back to "Conversions only" each time Oh!Key starts.
    WHY: it is for short tests and can hold passwords, but stayed on until you remembered it.
  - Building and the web site: the build uses exact versions with checksums, other sites cannot show our web
    tools inside their own page, and SECURITY.md says how to report a problem privately.
    WHY: Oh!Key reads what you type, so nobody else's code may slip in.

  ภาษาไทย
  - เปลี่ยนลำดับเน็ตปลอดภัยขึ้น: ส่งคำสั่งให้ Windows โดยตรง ไม่มีไฟล์คั่นกลาง
    ทำไม: เดิมคำสั่งที่ใช้สิทธิ์ผู้ดูแลส่งผ่านไฟล์เล็กๆ ในโฟลเดอร์ Temp
    โปรแกรมอื่นในเครื่องอาจแก้ไฟล์นั้นได้ระหว่างที่กล่องขออนุญาตของ Windows เปิดอยู่
  - ตรวจไฟล์อัปเดตก่อนเปิดใช้: ไฟล์ต้องมาจากโปรเจกต์นี้บน GitHub และตรงกับรหัส SHA-256 ของ GitHub
    ถ้าไม่ตรงจะลบทิ้งและไม่เปิด
    ทำไม: เดิม Oh!Key เชื่อไฟล์ที่ดาวน์โหลดมาทันที
  - ตรวจไฟล์ตั้งค่า macropad ก่อนเปิด: ไฟล์ .json จากคนอื่นสั่งรันโค้ดในหน้าไม่ได้แล้ว
    ทำไม: เดิมหน้านี้แสดงค่าจากไฟล์ตามที่เขียนมาทั้งหมด
  - บันทึกแบบ "ทุกคำ" ลดระดับเอง: กลับเป็นแบบ "เฉพาะคำที่แปลง" ทุกครั้งที่เปิด Oh!Key
    ทำไม: มีไว้ทดสอบสั้นๆ และอาจมีรหัสผ่านติดไป แต่เดิมเปิดค้างจนกว่าจะนึกได้
  - ขั้นตอนสร้างไฟล์และเว็บ: ใช้ส่วนประกอบรุ่นที่ระบุแน่นอนพร้อมรหัสตรวจ
    เว็บอื่นเอาเครื่องมือของเราไปแสดงซ้อนในหน้าตัวเองไม่ได้ และมี SECURITY.md บอกวิธีแจ้งช่องโหว่แบบส่วนตัว
    ทำไม: Oh!Key อ่านสิ่งที่คุณพิมพ์ จึงต้องไม่มีโค้ดของคนอื่นแอบเข้ามา

v3.95 (23 Dec 2026)
  - A tool that needs administrator rights now says so: a shield on its card, before you turn it on, and a line on its
    page that says when. Today that is only Network priority, and only when you change the order.
    WHY: a Windows permission box you did not expect looks alarming, and on an office computer you may not have the
    rights at all.
  - New web tool: MP3 volume. Makes every song equally loud without losing quality; listen before and after, many files
    at once. The files stay on your computer and the originals are not changed.
    WHY: songs from different places are never equally loud, so you keep reaching for the volume.

  ภาษาไทย
  - เครื่องมือที่ต้องใช้สิทธิ์ผู้ดูแล (admin) จะบอกไว้เลย มีรูปโล่ที่การ์ดก่อนเปิดใช้ และในหน้าของมันบอกว่าใช้ตอนไหน
    ตอนนี้มีแค่ Network priority และใช้เฉพาะตอนเปลี่ยนลำดับ
    ทำไม: กล่องขออนุญาตของ Windows ที่ขึ้นมาโดยไม่รู้ล่วงหน้าทำให้ตกใจ และคอมที่ทำงานอาจไม่มีสิทธิ์นี้
  - เครื่องมือเว็บใหม่: ปรับเพลงให้ดังเท่ากัน ไม่เสียคุณภาพ ฟังเทียบก่อนและหลังได้ ทำทีละหลายไฟล์ได้
    ไฟล์อยู่ในเครื่องคุณ และไม่แก้ไฟล์เดิม
    ทำไม: เพลงจากหลายที่ดังไม่เท่ากัน ต้องคอยปรับเสียงตลอด

v3.94 (23 Dec 2026)
  - Update from the panel: click the Oh!Key icon, and when a new version is out there is one line with an
    Update button. Oh!Key also looks for a new version when you open the panel (at most every 10 minutes).
    WHY: you had to open Settings > Updates every time, because Oh!Key itself only looked every 6 hours.
  - Device batteries: "Full today" shows only when Oh!Key saw the level go up. A device that says 100% the
    first time it is seen is no longer taken as just charged.
    WHY: its batteries may be months old, so the days counted and the days left were wrong.
  - One rule for every tool: the star puts its icon in Quick access, Device batteries included. Batteries and Macropad
    Setup also have live information; that is a card at the top with its own switch (Settings > Tools).
    WHY: some tools had a star and some did not, and a starred tool was sometimes an icon and sometimes a card.
  - At the bottom of that panel, All tools and Settings are now signs (tiles and a gear). Point at one to see its name.
    WHY: two blue links looked like a web page, not like a finished app.
  - The Tools web site shows the same icons as the program, and the program's icons got the same rounded corners.
    WHY: the web site still had its own, older drawings, so the same tool looked like two different ones.
  - Settings > Keys no longer talks about scripts and the Startup folder. WHY: most people do not know what they are.

  ภาษาไทย
  - อัปเดตจากหน้าต่างไอคอนได้เลย: คลิกไอคอน Oh!Key ถ้ามีเวอร์ชันใหม่จะมีหนึ่งบรรทัดพร้อมปุ่มอัปเดต และ Oh!Key จะเช็กเวอร์ชันใหม่ตอนเปิดหน้าต่างนี้ด้วย (ไม่เกิน 10 นาทีครั้ง)
    ทำไม: เดิมต้องเข้า ตั้งค่า > Updates ทุกรอบ เพราะ Oh!Key เช็กเองทุก 6 ชั่วโมงเท่านั้น
  - แบตอุปกรณ์: ขึ้นว่า "เต็มวันนี้" เฉพาะเมื่อ Oh!Key เห็นค่าเพิ่มขึ้นจริง อุปกรณ์ที่เห็นครั้งแรกแล้วเป็น 100% จะไม่ถือว่าเพิ่งชาร์จหรือเปลี่ยนแบต
    ทำไม: แบตอาจใช้มาหลายเดือนแล้ว จำนวนวันที่นับและวันที่เหลือจึงผิด
  - กฎเดียวกันทุกเครื่องมือ: กดดาวแล้วขึ้นเป็นไอคอนในเข้าถึงด่วน รวมถึงแบตอุปกรณ์ ส่วนแบตและ Macropad Setup มีข้อมูลสดด้วย
    จึงมีการ์ดสถานะบนสุดที่เปิดปิดด้วยสวิตช์ของตัวเอง (ตั้งค่า > เครื่องมือ)
    ทำไม: บางเครื่องมือมีดาว บางอันไม่มี และกดดาวแล้วบางอันเป็นไอคอน บางอันเป็นการ์ด
  - ด้านล่างของหน้าต่างนั้น เครื่องมือทั้งหมดและตั้งค่าเปลี่ยนเป็นรูป (ช่องสี่เหลี่ยมและเฟือง) ชี้เมาส์แล้วชื่อจะขึ้น
    ทำไม: ลิงก์สีฟ้าสองอันดูเหมือนหน้าเว็บ ไม่เหมือนแอปที่เรียบร้อย
  - เว็บเครื่องมือใช้ไอคอนเดียวกับในโปรแกรมแล้ว และไอคอนในโปรแกรมมุมโค้งเหมือนบนเว็บ
    ทำไม: เว็บยังใช้รูปเก่าของตัวเอง เครื่องมือเดียวกันจึงดูเหมือนคนละอัน
  - หน้าเปลี่ยน/ปิดปุ่มไม่พูดถึงสคริปต์กับโฟลเดอร์ Startup แล้ว ทำไม: คนส่วนใหญ่ไม่รู้ว่าคืออะไร

v3.93 (23 Dec 2026)
  - Device batteries shows by itself when you click the Oh!Key icon, as soon as the tool is on. No star to press;
    a switch on its card and on its page shows or hides it. Hidden, it keeps its place, and low-battery warnings still come.
    WHY: it is something you look at, not something you open, so having to add it to Quick access first made no sense.
  - Network priority: you can choose before the other connection exists. On a computer with only a cable, choose
    "Wi-Fi first" now, and a USB Wi-Fi plugged in later is used first by itself. WHY: v3.92 said there was nothing to
    choose, so you could not prepare for the day you need Wi-Fi, e.g. in a power cut.
  - It finds network cards by what Windows says they are, not by their name, and leaves out VPN and virtual ones; the
    order also covers IPv6. WHY: a renamed card, or Windows in another language, could be missed, and IPv6 traffic
    kept its old order.
  - New icons for Mouse buttons and Macropad Setup, and every tool icon now has smooth edges.
    WHY: the lines were thin and jagged, and at small sizes it was hard to see what they were.
  - In Thai, Network priority and Macropad Setup keep their English names; the descriptions are in Thai.
    WHY: there is no everyday Thai word for them, so the Thai names were harder to understand, not easier.

  ภาษาไทย
  - แบตอุปกรณ์แสดงเองเมื่อคลิกไอคอน Oh!Key ทันทีที่เปิดเครื่องมือ ไม่ต้องกดดาว มีสวิตช์แสดง/ซ่อนที่การ์ดและในหน้าของมัน
    ซ่อนแล้วลำดับเดิมไม่หาย และยังเตือนแบตต่ำตามปกติ
    ทำไม: แบตเป็นสิ่งที่ไว้ดู ไม่ใช่สิ่งที่ต้องกดเปิด จึงไม่ควรต้องเพิ่มเข้าเข้าถึงด่วนก่อน
  - Network priority: เลือกไว้ล่วงหน้าได้ เครื่องที่มีแค่สายแลนเลือก "ใช้ Wi-Fi ก่อน" ไว้ พอเสียบตัวรับ Wi-Fi ทีหลังจะใช้ก่อนให้เอง
    ทำไม: v3.92 บอกว่าไม่มีอะไรต้องเลือก จึงเตรียมไว้ก่อนไม่ได้ เช่น เผื่อวันไฟดับ
  - หาการ์ดเน็ตจากชนิดที่ Windows บอก ไม่ใช่จากชื่อ ไม่นับ VPN กับการ์ดเสมือน และจัดลำดับ IPv6 ด้วย
    ทำไม: การ์ดที่เปลี่ยนชื่อหรือ Windows ภาษาอื่นอาจหาไม่เจอ และเน็ตแบบ IPv6 ยังใช้ลำดับเดิม
  - ไอคอนใหม่ของปุ่มเมาส์และ Macropad Setup และไอคอนเครื่องมือทุกอันขอบเรียบแล้ว
    ทำไม: เส้นบางและขอบหยัก ขนาดเล็กแล้วดูไม่ออกว่าเป็นอะไร
  - หน้าภาษาไทยใช้ชื่ออังกฤษกับ Network priority และ Macropad Setup ส่วนคำอธิบายเป็นไทย
    ทำไม: ไม่มีคำไทยที่คนใช้กันจริง ชื่อไทยเดิมจึงเข้าใจยากกว่า

v3.92 (23 Dec 2026)
  - Replaces v3.91, which was withdrawn: it went out to everyone before it was tried.
  - Keep awake: one On / Off switch. When it is on you choose when it goes off by itself; the chosen time is
    filled and ticked, and the top line says "On until 15:20". When the time is up only the switch goes off; the
    tool stays in Quick access. If it was on in v3.91, turn it on once more.
    WHY: six buttons looked the same and nothing showed which one was chosen.
  - Cable or Wi-Fi is now called Network priority. The top line says what is used now and follows by itself when a
    cable is plugged in or out. The chosen setting is marked, and each choice says who it is for. A computer with
    only one kind of connection is told there is nothing to choose.
    WHY: it was impossible to see what was in use, and "order 25" means nothing to most people.
  - Mouse buttons: choose the programs from a list of what is open, no file names to type.
    WHY: most people do not know what valorant.exe is or where to find it.
  - Quick access: cards (batteries, macropad) and icons share one order, exactly as set in Settings > Tools.
    Keep awake shows a green dot while it is on. WHY: cards always went to the top, whatever order you chose.
  - New versions always come out as a test version first; the build can no longer make one the latest by itself.
    WHY: v3.91 went out to everyone before it was tried.

  ภาษาไทย
  - มาแทน v3.91 ที่ถอนออก เพราะออกไปถึงทุกคนก่อนได้ลอง
  - ไม่ให้คอมหลับ: เหลือสวิตช์เปิด/ปิดอันเดียว พอเปิดแล้วเลือกได้ว่าจะให้ปิดเองเมื่อไร เวลาที่เลือกมีสีและเครื่องหมายถูก
    บรรทัดบนบอกว่า "เปิดอยู่ถึง 15:20" ครบเวลาแล้วปิดแค่สวิตช์ เครื่องมือยังอยู่ในเข้าถึงด่วน ถ้าเปิดไว้ใน v3.91 ให้เปิดใหม่หนึ่งครั้ง
    ทำไม: ปุ่ม 6 ปุ่มหน้าตาเหมือนกัน ไม่รู้ว่าเลือกอันไหนอยู่
  - "ใช้สายแลนหรือ Wi-Fi" เปลี่ยนชื่อเป็น ลำดับเน็ต (Network priority) บรรทัดบนบอกว่าตอนนี้ใช้อะไร และเปลี่ยนตามเองเมื่อเสียบหรือถอดสาย
    ตัวเลือกที่ใช้อยู่มีเครื่องหมายชัด และบอกว่าแต่ละแบบเหมาะกับใคร เครื่องที่มีอย่างเดียวจะบอกว่าไม่มีอะไรต้องเลือก
    ทำไม: ดูไม่ออกว่าใช้อันไหนอยู่ และ "order 25" ไม่มีความหมายกับคนทั่วไป
  - ปุ่มเมาส์: เลือกโปรแกรมจากรายการที่เปิดอยู่ ไม่ต้องพิมพ์ชื่อไฟล์
    ทำไม: คนส่วนใหญ่ไม่รู้ว่า valorant.exe คืออะไรหรือหาได้ที่ไหน
  - เข้าถึงด่วน: การ์ด (แบต, macropad) กับไอคอนใช้ลำดับเดียวกัน ตรงตามที่ตั้งในหน้าเครื่องมือ และมีจุดเขียวตอนเปิดไม่ให้คอมหลับอยู่
    ทำไม: เดิมการ์ดขึ้นบนสุดเสมอ ไม่ว่าจะเรียงไว้แบบไหน
  - เวอร์ชันใหม่ออกเป็นรุ่นทดสอบก่อนเสมอ ระบบสร้างไฟล์ตั้งเป็นรุ่นล่าสุดเองไม่ได้แล้ว
    ทำไม: v3.91 ออกไปถึงทุกคนก่อนได้ลอง

v3.91 (23 Dec 2026, withdrawn - all of this is in v3.92)
  - Same as v3.90, which was never built: the build step could not find the moved files (fixed).
  - Macropad keys: Oh!Key also keeps the keys of 1189:8840 macropads (same family as 8842), any size.
    The set-up page (Tools site) now has one-click sizes with a small picture of each pad: 3, 6, 9, 12 (2 or 3 knobs), 15 and 16 keys, or Other size.
  - Fix: typing only ี + ้ inside a word (after clicking into text) was turned into "uh" on Enter. Oh!Key
    could not see the letter before them, so it read them as English. A vowel/tone mark on its own (ี้ ั่ ู้) now
    always stays Thai: it finishes a letter already on screen. English like "by" or "he" typed on the Thai
    layout is still fixed (checked: tests eval and mixed_layout pass).
  - Fix: ดีกว่าน + uh (keys typed on the English layout) + มั้ย stayed "ดีกว่านuhมั้ย". Keys whose Thai starts
    with a vowel or tone mark (uh = ี้) can only finish the Thai letter before them, so they are now fixed to
    "ดีกว่านี้มั้ย" even though "uh" is English. An English word next to Thai (ไปok, ใช้okได้) still stays.
  - New tool group "Computer": Keep awake and Cable or Wi-Fi sit together (Devices stays for mouse, macropad, batteries).
  - New tool: Cable or Wi-Fi (replaces network_priority.bat). Cable (LAN) first, Wi-Fi first, or let Windows decide;
    shows the order now. Windows asks for administrator once per change.
  - New tool: Keep awake. Stops the computer from sleeping until you turn it off or for
    1/2/4/8 hours, and can keep the screen on. Ends by itself when the time is up or Oh!Key quits.
    WHY: one less program to run next to Oh!Key.
  - New tool: Mouse buttons (Settings > Tools). Make the side buttons or middle button work as a key or keys
    together, or do nothing - only while the tool is on, and if you like only while chosen programs (a game)
    are in front. WHY: you asked for side buttons for games; a separate tool so it is off the rest of the time.
  - "Pinned" tools are now called Quick access, and you choose their order: Settings > Tools
    shows Quick access at the top with ▲ ▼ to move a tool; the panel shows them in that order.
  - Macropad keys is now called Macropad Setup (app and Tools site), the name people search for.
  - Tools: Macropad Setup has its own drawn icon (keys and knobs), like QR code maker.
  - Tidier source: every program file except OhKey.pyw is in src/ (no change for OhKey.exe users).
    Why: 40 files at the top of the repo made it hard to see what is what.
  - Trying a test version can be undone: untick "Also get test versions" and the Update button offers
    "Go back to vX", the latest finished version (no pop-up about it; it waits in Settings > Updates and the menu).

v3.89 (22 Dec 2026)
  - A word whose first key(s) went out on the Thai layout and the rest on English (พemote, แสaude) is fixed to the
    English word (remote, claude). Why: Oh!Key treated the Thai key as its own word and left both parts as they were.
  - Battery page shows how each device is connected: Bluetooth or USB receiver.
    Why: a mouse on its USB receiver and the same mouse on Bluetooth report batteries differently (or not at all).
  - New battery reader (test): Razer wireless mice, keyboards and headsets on their USB receiver, using the
    protocol documented by the OpenRazer project. Read-only; not yet tried on a real Razer device.
  - Panel: one "Auto | Manual" switch - click anywhere on it to flip; the chosen mode is filled with its colour,
    and one line under it says what the mode does. The top line reads "Oh!Key: Auto / Manual / paused".
    Why: "When I press Shift+Backspace" didn't say it was the Manual mode, and two buttons looked like two settings.
  - Manual mode icon is amber/orange (was green/blue, too close to Auto's teal/violet).
  - QR code maker has a drawn QR icon in Settings > Tools and the panel (was a box with the letters QR).

v3.88 (22 Dec 2026)
  - Tools: "QR code maker" (link, PromptPay, file from your Google Drive, Wi-Fi, contact...) opens the Oh!Key Tools
    web site, https://ohkey-tools.pages.dev. Why: one place for small tools that run in the browser, nothing uploaded.

v3.87 (22 Dec 2026)
  - Each device can have its own "Warn me at" level (battery page, on its card); the rest use the general level.
    Why: a device with a worn battery dies faster and needs an earlier warning than the others.
  - Galaxy Buds levels show as soon as the earbuds send them (was: at the next check, up to a minute later).

v3.86 (22 Dec 2026)
  - Battery panel: one line per device - name, a short bar and the number; earbuds show L, R and Case side by side.
    Why: the bar filled the line and the number fell under it, which was hard to read.
  - "Urgent at" level next to "Warn me at" (5, 10 or 15%). Warnings: your level, your urgent level, then 5%.
    Why: 10% was fixed; some devices die fast and need an earlier urgent warning.
  - "Hide devices that are not connected" (battery page). Why: old devices you no longer use kept filling the list.
  - Galaxy Buds: when another app holds the earbuds (e.g. Bluetooth Battery Monitor, Galaxy Wearable), the panel and
    the battery page now say so, and Oh!Key tries again within 10 minutes (was up to 60), right away when they reconnect.
    Why: it showed one number with no reason, and after closing the other app it could take an hour to show L/R.
  - The panel shows the real Oh!Key icon (grey while paused). Why: the old blue/orange square meant nothing.
  - Settings > Updates > Advanced: "Also get test versions". Why: a test version could only be installed by hand;
    now the owner (or anyone who ticks it) gets it through the normal Update button, others don't.

v3.85 (22 Dec 2026)  (v3.84 was never released: it did not start)
  - Device batteries reads each brand its own way: Galaxy Buds show left, right and case, and each one
    warns on its own. Devices are grouped (mouse and keyboard / headphones). A device that is not
    connected keeps its last level instead of looking connected.
  - No more "Rechargeable / Replaceable" button: warnings say "charge it or change the batteries", and
    "plug it in to charge" only when Oh!Key knows it charges. Each device shows when it was last full
    and how long it lasted last time.
  - Tray menu: battery lines sit in their own group, in normal (not grey) text; a click opens the
    batteries page. The 5% warning box opens it too.
  - Model codes typed on the Thai layout are fixed (ทึถๅ -> m751).
  - Left click on the tray icon opens a small home panel next to the clock: what Oh!Key is doing, Pause,
    Auto / only when I press Shift+Backspace, and your pinned tools - a card for tools with live
    information (batteries, macropad), small icons for the rest, so many pinned tools still fit.
    The right-click menu is short again and no longer grows with your tools.
  - Safer: battery history is written in one step (a half-written file can't wipe it), the panel never
    stays stuck on screen, Galaxy Buds retries slow down when another app holds them.

v3.83 (22 Dec 2026)
  - Tray menu, cleaner: the top line says what Oh!Key is doing, one switch for "fix only when I press
    Shift+Backspace", battery levels right in the menu, Update shows only when there is one. Startup,
    popups, Caps Lock and update source were already in Settings; Go back and Uninstall moved there too.
  - Device batteries: opens in place inside Settings (back link to Tools), one card per device with its
    own icon, a bar that fills, a big number and what to do next. Choose rechargeable or replaceable per
    device. Warnings at your level (20%), 10% and 5%; the 5% one stays until you click it; none during
    a full-screen game (they wait until you leave it).

v3.82 (22 Dec 2026)
  - Tray menu > Tools... now always opens Settings > Tools, where you manage and open every tool.
    Pinned tools sit right under it in the menu.
  - Device batteries opens its own window: one bar per device (green, orange, red; grey when not
    connected), how many days on this battery, and the warning level.

v3.81 (22 Dec 2026)
  - Device batteries has its own battery icon in Settings > Tools.

v3.80 (22 Dec 2026)
  - Windows downloads come out without waiting for the Mac build; the Mac file is added when it is ready.
  - Includes v3.79 (Device batteries tool), which never came out because the Mac build got stuck.

v3.79 (22 Dec 2026)
  - New tool: Device batteries (Settings > Tools). Shows the battery of Bluetooth devices and Logitech
    mice/keyboards on a USB receiver in the tray Tools menu, and warns once when one gets low (20% by
    default, then again at 5%). Off until you turn it on.

v3.78 (13 Dec 2026)
  - Games: a key held down (ไไไไไ / wwwww) is never changed - typing does not do that, games do.

v3.77 (13 Dec 2026)
  - Games: Oh!Key rests while a full-screen game is in front (WASD no longer gets "fixed"), and works
    again when you leave the game. On by default; Settings > Apps > Rest while a game is full screen.

v3.76 (8 Dec 2026)
  - Fix: English words typed on the Thai layout that happen to hold short Thai scraps (claude -> แสฟีกำ)
    stayed Thai. A common English word now wins unless a real 4+ letter Thai word is in it.
  - Learns misses: a word you fix by hand (Shift+Backspace) twice is fixed by itself from then on
    (kept in always_fix.txt).

v3.75 (8 Dec 2026)
  - Fix: capital-letter words typed on the Thai layout (AOT -> ฤฯธ) stayed Thai. ฯ in the middle of
    a word is not Thai, so Oh!Key now fixes them.

v3.74 (8 Dec 2026)
  - Fix: after Oh!Key fixed a word into Thai, some apps (chat boxes, Electron apps) kept the English
    layout, so the rest of the word came out in English (ลองrb,). Oh!Key now types the rest in Thai.
  - Settings > Updates: shows by itself whether a new version is out, with an "Update to vX" button
    right there. The window no longer freezes while checking. Test folders moved under Advanced.

v3.73 (8 Dec 2026)
  - Fix: Thai typed with no space could turn partly into English when a piece of it was not in the
    word list (a name, slang, a typo). Thai that reads as Thai now always stays Thai.

v3.72 (7 Dec 2026)
  - Macropad setup page: new light look, reads the keys already on the macropad when it connects
    and shows them, and the LED light settings are easy to find (step 3 and 4).

v3.71 (7 Dec 2026)
  - New versions: no more "Update now?" box. A short message, like the fix messages, says once that a
    new version is out; update from the tray menu > Update when you want.

v3.70 (7 Dec 2026)
  - Macropad: when your keys are numpad digits and Windows started with NumLock off (the keys then act
    as Home / arrows / Page Up), Oh!Key turns NumLock on when it sets the keys.

v3.69 (7 Dec 2026)
  - Macropad: every step is written to logs\macropad.txt (device found, keys written, keys read back),
    so a problem can be found without asking you to test anything.

v3.68 (6 Dec 2026)
  - Macropad: Oh!Key now reads the keys back from the macropad every few seconds and writes them again
    when the macropad forgot them - also after a quick unplug and plug-in that was missed before.
  - Macropad: the key layout of the older stand-alone macropad program is used by itself at start.

v3.67 (6 Dec 2026)
  - Fix: Update from v3.64 with the Macropad tool on closed Oh!Key and did not install. The Setup now
    closes any Oh!Key left open, so pressing Update works again; nothing to do by hand.
  - Oh!Key no longer touches the tray menu after it starts an update or a restart.

v3.66 (6 Dec 2026)
  - Fix: Oh!Key could close with "Invalid menu handle" right after choosing Tools in the tray menu
    (the tray menu was rebuilt from another thread while it was still open).

v3.65 (6 Dec 2026)
  - Macropad keys made simple: one button, "Set up keys". Save on the setup page and the keys are set
    at once - no file to pick. A status line says if the macropad is plugged in and when its keys were set.
    An older stand-alone macropad program can be removed from the card; its key layout is kept.
  - A layout file chosen in v3.64 is copied in, so no keys are lost.

v3.64 (6 Dec 2026)
  - New tool: Macropad keys (12-key / 3-knob CH57x macropads, Windows). Turn it on in Settings > Tools,
    press Open to choose what each key and knob does, and save. Oh!Key writes the keys again every
    time the macropad is plugged in, so no extra program is needed. "Set keys now" writes them at once.

v3.63 (6 Dec 2026)  (v3.62 was not released: it did not start)
  - Tray menu > Tools... opens Settings straight at the Tools page (one click). Once you have
    tools turned on, Tools is a submenu of them, with "Manage tools..." at the bottom.
    If Settings is already open, it switches to the Tools page.

v3.61 (6 Dec 2026)
  - Settings > Tools looks like an app store: a card for each tool with what it does,
    "In use" and "Not in use", one big button (Turn on / Open), pin and "..." to turn it off.

v3.60 (6 Dec 2026)
  - New: Tools (tray menu > Tools, and Settings > Tools). Every tool is optional and off until you
    turn it on. Tools you turn on appear in the tray menu; pin the ones you use most to the top.
    The first tools are on the way: until then they show as "coming soon".

v3.59 (2 Dec 2026)
  - Thai typed with no space is kept Thai when its end is a Thai word people use, or when the
    English reading is a rare word: ในที่ประชุมหนะ no longer becomes ในที่ประชุมsot.
    A Thai word that is used as much as its English reading stays Thai (หนะ, not sot).

v3.58 (1 Dec 2026)
  - Shift+Backspace changes only the last word (up to the space before it), never the words
    before it: step xt -> step ปะ. Before, it changed every word of the same language.

v3.57 (1 Dec 2026)
  - A Thai word in brackets typed on the English layout is fixed and the brackets stay:
    (shv'l,6f) -> (ห้องสมุด). Before, the brackets made Oh!Key leave the whole word alone.

v3.56 (1 Dec 2026)
  - Uses about a third of the CPU when idle (0.8 % -> 0.26 % of one core): the popup box and the
    settings check wake up less often when nothing is happening. Fixes still show at once.

v3.55 (1 Dec 2026)
  - Inside only (works the same): tray and update code moved out of OhKey.pyw into ohkey_tray.py and
    ohkey_update.py; problems that used to be hidden (word lists or settings that cannot be read,
    password-box check failing) are now written to logs\error.txt; old ThaiFix move-over code removed.

v3.54 (1 Dec 2026)
  - Bug: Update (v3.52 -> v3.53) ended with "Failed to load Python DLL ... python312.dll" and Oh!Key
    did not start again. The new OhKey.exe inherited settings of the old one that point to its temp
    folder, already deleted. Oh!Key and the Setup now start programs without them.
    If you saw that error: start Oh!Key from the Start menu once; v3.53 is installed and works.
  - A new version now asks "Update now?" (Yes / No) once. No = later from the tray menu > Update.

v3.53 (1 Dec 2026)
  - Watchdog: Windows can silently remove the keyboard hook (then Oh!Key stops fixing with no sign).
    Every 2 s Oh!Key checks that it still sees the keys Windows sees, and puts the hook back if not.
    macOS: turns the key listener back on if macOS switched it off. Logged in logs\error.txt.
  - Settings text no longer names other apps.

v3.52 (30 Nov 2026)
  - Popups next to the text cursor (Caps Lock note, fix box) now show on the display you are typing on,
    not stuck at the edge of the main display.
  - pdmo is never turned into ยกทน any more (typed on either layout).
  - Bug: Shift+Backspace right after a fix-while-typing did not count as undo, so the next Space
    fixed the word again and it never learned. Undo now works, also after the Space, and is learned at once.
  - Bug: that undo also converted the words typed before it (ไปประชุม -> wx,...). Undo now changes only
    the word Oh!Key just fixed.
  - dict\en_wins.txt now always wins (before, it was skipped while word frequency was on).

v3.51 (30 Nov 2026)
  - File extensions typed on the Thai layout are fixed: ใทก -> .md, ใะปะ -> .txt
    (list in dict\file_ext.txt - add your own). Real Thai like ให้ is never touched.
  - Bug: .md / .py / readme.md typed on the English layout were turned into Thai (ใทก). They stay now.

v3.50 (30 Nov 2026)
  - Downloads like a normal app: one OhKey-Setup for every Windows PC (installs the 64- or 32-bit
    version by itself), a macOS .dmg (beta), portable zips for x64 / x86.

v3.49 (30 Nov 2026)
  - Inside only, nothing you use changes: the program is split into modules (core, engine, keys),
    word lists moved out of the code into dict/, unused code removed. All quality tests pass unchanged.

v3.48 (30 Nov 2026)
  - 2 letters typed on the English layout are never changed into Thai any more (df stayed df before
    v3.47; v3.47 turned it into กด). They are equations, short names and codes as often as Thai words.

v3.47 (30 Nov 2026)
  - Word frequency decides between two real words: typed "if" on the Thai layout (รด) becomes if,
    typed "sk" on the English layout (หา) becomes หา - the clearly more common reading wins, close calls
    stay as typed. Errors on the 4,000 most common words of each language: 4.45% -> 1.59% (weighted).
    New files dict/th_freq.txt (Thai National Corpus) and dict/en_freq.txt (wordfreq).
  - Common English words typed on the Thai layout are fixed while you type again (discord, google,
    spacebar) - v3.44 had stopped that by mistake.
  - OhKey.exe copies its word lists next to itself when they are missing or changed (needed for OhKey-Setup).
  - Settings > Help: Contact (GitHub, Discord - shown when the links are set).
  - PRINCIPLES.md: the rules every change must follow; tests/eval.py: the quality gate (must PASS).

v3.46 (29 Nov 2026)
  - Standard install and update: OhKey-Setup-vX.Y.exe (Inno Setup) - Next > Finish, listed in
    Windows Settings > Apps, uninstalls like any program. OhKey.exe updates by downloading the new
    OhKey-Setup and running it silently: it closes Oh!Key, installs over it and starts it again.
    Settings and word lists stay (same folder: %LocalAppData%\Programs\OhKey).
  - Uninstall Oh!Key... uses the Windows uninstaller when Oh!Key was installed with OhKey-Setup.
  - build.py builds everything (OhKey.exe, OhKey-Setup, the update zips) - used by build_exe.bat and
    by GitHub Actions (.github/workflows/release.yml), which publishes a release for each version tag.

v3.45 (29 Nov 2026)
  - Updates for OhKey.exe: it now takes only OhKey-Changer_vX.Y-exe.zip (with OhKey.exe inside); the Python
    version takes only OhKey-Changer_vX.Y.zip. Before, OhKey.exe could "update" from a Python zip and stay on
    the same version. build_exe.bat makes the -exe zip and copies it to the folder above (the update folder).

v3.44 (29 Nov 2026)
  - Thai typed with no space is treated as Thai: while you type Thai without a space, Oh!Key never turns
    part of it into English.
  - Thai that goes on with English-layout keys in the same word is fixed into Thai on Space:
    แค + jl'lypgCpq -> แค่สงสัยเฉยๆ (before: left as it was, or only part of it changed).

v3.43 (29 Nov 2026)
  - Learning from undo is safer: a word is learned ("never change") only when you undo a fix and then
    go on typing. Undo and then delete it, or press undo again (e.g. holding Shift+Backspace), learns nothing.
    Before, deleting right after a fix with Shift held could learn the word, and it was never fixed again.
  - Backspace keeps Oh!Key's record of which layout each letter was typed in, in step with the text.

v3.42 (29 Nov 2026)
  - Settings > Words > My words: your own real words for each language of your layout pair
    (choose the language at the top). Thai words can be added too now (names, slang, new words).
    Saved in words\en.txt, words\th.txt...; your old english_words.txt is copied into words\en.txt once.

v3.41 (29 Nov 2026)
  - Settings: a menu down the left side (one page per line, bigger text) instead of 9 tabs in a row;
    each page has a big title. Long notes wrap instead of being cut off.

v3.40 (29 Nov 2026)
  - Interface languages: English (default), ไทย, 中文, 日本語, Tiếng Việt - Settings > General > Language.
    Each screen is in one language only (no more Thai and English mixed). Translations are in lang\*.json:
    copy one, translate the right-hand side, and add the language code in ohkey_lang.py.
  - Settings > Layouts: choose which pair of keyboard layouts to fix between. Thai (Kedmanee) <-> English (US)
    now; Lao, Russian, Arabic and Hebrew are listed as coming soon.
  - Only one Settings window: a double-click on the tray icon no longer opens two.
  - Windows show the Oh!Key icon (not Tk's feather / Python's icon) in the title bar and taskbar.
  - Popups not showing? (help) only explains and offers to open Windows settings - it changes no setting.

v3.39 (29 Nov 2026)
  - Settings > Keys: a key can work as several keys pressed together, e.g. F1 -> Ctrl + C,
    Menu key -> Ctrl + Shift + Esc. In step 2 hold the keys together, or add them one by one from the list.

v3.38 (29 Nov 2026)
  - Removed the Support menu item and the 1,000-words thank-you from v3.37: the app shows nothing
    about donations. Oh!Key stays free; a donation page will be on GitHub only.

v3.36 (29 Nov 2026)
  - Settings > Keys: a key can be turned off OR made to work as another key (e.g. Caps Lock -> Left Ctrl).
    Simpler page: a list "key -> works as", "+ Add key" opens 2 steps: 1) which key  2) off / works as.
    Click a box and press the key, or pick it from the list. Keys turned off in v3.35 are kept.

v3.35 (29 Nov 2026)
  - Settings > Keys off (Windows): turn off keys that are broken or pressed by mistake, e.g. Right Ctrl.
    "Press the key..." or pick it from the list; "Turn the selected key back on" to undo.
    Works even while Oh!Key is paused. Replaces AutoHotkey scripts like disable_ctrl_right.ahk -
    remove the old script from the Startup folder (button on the same page) so both don't run.

v3.34 (29 Nov 2026)
  - New icon: a tile split in two colours (two keyboard layouts) with a keyboard - 3 keys and a
    spacebar - and an orange key top-left (the ~ key that switches language).
    Tray: teal/violet = Auto, green/blue = Manual, grey = paused. Same icon in notifications and OhKey.exe.

v3.33 (29 Nov 2026)
  - build_exe.bat: OhKey.exe now gets the Oh!Key icon and "Oh!Key" + version in its file details
    (right-click > Properties > Details). New helper files: make_build_files.py, version_info.txt.

v3.32 (29 Nov 2026)
  - Windows notifications now say "Oh!Key" with the Oh!Key icon, not "Python".
    Note: Windows lists Oh!Key as its own app in Settings > System > Notifications, so set its
    sound there again if you turned the sound off for Python.

v3.31 (29 Nov 2026)
  - Settings > Popups (new tab): the 3 popup styles with a picture of each, a Thai note, and a
    "Show it for real" button that pops up the real thing.

v3.30 (29 Nov 2026)
  - Simpler menu: Options has only "Show fix popups" (on/off) and "Popups not showing? (help)".
    The 3 popup-style choices are gone: Oh!Key uses the Windows notification, and its own box
    when Windows would hide it. In the help box: Yes = always Oh!Key's box, No = Windows notification.

v3.29 (29 Nov 2026)
  - Popups not showing? (help): much shorter, Thai, says what Yes and No do.

v3.28 (29 Nov 2026)
  - Options > Popups not showing? (help) no longer freezes: the message box runs on its own thread.

v3.27 (29 Nov 2026)
  - Short English words that also spell a rare Thai word on the Thai layout now become English on
    Space: if (รด), it (ระ), so (หน), do (กน), or (นพ), did, she, lot, sit, cat, die, vs, dvd, gdp, opt.
    Common Thai words stay Thai: ทำ (me), หา (sk), สระ, แรก, เนอะ, and nicknames like แนน.
  - เกาะ / เปาะ (vowel า + ะ) typed on the English layout are fixed now (gdkt -> เกาะ).
  - A Thai word is no longer half-converted while typing (ปากแหว่ง became ปาdcsว่ง).
  - Repeated letters inside a real Thai word are fine (เออออ, ไอออนบวก).

v3.26 (29 Nov 2026)
  - English words joined from two words are no longer cut in half: "cooldown" typed on the Thai
    layout became แนนสกown; now it becomes cooldown (also middleware, ลองcooldown).
  - Thai + English in one word is rare, so Oh!Key no longer splits a word WHILE you type - only on
    Space, and it takes the longest English part (ลองcooldown = ลอง + cooldown).
  - Thai word + English word typed together on the Thai layout keeps the Thai part:
    กดlogin, กดupload, ไปเปิดexcel, เปิดyoutube (before: dflogin, dfupload).
  - When Windows would hide a popup (Do not disturb, full screen game), Oh!Key shows its own box
    on the main display instead, and tells you once why.
  - New menu item: Options > Popups not showing? (help) - Thai/English steps, opens Windows settings.

v3.25 (29 Nov 2026)
  - Fix popup is a Windows
    notification by the tray icon, title "Oh!Key - Automatic fix", text "old » new" and
    "[Shift+Backspace] to undo.". Windows decides how long it stays (Oh!Key no longer removes it
    after 2 s). If Do Not Disturb hides it, pick "Oh!Key box" in right-click > Options.

v3.24 (29 Nov 2026)
  - Fix box pops up in the bottom-right corner, a little see-through (solid while the
    mouse is on it). Next to the text cursor instead: right-click > Options.

v3.23 (29 Nov 2026)
  - Fix box: a small white box next to the text cursor with "Automatic fix" or
    "Manual fix", old >> new, and how to undo. Fades out in about 3 s, stays while the mouse is on it,
    click it = undo. Its own window, so Do Not Disturb cannot hide it. By the tray icon instead:
    right-click > Options. Fix while typing shows the whole word (l;ylfu >> สวัสดี).

v3.21 (29 Nov 2026)
  - Fix popup is a balloon by the tray icon again (5 s). The label next to the cursor
    is still there: right-click > Options > Small label next to the cursor.

v3.20 (29 Nov 2026)
  - Pressing Caps Lock while it is disabled shows, every time: "Caps Lock is disabled - Alt+CapsLock to
    turn it on". Alt+CapsLock shows Caps Lock ON / OFF. Both next to the text cursor.

v3.19 (29 Nov 2026)
  - Fix popup is now Oh!Key's own small label right next to the text cursor (1.8 s), not a Windows
    notification (those can be hidden by Do Not Disturb / Focus assist, or arrive late).
    It never takes the keyboard focus. Manual fixes (Shift+Backspace) show it too.

v3.18 (29 Nov 2026)
  - Tidier tray menu: Start with Windows, Show fix popups and Disable Caps Lock moved into Options.

v3.17 (29 Nov 2026)
  - Tray menu: "Show a popup for each fix" tick, to turn the fix popups on / off quickly.

v3.16 (29 Nov 2026)
  - A small popup for each fix: "l;ylfu -> สวัสดี", and how to undo it.
    Several fixes in a row = one popup. Turn off: Settings > General > "Show a popup for each fix".

v3.15 (29 Nov 2026)
  - Fixed: the Caps Lock key never reached Oh!Key, so "Turn off Caps Lock", Alt+CapsLock and
    Ctrl+CapsLock did nothing. They work now.

v3.14 (29 Nov 2026)
  - Tray menu: "Turn off Caps Lock key" tick (Windows), same as the setting in Settings > General.

v3.13 (29 Nov 2026)
  - Shift+CapsLock no longer does anything (use Ctrl+Shift+Backspace for selected text).

v3.12 (29 Nov 2026)
  - Alt+CapsLock shows "Caps Lock ON" / "Caps Lock OFF" when the Caps Lock key is turned off.
  - Settings > Hotkeys lists every key, including Ctrl+CapsLock, Shift+CapsLock and Alt+CapsLock.

v3.11 (29 Nov 2026)
  - After an update a notification says it is done: old -> new version, and what is new.
    Also when you extract a new zip over the old folder yourself.

v3.10 (29 Nov 2026)
  - New option (Windows): Settings > General > "Turn off the Caps Lock key" (off by default).
    While it is on, Caps Lock does nothing; press Alt+CapsLock when you really want capitals.

v3.9 (29 Nov 2026)
  - English word + Thai typed straight after it with no space is split and fixed (test + sojvpmew -> testหน่อยทำไม)
  - Words in the Always-fix list now win over Thai words: "ok" typed on the Thai layout (นา) becomes ok.
    To keep a Thai word, remove it from that list in Settings > Words.

v3.8 (29 Nov 2026)
  - Works when you type through remote desktop (Chrome Remote Desktop, AnyDesk, TeamViewer, RustDesk,
    Windows Remote Desktop): keys sent by those apps are read, and characters they send directly too.
    Settings > General > "Work when I use this computer through remote desktop" (on by default).
  - On the computer you sit at, remote-desktop windows are skipped (also a Chrome Remote Desktop tab),
    so the two computers do not both fix the same word. SkipRemoteWindows=0 turns this off.

v3.7 (29 Nov 2026)
  - Fix: an English word typed on the Thai layout whose first 1-2 letters happen to be a Thai word
    was split (avcamera -> ฟอcamera). Now the whole word is fixed: avcamera.

v3.6 (26 Nov 2026)
  - Clicking the tray icon no longer pauses (too easy to hit by mistake). Left-click opens Settings;
    pause with the hotkey or right-click > Pause.

v3.5 (26 Nov 2026)
  - "Off" and "Pause" were the same thing: the mode is now Auto or Manual, and Pause is separate
    (tray menu, Settings > General, or the hotkey). Resume goes back to the mode you had.

v3.4 (26 Nov 2026)
  - Tray menu: "Pause / Resume" can be clicked (shows the hotkey), "Start with Windows" tick is back

v3.3 (26 Nov 2026)
  - Settings window (tray menu > Settings...): General, Words, Apps, Hotkeys, Updates, Help & logs.
    No Save button - every change applies within a second. Opens as its own window, so it never
    freezes the keyboard fixing. Apps can be picked from the programs that are running.
  - Shorter tray menu: modes, Settings..., Update, Report, Exit

v3.2 (26 Nov 2026)
  - New hotkeys that work the same on Windows and macOS: Ctrl+Alt+Z pause/resume (one hand),
    Ctrl+Shift+Backspace selected text. Click the tray icon to pause/resume.
  - Change any hotkey: Settings > Hotkeys > Change then press the new keys (Esc = cancel)

v3.1 (26 Nov 2026)
  - One code base for Windows and macOS: OhKey.pyw (shared) + ohkey_win.py / ohkey_mac.py
  - macOS version is EXPERIMENTAL (not yet tested on a real Mac). Download OhKey-Changer_vX.Y-mac.zip,
    put Oh!Key in Applications, then allow it in System Settings > Privacy & Security >
    Accessibility and Input Monitoring. Updates on Mac: the Update menu opens the download page.
  - Windows works exactly as v3.0 (same tests, same results)

History (as ThaiFix):
v2.0 (26 Nov 2026)
  - Rewritten in Python: opens like Power Logger, no AutoHotkey needed
  - Re-installs its keyboard hook every 10 minutes (Windows can silently drop hooks)
  - Errors go to logs\error.txt; tray shows "Fixed today" count

v2.1 (26 Nov 2026)
  - Built-in dictionaries: Thai (PyThaiNLP, CC0) and English (wordfreq, CC BY-SA 4.0)
  - Thai phrases without spaces are checked by splitting into dictionary words
  - Tested on all 62,107 Thai + 40,000 English dictionary words: none converted by mistake
  - dict\ files are replaced on update; keep your own words in the *.txt lists

v2.2 (26 Nov 2026)
  - Fix: Thai/English layout was read from the main window; apps like Chrome/Edge/new Windows apps
    type into a child window, so Thai typing was seen as English (e.g. "note" typed on Thai layout
    was not fixed). Now reads the layout of the focused input box.
  - Log level 2 shows the detected layout on SKIP rows ([layout TH] / [layout EN])

v2.3 (26 Nov 2026)
  - Fix while typing (no need to press Space first). Turn off with LiveFix=0 in ThaiFix.ini
  - Thai words typed with number/symbol keys are fixed (e.g. 8;[86, -> ควบคุม, ok; -> นาว)
  - Numbers typed on the Thai layout are fixed (ๅจจ -> 100)
  - Simulated typing of every dictionary word in the correct layout: nothing changed by mistake
    (62,000+ Thai, 40,000 English). Wrong-layout words fixed: ~99.4% English, ~99.2% Thai

v2.4 (26 Nov 2026)
  - Update from the tray menu without closing: reads the newest ThaiFix_vX.Y.zip in UpdateFolder,
    copies the files in and restarts by itself. Checks for a new zip at start and every 6 hours.

v2.5 (26 Nov 2026)
  - No fixed update path: pick the folder on first update; saved as UpdateFolder in ThaiFix.ini
  - Tray menu > Update shows the folder and lets you change it

v2.6 (26 Nov 2026)
  - Faster fix while typing: digits/symbols are now part of the check, so 5hk -> ถ้า after 3 keys
    (before: waited for Space because "hk" can start an English word). ทำไม is fixed after 4 keys.
  - Log shows the detected layout on AUTO rows too ([layout TH] / [layout EN])

v2.7 (26 Nov 2026)
  - ThaiFix.exe (no Python needed), built automatically on GitHub
  - Update from GitHub Releases from the tray menu; "Go back to previous version"
  - Learns from undo: a word you undo is never auto-changed again
  - Safer: skips password boxes, name-like words, repeated keys, keyboard runs, codes
  - Report a wrong fix (GitHub issue or clipboard)
  - New settings missing from your ThaiFix.ini are read from ThaiFix.ini.default

v2.8 (26 Nov 2026)
  - Fix: choosing the update folder did nothing / froze the menu. Now uses Windows' own folder dialog
    and runs off the tray thread. Tells you if a newer zip was found in that folder.

v2.9 (26 Nov 2026)
  - Start with Windows is turned on automatically the first time ThaiFix runs (only once; if you
    turn it off it stays off). Not done when run straight from inside a zip.
  - The startup shortcut is refreshed at each start, so it still works after moving the ThaiFix folder.

v2.10 (26 Nov 2026)
  - Hotkey tips at three moments only: first run, in the tray menu (Hotkeys submenu, Ctrl+CapsLock
    next to Off), and once each when useful (first auto fix, first password box)
  - Notifications hide themselves after 2.5-6 seconds and a new one replaces the old one
  - Silent when Windows starts ThaiFix; short "Running" note only when you open it yourself

v2.11 (26 Nov 2026)
  - Fix: an empty setting (e.g. UpdateFolder=) was read as the next line ("[Debug]"), so Update
    looked in the wrong place and always said "Up to date"

v2.12 (26 Nov 2026)
  - One-file start: ThaiFix.exe on its own installs itself (no admin), adds Start Menu + Start with
    Windows, and opens. Uninstall from the tray menu.
  - Opening it again while it runs shows where the tray icon is instead of doing nothing

v2.13 (26 Nov 2026)
  - First run asks where to install (suggested folder, or choose your own); Cancel changes nothing
  - After install: a message shows the install folder and that the downloaded file can be deleted
  - Tray menu > Open ThaiFix folder; About (first menu line) shows the folder

v2.14 (26 Nov 2026)
  - Two languages with no space between them are fixed: thaifix,yof^w,j9bfs^ -> thaifixมันดูไม่ติดหู,
    hellol;ylfu -> helloสวัสดี. Only the wrong part changes; the first word stays as you typed it.
  - Very long Thai words (royal names etc.) are recognised

v2.15 (26 Nov 2026)
  - A change of keyboard language starts a new word even without a space
    (helloสวัสดีกดยังw'test -> helloสวัสดีกดยังไงtest)
  - Thai typed on English keys followed by an English word is fixed: w'test -> ไงtest
