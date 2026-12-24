"""Generate annotated review films from actual EEVEE samples and decode each completed MP4."""

import csv
import functools
import json
import subprocess
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

P = Path(__file__).resolve().parents[1]
D = P / "Review"
C = D / "Checks"
cache = Path(sys.argv[1])
clips = {
    "Idle_Left": 37,
    "Idle_Back": 37,
    "Idle_Right": 37,
    "Fire_Left": 12,
    "Fire_Back": 12,
    "Fire_Right": 12,
    "Turn_Left_Back": 55,
    "Turn_Back_Right": 55,
    "Settle_Left": 35,
    "Settle_Right": 35,
}
fps = 24
W, H = 1280, 720
ink = "#f6effb"
accent = "#e9a2c6"
muted = "#c1b6cc"
bg = "#1d1b27"
panel = "#31303b"


@functools.lru_cache()
def font(size):
    return ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", size)


def write(draw, xy, text, size=21, c=ink):
    draw.text(xy, text, fill=c, font=font(size))


def lay(im, box, color):
    d = ImageDraw.Draw(im)
    d.rectangle(box, fill=color)


def put(img, src, rect):
    x, y, x1, y1 = rect
    w = x1 - x
    h = y1 - y
    k = min(w / src.width, h / src.height)
    tile = src.resize(
        (int(src.width * k), int(src.height * k)), Image.Resampling.LANCZOS
    )
    pt = (x + (w - tile.width) // 2, y + (h - tile.height) // 2)
    img.paste(tile, pt, tile if tile.mode == "RGBA" else None)


@functools.lru_cache(maxsize=100)
def frame(path):
    with Image.open(path) as im:
        return im.convert("RGBA")


def encoder(path):
    return subprocess.Popen(
        [
            "ffmpeg",
            "-nostdin",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1280x720",
            "-r",
            "24",
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-threads",
            "2",
            "-preset",
            "veryfast",
            "-crf",
            "17",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(path),
        ],
        stdin=subprocess.PIPE,
    )


def verify(path, n):
    cap = cv2.VideoCapture(str(path))
    count = 0
    rate = cap.get(cv2.CAP_PROP_FPS)
    while cap.grab():
        count += 1
    cap.release()
    assert count == n and abs(rate - 24) < 1e-4, (path, count, rate)
    return dict(file=path.name, decoded_frames=count, fps=rate, seconds=count / rate)


def base(title, detail):
    im = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(im)
    write(d, (24, 8), "ROSALIA    /    罗莎莉娅", 18, accent)
    write(d, (24, 34), title, 29)
    write(d, (823, 30), detail, 20, muted)
    d.line((24, 85, 1256, 85), fill="#54475a", width=2)
    return im


def light_video():
    path = D / "Rosalia_三姿法线同轨对照_30s.mp4"
    p = encoder(path)
    diffs = []
    for vi, v in enumerate("LBR"):
        vn = {"L": "左视", "B": "正背", "R": "右视"}[v]
        for f in range(1, 241):
            a = frame(cache / "light" / f"{v}_off_{f:03d}.jpg")
            b = frame(cache / "light" / f"{v}_on_{f:03d}.jpg")
            b0 = np.array(a)[:, :, :3].astype("int16")
            b1 = np.array(b)[:, :, :3].astype("int16")
            diff = np.abs(b0 - b1)
            diffs.append((v, f, float(diff.mean()), float(diff.max())))
            color = "暖光" if (f - 1) // 60 in (0, 2) else "冷光"
            typ = "方向光" if f <= 120 else "点光"
            im = base(
                "法线关闭 / 开启",
                f"{vn}    ·    {color}    ·    {typ}    ·    F{f:03d}",
            )
            d = ImageDraw.Draw(im)
            for i, (img, title) in enumerate([(a, "平坦法线"), (b, "角色法线")]):
                x = 24 + i * 620
                lay(im, (x, 102, x + 611, 620), panel)
                put(im, img, (x + 5, 135, x + 426, 610))
                write(d, (x + 12, 105), title, 20, accent)
                # The identical two source-pixel boxes on both passes isolate shoulder and hem seams.
                rois = {
                    "L": [(359, 142, 505, 260), (219, 245, 373, 343)],
                    "B": [(337, 106, 463, 212), (227, 232, 390, 338)],
                    "R": [(210, 133, 343, 238), (288, 258, 457, 376)],
                }[v]
                for j, roi in enumerate(rois):
                    yy = 146 + j * 214
                    write(d, (x + 431, yy), ["肩臂接口", "裙下边缘"][j], 17, muted)
                    put(im, img.crop(roi), (x + 425, yy + 31, x + 604, yy + 180))
            write(d, (24, 650), "同一姿势、灯轨与曝光。左图强度 0，右图强度 0.95。", 22)
            write(d, (1104, 653), f"{vi * 10 + (f - 1) // 24:02d}s / 30s", 17, muted)
            p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    with (C / "法线同轨像素.csv").open("w", encoding="utf-8-sig", newline="") as h:
        wr = csv.writer(h)
        wr.writerow(["视角", "本地灯轨帧", "全图RGB平均差8bit", "最大通道差8bit"])
        wr.writerows(diffs)
    assert len(diffs) == 720 and all(
        max(x[2] for x in diffs if x[0] == v) > 0.2 for v in "LBR"
    )
    return verify(path, 720)


def evaluate_visual(a, b):
    a = np.asarray(a, dtype="int16")
    b = np.asarray(b, dtype="int16")
    # Values from zero-alpha texels never reach the screen.
    vis = (a[:, :, 3] > 127) | (b[:, :, 3] > 127)
    d = np.abs(a - b)
    return (
        float(d[vis, :3].mean()),
        int(d[vis, :3].max()),
        int((np.abs(a[:, :, 3] - b[:, :, 3]) > 8).sum()),
    )


def clip_video(clip, n):
    obs = json.loads((C / f"{clip}.json").read_text())
    rows = obs["values"]
    assert len(rows) == n
    pth = D / (clip + "_5s.mp4")
    p = encoder(pth)
    visual = []
    samples = []
    for j in range(1, n + 1):
        a = frame(cache / "src" / f"{clip}_{j:03d}.png")
        b = frame(cache / "ret" / f"{clip}_{j:03d}.png")
        visual.append((clip, j, *evaluate_visual(a, b)))
        k = a.width / 1672
        crop = tuple(round(val * k) for val in (445, 8, 1595, 940))
        samples.append((a.crop(crop), b.crop(crop)))
    for j in range(120):
        if clip.startswith(("Idle", "Fire")):
            f = j % n + 1
            play = "循环"
        elif clip.startswith("Turn"):
            f = j + 1 if j < n else 2 * n - j if j < 2 * n else 1
            play = "正放" if j < n else "反放" if j < 2 * n else "首帧停留"
        else:
            f = min(n, j + 1)
            play = "单次播放" if j < n else "末帧停留"
        im = base(clip, f"源动作 / FBX    ·    {play}    ·    F{f:03d}")
        d = ImageDraw.Draw(im)
        a, b = samples[f - 1]
        for i, (img, label) in enumerate(((a, "源动作"), (b, "迁移副本 · FBX 回挂"))):
            x = 24 + 620 * i
            lay(im, (x, 102, x + 611, 629), panel)
            write(d, (x + 12, 110), label, 21, accent)
            put(im, img, (x + 5, 145, x + 607, 624))
        _, _, v, parts, vs, e, db, ks, flash, case = rows[f - 1]
        write(
            d,
            (24, 649),
            f"可见面片 {parts}    ·    顶点 {vs}    ·    同帧最大几何误差 {e:.2e} BU",
            21,
        )
        write(d, (953, 652), f"24 fps    /    {f:02d}–{n:02d}    /    5 s", 18, muted)
        p.stdin.write(im.tobytes())
    p.stdin.close()
    assert p.wait() == 0
    return verify(pth, 120), visual


def concat():
    paths = [D / (n + "_5s.mp4") for n in clips]
    playlist = cache / "clips.txt"
    playlist.write_text("".join("file '" + str(p) + "'\n" for p in paths))
    path = D / "Rosalia_十段回挂对照_50s.mp4"
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-y",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(playlist),
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(path),
        ],
        check=True,
    )
    return verify(path, 1200)


if __name__ == "__main__":
    if sys.argv[2] == "light":
        report = light_video()
        (C / "法线视频.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2)
        )
        print(report)
    else:
        track = []
        allrows = []
        visual = []
        selected = set(sys.argv[3:]) or set(clips)
        if unknown := selected.difference(clips):
            raise ValueError(f"Unknown clips: {sorted(unknown)}")
        prior = {}
        if selected != set(clips):
            with (C / "回挂逐帧实渲.csv").open(
                encoding="utf-8-sig", newline=""
            ) as handle:
                table = csv.reader(handle)
                next(table)
                for row in table:
                    prior.setdefault(row[0], []).append(row)
        for clip, n in clips.items():
            if clip in selected:
                r, vi = clip_video(clip, n)
            else:
                r = verify(D / (clip + "_5s.mp4"), 120)
                vi = prior[clip]
                assert len(vi) == n
            track.append(r)
            visual.extend(vi)
            obs = json.loads((C / f"{clip}.json").read_text())
            allrows += obs["values"]
            print("video", clip, flush=True)
        track.append(concat())
        for filename, title, rows in [
            ("回挂逐帧几何.csv", obs["columns"], allrows),
            (
                "回挂逐帧实渲.csv",
                [
                    "动作",
                    "本地帧",
                    "可见区RGB平均差",
                    "可见区RGB最大差",
                    "Alpha差异超过8像素数",
                ],
                visual,
            ),
        ]:
            with (C / filename).open("w", encoding="utf-8-sig", newline="") as f:
                w = csv.writer(f)
                w.writerow(title)
                w.writerows(rows)
        (C / "回挂视频.json").write_text(
            json.dumps(track, indent=2, ensure_ascii=False)
        )
