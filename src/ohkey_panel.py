"""Left click on the tray icon: Oh!Key's small home panel, next to the clock (like Windows' own panels).

Top: what Oh!Key is doing, Pause, Auto / only when I press the fix key.
Middle: live cards (Device batteries, Macropad; each has a show / hide switch in Settings > Tools), then Quick
access: every starred tool as an icon, in the order chosen there. Too many: the middle scrolls.
Bottom: All tools... / Settings...
Clicking anywhere else closes it. It runs in the Tk thread of the popup boxes (bubble_loop).
"""
import queue
import re
import tkinter as tk
from tkinter import font as tkfont
import time

PANEL = queue.Queue()           # "toggle" from the tray icon
BG, CARD, INK, GREY, BLUE, LINE = "#F3F4F6", "#FFFFFF", "#111827", "#6B7280", "#1D4ED8", "#E5E7EB"
TOOL_COLORS = {"Text": ("Aa", "#2563EB"), "PDF": ("PDF", "#DC2626"), "Images": ("IMG", "#0D9488"),
               "QR": ("QR", "#7C3AED"), "Audio": ("\u266a", "#3730A3"), "Dates": ("31", "#D97706"), "Devices": ("\u2328", "#374151"),
             "Computer": ("PC", "#B45309")}


def work_area():
    """the work area (screen minus taskbar) of the monitor the mouse is on - the tray icon just clicked;
    None when it can't be read"""
    try:
        import ctypes
        from ctypes import wintypes as wt

        class MI(ctypes.Structure):
            _fields_ = [("cb", wt.DWORD), ("mon", wt.RECT), ("work", wt.RECT), ("flags", wt.DWORD)]
        u = ctypes.windll.user32
        pt = wt.POINT()
        u.GetCursorPos(ctypes.byref(pt))
        u.MonitorFromPoint.restype = ctypes.c_void_p
        u.MonitorFromPoint.argtypes = [wt.POINT, wt.DWORD]
        u.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
        mi = MI()
        mi.cb = ctypes.sizeof(MI)
        if not u.GetMonitorInfoW(u.MonitorFromPoint(pt, 2), ctypes.byref(mi)):
            return None
        w = mi.work
        return w.left, w.top, w.right, w.bottom
    except Exception:
        return None


def to_front(win):
    """a tray program may not take the foreground by itself: ask Windows directly"""
    try:
        import ctypes
        u = ctypes.windll.user32
        hwnd = u.GetParent(win.winfo_id()) or win.winfo_id()
        u.SetForegroundWindow(hwnd)
        return hwnd
    except Exception:
        return None


def foreground():
    try:
        import ctypes
        return ctypes.windll.user32.GetForegroundWindow()
    except Exception:
        return None


class Panel:
    def __init__(self, root, app):
        """app: dict of callbacks and getters from OhKey.pyw (see OhKey.pyw, panel_app)"""
        self.root, self.app, self.win, self.opened, self.closed = root, app, None, 0.0, 0.0
        self.hwnd = None
        import tkinter.font as tkfont
        fams = tkfont.families(root)
        self.fam = next((f for f in ("Segoe UI", "Leelawadee UI", "Tahoma") if f in fams), "TkDefaultFont")

    def toggle(self):
        if self.win is not None and self.win.winfo_exists():
            self.close()
        elif time.time() - self.closed > 0.4:        # the click on the icon that just closed it: stay closed
            try:
                self.open()
            except Exception:
                if self.win is not None and self.win.winfo_exists():
                    self.win.destroy()           # never leave a half-built window on screen
                self.win = None
                raise

    def close(self):
        if self.win is not None and self.win.winfo_exists():
            try:
                self.win.unbind_all("<MouseWheel>")
            except tk.TclError:
                pass
            self.win.destroy()
            self.closed = time.time()
        self.win = None

    def open(self):
        a, tr, fam = self.app, self.app["tr"], self.fam
        w = tk.Toplevel(self.root, bg=LINE)
        self.win = w
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        body = tk.Frame(w, bg=CARD)
        body.pack(padx=1, pady=1, fill="both", expand=True)

        # ---- status, pause, mode
        top = tk.Frame(body, bg=CARD, padx=16, pady=12)
        top.pack(fill="x")
        mode = a["mode"]()
        paused = mode == "Off"
        # the same icon as in the tray, so it reads as "this is Oh!Key" (grey while paused)
        try:
            from PIL import ImageTk
            import ohkey_icon
            self._logo = ImageTk.PhotoImage(ohkey_icon.draw_icon(64, "Off" if paused else ("Manual" if a["manual"]() else "Auto"))
                                            .resize((34, 34)), master=w)
            logo = tk.Label(top, image=self._logo, bg=CARD)
        except Exception:
            logo = tk.Label(top, text="Oh!", bg=CARD, fg=INK, font=(fam, 11, "bold"))
        logo.pack(side="left", padx=(0, 10))
        txt = tk.Frame(top, bg=CARD)
        txt.pack(side="left", fill="x", expand=True)
        tk.Label(txt, text=a["head"](), bg=CARD, fg=INK, font=(fam, 11, "bold"), anchor="w").pack(fill="x")
        tk.Label(txt, text=a["count"](), bg=CARD, fg=GREY, font=(fam, 9), anchor="w").pack(fill="x")
        self._button(top, tr("Start fixing") if paused else tr("Stop fixing"), lambda: self._do(a["pause"]),
                     dark=paused).pack(side="right")
        seg = tk.Frame(body, bg=BG, padx=3, pady=3, cursor="hand2")
        seg.pack(fill="x", padx=16, pady=(0, 4))
        manual = a["manual"]()
        for label, is_manual in ((tr("Auto"), False), (tr("Manual"), True)):
            on = manual == is_manual
            pill = "#0F9488" if not is_manual else "#D97706"          # the mode's colour, as on the icon
            b = tk.Label(seg, text=label, bg=pill if on else BG, fg="#FFFFFF" if on else GREY, cursor="hand2",
                         font=(fam, 9, "bold"), pady=5)
            b.pack(side="left", fill="x", expand=True)
            b.bind("<Button-1>", lambda _e: self._do(lambda: a["set_manual"](not manual)))   # one switch: any click flips it
        seg.bind("<Button-1>", lambda _e: self._do(lambda: a["set_manual"](not manual)))
        tk.Label(body, text=tr("Manual: fixes only when you press {key}", key=a["fixkey"]()) if manual else
                 tr("Auto: fixes as you type. Wrong? Press {key}", key=a["fixkey"]()), bg=CARD, fg=GREY,
                 font=(fam, 8), anchor="w").pack(fill="x", padx=18, pady=(0, 10))

        # ---- a new version: one line with its button, only when there is one (owner, 23 Dec 2026: updating
        # meant opening Settings every time)
        news = tk.Frame(body, bg=CARD)
        news.pack(fill="x")

        # ---- pinned tools
        mid_wrap = tk.Frame(body, bg=BG)
        mid_wrap.pack(fill="both", expand=True)
        cv = tk.Canvas(mid_wrap, bg=BG, highlightthickness=0, width=380)
        mid = tk.Frame(cv, bg=BG, padx=12, pady=10)
        cv.create_window(0, 0, window=mid, anchor="nw", width=380)
        cv.pack(side="left", fill="both", expand=True)
        status = a["status"]()                        # live information, above Quick access
        for t in status:
            (self._battery_card if t[0] == "battery" else self._macropad_card)(mid, t)
        pinned = a["pinned"]()                        # [(id, group, name)]
        if pinned:
            tk.Label(mid, text=tr("Quick access"), bg=BG, fg=GREY, font=(fam, 8, "bold")).pack(anchor="w", padx=4, pady=(0, 6))
        if pinned:
            grid = tk.Frame(mid, bg=CARD, padx=6, pady=8)
            grid.pack(fill="x", pady=(0, 8))
            for i, (tid, group, name) in enumerate(pinned):
                glyph, color = TOOL_COLORS.get(group, ("\u2022", "#374151"))
                cell = tk.Frame(grid, bg=CARD, cursor="hand2", width=66, height=70)
                cell.grid(row=i // 5, column=i % 5, padx=1, pady=2)
                cell.pack_propagate(False)
                ic = __import__("ohkey_icon").tool_icon(tk, cell, tid, 34, CARD) or \
                    tk.Label(cell, text=glyph, bg=color, fg="#FFFFFF", font=(fam, 8, "bold"), width=5, pady=7)
                ic.pack(pady=(2, 3))
                nm = tk.Label(cell, text=tr(name), bg=CARD, fg="#374151", font=(fam, 7), wraplength=62, justify="center")
                nm.pack()
                if a["active"](tid):                  # a tool that is doing something now: a green dot on its icon
                    dot = tk.Canvas(cell, width=14, height=14, bg=CARD, highlightthickness=0)
                    dot.create_oval(1, 1, 12, 12, fill="#16A34A", outline="#FFFFFF", width=2)
                    dot.place(x=44, y=0)
                    dot.bind("<Button-1>", lambda _e, x=tid: self._do(lambda: a["open_tool"](x)))
                for wdg in (cell, ic, nm):
                    wdg.bind("<Button-1>", lambda _e, x=tid: self._do(lambda: a["open_tool"](x)))
        if not pinned and not status:
            tk.Label(mid, text=tr("Nothing in Quick access yet. Add tools with \u2605 in All tools."), bg=BG, fg=GREY,
                     font=(fam, 9), wraplength=320, justify="left").pack(anchor="w", padx=4, pady=6)

        # ---- bottom links
        foot = tk.Frame(body, bg=CARD, padx=10, pady=6)
        foot.pack(fill="x")
        self._sign(foot, "tools", tr("All tools"), a["tools"], "w").pack(side="left")
        self._sign(foot, "settings", tr("Settings"), a["settings"], "e").pack(side="right")

        a["check_update"]()                              # asks again in the background if the last answer is old
        shown = self._news(news)

        # ---- size and place: above the clock, never taller than half the screen
        w.update_idletasks()
        sw, sh = w.winfo_screenwidth(), w.winfo_screenheight()
        l, t_, r, b = work_area() or (0, 0, sw, sh - 48)

        def place():
            w.update_idletasks()
            midh = mid.winfo_reqheight()
            room = int((b - t_) * 0.8) - (top.winfo_reqheight() + seg.winfo_reqheight() + foot.winfo_reqheight() +
                                          (news.winfo_reqheight() if news.winfo_children() else 0))
            cv.configure(height=min(midh, max(120, room)), scrollregion=(0, 0, 380, midh))
            if midh > room:
                w.bind_all("<MouseWheel>", lambda e: cv.yview_scroll(int(-e.delta / 120), "units")
                            if cv.winfo_exists() else None)
            w.update_idletasks()
            ww, wh = w.winfo_reqwidth(), w.winfo_reqheight()
            x = r - ww - 12 if r - ww - 12 >= l else l + 12
            y = b - wh - 12 if b - wh - 12 >= t_ else t_ + 12  # taskbar on top: just under it
            w.geometry(f"+{x}+{y}")
        place()

        def look(was):                                   # the answer came while the panel is open: show it now
            if self.win is not w or not w.winfo_exists():
                return
            now = a["update"]()
            if now != was:
                self._news(news)
                place()
            self.root.after(700, lambda: look(now))
        self.root.after(700, lambda: look(shown))
        w.deiconify()
        w.update_idletasks()
        self.hwnd = to_front(w)
        w.focus_force()
        self.opened = time.time()
        w.bind("<FocusOut>", lambda _e: self.root.after(150, self._maybe_close))
        w.bind("<Escape>", lambda _e: self.close())
        self.root.after(400, self._watch)

    def _news(self, box):
        """the new-version line; -> what it shows now (None = nothing, and the line takes no room)"""
        for k in box.winfo_children():
            k.destroy()
        up = self.app["update"]()
        box.configure(height=1)
        if up:
            text, button = up
            r = tk.Frame(box, bg="#EFF6FF", padx=16, pady=8)
            r.pack(fill="x")
            tk.Label(r, text=text, bg="#EFF6FF", fg=INK, font=(self.fam, 9, "bold"), wraplength=230 if button else 340,
                     justify="left").pack(side="left")
            if button:
                b = tk.Label(r, text=button, bg=BLUE, fg="#FFFFFF", cursor="hand2", font=(self.fam, 9, "bold"), padx=14, pady=5)
                b.pack(side="right")
                b.bind("<Button-1>", lambda _e: self._do(self.app["do_update"]))
        return up

    def _watch(self):
        """safety net: if Windows gave the panel no focus, FocusOut never comes; close it as soon as
        another window is in front (the person clicked somewhere else)"""
        if self.win is None or not self.win.winfo_exists():
            return
        fg = foreground()
        if fg and self.hwnd and fg != self.hwnd and time.time() - self.opened > 0.6:
            try:
                if self.win.focus_get() is None:
                    self.close()
                    return
            except (KeyError, tk.TclError):
                self.close()
                return
        self.root.after(300, self._watch)

    def _maybe_close(self):
        """a click anywhere else closes it (not the click that just opened it)"""
        if self.win is None or not self.win.winfo_exists() or time.time() - self.opened < 0.4:
            return
        f = self.win.focus_get()
        if f is None or f.winfo_toplevel() is not self.win:
            self.close()

    def _do(self, fn):
        self.close()
        fn()

    def _button(self, parent, text, cmd, dark=False):
        b = tk.Label(parent, text=text, bg=INK if dark else CARD, fg="#FFFFFF" if dark else INK, cursor="hand2",
                     font=(self.fam, 9, "bold"), padx=12, pady=5, highlightthickness=1,
                     highlightbackground=INK if dark else "#D1D5DB")
        b.bind("<Button-1>", lambda _e: cmd())
        return b

    def _sign(self, parent, name, text, cmd, side):
        """a sign instead of words, like Windows' own panels; its name shows above it when the mouse is on it"""
        from PIL import ImageTk
        import ohkey_icon
        pics = [ImageTk.PhotoImage(ohkey_icon.sign(name, 20, "#374151", bg), master=self.win) for bg in (CARD, "#E5E7EB")]
        b = tk.Label(parent, image=pics[0], bg=CARD, cursor="hand2", padx=8, pady=8, width=36, height=32)
        b.pics, tip = pics, {}

        def enter(_e):
            b.configure(image=pics[1], bg="#E5E7EB")
            t = tip["w"] = tk.Label(self.win, text=text, bg=INK, fg="#FFFFFF", font=(self.fam, 9), padx=8, pady=3)
            x = b.winfo_rootx() - self.win.winfo_rootx() + (0 if side == "w" else b.winfo_width())
            t.place(x=x, y=b.winfo_rooty() - self.win.winfo_rooty() - 4, anchor="s" + side)

        def leave(_e):
            b.configure(image=pics[0], bg=CARD)
            if tip.get("w"):
                tip.pop("w").destroy()
        b.bind("<Enter>", enter)
        b.bind("<Leave>", leave)
        b.bind("<Button-1>", lambda _e: self._do(cmd))
        return b

    def _card(self, parent, title, alert=None):
        c = tk.Frame(parent, bg=CARD, padx=12, pady=10, cursor="hand2",
                     highlightthickness=1, highlightbackground="#FCA5A5" if alert else CARD)
        c.pack(fill="x", pady=(0, 8))
        head = tk.Frame(c, bg=CARD)
        head.pack(fill="x")
        tk.Label(head, text=title, bg=CARD, fg=INK, font=(self.fam, 10, "bold")).pack(side="left")
        if alert:
            tk.Label(head, text=alert, bg="#FEE2E2", fg="#991B1B", font=(self.fam, 8, "bold"), padx=6).pack(side="left", padx=6)
        return c

    def _battery_card(self, parent, t):
        a, tr, fam = self.app, self.app["tr"], self.fam
        rows, low_for = a["battery_rows"](), a.get("battery_low_for") or (lambda _n: a["battery_low"]())
        need = sum(1 for r in rows if r[2] and any(p["pct"] <= low_for(r[0]) for p in r[1].values()))
        c = self._card(parent, tr(t[2]), tr("{n} need attention", n=need) if need else None)
        if not rows:
            tk.Label(c, text=tr("Nothing found yet"), bg=CARD, fg=GREY, font=(fam, 9)).pack(anchor="w", pady=(4, 0))
        for name, parts, fresh, _ago in rows[:6]:
            limit = low_for(name)
            line = tk.Frame(c, bg=CARD)
            line.pack(fill="x", pady=(6, 0))
            short = re.sub(r"\s*\([0-9A-Fa-f]{4}\)$", "", name)      # Galaxy Buds Live (D587) -> Galaxy Buds Live
            f9 = tkfont.Font(root=line, font=(fam, 9))                # a long name ends in ... and never touches the bar
            room = f9.measure("0") * 14
            if f9.measure(short) > room:
                while short and f9.measure(short + "\u2026") > room:
                    short = short[:-1]
                short = short.rstrip() + "\u2026"
            tk.Label(line, text=short, bg=CARD, fg=INK if fresh else GREY, font=(fam, 9), width=14, anchor="w").pack(side="left", padx=(0, 6))
            order = [k for k in ("main", "left", "right", "case") if k in parts]
            box = tk.Frame(line, bg=CARD)
            box.pack(side="left", fill="x", expand=True)
            for k in order:
                pct = parts[k]["pct"]
                color = "#9CA3AF" if not fresh else "#DC2626" if pct <= limit else "#D97706" if pct <= limit + 15 else "#16A34A"
                cell = tk.Frame(box, bg=CARD)
                cell.pack(side="left", fill="x", expand=True, padx=(0, 4))
                if k != "main":
                    tk.Label(cell, text=tr({"left": "L", "right": "R", "case": "Case"}[k]), bg=CARD, fg=GREY,
                             font=(fam, 8)).pack(side="left", padx=(0, 3))
                tk.Label(cell, text=("%d%%" % pct) if k == "main" else "%d" % pct, bg=CARD,
                         fg="#B91C1C" if fresh and pct <= limit else INK if fresh else GREY,
                         font=(fam, 9, "bold")).pack(side="right", padx=(4, 0))
                bar = tk.Canvas(cell, height=6, width=30 if k == "main" else 14, bg="#EEF0F3", highlightthickness=0)
                bar.pack(side="left", fill="x", expand=True, pady=6)
                bar.bind("<Configure>", lambda e, p=pct, col=color: (e.widget.delete("all"),
                         e.widget.create_rectangle(0, 0, int(e.width * p / 100), 6, fill=col, outline="")))
            if fresh and a.get("battery_note") and a["battery_note"](name) == "busy":
                tk.Label(c, text=tr("Left/right not available: another app is using these earbuds"), bg=CARD, fg="#B45309",
                         font=(fam, 8)).pack(anchor="w")
        self._clickable(c, lambda: self._do(a["battery_page"]))

    def _macropad_card(self, parent, t):
        a, tr = self.app, self.app["tr"]
        what = a["macropad_state"]()
        text, color = {"set": (tr("Keys are set"), "#16A34A"), "unplugged": (tr("Not plugged in"), GREY)}.get(
            what, (tr("Check the macropad"), "#B45309"))
        c = self._card(parent, tr(t[2]))
        tk.Label(c, text="\u25cf " + text, bg=CARD, fg=color, font=(self.fam, 9)).pack(anchor="w", pady=(4, 0))
        self._clickable(c, lambda: self._do(lambda: a["open_tool"]("macropad")))

    def _clickable(self, w, cmd):
        w.bind("<Button-1>", lambda _e: cmd())
        for k in w.winfo_children():
            self._clickable(k, cmd)
