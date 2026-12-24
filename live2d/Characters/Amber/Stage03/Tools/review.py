"""Pair native camera images for review. Never transform one performance into the other."""

from brand import *
from motion import clips
from encode import begin, verify
import sys, subprocess, cv2, csv, math

cv2.setNumThreads(1)
root = Path(sys.argv[1])
dest = D / "Frames"
titles = [
    "左侧待机",
    "正背待机",
    "右侧待机",
    "左侧攻击",
    "正背攻击",
    "右侧攻击",
    "左侧转正背",
    "正背转右侧",
    "左侧回摆",
    "右侧回摆",
]


def panel(title, code, head1, head2):
    im = gradient(1920, 1080, (15, 21, 31), (28, 37, 51))
    d = ImageDraw.Draw(im)
    cog(d, 63, 55, 21)
    txt(d, 106, 56, "AMBER", 39, paper, "heavy")
    d.line((309, 34, 309, 78), line, 2)
    txt(d, 349, 57, title, 37, paper, "b")
    txt(d, 1876, 57, code, 25, mute, "mono", "rm")
    for x, label, color in [(40, head1, orange), (975, head2, teal)]:
        d.rounded_rectangle((x, 110, x + 905, 982), radius=16, fill="#273343")
        d.line((x + 21, 111, x + 884, 111), color, 3)
        txt(d, x + 24, 149, label, 26, color, "b")
        d.line((x + 20, 181, x + 885, 181), "#394658", 2)
        d.line((x + 36, 958, x + 869, 958), "#455263", 2)
    return im


def frame(im, num, end, tag, extra, progress):
    d = ImageDraw.Draw(im)
    txt(d, 42, 1026, f"F {num:03d} / {end:03d}", 25, paper, "mono")
    txt(d, 321, 1026, tag, 25, mute, "b")
    txt(d, 1876, 1026, extra, 24, paper, "b", "rm")
    d.line((42, 1062, 1878, 1062), line, 4)
    d.line((42, 1062, 42 + round(1836 * progress), 1062), orange, 4)


def finish(proc):
    proc.stdin.close()
    assert proc.wait() == 0


def metrics(a, b):
    A = np.array(a)
    B = np.array(b)
    ma = A[:, :, 3] >= 128
    mb = B[:, :, 3] >= 128
    mask = ma | mb
    aa = A[mask].astype("f")
    bb = B[mask].astype("f")
    diff = np.abs(aa[:, :3] * aa[:, 3:] / 255 - bb[:, :3] * bb[:, 3:] / 255)
    return [int(mask.sum()), int((ma ^ mb).sum()), float(diff.mean()), float(diff.max())]


def picture(mode, name, f):
    with Image.open(root / mode / f"{name}_{f:03d}.png") as z:
        return z.convert("RGBA")


def action():
    table = []
    video = {}
    seq = []
    board = gradient(2240, 1570, (15, 21, 31), (34, 41, 56))
    for k, (name, end) in enumerate(clips.items()):
        movie = D / (name + "_5s.mp4")
        seq.append(movie)
        base = panel(
            titles[k],
            f"{k + 1:02d} / 10      {name}      24 FPS",
            "BLENDER    /    动作源",
            "FBX    /    回挂母版",
        )
        d = ImageDraw.Draw(base)
        for x, caption in [(920, "SOURCE"), (1856, "RETURN")]:
            txt(d, x, 150, caption, 21, mute, "mono", "rm")
        centre = 1040 if name.endswith("Left") else 897 if name.endswith("Right") else 988
        if name == "Fire_Left":
            centre = 1110
        if name == "Fire_Right":
            centre = 859
        if name.startswith("Turn"):
            centre = 1000 if name.endswith("Back") else 952
        crop = (centre - 530, 4, centre + 530, 938)
        temp = root / "checks" / name
        temp.mkdir(exist_ok=True)
        key = (
            29
            if name.startswith("Idle")
            else 3
            if name.startswith("Fire")
            else 28
            if name.startswith("Turn")
            else 8
        )
        for j in range(1, end + 1):
            a, b = [picture(q, name, j) for q in ["src", "ret"]]
            m = metrics(a, b)
            assert m[1] < 150 and m[2] < 0.3, (name, j, m)
            table.append([name, j, *m])
            im = base.copy()
            for x, z in [(40, a), (975, b)]:
                left, top, right, bot = z.getbbox()
                assert left >= crop[0] and right <= crop[2] and top >= 4 and bot <= 938, (
                    name,
                    j,
                    z.getbbox(),
                    crop,
                )
                plot(im, z.crop(crop), (x + 9, 185, 887, 790))
            if j == key:
                still = im.copy()
                frame(still, j, end, "同机位实渲", name, j / end)
                still.save(dest / (name + ".jpg"), quality=96, subsampling=0)
                ox = k % 5 * 448
                oy = k // 5 * 775
                plot(board, b.crop(crop), (ox, oy + 85, 448, 625))
                t = ImageDraw.Draw(board)
                txt(t, ox + 20, oy + 52, titles[k], 29, teal, "b")
                txt(t, ox + 20, oy + 718, name, 22, paper, "mono")
                txt(t, ox + 427, oy + 718, f"F{j:02}", 21, orange, "mono", "rm")
                t.line((ox + 20, oy + 756, ox + 428, oy + 756), line, 2)
            im.save(temp / f"{j:03}.png", compress_level=1)
        proc = begin(movie)
        for i in range(120):
            j = i % end + 1
            tag = "原速循环"
            if name.startswith("Turn"):
                j = i + 1 if i < end else end * 2 - i if i < end * 2 else 1
                tag = "原速正放" if i < end else "原速反放" if i < end * 2 else "首帧停留"
            if name.startswith("Settle"):
                j = min(i % 40 + 1, end)
                tag = "原速回摆" if i % 40 < end else "末帧停留"
            with Image.open(temp / f"{j:03}.png") as buf:
                im = buf.convert("RGB")
            frame(im, j, end, tag, "同机位   /   同帧   /   同光照", (i + 1) / 120)
            proc.stdin.write(im.tobytes())
        finish(proc)
        video[movie.name] = verify(movie, 120)
        print("PASS", name, max(q[3] for q in table), max(q[4] for q in table), flush=True)
    board.save(D / "十段关键帧.jpg", quality=95, subsampling=0)
    with (C / "逐帧画面对照.csv").open("w", encoding="utf-8-sig", newline="") as h:
        w = csv.writer(h)
        w.writerow(
            ["动作", "帧", "前景像素", "轮廓异或像素", "预乘RGB平均绝对差_255", "单通道最大差_255"]
        )
        w.writerows(table)
    album = D / "Amber_十段回挂对照_50s.mp4"
    playlist = root / "actionlist.txt"
    playlist.write_text("".join("file '" + str(p) + "'\n" for p in seq))
    meta = root / "chapters.txt"
    meta.write_text(
        ";FFMETADATA1\n"
        + "".join(
            f"[CHAPTER]\nTIMEBASE=1/1000\nSTART={5000 * j}\nEND={5000 * (j + 1)}\ntitle={t}\n"
            for j, t in enumerate(titles)
        )
    )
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
            "-i",
            str(meta),
            "-map",
            "0:v",
            "-map_metadata",
            "1",
            "-map_chapters",
            "1",
            "-c",
            "copy",
            "-movflags",
            "+faststart",
            str(album),
        ],
        check=True,
    )
    video[album.name] = verify(album, 1200)
    (C / "动作解码.json").write_text(json.dumps(video, indent=2, ensure_ascii=False))
    print("ALBUM", len(table), flush=True)


def light():
    movie = D / "Amber_三姿法线同轨对照_30s.mp4"
    proc = begin(movie)
    rows = []
    for vi, v in enumerate("LBR"):
        base = panel(
            names[v] + "   /   法线与光照",
            f"0{vi + 1} / 03      IDLE   F01      24 FPS",
            "法线关闭    /    平面",
            "法线开启    /    切线空间",
        )
        for f in range(1, 241):
            stage = (f - 1) // 60
            label = ["暖光  ·  横向扫光", "冷光  ·  纵向扫光", "暖光  ·  局部点光", "冷光  ·  局部点光"][
                stage
            ]
            full = [picture("lights", v + "_" + mode, f) for mode in ("off", "on")]
            m = metrics(*full)
            assert m[1] == 0 and m[2] > 0.01, (v, f, m)
            rows.append([v, f, label, *m])
            im = base.copy()
            d = ImageDraw.Draw(im)
            box = (0, 0, 900, 940)
            if stage >= 2:
                cx, cy = {"L": (475, 273), "B": (450, 234), "R": (420, 279)}[v]
                box = (cx - 295, cy - 215, cx + 295, cy + 215)
            for x, pic in zip((40, 975), full):
                txt(d, x + 877, 149, "FULL" if stage < 2 else "DETAIL", 22, mute, "mono", "rm")
                plot(im, pic.crop(box), (x + 10, 186, 885, 787))
            frame(im, f, 240, label, "同姿势   /   同灯轨   /   同曝光", (vi * 240 + f) / 720)
            if f in (16, 77, 144, 224):
                im.save(dest / f"{v}_光照_{f:03}.jpg", quality=96, subsampling=0)
            proc.stdin.write(im.tobytes())
        print("LIGHT", v, flush=True)
    finish(proc)
    with (C / "光照响应.csv").open("w", encoding="utf-8-sig", newline="") as h:
        w = csv.writer(h)
        w.writerow(
            [
                "视角",
                "帧",
                "灯轨",
                "前景像素",
                "轮廓异或像素",
                "预乘RGB平均绝对差_255",
                "单通道最大差_255",
            ]
        )
        w.writerows(rows)
    (C / "光照解码.json").write_text(
        json.dumps({movie.name: verify(movie, 720)}, indent=2, ensure_ascii=False)
    )
    print("PASS", len(rows))


if __name__ == "__main__":
    if "motion" in sys.argv:
        action()
    if "lights" in sys.argv:
        light()
