from pathlib import Path
from PIL import Image, ImageFont, ImageDraw, ImageOps
import functools, math, json
import numpy as np

P = Path(__file__).resolve().parents[1]
S = P / "Source"
A = P / "Art"
D = P / "Review"
C = D / "Checks"
T = P / "Textures"
ink = "#151924"
paper = "#f4f0e8"
mute = "#aab3c1"
orange = "#ff9b3c"
teal = "#73dfd3"
line = "#424859"
surface = "#222837"
names = {"L": "左视", "B": "正背", "R": "右视"}
labels = {"L": "LEFT", "B": "BACK", "R": "RIGHT"}
pts = json.load(open(S / "anchors.json"))


def load(p):
    return Image.open(p).convert("RGBA")


@functools.lru_cache(None)
def font(sz, kind="c"):
    f, idx = {
        "c": ("Hiragino Sans GB.ttc", 0),
        "b": ("Hiragino Sans GB.ttc", 2),
        "en": ("Avenir Next.ttc", 0),
        "mono": ("Menlo.ttc", 0),
        "din": ("Supplemental/DIN Alternate Bold.ttf", 0),
        "heavy": ("Avenir Next.ttc", 8),
    }[kind]
    return ImageFont.truetype("/System/Library/Fonts/" + f, sz, index=idx)


def txt(d, x, y, s, size=24, color=paper, kind="c", align="lm", outline=0):
    d.text(
        (x, y), s, fill=color, font=font(size, kind), anchor=align, stroke_width=outline, stroke_fill=ink
    )


def put(bg, im, x, y):
    if im.mode == "RGBA":
        bg.paste(im, (round(x), round(y)), im.getchannel("A"))
    else:
        bg.paste(im, (round(x), round(y)))


def fit(a, w, h, q=Image.Resampling.LANCZOS):
    scale = min(w / a.width, h / a.height)
    return a.resize((round(a.width * scale), round(a.height * scale)), q)


def plot(a, im, box):
    x, y, w, h = box
    z = fit(im, w, h)
    put(a, z, x + (w - z.width) / 2, y + (h - z.height) / 2)


def cog(d, x, y, r):
    poly = []
    for i in range(10):
        for f, k in [(0, 0.812), (0.16, 0.815), (0.22, 1), (0.65, 1), (0.71, 0.815)]:
            t = (i + f) * math.tau / 10
            poly.append((x + r * k * math.cos(t), y + r * k * math.sin(t)))
    d.polygon(poly, fill=orange)
    d.ellipse((x - r * 0.52, y - r * 0.52, x + r * 0.52, y + r * 0.52), fill=ink)
    d.ellipse((x - r * 0.27, y - r * 0.27, x + r * 0.27, y + r * 0.27), fill=orange)


def gradient(w, h, t, b):
    c = np.linspace(t, b, h, dtype=np.uint8)
    return Image.fromarray(np.tile(c[:, None, :], (1, w, 1)))
