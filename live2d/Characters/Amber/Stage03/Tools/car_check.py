"""Cold-open every scene tick. Compare the pre-contact and visible bodies and the real roof receiver."""

from pathlib import Path
import bpy, numpy as np, sys, csv, json
from mathutils import Vector

P = Path(__file__).resolve().parents[1]
D = P / "Review/Car"
sys.path.insert(0, str(P / "Tools"))
from cab import co, triangles, pixels, proj, rim, local

tmp = Path(sys.argv[sys.argv.index("--") + 1])
db = bpy.data
s = bpy.context.scene
rig = s["AmberRig"]
origin = s["CharacterRig"]
src = s["AmberRaw"]
dest = s["AmberBody"]
roof = s["AmberRoof"]
pin = s["AmberRoofAnchor"]
fixed = np.array(json.load(open(tmp / "roof_anchor.json"))["xyz"])
assert pin.parent == roof.parent and not pin.animation_data and all(pin.lock_location)
assert np.linalg.norm(np.array(pin.location) - fixed) < 1e-6
mat = roof.data.materials[0].node_tree
nodes = {n.label: n for n in mat.nodes}
assert nodes["Cab-local sample"].object == pin.parent
curves = mat.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
for key in [
    "Tracked contact point",
    "Contact vertical offset",
    "Body penumbra horizontal offset",
    "Body penumbra vertical offset",
]:
    sock = nodes[key].inputs[1]
    path = sock.path_from_id("default_value")
    assert not any(fc.data_path == path for fc in [*curves, *mat.animation_data.drivers])
    if key != "Tracked contact point":
        assert sock.default_value == 0
from mathutils.bvhtree import BVHTree

bvh = BVHTree.FromPolygons(
    [v.co for v in roof.data.vertices], [list(f.vertices) for f in roof.data.polygons]
)
nearest, normal, idx, separation = bvh.find_nearest(Vector(fixed))
print("ROOF", pin.parent.name, list(nearest), list(normal), separation, flush=True)
assert separation < 0.0001 and abs(normal.z) > 0.999
fixed_log = []
legacy = db.objects["Cab roof • chest contact shadow"]
assert len(db.libraries) == 1 and db.libraries[0].filepath == "//../../Amber_Base.blend"
assert rig.parent == origin.parent and src.hide_render and not dest.hide_render
assert len([m for m in dest.modifiers if m.name.startswith("Cab.")]) == 13
assert np.allclose(co(src.data), co(dest.data))
sched = json.load(open(tmp / "after_schedule.json"))
assert sched == json.load(open(tmp / "before_schedule.json"))
solved = json.load(open(tmp / "solve.json"))
sensors = {r[0]: r[1:] for r in json.load(open(tmp / "receiver.json"))}
previous = json.load(open(tmp / "R07_原压力.json"))
timing = []
assert s["Amber_source"] == "Stage03" and len(sensors) == 522
measure = []


def cross(x, t):
    q = x[t][:, :, [0, 2]]
    a = q[:, 1] - q[:, 0]
    b = q[:, 2] - q[:, 0]
    return a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]


t = triangles(src.data)
rest = co(src.data)
areas = cross(rest, t)
w = rim(src.data)
rx, ry = pixels(rest).T
stable = (ry <= 273) | (rx <= 1108) | (rx >= 1206)
profile = []
log = []
stats = []
for f, (name, phase) in enumerate(sched, 1):
    s.frame_set(f)
    graph = bpy.context.evaluated_depsgraph_get()
    raw = src.evaluated_get(graph)
    visible = dest.evaluated_get(graph)
    rec = roof.evaluated_get(graph)
    alt = legacy.evaluated_get(graph)
    on = name == "Idle_Left"
    assert on == (f <= 16 or 331 <= f <= 340 or f >= 705)
    assert rec.hide_render != on and alt.hide_render == on, (f, on, rec.hide_render, alt.hide_render)
    assert not visible.hide_render and raw.hide_render
    assert rec.hide_viewport == rec.hide_render and alt.hide_viewport == alt.hide_render
    err = float(np.max(abs(np.array(rig.matrix_world) - np.array(origin.matrix_world))))
    assert err < 1e-5, (f, err)
    a = co(raw.data)
    b = co(visible.data)
    assert a.shape == b.shape
    peak = upper = 0.0
    ratio = 1.0
    pressure = 0.0
    opacity = 0.0
    depx = 0.0
    normal = 0.0
    if len(a):
        peak = float(np.linalg.norm(a - b, axis=1).max() * 500)
        ratio = float(np.min(cross(b, t) / areas))
        depx = float(np.max(abs(b[:, 1] - a[:, 1])) * 500)
        assert ratio > 0 and depx < 1e-3, (f, ratio, depx)
        if on:
            upper = float(np.linalg.norm((a - b)[stable], axis=1).max() * 500)
            assert upper < 0.001, (f, upper)
            normal = max(
                (a.normal - b.normal).length for a, b in zip(raw.data.polygons, visible.data.polygons)
            )
            assert normal < 0.001, (f, normal)
    if not on:
        assert peak < 0.001, (f, name, peak)
    else:
        assert len(a) == len(rest) and rig["View"] == 0
        floor, depth, pressure, spread, gap, cx, cy, tx, ty, _, scale, off, raw_y, expected, alpha = (
            solved[str(f)]
        )
        free = w @ pixels(a)
        pressed = w @ pixels(b)
        assert abs(np.max(pressed[:, 1]) - expected) < 0.02, (f, np.max(pressed[:, 1]), expected)
        nt = rec.data.materials[0].node_tree
        nodes = {n.label: n for n in nt.nodes}
        pt = nodes["Tracked contact point"].inputs[1].default_value
        opacity = nodes["Contact opacity"].inputs[1].default_value
        assert abs(opacity - alpha) < 0.0002, (f, opacity, alpha)
        screen = proj(s.camera.evaluated_get(graph), graph)
        marker = pin.evaluated_get(graph)
        parent = pin.parent.evaluated_get(graph)
        hit = screen(parent.matrix_world, pt)
        target = screen(marker.matrix_world, (0, 0, 0))
        drift = float(np.linalg.norm(np.asarray(marker.location) - fixed))
        world_error = (marker.matrix_world.translation - parent.matrix_world @ Vector(fixed)).length
        assert drift < 1e-6 and world_error < 1e-4 and np.linalg.norm(np.asarray(pt) - fixed) < 1e-6
        sheet = screen(visible.matrix_world, local(cx, cy))
        parallax = float(np.linalg.norm(sheet - target))
        assert np.max(np.abs(np.array(pin["sheet_xy"]) - [cx, cy])) < 0.001
        assert np.min(np.diff(pressed[:, 0])) > 0
        centre_gap = cy - np.interp(cx, pressed[:, 0], pressed[:, 1])
        if pressure > 0:
            assert abs(centre_gap) < 0.06, (f, centre_gap)
        fixed_log.append(
            [f, phase, *marker.location, drift, world_error, *pt, centre_gap, parallax, pressure]
        )
        diff = float(np.linalg.norm(hit - target))
        assert diff < 0.06, (f, diff)
        arc = slice(19, 67)
        slope, expect, _, _, clearance, minimum, recorded_drop, expected_free = sensors[f]
        # Measure actual pose and mesh independently after reopening the shot.
        chest = rig.evaluated_get(graph).pose.bones["Chest"]
        anchor = local(1150, 362.5)
        delta = chest.matrix @ chest.bone.matrix_local.inverted() @ anchor - anchor
        down = -500.0 * delta.z
        assert abs(down - recorded_drop) < 0.001
        rest_edge = w @ pixels(rest)

        def extent(edge):
            return float(np.max((edge[:, 1] - slope * (edge[:, 0] - 1150))[18:65]))

        free_level = extent(free)
        unloaded = extent(rest_edge) + 1.80
        assert abs(unloaded - floor) < 0.13 and abs(free_level - expected_free) < 0.002
        assert abs(floor + slope * (cx - 1150) - cy) < 0.0001
        distance = floor - free_level
        compressed = extent(free) - extent(pressed)
        contact = bool(down > 0 and distance < 0)
        assert (pressure > 0) == contact and abs(depth - compressed) < 0.002, (
            f,
            contact,
            depth,
            compressed,
        )
        if not contact:
            assert peak < 0.0005 and spread == 0 and abs(distance - clearance) < 0.003
        else:
            assert abs(extent(pressed) - floor) < 0.003 and clearance == 0 and spread > 0
            assert np.min((b - a)[:, 2]) > -0.000001 and opacity > 0.12
        timing.append(
            [
                f,
                phase,
                down,
                free_level,
                floor,
                extent(pressed),
                distance,
                compressed,
                spread,
                pressure,
                float(previous[str(f)]),
                peak,
                opacity,
            ]
        )
        before = np.ptp(free[arc, 1] - slope * free[arc, 0])
        after = np.ptp(pressed[arc, 1] - slope * pressed[arc, 0])
        actual = float((pressed[:, 1] - slope * (pressed[:, 0] - 1150))[18:65].max())
        assert abs(actual - expect) < 0.003 and abs(actual + clearance - floor) < 0.03, (
            f,
            actual,
            expect,
            floor,
        )
        assert 0.505 < pt[1] < 1.41 and abs(pt[0]) < 0.855 and abs(pt[2] - 1.8108) < 0.0001
        if f in (14, 338, 1061):
            assert 0.13 < after / before < 0.44, (f, before, after)
        measure.append(
            [
                f,
                phase,
                previous[str(f)],
                pressure,
                before,
                after,
                actual,
                clearance,
                abs(actual + clearance - floor),
                diff,
                upper,
            ]
        )
        profile.append(
            [
                f,
                phase,
                *np.round(
                    [
                        *target,
                        *hit,
                        diff,
                        pressure,
                        depth,
                        spread,
                        opacity,
                        gap,
                        before,
                        after,
                        scale,
                        peak,
                        upper,
                        normal,
                    ],
                    6,
                ),
            ]
        )
    stats.append([peak, ratio, err, upper, depx, normal])
    log.append(
        [
            f,
            name,
            phase,
            int(on),
            int(not alt.hide_render),
            round(pressure, 6),
            round(opacity, 6),
            round(peak, 6),
            round(upper, 6),
            round(ratio, 6),
            round(err, 8),
        ]
    )
    if f % 120 == 0 or f in [1, 14, 17, 331, 340, 705, 720, 1050]:
        print("QA", log[-1], flush=True)
assert len(log) == 1200 and len(profile) == 522 and len([q for q in profile if q[0] <= 720]) == 42
rows = np.array(timing)
focus = rows[(rows[:, 0] >= 1033) & (rows[:, 0] <= 1069)]
assert len(focus) == 37 and len(rows) == 522
assert list(focus[focus[:, 9] > 0, 0]) == list(range(1054, 1069))
assert focus[:, 2].argmax() == focus[:, 7].argmax() == focus[:, 9].argmax() == (1061 - 1033)
for col in (2, 7, 8, 9, 12):
    assert all(np.diff(focus[20:29, col]) > 0) and all(np.diff(focus[28:, col]) < 0), (col, focus[:, col])
free_frames = rows[rows[:, 9] == 0]
assert np.max(free_frames[:, 11]) < 0.0005
assert np.max(np.abs(np.diff(focus[21:36, 5]))) < 0.003
fixed_rows = np.asarray(fixed_log)
loaded = fixed_rows[fixed_rows[:, -1] > 0]
assert np.max(np.ptp(fixed_rows[:, 2:5], axis=0)) == 0
assert np.max(np.ptp(fixed_rows[:, 7:10], axis=0)) == 0
assert np.ptp(rows[:, 4]) == 0
assert np.max(loaded[(loaded[:, 0] >= 1033) & (loaded[:, 0] <= 1068), 11]) < 0.07
for filename, columns, rows_out in [
    (
        "固定碰撞点",
        [
            "场景帧",
            "动作帧",
            "车顶局部X",
            "车顶局部Y",
            "车顶局部Z",
            "局部坐标偏差BU",
            "随车偏差BU",
            "投影局部X",
            "投影局部Y",
            "投影局部Z",
            "固定点下缘间距原画px",
            "镜头视差屏幕px",
            "受压",
        ],
        fixed_log,
    ),
    (
        "下压时序",
        [
            "场景帧",
            "待机帧",
            "胸廓下移px",
            "未受压下缘Y",
            "支撑线Y",
            "实际下缘Y",
            "自由间距px",
            "压缩深度px",
            "单侧摊宽控制px",
            "R08压力",
            "R07压力",
            "最大局部变化px",
            "投影浓度",
        ],
        timing,
    ),
    (
        "逐帧作用范围",
        [
            "场景帧",
            "动作",
            "动作采样帧",
            "新投影",
            "原投影",
            "承托权重",
            "接触浓度",
            "下缘最大修形px",
            "接触区外变化px",
            "最小有向面积比",
            "父级矩阵误差",
        ],
        log,
    ),
    (
        "左待机接触位置",
        [
            "场景帧",
            "本地帧",
            "目标X",
            "目标Y",
            "车顶投影X",
            "车顶投影Y",
            "投影误差px",
            "承托权重",
            "下缘压缩量px",
            "单侧摊宽控制值px",
            "投影浓度",
            "离开高度px",
            "自由曲线高差px",
            "受压曲线高差px",
            "镜头缩放比",
            "最大修形px",
            "接触区外变化px",
            "法线变化",
        ],
        profile,
    ),
]:
    with (D / (filename + ".csv")).open("w", encoding="utf-8-sig", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(columns)
        wr.writerows(rows_out)
with (D / "贴合误差逐帧.csv").open("w", encoding="utf-8-sig", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(
        [
            "场景帧",
            "待机帧",
            "R07权重",
            "R08权重",
            "原弧高",
            "压后弧高",
            "支撑点高度",
            "离顶",
            "支撑线误差",
            "投影误差",
            "区域外差值",
        ]
    )
    writer.writerows(measure)
# Check the evaluated silhouette, not just the displacement controller.
arc_rows = np.asarray(measure, dtype=float)
arc_loop = arc_rows[(arc_rows[:, 0] >= 1053) & (arc_rows[:, 0] <= 1069)]
assert np.all(np.diff(arc_loop[:9, 5]) < 0) and np.all(np.diff(arc_loop[8:, 5]) > 0), arc_loop[:, 5]
assert abs(arc_loop[-1, 4] - arc_loop[-1, 5]) < 0.0001
assert 10.18 < focus[:, 2].max() < 10.21 and 13.8 < focus[:, 7].max() < 14.1
z = np.array(stats)
q = np.array(profile)
report = dict(
    anchor_owner=pin.parent.name,
    anchor_local=list(pin.location),
    roof_surface_distance_bu=separation,
    anchor_drift_bu=float(np.max(np.ptp(fixed_rows[:, 2:5], axis=0))),
    contact_shadow_drift_bu=float(np.max(np.ptp(fixed_rows[:, 7:10], axis=0))),
    max_center_gap_art_px=float(np.max(np.abs(loaded[:, 10]))),
    camera_parallax_under_load_screen_px=float(np.max(loaded[:, 11])),
    close_camera_parallax_under_load_screen_px=float(
        np.max(loaded[(loaded[:, 0] >= 1033) & (loaded[:, 0] <= 1068), 11])
    ),
    frames=len(log),
    active=len(q),
    first_720_frames_active=42,
    exclusive_shadows=True,
    max_shadow_error_px=float(q[:, 6].max()),
    min_area_ratio=float(z[:, 1].min()),
    max_contact_change_px=float(z[:, 0].max()),
    max_upper_px=float(z[:, 3].max()),
    max_depth_px=float(z[:, 4].max()),
    max_normal_delta=float(z[:, 5].max()),
    mount_error=float(z[:, 2].max()),
    zero_outside_idle=True,
    free_frames=len(free_frames),
    max_free_change_px=float(free_frames[:, 11].max()),
    pressure_before_touch=int(np.count_nonzero(free_frames[:, 9])),
    previous_pressure_on_same_frames=int(np.count_nonzero(free_frames[:, 10])),
    min_arc_at_1061_px=float(arc_loop[8, 5]),
    released_arc_at_1069_px=float(arc_loop[-1, 5]),
    progressive_recovery=True,
    max_down_px=float(focus[:, 2].max()),
    max_compression_px=float(focus[:, 7].max()),
    max_edge_drift_under_load_px=float(np.ptp(focus[21:36, 5])),
    close_first_touch=1054,
    close_peak=1061,
    close_release=1069,
    increasing_until_peak=True,
    decreasing_on_lift=True,
    max_edge_fit_px=max(q[8] for q in measure),
    max_air_gap_px=max(q[7] for q in measure),
    F14_arc_reduction=1 - measure[13][5] / measure[13][4],
    number_in_contact=int(np.count_nonzero(rows[:, 9])),
)
(D / "车顶核对.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
print("PASS", report)
