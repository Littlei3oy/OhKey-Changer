# Older versions / รุ่นเก่า

What changed in v3.52 to v3.89, copied from the Releases page on 23 Dec 2026. Newer versions have a file each in this folder.
The downloads are gone because these versions have known security holes (see SECURITY.md). Please use the latest version.

รายละเอียดของ v3.52 ถึง v3.89 ที่คัดลอกมาจากหน้า Releases ไฟล์ดาวน์โหลดถูกลบแล้วเพราะมีช่องโหว่ที่รู้แล้ว ให้ใช้รุ่นล่าสุด

## v3.89 (2026-12-22)

**v3.89 (test version)** — ภาษาไทยอยู่ด้านล่าง

##### Words whose first key went out in Thai are fixed (พemote → remote)
- **Why:** when the layout changed right after the first key or two, Oh!Key saw a Thai letter plus an English word and left both alone.
- **Now:** on Space, if the first 1–3 keys were Thai and the rest English, and switching them gives a real English word, it is fixed. A real Thai word glued to an English one (ไปexcel) is left as typed. Checked against 9 million Thai+English combinations; a new test runs before every release.

##### Panel: one Auto | Manual switch
- **Why:** "When I press Shift+Backspace" didn't say it was Manual mode, and two buttons looked like two settings.
- **Now:** click anywhere on the switch to flip. The chosen mode is filled with its colour; one line underneath says what it does. The top line reads "Oh!Key: Auto / Manual / paused".

##### Manual mode has its own colour
- **Why:** its green/blue icon looked almost like Auto's teal/violet.
- **Now:** amber/orange, in the tray and in the panel.

##### Battery page: Bluetooth or USB receiver
- **Why:** the same mouse reports its battery differently (or not at all) on its USB receiver and on Bluetooth.
- **Now:** each device card says how it is connected.

##### Razer devices on their USB receiver (test)
- **Why:** only Logitech could be read on a USB receiver.
- **Now:** Razer wireless mice, keyboards and headsets, using the protocol the OpenRazer project documented. Read-only. **Not yet tried on a real Razer device** — if yours doesn't show, please open an issue.

##### QR code maker icon
- A drawn QR icon in Settings > Tools and the panel (was a box with the letters QR).

---

**ภาษาไทย**

##### แก้คำที่ปุ่มแรกออกเป็นภาษาไทย (พemote → remote)
- **ทำไม:** ถ้าภาษาสลับหลังพิมพ์ไปแล้ว 1–2 ปุ่ม Oh!Key จะเห็นตัวไทยกับคำอังกฤษแยกกัน แล้วไม่แก้ทั้งคู่
- **ตอนนี้:** กด Space แล้ว ถ้า 1–3 ปุ่มแรกเป็นไทยและที่เหลือเป็นอังกฤษ และเปลี่ยนแล้วได้คำอังกฤษจริง จะแก้ให้ ส่วนคำไทยจริงที่ต่อกับคำอังกฤษ (ไปexcel) จะไม่แตะ ตรวจกับ 9 ล้านแบบแล้ว และมีชุดทดสอบใหม่รันก่อนออกทุกเวอร์ชัน

##### แผง: สวิตช์ Auto | Manual อันเดียว
- **ทำไม:** "When I press Shift+Backspace" ไม่บอกว่าเป็นโหมด Manual และปุ่มสองอันดูเหมือนตั้งค่าสองอย่าง
- **ตอนนี้:** กดตรงไหนบนสวิตช์ก็สลับ โหมดที่เลือกเติมสีของโหมดนั้น บรรทัดเล็กใต้สวิตช์บอกว่าโหมดทำอะไร หัวแผงเป็น "Oh!Key: Auto / Manual / พักอยู่"

##### โหมด Manual มีสีของตัวเอง
- **ทำไม:** ไอคอนเขียว/น้ำเงินเดิมใกล้กับเขียวอมฟ้า/ม่วงของ Auto
- **ตอนนี้:** สีอำพัน/ส้ม ทั้งในถาดและในแผง

##### หน้าแบต: บอกว่าต่อทาง Bluetooth หรือตัวรับ USB
- **ทำไม:** เมาส์ตัวเดียวกันรายงานแบตต่างกัน (หรือไม่รายงานเลย) ระหว่างต่อผ่านตัวรับ USB กับ Bluetooth
- **ตอนนี้:** การ์ดแต่ละอุปกรณ์บอกว่าต่อทางไหน

##### Razer ผ่านตัวรับ USB (ทดลอง)
- **ทำไม:** เดิมอ่านผ่านตัวรับ USB ได้แค่ Logitech
- **ตอนนี้:** เมาส์ คีย์บอร์ด หูฟังไร้สายของ Razer ตามข้อมูลที่โปรเจกต์ OpenRazer แกะไว้ อ่านอย่างเดียว **ยังไม่ได้ลองกับ Razer ของจริง** ถ้าของคุณไม่ขึ้น แจ้งใน Issues ได้

##### ไอคอนเครื่องมือ QR
- ไอคอน QR วาดเองใน Settings > Tools และในแผง (เดิมเป็นกล่องเขียนว่า QR)

[Code signing policy](https://github.com/Littlei3oy/OhKey-Changer/blob/main/CODE_SIGNING_POLICY.md)


**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.88...v3.89

## v3.88 (2026-12-22)

**v3.88 (test version)** — ภาษาไทยอยู่ด้านล่าง

##### QR code maker in Tools
- **Why:** making a QR code meant going to a website full of ads, sign-ups and watermarks, and many of them send what you type to their server.
- **Now:** Settings > Tools > **QR code maker** (group QR). Turn it on, or pin it to the panel. It opens the Oh!Key Tools site, https://ohkey-tools.pages.dev, where everything runs in your browser: links (tracking parts removed, can shorten), PromptPay, a file from your own Google Drive, Wi-Fi, contact cards and more; logo, caption, many styles; it checks the code scans before you download PNG or SVG.
- The site is updated on its own; new styles and fixes there don't need a new Oh!Key version.

---

**ภาษาไทย**

##### เครื่องมือสร้าง QR ใน Tools
- **ทำไม:** จะทำ QR ที ต้องไปเว็บที่มีโฆษณา ให้สมัคร หรือติดลายน้ำ และหลายเว็บส่งสิ่งที่กรอกไปเซิร์ฟเวอร์ของเขา
- **ตอนนี้:** Settings > Tools > **QR code maker** (กลุ่ม QR) เปิดใช้หรือปักหมุดไว้ที่แผงได้ กดแล้วเปิดเว็บ Oh!Key Tools (https://ohkey-tools.pages.dev) ทำงานในเบราว์เซอร์ทั้งหมด: ลิงก์ (ตัดส่วนติดตาม ย่อได้) พร้อมเพย์ ไฟล์จาก Google Drive ของคุณ Wi-Fi นามบัตร และอื่นๆ ใส่โลโก้ ข้อความ และลายหลายแบบ ตรวจว่าสแกนได้ก่อนดาวน์โหลด PNG หรือ SVG
- เว็บอัปเดตเอง ลายใหม่หรือการแก้บั๊กบนเว็บไม่ต้องรอ Oh!Key เวอร์ชันใหม่

[Code signing policy](https://github.com/Littlei3oy/OhKey-Changer/blob/main/CODE_SIGNING_POLICY.md)


**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.87...v3.88

## v3.87 (2026-12-22)

**v3.87 (test version)** — ภาษาไทยอยู่ด้านล่าง

##### Each device can have its own warning level
- **Why:** a device with a worn battery dies faster than the others and needs an earlier warning, but one level for everything warned it too late.
- **Now:** on the battery page, each card has "Warn me at": keep **General** (the level at the top), or pick 15–50% for that device only.

##### Galaxy Buds levels show right away
- **Why:** after the earbuds connected, their levels waited for the next check, up to a minute.
- **Now:** they show as soon as the earbuds send them.

---

**ภาษาไทย**

##### ตั้งระดับเตือนแยกแต่ละอุปกรณ์ได้
- **ทำไม:** อุปกรณ์ที่แบตเสื่อมหมดเร็วกว่าอันอื่น ต้องเตือนเร็วกว่า แต่ระดับเดียวใช้ทุกเครื่องทำให้เตือนช้าไป
- **ตอนนี้:** ในหน้าแบต การ์ดแต่ละอันมีช่อง "Warn me at" จะใช้ **ค่ารวม** (ระดับด้านบน) หรือเลือก 15–50% เฉพาะเครื่องนั้นก็ได้

##### ค่าแบต Galaxy Buds ขึ้นทันที
- **ทำไม:** หลังหูฟังต่อติด ค่าต้องรอรอบตรวจถัดไป นานสุด 1 นาที
- **ตอนนี้:** ขึ้นทันทีที่หูฟังส่งค่ามา

[Code signing policy](https://github.com/Littlei3oy/OhKey-Changer/blob/main/CODE_SIGNING_POLICY.md)


**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.86...v3.87

## v3.86 (2026-12-22)

**v3.86** — ภาษาไทยอยู่ด้านล่าง

##### Battery panel: one line per device
- **Why:** the bar filled the whole line and the number fell under it, which was hard to read.
- **Now:** name, a short bar and the number on one line. Earbuds show **L**, **R** and **Case** side by side.

##### "Urgent at" level (battery page, next to "Warn me at")
- **Why:** the second warning was fixed at 10%. Some devices die fast and need an earlier urgent warning.
- **Now:** choose 5, 10 or 15%. Warnings come at your level, your urgent level, then 5% (stays on screen).

##### Hide devices that are not connected
- **Why:** old devices you no longer use kept filling the list.
- **Now:** a tick box on the battery page hides them in the page, the panel and the menu.

##### Galaxy Buds: says when another app holds them, and tries again sooner
- **Why:** left/right/case can only be read by one app at a time. When another app had them (e.g. Bluetooth Battery Monitor, Galaxy Wearable), Oh!Key showed one number with no reason, and after closing that app it could take up to an hour to show L/R again.
- **Now:** the panel and the battery page say "another app is using these earbuds". Oh!Key tries again within 10 minutes, and right away when the earbuds reconnect.

##### The panel shows the real Oh!Key icon
- **Why:** the old blue/orange square at the top of the panel meant nothing.
- **Now:** the same icon as in the tray (grey while paused).

##### Test versions through the Update button
- **Why:** a test version (pre-release) could only be installed by hand from this page, so trying one before everyone got it was a chore.
- **Now:** Settings > Updates > Advanced > "Also get test versions". Whoever ticks it gets test versions through the normal Update button; everyone else only gets finished versions.

---

**ภาษาไทย**

##### แผงแบต: อุปกรณ์ละบรรทัดเดียว
- **ทำไม:** แถบยาวเต็มบรรทัด ตัวเลขตกไปอยู่ใต้แถบ อ่านยาก
- **ตอนนี้:** ชื่อ แถบสั้น และตัวเลขอยู่บรรทัดเดียว หูฟังแสดง **L**, **R** และ **เคส** เรียงกัน

##### ตั้งระดับ "เตือนด่วนที่" ได้ (หน้าแบต ข้าง "Warn me at")
- **ทำไม:** การเตือนขั้นที่สองล็อกไว้ 10% บางอุปกรณ์แบตหมดเร็ว ต้องการเตือนด่วนเร็วกว่านั้น
- **ตอนนี้:** เลือก 5, 10 หรือ 15% เตือนที่ระดับของคุณ ระดับด่วนของคุณ แล้วตามด้วย 5% (ค้างบนจอ)

##### ซ่อนอุปกรณ์ที่ไม่ได้เชื่อมต่อ
- **ทำไม:** อุปกรณ์เก่าที่ไม่ได้ใช้แล้วรกรายการ
- **ตอนนี้:** ติ๊กในหน้าแบต แล้วจะซ่อนทั้งในหน้าแบต แผง และเมนู

##### Galaxy Buds: บอกเมื่อมีโปรแกรมอื่นใช้หูฟังอยู่ และลองต่อใหม่เร็วขึ้น
- **ทำไม:** ค่าซ้าย/ขวา/เคส อ่านได้ทีละโปรแกรม ถ้าโปรแกรมอื่นจับไว้ (เช่น Bluetooth Battery Monitor, Galaxy Wearable) Oh!Key จะแสดงค่าเดียวโดยไม่บอกเหตุผล และพอปิดโปรแกรมนั้นแล้วอาจต้องรอถึงชั่วโมงกว่าจะขึ้น L/R
- **ตอนนี้:** แผงและหน้าแบตบอกว่า "มีโปรแกรมอื่นใช้หูฟังนี้อยู่" และ Oh!Key ลองใหม่ภายใน 10 นาที หรือทันทีเมื่อหูฟังเชื่อมต่อเข้ามาใหม่

##### แผงแสดงไอคอน Oh!Key จริง
- **ทำไม:** สี่เหลี่ยมสีน้ำเงิน/ส้มบนแผงไม่ได้สื่ออะไร
- **ตอนนี้:** ใช้ไอคอนเดียวกับในถาด (เป็นสีเทาตอนพัก)

##### รับเวอร์ชันทดสอบผ่านปุ่ม Update ได้
- **ทำไม:** เวอร์ชันทดสอบ (pre-release) ต้องโหลดมาติดตั้งเองจากหน้านี้ จะลองก่อนปล่อยให้ทุกคนเลยยุ่งยาก
- **ตอนนี้:** Settings > Updates > Advanced > "รับเวอร์ชันทดสอบด้วย" ใครติ๊กไว้จะได้ตัวทดสอบผ่านปุ่ม Update ปกติ คนอื่นได้เฉพาะเวอร์ชันที่เสร็จแล้ว

[Code signing policy](https://github.com/Littlei3oy/OhKey-Changer/blob/main/CODE_SIGNING_POLICY.md)


**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.85...v3.86

## v3.85 (2026-12-22)

**v3.85** — ภาษาไทยอยู่ด้านล่าง. Replaces v3.84, which was never released (it did not start).

##### Left click on the tray icon = a home panel next to the clock
- **Why:** seeing a battery level took 4–5 clicks, and with many tools the right-click menu kept growing.
- **Now:** one click shows what Oh!Key is doing, Pause, and your pinned tools. Tools with live information (batteries, macropad) get a card; the rest are small icons, so many pinned tools still fit. It opens on the screen you clicked, and closes when you click anywhere else.

##### Short, fixed right-click menu
- **Why:** the menu should not get longer with every tool you turn on.

##### Galaxy Buds: left / right / case
- **Why:** each bud and the case run down at different times; one combined number can't tell you which one needs charging.
- Each part warns on its own.

##### Battery readers per brand
- **Why:** every brand talks to the PC differently. One small reader per brand means a new brand can be added without touching the others.

##### Devices that are not connected no longer look connected
- **Why:** Windows keeps repeating the last level of a device that went away.

##### The "Rechargeable / Replaceable batteries" button is gone
- **Why:** people shouldn't have to set it, and guessing can be wrong (e.g. charged while not connected). Messages now say "charge it or change the batteries", and show when it was last full and how long the last round lasted.

##### Model codes typed on the Thai layout are fixed (ทึถๅ → m751)
- **Why:** codes mix letters and digits, so they weren't fixed before. Short Thai-looking syllables (ทุจ) stay Thai.

##### Safer
- **Why (found in an independent review before release):** battery history is now written in one step, so a half-written file can't wipe it; the panel can't get stuck on screen; Galaxy Buds retries slow down (2 → 60 min) when another app holds them, so they don't drain the buds or fill the log; the automatic test now catches a menu that uses a name that doesn't exist (what broke v3.84).

---

**ภาษาไทย** — แทน v3.84 ที่ไม่ได้ปล่อย (เปิดโปรแกรมไม่ขึ้น)

##### คลิกซ้ายที่ไอคอน = แผงหน้าหลักข้างนาฬิกา
- **ทำไม:** เดิมกว่าจะเห็นแบตต้องกด 4–5 ขั้น และถ้ามีเครื่องมือเยอะ เมนูคลิกขวาจะยาวไม่จบ
- **ตอนนี้:** คลิกเดียวเห็นสถานะ ปุ่มพัก และเครื่องมือที่ปักหมุดไว้ เครื่องมือที่มีข้อมูลสด (แบต, Macropad) เป็นการ์ด ที่เหลือเป็นไอคอนเล็ก ปักไว้มากแค่ไหนก็ยังไม่รก แผงขึ้นบนจอที่คลิก และหายไปเมื่อคลิกที่อื่น

##### เมนูคลิกขวาสั้นและคงที่
- **ทำไม:** เมนูไม่ควรยาวขึ้นตามจำนวนเครื่องมือ

##### แบต Galaxy Buds แยก ซ้าย / ขวา / เคส
- **ทำไม:** หูฟังแต่ละข้างกับเคสแบตหมดไม่พร้อมกัน ถ้ารู้แค่ค่ารวมก็ไม่รู้ว่าข้างไหนต้องชาร์จ
- แต่ละส่วนเตือนแยกกัน

##### อ่านแบตแยกตามยี่ห้อ
- **ทำไม:** แต่ละยี่ห้อคุยกับคอมไม่เหมือนกัน แยกเป็นตัวอ่านทีละยี่ห้อ จะเพิ่มยี่ห้อใหม่ได้โดยไม่กระทบของเดิม

##### อุปกรณ์ที่ไม่ได้เชื่อมไม่แสดงเป็นเชื่อมอยู่
- **ทำไม:** Windows ส่งค่าแบตเก่าค้างไว้ เลยดูเหมือนยังเชื่อมอยู่

##### เอาปุ่ม "แบบชาร์จ / แบบใส่ถ่าน" ออก
- **ทำไม:** ไม่ควรให้คนใช้ต้องตั้งเอง และเดาเองก็ผิดได้ เช่นถอดไปชาร์จตอนไม่ได้เชื่อม เลยใช้คำกลางๆ แทน และบอกว่าเต็มล่าสุดเมื่อไหร่ รอบก่อนใช้ได้กี่วัน

##### แปลงรหัสรุ่นที่พิมพ์ตอนแป้นเป็นไทย (ทึถๅ → m751)
- **ทำไม:** รหัสรุ่นมีตัวเลขปน ระบบเดิมเลยไม่แปลงให้ ส่วนพยางค์สั้นที่ดูเป็นไทย (ทุจ) ยังคงเป็นไทย

##### ปลอดภัยขึ้น
- **ทำไม (เจอจากการตรวจแยกก่อนปล่อย):** บันทึกประวัติแบตทีเดียวจบ ไฟล์เขียนไม่ครบจะไม่ลบประวัติ, แผงไม่ค้างบนจอ, Galaxy Buds ลองเชื่อมช้าลงเรื่อยๆ (2 → 60 นาที) ถ้ามีแอปอื่นใช้อยู่ จะได้ไม่กินแบตหูฟังและไม่ทำบันทึกล้น, ชุดทดสอบอัตโนมัติจับเมนูที่เรียกชื่อที่ไม่มีอยู่ได้แล้ว (สาเหตุที่ v3.84 เปิดไม่ขึ้น)

[Code signing policy](https://github.com/Littlei3oy/OhKey-Changer/blob/main/CODE_SIGNING_POLICY.md)

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.84...v3.85

## v3.83 (2026-12-22)

Cleaner tray menu. Device batteries opens inside Settings with a card per device; warnings at 20%, 10% and 5%, never during a full-screen game.

[Code signing policy](https://github.com/Littlei3oy/OhKey-Changer/blob/main/CODE_SIGNING_POLICY.md)


**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.82...v3.83

## v3.82 (2026-12-22)

Tray > Tools... opens Settings > Tools. Device batteries has its own window with a bar per device.

[Code signing policy](https://github.com/Littlei3oy/OhKey-Changer/blob/main/CODE_SIGNING_POLICY.md)


**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.81...v3.82

## v3.81 (2026-12-22)

Device batteries has its own battery icon in Settings > Tools.

[Code signing policy](https://github.com/Littlei3oy/OhKey-Changer/blob/main/CODE_SIGNING_POLICY.md)


**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.80...v3.81

## v3.80 (2026-12-22)

New tool: Device batteries (Settings > Tools), with a low-battery warning. Windows files no longer wait for the Mac build.

[Code signing policy](https://github.com/Littlei3oy/OhKey-Changer/blob/main/CODE_SIGNING_POLICY.md)


**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.79...v3.80

## v3.79 (2026-12-22)

New tool: Device batteries (Settings > Tools). Battery of Bluetooth devices and Logitech receivers in the tray Tools menu, with a low-battery warning.

## v3.78 (2026-12-13)

Games: a key held down (wwwww) is never changed.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.77...v3.78

## v3.77 (2026-12-13)

Games: Oh!Key rests while a full-screen game is in front, and works again when you leave the game.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.76...v3.77

## v3.76 (2026-12-08)

Fix: English words typed on the Thai layout like claude (แสฟีกำ) are now fixed. A word you fix by hand twice is fixed by itself from then on.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.75...v3.76

## v3.75 (2026-12-08)

Fix: capital-letter words typed on the Thai layout (AOT -> ฤฯธ) are now fixed.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.74...v3.75

## v3.74 (2026-12-08)

Fix: after Oh!Key fixed a word into Thai, some apps (chat boxes, Electron apps) kept the English layout and the rest came out in English. Oh!Key now types the rest in Thai. Settings > Updates shows by itself whether a new version is out, with an Update button right there.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.73...v3.74

## v3.73 (2026-12-08)

Fix: Thai typed with no space could turn partly into English when a piece of it was not in the word list (a name, slang, a typo). Thai that reads as Thai now always stays Thai.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.72...v3.73

## v3.72 (2026-12-07)

Macropad setup page: new light look, reads the keys already on the macropad when it connects and shows them, and the LED light settings are easy to find.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.71...v3.72

## v3.71 (2026-12-07)

New versions: no more "Update now?" box. A short message, like the fix messages, says once that a new version is out; update from the tray menu > Update when you want.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.70...v3.71

## v3.70 (2026-12-07)

Macropad: when your keys are numpad digits and Windows started with NumLock off (the keys then act as Home / arrows / Page Up), Oh!Key turns NumLock on when it sets the keys.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.69...v3.70

## v3.69 (2026-12-06)

Macropad: every step is written to logs\macropad.txt (device found, keys written, keys read back), so a problem can be found without asking you to test anything.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.68...v3.69

## v3.68 (2026-12-06)

Macropad: Oh!Key reads the keys back from the macropad every few seconds and writes them again when it forgot them, also after a quick unplug and plug-in. The key layout of the older stand-alone macropad program is used by itself.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.67...v3.68

## v3.67 (2026-12-06)

Fix: Update from v3.64 with the Macropad tool on closed Oh!Key and did not install. The Setup now closes any Oh!Key left open, so pressing Update works again.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.66...v3.67

## v3.66 (2026-12-06)

Fix: Oh!Key could close with "Invalid menu handle" right after choosing Tools in the tray menu.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.65...v3.66

## v3.65 (2026-12-06)

Macropad keys made simple: one button, "Set up keys". Save on the setup page and the keys are set at once - no file to pick. A status line says if the macropad is plugged in and when its keys were set. An older stand-alone macropad program can be removed from the card; its key layout is kept. A layout file chosen in v3.64 is copied in, so no keys are lost.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.64...v3.65

## v3.64 (2026-12-06)

New tool: Macropad keys (12-key / 3-knob CH57x macropads, Windows). Turn it on in Settings > Tools, press Open to choose what each key and knob does, and save. Oh!Key writes the keys again every time the macropad is plugged in. "Set keys now" writes them at once.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.63...v3.64

## v3.63 (2026-12-06)

Tray menu > Tools... opens Settings straight at the Tools page (one click). Once tools are turned on, Tools is a submenu of them with "Manage tools..." at the bottom. If Settings is already open, it switches to the Tools page.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.62...v3.63

## v3.62 (2026-12-06)

Tray menu > Tools... opens Settings straight at the Tools page (one click). Once tools are turned on, Tools is a submenu of them with "Manage tools..." at the bottom. If Settings is already open, it switches to the Tools page.

## v3.61 (2026-12-06)

Settings > Tools now looks like an app store: a card for each tool with what it does, "In use" and "Not in use", one big button (Turn on / Open), pin, and "..." to turn it off.

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.60...v3.61

## v3.60 (2026-12-06)

New: Tools (tray menu > Tools, and Settings > Tools). Every tool is optional and off until you turn it on. Tools you turn on appear in the tray menu; pin the ones you use most to the top. The first tools are on the way: until then they show as "coming soon".

#### What's Changed
* Add Tools menu (hidden until the web tools are online) by @Littlei3oy in https://github.com/Littlei3oy/OhKey-Changer/pull/1

#### New Contributors
* @Littlei3oy made their first contribution in https://github.com/Littlei3oy/OhKey-Changer/pull/1

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.59...v3.60

## v3.59 (2026-12-02)

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.58...v3.59

## v3.58 (2026-12-01)

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.57...v3.58

## v3.57 (2026-12-01)

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.56...v3.57

## v3.56 (2026-12-01)

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.55...v3.56

## v3.55 (2026-12-01)

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.54...v3.55

## v3.54 (2026-11-30)

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.53...v3.54

## v3.53 (2026-11-30)

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/compare/v3.52...v3.53

## v3.52 (2026-11-30)

**Full Changelog**: https://github.com/Littlei3oy/OhKey-Changer/commits/v3.52
