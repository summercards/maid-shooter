"""Landing direction from camera-plane centroids, measured on the visible meshes of each side."""

from pathlib import Path
import bpy, sys, csv, numpy as np

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from story import entry, clips, ids


def coords(m):
    a = np.empty(len(m.vertices) * 3, "f")
    m.vertices.foreach_get("co", a)
    x = a.reshape(-1, 3).astype("d").mean(axis=0)
    return np.array([953.04 + 500 * x[0], 889.245 - 500 * x[2]])


sample = {}
for name in ids:
    bpy.ops.wm.open_mainfile(
        filepath=str(P / "Animations" / (name + ".blend")), load_ui=False, use_scripts=False
    )
    s = bpy.context.scene
    r = s["CharacterRig"]
    for f in sorted(
        set(
            [
                1,
                2,
                3,
                4,
                5,
                6,
                7,
                8,
                clips[name] - 4,
                clips[name] - 3,
                clips[name] - 2,
                clips[name] - 1,
                clips[name],
            ]
        )
    ):
        if (name == "Turn_Left_Back" and f > 8) or (name == "Turn_Back_Right" and f < 48):
            continue
        s.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        v = "LBR"[r["View"]]
        values = []
        for part in ("Shorts", "Head.S"):
            m = s.objects["AM_" + v + "_" + part].evaluated_get(dg).data
            assert len(m.vertices)
            values.extend(coords(m))
        sample[name, f] = np.array(values)
rows = []
for i in range(13, 17):

    def src(f):
        _, n, k, _ = entry(i, f)
        return n, k

    for f in range(1, 120):
        if src(f - 1)[0] == src(f)[0]:
            continue
        before = src(f - 2)
        joint = src(f - 1)
        after = src(f)
        q = sample[joint]
        anchor = sample[after[0], 1]
        assert np.max(np.abs(q - anchor)) < 0.001
        vel1 = q - sample[before]
        vel2 = sample[after] - q
        if i >= 15 and joint[0].startswith("Turn"):
            assert vel1[0] * vel2[0] > 0 and vel1[2] * vel2[2] > 0, (i, before, joint, after, vel1, vel2)
        rows.append(
            [
                i + 1,
                joint[0],
                before[1],
                joint[1],
                after[0],
                after[1],
                float(np.max(np.abs(q - anchor))),
                *vel1,
                *vel2,
            ]
        )
with (P / "Review/Checks/交接速度.csv").open("w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(
        [
            "章",
            "转出",
            "前次采样",
            "交接帧",
            "转入",
            "下次采样",
            "锚点误差_px",
            "到位髋X",
            "到位髋Y",
            "到位头X",
            "到位头Y",
            "离开髋X",
            "离开髋Y",
            "离开头X",
            "离开头Y",
        ]
    )
    w.writerows(rows)
print("OK", len(rows))
