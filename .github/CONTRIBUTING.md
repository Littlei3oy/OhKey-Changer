# Help with Oh!Key

ภาษาไทยอยู่ด้านล่าง

You do not need to write code. These help the most:

- **A word was changed wrongly, or not fixed.** [Tell us](https://github.com/Littlei3oy/OhKey-Changer/issues/new?template=wrong-fix.yml): what you typed, what you got, in which program. Never send a password.
- **You speak Russian, Ukrainian, Arabic, Hebrew or Korean.** Only our tests have typed these languages so far. Use Oh!Key for a day and tell us what feels wrong.
- **Translate.** The texts are in [`lang/`](../lang). Chinese, Japanese and Vietnamese are only partly translated. Change the right-hand side and open a pull request.
- **A safety problem.** [Report it privately](https://github.com/Littlei3oy/OhKey-Changer/security/advisories/new), not as an issue.

If you do write code: read [PRINCIPLES.md](../PRINCIPLES.md) first. A fix for a word starts with a line in `tests/eval.py`, and `python tests/eval.py` must print PASS. Say in the pull request what changed and why.

---

# ช่วย Oh!Key ได้ยังไงบ้าง

ไม่ต้องเขียนโค้ดเป็นก็ช่วยได้

- **เจอคำที่แก้ผิด หรือไม่ยอมแก้** [แจ้งที่นี่](https://github.com/Littlei3oy/OhKey-Changer/issues/new?template=wrong-fix.yml) บอกว่าพิมพ์อะไร ได้อะไร ในโปรแกรมไหน ห้ามส่งรหัสผ่านมา
- **ใช้ภาษารัสเซีย ยูเครน อาหรับ ฮีบรู หรือเกาหลี** ตอนนี้มีแค่เทสของเราที่พิมพ์ภาษาเหล่านี้ ลองใช้สักวันแล้วบอกเราว่าตรงไหนแปลก
- **ช่วยแปล** ข้อความอยู่ใน [`lang/`](../lang) จีน ญี่ปุ่น และเวียดนามยังแปลไม่ครบ
- **เจอช่องโหว่** [แจ้งแบบส่วนตัว](https://github.com/Littlei3oy/OhKey-Changer/security/advisories/new) อย่าเปิดเป็น issue
