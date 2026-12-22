"""Oh!Key icon (shared by the tray icon, notifications, OhKey.exe and the GitHub images).
A rounded tile split diagonally in two colours (two keyboard layouts), a keyboard of 3 keys and a
spacebar, and an orange key top-left (the ~ key that switches language).
Drawn at 4x and scaled down so the edges stay smooth at 16 px."""
from PIL import Image, ImageDraw

STYLES = {   # mode -> (left top, left bottom, right top, right bottom, special key)
    "Auto":   ("#2DD4BF", "#0D9488", "#A78BFA", "#7C3AED", "#F97316"),    # teal / violet: the Oh!Key colours
    "Manual": ("#FCD34D", "#D97706", "#FDBA74", "#C2410C", "#1E3A8A"),    # amber / orange, dark key: clearly not Auto
    "Off":    ("#D1D5DB", "#9CA3AF", "#E5E7EB", "#9CA3AF", "#6B7280"),
}


def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _vgrad(size, top, bottom):
    g = Image.new("RGBA", (1, size))
    t, b = _rgb(top), _rgb(bottom)
    for y in range(size):
        f = y / max(1, size - 1)
        g.putpixel((0, y), tuple(round(t[i] + (b[i] - t[i]) * f) for i in range(3)) + (255,))
    return g.resize((size, size))


def draw_icon(size=64, mode="Auto"):
    """mode: Auto (teal / violet, curved split), Manual (green / blue), Off (grey)"""
    lt, lb, rt, rb, special = STYLES.get(mode, STYLES["Auto"])
    curved = mode != "Manual"
    S = size * 4
    u = S / 64.0                                            # design is on a 64-unit grid
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    tile = Image.new("L", (S, S), 0)
    ImageDraw.Draw(tile).rounded_rectangle((2 * u, 2 * u, 62 * u, 62 * u), radius=16 * u, fill=255)
    left = Image.new("L", (S, S), 0)
    if curved:                                              # S-curve: 0,0 H42 C30,22 34,42 20,64 H0
        pts = [(0, 0), (42 * u, 0)]
        for k in range(1, 41):
            t = k / 40
            x = (1 - t) ** 3 * 42 + 3 * (1 - t) ** 2 * t * 30 + 3 * (1 - t) * t ** 2 * 34 + t ** 3 * 20
            y = 3 * (1 - t) ** 2 * t * 22 + 3 * (1 - t) * t ** 2 * 42 + t ** 3 * 64
            pts.append((x * u, y * u))
        ImageDraw.Draw(left).polygon(pts + [(0, S)], fill=255)
    else:
        ImageDraw.Draw(left).polygon([(0, 0), (40 * u, 0), (24 * u, S), (0, S)], fill=255)
    img.paste(_vgrad(S, rt, rb), (0, 0), tile)
    from PIL import ImageChops
    img.paste(_vgrad(S, lt, lb), (0, 0), ImageChops.multiply(tile, left))
    d = ImageDraw.Draw(img, "RGBA")

    def key(x, y, w, h, fill):
        d.rounded_rectangle((x * u, (y + 1.8) * u, (x + w) * u, (y + 1.8 + h) * u), radius=3.4 * u, fill=(0, 0, 0, 56))
        d.rounded_rectangle((x * u, y * u, (x + w) * u, (y + h) * u), radius=3.4 * u, fill=fill)
    for i in range(3):
        key(8.5 + i * 17, 15, 13, 13, special if i == 0 else "#FFFFFF")
    key(14.5, 35, 41, 11, "#FFFFFF")                        # spacebar: longer on the right
    return img.resize((size, size), Image.LANCZOS)


def save_ico(path):
    imgs = [draw_icon(s, "Auto") for s in (16, 24, 32, 48, 64, 128, 256)]
    imgs[-1].save(path, sizes=[(i.width, i.height) for i in imgs], append_images=imgs[:-1])


def tool_icon(tk, parent, tool_id, size, bg_outer):
    """a drawn icon for a tool (a font glyph looks different on every PC); None = no drawing, use the text badge"""
    if tool_id == "network":
        return _network_icon(tk, parent, size, bg_outer)
    if tool_id == "awake":
        return _awake_icon(tk, parent, size, bg_outer)
    if tool_id == "mouse":
        return _mouse_icon(tk, parent, size, bg_outer)
    if tool_id == "macropad":
        return _macropad_icon(tk, parent, size, bg_outer)
    if tool_id != "qr":
        return None
    s = size / 36.0
    c = tk.Canvas(parent, width=size, height=size, bg=bg_outer, highlightthickness=0)
    c.create_rectangle(0, 0, size, size, fill="#7C3AED", outline="")
    W = "#FFFFFF"

    def eye(x, y):                                   # a corner square of a QR code: ring + middle
        c.create_rectangle(x * s, y * s, (x + 10) * s, (y + 10) * s, outline=W, width=max(2, round(2 * s)))
        c.create_rectangle((x + 3.5) * s, (y + 3.5) * s, (x + 6.5) * s, (y + 6.5) * s, fill=W, outline="")
    eye(6, 6); eye(20, 6); eye(6, 20)
    for x, y in ((21, 21), (26, 21), (21, 26), (26, 26), (23.5, 23.5), (28, 28)):
        c.create_rectangle(x * s, y * s, (x + 2.5) * s, (y + 2.5) * s, fill=W, outline="")
    return c


def _macropad_icon(tk, parent, size, bg_outer):
    """a macropad: body with its cable, three knobs (with a pointer) over three big keys -
    fewer, bigger parts so it does not read as a calendar"""
    s = size / 36.0
    c = tk.Canvas(parent, width=size, height=size, bg=bg_outer, highlightthickness=0)
    c.create_rectangle(0, 0, size, size, fill="#0F9488", outline="")
    W = "#FFFFFF"
    w = max(2, round(1.8 * s))
    c.create_rectangle(5 * s, 9 * s, 31 * s, 31 * s, outline=W, width=w)
    c.create_line(18 * s, 9 * s, 18 * s, 4 * s, fill=W, width=w)
    for i, cx in enumerate((11, 18, 25)):
        c.create_oval((cx - 2.6) * s, 10.9 * s, (cx + 2.6) * s, 16.1 * s, outline=W, width=max(1, round(1.5 * s)))
        c.create_line(cx * s, 13.5 * s, cx * s, 11.2 * s, fill=W, width=max(1, round(1.3 * s)))
        c.create_rectangle((8.5 + i * 7) * s, 20 * s, (13.5 + i * 7) * s, 27 * s, fill=W, outline="")
    return c


def _mouse_icon(tk, parent, size, bg_outer):
    """a mouse seen from above with its two side buttons marked"""
    s = size / 36.0
    c = tk.Canvas(parent, width=size, height=size, bg=bg_outer, highlightthickness=0)
    c.create_rectangle(0, 0, size, size, fill="#2563EB", outline="")
    W = "#FFFFFF"
    c.create_oval(11 * s, 6 * s, 25 * s, 30 * s, outline=W, width=max(2, round(2 * s)))
    c.create_line(18 * s, 7 * s, 18 * s, 15 * s, fill=W, width=max(1, round(1.6 * s)))
    c.create_rectangle(16.8 * s, 10 * s, 19.2 * s, 14 * s, fill=W, outline="")        # wheel
    c.create_rectangle(7.5 * s, 14 * s, 10.5 * s, 17.5 * s, fill="#FCD34D", outline="")   # side buttons
    c.create_rectangle(7.5 * s, 19 * s, 10.5 * s, 22.5 * s, fill="#FCD34D", outline="")
    return c


def _awake_icon(tk, parent, size, bg_outer):
    """a hot cup of coffee on a saucer (as PowerToys Awake): the computer stays awake"""
    import math
    s = size / 36.0
    c = tk.Canvas(parent, width=size, height=size, bg=bg_outer, highlightthickness=0)
    c.create_rectangle(0, 0, size, size, fill="#B45309", outline="")
    W = "#FFFFFF"
    c.create_rectangle(8 * s, 16 * s, 24 * s, 29 * s, fill=W, outline="")
    c.create_arc(20.5 * s, 17.5 * s, 29.5 * s, 26.5 * s, start=-90, extent=180, style="arc", outline=W, width=max(2, round(2.4 * s)))
    c.create_rectangle(6 * s, 30 * s, 28 * s, 31.6 * s, fill=W, outline="")
    for x in (12.5, 19.5):                                 # wavy steam
        pts = []
        for t in range(11):
            pts += [(x + 1.3 * math.sin(t / 10 * math.pi * 2)) * s, (13 - t * 0.7) * s]
        c.create_line(*pts, fill=W, width=max(1, round(1.8 * s)), smooth=True)
    return c

def _network_icon(tk, parent, size, bg_outer):
    """Wi-Fi signal on the left, a network cable plug on the right, an up/down arrow between: which goes first"""
    s = size / 36.0
    c = tk.Canvas(parent, width=size, height=size, bg=bg_outer, highlightthickness=0)
    BG = "#0369A1"
    c.create_rectangle(0, 0, size, size, fill=BG, outline="")
    W, Y = "#FFFFFF", "#FCD34D"
    for r in (4, 8):
        c.create_arc((10 - r) * s, (25 - r) * s, (10 + r) * s, (25 + r) * s, start=45, extent=90, style="arc", outline=W, width=max(2, round(2.4 * s)))
    c.create_oval(8.3 * s, 23.3 * s, 11.7 * s, 26.7 * s, fill=W, outline="")
    c.create_rectangle(21.5 * s, 10 * s, 32 * s, 21 * s, fill=W, outline="")
    for x in (24.5, 26.75, 29):
        c.create_rectangle(x * s, 12 * s, (x + 1.2) * s, 15.5 * s, fill=BG, outline="")
    c.create_rectangle(25.5 * s, 21 * s, 28 * s, 30 * s, fill=W, outline="")
    c.create_line(17 * s, 9 * s, 17 * s, 27 * s, fill=Y, width=max(2, round(1.8 * s)))
    c.create_polygon(17 * s, 5 * s, 14 * s, 10 * s, 20 * s, 10 * s, fill=Y, outline="")
    c.create_polygon(17 * s, 31 * s, 14 * s, 26 * s, 20 * s, 26 * s, fill=Y, outline="")
    return c
