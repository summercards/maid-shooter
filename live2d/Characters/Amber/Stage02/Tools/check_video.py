"""Decode all MP4 frames and compare the whole proof and the ten extracts with their source frames."""

from review import *
import cv2, re, hashlib, csv


def report(v):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(v)], stderr=subprocess.PIPE).stderr.decode()
    assert "Video: h264" in r and "yuv420p" in r and "1920x1080" in r and "24 fps" in r
    return re.findall(r"Chapter #0:\d+: start (\S+), end (\S+)\s+Metadata:\s+title\s+: (.*)", r)


chapters = report(video)
assert len(chapters) == 17 and [(float(a), float(b)) for a, b, t in chapters] == [
    (i * 5, (i + 1) * 5) for i in range(17)
]
shots = [30, 48, 85, 10, 26, 33, 26, 38, 51, 27, 31, 5, 13, 59, 57, 33, 67]
sheet = Image.new("RGB", (3 * 512, 6 * 288), ink)
hashes = {}
data = {}
checks = []
for pos, v in enumerate([video] + [D / (n + "_5s.mp4") for n in ids]):
    cap = cv2.VideoCapture(str(v))
    n = 0
    assert cap.isOpened() and cap.get(cv2.CAP_PROP_FPS) == 24
    if pos:
        assert not report(v)
    while True:
        ok, bgr = cap.read()
        if not ok:
            break
        assert bgr.shape == (1080, 1920, 3)
        i, f = divmod(n, 120) if not pos else (pos + 2, n)
        if not pos:
            if f == 0:
                base = canvas(i)
            if f in (0, shots[i], 119) or (i >= 13 and f in (27, 28, 54, 55, 61, 62)):
                rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                ref = np.asarray(compose(i, f, base))
                d = cv2.absdiff(rgb, ref)
                L = float(d[:, :960].mean())
                R = float(d[:, 960:].mean())
                checks.append([n + 1, i + 1, f + 1, round(L, 5), round(R, 5)])
                assert max(L, R) < 5, (i, f, L, R)
                if f == shots[i]:
                    sheet.paste(
                        Image.fromarray(rgb).resize((512, 288), Image.Resampling.LANCZOS),
                        (i % 3 * 512, i // 3 * 288),
                    )
            if 3 <= i < 13:
                hashes[i, f] = hashlib.sha256(bgr).digest()
        else:
            assert hashes[i, f] == hashlib.sha256(bgr).digest(), (i, f)
        n += 1
    cap.release()
    assert n == (120 if pos else 2040), (v, n)
    data[v.name] = {
        "frames_decoded": n,
        "fps": 24,
        "duration_s": n / 24,
        "resolution": [1920, 1080],
        "sha256": hashlib.sha256(v.read_bytes()).hexdigest(),
    }
    print(v.name, n, flush=True)
with (C / "解码抽检.csv").open("w", encoding="utf-8-sig", newline="") as stream:
    w = csv.writer(stream)
    w.writerow(["合辑帧", "章节", "章节帧", "左侧RGB平均绝对差", "右侧RGB平均绝对差"])
    w.writerows(checks)
d = ImageDraw.Draw(sheet)
txt(d, 1280, 1562, "AMBER    /    02", 34, orange, "heavy", "mm")
txt(d, 1280, 1620, "17 章    ·    85 秒    ·    24 fps", 22, paper, "b", "mm")
sheet.save(D / "合辑章节.jpg", quality=94, subsampling=0)
(C / "视频复核.json").write_text(
    json.dumps(
        {
            "videos": data,
            "chapters": chapters,
            "matched_frames": len(hashes),
            "decoded_checks": len(checks),
            "max_panel_mae": max(max(a[-2:]) for a in checks),
        },
        ensure_ascii=False,
        indent=2,
    )
)
