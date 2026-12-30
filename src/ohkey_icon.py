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


# ---- tool icons: drawn 16x too big on a 36-unit grid and scaled down, so edges are smooth at 24 px (before v3.93
# they were drawn straight on the screen, with jagged edges)
_K = 16
_W, _Y = "#FFFFFF", "#FCD34D"


class _Pen:
    """shapes in 36-unit coordinates on one big picture"""

    def __init__(self, bg=None):
        n = 36 * _K
        self.im = Image.new("RGBA", (n, n), bg or (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    @staticmethod
    def _px(b):
        return [v * _K for v in b]

    def rect(self, x0, y0, x1, y1, fill, r=0):
        self.d.rounded_rectangle(self._px((x0, y0, x1, y1)), r * _K, fill=fill)

    def frame(self, x0, y0, x1, y1, w, fill, inside):
        self.rect(x0, y0, x1, y1, fill)
        self.rect(x0 + w, y0 + w, x1 - w, y1 - w, inside)

    def oval(self, x0, y0, x1, y1, fill):
        self.d.ellipse(self._px((x0, y0, x1, y1)), fill=fill)

    def line(self, pts, w, fill):
        self.d.line(self._px(pts), fill=fill, width=int(w * _K), joint="curve")

    def arc(self, x0, y0, x1, y1, a, b, w, fill):
        self.d.arc(self._px((x0, y0, x1, y1)), a, b, fill=fill, width=int(w * _K))

    def fan(self, cx, cy, r, fill):                         # a quarter circle pointing up (Wi-Fi)
        self.d.pieslice(self._px((cx - r, cy - r, cx + r, cy + r)), 225, 315, fill=fill)


def _qr():
    """the three corner squares of a QR code and some dots"""
    bg = "#7C3AED"
    p = _Pen(bg)
    for x, y in ((6, 6), (20, 6), (6, 20)):
        p.frame(x - 1, y - 1, x + 11, y + 11, 2, _W, bg)
        p.rect(x + 3.5, y + 3.5, x + 6.5, y + 6.5, _W)
    for x, y in ((21, 21), (26, 21), (21, 26), (26, 26), (23.5, 23.5), (28, 28)):
        p.rect(x, y, x + 2.5, y + 2.5, _W)
    return p.im


def _battery():
    """a battery lying down, a bit over half full"""
    bg = "#16A34A"
    p = _Pen(bg)
    p.frame(6, 10, 28, 26, 2, _W, bg)
    p.rect(28, 15, 31, 21, _W)
    p.rect(10, 14, 20, 22, _W)
    return p.im


def _macropad():
    """a macropad on its cable: four keys (one coloured) and a big knob (owner's pick, 23 Dec 2026)"""
    bg = "#0F9488"
    p = _Pen(bg)
    p.line((18, 1, 18, 8), 2.4, _W)
    p.rect(2, 7, 34, 33, _W, 3.5)
    for row in range(2):
        for col in range(2):
            x, y = 5 + col * 7.6, 10.5 + row * 10
            p.rect(x, y, x + 6.2, y + 8.5, _Y if row + col == 0 else bg, 1.3)
    p.oval(20.5, 13.5, 32, 25, bg)
    p.line((26.2, 19, 26.2, 14.5), 2, _W)
    return p.im


def _mouse():
    """a tilted mouse with its two side buttons in yellow (owner's pick, 23 Dec 2026)"""
    bg = "#2563EB"
    m = _Pen()
    for y in (13.5, 20):
        m.rect(6, y, 14, y + 5.3, _Y, 1.6)
    m.rect(9, 2.5, 28, 33.5, _W, 9.5)
    m.line((18.5, 2.5, 18.5, 15), 1.5, bg)
    m.rect(16.5, 6, 20.5, 13, bg, 2)
    m.arc(9, 8, 28, 21, 20, 160, 1.4, bg)
    im = Image.new("RGBA", m.im.size, bg)
    im.alpha_composite(m.im.rotate(-18, Image.BICUBIC, translate=(_K // 2, 0)))
    return im


def _awake():
    """a hot cup of coffee whose body is a screen (frame + dark inside), on a saucer: the computer stays awake"""
    import math
    bg = "#B45309"
    p = _Pen(bg)
    p.arc(20.3, 15.3, 31.7, 26.7, -90, 90, 2.4, _W)
    p.frame(7, 15, 25, 29, 2.6, _W, bg)
    p.rect(5, 30.2, 27, 31.8, _W)
    for x in (12.5, 19.5):
        pts = []
        for t in range(31):
            pts += [x + 1.3 * math.sin(t / 30 * math.pi * 2), 12 - t / 3 * 0.65]
        p.line(pts, 1.8, _W)
    return p.im


def _network():
    """a big Wi-Fi sign with a network cable plug in front of it: cable or Wi-Fi, which goes first"""
    bg = "#0369A1"
    p = _Pen(bg)
    cx, cy, k = 15, 24, 1.25                              # Wi-Fi: two filled bands and a dot
    for r1, r2 in ((14, 10.2), (8.2, 4.6)):
        p.fan(cx, cy, r1 * k, _W)
        p.fan(cx, cy, r2 * k, bg)
    p.oval(cx - 2.4 * k, cy - 2.4 * k, cx + 2.4 * k, cy + 2.4 * k, _W)
    x, y, g = 18, 16, 1.4                                 # cable plug in front, with a gap round it
    p.rect(x - g, y - g, x + 12 + g, y + 9 + g, bg)
    p.rect(x + 3.5 - g, y + 9, x + 8.5 + g, y + 14, bg)
    p.rect(x, y, x + 12, y + 9, _Y)
    p.rect(x + 3.5, y + 9, x + 8.5, y + 14, _Y)
    for i in range(3):
        p.rect(x + 2.5 + i * 2.8, y + 2, x + 4 + i * 2.8, y + 5, bg)
    return p.im


def _gear(ink, bg):
    """settings: a gear with eight teeth"""
    import math
    p = _Pen(bg)
    for i in range(8):
        a = i * math.pi / 4
        c, s = math.cos(a), math.sin(a)
        pts = [(18 + r * c - w * s, 18 + r * s + w * c) for r, w in ((9, 3.6), (15.5, 2.5), (15.5, -2.5), (9, -3.6))]
        p.d.polygon([(x * _K, y * _K) for x, y in pts], fill=ink)
    p.oval(6.5, 6.5, 29.5, 29.5, ink)
    p.oval(12.7, 12.7, 23.3, 23.3, bg)
    return p.im


def _all_tools(ink, bg):
    """all tools: four tiles, the last one tilted (four straight ones read as a window or a calendar)"""
    p = _Pen(bg)
    for x, y in ((4, 5), (4, 19), (18, 19)):
        p.rect(x, y, x + 12, y + 12, ink, 2.4)
    t = _Pen()
    t.rect(12.7, 12.7, 23.3, 23.3, ink, 2.2)
    p.im.alpha_composite(t.im.rotate(45, Image.BICUBIC, translate=(int(7.2 * _K), int(-7.2 * _K))))
    return p.im


def _shield(ink, bg):
    """administrator rights: a shield"""
    p = _Pen(bg)
    pts = [(18, 3), (31, 7.5), (31, 17), (28.5, 24), (24, 29.5), (18, 33), (12, 29.5), (7.5, 24), (5, 17), (5, 7.5)]
    p.d.polygon([(x * _K, y * _K) for x, y in pts], fill=ink)
    p.line((11.5, 18, 16.3, 23, 25, 13), 3.6, bg)
    return p.im


_SIGNS = {"shield": _shield, "settings": _gear, "tools": _all_tools}


def sign(name, size, ink, bg):
    """a one-colour sign for a button ("settings", "tools"), as a picture"""
    return _SIGNS[name](ink, bg).convert("RGB").resize((size, size), Image.LANCZOS)


def _volume():
    """a volume knob with a note on it: how loud songs are (owner's pick, 23 Dec 2026)"""
    bg = "#3730A3"
    p = _Pen(bg)
    cx, cy = 18, 19.5
    p.arc(cx - 16, cy - 16, cx + 16, cy + 16, 135, 405, 3.2, "#818CF8")
    p.arc(cx - 16, cy - 16, cx + 16, cy + 16, 135, 320, 3.2, "#5EEAD4")
    p.oval(cx - 11, cy - 11, cx + 11, cy + 11, _W)
    p.oval(10.8, 21.2, 17.6, 26.6, bg)
    p.line((16.5, 24, 16.5, 12), 2.3, bg)
    p.d.polygon([(x * _K, y * _K) for x, y in ((15.4, 11), (24, 13.4), (24, 18), (15.4, 15.6))], fill=bg)
    return p.im


def _camera_a():
    """a home camera on its foot: round head, big lens, small light"""
    bg = "#BE185D"
    p = _Pen(bg)
    p.rect(9, 29.5, 27, 33, _W, 1.7)
    p.rect(14.5, 24, 21.5, 31, _W)
    p.oval(5, 3, 31, 28, _W)
    p.oval(10.5, 8, 25.5, 23, bg)
    p.oval(14.3, 11.8, 21.7, 19.2, _W)
    p.oval(24.6, 20.2, 28, 23.6, _Y)
    return p.im


def _camera_b():
    """a camera on a wall arm, looking down"""
    bg = "#BE185D"
    p = _Pen(bg)
    p.rect(2.5, 18, 6, 33, _W, 1)
    p.line((5, 26, 15, 26, 17, 18), 3.2, _W)
    h = _Pen()
    h.rect(5, 8, 29, 20, _W, 3)
    h.rect(27, 5.8, 32.5, 22.2, _W, 1.6)
    h.oval(9, 11.6, 13.8, 16.4, _Y)
    p.im.alpha_composite(h.im.rotate(-18, Image.BICUBIC))
    return p.im


def _camera_c():
    """a home camera in front of a screen: watched on the computer"""
    bg = "#BE185D"
    p = _Pen(bg)
    p.frame(3, 5, 33, 26, 2.4, _W, bg)
    p.rect(9, 30, 27, 32.6, _W, 1.2)
    p.rect(16, 26, 20, 31, _W)
    p.oval(10.5, 8, 25.5, 23, _W)
    p.oval(14, 11.5, 22, 19.5, bg)
    p.oval(16.6, 14.1, 19.4, 16.9, _Y)
    return p.im


_camera = _camera_a                                      # the owner has not picked yet: A, B or C


_TOOL_ICONS = {"camera": _camera, "volume": _volume, "qr": _qr, "battery": _battery, "macropad": _macropad, "mouse": _mouse, "awake": _awake, "network": _network}
_DRAWN = {}                                              # (tool, size) -> picture, drawn once


def tool_picture(tool_id, size):
    """the icon as a picture, or None when the tool has none"""
    if tool_id not in _TOOL_ICONS:
        return None
    if (tool_id, size) not in _DRAWN:
        _DRAWN[tool_id, size] = _TOOL_ICONS[tool_id]().convert("RGB").resize((size, size), Image.LANCZOS)
    return _DRAWN[tool_id, size]


def tool_icon(tk, parent, tool_id, size, bg_outer):
    """a drawn icon for a tool (a font glyph looks different on every PC); None = no drawing, use the text badge"""
    im = tool_picture(tool_id, size)
    if im is None:
        return None
    from PIL import ImageTk
    big = Image.new("L", (size * 8, size * 8), 0)          # rounded corners, the same as on the web site
    ImageDraw.Draw(big).rounded_rectangle((0, 0, size * 8 - 1, size * 8 - 1), radius=size * 8 * 0.22, fill=255)
    im = Image.composite(im, Image.new("RGB", im.size, bg_outer), big.resize(im.size, Image.LANCZOS))
    photo = ImageTk.PhotoImage(im, master=parent)
    w = tk.Label(parent, image=photo, bg=bg_outer, bd=0, padx=0, pady=0, highlightthickness=0)
    w.photo = photo                                      # Tk shows nothing once Python forgets the picture
    return w


def save_site_icons(folder):
    """the same icons for the Tools web site (site/assets/tools/<tool>.png), so app and web never differ:
    run  python src/ohkey_icon.py <folder of the web repo>/site/assets/tools  after changing a tool icon"""
    import os
    os.makedirs(folder, exist_ok=True)
    for tool_id in _TOOL_ICONS:
        tool_picture(tool_id, 144).save(os.path.join(folder, tool_id + ".png"), optimize=True)


if __name__ == "__main__":
    import sys
    save_site_icons(sys.argv[1])
