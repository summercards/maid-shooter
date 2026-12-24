"""Numbered, fixed-camera enlarged details and a summary sheet for quick review."""

from brand import *
from story import *
import sys, csv, cv2

root = Path(sys.argv[1])
src = root / "final"
dest = D / "细节"
dest.mkdir(exist_ok=True)
R = P.parent / "Rev03/Review"


def render(name, t):
    return load(src / (name + f"_{t:03}.png"))


samples = {
    "Idle": [1, 10, 14, 28, 33, 37],
    "Fire": [1, 2, 3, 4, 6, 12],
    "Turn": [1, 18, 27, 29, 37, 55],
    "Settle": [1, 6, 12, 14, 21, 35],
}


def card(name):
    kind = name.split("_")[0]
    view = angle(name)
    shots = samples[kind]
    index = ids.index(name)
    bounds = {"L": (745, 27, 1513, 459), "B": (634, 0, 1402, 432), "R": (474, 32, 1242, 464)}[view]
    if kind == "Fire" and view == "L":
        bounds = (843, 26, 1611, 458)
    if kind == "Turn":
        bounds = (680, 5, 1448, 437) if view == "L" else (536, 5, 1304, 437)
    out = gradient(2360, 1150, (20, 25, 37), (42, 49, 65))
    dr = ImageDraw.Draw(out)
    cog(dr, 54, 56, 21)
    txt(dr, 99, 56, "AMBER", 39, paper, "heavy")
    txt(dr, 298, 56, titles[index + 3], 34, orange, "b")
    txt(dr, 2298, 56, name + "   /   24 FPS", 27, mute, "mono", "rm")
    dr.line((25, 101, 2335, 101), fill=line, width=2)
    for j, f in enumerate(shots):
        x = 16 + j % 3 * 778
        y = 121 + j // 3 * 500
        im = render(name, f).crop(bounds)
        tile = Image.new("RGB", im.size, (38, 46, 60))
        put(tile, im, 0, 0)
        out.paste(tile, (x, y))
        txt(dr, x + 22, y + 460, "F%02d" % f, 26, teal if f in (1, clips[name]) else orange, "mono")
        titleset = {
            "Idle": ["基准", "吸气", "发梢跟随", "下沉", "衣摆跟随", "接首帧"],
            "Fire": ["基准", "预备", "特效出现", "反应峰值", "衣料回弹", "接首帧"],
            "Settle": ["到位", "冲出", "回正途中", "衣摆跟随", "二次回弹", "收稳"],
            "Turn": ["起点", "换重心", "换角前段", "换角后段", "落脚", "终点"],
        }
        txt(dr, x + 741, y + 460, titleset[kind][j], 24, paper, "b", "rm")
    out.save(dest / (name + ".jpg"), quality=95, subsampling=0)


def binding():
    page = gradient(2400, 1440, (21, 26, 39), (42, 49, 67))
    d = ImageDraw.Draw(page)
    cog(d, 58, 57, 22)
    txt(d, 100, 57, "AMBER", 42, paper, "heavy")
    txt(d, 321, 57, "极值与归位", 35, orange, "b")
    txt(d, 2350, 57, "R03    /    3 × 73 F", 26, mute, "mono", "rm")
    for i, v in enumerate("LBR"):
        for j, (f, desc) in enumerate(
            zip(
                [1, 7, 19, 31, 43, 55, 67, 73],
                ["定姿", "抬臂", "屈膝", "侧移", "转头", "衣摆与包", "发束", "归位"],
            )
        ):
            x = j * 296 + 16
            y = 130 + i * 424
            im = load(root / "bind" / f"{v}{f:03}.png")
            l = 595 if v == "L" else 479 if v == "B" else 413
            card = im.crop((l, 0, l + 938, 941)).resize((293, 294), Image.Resampling.LANCZOS)
            put(page, card, x, y + 29)
            txt(d, x + 16, y + 361, angles[v] + " · " + desc, 22, teal if j in (0, 7) else paper, "b")
            txt(d, x + 277, y + 361, "F%02d" % f, 20, orange, "mono", "rm")
        d.line((35, y + 401, 2365, y + 401), fill=line, width=2)
    page.save(D / "R03_绑定复核.jpg", quality=93, subsampling=0)


def cover():
    page = gradient(2220, 1020, (19, 24, 35), (40, 46, 63))
    d = ImageDraw.Draw(page)
    cog(d, 59, 56, 25)
    txt(d, 109, 56, "AMBER", 46, paper, "heavy")
    txt(d, 345, 56, "琥珀", 34, paper, "b")
    txt(d, 2174, 56, "第二阶段    /    十段动作     327 F   ·   24 FPS", 27, mute, "b", "rm")
    d.line((35, 113, 2185, 113), fill=line, width=2)
    for j, (name, t, xx, w, desc) in enumerate(
        [
            ("Fire_Left", 3, 581, 1025, "左视攻击"),
            ("Idle_Back", 10, 457, 1025, "正背待机"),
            ("Settle_Right", 6, 412, 1025, "右侧回摆"),
        ]
    ):
        x = 740 * j
        im = render(name, t).crop((xx, 0, xx + w, 941))
        put(page, fit(im, 740, 735), x, 214)
        txt(d, x + 40, 163, desc, 28, paper, "b")
        txt(d, x + 700, 163, "F%02d" % t, 23, orange, "mono", "rm")
        txt(d, x + 40, 953, name, 24, teal, "mono")
        if j > 0:
            d.line((x, 147, x, 972), fill=line, width=1)
    page.save(D / "琥珀_动作选帧.jpg", quality=94, subsampling=0)


for name in ids:
    card(name)
binding()
cover()
