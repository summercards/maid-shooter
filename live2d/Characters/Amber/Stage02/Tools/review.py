"""Build a 24 fps proof from actual camera renders, with references adjacent in a fixed crop."""

from brand import *
from story import *
from pathlib import Path
import sys, subprocess, functools

W, H = 1920, 1080
video = D / "Amber_第二阶段_绑定与十段动作.mp4"
root = Path(sys.argv[1])
frames = root / "final"
bind = root / "bind"
OLD = P.parent / "Rev03/Review"


def prooffile(name, n):
    if name.startswith("Probe_"):
        return bind / f"{name[-1]}{n:03}.png"
    if name.startswith("Still_"):
        return OLD / f"Amber_{name[-1]}.png"
    if name.startswith("Design_"):
        return S / (name[-1] + ".png")
    return frames / (name + f"_{n:03}.png")


@functools.lru_cache(maxsize=60)
def body(name, n=1):
    rgba = load(prooffile(name, n))
    assert rgba.size == (1672, 941)
    # Identical proof-window bounds throughout the film. The full camera output
    # remains in the 1672 x 941 verification path.
    return rgba.crop((454, 0, 1604, 941)).resize((908, 743), Image.Resampling.LANCZOS)


def stamp(d, x, y, v, col):
    d.ellipse((x - 5, y - 5, x + 5, y + 5), fill=col)
    txt(d, x + 18, y, v, 24, col, "b")


def canvas(i):
    im = gradient(W, H, (19, 24, 35), (30, 36, 50))
    d = ImageDraw.Draw(im)
    cog(d, 66, 58, 24)
    txt(d, 109, 58, "AMBER", 44, paper, "heavy")
    txt(d, 299, 58, "琥珀", 29, paper, "b")
    d.line((395, 36, 395, 79), fill=line, width=2)
    txt(d, 427, 58, "第二阶段", 25, orange, "b")
    txt(d, 609, 58, titles[i], 34, paper, "b")
    txt(d, 1676, 57, stages[i], 22, mute, "b", "rm")
    txt(d, 1874, 57, "%02d / 17" % (i + 1), 23, paper, "mono", "rm")
    d.line((42, 110, 1878, 110), fill=line, width=2)
    for x in (37, 975):
        tile = gradient(908, 743, (28, 34, 48), (41, 49, 64))
        ti = ImageDraw.Draw(tile)
        for k in (15, 178, 339, 501, 664, 730):
            for a, b in ((12, 30), (878, 896)):
                ti.line((a, k, b, k), fill="#525c70", width=2)
        for a in (12, 878):
            ti.line((a, 705, a + 18, 705), fill="#8491a8", width=2)
        im.paste(tile, (x, 179))
    d.line((960, 130, 960, 923), fill=line, width=1)
    txt(d, 43, 962, outline[i], 26, paper, "b")
    txt(
        d,
        43,
        1019,
        "R03   /   " + ("三姿定稿与绑定实测" if i < 3 else "新作，左栏为已验定姿，无旧动作"),
        22,
        mute,
        "c",
    )
    txt(d, 1875, 1019, "24 FPS", 22, mute, "mono", "rm")
    return im


def compose(i, f, base):
    v, n, frame, tag = entry(i, f)
    im = base.copy()
    d = ImageDraw.Draw(im)
    left = "Design_" + v if i < 3 else "Still_" + v
    ref = ("定稿　·　" if i < 3 else "锚点　·　") + angles[v]
    stamp(d, 53, 146, ref, mute)
    txt(
        d,
        921,
        146,
        ("原画拼合" if v != "B" else "依据两侧推定") if i < 3 else "R03   /   APPROVED",
        20,
        mute,
        "c" if i < 3 else "mono",
        "rm",
    )
    if i < 3:
        stamp(d, 995, 146, "实渲　·　" + angles[v], orange)
        label = "R03    /    关节复核"
    else:
        stamp(d, 995, 146, "动作实渲", orange)
        label = n
    txt(d, 1254 if i < 3 else 1183, 146, label, 23, paper, "mono" if i >= 3 else "b")
    txt(d, 1863, 146, tag, 23, teal, "b", "rm")
    for x, thumb in ((37, body(left)), (975, body(n, frame))):
        put(im, thumb, x, 179)
    total = 73 if i < 3 else clips[n]
    display = frame if i >= 3 or n.startswith("Probe") else 1 if f < 19 else 73
    txt(d, 978, 962, "F%02d" % display, 31, orange, "mono")
    txt(d, 1065, 962, "/ %02d" % total, 22, mute, "mono")
    if i >= 3 and n.startswith("Fire") and frame in (3, 4):
        txt(d, 1165, 962, "FX", 23, orange, "heavy")
    bar = 1229
    last = 1860
    yy = 961
    d.rounded_rectangle((bar, yy - 2, last, yy + 2), radius=2, fill="#4b566b")

    def px(q):
        return round(bar + (q - 1) / (total - 1) * (last - bar))

    xx = px(display)
    d.rounded_rectangle((bar, yy - 2, max(bar + 2, xx), yy + 2), radius=2, fill=orange)
    ticks = (
        [7, 19, 31, 43, 55, 67]
        if i < 3
        else [3, 4]
        if n.startswith("Fire")
        else [10, 28]
        if n.startswith("Idle")
        else [6, 14, 21]
        if n.startswith("Settle")
        else [1, 28, 55]
    )
    for tick in ticks:
        d.line((px(tick), yy - 7, px(tick), yy + 7), fill=teal, width=2)
    d.ellipse((xx - 6, yy - 6, xx + 6, yy + 6), fill=paper)
    txt(d, 979, 1019, "组合预览" if i >= 13 else "绑定测试" if i < 3 else "独立源文件", 22, mute, "c")
    txt(d, 1218, 1019, tc(i * 120 + f), 21, mute, "mono")
    for k in range(17):
        x = 42 + k * 108
        d.rectangle((x, 1056, x + 102, 1060), fill=orange if k < i else "#465064")
        if k == i:
            d.rectangle((x, 1056, x + round(102 * (f + 1) / 120), 1060), fill=orange)
    return im


def encode():
    catalog()
    fmeta = root / "chapters.ffmeta"
    fmeta.write_text(
        ";FFMETADATA1\ntitle=琥珀 Amber | 第二阶段 · 绑定与十段动作\n"
        + "".join(
            f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={i * 5000}\nEND={(i + 1) * 5000}\ntitle={i + 1:02d} {title}\n"
            for i, title in enumerate(titles)
        )
    )
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-s",
        "1920x1080",
        "-pix_fmt",
        "rgb24",
        "-r",
        "24",
        "-i",
        "-",
        "-i",
        str(fmeta),
        "-map",
        "0:v:0",
        "-map_metadata",
        "1",
        "-map_chapters",
        "1",
        "-c:v",
        "libx264",
        "-threads",
        "4",
        "-preset",
        "veryfast",
        "-crf",
        "15",
        "-pix_fmt",
        "yuv420p",
        "-g",
        "60",
        "-keyint_min",
        "60",
        "-sc_threshold",
        "0",
        "-movflags",
        "+faststart",
        "-an",
        str(video),
    ]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i, title in enumerate(titles):
        print(i + 1, title, flush=True)
        base = canvas(i)
        for f in range(120):
            pr.stdin.write(compose(i, f, base).tobytes())
    pr.stdin.close()
    assert pr.wait() == 0
    for j, n in enumerate(ids):
        dest = D / (n + "_5s.mp4")
        subprocess.run(
            [
                "ffmpeg",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                str(15 + j * 5),
                "-i",
                str(video),
                "-map",
                "0:v:0",
                "-map_chapters",
                "-1",
                "-map_metadata",
                "-1",
                "-frames:v",
                "120",
                "-an",
                "-c:v",
                "copy",
                "-movflags",
                "+faststart",
                str(dest),
            ],
            check=True,
        )


if __name__ == "__main__":
    if "--test" in sys.argv:
        for i, f in [(0, 48), (3, 28), (6, 26), (10, 30), (16, 33)]:
            im = compose(i, f, canvas(i))
            im.resize((960, 540), Image.Resampling.LANCZOS).save(root / f"draft_{i}.jpg", quality=93)
    else:
        encode()
