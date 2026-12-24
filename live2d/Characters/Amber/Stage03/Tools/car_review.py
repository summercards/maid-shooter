"""Proof of the car attachment and calibrated secondary response."""

from review import *
import shutil

prev = Path(sys.argv[2])
cd = D / "Car"
verify_data = {}
for v, num in [("L", 1), ("B", 217), ("R", 88)]:
    shutil.copyfile(root / "car" / f"{num:04}.png", cd / f"{v}_FBX.png")


def files(a, b):
    return [Image.open(p).convert("RGB") for p in [a, b]]


def comp(base, pics, f, k, total, note, tag, area=None):
    im = base.copy()
    for x, p in zip([40, 975], pics):
        if area is not None:
            p = p.crop(area)
        plot(im, p, (x + 4, 182, 897, 797))
    frame(im, f, 1200, tag, note, (k + 1) / total)
    return im


def putVideo(path, n, frames):
    pr = begin(path)
    for img in frames:
        pr.stdin.write(img.tobytes())
    finish(pr)
    verify_data[path.name] = verify(path, n)


def clip():
    for i, (v, num) in enumerate([("L", 1), ("B", 217), ("R", 88)]):
        base = panel(
            "原车三视角原位替换",
            "V107     /     24 FPS",
            "首个角色    /    V107",
            "琥珀    /    FBX 回挂",
        )
        pair = files(cd / f"{v}_V107.png", cd / f"{v}_FBX.png")
        a = comp(
            base, pair, num, 0, 1, "原挂点   /   原镜头   /   实例缩放 1.09", names[v] + "   ·   同帧定格"
        )
        d = ImageDraw.Draw(a)
        for x in [40, 975]:
            txt(d, x + 33, 241, names[v], 29, paper, "b")
            txt(d, x + 868, 242, "F %04d" % num, 24, mute, "mono", "rm")
            txt(d, x + 33, 925, "CAMERA   /   CHASE SPRINGS", 20, mute, "mono")
        a.save(cd / (v + "_原位替换.jpg"), quality=96, subsampling=0)
        for j in range(40):
            yield a
    base = panel(
        "左待机   /   三次切入",
        "V107     /     42 FRAMES",
        "R08    /    动作基线",
        "第三阶段    /    法线与回挂",
    )
    frames = [*range(1, 17), *range(331, 341), *range(705, 721)]
    board = gradient(2520, 1650, (25, 33, 45), (16, 21, 31))
    dr = ImageDraw.Draw(board)
    txt(dr, 35, 49, "AMBER     /     V107", 34, paper, "heavy")
    txt(dr, 2464, 50, "左待机    ·    三次切入    /    42 帧", 28, teal, "b", "rm")
    for i, f in enumerate(frames):
        pair = files(prev / f"{f:04}.png", root / "car" / f"{f:04}.png")
        x, y, w = (708, 492, 438) if f < 100 else (661, 485, 548) if f < 500 else (574, 476, 706)
        box = (x - w // 2, y - int(0.44 * w), x + w // 2, y + int(0.44 * w))
        im = comp(base, pair, f, i, len(frames), "同机位慢放   /   接触点随车固定", "左侧待机", box)
        ox = 19 + 357 * (i % 7)
        oy = 97 + 258 * (i // 7)
        put(
            board,
            pair[-1]
            .crop((x - w // 2, y - int(0.29 * w), x + w // 2, y + int(0.29 * w)))
            .resize((338, 196), Image.Resampling.LANCZOS),
            ox,
            oy,
        )
        txt(dr, ox, oy + 222, "F %04d" % f, 20, paper, "mono")
        for _ in range(round((i + 1) * 120 / 42) - round(i * 120 / 42)):
            yield im
    board.save(cd / "车顶42帧.jpg", quality=95, subsampling=0)
    yield from close()


def close():
    for t in [*range(0, 96, 2), *range(96, 168)]:
        j = t % 72
        p = (
            root / "sharp" / f"{1033 + j // 2:04}.png"
            if j % 2 == 0
            else root / "half" / f"{2066 + j}.png"
        )
        yield (
            Image.open(p)
            .convert("RGB")
            .crop((120, 117, 1560, 927))
            .resize((1920, 1080), Image.Resampling.LANCZOS)
        )


def cuts():
    for f in [*range(1, 18), *range(330, 342), *range(704, 721)]:
        yield Image.open(root / "car" / f"{f:04}.png").convert("RGB")


putVideo(cd / "Amber_原车与固定接触_15s.mp4", 360, clip())
putVideo(cd / "左待机_回挂近景_5s.mp4", 120, close())
putVideo(cd / "原车切换_原速.mp4", 46, cuts())
(C / "车载解码.json").write_text(json.dumps(verify_data, ensure_ascii=False, indent=2))
print("PASS", len(verify_data))
