"""Shape registration between the three drawings. Inputs and landmarks are in camera pixels.
Two displacement fields per side let the leading and trailing foot land at different times.
All positions precede skinning, so the original gait, hair and costume handles remain available.
"""

from pathlib import Path
import numpy as np, json

P = Path(__file__).resolve().parents[1]
prof = json.load(open(P / "Source/sections.json"))
rects = json.load(open(P / "Source/rects.json"))
heads = {"L": (1075, 76, 230, 157), "B": (904, 43, 181, 129), "R": (782, 84, 181, 132)}
torsos = {"L": (1035, 203, 214, 175), "B": (882, 148, 208, 127), "R": (763, 187, 212, 180)}


def fade(y, a, b):
    t = np.clip((y - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def fit(x, y, a, b):
    return b[0] + (x - a[0]) * (b[2] / a[2]), b[1] + (y - a[1]) * (b[3] / a[3])


def channel(n):
    if n.startswith(("Hair", "Head", "Goggles", "Clip", "Earring")):
        return "Turn.Head"
    if n.startswith(("Palm", "Prop", "Arm", "Sleeve")):
        return "Turn.Arms"
    if n.startswith(("Bag", "Flap", "Buckle", "Shorts", "Band", "Leg", "Shoe", "Sock")):
        return "Turn.Hips"
    return "MaterialFrame"


# Each vertical ruling matches the same seam on its two drawings. A common
# beltline and two separate leg openings prevent a doubled cuff or stray side tabs.
denim = {
    "L": (
        [795, 822, 850, 889, 914, 934, 958, 989, 1042, 1074, 1109],
        [302, 279, 264, 253, 244, 239, 236, 234, 239, 268, 317],
        [351, 320, 310, 326, 363, 392, 339, 320, 325, 345, 379],
    ),
    "B": (
        [772, 793, 818, 860, 895, 923, 948, 982, 1037, 1064, 1084],
        [292, 266, 244, 231, 216, 217, 220, 225, 254, 286, 319],
        [337, 330, 331, 346, 369, 389, 368, 341, 332, 336, 343],
    ),
    "R": (
        [887, 915, 956, 1003, 1041, 1065, 1080, 1098, 1134, 1154, 1167],
        [335, 283, 245, 233, 231, 240, 239, 248, 277, 310, 322],
        [380, 353, 335, 325, 335, 367, 358, 345, 332, 333, 340],
    ),
}
bands = {
    "L": ([803, 815, 841, 866, 888, 905, 925], [419, 412, 403, 407, 414, 427, 447]),
    "R": ([881, 897, 920, 949, 976, 1004, 1016], [397, 391, 389, 393, 405, 424, 443]),
    "B": ([786, 800, 824, 846, 872, 892, 906], [405, 418, 429, 432, 430, 423, 414]),
}


def projection(n, v, to, x, y):
    part = n.split(".")[0]
    leg = n[-1]

    def rect(v0, name=n):
        return rects[v0 + "_" + name]

    def simple(a):
        return fit(x, y, a[v], a[to])

    step = np.zeros_like(x)
    if part in ("Shoe", "Sock", "Leg", "Band"):
        shoe = "Shoe." + leg
        # Same ankle guide for the sock, lower calf and shoe. Neutral projections interpolate
        # the two footprints, not the unequal margins of their individual images.
        ankle = {
            "L": {"L": (708, 769), "R": (1247, 771)},
            "R": {"L": (762, 803), "R": (1137, 771)},
            "B": {"L": (706, 786), "R": (1223, 767)},
        }
        a, b = ankle[v][leg], ankle[to][leg]
        X = x + b[0] - a[0]
        Y = y + b[1] - a[1]
        if part == "Shoe":
            u = fade(y, rect(v, shoe)[1] - 4, rect(v, shoe)[1] + 63)
            xx, yy = fit(x, y, rect(v, shoe), rect(to, shoe))
            X += (xx - X) * u
            Y += (yy - Y) * u
            step[:] = 1
        elif part in ("Leg", "Band", "Sock"):
            A = prof[v + "_Leg." + leg]
            B = prof[to + "_Leg." + leg]
            yr = np.interp(
                y,
                [A[0][0] - 120, A[0][0], 550, A[0][-1], A[0][-1] + 120],
                [B[0][0] - 120, B[0][0], 550, B[0][-1], B[0][-1] + 120],
            )

            def get(mapping, u):
                return tuple(np.interp(u, mapping[0], p) for p in mapping[1:])

            ac, aw = get(A, y)
            bc, bw = get(B, yr)
            xr = bc + (x - ac) * np.clip(bw / aw, 0.74, 1.35)
            u = fade(y, 648, 748)
            X = xr + (X - xr) * u
            Y = yr + (Y - yr) * u
            step = fade(y, 467, 742)
        if part == "Band" or (leg == "L" and part == "Leg"):
            ax, ay = bands[v]
            bx, by = bands[to]
            u = np.clip((x - ac) / aw * 0.5 + 0.5, 0, 1)
            # A material point keeps its relative position across the thigh. The band
            # follows the exact same mapping, including the curvature behind its buckle.
            av = np.interp(ax, ax, ay)
            bv = np.interp(bx, bx, by)
            pivot_a = np.interp(u, (np.array(ax) - ax[0]) / (ax[-1] - ax[0]), av)
            pivot_b = np.interp(u, (np.array(bx) - bx[0]) / (bx[-1] - bx[0]), bv)
            dv = (pivot_b - pivot_a) - (yr - y)
            z = 0.59 * fade(y, 285, 378) * (1 - fade(y, 445, 611))
            Y = Y + dv * z
            bc, bw = get(B, Y)
            X = X + (bc + (x - ac) * np.clip(bw / aw, 0.75, 1.38) - X) * z
        if n == "Leg.L" and v == "R":
            Y -= 23 * (1 - fade(y, 310, 383))
            # Extend the near leg just beneath the inside seam at the middle angle.
            X += 21 * fade(x, 996, 1067) * (1 - fade(y, 364, 411))
        if n == "Leg.R" and v == "R":
            X -= 12 * (1 - fade(x, 1045, 1117)) * (1 - fade(y, 363, 406))
        if n == "Leg.R" and v == "L":
            Y -= 32 * (1 - fade(y, 310, 447)) * fade(x, 958, 1050)
            X += 4 * (1 - fade(y, 338, 461)) * fade(x, 987, 1090)
    elif part in ("Bag", "Buckle", "Flap"):
        X, Y = fit(x, y, rect(v, "Bag." + leg), rect(to, "Bag." + leg))
    elif part == "Shorts":
        ax, at, ab = denim[v]
        bx, bt, bb = denim[to]
        X = np.interp(x, ax, bx)
        top = np.interp(x, ax, at)
        bottom = np.interp(x, ax, ab)
        dest_top = np.interp(X, bx, bt)
        dest_bottom = np.interp(X, bx, bb)
        Y = dest_bottom + (y - bottom) * np.clip((dest_bottom - dest_top) / (bottom - top), 0.72, 1.30)
    elif channel(n) == "Turn.Head":
        X, Y = simple(heads)
        if v == "L":
            X += 21 * np.sin(np.pi * np.clip((x - 1075) / 230, 0, 1))
        if v == "R":
            X -= 15 * np.sin(np.pi * np.clip((x - 782) / 181, 0, 1))
        if v == "B" and to == "R":
            X -= 26 * fade(x, 983, 1086)
        if v == "B" and to == "L":
            X += 16 * fade(x, 950, 1086)
    elif part == "Body":
        X, Y = simple(torsos)
        if v == "L":
            Y += 45 * (1 - fade(x, 1052, 1142))
        if v == "R":
            Y += 39 * fade(x, 865, 945) + 22 * fade(y, 225, 276) * fade(x, 865, 931)
        if v == "B":
            if to == "R":
                X -= 66 * fade(x, 992, 1093)
            Y -= 26 * (1 - fade(x, 893, 973)) if to == "L" else 2 * fade(x, 980, 1076)
            if to == "L":
                Y -= 28 * fade(y, 213, 275) * fade(x, 984, 1045)

    elif part in ("Prop", "Palm"):
        # One common transform for both palms and the illustrated prop.
        start, end = {"L": ((1320, 277), (1050, 219)), "R": ((694, 269), (919, 205))}[v]
        X = end[0] + (x - start[0]) * 0.22
        Y = end[1] + (y - start[1]) * 0.5
    elif part == "Sleeve":
        if v == "R":
            X, Y = fit(x, y, rect(v), (906, 168, 43, 59))
        elif to == "R":
            X, Y = fit(x, y, rect(v), (853, 174, 45, 57))
        else:
            X, Y = fit(x, y, rect(v), rect(to))
    elif part == "Arm":
        if v == "R":
            X, Y = fit(x, y, rect(v), (885, 191, 48, 59) if leg == "L" else (918, 219, 26, 14))
        elif v == "B" and to == "R":
            X, Y = fit(x, y, rect(v), (860, 187, 46, 61))
        elif v == "B" and to == "L":
            X, Y = fit(x, y, rect(v), (1207, 263, 97, 124))
        else:
            X, Y = fit(x, y, rect(v), rect(to))
    else:
        raise KeyError(n)
    return np.stack([(X - x) / 500, np.zeros_like(x), (y - Y) / 500], axis=1), step


def interval(n, side):
    # Reveal one registered layer at a time. The incoming layer is opaque before removing the near one.
    if n.startswith(("Hair", "Head.S", "Clip", "Goggles", "Earring")):
        return (0.493, 0.556)
    if n.startswith(("Bag", "Flap", "Buckle")):
        return (0.43, 0.51) if n[-1] == side else (0.539, 0.626)
    if n.startswith("Shorts"):
        return (0.467, 0.534)
    if n.startswith("Shoe"):
        return (0.441, 0.575)
    if n.startswith("Sock"):
        return (0.431, 0.568)
    if n.startswith("Band"):
        return (0.463, 0.51)
    if n.startswith("Leg"):
        return (0.461, 0.504)
    if n.startswith(("Prop", "Palm")):
        return (0.815, 0.895)
    if n.startswith(("Arm", "Sleeve")):
        return (0.683, 0.758) if side == "L" else (0.726, 0.823)
    return (0.48, 0.562)


def occlusion(v, n, x, y):
    """Signed distances to hidden overlap fragments and the near-to-far transfer gradient."""
    key = v + "_" + n
    crop = np.full_like(x, 8.0)
    if key == "R_Leg.L":
        crop = np.maximum(y - 363, x - 907 + 0.45 * (y - 341))
    if key == "R_Leg.R":
        # The far inner thigh used to carry an unseen triangular tab behind the near leg.
        crop = x - np.interp(
            y,
            [306, 340, 370, 410, 434, 459, 486, 505, 531, 553, 621],
            [967, 968, 1007, 1013, 1005, 998, 992, 987, 980, 961, 928],
        )
    if key == "L_Leg.R":
        crop = np.maximum(1096 - x, y - 335)
    if key == "L_Body":
        crop = np.minimum(
            np.minimum(x - 1058, np.maximum(1194 - x, 286 - y)), np.maximum(x - 1109, 350 - y)
        )
    if key == "R_Body":
        crop = np.minimum(950 - x - 0.009 * (y - 251) ** 2, 350 - y + np.maximum(0, 880 - x) * 0.8)
    if key == "B_Body":
        crop = np.minimum(x - 900, 248 - y - 0.013 * (x - 1012) ** 2 * fade(x, 1012, 1040))
    if key == "B_Arm.R":
        crop = x - (1054 + 0.39 * (y - 243))
    if key == "L_Arm.R":
        crop = np.maximum(1305 - x, y - 312 + 0.48 * (1305 - x))
    if key == "R_Arm.R":
        crop[:] = -8.0
    if key == "L_Shorts":
        crop = np.maximum(np.abs(x - 946) - 20, 380 - y)
    if key == "B_Shorts":
        crop = np.maximum(np.abs(x - 932) - 21, 384 - y)
    if key == "R_Shorts":
        crop = np.maximum(np.abs(x - 1048) - 31, 373 - y)
    # A soft moving edge replaces a full-frame dissolve. All hairs share its camera axis.
    sweep = np.zeros_like(x)
    if v != "B":
        if channel(n) == "Turn.Head":
            sweep = (x - (1191 if v == "L" else 874)) / (136 if v == "L" else -111)
        elif n in ("Body", "Shorts"):
            a, b, w, h = rects[key]
            sweep = ((x - a) / w - 0.5) * (1.34 if v == "L" else -1.34)
        elif n.startswith(("Arm", "Sleeve", "Palm", "Prop")):
            sweep = (x - (1320 if v == "L" else 724)) / (175 if v == "L" else -135)
        elif n.startswith(("Bag", "Flap", "Buckle")):
            a, b, w, h = rects[v + "_Bag." + n[-1]]
            sweep = ((y - b) / h - 0.5) * 1.2
        else:
            a, b, w, h = rects[key]
            sweep = ((y - b) / h - 0.5) * 1.1
    return np.clip(0.5 + crop / 1.3, -12.0, 10.0), np.clip(sweep, -0.77, 0.77)
