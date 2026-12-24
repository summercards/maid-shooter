"""Editable key poses. Image-plane offsets use pixels, positive down. Rotation uses degrees."""

import math
from math import pi, sin, cos

names = {"Left": "L", "Back": "B", "Right": "R"}
clips = {
    **{k + "_" + v: n for k, n in [("Idle", 37), ("Fire", 12)] for v in names},
    "Turn_Left_Back": 55,
    "Turn_Back_Right": 55,
    "Settle_Left": 35,
    "Settle_Right": 35,
}
markers = {
    "Idle": [(1, "Anchor"), (10, "Inhale"), (14, "Tips"), (28, "Low"), (32, "Follow")],
    "Fire": [
        (1, "Anchor"),
        (2, "Prepare"),
        (3, "FX IN"),
        (4, "Peak"),
        (5, "FX OUT"),
        (6, "Follow"),
        (9, "Return"),
    ],
    "Turn": [(1, "Anchor A"), (13, "Transfer"), (28, "Cross"), (43, "Plant"), (55, "Anchor B")],
    "Settle": [
        (1, "Arrival"),
        (6, "Overshoot"),
        (12, "Arc"),
        (15, "Reverse"),
        (21, "Return"),
        (29, "Damp"),
        (35, "Rest"),
    ],
}


def angle(name):
    return (
        "L"
        if name == "Turn_Left_Back"
        else "R"
        if name == "Turn_Back_Right"
        else names[name.split("_")[-1]]
    )


def prepare(name):
    v = angle(name)
    m = 1 if v != "R" else -1
    size = {"L": 1.0, "R": 0.93, "B": 0.73}[v]
    kind = name.split("_")[0]
    end = clips[name]
    poses = {}
    markers_local = list(markers[kind])

    def key(t, b, x=0, y=0, a=0):
        poses.setdefault(b, {})[t] = (x / 500, -y / 500, math.radians(a))

    def control(t, b, value):
        poses.setdefault(b, {})[t] = (value if v != "R" else 0, value if v == "R" else 0, 0)

    def follow(t, trail, tips, outer, hem, ear, tilt=1):
        key(t, "Hem", m * 0.86 * hem, -3.8 * hem, 1.9 * m * hem)
        for q, u in [("L", -1), ("R", 1)]:
            key(t, "Bag." + q, 0, 0, (-u * 4.2 * outer + 1.9 * m * trail) * tilt)
            key(
                t,
                "Hair.Edge." + q,
                (u * 1.05 - m * 1.3) * tips,
                -1.4 * outer,
                (-u * 2.8 * tips - 2.3 * m * trail) * tilt,
            )
        key(t, "Hair", -1.55 * m * trail, -1.3 * tips, -3.65 * m * trail * tilt)
        key(t, "Hair.Bangs", -0.85 * m * tips, -0.78 * outer, 3.05 * m * tips * tilt)
        key(t, "Hair.Side", 1.2 * m * trail, -0.9 * tips, 2.95 * m * trail * tilt)
        key(t, "Hair.Crown", -0.38 * m * tips, -0.6 * tips, -2.45 * m * tips * tilt)
        key(t, "Earring", 0, 0, m * 6.5 * ear)
        key(t, "Goggles", 0, -0.58 * trail, 0.41 * m * tips)

    if kind == "Idle":
        # Anchor at a zero crossing, no duplicate sample on wrap. A delayed second harmonic
        # softens the inhalation, with distinct phase offsets in the costume.
        for t in (1, 2, 5, 8, 11, 14, 17, 20, 23, 26, 29, 32, 35, 37):

            def wave(d=0, k=0.07):
                def unit(x):
                    return sin(2 * pi * x / 37) - k * sin(4 * pi * x / 37)

                return unit(t - 1 - d) - unit(-d)

            a = wave(0, 0.12)
            b = wave(1, 0.055)
            c = wave(2.5, 0.052)
            w = wave(-2.3, 0.11)
            x = m * (2.55 if v != "B" else 3.5) * w
            key(t, "Hips", x, -6.6 * a, -0.42 * m * w)
            key(t, "Chest", -0.9 * m * a, -2.95 * size * b, 1.03 * m * size * b)
            key(t, "Head", 0.82 * m * c, -1.05 * size * c, -0.72 * m * size * c)
            key(t, "Grip", -1.3 * m * c, 1.55 * size * b, -0.44 * m * size * b)
            for q, u in [("L", -1), ("R", 1)]:
                key(t, "Knee." + q, x * 0.6 - u * 1.9 * a, -3.2 * a, 0.29 * u * a)
                key(t, "Shoulder." + q, 0.38 * m * b, -0.85 * b, -0.48 * m * b)
                key(t, "Elbow." + q, -m * 1.2 * b, 1.9 * b, 0.7 * m * b)
            follow(
                t,
                0.63 * wave(2.4),
                0.6 * wave(3.4),
                -0.79 * wave(2.75),
                -0.58 * wave(4),
                0.57 * wave(4.5),
            )
    elif kind == "Fire":
        # Common 12-frame beat. The arm chain and costume release at different times.
        hit = [0, -0.12, 0.78, 1, 0.69, 0.29, 0.02, -0.115, -0.085, -0.045, -0.017, -0.003]
        hips = [0, -0.09, 0.23, 0.77, 1, 0.72, 0.35, 0.02, -0.12, -0.08, -0.025, -0.004]
        cloth = [0, -0.05, -0.21, 0.21, 0.83, 1, 0.51, -0.06, -0.41, -0.28, -0.095, -0.02]
        tips = [0, -0.01, -0.09, -0.46, 0.04, 0.73, 1, 0.43, -0.27, -0.35, -0.18, -0.025]
        for i, (a, h, c, g) in enumerate(zip(hit, hips, cloth, tips)):
            t = i + 1
            u = 1 if v != "B" else 0.13
            coef = 1 if v != "R" else 0.92
            key(t, "Hips", -6.5 * m * h * u, 4.25 * h, -0.72 * h * m * u)
            key(t, "Chest", -8.3 * m * a * u * coef, (-6.5 if v != "B" else 3.3) * a, 2.5 * m * a * u)
            key(t, "Head", 3.3 * m * a * u, -1.9 * h, -1.7 * m * h * u)
            key(t, "Grip", -5.4 * m * a * u, -3.4 * a, 1.75 * m * a * u)
            for q, z in [("L", -1), ("R", 1)]:
                key(t, "Knee." + q, (-2.2 * m * u + 2.05 * z) * h, 2.5 * h, 0.38 * z * h)
                key(t, "Shoulder." + q, -1.8 * m * a * u, -1.45 * a, 0.8 * m * a * u)
                key(t, "Elbow." + q, -4.8 * m * u * a, 2.7 * h - 1.9 * a, -0.42 * m * a)
            follow(t, -0.89 * c, -0.95 * g, 1.23 * c, 1.12 * g, g * 1.1)
            poses.setdefault("Flash", {})[t] = ({3: 1.0, 4: 0.61}.get(t, 0.0), 0.0, 0.0)
    elif kind == "Settle":
        # The first and last poses are precisely the approved anchor. At F6 the weight
        # reaches its outer limit. The hair ends and the hem continue beyond the reversal.
        out = -m
        size = 1 if v == "L" else 0.91
        beat = [
            (1, 0, 0, 0, 0, 0, 0),
            (3, 0.53, 0.33, 0.2, 0.05, 0.08, -0.24),
            (6, 1, 0.86, 0.81, 0.46, 0.82, -0.61),
            (8, 0.95, 1, 1, 0.88, 0.94, -0.25),
            (10, 0.68, 0.79, 0.73, 1, 0.47, 0.26),
            (12, 0.31, 0.36, 0.17, 0.65, -0.23, 0.88),
            (14, 0.005, -0.06, -0.47, -0.01, -0.88, 1),
            (16, -0.217, -0.29, -0.83, -0.51, -0.73, 0.59),
            (18, -0.26, -0.32, -0.61, -0.78, -0.25, -0.02),
            (21, -0.089, -0.077, 0.03, -0.24, 0.28, -0.51),
            (24, 0.064, 0.086, 0.27, 0.19, 0.25, -0.19),
            (27, 0.072, 0.058, 0.065, 0.18, -0.034, 0.18),
            (30, 0.008, -0.008, -0.12, -0.045, -0.068, 0.048),
            (33, -0.009, -0.01, -0.03, -0.041, -0.018, -0.035),
            (35, 0, 0, 0, 0, 0, 0),
        ]
        for t, a, b, c, g, j, h in beat:
            key(t, "Hips", out * 21.7 * size * a, 7.4 * a + 2.1 * b, out * 0.93 * a)
            key(t, "Chest", out * 9.3 * size * b, -2.6 * c, out * 1.38 * b)
            key(t, "Head", -out * 3.1 * c, 1.85 * g, -out * 1.81 * c)
            key(t, "Grip", -out * 2.8 * c, -1.7 * g, -out * 0.73 * c)
            for q, z in [("L", -1), ("R", 1)]:
                key(
                    t,
                    "Knee." + q,
                    out * (10.3 + z * out * 1.8) * size * a + z * 1.75 * b,
                    3.9 * a,
                    -out * 0.36 * a,
                )
                key(t, "Shoulder." + q, -out * 1.5 * c, -0.96 * h, out * 0.65 * b)
                key(t, "Elbow." + q, -out * 1.78 * c, 1.8 * g, -out * 0.65 * c)
            follow(t, -1.06 * c, -g, 1.19 * j, 1.38 * h, g * 1.27, 1.13)
            for q, z in [("L", -1), ("R", 1)]:
                key(t, "Bag." + q, 0, 0, -out * 6.5 * j - z * 2.4 * c)
    elif kind == "Turn":
        # Author in the side-to-back direction. The right clip stores the exact time reverse.
        # Each guide controls the same projection field on the two registered drawings.
        def frame(f):
            return f if v == "L" else 56 - f

        phases = [
            (1, 0, 0, 0, 0),
            (5, 0.015, 0.009, 0.023, 0.014),
            (11, 0.085, 0.065, 0.112, 0.069),
            (17, 0.205, 0.175, 0.239, 0.19),
            (23, 0.379, 0.339, 0.408, 0.366),
            (28, 0.524, 0.494, 0.557, 0.523),
            (33, 0.675, 0.643, 0.701, 0.69),
            (38, 0.812, 0.782, 0.825, 0.826),
            (44, 0.929, 0.916, 0.944, 0.945),
            (50, 0.986, 0.984, 0.99, 0.994),
            (55, 1, 1, 1, 1),
        ]
        for f, a, b, c, g in phases:
            t = frame(f)
            for k, val in zip(("MaterialFrame", "Turn.Hips", "Turn.Head", "Turn.Arms"), (a, b, c, g)):
                control(t, k, val)
        intervals = {"L": {"L": (9, 27), "R": (27, 46)}, "R": {"L": (26, 47), "R": (7, 26)}}[v]

        def ramp(f, start, end):
            u = min(1, max(0, (f - start) / (end - start)))
            return (1 - cos(pi * u)) / 2

        def bell(t, center, w):
            return (cos(pi * (t - center) / w) + 1) / 2 if abs(t - center) < w else 0

        for side, direction in [("L", -1), ("R", 1)]:
            i, j = intervals[side]
            mid = round((i + j) / 2)
            for f in sorted(set((1, i, i + 3, mid - 3, mid, mid + 3, j - 3, j, 55))):
                s = ramp(f, i, j)
                u = sin(s * pi)
                t = frame(f)
                control(t, "Step." + side, s)
                key(
                    t,
                    "Foot." + side,
                    0,
                    -(12.6 if v == "L" else 23.5) * u,
                    4.95 * direction * u * (1 - 1.45 * s),
                )
        for f in (1, 3, 6, 9, 12, 15, 18, 21, 24, 27, 30, 33, 36, 39, 42, 45, 48, 51, 53, 55):
            t = frame(f)
            l, j = (bell(f, sum(intervals[q]) / 2, (intervals[q][1] - intervals[q][0]) / 2) for q in "LR")
            a = bell(f, 27, 26)
            peak = bell(f, 28, 13)
            ant = bell(f, 6, 5)
            stop = bell(f, 47, 8)
            rock = l - j
            bob = 6.5 * (ant + stop) + 6.7 * peak - 4.3 * (l + j)
            key(t, "Hips", m * (6.85 * ant - 3.3 * stop) + rock * 6.85, bob, 0.65 * rock)
            key(t, "Chest", m * (5.4 * ant - 3 * a), -5.8 * a - 2.7 * peak, m * 0.46 * a)
            key(t, "Head", m * (1.3 * ant - 2.4 * a), -3.4 * a, -m * 0.68 * peak)
            key(t, "Grip", -m * 2 * a, -3.1 * a, m * 1.3 * peak)
            for side, z, u in [("L", -1, l), ("R", 1, j)]:
                key(t, "Knee." + side, rock * 4.75 + z * (2.12 * peak + 3.65 * u), bob * 0.6 - u * 6.38)
                key(t, "Elbow." + side, -m * 3.05 * a, -3.55 * a)
                key(t, "Shoulder." + side, -m * 0.73 * a, -1.65 * a)
            follow(
                t,
                0.76 * a - 0.42 * stop - 0.46 * ant,
                0.86 * peak - 0.23 * ant - 0.46 * stop,
                rock * 0.76 + 0.44 * peak,
                0.89 * peak - 0.68 * rock,
                rock * 0.72,
            )
        markers_local = [
            (1, "Anchor A"),
            (frame(19), "Weight transfer"),
            (frame(28), "Pass"),
            (frame(37), "Step"),
            (55, "Anchor B"),
        ]
    return poses, markers_local
