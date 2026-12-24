"""Derive the stage 02 animation master. Preserve R03 topology, fixed UVs, weights and pivots."""

import bpy, sys, math, numpy as np, hashlib, json
from pathlib import Path
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from projection import P, projection, interval, channel, occlusion

db = bpy.data
s = bpy.context.scene
r = s["CharacterRig"]
arm = r.data
assert Path(db.filepath).resolve() == (P.parent / "Rev03/Amber_Base.blend").resolve() and not db.actions
assert (
    hashlib.sha256(Path(db.filepath).read_bytes()).hexdigest()
    == "0f1229ebbd11025b39a13de704853c359af5aef41ae3465716667d1213093595"
)
bpy.context.preferences.filepaths.save_version = 0
turn = ["MaterialFrame", "Turn.Hips", "Turn.Head", "Turn.Arms", "Step.L", "Step.R", "Flash"]
bpy.context.view_layer.objects.active = r
r.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
ctl = arm.collections.new("Transitions • 02")
for i, name in enumerate(turn):
    b = arm.edit_bones.new(name)
    b.head = (-0.875, -0.07, 0.43 + i * 0.113)
    b.tail = b.head + Vector((0, 0, 0.075))
    b.parent = arm.edit_bones["Root"]
    b.use_deform = False
    ctl.assign(b)
bpy.ops.object.mode_set(mode="OBJECT")
for n in turn:
    r.pose.bones[n].rotation_mode = "XYZ"
    arm.bones[n].color.palette = "THEME06"


def var(d, k, q):
    v = d.variables.new()
    v.name = k
    v.type = "SINGLE_PROP"
    tg = v.targets[0]
    tg.id = r
    tg.data_path = q


def loc(n, k):
    return 'pose.bones["' + n + '"].location[' + str(k) + "]"


def drive(fc, e, controls):
    d = fc.driver
    d.type = "SCRIPTED"
    for k, q in controls.items():
        var(d, k, q)
    d.expression = e
    return d


def block(n, kind, x, y):
    t = n.nodes.new(kind)
    t.location = x, y
    return t


# Object alpha is driven at the linked instance level, texture alpha is left intact.
for mat in [db.materials["M00_LeftBack"], db.materials["M01_Right"]]:
    t = mat.node_tree
    mix = next(m for m in t.nodes if m.type == "MIX_SHADER")
    start = mix.inputs[0].links[0].from_socket
    info = block(t, "ShaderNodeObjectInfo", -560, 510)
    info.label = "Turn • layer"
    gate = block(t, "ShaderNodeMath", -210, 550)
    gate.operation = "MULTIPLY"
    gate.label = "Coverage × atlas"

    def op(what, x, y, p, q, limit=False):
        a = block(t, "ShaderNodeMath", x, y)
        a.operation = what
        a.use_clamp = limit
        for k, input_ in enumerate((p, q)):
            if isinstance(input_, (int, float)):
                a.inputs[k].default_value = input_
            else:
                t.links.new(input_, a.inputs[k])
        return a.outputs[0]

    def attr(n, x, y):
        a = block(t, "ShaderNodeAttribute", x, y)
        a.attribute_name = n
        return a.outputs["Fac"]

    info.location = (-1930, 1070)
    rgb = block(t, "ShaderNodeSeparateXYZ", -1670, 1290)
    t.links.new(info.outputs["Color"], rgb.inputs[0])
    limit = op(
        "ADD",
        -980,
        1250,
        attr("Coverage", -1390, 1480),
        op("MULTIPLY", -1390, 1240, rgb.outputs[0], 14),
        True,
    )
    fade = op("SUBTRACT", -1360, 960, op("MULTIPLY", -1630, 965, info.outputs["Alpha"], 2.6), 0.8)
    sweep = op("ADD", -981, 948, fade, attr("Sweep", -1320, 764), True)
    coverage = op("MULTIPLY", -610, 960, limit, sweep)
    t.links.new(start, gate.inputs[0])
    t.links.new(coverage, gate.inputs[1])
    t.links.new(gate.outputs[0], mix.inputs[0])


def opacity(n, v):
    primary = ("Step." + n[-1]) if n.startswith(("Shoe", "Sock")) else channel(n)
    if v != "B":
        lo, hi = interval(n, v)
        return f"min(1,max(0,({hi}-t)/{hi - lo:.4f}))", {"t": loc(primary, int(v == "R"))}

    # Underlap the near view for two samples. At exact rest the standard View selector is authoritative.
    def one(varname, side):
        lo, hi = interval(n, side)
        pad = 0.037
        if n.startswith(("Arm", "Sleeve")) and side == "R":
            lo = 0.735
            pad = 0.052
        if n == "Goggles":
            lo = 0.643
            pad = 0.084
        if n.startswith(("Leg", "Band")):
            pad = 0.011
        if n.startswith("Arm") and side == "L":
            lo = 0.702
            pad = 0.029
        if n.startswith(("Hair", "Head.S")):
            pad = 0.015
        return f"min(1,max(0,({varname}-{lo - pad:.4f})/{pad}))"

    return "1 if v==1 else max(" + one("a", "L") + "," + one("b", "R") + ")", {
        "a": loc(primary, 0),
        "b": loc(primary, 1),
        "v": '["View"]',
    }


def depth(n):
    # Insert back-view parts under their corresponding near layers without changing their internal order.
    return (
        6.25 + 0.08 * n
        if n <= 6
        else 23.01 + 0.045 * (n - 7)
        if n <= 12
        else {
            13: 23.32,
            14: 23.45,
            15: 23.56,
            16: 23.72,
            17: 24.25,
            18: 27.21,
            19: 27.38,
            20: 28.18,
            21: 28.4,
            22: 30.25,
            23: 30.57,
        }[n]
    )


for ob in list(s.objects):
    if ob.type != "MESH":
        continue
    v = ob["view"]
    n = ob["slot"][2:]
    me = ob.data
    if v == "B":
        ob.location.y = -0.064 + depth(ob["depth_rank"]) * 0.002
    co = np.empty(len(me.vertices) * 3, "f")
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3).astype("d")
    x = 953.04 + co[:, 0] * 500
    y = 889.245 - co[:, 2] * 500
    for an, data in zip(("Coverage", "Sweep"), occlusion(v, n, x, y)):
        attr = me.attributes.new(an, "FLOAT", "POINT")
        attr.data.foreach_set("value", np.ascontiguousarray(data, dtype="f"))
    if v != "B" and n.startswith(("Prop", "Palm")):
        rest = ob.location.y
        drive(
            ob.driver_add("location", 1),
            f"{rest:.8f} if t<.695 else -.0164",
            {"t": loc("Turn.Arms", int(v == "R"))},
        )
    spec = {"a": loc("MaterialFrame", 0), "b": loc("MaterialFrame", 1), "v": '["View"]'}
    trim = "1 if v==1 else max(0,1-(1-a-b)*13)" if v == "B" else "max(0,1-(a+b)*16)"
    drive(ob.driver_add("color", 0), trim, spec)
    fields = []
    for side in "LR" if v == "B" else v:
        j = int(side == "R")
        to = "B" if v != "B" else side
        dv, step = projection(n, v, to, x, y)
        leg = n.startswith(("Leg.", "Sock.", "Shoe."))
        for name, w in (
            [(channel(n), 1 - step), ("Step." + n[-1], step)]
            if leg and n.startswith("Leg.")
            else [(("Step." + n[-1]) if leg else channel(n), np.ones_like(x))]
        ):
            if v == "B":
                fields.append(
                    (
                        dv * w[:, None],
                        "1-t if v==" + str(j * 2) + " else 0",
                        {"t": loc(name, j), "v": '["View"]'},
                    )
                )
            else:
                fields.append((dv * w[:, None], "t", {"t": loc(name, j)}))
    # Native, typed displacement properties update before skinning, even on random seeking.
    # Each signed displacement is partitioned into two nonnegative edit groups where needed.
    order = 0
    for i, (delta, exp, variables) in enumerate(fields):
        for ax in (0, 2):
            for sign in (-1, 1):
                plane = np.maximum(0, sign * delta[:, ax])
                peak = float(plane.max())
                if peak < 0.000001:
                    continue
                label = "Angle." + str(i) + "." + "XYZ"[ax] + ("+" if sign > 0 else "-")
                vg = ob.vertex_groups.new(name=label)
                # Keep the native Displace strength above Blender's small-value cutoff.
                # The reciprocal scale on its group preserves the exact per-vertex delta.
                for k, w in enumerate(plane / (peak * 128.0)):
                    if w > 0:
                        vg.add([k], float(w), "REPLACE")
                mod = ob.modifiers.new(label, "DISPLACE")
                mod.direction = "XYZ"[ax]
                mod.space = "LOCAL"
                mod.vertex_group = vg.name
                mod.mid_level = 0
                mod.strength = 0.0
                mod.show_expanded = False
                drive(mod.driver_add("strength"), f"({exp})*{128 * peak * sign:.11f}", variables)
                ob.modifiers.move(len(ob.modifiers) - 1, order)
                order += 1
    exp, variables = opacity(n, v)
    drive(ob.driver_add("color", 3), exp, variables)
    gate = next(c.driver for c in ob.animation_data.drivers if "invert_vertex_group" in c.data_path)
    # The existing solo hair and accessory visibility controls stay functional.
    old = gate.expression
    for name, path in variables.items():
        var(gate, name, path)
    gate.expression = "(" + old.replace("view == 1", "view >= 0") + ") and (" + exp + ") > 0.0001"
    assert len(gate.expression) < 250
# Independent graphic event. Hand-authored star and echo strokes, all linked to one local channel.
fx = db.collections.new("04 · Pulse")
db.collections["Amber_Character"].children.link(fx)
cols = [(1.0, 0.12, 0.005, 1), (1.0, 0.56, 0.035, 1), (1.0, 0.98, 0.76, 1)]
materials = []
for i, color in enumerate(cols):
    m = db.materials.new("Pulse " + str(i))
    m.use_nodes = True
    t = m.node_tree
    t.nodes.clear()
    emit = block(t, "ShaderNodeEmission", 0, 0)
    emit.inputs["Color"].default_value = color
    emit.inputs["Strength"].default_value = 1.3
    out = block(t, "ShaderNodeOutputMaterial", 210, 0)
    t.links.new(emit.outputs[0], out.inputs[0])
    materials.append(m)
# Only the outer glints are visible in the occluded back view.
star = [
    (-9, 0),
    (-4, -6),
    (-8, -21),
    (7, -12),
    (26, -42),
    (19, -14),
    (74, -49),
    (35, -12),
    (132, -6),
    (44, 4),
    (66, 18),
    (22, 11),
    (47, 44),
    (10, 15),
    (-1, 29),
    (-2, 9),
]
for v, pt, angle in [("L", (1458, 239), 0.028), ("R", (625, 253), 0.117), ("B", (1001, 184), 0)]:
    verts = []
    faces = []
    mids = []
    sign = -1 if v == "R" else 1

    def add(poly, i, z):
        start = len(verts)
        for x, y in poly:
            x *= sign
            xy = (x * math.cos(angle) - y * math.sin(angle), x * math.sin(angle) + y * math.cos(angle))
            verts.append((xy[0] / 500, z, -xy[1] / 500))
        face = list(range(start, len(verts)))
        faces.append(face[::-1] if sign == 1 else face)
        mids.append(i)

    if v == "B":
        for j in (-1, 1):
            for i, q in enumerate([1, 0.86]):
                add(
                    [
                        (j * 41, -10),
                        (j * 119 * q, -54),
                        (j * 91 * q, -24),
                        (j * 132 * q, -26),
                        (j * 91 * q, -12),
                        (j * 110 * q, 5),
                        (j * 55, 13),
                    ],
                    i + 1,
                    -0.0006 * i,
                )
    else:
        for i, (sx, sy) in enumerate([(1.0, 1.0), (0.77, 0.66), (0.56, 0.43)]):
            add([(x * sx, y * sy) for x, y in star], i, -0.00045 * i)
        for j, (x, y, l, d) in enumerate(
            [(84, 19, 32, 10), (62, -28, 35, -12), (30, 39, 19, 12), (120, -18, 20, -4)]
        ):
            add(
                [
                    (x, y),
                    (x + l * 0.42, y + d * 0.45 - 1.9),
                    (x + l, y + d),
                    (x + l * 0.4, y + d * 0.5 + 1.7),
                ],
                j % 2,
                -0.0003,
            )
    me = db.meshes.new("Pulse." + v)
    me.from_pydata(verts, [], faces)
    me.update()
    for m in materials:
        me.materials.append(m)
    for poly, i in zip(me.polygons, mids):
        poly.material_index = i
    o = db.objects.new("Pulse." + v, me)
    fx.objects.link(o)
    o.parent = r
    o["view"] = v
    o["fx"] = True
    o.location = ((pt[0] - 953.04) / 500, 0.008 if v == "B" else -0.075, (889.245 - pt[1]) / 500)
    vg = o.vertex_groups.new(name=("" if v == "L" else v + ".") + ("Chest" if v == "B" else "Grip"))
    vg.add(list(range(len(verts))), 1.0, "REPLACE")
    deform = o.modifiers.new("Pulse • motion", "ARMATURE")
    deform.object = r
    vg = o.vertex_groups.new(name="ViewMask")
    mask = o.modifiers.new("Event", "MASK")
    mask.vertex_group = vg.name
    for i in (0, 2):
        drive(o.driver_add("scale", i), "max(.01,t)", {"t": loc("Flash", 0)})
    drive(
        mask.driver_add("invert_vertex_group"),
        "v==" + str("LBR".index(v)) + " and t>0.001",
        {"v": '["View"]', "t": loc("Flash", 0)},
    )
guide = db.texts["Amber · 操作说明"]
guide.write(
    "\n\n第二阶段　／　十段动作见同目录 Animations。\nMaterialFrame、Turn.Hips、Turn.Head、Turn.Arms 和 Step.L/R 分别控制换角进度。局部 X 走左视至正背，Y 走右视至正背。Flash 的 X 控制独立事件。\n所有角度均从相同静止姿态开始。位置驱动在各实例求值，贴图、UV 和权重沿用 R03。"
)
r["Revision"] = "Stage02 / R03"
s.render.image_settings.compression = 18
s.frame_set(1)
r["View"] = 0
r.update_tag()
bpy.context.view_layer.update()
assert not db.actions and not db.libraries
print(
    "CHECK",
    len(arm.bones),
    len(db.meshes),
    [
        (o.name, o.color[3], len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.vertices))
        for o in s.objects
        if o.name.endswith("_Shorts")
    ],
)
bpy.ops.wm.save_as_mainfile(filepath=str(P / "Amber_Base.blend"), compress=True, relative_remap=False)
