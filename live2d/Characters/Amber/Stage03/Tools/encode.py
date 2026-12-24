from pathlib import Path
import subprocess


def begin(path):
    return subprocess.Popen(
        [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "1920x1080",
            "-r",
            "24",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "3",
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
            str(path),
        ],
        stdin=subprocess.PIPE,
    )


def verify(path, count):
    import cv2, hashlib

    cap = cv2.VideoCapture(str(path))
    assert cap.isOpened() and cap.get(cv2.CAP_PROP_FPS) == 24
    k = 0
    h = hashlib.sha256()
    while True:
        ok, a = cap.read()
        if not ok:
            break
        assert a.shape == (1080, 1920, 3) and a.std() > 10, (path, k)
        h.update(a)
        k += 1
    cap.release()
    assert k == count, (k, count)
    return {
        "frames": k,
        "fps": 24,
        "duration": k / 24,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "decoded": h.hexdigest(),
    }
