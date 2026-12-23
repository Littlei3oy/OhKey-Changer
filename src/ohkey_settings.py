"""Oh!Key - Settings window (tkinter). Opened as its own process: OhKey --settings.
Every change is written to OhKey.ini / the word lists at once; the running Oh!Key sees the file
change within a second and reloads - so there is no Save button."""
import os
import re
import threading
import time
import tkinter as tk
from tkinter import ttk as _ttk, messagebox, filedialog
import types
from ohkey_lang import tr, LANGUAGES


def _translating(cls):
    class W(cls):
        def __init__(self, *a, **k):
            if isinstance(k.get("text"), str) and k["text"].strip():
                k["text"] = tr(k["text"])
            super().__init__(*a, **k)

        def configure(self, cnf=None, **k):
            if isinstance(k.get("text"), str) and k["text"].strip():
                k["text"] = tr(k["text"])
            return super().configure(cnf, **k)
        config = configure
    W.__name__ = cls.__name__
    return W


ttk = types.SimpleNamespace(**{n: getattr(_ttk, n) for n in dir(_ttk) if not n.startswith("_")})
for _n in ("Label", "Button", "Checkbutton", "Radiobutton", "LabelFrame"):
    setattr(ttk, _n, _translating(getattr(_ttk, _n)))

PAD = 10

STYLES = (
    ("windows", "Windows notification",
     "Windows notification at the bottom-right. Windows hides it while Do not disturb is on (then Oh!Key shows its own box)."),
    ("tray", "Oh!Key box, bottom-right",
     "Oh!Key's own box at the bottom-right of the main display. Do not disturb can't hide it. Click it to undo the fix."),
    ("cursor", "Next to the text cursor",
     "A small box under the line you are typing, so you see it without looking at the corner."),
)


def draw_example(cv, style, fam):
    """small picture of what each popup style looks like"""
    cv.delete("all")
    W, H = 300, 74
    if style == "windows":
        cv.create_rectangle(0, 0, W, H, fill="#d9dde3", outline="")
        cv.create_rectangle(70, 6, W - 6, H - 6, fill="#2b2b2b", outline="#3a3a3a")
        cv.create_text(80, 15, anchor="w", text="Oh!Key - Automatic fix", fill="#ffffff", font=(fam, 8, "bold"))
        cv.create_text(80, 35, anchor="w", text="l;ylfu \u00bb สวัสดี", fill="#ffffff", font=(fam, 10))
        cv.create_text(80, 54, anchor="w", text="[Shift+Backspace] to undo.", fill="#c8c8c8", font=(fam, 8))
    elif style == "tray":
        cv.create_rectangle(0, 0, W, H, fill="#d9dde3", outline="")
        cv.create_rectangle(80, 8, W - 8, H - 8, fill="#ffffff", outline="#9aa4b2")
        cv.create_text(90, 18, anchor="w", text="Oh!Key  -  Automatic fix", fill="#004dbb", font=(fam, 8, "bold"))
        cv.create_text(90, 37, anchor="w", text="l;ylfu  \u00bb  สวัสดี", fill="#111111", font=(fam, 10))
        cv.create_text(90, 54, anchor="w", text="[Shift+Backspace] or click here to undo", fill="#5b6573", font=(fam, 7))
    else:
        cv.create_rectangle(0, 0, W, H, fill="#ffffff", outline="#c8ccd2")
        t = cv.create_text(10, 14, anchor="w", text="ไปเที่ยวกันไหม สวัสดี", fill="#111111", font=(fam, 10))
        x = cv.bbox(t)[2] + 2
        cv.create_line(x, 5, x, 23, fill="#111111")
        cv.create_rectangle(100, 28, W - 10, H - 6, fill="#ffffff", outline="#9aa4b2")
        cv.create_text(110, 40, anchor="w", text="Oh!Key  -  Automatic fix", fill="#004dbb", font=(fam, 7, "bold"))
        cv.create_text(110, 57, anchor="w", text="l;ylfu  \u00bb  สวัสดี", fill="#111111", font=(fam, 9))


def popup_styles(app, parent, font):
    """Popup style: 3 choices, each with a picture and a button that shows the real popup"""
    import time
    box = ttk.LabelFrame(parent, text="Popup style", padding=PAD)
    box.pack(fill="x", pady=(6, 8))
    cur = tk.StringVar(value={"cursor": "cursor", "tray": "tray"}.get(app.ini_get("PopupStyle", "windows").lower(), "windows"))
    fam = "Leelawadee UI" if app.IS_WIN else font[0]

    def choose(v):
        cur.set(v)
        app.ini_set("PopupStyle", v)

    def try_it(v):
        choose(v)
        app.ini_set("TestPopup", str(time.time()))      # the running Oh!Key shows a real example
    for i, (value, label, note) in enumerate(STYLES):
        row = ttk.Frame(box)
        row.pack(fill="x", pady=(0 if i == 0 else 10, 0))
        left = ttk.Frame(row)
        left.pack(side="left", fill="x", expand=True)
        ttk.Radiobutton(left, text=label, value=value, variable=cur, command=lambda v=value: choose(v)).pack(anchor="w")
        ttk.Label(left, text=note, style="Hint.TLabel", wraplength=330, justify="left").pack(anchor="w", padx=(22, 0))
        ttk.Button(left, text="Show it for real", command=lambda v=value: try_it(v)).pack(anchor="w", padx=(22, 0), pady=(4, 0))
        cv = tk.Canvas(row, width=300, height=74, highlightthickness=0, cursor="hand2")
        cv.pack(side="right", padx=(8, 0))
        draw_example(cv, value, fam)
        cv.bind("<Button-1>", lambda _e, v=value: choose(v))



TK_TO_VK = {"Control_L": 0xA2, "Control_R": 0xA3, "Shift_L": 0xA0, "Shift_R": 0xA1, "Alt_L": 0xA4, "Alt_R": 0xA5,
            "Win_L": 0x5B, "Win_R": 0x5C, "App": 0x5D, "Caps_Lock": 0x14, "Num_Lock": 0x90, "Scroll_Lock": 0x91}


def key_name(app, keys):
    return tr("Off (does nothing)") if not keys else app.keys_text(keys)


def capture_box(parent, app, on_key, combo=False):
    """a box you click, then press a key - or, with combo=True, hold several keys together
    (Ctrl + C): the combination is taken when all keys are let go. Returns (widget, show, state)."""
    var = tk.StringVar(value=tr("Click here, then press the key"))
    box = tk.Label(parent, textvariable=var, width=26, relief="solid", bd=1, bg="#ffffff", fg="#111111",
                   padx=10, pady=8, cursor="hand2", font=("Segoe UI", 11))
    st = {"keys": (), "down": set(), "rec": []}

    def show(keys):
        st["keys"] = tuple(keys)
        var.set(app.keys_text(st["keys"]) if st["keys"] else tr("Click here, then press the key"))

    def vk_of(e):
        return TK_TO_VK.get(e.keysym) or e.keycode

    def stop():
        box.unbind("<KeyPress>")
        box.unbind("<KeyRelease>")
        box.config(bg="#ffffff")

    def press(e):
        if e.keysym == "Escape" and not st["rec"]:
            stop()
            show(st["keys"])
            return "break"
        v = vk_of(e)
        if not combo:
            stop()
            show((v,))
            on_key(st["keys"])
            return "break"
        st["down"].add(v)
        if v not in st["rec"]:
            st["rec"].append(v)
        var.set(app.keys_text(st["rec"]) + "  ...")
        return "break"

    def release(e):
        st["down"].discard(vk_of(e))
        if combo and st["rec"] and not st["down"]:   # all keys let go: that is the combination
            stop()
            show(st["rec"])
            on_key(st["keys"])
        return "break"

    def start(_=None):
        st["down"], st["rec"] = set(), []
        var.set(tr("Press the keys now... (several at once is fine)") if combo else tr("Press the key now... (Esc = cancel)"))
        box.config(bg="#FEF3C7")
        box.focus_set()
        box.bind("<KeyPress>", press)
        box.bind("<KeyRelease>", release)
    box.bind("<Button-1>", start)
    return box, show, st


def key_dialog(parent, app, src=None, dst=(), on_ok=None):
    """Add / change one key: 1) which key  2) turn it off, or make it work as other key(s)"""
    win = tk.Toplevel(parent)
    win.title(tr("Key"))
    win.transient(parent.winfo_toplevel())
    win.resizable(False, False)
    body = ttk.Frame(win, padding=20)
    body.pack(fill="both")
    names = list(app.KEY_OFF_NAMES.items())

    def picker(row, choose, text="or pick from the list"):
        cb = ttk.Combobox(row, state="readonly", width=22, values=[n for _, n in names])
        cb.set(tr(text))

        def picked(_e):
            choose(next(v for v, n in names if n == cb.get()))
            cb.set(tr(text))
        cb.bind("<<ComboboxSelected>>", picked)
        cb.pack(side="left", padx=(10, 0))

    ttk.Label(body, text="1)  Which key?", font=("Segoe UI", 11, "bold")).pack(anchor="w")
    r1 = ttk.Frame(body)
    r1.pack(fill="x", pady=(6, 16))
    b1, show1, st1 = capture_box(r1, app, lambda k: None)
    b1.pack(side="left")
    picker(r1, lambda v: show1((v,)))
    if src:
        show1((src,))

    ttk.Label(body, text="2)  What should it do?", font=("Segoe UI", 11, "bold")).pack(anchor="w")
    what = tk.StringVar(value="key" if dst else "off")
    ttk.Radiobutton(body, text="Turn this key off (nothing happens)", value="off", variable=what).pack(anchor="w", pady=(6, 2))
    r2 = ttk.Frame(body)
    r2.pack(fill="x", pady=(2, 0))
    ttk.Radiobutton(r2, text="Work as:", value="key", variable=what).pack(side="left")
    b2, show2, st2 = capture_box(r2, app, lambda k: what.set("key"), combo=True)
    b2.pack(side="left", padx=(8, 0))
    if dst:
        show2(dst)
    r3 = ttk.Frame(body)
    r3.pack(fill="x", pady=(6, 0))
    ttk.Label(r3, text=" " * 26).pack(side="left")

    def add_one(v):
        if v not in st2["keys"]:
            show2(st2["keys"] + (v,))
        what.set("key")
    picker(r3, add_one, "+ add a key from the list")
    ttk.Button(r3, text="Clear", width=8, command=lambda: show2(())).pack(side="left", padx=(6, 0))
    ttk.Label(body, text="You can hold several keys together, e.g. Ctrl + C. It is taken when you let go of all of them.",
              style="Hint.TLabel").pack(anchor="w", pady=(8, 0))

    msg = ttk.Label(body, text="", foreground="#B91C1C")
    msg.pack(anchor="w", pady=(8, 0))

    def ok():
        a = st1["keys"][0] if st1["keys"] else None
        b = () if what.get() == "off" else st2["keys"]
        if not a:
            msg.config(text="Choose a key in step 1 first")
            return
        if what.get() == "key" and not b:
            msg.config(text="Choose the key(s) in step 2")
            return
        if b == (a,):
            msg.config(text="That is the same key - nothing to change")
            return
        win.destroy()
        on_ok(a, b)
    btns = ttk.Frame(body)
    btns.pack(fill="x", pady=(16, 0))
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right")
    ttk.Button(btns, text="Save", command=ok).pack(side="right", padx=(0, 8))
    win.grab_set()


def keys_off_page(app, f, hint):
    """turn keys off or make them work as another key 
    (e.g. a broken key). Saved in OhKey.ini as KeyMap; the running Oh!Key applies it at once."""
    hint(f, "Turn off a broken key, or make a key work as another key or several keys together (e.g. Ctrl + C). It also works while fixing is off.")
    m = app.parse_keymap(app.ini_get("KeyMap", ""), app.ini_get("BlockKeys", ""))
    tv = ttk.Treeview(f, columns=("src", "dst"), show="headings", height=8, selectmode="browse")
    tv.heading("src", text=tr("Key"))
    tv.heading("dst", text=tr("Works as"))
    tv.column("src", width=260)
    tv.column("dst", width=300)
    tv.pack(fill="x")
    empty = ttk.Label(f, text="No keys set yet - press + Add key", style="Hint.TLabel")

    def refresh():
        app.ini_set("KeyMap", app.keymap_text(m))
        app.ini_set("BlockKeys", "")                 # moved into KeyMap
        tv.delete(*tv.get_children())
        for a, b in sorted(m.items()):
            tv.insert("", "end", iid=str(a), values=(app.key_off_name(a), key_name(app, b)))
        if m:
            empty.pack_forget()
        else:
            empty.pack(anchor="w", pady=(6, 0), before=row)

    def put(a, b, old=None):
        if old is not None and old != a:
            m.pop(old, None)
        m[a] = b
        refresh()

    def selected():
        sel = tv.selection()
        return int(sel[0]) if sel else None

    def edit(_=None):
        a = selected()
        if a is not None:
            key_dialog(f, app, a, m[a], lambda x, y: put(x, y, old=a))

    def remove():
        a = selected()
        if a is not None:
            m.pop(a, None)
            refresh()
    tv.bind("<Double-1>", edit)
    row = ttk.Frame(f)
    row.pack(fill="x", pady=(10, 0))
    ttk.Button(row, text="+ Add key", command=lambda: key_dialog(f, app, on_ok=put)).pack(side="left")
    ttk.Button(row, text="Change", command=edit).pack(side="left", padx=(8, 0))
    ttk.Button(row, text="Remove (key works normally)", command=remove).pack(side="left", padx=(8, 0))
    refresh()


RESTART = {"again": False}


TOOL_LOOK = {"Text": ("Aa", "#2563EB"), "PDF": ("PDF", "#DC2626"), "Images": ("IMG", "#0D9488"),
             "QR": ("QR", "#7C3AED"), "Audio": ("\u266a", "#3730A3"), "Dates": ("31", "#D97706"), "Devices": ("\u2328", "#374151"),
             "Computer": ("PC", "#B45309")}


def _device_icon(parent, kind, on, bg):
    """a drawn icon per device type (a font glyph looks different on every PC)"""
    c = tk.Canvas(parent, width=44, height=44, bg=bg, highlightthickness=0)
    tint, ink = ("#EEF2FF", "#1D4ED8") if on else ("#F3F4F6", "#6B7280")
    c.create_rectangle(0, 0, 44, 44, fill=tint, outline="")
    if kind == "mouse":
        c.create_oval(14, 9, 30, 35, outline=ink, width=2)
        c.create_line(22, 13, 22, 19, fill=ink, width=2)
    elif kind == "keyboard":
        c.create_rectangle(8, 14, 36, 30, outline=ink, width=2)
        for x in (13, 19, 25, 31):
            c.create_rectangle(x - 1, 18, x + 1, 20, fill=ink, outline="")
        c.create_line(15, 25, 29, 25, fill=ink, width=2)
    elif kind == "headphones":
        c.create_arc(10, 9, 34, 33, start=0, extent=180, style="arc", outline=ink, width=2)
        c.create_rectangle(9, 22, 15, 33, outline=ink, width=2)
        c.create_rectangle(29, 22, 35, 33, outline=ink, width=2)
    else:
        c.create_rectangle(9, 16, 32, 28, outline=ink, width=2)
        c.create_rectangle(33, 19, 35, 25, fill=ink, outline="")
    return c


MOUSE_BUTTONS = ((0x05, "Side button: back"), (0x06, "Side button: forward"), (0x04, "Middle button (wheel click)"))


def mouse_dialog(parent, app, title, dst, on_ok):
    """what one mouse button does: as normal, nothing, keys together (Ctrl + C, Alt + A + B), or keys one after
    another in one click (Ctrl + C, then Ctrl + V). Only the chosen answer shows its boxes"""
    win = tk.Toplevel(parent)
    win.title(tr(title))
    win.transient(parent.winfo_toplevel())
    win.resizable(False, False)
    body = ttk.Frame(win, padding=20)
    body.pack(fill="both")
    ttk.Label(body, text=title, font=("Segoe UI", 11, "bold")).pack(anchor="w")
    steps = list(dst) if dst and app.is_steps(dst) else []
    st = {"keys": () if steps else tuple(dst or ())}
    what = tk.StringVar(value="steps" if steps else "key" if dst else "off" if dst == () else "normal")
    names = list(app.KEY_OFF_NAMES.items())
    boxes = {}

    def picker(row, choose):
        cb = ttk.Combobox(row, state="readonly", width=24, values=[n for _, n in names])
        cb.set(tr("+ add a key from the list"))
        cb.bind("<<ComboboxSelected>>", lambda _e: choose(next(v for v, n in names if n == cb.get())))
        cb.pack(side="left", padx=(8, 0))

    def draw():
        for k, f in boxes.items():
            for w in f.winfo_children():
                w.destroy()
            if k != what.get():
                f.pack_forget()
            else:
                f.pack(fill="x", padx=(24, 0), pady=(2, 6), after=radios[k])
        if what.get() == "key":
            f = boxes["key"]
            r = ttk.Frame(f)
            r.pack(anchor="w")

            def took(keys):
                st["keys"] = tuple(keys)
            b, show, _state = capture_box(r, app, took, combo=True)
            b.pack(side="left")
            if st["keys"]:
                show(st["keys"])

            def add(v):
                if v not in st["keys"]:
                    st["keys"] += (v,)
                win.after_idle(draw)
            picker(r, add)
            ttk.Label(f, text="Click the box and hold the keys together, one more at a time, then let go of all. E.g. Alt, A and B.",
                      style="Hint.TLabel", wraplength=440).pack(anchor="w", pady=(6, 0))
        elif what.get() == "steps":
            f = boxes["steps"]
            for n, keys in enumerate(steps):
                r = ttk.Frame(f)
                r.pack(fill="x", pady=2)
                _ttk.Label(r, text="%d." % (n + 1), width=3).pack(side="left")
                tk.Label(r, text=app.keys_text(keys), bg="#EFF6FF", fg="#1D4ED8", padx=10, pady=5, font=("Segoe UI", 10)).pack(side="left")
                ttk.Button(r, text="Remove", command=lambda n=n: (steps.pop(n), draw())).pack(side="right")
            if len(steps) < 12:
                r = ttk.Frame(f)
                r.pack(anchor="w", pady=(4, 0))
                _ttk.Label(r, text="%d." % (len(steps) + 1), width=3).pack(side="left")

                def one_more(keys):
                    steps.append(tuple(keys))
                    win.after_idle(draw)
                b, _show, _state = capture_box(r, app, one_more, combo=True)
                b.pack(side="left")
                picker(r, lambda v: one_more((v,)))
            ttk.Label(f, text="One click presses them in this order. Each step is one key, or keys together. "
                              "Some online games do not allow this.",
                      style="Hint.TLabel", wraplength=440).pack(anchor="w", pady=(6, 0))
        msg.config(text="")

    radios = {}
    msg = ttk.Label(body, text="", foreground="#B91C1C")
    for k, label in (("normal", "Works as normal"), ("off", "Does nothing"), ("key", "Keys together"),
                     ("steps", "Keys one after another, in one click")):
        radios[k] = ttk.Radiobutton(body, text=label, value=k, variable=what, command=draw)
        radios[k].pack(anchor="w", pady=(8 if k == "normal" else 2, 2))
        if k in ("key", "steps"):
            boxes[k] = ttk.Frame(body)
    msg.pack(anchor="w", pady=(6, 0))

    def ok():
        k = what.get()
        if (k == "key" and not st["keys"]) or (k == "steps" and not steps):
            msg.config(text=tr("Click the box and press the key(s) first"))
            return
        win.destroy()
        on_ok(None if k == "normal" else () if k == "off" else st["keys"] if k == "key" else
              tuple(steps) if len(steps) > 1 else steps[0])
    btns = ttk.Frame(body)
    btns.pack(fill="x", pady=(14, 0))
    ttk.Button(btns, text="Cancel", command=win.destroy).pack(side="right")
    ttk.Button(btns, text="Save", command=ok).pack(side="right", padx=(0, 8))
    draw()
    win.grab_set()
    return win


def mouse_view(app, f, root, font, back):
    """Tools > Mouse buttons, shown in place of the tools list. Saved in OhKey.ini as MouseMap (same form as
    KeyMap, buttons 0x04/0x05/0x06) and MouseApps; the running Oh!Key uses them only while the tool is on."""
    fam, size = font
    BG, CARD, INK, GREY, BLUE = "#F3F4F6", "#FFFFFF", "#111827", "#4B5563", "#1D4ED8"
    page = tk.Frame(f, bg=BG)
    page.pack(fill="both", expand=True)
    link = tk.Label(page, text="\u2039  " + tr("Tools"), bg=BG, fg=BLUE, cursor="hand2", font=(fam, size, "bold"))
    link.pack(anchor="w")
    link.bind("<Button-1>", lambda _e: back())
    head = tk.Frame(page, bg=BG)
    head.pack(fill="x", pady=(10, 12))
    __import__("ohkey_icon").tool_icon(tk, head, "mouse", 52, BG).pack(side="left", padx=(0, 14))
    t = tk.Frame(head, bg=BG)
    t.pack(side="left", fill="x", expand=True)
    tk.Label(t, text=tr("Mouse buttons"), bg=BG, fg=INK, font=(fam, size + 5, "bold")).pack(anchor="w")
    tk.Label(t, text=tr("Works only while this tool is on. Turn it off in Tools and the mouse works as normal again."),
             bg=BG, fg=GREY, font=(fam, size), wraplength=520, justify="left").pack(anchor="w")
    m = app.parse_mousemap(app.ini_get("MouseMap", ""))
    card = tk.Frame(page, bg=CARD, highlightthickness=1, highlightbackground="#E5E7EB")
    card.pack(fill="x")

    def draw():
        for w in card.winfo_children():
            w.destroy()
        for i, (btn, name) in enumerate(MOUSE_BUTTONS):
            row = tk.Frame(card, bg=CARD)
            row.pack(fill="x", padx=16, pady=(12 if i == 0 else 4, 12 if i == 2 else 4))
            tk.Label(row, text=tr(name), bg=CARD, fg=INK, font=(fam, size, "bold"), width=26, anchor="w").pack(side="left")
            now = tr("As normal") if btn not in m else key_name(app, m[btn])
            tk.Label(row, text=now, bg=CARD, fg=GREY if btn not in m else BLUE, font=(fam, size), anchor="w", wraplength=230, justify="left").pack(side="left", fill="x", expand=True)
            ttk.Button(row, text="Change", command=lambda b=btn, n=name: change(b, n)).pack(side="right")

    def change(btn, name):
        def done(keys):
            if keys is None:
                m.pop(btn, None)
            else:
                m[btn] = keys
            app.ini_set("MouseMap", app.mousemap_text(m))
            draw()
        mouse_dialog(page, app, tr(name), m.get(btn), done)
    draw()
    tk.Label(page, text=tr("Where the changed buttons work"), bg=BG, fg=INK, font=(fam, size, "bold")).pack(anchor="w", pady=(16, 6))
    where = tk.Frame(page, bg=BG)
    where.pack(fill="x")
    st = {"some": bool(app.ini_get("MouseApps", "").strip()), "running": None}

    def apps():
        return [x.strip().lower() for x in app.ini_get("MouseApps", "").split(",") if x.strip()]

    def save(names):
        app.ini_set("MouseApps", ",".join(names))
        draw_where()

    def pick_where(some):
        st["some"] = some == "some"
        save(apps() if st["some"] else [])

    def draw_where():
        for w in where.winfo_children():
            w.destroy()
        choice_rows(where, font, [("all", "In every program", ""),
                                  ("some", "Only in programs I choose", "For example only while a game is open.")],
                    "some" if st["some"] else "all", pick_where)
        if not st["some"]:
            return
        for name in apps():
            r = tk.Frame(where, bg=CARD, highlightthickness=1, highlightbackground="#E5E7EB", padx=12, pady=4)
            r.pack(fill="x", pady=(0, 4))
            tk.Label(r, text=re.sub(r"\.exe$", "", name), bg=CARD, fg=INK, font=(fam, size)).pack(side="left")
            ttk.Button(r, text="Remove", command=lambda n=name: save([x for x in apps() if x != n])).pack(side="right")
        if not apps():
            tk.Label(where, text=tr("No program chosen yet, so the buttons work in every program."), bg=BG, fg="#B45309",
                     font=(fam, size)).pack(anchor="w", pady=(0, 4))
        r = tk.Frame(where, bg=BG)
        r.pack(fill="x", pady=(2, 0))
        box = _ttk.Combobox(r, state="readonly", width=34)
        box.set(tr("Open the program first, then choose it here"))

        def fill():                                  # asked again each time the list opens: the game may have just started
            st["running"] = {re.sub(r"(?i)\.exe$", "", x): x.lower() for x in app.running_apps()}
            box.configure(values=sorted((n for n, x in st["running"].items() if x not in apps()), key=str.lower))
        box.configure(postcommand=fill)
        box.bind("<<ComboboxSelected>>", lambda _e: save(apps() + [st["running"][box.get()]]))
        box.pack(side="left")
    draw_where()
    return page


def tool_page(f, font, tool_id, name, back):
    """the top every tool page shares: back link, icon, name, and one line that says what is going on NOW.
    -> (page, state label)"""
    fam, size = font
    BG = "#F3F4F6"
    page = tk.Frame(f, bg=BG)
    page.pack(fill="both", expand=True)
    link = tk.Label(page, text="\u2039  " + tr("Tools"), bg=BG, fg="#1D4ED8", cursor="hand2", font=(fam, size, "bold"))
    link.pack(anchor="w")
    link.bind("<Button-1>", lambda _e: back())
    head = tk.Frame(page, bg=BG)
    head.pack(fill="x", pady=(10, 12))
    __import__("ohkey_icon").tool_icon(tk, head, tool_id, 52, BG).pack(side="left", padx=(0, 14))
    t = tk.Frame(head, bg=BG)
    t.pack(side="left", fill="x", expand=True)
    tk.Label(t, text=tr(name), bg=BG, fg="#111827", font=(fam, size + 5, "bold")).pack(anchor="w")
    state = tk.Label(t, bg=BG, fg="#4B5563", font=(fam, size + 1, "bold"), wraplength=520, justify="left")
    state.pack(anchor="w")
    import ohkey_tools
    if tool_id in ohkey_tools.ADMIN:
        admin_line(page, (fam, size), tr(ohkey_tools.ADMIN[tool_id]), wrap=520).pack(anchor="w", pady=(0, 12))
    return page, state


def admin_line(parent, font, text, pad=(10, 6), wrap=0):
    """a shield and a text: this needs administrator rights"""
    from PIL import ImageTk
    import ohkey_icon
    bg, ink = "#FFFBEB", "#92400E"
    f = tk.Frame(parent, bg=bg, highlightthickness=1, highlightbackground="#FCD34D", padx=pad[0], pady=pad[1])
    pic = ImageTk.PhotoImage(ohkey_icon.sign("shield", 14, "#B45309", bg), master=parent)
    i = tk.Label(f, image=pic, bg=bg, bd=0)
    i.photo = pic
    i.pack(side="left", padx=(0, 5))
    tk.Label(f, text=text, bg=bg, fg=ink, font=font, wraplength=wrap, justify="left", bd=0).pack(side="left")
    return f


def on_click(w, cmd):
    """the whole row works as one button, with the mouse and with Tab + Space / Enter"""
    def bind(x):
        x.bind("<Button-1>", lambda _e: cmd())
        for k in x.winfo_children():
            bind(k)
    bind(w)
    w.configure(cursor="hand2", takefocus=1)
    w.bind("<space>", lambda _e: cmd())
    w.bind("<Return>", lambda _e: cmd())


def choice_rows(parent, font, options, current, pick):
    """one choice out of a few, one per line: [(value, title, what it means)]. The chosen one is blue with a
    filled circle, so nobody has to guess what is chosen now"""
    fam, size = font
    for value, title, note in options:
        on = value == current
        bg, edge = ("#EFF6FF", "#1D4ED8") if on else ("#FFFFFF", "#D1D5DB")
        r = tk.Frame(parent, bg=bg, highlightthickness=2 if on else 1, highlightbackground=edge, highlightcolor="#1D4ED8",
                     padx=12, pady=8)
        r.pack(fill="x", pady=(0, 6))
        c = tk.Canvas(r, width=20, height=20, bg=bg, highlightthickness=0)
        c.create_oval(2, 2, 17, 17, outline="#1D4ED8" if on else "#6B7280", width=2)
        if on:
            c.create_oval(6, 6, 13, 13, fill="#1D4ED8", outline="#1D4ED8")
        c.pack(side="left", padx=(0, 10))
        t = tk.Frame(r, bg=bg)
        t.pack(side="left", fill="x", expand=True)
        tk.Label(t, text=tr(title), bg=bg, fg="#111827", font=(fam, size, "bold")).pack(anchor="w")
        if note:
            tk.Label(t, text=tr(note), bg=bg, fg="#4B5563", font=(fam, size - 1), wraplength=460, justify="left").pack(anchor="w")
        on_click(r, lambda v=value: pick(v))


def choice_chips(parent, font, options, current, pick, tr=tr):
    """the same for short choices, side by side: [(value, label)]; the chosen one is filled and ticked"""
    fam, size = font
    row = tk.Frame(parent, bg=parent.cget("bg"))
    row.pack(anchor="w")
    for value, label in options:
        on = value == current
        b = tk.Label(row, text=("\u2713 " if on else "") + tr(label), bg="#1D4ED8" if on else "#FFFFFF",
                     fg="#FFFFFF" if on else "#111827", font=(fam, size, "bold" if on else "normal"), padx=12, pady=6,
                     highlightthickness=1, highlightbackground="#1D4ED8" if on else "#D1D5DB", highlightcolor="#111827")
        b.pack(side="left", padx=(0, 6))
        on_click(b, lambda v=value: pick(v))


def day_chips(parent, font, chosen, flip):
    """seven weekdays, any number of them on"""
    fam, size = font
    row = tk.Frame(parent, bg=parent.cget("bg"))
    row.pack(anchor="w")
    for d, label in enumerate(DAYS_SHORT):
        on = d in chosen
        b = tk.Label(row, text=("\u2713 " if on else "") + tr(label), bg="#1D4ED8" if on else "#FFFFFF",
                     fg="#FFFFFF" if on else "#111827", font=(fam, size, "bold" if on else "normal"), padx=9, pady=6,
                     highlightthickness=1, highlightbackground="#1D4ED8" if on else "#D1D5DB", highlightcolor="#111827")
        b.pack(side="left", padx=(0, 5))
        on_click(b, lambda d=d: flip(d))


DAYS_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
DAYS_LONG = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")


def day_text(d):
    """a date as people say it: "Tuesday 5 January" (the year only when it is another one; Thai uses the Buddhist year)"""
    from datetime import date
    import ohkey_lang
    text = "%s %d %s" % (tr(DAYS_LONG[d.weekday()]), d.day, tr(MONTHS[d.month - 1]))
    return text if d.year == date.today().year else text + " %d" % (d.year + (543 if ohkey_lang.language() == "th" else 0))


def calendar(parent, font, chosen, flip, shown):
    """a month to pick dates from, any number of them. shown = {"m": first day of the month on screen}"""
    from datetime import date, timedelta
    import ohkey_lang
    fam, size = font
    bg = parent.cget("bg")
    today, first = date.today(), shown["m"]
    head = tk.Frame(parent, bg=bg)
    head.pack(anchor="w")
    grid = tk.Frame(parent, bg=bg)
    grid.pack(anchor="w")

    def go(step):
        m = first.month - 1 + step
        shown["m"] = date(first.year + m // 12, m % 12 + 1, 1)
        flip(None)
    for text, step in (("\u2039", -1), ("\u203a", 1)):
        ok = step > 0 or first > today.replace(day=1)
        b = tk.Label(head, text=text, bg=bg, fg="#1D4ED8" if ok else "#D1D5DB", font=(fam, size + 4, "bold"), padx=10)
        if ok:
            on_click(b, lambda s=step: go(s))
        b.grid(row=0, column=0 if step < 0 else 2)
    tk.Label(head, text="%s %d" % (tr(MONTHS[first.month - 1]), first.year + (543 if ohkey_lang.language() == "th" else 0)), bg=bg,
             fg="#111827", font=(fam, size, "bold"), width=18).grid(row=0, column=1)
    for c, label in enumerate(DAYS_SHORT):
        tk.Label(grid, text=tr(label), bg=bg, fg="#4B5563", font=(fam, size - 1)).grid(row=0, column=c)
    d = first
    while d.month == first.month:
        on, past = d in chosen, d < today
        b = tk.Label(grid, text=str(d.day), width=4, pady=3, bg="#1D4ED8" if on else "#FFFFFF", fg="#FFFFFF" if on else "#9CA3AF" if past else "#111827",
                     font=(fam, size, "bold" if on or d == today else "normal"), highlightthickness=1,
                     highlightbackground="#1D4ED8" if on or d == today else "#E5E7EB", highlightcolor="#111827")
        b.grid(row=1 + (d.day + first.weekday() - 1) // 7, column=d.weekday(), padx=1, pady=1)
        if not past:
            on_click(b, lambda d=d: flip(d))
        d += timedelta(1)


SHOW_IN_PANEL = "Show status when I click the Oh!Key icon"


def switch_row(parent, font, title, note, on, flip, wrap=400):
    """one big On / Off switch with its name; green and "On" when on"""
    fam, size = font
    CARD = parent.cget("bg")
    r = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=CARD, highlightcolor="#1D4ED8")
    r.pack(fill="x")
    c = tk.Canvas(r, width=52, height=28, bg=CARD, highlightthickness=0)
    color = "#16A34A" if on else "#9CA3AF"
    c.create_oval(1, 1, 27, 27, fill=color, outline=color)
    c.create_oval(24, 1, 50, 27, fill=color, outline=color)
    c.create_rectangle(14, 1, 37, 27, fill=color, outline=color)
    x = 27 if on else 4
    c.create_oval(x, 4, x + 20, 24, fill="#FFFFFF", outline="#FFFFFF")
    c.pack(side="right")
    tk.Label(r, text=tr("On") if on else tr("Off"), bg=CARD, fg="#15803D" if on else "#4B5563",
             font=(fam, size + 1, "bold")).pack(side="right", padx=(12, 8))
    t = tk.Frame(r, bg=CARD)
    t.pack(side="left", fill="x", expand=True)
    tk.Label(t, text=tr(title), bg=CARD, fg="#111827", font=(fam, size + 1, "bold"), wraplength=wrap, justify="left").pack(anchor="w")
    if note:
        tk.Label(t, text=tr(note), bg=CARD, fg="#4B5563", font=(fam, size - 1), wraplength=wrap, justify="left").pack(anchor="w")
    on_click(r, flip)


def scroll_box(page, bg):
    """a frame that scrolls when it is taller than the window (the wheel works too)"""
    wrap = tk.Frame(page, bg=bg)
    wrap.pack(fill="both", expand=True)
    cv = tk.Canvas(wrap, bg=bg, highlightthickness=0)
    sb = _ttk.Scrollbar(wrap, orient="vertical", command=cv.yview)
    box = tk.Frame(cv, bg=bg)
    win_id = cv.create_window(0, 0, window=box, anchor="nw")
    cv.configure(yscrollcommand=sb.set)
    cv.pack(side="left", fill="both", expand=True)

    def fit(_e=None):
        cv.configure(scrollregion=cv.bbox("all"))
        cv.itemconfigure(win_id, width=cv.winfo_width())
        if box.winfo_reqheight() > cv.winfo_height():
            sb.pack(side="right", fill="y", before=cv)
        else:
            sb.pack_forget()
    box.bind("<Configure>", fit)
    cv.bind("<Configure>", fit)
    # add="+": without it the wheel stopped working in the list of tools after such a page was opened
    cv.bind_all("<MouseWheel>", lambda e: cv.yview_scroll(int(-e.delta / 120), "units")
                if cv.winfo_exists() and cv.winfo_ismapped() and box.winfo_reqheight() > cv.winfo_height() else None, add="+")
    box.view = cv
    return box


NETWORK_LOG = []          # what the Network priority page read and changed, while this window is open


def network_view(app, f, root, font, back):
    """Tools > Network priority: how this computer is set (first), what is used now, the choice (also before the
    other card is plugged in), and what Windows answered"""
    import ohkey_network as nw
    fam, size = font
    BG, CARD, GREY = "#F3F4F6", "#FFFFFF", "#4B5563"
    page, state = tool_page(f, font, "network", "Network priority", back)
    box = scroll_box(page, BG)
    NAMES = {"lan": "Cable (LAN)", "wifi": "Wi-Fi"}
    SET = {"auto": "Let Windows choose", "lan": "Cable (LAN) first", "wifi": "Wi-Fi first", "own": "its own order"}

    def log(text):
        NETWORK_LOG.append(time.strftime("%H:%M:%S  ") + text)
        del NETWORK_LOG[:-50]

    def note(text):
        c = tk.Frame(box, bg=CARD, highlightthickness=1, highlightbackground="#E5E7EB", padx=16, pady=14)
        c.pack(fill="x")
        tk.Label(c, text=text, bg=CARD, fg="#111827", font=(fam, size), wraplength=540, justify="left").pack(anchor="w")

    st = {"info": None, "busy": False, "checked": None}

    def show(msg="", busy=False):
        st["busy"] = busy
        i = st["info"] = nw.info()
        at = box.view.yview()[0]
        for w in box.winfo_children():
            w.destroy()
        state.config(text=tr("This computer is set to: {name}", name=tr(SET[i["choice"]])), fg="#1D4ED8")
        if not NETWORK_LOG:
            log(tr("This computer is set to: {name}", name=tr(SET[i["choice"]])))
        readings(i)
        checked()
        if i["lan"] is None and i["wifi"] is None:
            note(tr("No cable or Wi-Fi connection was found on this computer."))
            return
        tk.Label(box, text=tr("When both are connected, use:"), bg=BG, fg="#111827",
                 font=(fam, size, "bold")).pack(anchor="w", pady=(0, 6))
        choice_rows(box, font, [
            ("auto", "Let Windows choose", "The normal setting. Good for most people."),
            ("lan", "Cable (LAN) first", "Usually steadier: games, video calls, big downloads."),
            ("wifi", "Wi-Fi first", "When the cable goes to another network, e.g. an office network without internet."),
        ], i["choice"], lambda k: None if busy or (k == i["choice"] and not i["weak"]) else pick(k))
        if i["weak"]:
            tk.Label(box, text=tr("Press {name} once more, so it also works with a new network card.", name="\u201c" + tr(SET[i["choice"]]) + "\u201d"),
                     bg=BG, fg="#1D4ED8", font=(fam, size), wraplength=560, justify="left").pack(anchor="w", pady=(4, 0))
        if msg:
            tk.Label(box, text=msg, bg=BG, fg="#B45309", font=(fam, size, "bold"), wraplength=560,
                     justify="left").pack(anchor="w", pady=(6, 0))
        if not busy and nw.changed():
            back_ = tk.Label(box, text=tr("Put it back to how it was before Oh!Key"), bg=BG, fg="#1D4ED8", font=(fam, size, "bold"))
            back_.pack(anchor="w", pady=(6, 0))
            on_click(back_, put_back)
        tk.Label(box, text=tr("This is a setting of Windows: it stays as you set it, also without Oh!Key."), bg=BG, fg=GREY,
                 font=(fam, size - 1), wraplength=560, justify="left").pack(anchor="w", pady=(6, 0))
        tk.Label(box, text=tr("Before you press Yes, check that the publisher is Microsoft Windows. An office computer may ask for the IT department's password."), bg=BG, fg=GREY,
                 font=(fam, size - 1), wraplength=560, justify="left").pack(anchor="w", pady=(6, 0))

        details()
        box.update_idletasks()
        box.view.yview_moveto(at)                    # stay where the reader was

    def checked():
        if st["checked"] is not None and st["checked"].winfo_exists():
            st["checked"].config(text=tr("Checked {time}", time=time.strftime("%H:%M:%S")))

    def readings(i):
        """one card with everything about now: each connection, its number, and which one is in use"""
        c = tk.Frame(box, bg=CARD, highlightthickness=1, highlightbackground="#E5E7EB", padx=14, pady=10)
        c.pack(fill="x", pady=(0, 14))
        c.columnconfigure(2, weight=1)
        rows = []
        every = [x[1] for x in i["cards"] + i["away"]]

        def label(kind, name):                       # two cables: Windows' own name tells them apart
            return tr(NAMES[kind]) + (" (%s)" % name if every.count(kind) > 1 else "")
        # smallest number first, the order Windows uses them in; only the first connected one is in use
        every_card = sorted([(number, 0, name, kind, on, auto) for name, kind, on, number, auto in i["cards"]] +
                            [(number, 1, name, kind, None, False) for name, kind, number in i["away"]], key=lambda x: x[:3])
        first = next((x for x in every_card if x[4]), None)
        for x in every_card:
            number, _away, name, kind, on, auto = x
            used = x is first
            who = "" if auto is None else tr("chosen by Windows") if auto else tr("set by you or a program")
            rows.append((label(kind, name), tr("number {n}", n=number) + (" (%s)" % who if who else ""),
                         tr("in use now") if used else tr("connected") if on else
                         tr("not plugged in") if on is None else tr("not connected"), used))
        rows += [(tr(NAMES[k]), tr("no number set"), tr("not in this computer now"), False) for k in ("lan", "wifi")
                 if i[k] is None and k not in [a[1] for a in i["away"]]]
        for n, (what, number, now, used) in enumerate(rows):
            for col, (text, bold, ink) in enumerate([(what, True, "#111827"), (number, False, "#111827"),
                                                     (("\u2713 " if used else "") + now, used, "#15803D" if used else GREY)]):
                tk.Label(c, text=text, bg=CARD, fg=ink, font=(fam, size, "bold" if bold else "normal")).grid(
                    row=n, column=col, sticky="w", padx=(0, 24), pady=1)
        foot = tk.Frame(c, bg=CARD)
        foot.grid(row=len(rows), column=0, columnspan=3, sticky="ew", pady=(8, 0))
        tk.Label(foot, text=tr("The lower number is used first."), bg=CARD, fg=GREY, font=(fam, size - 1)).pack(side="left")
        again = tk.Label(foot, text=tr("Check again"), bg=CARD, fg="#1D4ED8", cursor="hand2", font=(fam, size - 1, "bold"))
        again.pack(side="right")
        again.bind("<Button-1>", lambda _e: None if st["busy"] else check())
        st["checked"] = tk.Label(foot, bg=CARD, fg=GREY, font=(fam, size - 1))
        st["checked"].pack(side="right", padx=(0, 10))

    def details():
        """what happened on this page; nothing to show before the first check or change"""
        if len(NETWORK_LOG) < 2:
            return
        c = tk.Frame(box, bg=CARD, highlightthickness=1, highlightbackground="#E5E7EB", padx=14, pady=10)
        c.pack(fill="x", pady=(12, 0))
        tk.Label(c, text=tr("Log"), bg=CARD, fg="#111827", font=(fam, size - 1, "bold")).pack(anchor="w")
        for text in NETWORK_LOG[-5:]:
            tk.Label(c, text=text, bg=CARD, fg=GREY, font=(fam, size - 1), wraplength=530, justify="left").pack(anchor="w")

    def check():
        got = nw.info()
        log(tr("Checked: this computer is set to {name}", name=tr(SET[got["choice"]])))
        show()

    def pick(kind):
        show(tr("Changing... press Yes if the Windows box says Microsoft Windows."), busy=True)
        page.update_idletasks()
        log(tr("Asked Windows to change to: {name}", name=tr(SET[kind])))
        if not nw.set_first(kind):
            log(tr("Not changed: no permission"))
            show(tr("Not changed: Windows needs a Yes to change it."))
            return
        wait(kind, 8)

    def put_back():
        show(tr("Changing... press Yes if the Windows box says Microsoft Windows."), busy=True)
        page.update_idletasks()
        if not nw.put_back():
            show(tr("Not changed: Windows needs a Yes to change it."))
            return

        def look(left):
            if not page.winfo_exists():
                return
            done = not nw.changed()
            if done:
                log(tr("Put back to how it was before Oh!Key"))
            if done or not left:
                show("" if done else tr("Not changed. Please try again."))
            else:
                page.after(1000, lambda: look(left - 1))
        look(8)

    def wait(kind, left):
        """Windows needs a moment: show the new choice only when Windows really has it"""
        if not page.winfo_exists():
            return
        now = nw.info()
        if now["choice"] == kind and not now["weak"]:
            log(tr("Changed. Windows confirms: {name}", name=tr(SET[kind])))
            show()
        elif left:
            page.after(1000, lambda: wait(kind, left - 1))
        else:
            log(tr("Not changed: Windows still has the old order"))
            show(tr("Not changed. Please try again."))

    def watch():
        """keeps the page true by itself (cable plugged in or out, Wi-Fi on or off): the "Check again" button is
        only for people who want to be sure.
        Windows is asked on another thread, so the window never stops"""
        got = []
        threading.Thread(target=lambda: got.append(nw.info()), daemon=True).start()

        def look():
            if not page.winfo_exists():
                return
            if not got:
                page.after(200, look)
                return
            if not st["busy"]:
                if got[0] != st["info"]:
                    if got[0]["choice"] != st["info"]["choice"]:
                        log(tr("This computer is set to: {name}", name=tr(SET[got[0]["choice"]])))
                    show()
                checked()
            page.after(3000, watch)
        page.after(200, look)
    show()
    watch()
    return page


def time_rows(parent, font, aw, draw, view):
    """from - to, one row per part of the day, as many as wanted. A time can be picked or typed (8, 8:30, 8.30)"""
    fam, size = font
    bg = parent.cget("bg")
    have = aw.times()

    def save(new):
        aw.set_times(new)
        parent.after_idle(draw)                          # after the click that brought us here has ended

    def box(row, n, k):
        cb = ttk.Combobox(row, values=[aw.clock(m) for m in range(0, 1440, 30)], width=6, font=(fam, size))
        cb.set(aw.clock(have[n][k]))
        cb.pack(side="left")

        def take(_e=None):
            m, old = aw.minutes(cb.get()), have[n]
            new = (m, old[1]) if k == 0 else (old[0], m)
            if m is None or new[0] == new[1]:            # not a time, or no time at all: back to what it was
                cb.set(aw.clock(old[k]))
            elif new != old:
                save(have[:n] + [new] + have[n + 1:])
        for ev in ("<<ComboboxSelected>>", "<Return>", "<FocusOut>"):
            cb.bind(ev, take)

        def wheel(e):                                    # the wheel moves the page, never the time by accident
            view.yview_scroll(int(-e.delta / 120), "units")
            return "break"
        cb.bind("<MouseWheel>", wheel)
    for n, (a, b) in enumerate(have):
        row = tk.Frame(parent, bg=bg)
        row.pack(anchor="w", pady=(6, 0))
        box(row, n, 0)
        tk.Label(row, text=tr("to"), bg=bg, fg="#111827", font=(fam, size)).pack(side="left", padx=8)
        box(row, n, 1)
        if b < a:
            tk.Label(row, text=tr("the next day"), bg=bg, fg="#4B5563", font=(fam, size - 1)).pack(side="left", padx=(8, 0))
        if len(have) > 1:
            x = tk.Label(row, text=tr("Remove"), bg=bg, fg="#1D4ED8", font=(fam, size - 1), padx=4)
            x.pack(side="left", padx=(10, 0))
            on_click(x, lambda n=n: save(have[:n] + have[n + 1:]))
    if len(have) < 6:
        add = tk.Label(parent, text="+ " + tr("Add another time"), bg=bg, fg="#1D4ED8", font=(fam, size, "bold"), pady=4)
        add.pack(anchor="w", pady=(6, 0))
        a = (have[-1][1] + 60) % 1440                    # an hour after the last one, two hours long

        def one_more():
            save(have + [(a, (a + 120) % 1440)])
            parent.winfo_toplevel().after_idle(lambda: view.yview_moveto(1))
        on_click(add, one_more)


def awake_view(app, f, root, font, back):
    """Tools > Keep awake: one switch. Only when it is on: one question, "When?", with only the parts
    that answer needs, and the screen"""
    from datetime import date, timedelta
    import ohkey_awake as aw
    import ohkey_tools
    fam, size = font
    CARD = "#FFFFFF"
    page, state = tool_page(f, font, "awake", "Keep awake", back)
    outer = scroll_box(page, "#F3F4F6")
    card = tk.Frame(outer, bg=CARD, highlightthickness=1, highlightbackground="#E5E7EB")
    card.pack(fill="x")
    seen = {}
    shown = {"m": date.today().replace(day=1)}

    def flip():
        on = not aw.is_active()
        if on:
            ohkey_tools.set_on("awake", True)
        aw.switch(on)
        draw()

    def moment(t):
        """a day and time in as few words as are clear: 17:00, tomorrow 08:00, on Tuesday 5 January 08:00"""
        d, hm = t.date(), t.strftime("%H:%M")
        if t.hour == t.minute == 0 and d == date.today() + timedelta(1):
            return tr("midnight")
        if hm == "00:00" and d != date.today():          # a whole day: the date says enough
            return tr("on {day}", day=day_text(d))
        return hm if d == date.today() else tr("tomorrow {t}", t=hm) if d == date.today() + timedelta(1) else \
            tr("on {day} {t}", day=day_text(d), t=hm)

    def draw():
        at = outer.view.yview()[0]
        paint()
        outer.update_idletasks()
        outer.view.yview_moveto(at)

    def paint():
        on, end = aw.is_active(), aw.until()
        seen["now"] = (on, end, aw.ends(), aw.next_start())
        for w in card.winfo_children():
            w.destroy()
        inner = tk.Frame(card, bg=CARD)
        inner.pack(fill="x", padx=16, pady=14)
        if not on:
            state.config(text=tr("Off: the computer sleeps as normal"), fg="#4B5563")
        elif not aw.works_now():
            nxt = aw.next_start()
            state.config(text=tr("Waiting: starts {when}", when=moment(nxt)) if nxt else
                         tr("That time has passed: choose another one") if aw.dates() else tr("Choose a day below"), fg="#B45309")
        elif aw.ends():
            nxt = aw.next_start()
            state.config(text=tr("On until {when}", when=moment(aw.ends())) + "  \u00b7  " +
                         (tr("then again {when}", when=moment(nxt)) if nxt else tr("then it goes off by itself")), fg="#15803D")
        elif end:
            state.config(text=tr("On until {t}, then it goes off by itself", t=time.strftime("%H:%M", time.localtime(end))), fg="#15803D")
        else:
            state.config(text=tr("On: the computer will not sleep"), fg="#15803D")
        switch_row(inner, font, "Keep the computer awake",
                   "For long downloads, copying files or programs that must keep running.", on, flip)
        if not on:
            return
        tk.Frame(inner, bg="#E5E7EB", height=1).pack(fill="x", pady=12)
        scr = app.ini_get("AwakeScreen", "0") == "1"

        def screen():
            app.ini_set("AwakeScreen", "0" if scr else "1")
            draw()
        switch_row(inner, font, "Keep the screen on too", "Off: the screen may go dark, but the computer keeps working.", scr, screen)
        tk.Frame(inner, bg="#E5E7EB", height=1).pack(fill="x", pady=12)
        seen["ask"] = tk.Label(inner, text=tr("When?"), bg=CARD, fg="#111827", font=(fam, size, "bold"))
        seen["ask"].pack(anchor="w", pady=(0, 6))
        w = aw.when()

        def ask(new):
            aw.set_when(new)
            draw()
            if new != "always":                      # bring the days and times into view: nobody has to look for them
                outer.view.yview_moveto((seen["ask"].winfo_rooty() - outer.winfo_rooty() - 8) / max(1, outer.winfo_height()))
        choice_chips(inner, font, [("always", "Until I turn it off"), ("daily", "Daily at set times"), ("dates", "Only on a date"),
                                   ("weekly", "Every week")], w, ask)
        SUB = "#F8FAFC"                              # the parts of the answer, in a box of their own under it
        more = tk.Frame(inner, bg=SUB, highlightthickness=1, highlightbackground="#E5E7EB", padx=14, pady=12)
        if w != "always":
            more.pack(fill="x", pady=(10, 0))
            tk.Label(more, text=tr({"daily": "What time?", "dates": "Which day? One or more", "weekly": "Which days?"}[w]),
                     bg=SUB, fg="#111827", font=(fam, size, "bold")).pack(anchor="w", pady=(0, 6))
        if w == "dates":
            chosen, today = set(aw.dates()), date.today()

            def pick(d):
                if d:
                    aw.set_dates(chosen ^ {d})
                draw()
            quick = tk.Frame(more, bg=SUB)
            quick.pack(anchor="w", pady=(0, 6))
            for d, label in ((today, "Today"), (today + timedelta(1), "Tomorrow")):
                on_ = d in chosen
                b = tk.Label(quick, text=("\u2713 " if on_ else "") + tr(label), bg="#1D4ED8" if on_ else "#FFFFFF", fg="#FFFFFF" if on_ else "#111827",
                             font=(fam, size, "bold" if on_ else "normal"), padx=12, pady=6, highlightthickness=1,
                             highlightbackground="#1D4ED8" if on_ else "#D1D5DB", highlightcolor="#111827")
                b.pack(side="left", padx=(0, 6))
                on_click(b, lambda d=d: pick(d))
            calendar(more, font, chosen, pick, shown)
        elif w == "weekly":
            chosen = aw.days()

            def day(d):
                if chosen ^ {d}:                         # at least one day stays; to stop altogether there is the switch
                    aw.set_days(chosen ^ {d})
                    draw()
            day_chips(more, font, chosen, day)
        if w in ("dates", "weekly"):
            tk.Label(more, text=tr("What time?"), bg=SUB, fg="#111827", font=(fam, size, "bold")).pack(anchor="w", pady=(12, 6))

            def part(all_day):
                aw.set_all_day(all_day)
                draw()
                if not all_day:
                    outer.view.yview_moveto(1)           # the times are the last thing on the page
            choice_chips(more, font, [(True, "All day"), (False, "Only at set times")], aw.all_day(), part)
        if w != "always" and not aw.all_day():
            time_rows(more, font, aw, draw, outer.view)
        if w != "always":
            tk.Label(more, text=tr("Leave the computer on: one that is off or asleep is not woken up."),
                     bg=SUB, fg="#4B5563", font=(fam, size - 1), wraplength=500, justify="left").pack(anchor="w", pady=(8, 0))

    def watch():                                     # the time ran out while this page is open
        if page.winfo_exists():
            if (aw.is_active(), aw.until(), aw.ends(), aw.next_start()) != seen["now"]:
                draw()
            page.after(2000, watch)
    draw()
    watch()
    tk.Label(outer, text=tr("Quitting Oh!Key also ends it. The lid, the power button and Start > Sleep still work as normal."),
             bg="#F3F4F6", fg="#4B5563", font=(fam, size - 1), wraplength=560, justify="left").pack(anchor="w", pady=(10, 0))
    return page


def battery_view(app, f, root, font, back):
    """Tools > Device batteries, shown in place of the tools list (back link returns).
    One card per device: icon, name, state, a bar that fills, what to do next, big %, rechargeable or not."""
    import ohkey_battery as bt
    fam, size = font
    BG, CARD, INK, GREY, BLUE = "#F3F4F6", "#FFFFFF", "#111827", "#4B5563", "#1D4ED8"
    page = tk.Frame(f, bg=BG)
    page.pack(fill="both", expand=True)
    link = tk.Label(page, text="\u2039  " + tr("Tools"), bg=BG, fg=BLUE, cursor="hand2", font=(fam, size, "bold"))
    link.pack(anchor="w")
    link.bind("<Button-1>", lambda _e: back())
    head = tk.Frame(page, bg=BG)
    head.pack(fill="x", pady=(10, 12))
    ic = __import__("ohkey_icon").tool_icon(tk, head, "battery", 52, BG)
    ic.pack(side="left", padx=(0, 14))
    names = tk.Frame(head, bg=BG)
    names.pack(side="left", fill="x", expand=True)
    tk.Label(names, text=tr("Device batteries"), bg=BG, fg=INK, font=(fam, size + 8, "bold")).pack(anchor="w")
    summary = tk.Label(names, text="", bg=BG, fg=GREY, font=(fam, size))
    summary.pack(anchor="w")
    wrow = tk.Frame(head, bg=BG)
    wrow.pack(side="right")
    tk.Label(wrow, text=tr("Warn me at"), bg=BG, fg=INK, font=(fam, size)).pack(side="left", padx=(0, 6))
    lv = tk.StringVar(value="%d%%" % bt.low_at())
    pick = ttk.Combobox(wrow, values=["15%", "20%", "25%", "30%"], width=5, state="readonly", textvariable=lv)
    pick.pack(side="left")
    pick.bind("<<ComboboxSelected>>", lambda _e: (app.ini_set("BatteryLowAt", lv.get().rstrip("%")), draw(False)))
    tk.Label(wrow, text=tr("Urgent at"), bg=BG, fg=INK, font=(fam, size)).pack(side="left", padx=(12, 6))
    cvv = tk.StringVar(value="%d%%" % bt.critical_at())
    pick2 = ttk.Combobox(wrow, values=["5%", "10%", "15%"], width=5, state="readonly", textvariable=cvv)
    pick2.pack(side="left")
    pick2.bind("<<ComboboxSelected>>", lambda _e: (app.ini_set("BatteryCriticalAt", cvv.get().rstrip("%")), draw(False)))
    hv = tk.BooleanVar(value=bt.hide_away())
    ttk.Checkbutton(names, text=tr("Hide devices that are not connected"), variable=hv,
                    command=lambda: (app.ini_set("BatteryHideAway", "1" if hv.get() else "0"), draw(False))).pack(anchor="w", pady=(2, 0))
    import ohkey_tools
    panel_v = tk.BooleanVar(value=ohkey_tools.status_shown("battery"))
    ttk.Checkbutton(names, text=SHOW_IN_PANEL, variable=panel_v,
                    command=lambda: ohkey_tools.set_status("battery", panel_v.get())).pack(anchor="w", pady=(2, 0))
    foot = tk.Label(page, text="", bg=BG)            # placeholder, packed at the bottom below
    box = scroll_box(page, BG)
    foot.destroy()
    tk.Label(page, text=tr("Oh!Key checks every minute, also while this window is closed. Warnings come at {a}%, {b}% and 5%, "
                           "and wait until you leave a full-screen game.", a=bt.low_at(), b=bt.critical_at()),
             bg=BG, fg="#6B7280", font=(fam, size - 1), wraplength=600, justify="left").pack(anchor="w", pady=(8, 0))
    anim = {"job": None}

    def draw(animate=True):
        if not page.winfo_exists():
            return
        for w in box.winfo_children():
            w.destroy()
        bt.reload()
        rows = bt.summary()
        limit = bt.low_at()
        fresh = [r for r in rows if r[2]]
        need = [r for r in fresh if any(p["pct"] <= bt.low_for(r[0]) for p in r[1].values())]
        summary.config(text=(tr("{n} need attention", n=len(need)) + "  \u00b7  " if need else "") +
                       tr("{n} connected", n=len(fresh)) if rows else tr("Nothing found yet"))
        if not rows:
            empty = tk.Frame(box, bg=CARD, highlightthickness=1, highlightbackground="#E5E7EB", padx=18, pady=18)
            empty.pack(fill="x")
            tk.Label(empty, text=tr("No battery levels yet"), bg=CARD, fg=INK, font=(fam, size + 2, "bold")).pack(anchor="w")
            tk.Label(empty, text=tr("Turn on a Bluetooth mouse, keyboard or headphones, or a Logitech one on its USB receiver. "
                                    "It shows up here within a minute."),
                     bg=CARD, fg=GREY, font=(fam, size), wraplength=560, justify="left").pack(anchor="w", pady=(4, 0))
        bars = []
        now = time.time()

        def ago_text(sec):
            h = int(sec // 3600)
            return tr("{h} h ago", h=h) if h >= 1 else tr("{m} min ago", m=max(1, int(sec // 60)))
        groups = [("input", tr("Mouse and keyboard")), ("audio", tr("Headphones")), ("other", tr("Other"))]
        for gkey, gname in groups:
            grows = [r for r in rows if bt.group_of(r[0]) == gkey]
            if not grows:
                continue
            tk.Label(box, text=gname, bg=BG, fg=GREY, font=(fam, size - 1, "bold")).pack(anchor="w", pady=(4, 4))
            for name, parts, on, ago in grows:
                d = bt.LEVELS.get(name, {})
                ch = bt.charges(name, d)
                limit = bt.low_for(name)
                lowest = min(p["pct"] for p in parts.values())
                low = on and lowest <= limit
                card = tk.Frame(box, bg=CARD, highlightthickness=1, highlightbackground="#FCA5A5" if low else "#E5E7EB",
                                padx=14, pady=12)
                card.pack(fill="x", pady=(0, 8))
                _device_icon(card, bt.kind_of(name), on, CARD).pack(side="left", padx=(0, 14), anchor="n")
                col = tk.Frame(card, bg=CARD)
                col.pack(side="left", fill="x", expand=True)
                top = tk.Frame(col, bg=CARD)
                top.pack(fill="x")
                tk.Label(top, text=name, bg=CARD, fg=INK if on else GREY, font=(fam, size + 1, "bold")).pack(side="left")
                chip, cbg, cfg = ((tr("Not connected"), "#F3F4F6", "#4B5563") if not on else
                                  ((tr("Charge now") if ch else tr("Charge or change batteries")), "#FEE2E2", "#991B1B")
                                  if low else (tr("Connected"), "#DCFCE7", "#166534"))
                tk.Label(top, text=chip, bg=cbg, fg=cfg, font=(fam, size - 2, "bold"), padx=8).pack(side="left", padx=(8, 0))
                via = {"bluetooth": tr("Bluetooth"), "usb": tr("USB receiver")}.get(d.get("via"))
                if via:
                    tk.Label(top, text=via, bg="#EEF2FF", fg="#3730A3", font=(fam, size - 2), padx=8).pack(side="left", padx=(6, 0))
                order = [k for k in ("main", "left", "right", "case") if k in parts]
                for part in order:
                    pv = parts[part]
                    plow = on and pv["pct"] <= limit
                    color = ("#9CA3AF" if not on else "#DC2626" if plow else
                             "#D97706" if pv["pct"] <= limit + 15 else "#16A34A")
                    row = tk.Frame(col, bg=CARD)
                    row.pack(fill="x", pady=(6, 0))
                    if part != "main":
                        tk.Label(row, text=tr({"left": "Left", "right": "Right", "case": "Case"}[part]), width=6,
                                 anchor="w", bg=CARD, fg=GREY, font=(fam, size - 1)).pack(side="left")
                    num = tk.Label(row, text="%d%%" % pv["pct"], bg=CARD, width=5, anchor="e",
                                   fg="#B91C1C" if plow else INK if on else GREY,
                                   font=(fam, size + (12 if part == "main" else 3), "bold"))
                    num.pack(side="right", padx=(10, 0))
                    bar = tk.Canvas(row, height=10 if part == "main" else 8, bg="#EEF0F3", highlightthickness=0)
                    bar.pack(side="left", fill="x", expand=True, pady=4)
                    bars.append((bar, pv["pct"], color))
                    if part == "case" and on and now - pv.get("seen", now) > 15 * 60:
                        tk.Label(col, text=tr("Case: last reported {t}", t=ago_text(now - pv["seen"])),
                                 bg=CARD, fg=GREY, font=(fam, size - 2)).pack(anchor="w")
                if on and bt.note_for(name) == "busy":
                    tk.Label(col, text=tr("Left/right not available: another app is using these earbuds. Close it, "
                                          "and Oh!Key tries again within 10 minutes."),
                             bg=CARD, fg="#B45309", font=(fam, size - 1), wraplength=440, justify="left").pack(anchor="w", pady=(4, 0))
                wr = tk.Frame(col, bg=CARD)
                wr.pack(anchor="w", pady=(6, 0))
                tk.Label(wr, text=tr("Warn me at"), bg=CARD, fg=GREY, font=(fam, size - 1)).pack(side="left", padx=(0, 6))
                general = tr("General ({n}%)", n=bt.low_at())
                own = bt.own_levels().get(name)
                wv = tk.StringVar(value="%d%%" % own if own else general)
                wpick = ttk.Combobox(wr, values=[general] + ["%d%%" % n for n in (15, 20, 25, 30, 40, 50)], width=14,
                                     state="readonly", textvariable=wv)
                wpick.pack(side="left")
                wpick.bind("<<ComboboxSelected>>", lambda _e, n=name, v=wv, g=general: (
                    bt.set_low_for(n, None if v.get() == g else int(v.get().rstrip("%"))), draw(False)))
                main = parts.get("main") or parts.get(order[0])
                if not on:
                    note = tr("Not connected - last seen {t}", t=ago_text(ago))
                else:
                    bits = []
                    if main.get("full_at"):
                        days = int((now - main["full_at"]) // 86400)
                        bits.append(tr("Full {n} days ago", n=days) if days else tr("Full today"))
                    if main.get("last_lasted_days"):
                        bits.append(tr("last time it lasted {n} days", n=main["last_lasted_days"]))
                    left = bt.days_left(main, now)
                    if low:
                        bits.insert(0, tr("Plug it in to charge.") if ch else tr("Charge it or change the batteries."))
                    elif left is not None and left <= 14:
                        bits.insert(0, tr("About {n} days left", n=left))
                    note = "  \u00b7  ".join(bits)
                if note:
                    tk.Label(col, text=note, bg=CARD, fg=GREY, font=(fam, size - 1), anchor="w", justify="left",
                             wraplength=480).pack(fill="x", pady=(6, 0))
        page.update_idletasks()
        step = {"i": 0 if animate else 10}

        def grow():                                  # the bars fill once when the page opens
            step["i"] += 1
            k = min(1.0, step["i"] / 10)
            for c, pct, color in bars:
                if c.winfo_exists():
                    c.delete("all")
                    w = c.winfo_width()
                    c.create_rectangle(0, 0, int(w * pct / 100 * (1 - (1 - k) ** 3)), 10, fill=color, outline="")
            if k < 1:
                root.after(25, grow)
        grow()
        if anim["job"]:
            root.after_cancel(anim["job"])
        anim["job"] = root.after(30000, lambda: draw(False))
    draw()
    return page


def tools_page(app, f, root, font):
    """Settings > Tools, like an app store: cards in two lists, In use (Open / pin / ...) and
    Not in use (Turn on). Every tool is off until the person turns it on."""
    import ohkey_tools
    BG, CARD, LINE, INK, GREY, BLUE = "#F3F4F6", "#FFFFFF", "#D1D5DB", "#111827", "#4B5563", "#1D4ED8"
    fam, size = font
    f.configure(style="Tools.TFrame")
    _ttk.Style(root).configure("Tools.TFrame", background=BG)
    for w in f.winfo_children():                     # page() put the title on a plain background: match it
        try:
            w.configure(bg=BG)
        except tk.TclError:
            pass
    tk.Label(f, text=tr("Turn on only the tools you want. Add the ones you use often to Quick access (\u2605): they show "
                        "when you click the Oh!Key icon, in the order set here. Web tools open in your browser; Oh!Key sends nothing to them."),
             bg=BG, fg=GREY, wraplength=600, justify="left", font=(fam, size)).pack(anchor="w", pady=(0, 10))

    top = tk.Frame(f, bg=BG)
    top.pack(fill="x", pady=(0, 10))
    find = tk.StringVar()
    box = tk.Frame(top, bg=CARD, highlightthickness=1, highlightbackground=LINE)
    box.pack(side="left", fill="x", expand=True)
    tk.Label(box, text="\u2315", bg=CARD, fg=GREY, font=(fam, size + 2)).pack(side="left", padx=(8, 2))
    entry = tk.Entry(box, textvariable=find, relief="flat", bg=CARD, fg=INK, font=(fam, size + 1))
    entry.pack(side="left", fill="x", expand=True, ipady=6, padx=(0, 8))
    hint_lbl = tk.Label(box, text=tr("Search tools"), bg=CARD, fg="#6B7280", font=(fam, size + 1))

    def placeholder(*_):
        if find.get():
            hint_lbl.place_forget()
        else:
            hint_lbl.place(in_=entry, x=2, rely=0.5, anchor="w")
    hint_lbl.bind("<Button-1>", lambda _e: entry.focus_set())
    root.after_idle(placeholder)

    # scrolling list of cards
    wrap = tk.Frame(f, bg=BG)
    wrap.pack(fill="both", expand=True)
    cv = tk.Canvas(wrap, bg=BG, highlightthickness=0)
    sb = _ttk.Scrollbar(wrap, orient="vertical", command=cv.yview)
    inner = tk.Frame(cv, bg=BG)
    win = cv.create_window(0, 0, window=inner, anchor="nw")
    cv.configure(yscrollcommand=sb.set)
    cv.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    inner.bind("<Configure>", lambda _e: cv.configure(scrollregion=cv.bbox("all")))
    cv.bind("<Configure>", lambda e: (cv.itemconfigure(win, width=e.width), draw()))

    def wheel(e):
        if cv.winfo_ismapped():
            # a fast turn comes as one event with a bigger number: scroll that much
            n = max(1, abs(int(e.delta)) // 120)
            cv.yview_scroll(-n if (e.delta > 0 or getattr(e, "num", 0) == 4) else n, "units")
    for ev in ("<MouseWheel>", "<Button-4>", "<Button-5>"):
        root.bind_all(ev, wheel, add="+")

    def flat_button(parent, text, cmd, primary=False, enabled=True, width=None):
        fg = "#FFFFFF" if primary else INK
        bg = INK if primary else CARD
        if not enabled:
            fg, bg = "#6B7280", "#E5E7EB"
        b = tk.Label(parent, text=text, bg=bg, fg=fg, font=(fam, size, "bold" if primary else "normal"),
                     padx=10, pady=6, cursor="hand2" if enabled else "arrow",
                     highlightthickness=0 if primary else 1, highlightbackground=LINE, width=width)
        if enabled:
            b.bind("<Button-1>", lambda _e: cmd())
            hover = "#374151" if primary else "#F3F4F6"
            b.bind("<Enter>", lambda _e: b.configure(bg=hover))
            b.bind("<Leave>", lambda _e: b.configure(bg=bg))
        return b

    def open_battery(builder=None):
        """the tool's own page takes the place of the tools list (no extra window)"""
        if getattr(root, "_battery_open", None) is not None and root._battery_open.winfo_exists():
            return
        kids = [(w, w.pack_info()) for w in f.winfo_children() if w.winfo_manager() == "pack"]
        for w, _ in kids:
            w.pack_forget()

        def back():
            view.destroy()
            for w, info in kids:
                info.pop("in", None)
                w.pack(**info)
            draw()
        view = (builder or battery_view)(app, f, root, font, back)
        root._battery_open = view
    root._open_battery = open_battery
    root._open_mouse = lambda: open_battery(mouse_view)
    root._open_awake = lambda: open_battery(awake_view)
    root._open_network = lambda: open_battery(network_view)

    def open_tool(tool_id):
        if tool_id == "battery":                     # opens in place of the list; the back link returns
            open_battery()
            return
        if tool_id == "mouse":
            open_battery(mouse_view)
            return
        if tool_id == "awake":
            open_battery(awake_view)
            return
        if tool_id == "network":
            open_battery(network_view)
            return
        if not ohkey_tools.open_tool(tool_id):
            messagebox.showinfo(app.APP, tr("Could not open the web browser.\nAddress: {url}",
                                            url=ohkey_tools.tool_url(tool_id)), parent=root)

    def change(fn, *a):
        fn(*a)
        draw()

    def turn_off(tool_id):
        change(ohkey_tools.set_on, tool_id, False)
        if tool_id == "network":
            app.offer_put_back(root)

    def more_menu(btn, tool_id):
        m = tk.Menu(root, tearoff=0)
        label = tr("Remove from Quick access") if ohkey_tools.is_pinned(tool_id) else tr("Add to Quick access")
        m.add_command(label=label,
                      command=lambda: change(ohkey_tools.set_pinned, tool_id, not ohkey_tools.is_pinned(tool_id)))
        if ohkey_tools.is_pinned(tool_id):
            ids = [t[0] for t in ohkey_tools.pinned()]
            m.add_command(label=tr("Move earlier in Quick access"), state="normal" if ids[:1] != [tool_id] else "disabled",
                          command=lambda: change(ohkey_tools.move_pinned, tool_id, -1))
            m.add_command(label=tr("Move later in Quick access"), state="normal" if ids[-1:] != [tool_id] else "disabled",
                          command=lambda: change(ohkey_tools.move_pinned, tool_id, 1))
        m.add_separator()
        m.add_command(label=tr("Turn off"), command=lambda: turn_off(tool_id))
        m.tk_popup(btn.winfo_rootx(), btn.winfo_rooty() + btn.winfo_height())

    def macropad_extra(c):
        """Macropad card: one plain line that says what is going on (kept up to date), and a way out of
        the old stand-alone autoconfig if it is still installed"""
        import ohkey_macropad as mp
        x = tk.Frame(c, bg=CARD)
        x.pack(fill="x", pady=(8, 0))
        line = tk.Label(x, bg=CARD, font=(fam, size), wraplength=270, justify="left", anchor="w")
        line.pack(anchor="w", fill="x")

        def refresh():
            if not line.winfo_exists():
                return
            what, at = mp.state()
            if what == "set":
                text, color = tr("\u25cf Plugged in - keys set at {time}", time=at), "#15803D"
            elif what == "unplugged":
                text, color = tr("\u25cb Not plugged in - keys are set by themselves when you plug it in"), GREY
            elif what == "nolayout" or not os.path.exists(mp.DEFAULT_CFG):
                text, color = tr("\u25cf No keys chosen yet - press Set up keys"), "#B45309"
            elif what == "busy":
                text, color = tr("\u25cf An older macropad program is still running - remove it below"), "#B45309"
            elif what.startswith("error:"):
                text, color = tr("\u25cf Could not set the keys - unplug the macropad and plug it in again"), "#B91C1C"
            else:
                text, color = tr("\u25cb Starting..."), GREY
            line.configure(text=text, fg=color)
            root.after(2000, refresh)
        refresh()
        if mp.old_autoconfig():
            o = tk.Frame(x, bg="#FEF3C7", padx=8, pady=6)
            o.pack(fill="x", pady=(8, 0))
            tk.Label(o, text=tr("An older macropad program starts with Windows. Oh!Key does its job now."),
                     bg="#FEF3C7", fg=INK, font=(fam, size - 1), wraplength=250, justify="left").pack(anchor="w")

            def remove():
                ok = mp.take_over_old()
                messagebox.showinfo(app.APP, tr("Done. Oh!Key sets your macropad keys from now on.") if ok else
                                    tr("Could not remove it. Restart the computer and try again."), parent=root)
                draw()
            flat_button(o, tr("Remove the old program"), remove).pack(anchor="w", pady=(6, 0))

    def card(parent, t, on):
        tool_id, group, name, kind, desc = t
        ok = ohkey_tools.works(t)
        c = tk.Frame(parent, bg=CARD, highlightthickness=1, highlightbackground=LINE, padx=14, pady=12)
        head = tk.Frame(c, bg=CARD)
        head.pack(fill="x")
        glyph, color = TOOL_LOOK.get(group, ("\u2022", "#374151"))
        if __import__("ohkey_icon").tool_icon(tk, head, tool_id, 36, CARD) is not None:
            head.winfo_children()[-1].pack(side="left", padx=(0, 10))
        else:
            tk.Label(head, text=glyph, bg=color, fg="#FFFFFF", width=4, height=2,
                     font=(fam, size - 1, "bold")).pack(side="left", padx=(0, 10))
        names = tk.Frame(head, bg=CARD)
        names.pack(side="left", fill="x", expand=True)
        tk.Label(names, text=tr(name), bg=CARD, fg=INK, font=(fam, size + 2, "bold"),
                 anchor="w", justify="left", wraplength=210).pack(anchor="w")
        tk.Label(names, text=tr(group), bg=CARD, fg=GREY, font=(fam, size - 1), anchor="w").pack(anchor="w")
        badge = tr("Coming soon") if not ok else tr("In Oh!Key") if kind == "local" else tr("Opens in your browser")
        badges = tk.Frame(c, bg=CARD)
        badges.pack(anchor="w", pady=(10, 6))
        tk.Label(badges, text=badge.upper(), bg=CARD, fg="#6B7280" if not ok else BLUE, font=(fam, size - 2),
                 highlightthickness=1, highlightbackground="#9CA3AF" if not ok else "#93C5FD",
                 padx=6, pady=1).pack(side="left")
        if tool_id in ohkey_tools.ADMIN:
            admin_line(badges, (fam, size - 2), tr("Needs administrator"), pad=(6, 1)).pack(side="left", padx=(6, 0))
        tk.Label(c, text=tr(desc), bg=CARD, fg="#374151", font=(fam, size), anchor="w", justify="left",
                 wraplength=270).pack(anchor="w", fill="x")
        if on and ok and tool_id == "macropad":
            macropad_extra(c)
        if on and ok and tool_id in ohkey_tools.STATUS:          # its live card in the panel; the star is a separate thing
            sw = tk.Frame(c, bg=CARD)
            sw.pack(fill="x", pady=(10, 0))
            vis = ohkey_tools.status_shown(tool_id)
            switch_row(sw, (fam, size - 1), SHOW_IN_PANEL, "", vis,
                       lambda: change(ohkey_tools.set_status, tool_id, not vis), wrap=170)
        row = tk.Frame(c, bg=CARD)
        row.pack(side="bottom", fill="x", pady=(12, 0))           # buttons line up at the bottom of every card
        if on:
            flat_button(row, (tr("Set up keys") if tool_id == "macropad" else tr("Open") if tool_id == "battery" else tr("Open")).upper(),
                        lambda: open_tool(tool_id), primary=True, enabled=ok).pack(
                side="left", fill="x", expand=True)
            pinned = ohkey_tools.is_pinned(tool_id)
            pin = flat_button(row, "\u2605" if pinned else "\u2606",
                              lambda: change(ohkey_tools.set_pinned, tool_id, not ohkey_tools.is_pinned(tool_id)))
            pin.pack(side="left", padx=(6, 0))
            more = flat_button(row, "\u22ef", lambda: None)
            more.bind("<Button-1>", lambda _e: more_menu(more, tool_id))
            more.pack(side="left", padx=(6, 0))
        else:
            flat_button(row, (tr("Turn on") if ok else tr("Coming soon")).upper(),
                        lambda: change(ohkey_tools.set_on, tool_id, True), primary=True, enabled=ok).pack(
                side="left", fill="x", expand=True)
        return c

    def draw(*_):
        placeholder()
        for w in inner.winfo_children():
            w.destroy()
        q = find.get().strip().lower()
        hits = [t for t in ohkey_tools.TOOLS if not q or q in " ".join(
            (tr(t[1]), tr(t[2]), tr(t[4]), t[1], t[2], t[4])).lower()]
        # tools that work come first, so the useful ones are at the top
        used = [t for t in hits if ohkey_tools.is_on(t[0]) and ohkey_tools.works(t)]
        order = [t[0] for t in ohkey_tools.pinned()]
        used.sort(key=lambda t: order.index(t[0]) if t[0] in order else len(order))
        rest = [t for t in hits if t not in used and ohkey_tools.works(t)]     # only what can be turned on now (owner, 23 Dec)
        if order and not q:                          # Quick access: the order shown when the Oh!Key icon is clicked
            tk.Label(inner, text=tr("Quick access").upper() + "  " + tr("(order when you click the Oh!Key icon)"),
                     bg=BG, fg=GREY, font=(fam, size - 1, "bold")).pack(anchor="w", pady=(4, 6))
            qa = tk.Frame(inner, bg=CARD, highlightthickness=1, highlightbackground=LINE)
            qa.pack(fill="x", pady=(0, 16))
            for i, tid in enumerate(order):
                t = next(x for x in ohkey_tools.TOOLS if x[0] == tid)
                r = tk.Frame(qa, bg=CARD)
                r.pack(fill="x", padx=10, pady=(8 if i == 0 else 2, 8 if i == len(order) - 1 else 2))
                tk.Label(r, text=f"{i + 1}.", bg=CARD, fg=GREY, width=3, anchor="w", font=(fam, size)).pack(side="left")
                ic = __import__("ohkey_icon").tool_icon(tk, r, tid, 24, CARD)
                if ic is not None:
                    ic.pack(side="left", padx=(0, 8))
                tk.Label(r, text=tr(t[2]), bg=CARD, fg=INK, font=(fam, size)).pack(side="left")
                flat_button(r, "\u25bc", lambda x=tid: change(ohkey_tools.move_pinned, x, 1),
                            enabled=i < len(order) - 1).pack(side="right", padx=(4, 0))
                flat_button(r, "\u25b2", lambda x=tid: change(ohkey_tools.move_pinned, x, -1),
                            enabled=i > 0).pack(side="right")
        rest.sort(key=lambda t: not ohkey_tools.works(t))
        cols = 2 if cv.winfo_width() < 900 else 3
        for title, tools, on in (("In use", used, True), ("Not in use", rest, False)):
            tk.Label(inner, text=f"{tr(title).upper()}  ({len(tools)})", bg=BG, fg=GREY,
                     font=(fam, size - 1, "bold")).pack(anchor="w", pady=(4, 6))
            if not tools:
                tk.Label(inner, text=tr("No tool found.") if q else
                         tr("Nothing yet. Turn on a tool below.") if on else "-",
                         bg=BG, fg=GREY, font=(fam, size)).pack(anchor="w", pady=(0, 14))
                continue
            grid = tk.Frame(inner, bg=BG)
            grid.pack(fill="x", pady=(0, 16))
            for k in range(cols):
                grid.columnconfigure(k, weight=1, uniform="card")
            for k, t in enumerate(tools):
                card(grid, t, on).grid(row=k // cols, column=k % cols, sticky="nsew", padx=(0, 10), pady=(0, 10))
        cv.yview_moveto(0)
    find.trace_add("write", draw)
    draw()



def card_page(root, f):
    """a Settings page in the look of the tools: light grey behind white cards. -> the frame to put the cards in"""
    BG = "#F3F4F6"
    f.configure(style="Tools.TFrame")
    _ttk.Style(root).configure("Tools.TFrame", background=BG)
    for w in f.winfo_children():                     # the title was made for the plain background
        w.configure(bg=BG)
    return scroll_box(f, BG)


def section(box, font, title):
    """a small heading and a white card under it"""
    fam, size = font
    tk.Label(box, text=tr(title), bg="#F3F4F6", fg="#374151", font=(fam, size, "bold")).pack(anchor="w", pady=(0, 6))
    c = tk.Frame(box, bg="#FFFFFF", highlightthickness=1, highlightbackground="#E5E7EB", padx=14, pady=4)
    c.pack(fill="x", pady=(0, 16))
    return c


def general_view(app, f, root, font, languages):
    """Settings > General: what Oh!Key does now (one of three), then switches, then the program itself"""
    fam, size = font
    box = card_page(root, f)
    pause_key = app.hotkey_text(app.parse_hotkey(app.ini_get("PauseKey", app.HOTKEY_DEFAULTS["PauseKey"])))
    fix_key = app.hotkey_text(app.parse_hotkey(app.ini_get("FixKey", app.HOTKEY_DEFAULTS["FixKey"])))

    def set_mode(m):
        if m != "Off":
            app.ini_set("LastMode", m)
        app.ini_set("Mode", m)
        draw()

    def switches(card, rows):
        for n, (title, note, on, flip) in enumerate(rows):
            if n:
                tk.Frame(card, bg="#E5E7EB", height=1).pack(fill="x")
            r = tk.Frame(card, bg="#FFFFFF", pady=8)
            r.pack(fill="x")
            switch_row(r, font, title, note, on, flip, wrap=430)

    def ini_row(key, title, note, default="1"):
        on = app.ini_get(key, default) != "0"
        return title, note, on, lambda: (app.ini_set(key, "0" if on else "1"), draw())

    def auto_start():
        on = app.autostart_on()

        def flip():
            app.autostart_disable() if on else app.make_startup_link()
            app.ini_set("AutoStartSet", "1")
            draw()
        return app.AUTOSTART_LABEL, "", on, flip

    def draw():
        at = box.view.yview()[0]
        for w in box.winfo_children():
            w.destroy()
        mode = app.ini_get("Mode", "Auto").capitalize()
        r = tk.Frame(box, bg="#F3F4F6")              # first: whoever cannot read the page looks here
        r.pack(fill="x", pady=(0, 14))
        codes = list(languages)
        now = app.ini_get("Language", "en")

        def set_lang(code):
            if code != now:
                app.ini_set("Language", code)
                app.ini_set("SettingsGoTo", "")      # stay on General, whatever page this window was opened with:
                RESTART["at"] = root.geometry()      # a wrong language must be easy to change back (owner, 24 Dec)
                RESTART["again"] = True              # reopen this window in the new language, in the same place
                root.destroy()
        choice_chips(r, font, [(k, languages[k]) for k in codes], now if now in codes else codes[0], set_lang, tr=str)     # each language in its own words
        tk.Label(box, text=tr("When I type in the wrong language"), bg="#F3F4F6", fg="#374151", font=(fam, size, "bold")).pack(anchor="w", pady=(0, 6))
        modes = tk.Frame(box, bg="#F3F4F6")
        modes.pack(fill="x", pady=(0, 10))
        choice_rows(modes, font, [("Auto", "Fix it automatically", ""),
                                  ("Manual", tr("Fix it only when I press {key}", key=fix_key), ""),
                                  ("Off", "Do nothing", tr("Your tools still work. Press {key} any time to switch fixing on or off.", key=pause_key))],
                    mode if mode in ("Manual", "Off") else "Auto", set_mode)
        switches(section(box, font, "Fixing"), [
            ini_row("LiveFix", "Fix while typing", "Off: the word is fixed when you press Space"),
            ini_row("LearnFromUndo", "Learn when I undo a fix", "That word is never changed again"),
            ini_row("ReadRemoteKeys", "Work through remote desktop", "AnyDesk, TeamViewer, RustDesk... Turn off if a macro program gets fixed by mistake.")])
        switches(section(box, font, "This computer"), ([
            ini_row("BlockCapsLock", "Turn off the Caps Lock key", "Need it? Press Alt+CapsLock", default="0")] if app.IS_WIN else []) + [auto_start()])
        box.update_idletasks()
        box.view.yview_moveto(at)
    draw()


def run(app):
    """app = the main Oh!Key module (its settings helpers and platform functions)"""
    from ohkey_lang import set_language
    set_language(app.ini_get("Language", "en"), app.BASE)
    RESTART["again"] = False
    root = tk.Tk()
    app.window_icon(root)                            # Oh!Key icon on this window and its dialogs
    root.title(f"{app.APP} - " + tr("Settings"))
    root.geometry(RESTART.pop("at", None) or "860x660")
    root.minsize(640, 480)
    try:
        root.tk.call("tk", "scaling", root.winfo_fpixels("1i") / 72.0)
    except tk.TclError:
        pass
    style = ttk.Style(root)
    if "vista" in style.theme_names():
        style.theme_use("vista")
    font = ("Segoe UI", 10) if app.IS_WIN else ("Helvetica", 13)
    root.option_add("*Font", font)
    style.configure("Hint.TLabel", foreground="#555555")
    style.configure("Title.TLabel", font=(font[0], font[1] + 3, "bold"))

    # left: a menu of pages (one per line, like Windows Settings); right: the page that is open
    bottom = ttk.Frame(root)
    bottom.pack(side="bottom", fill="x", padx=PAD, pady=PAD)
    ttk.Label(bottom, text="Changes apply right away", style="Hint.TLabel").pack(side="left")
    ttk.Button(bottom, text="Close", command=root.destroy).pack(side="right")
    SIDE_BG, SEL_BG, SEL_FG = "#F3F4F6", "#E0E7FF", "#3730A3"
    side = tk.Frame(root, bg=SIDE_BG, width=190)
    side.pack(side="left", fill="y")
    side.pack_propagate(False)
    tk.Label(side, text="Oh!Key", bg=SIDE_BG, fg="#111827", font=(font[0], font[1] + 5, "bold"),
             anchor="w", padx=16, pady=14).pack(fill="x")
    body = ttk.Frame(root)
    body.pack(side="left", fill="both", expand=True)
    pages = []                                       # (button, frame)
    by_name = {}                                     # "tools" -> page number (to open a page from the tray menu)

    def show_page(i):
        for j, (btn, fr) in enumerate(pages):
            on = i == j
            btn.config(bg=SEL_BG if on else SIDE_BG, fg=SEL_FG if on else "#1F2937",
                       font=(font[0], font[1] + 1, "bold" if on else "normal"))
            if on:
                fr.pack(fill="both", expand=True)
            else:
                fr.pack_forget()

    def page(title):
        f = ttk.Frame(body, padding=PAD * 2)
        i = len(pages)
        btn = tk.Label(side, text=tr(title), bg=SIDE_BG, fg="#1F2937", anchor="w", padx=16, pady=9,
                       cursor="hand2", font=(font[0], font[1] + 1))
        btn.pack(fill="x", padx=6, pady=1)
        btn.bind("<Button-1>", lambda _e: show_page(i))
        pages.append((btn, f))
        by_name[title.lower()] = i
        tk.Label(f, text=tr(title), font=(font[0], font[1] + 6, "bold"), fg="#111827",
                 bg=style.lookup("TFrame", "background") or root.cget("bg")).pack(anchor="w", pady=(0, 14))
        return f

    def hint(parent, text):
        _ttk.Label(parent, text=tr(text) if text.strip() else text, style="Hint.TLabel", wraplength=600, justify="left").pack(anchor="w", pady=(0, 8))

    def check(parent, key, label, note, default="1"):
        v = tk.BooleanVar(value=app.ini_get(key, default) != "0")
        ttk.Checkbutton(parent, text=label, variable=v,
                        command=lambda: app.ini_set(key, "1" if v.get() else "0")).pack(anchor="w")
        if note:
            _ttk.Label(parent, text=tr(note), style="Hint.TLabel", wraplength=560, justify="left").pack(anchor="w", padx=(24, 0), pady=(0, 6))

    # ---------------- General ----------------
    general_view(app, page("General"), root, font, LANGUAGES)

    # ---------------- Layouts (which two keyboard languages Oh!Key fixes between) ----------------
    lay = page("Typing languages")
    hint(lay, "Choose the two languages you type in. Oh!Key fixes words typed in the wrong one.")
    import ohkey_pairs
    pairs = [("th-en", "Thai (Kedmanee)", True)] + [(c + "-en", p[0], app.IS_WIN) for c, p in ohkey_pairs.PAIRS.items()] + \
        [(c + "-en", p[0], app.IS_WIN) for c, p in ohkey_pairs.IMES.items() if app.IS_WIN]
    pair = tk.StringVar(value=app.ini_get("LayoutPair", "th-en"))
    pbox = ttk.LabelFrame(lay, text="I type in", padding=PAD)
    pbox.pack(fill="x", pady=(0, PAD))
    about = ttk.Frame(lay)

    def pair_note():
        """what this choice means, and only then what is missing for it"""
        for x in about.winfo_children():
            x.destroy()
        code, ime = ohkey_pairs.code_of(pair.get()), ohkey_pairs.ime_of(pair.get())
        if not code and not ime:
            return
        name = tr((ohkey_pairs.IMES[ime] if ime else ohkey_pairs.PAIRS[code])[0])
        fix = app.hotkey_text(app.parse_hotkey(app.ini_get("FixKey", "")) or app.parse_hotkey(app.HOTKEY_DEFAULTS["FixKey"]))
        if ime:
            hint(about, tr("New, still being tried out. Typed {typed} in English and meant {meant}? Press {key} right after the word. Oh!Key "
                           "deletes it, turns on the {name} input method of Windows and types the same keys again. Nothing is changed "
                           "by itself: many words are good English and good {name}.",
                           typed=ohkey_pairs.IMES[ime][3], meant=ohkey_pairs.IMES[ime][4], key=fix, name=name))
        else:
            hint(about, tr("New, still being tried out. {name} is fixed when you press Space or Enter, not while you type. "
                           "Wrong fix? Press {key} and Oh!Key remembers the word.", name=name, key=fix))
        if app.IS_WIN and not app.layout_installed((ohkey_pairs.IMES[ime] if ime else ohkey_pairs.PAIRS[code])[1]):
            tk.Label(about, text=tr("Windows has no {name} keyboard yet. Add it, then come back here.", name=name), fg="#B45309",
                     bg=_ttk.Style(root).lookup("TFrame", "background") or "#F0F0F0", font=font, wraplength=600, justify="left").pack(anchor="w")
            ttk.Button(about, text="Open the Windows language settings", command=lambda: os.startfile("ms-settings:regionlanguage")).pack(anchor="w", pady=(6, 0))

    def set_pair(code):
        app.ini_set("LayoutPair", code)
        pair_note()
    for code, name, ready in pairs:
        label = tr(name) + "  \u2194  " + tr("English (US)")
        rb = _ttk.Radiobutton(pbox, text=label + ("" if ready else "   " + tr("(coming soon)")), value=code,
                              variable=pair, command=lambda c=code: set_pair(c))
        rb.pack(anchor="w", pady=2)
        if not ready:
            rb.state(["disabled"])
    about.pack(fill="x")
    pair_note()

    # ---------------- Popups ----------------
    pp = page("Popups")
    check(pp, "ShowFixes", "Show a popup for each fix",
          "Small popup: old word -> fixed word  (turn off if it gets in the way)")
    if app.IS_WIN:
        popup_styles(app, pp, font)
        hint(pp, "Popups not showing? Usually Windows Do not disturb is on: choose Oh!Key box above, or turn it off in Settings > System > Notifications. No sound: same page > Oh!Key > sound off.")

    # ---------------- Keys off ----------------
    if app.IS_WIN:
        keys_off_page(app, page("Change keys"), hint)

    # ---------------- Words ----------------
    w = page("Words")
    lists = (("ignore_words.txt", "Never change", "Words Oh!Key must never touch - names, codes, slang. Words you undo are added here."),
             ("instant_words.txt", "Always fix", "Words to fix right away, even short ones (www, ok)."),
             (None, "My words", "Real words Oh!Key does not know yet, such as names, slang and new words. It never changes them."))
    pair_langs = {**{c + "-en": ["en", c] for c in ohkey_pairs.PAIRS}, **{c + "-en": ["en"] for c in ohkey_pairs.IMES}}
    lang_names = {"en": "English", "th": "Thai", **{c: p[0] for c, p in ohkey_pairs.PAIRS.items()}}
    wnb = ttk.Notebook(w)
    wnb.pack(fill="both", expand=True)

    def read_list(name):
        try:
            with open(os.path.join(app.BASE, name), encoding="utf-8-sig") as f:
                return [l.rstrip("\n") for l in f]
        except OSError:
            return []

    def write_list(name, lines):
        with open(os.path.join(app.BASE, name), "w", encoding="utf-8") as f:
            f.write("\n".join(lines).rstrip("\n") + "\n")

    for fname, title, note in lists:
        f = ttk.Frame(wnb, padding=PAD)
        wnb.add(f, text=tr(title))
        hint(f, note)
        if fname is None:                            # My words: one list per language of the chosen pair
            codes = pair_langs.get(app.ini_get("LayoutPair", "th-en"), ["en", "th"])
            lrow = ttk.Frame(f)
            lrow.pack(fill="x", pady=(0, 8))
            ttk.Label(lrow, text="Language of these words:").pack(side="left")
            wl = ttk.Combobox(lrow, state="readonly", width=16, values=[tr(lang_names[c]) for c in codes])
            wl.current(0)
            wl.pack(side="left", padx=(8, 0))
            fname = (lambda wl=wl, codes=codes: app.user_words_file(codes[wl.current()]))
        else:
            fname = (lambda n=fname: n)
            wl = None
        row = ttk.Frame(f)
        row.pack(fill="x", pady=(0, 6))
        entry = ttk.Entry(row)
        entry.pack(side="left", fill="x", expand=True)
        lb = tk.Listbox(f, height=10, activestyle="none")
        sb = ttk.Scrollbar(f, orient="vertical", command=lb.yview)
        lb.configure(yscrollcommand=sb.set)

        def refresh(lb=lb, fname=fname):
            lb.delete(0, "end")
            for l in read_list(fname()):
                if l.strip() and not l.startswith("#"):
                    lb.insert("end", l.strip())

        def add(entry=entry, fname=fname, refresh=refresh):
            word = entry.get().strip()
            if not word:
                return
            lines = read_list(fname())
            if word.lower() not in {l.strip().lower() for l in lines}:
                write_list(fname(), lines + [word])
            entry.delete(0, "end")
            refresh()

        def remove(lb=lb, fname=fname, refresh=refresh):
            sel = {lb.get(i).lower() for i in lb.curselection()}
            if sel:
                write_list(fname(), [l for l in read_list(fname()) if l.strip().lower() not in sel])
                refresh()

        entry.bind("<Return>", lambda e, add=add: add())
        ttk.Button(row, text="Add", command=add).pack(side="left", padx=(6, 0))
        ttk.Button(row, text="Remove selected", command=remove).pack(side="left", padx=(6, 0))
        sb.pack(side="right", fill="y")
        lb.pack(side="left", fill="both", expand=True)
        if wl is not None:
            wl.bind("<<ComboboxSelected>>", lambda _e, refresh=refresh: refresh())
        refresh()

    # ---------------- Apps ----------------
    a = page("Apps")
    if app.IS_WIN:
        check(a, "PauseFullscreen", "Rest while a game is full screen",
              "Oh!Key stops fixing while a full-screen game is in front, and works again when you leave it")
    hint(a, "Oh!Key does nothing in these apps (games, terminals, password managers).")
    arow = ttk.Frame(a)
    arow.pack(fill="x", pady=(0, 6))
    pick = ttk.Combobox(arow, values=app.running_apps(), state="normal")
    pick.set(tr("Pick a running app, or type its file name (e.g. game.exe)"))
    pick.pack(side="left", fill="x", expand=True)
    alb = tk.Listbox(a, height=10, activestyle="none")

    def apps():
        return [x.strip() for x in app.ini_get("ExcludeApps", "").split(",") if x.strip()]

    def arefresh():
        alb.delete(0, "end")
        for x in apps():
            alb.insert("end", x)

    def aadd():
        x = pick.get().strip()
        if not x or x == tr("Pick a running app, or type its file name (e.g. game.exe)"):
            return
        cur = apps()
        if x.lower() not in {c.lower() for c in cur}:
            app.ini_set("ExcludeApps", ",".join(cur + [x]))
        arefresh()

    def aremove():
        sel = {alb.get(i).lower() for i in alb.curselection()}
        app.ini_set("ExcludeApps", ",".join(c for c in apps() if c.lower() not in sel))
        arefresh()
    ttk.Button(arow, text="Add", command=aadd).pack(side="left", padx=(6, 0))
    ttk.Button(arow, text="Remove selected", command=aremove).pack(side="left", padx=(6, 0))
    alb.pack(fill="both", expand=True)
    arefresh()

    # ---------------- Hotkeys ----------------
    h = page("Shortcuts")
    hint(h, tr("Click Change, then press the new keys (hold Ctrl, Alt, Shift or {win} + one key). Esc = cancel.",
               win="Cmd" if app.IS_MAC else "Win"))
    hk_vars = {}

    def combo_text(name):
        return app.hotkey_text(app.parse_hotkey(app.ini_get(name, app.HOTKEY_DEFAULTS[name])))

    def capture(name, var, btn):
        btn.configure(text=tr("Press keys..."))
        win = tk.Toplevel(root)
        win.title(tr("New shortcut"))
        win.transient(root)
        win.grab_set()
        _ttk.Label(win, text=tr("Press the new key for: {what}\n(Esc = cancel)", what=tr(app.HOTKEY_LABEL[name])),
                  padding=20, justify="center").pack()
        win.geometry("+%d+%d" % (root.winfo_rootx() + 160, root.winfo_rooty() + 160))
        win.focus_force()
        tk_keys = {"backspace": "backspace", "delete": "backspace", "return": "enter", "space": "space",
                   "tab": "tab", "semicolon": ";", "equal": "=", "comma": ",", "minus": "-", "period": ".",
                   "slash": "/", "grave": "`", "bracketleft": "[", "backslash": "\\", "bracketright": "]",
                   "apostrophe": "'"}

        def on_key(e):
            ks = e.keysym.lower()
            if ks == "escape":
                done()
                return
            if ks.startswith(("shift", "control", "alt", "meta", "super", "win", "option", "command", "caps")):
                return
            key = tk_keys.get(ks, ks)
            if len(key) != 1 and key not in app.KEY_NAMES.values():
                return
            mods = []
            if e.state & 0x4:
                mods.append("ctrl")
            if e.state & (0x20000 if app.IS_WIN else 0x10):
                mods.append("alt")
            if e.state & 0x1:
                mods.append("shift")
            if app.IS_MAC and e.state & 0x8:
                mods.append("win")
            if not mods:
                return
            text = "+".join(mods + [key])
            combo = app.parse_hotkey(text)
            if not combo:
                return
            used = [n for n in app.HOTKEY_DEFAULTS if n != name and app.parse_hotkey(app.ini_get(n, app.HOTKEY_DEFAULTS[n])) == combo]
            if used:
                messagebox.showwarning(app.APP, tr("{key} is already used for {what}.", key=app.hotkey_text(combo), what=tr(app.HOTKEY_LABEL[used[0]])), parent=win)
                return
            app.ini_set(name, text)
            done()

        def done():
            var.set(combo_text(name))
            btn.configure(text=tr("Change"))
            win.destroy()
        win.bind("<KeyPress>", on_key)
        win.protocol("WM_DELETE_WINDOW", done)

    grid = ttk.Frame(h)
    grid.pack(fill="x")
    for r, name in enumerate(("FixKey", "SelectKey", "PauseKey")):
        _ttk.Label(grid, text=tr(app.HOTKEY_LABEL[name]).capitalize()).grid(row=r, column=0, sticky="w", pady=6)
        var = tk.StringVar(value=combo_text(name))
        hk_vars[name] = var
        ttk.Label(grid, textvariable=var, width=24).grid(row=r, column=1, sticky="w", padx=12)
        b = ttk.Button(grid, text="Change")
        b.configure(command=lambda n=name, v=var, b=b: capture(n, v, b))
        b.grid(row=r, column=2, sticky="w")
    ttk.Label(h, text="You can also right-click the Oh!Key icon > Stop fixing.", style="Hint.TLabel").pack(anchor="w", pady=(10, 0))

    def reset_keys():
        for n, d in app.HOTKEY_DEFAULTS.items():
            app.ini_set(n, d)
            hk_vars[n].set(combo_text(n))
    ttk.Button(h, text="Reset to default", command=reset_keys).pack(anchor="w", pady=(12, 0))
    if app.IS_WIN:
        ttk.Separator(h).pack(fill="x", pady=(14, 8))
        ttk.Label(h, text="Caps Lock keys (Windows, fixed - cannot be changed)").pack(anchor="w")
        cg = ttk.Frame(h)
        cg.pack(fill="x", pady=(4, 4))
        rows = [("Ctrl+CapsLock", "switch fixing on or off"),
                ("Alt+CapsLock", "real Caps Lock, when the Caps Lock key is turned off (Settings > General)")]
        for r, (k, what) in enumerate(rows):
            _ttk.Label(cg, text=k, width=16).grid(row=r, column=0, sticky="w", pady=2)
            ttk.Label(cg, text=what, style="Hint.TLabel").grid(row=r, column=1, sticky="w", padx=12)
        check(h, "CapsLockKeys", "Use Ctrl+CapsLock", "Off = those two keys do nothing special")

    # ---------------- Updates ----------------
    # one status line and one button: no dialogs, nothing to know about GitHub or folders
    u = page("Updates")
    _ttk.Label(u, text=tr("Installed: v{v}", v=app.VERSION), style="Title.TLabel").pack(anchor="w", pady=(0, 6))
    status = tk.StringVar(value=tr("Checking for a new version..."))
    _ttk.Label(u, textvariable=status).pack(anchor="w", pady=(0, 8))
    urow = ttk.Frame(u)
    urow.pack(anchor="w", pady=(0, 4))
    chk_btn = _ttk.Button(urow, text=tr("Check again"))
    chk_btn.pack(side="left")                    # stays where it is: Update comes after it, never under the mouse
    upd_btn = _ttk.Button(urow, text=tr("Update now"))
    hint(u, "Oh!Key also checks by itself at start and every 6 hours, and tells you once when a new version is out.")
    found = {"v": None}

    def show_result(up, err=None):
        chk_btn.state(["!disabled"])
        if err:
            status.set(tr("Could not check right now (no internet?). Try again later."))
            upd_btn.pack_forget()
        elif up:
            found["v"] = up
            back = up[0] < app.vtuple(app.VERSION)
            status.set(tr("You have a test version. v{v} is the latest finished version: going back takes about half "
                          "a minute; Oh!Key starts again by itself.", v=app.vstr(up[0])) if back else
                       tr("v{v} (test version) is ready to try. It takes about half a minute; Oh!Key starts again by "
                          "itself. Not happy with it? Untick \"Also get test versions\" to go back.", v=app.vstr(up[0]))
                       if app.is_test(up[0]) else
                       tr("v{v} is ready to install. It takes about half a minute; Oh!Key starts again by itself.",
                          v=app.vstr(up[0])))
            upd_btn.configure(text=tr("Go back to v{v}", v=app.vstr(up[0])) if back else
                              tr("Try v{v} (test version)", v=app.vstr(up[0])) if app.is_test(up[0]) else
                              tr("Update to v{v}", v=app.vstr(up[0])))
            upd_btn.pack(side="left", padx=(8, 0))
        else:
            status.set(tr("You have the newest version."))
            upd_btn.pack_forget()

    def check_now():
        chk_btn.state(["disabled"])
        status.set(tr("Checking for a new version..."))

        def work():                                  # in the background: the window never freezes
            try:
                app.load_config()
                up = app.find_update()
                bad = app.CHECKED["error"]           # no answer is not the same as "newest version"
                root.after(0, lambda: show_result(None if bad else up, bad))
            except Exception as e:
                err = e
                root.after(0, lambda: show_result(None, err))
        threading.Thread(target=work, daemon=True).start()

    def update_now():
        app.ini_set("UpdateNow", str(time.time()))   # the tray part of Oh!Key does the update, then restarts
        upd_btn.state(["disabled"])
        status.set(tr("Updating... Oh!Key closes and starts again by itself in about half a minute."))
    upd_btn.configure(command=update_now)
    chk_btn.configure(command=check_now)
    root.after(300, check_now)

    # where updates come from: only for testing new versions before they are released
    adv = ttk.LabelFrame(u, text="Advanced (for testing)", padding=PAD)
    adv.pack(fill="x", pady=(18, 0))
    src = tk.StringVar(value=app.ini_get("UpdateSource", "github").lower())
    folder = tk.StringVar(value=app.ini_get("UpdateFolder", ""))
    _ttk.Radiobutton(adv, text=tr("Normal updates (recommended)"), value="github", variable=src,
                     command=lambda: (app.ini_set("UpdateSource", "github"), check_now())).pack(anchor="w")
    tv = tk.BooleanVar(value=app.ini_get("UpdateTest", "0") == "1")
    ttk.Checkbutton(adv, text=tr("Also get test versions (to try a version before everyone gets it)"), variable=tv,
                    command=lambda: (app.ini_set("UpdateTest", "1" if tv.get() else "0"), check_now())).pack(anchor="w", padx=(22, 0))
    frow = ttk.Frame(adv)
    frow.pack(fill="x", pady=(4, 0))
    ttk.Radiobutton(frow, text="Test versions from a folder:", value="folder", variable=src,
                    command=lambda: (app.ini_set("UpdateSource", "folder"), check_now())).pack(side="left")
    ttk.Label(frow, textvariable=folder, style="Hint.TLabel").pack(side="left", padx=6)

    def browse():
        d = filedialog.askdirectory(parent=root, title=tr("Folder with OhKey-Changer_vX.Y.zip files"),
                                    initialdir=folder.get() or os.path.dirname(app.BASE))
        if d:
            folder.set(os.path.normpath(d))
            app.ini_set("UpdateFolder", folder.get())
            src.set("folder")
            app.ini_set("UpdateSource", "folder")
            check_now()
    ttk.Button(frow, text="Change...", command=browse).pack(side="left")
    prev = os.path.join(app.BASE, "previous")
    if os.path.isdir(prev):                          # moved here from the tray menu (v3.83)
        def go_back():
            if messagebox.askyesno(app.APP, tr("Go back to the version you had before the last update?"), parent=root):
                app.ini_set("SettingsAction", "goback@%d" % time.time())
        ttk.Button(adv, text=tr("Go back to previous version"), command=go_back).pack(anchor="w", pady=(8, 0))

    # ---------------- Tools (optional extras, off until turned on) ----------------
    tools_page(app, page("Tools"), root, font)

    # ---------------- Help & logs ----------------
    l = page("Help & logs")
    links = app.contact_links()
    cbox = ttk.LabelFrame(l, text="Contact", padding=PAD)
    cbox.pack(fill="x", pady=(0, PAD))
    if links:
        hint(cbox, "Report a problem, ask a question or suggest an idea:")
        crow = ttk.Frame(cbox)
        crow.pack(anchor="w", pady=(4, 0))
        for name, url in links:
            _ttk.Button(crow, text=name, command=lambda u=url: __import__("webbrowser").open(u)).pack(side="left", padx=(0, 8))
    else:
        hint(cbox, "Links to the Oh!Key GitHub page and Discord will be here.")
    if getattr(app, "FROZEN", False) and app.IS_WIN:     # moved here from the tray menu (v3.83)
        _ttk.Button(l, text=tr("Uninstall Oh!Key..."),
                    command=lambda: app.ini_set("SettingsAction", "uninstall@%d" % time.time())).pack(anchor="w", pady=(0, PAD))
    ttk.Label(l, text="Log (for testing)").pack(anchor="w")
    levels = [tr("Off"), tr("Fixes only"), tr("Every word (testing only - includes passwords)")]
    if getattr(app, "FROZEN", False):                 # see load_config: never in OhKey.exe
        levels = levels[:2]
    lv = ttk.Combobox(l, values=levels, state="readonly", width=44)
    try:
        lv.current(min(int(app.ini_get("LogLevel", "0")), len(levels) - 1))
    except (ValueError, tk.TclError):
        lv.current(0)
    lv.bind("<<ComboboxSelected>>", lambda e: app.ini_set("LogLevel", lv.current()))
    lv.pack(anchor="w", pady=(2, 10))
    brow = ttk.Frame(l)
    brow.pack(anchor="w", pady=(0, 10))

    def open_log():
        if os.path.exists(app.LOG_FILE):
            app.open_path(app.LOG_FILE)
        else:
            messagebox.showinfo(app.APP, tr("No log yet."), parent=root)

    def delete_log():
        for p in (app.LOG_FILE, app.LOG_FILE + ".old"):
            try:
                os.remove(p)
            except OSError:
                pass
        messagebox.showinfo(app.APP, tr("Log deleted."), parent=root)
    ttk.Button(brow, text="Open log", command=open_log).pack(side="left")
    ttk.Button(brow, text="Delete log", command=delete_log).pack(side="left", padx=6)
    ttk.Button(brow, text="Open Oh!Key folder", command=lambda: app.open_path(app.BASE)).pack(side="left")
    _ttk.Label(l, text=tr("Folder: {path}", path=app.BASE), style="Hint.TLabel").pack(anchor="w", pady=(6, 0))

    # first page: the one the tray menu asked for (OhKey.ini SettingsGoTo = "<page>@<time>"), else General.
    # While open, the window keeps an eye on that line, so tray > Tools also works when Settings is already open.
    seen = {"v": app.ini_get("SettingsGoTo", "")}
    want = seen["v"].split("@")[0].lower()
    show_page(by_name.get("tools" if want in ("battery", "mouse", "awake", "network") else want, 0))
    if want in ("battery", "mouse", "awake", "network"):
        root.after(300, lambda w=want: getattr(root, "_open_" + w, lambda: None)())

    def watch_goto():
        v = app.ini_get("SettingsGoTo", "")
        if v != seen["v"]:
            seen["v"] = v
            want = v.split("@")[0].lower()
            if want in ("battery", "mouse", "awake", "network"):
                show_page(by_name.get("tools", 0))
                root.deiconify()
                root.after(200, lambda w=want: getattr(root, "_open_" + w, lambda: None)())
            elif want in by_name:
                show_page(by_name[want])
                root.deiconify()
                root.lift()
                root.focus_force()
        root.after(400, watch_goto)
    root.after(400, watch_goto)

    root.lift()
    root.attributes("-topmost", True)
    root.after(300, lambda: root.attributes("-topmost", False))
    root.mainloop()
    if RESTART["again"]:
        run(app)
