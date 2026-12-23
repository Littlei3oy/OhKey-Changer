"""docs/media/eight-languages.gif: the recordings of tests/screenshots.py one after another, with the name of each language on top.
GitHub shows no buttons, so the picture changes the language by itself.   python tests/readme_demo.py <folder with demo*.gif>"""
import html
import os
import subprocess
import sys
import tempfile

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = sys.argv[1]
CHROME = os.environ.get("CHROME", "google-chrome")
LANGS = [("demo.gif", "ไทย", "l;ylfu", "สวัสดี", "while you type"), ("demo-ru.gif", "Русский", "ghbdtn", "привет", "on Space"),
         ("demo-uk.gif", "Українська", "ghbdsn", "привіт", "on Space"), ("demo-ar.gif", "العربية", "lvpfh", "مرحبا", "on Space"),
         ("demo-he.gif", "עברית", "akuo", "שלום", "on Space"), ("demo-zh.gif", "中文", "nihao", "你好", "press Shift+Backspace"),
         ("demo-ja.gif", "日本語", "konnichiha", "こんにちは", "press Shift+Backspace"),
         ("demo-ko.gif", "한국어", "dkssud", "안녕", "press Shift+Backspace")]
HEAD = 92


def head(active, w):
    pills = "".join('<b class="%s">%s</b>' % ("on" if i == active else "", x[1]) for i, x in enumerate(LANGS))
    page = """<meta charset=utf-8><style>*{box-sizing:border-box}body{margin:0;width:%dpx;height:%dpx;background:#fff;
    font:15px 'DejaVu Sans',Loma,'Noto Sans CJK SC',sans-serif;color:#0F172A;padding:8px 10px}div{display:flex;gap:5px;align-items:center}
    b{font-weight:400;line-height:18px;font-size:14px;padding:5px 10px;border:1px solid #CBD5E1;border-radius:99px;color:#334155}
    b.on{background:#0F766E;border-color:#0F766E;color:#fff}p{margin:12px 4px 0;color:#475569}
    code{font:15px 'DejaVu Sans Mono',monospace;color:#B91C1C}i{font-style:normal;color:#0F766E;font-size:16px}</style>
    <div>%s</div><p>Typed <code>%s</code> &nbsp;&rarr;&nbsp; <i><bdi>%s</bdi></i> &nbsp; <small>(%s)</small></p>""" % (
        w, HEAD, pills, html.escape(LANGS[active][2]), LANGS[active][3], LANGS[active][4])
    with tempfile.TemporaryDirectory() as d:
        with open(d + "/p.html", "w", encoding="utf-8") as f:
            f.write(page)
        subprocess.run([CHROME, "--headless", "--no-sandbox", "--hide-scrollbars", "--window-size=%d,%d" % (w, HEAD),
                        "--screenshot=" + d + "/p.png", "file://" + d + "/p.html"], check=True, capture_output=True)
        return Image.open(d + "/p.png").convert("RGB").crop((0, 0, w, HEAD))


frames, times = [], []
for i, (name, *_x) in enumerate(LANGS):
    im = Image.open(os.path.join(SRC, name))
    top = head(i, im.width)
    fs, ds = [], []
    for k in range(im.n_frames):
        im.seek(k)
        d = im.info["duration"]
        fs.append(im.convert("RGB").copy())
        ds.append(min(d, 600))                      # long waits are cut short
    ds[-1] = 1200
    ds[0] = min(ds[0], 400)
    for f, d in zip(fs, ds):
        c = Image.new("RGB", (im.width, HEAD + im.height), "white")
        c.paste(top, (0, 0))
        c.paste(f, (0, HEAD))
        frames.append(c)
        times.append(d)
key = Image.new("RGB", (frames[0].width, frames[0].height * len(LANGS)))
at = 0
for i in range(len(LANGS)):
    key.paste(frames[min(len(frames) - 1, int((i + 0.7) * len(frames) / len(LANGS)))], (0, i * frames[0].height))
pal = key.quantize(128)
q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
out = os.path.join(ROOT, "docs", "media", "eight-languages.gif")
q[0].save(out, save_all=True, append_images=q[1:], duration=times, loop=0, optimize=True)
print(out, frames[0].size, len(frames), "frames", sum(times) / 1000, "s", os.path.getsize(out) // 1024, "KB")
