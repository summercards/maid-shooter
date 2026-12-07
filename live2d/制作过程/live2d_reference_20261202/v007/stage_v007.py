"""Edit the v006 rig in place on a staged copy while preserving non-skirt actions."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

root = Path(__file__).resolve().parent
arguments = argparse.ArgumentParser()
arguments.add_argument("--manifest", type=Path)
arguments.add_argument("--topology", type=Path)
arguments.add_argument("--draft", action="store_true")
args = arguments.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
scene = bpy.context.scene
assert scene.name == "Live2D｜背面开枪循环 v006"
rig, = [obj for obj in scene.objects if obj.type == "ARMATURE"]
assert rig.animation_data.action.name == scene["开枪动作"]
scene.frame_set(1)
parts = {obj["layer_id"]: obj for obj in scene.objects if "layer_id" in obj}
old_skin = root.parent / "v006/build_high_v006.py"
common = old_skin.read_text(encoding="utf-8").split('source = json.loads', maxsplit=1)[0]
assert 'def make_camera' in common and 'bpy.data.libraries.write' not in common
base = {}
exec(compile(common, str(old_skin), "exec"), base)
base["CONTACT"] = json.loads((root.parent / "v006/cloth_contacts.json").read_text(encoding="utf-8"))
base["LIFT_PROFILE"] = json.loads((root.parent / "v006/high_lift_profile.json").read_text(encoding="utf-8"))
base["WARNING_IDS"] = set()
original_skin = base["skin"]
point, smooth, mix_fields = (base[k] for k in ("point", "smooth", "mix_fields"))
height = 941
fire = rig.animation_data.action
review = scene["高抬动作对象"]
idle = scene["待机动作对象"]
new_bones = {
    "skirt_gap_tab": ((792, 332), (799, 410), "skirt_back", "裙摆｜后侧"),
    "petticoat_back": ((803, 217), (801, 300), "pelvis", "裙摆｜后衬"),
    "petticoat_back_l": ((733, 255), (688, 325), "petticoat_back", "裙摆｜后衬"),
    "petticoat_back_r": ((867, 262), (921, 347), "petticoat_back", "裙摆｜后衬"),
}
bpy.context.view_layer.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
for name, (start, end, parent, group) in new_bones.items():
    bone = rig.data.edit_bones.new(name)
    bone.head = point(start, height)
    bone.tail = point(end, height)
    bone.parent = rig.data.edit_bones[parent]
    bone.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")
for name, (_, _, _, group) in new_bones.items():
    collection = rig.data.collections.get(group)
    if collection is None:
        collection = rig.data.collections.new(group)
    collection.assign(rig.data.bones[name])
    rig.pose.bones[name].rotation_mode = "XYZ"

def layer_skin(layer, x, y):
    if layer["id"] == "skirt_lace_back":
        tip = smooth(y, 238, 337)
        left = (1 - smooth(x, 746, 810)) * tip
        right = smooth(x, 821, 884) * tip
        center = (1 - left - right) * smooth(y, 218, 265)
        return (("petticoat_back_l", left), ("petticoat_back_r", right),
                ("petticoat_back", center), ("pelvis", 1-left-right-center))
    return original_skin(layer, x, y)

base["skin"] = layer_skin

def replace_image(obj, row):
    image = bpy.data.images.load(str(args.manifest.parent / row["file"]), check_existing=False)
    image.alpha_mode = "STRAIGHT"
    image.colorspace_settings.name = "sRGB"
    assert tuple(image.size) == (row["bbox"][2] - row["bbox"][0], row["bbox"][3] - row["bbox"][1])
    image.pack()
    source = next(n for n in obj.active_material.node_tree.nodes if n.type == "TEX_IMAGE")
    old = source.image
    lx, ty, rx, by = obj["source_bbox"]
    nl, nt, nr, nb = row["bbox"]
    if (lx, ty, rx, by) != (nl, nt, nr, nb):
        for uv in obj.data.uv_layers.active.data:
            x, y = lx + uv.uv.x * (rx-lx), ty + (1-uv.uv.y)*(by-ty)
            uv.uv = ((x-nl)/(nr-nl), 1-(y-nt)/(nb-nt))
    source.image = image
    if old.users == 0:
        bpy.data.images.remove(old)
    image.name = f'{row["id"]}.png'
    obj["source_bbox"] = list(row["bbox"])

if args.manifest is not None:
    assert args.topology is not None
    manifest = json.loads(args.manifest.read_text(encoding="utf-8-sig"))
    rows = {row["id"]: row for row in manifest["layers"]}
    topology = json.loads(args.topology.read_text(encoding="utf-8-sig"))
    base["MANIFEST"] = args.manifest
    collections = {row_id: parts[row_id].users_collection[0] for row_id in ("pelvis","skirt_back")}
    # Toile depth places both far-side skirt sheets behind all moving body sheets.
    # Preserve the v006 XYZ coordinates of every body and footwear mesh.
    depths = {"pelvis": .018, "skirt_lace_back": 0.005}
    previous_pelvis = parts.pop("pelvis")
    bpy.data.objects.remove(previous_pelvis, do_unlink=True)
    for row_id in ("pelvis", "skirt_lace_back"):
        if row_id not in rows:
            assert row_id != "pelvis"
            continue
        part = base["make_piece"](rows[row_id], collections.get(row_id, collections["skirt_back"]),
                                  rig, height, depths[row_id], topology[row_id])
        parts[row_id] = part
    for row_id in ("leg_left", "leg_right", "skirt_back", "skirt_front", "skirt_lace", "skirt_edge", "torso"):
        if rows[row_id].get("replace_v006_raster"):
            replace_image(parts[row_id], rows[row_id])
    for row_id, row in rows.items():
        part = parts[row_id]
        part["draw_order"] = row["order"]
        part.name = f'{row["order"]+1:02d}｜{row["name"]}'
    scene["layer_manifest_sha256"] = hashlib.sha256(args.manifest.read_bytes()).hexdigest()

def pack_lift_rasters(directory):
    sha = {}
    for key in ("leg_left","leg_right","pelvis"):
        file = directory/f"{key}_lift.png"
        if not file.is_file():
            continue
        part = parts[key]
        nodes = part.active_material.node_tree
        source = next(n for n in nodes.nodes if n.type=="TEX_IMAGE")
        emission = next(n for n in nodes.nodes if n.type=="EMISSION")
        image = bpy.data.images.load(str(file),check_existing=False)
        image.name=f"{key}｜抬摆去旧阴影"
        image.alpha_mode="STRAIGHT"
        image.colorspace_settings.name="sRGB"
        assert tuple(image.size)==tuple(source.image.size), (file,tuple(image.size),tuple(source.image.size))
        image.pack()
        lift=nodes.nodes.new("ShaderNodeTexImage")
        lift.name="抬摆时的大腿原色贴图"
        lift.label=lift.name
        lift.image=image
        lift.interpolation=source.interpolation
        lift.extension=source.extension
        lift.location=(-520,-235)
        blend=nodes.nodes.new("ShaderNodeMixRGB")
        blend.name="裙摆抬起时淡出旧衬裙投影"
        blend.label=blend.name
        blend.location=(-262,232)
        nodes.links.new(source.outputs["Color"],blend.inputs[1])
        nodes.links.new(lift.outputs["Color"],blend.inputs[2])
        nodes.links.new(blend.outputs[0],emission.inputs["Color"])
        opacity=next(n for n in nodes.nodes if n.type=="MIX_SHADER")
        opacity_blend=nodes.nodes.new("ShaderNodeMix")
        opacity_blend.name="抬摆时显露原画裤口"
        opacity_blend.data_type="FLOAT"
        opacity_blend.location=(-235,-264)
        nodes.links.new(source.outputs["Alpha"],opacity_blend.inputs[2])
        nodes.links.new(lift.outputs["Alpha"],opacity_blend.inputs[3])
        nodes.links.new(opacity_blend.outputs[0],opacity.inputs[0])
        gate=nodes.nodes.new("ShaderNodeValue")
        gate.name="提摆渐显"
        gate.location=(-690,-242)
        nodes.links.new(gate.outputs[0],blend.inputs[0])
        nodes.links.new(gate.outputs[0],opacity_blend.inputs[0])
        driver=gate.outputs[0].driver_add("default_value").driver
        driver.expression="min(1.0,max(0.0,(lift-0.03)/0.19))"
        var=driver.variables.new()
        var.name="lift"
        var.type="TRANSFORMS"
        target=var.targets[0]
        target.id=rig
        target.bone_target="skirt_lift_outer"
        target.transform_type="LOC_Y"
        target.transform_space="LOCAL_SPACE"
        sha[key]=hashlib.sha256(file.read_bytes()).hexdigest()
    if sha:
        scene["抬摆阴影贴图指纹"] = json.dumps(sha,sort_keys=True)
    return sha

if not args.draft:
    alternate=pack_lift_rasters(root/"lift_rasters")
    print("packed moving cast-shadow corrections", alternate)

back = parts["skirt_back"]
left, top, right, bottom = back["source_bbox"]
gap_group = back.vertex_groups.new(name="skirt_gap_tab")
for v in back.data.vertices:
    x = back["source_pivot"][0] + v.co.x * 100
    y = back["source_pivot"][1] - v.co.y * 100
    weight = (smooth(x, 756, 780) * (1-smooth(x, 826, 855))
              * smooth(y, 335, 392)) * 0.93
    if weight < 0.001:
        continue
    for slot in tuple(v.groups):
        group = back.vertex_groups[slot.group]
        group.add([v.index], slot.weight * (1-weight), "REPLACE")
    gap_group.add([v.index], weight, "REPLACE")

def lift_far_hem(obj, left_weight, center_weight, control):
    # Let the swinging far edge lift while its seam behind the waist stays fixed.
    keys = obj.data.shape_keys
    if keys is None:
        obj.shape_key_add(name="Basis", from_mix=False)
        key = obj.shape_key_add(name="后摆抬掀", from_mix=False)
        driver = key.driver_add("value").driver
        driver.expression = "min(1.0,max(0.0,height/0.30))"
        variable = driver.variables.new()
        variable.name = "height"
        variable.type = "TRANSFORMS"
        target = variable.targets[0]
        target.id = rig
        target.bone_target = control
        target.transform_type = "LOC_Y"
        target.transform_space = "LOCAL_SPACE"
    else:
        key = keys.key_blocks["高抬版型"]
        driver = keys.animation_data.drivers[0].driver
        driver.variables[0].targets[0].bone_target = control
    refx, refy = obj["source_pivot"]
    seeds = []
    locks = []
    for v in obj.data.vertices:
        x, y = refx + v.co.x * 100, refy - v.co.y * 100
        left = 1-smooth(x, 711, 792)
        freedom = (1-smooth(x, 891, 923)) * (1-smooth(y, 404, 431))
        distance = max(0, y-228) * (left_weight*left + center_weight*(1-left)) * freedom
        seeds.append(distance * .01)
        locks.append(smooth(x, 885, 936))
    for vertex, shift in zip(obj.data.vertices, base["prevent_cloth_folds"](obj.data, seeds, locks)):
        key.data[vertex.index].co.y = vertex.co.y + shift
    obj["lift_control"] = control

def roll_left_edge(obj, strength):
    key = obj.data.shape_keys.key_blocks["高抬版型"]
    refx,refy = obj["source_pivot"]
    profile = []
    locks = []
    for v in obj.data.vertices:
        x, y = refx+v.co.x*100, refy-v.co.y*100
        left_arc = smooth(x,641,690) * (1-smooth(x,742,797))
        local_uplift = left_arc*strength*max(0,y-201)
        profile.append(key.data[v.index].co.y-v.co.y + local_uplift*.01)
        locks.append(smooth(x,873,922))
    for v, shift in zip(obj.data.vertices,base["prevent_cloth_folds"](obj.data,profile,locks)):
        key.data[v.index].co.y = v.co.y+shift

roll_left_edge(parts["skirt_front"], .48)
roll_left_edge(parts["skirt_lace"], .50)
lift_far_hem(back, .34, .05, "skirt_lift_outer")
if "skirt_lace_back" in parts:
    lift_far_hem(parts["skirt_lace_back"], .29, .10, "skirt_lift_inner")

# The inherited wide idle twist pinched the right bias tape around frame 37.
# Keep the idle cadence and bias tape attachment, soften just the skirt channels.
for curve in idle.fcurves:
    if curve.data_path.startswith(('pose.bones["skirt_', 'pose.bones["petticoat')) and "skirt_lift" not in curve.data_path:
        for k in curve.keyframe_points:
            k.co.y *= .54
            k.handle_left.y *= .54
            k.handle_right.y *= .54

def translate(name, x, y, frame):
    base["set_plane_translation"](rig.pose.bones[name], x*0.01, y*0.01, frame)

def rotate(name, angle, frame):
    bone = rig.pose.bones[name]
    bone.rotation_euler.z = math.radians(angle)
    bone.keyframe_insert(data_path="rotation_euler", index=2, frame=frame, group=name)

def remove_keys(action, bone_prefix):
    for curve in list(action.fcurves):
        if not curve.data_path.startswith('pose.bones["'):
            continue
        bone = curve.data_path.split('"')[1]
        if bone.startswith(bone_prefix):
            action.fcurves.remove(curve)

rig.animation_data.action = fire
remove_keys(fire, ("skirt_", "petticoat"))
# Art direction derives from the first rear shot in source frames 18–30.
outer = (0, .035, .20, .57, 1, .91, .70, .38, .17, .04, -.06, 0, 0)
lining = (0, 0, .055, .28, .72, 1, .93, .64, .32, .10, -.07, 0, 0)
rear = (0, .055, .23, .61, 1, .84, .60, .38, .14, -.08, -.12, 0, 0)
aft_lace = (0, 0, .06, .28, .68, 1, .92, .72, .39, .12, -.05, 0, 0)
tab = (0, .12, .32, .70, 1, .92, .53, .19, -.20, -.30, -.12, 0, 0)
ribbon = (0, .24, .80, 1, .62, .08, -.53, -.57, -.20, .12, .08, 0, 0)
for i, (shell, pale, back_red, back_pale, gap, bow) in enumerate(zip(outer, lining, rear, aft_lace, tab, ribbon)):
    frame = i+1
    for name, x, y, angle in (
        ("skirt_yoke", -2.8*shell, 3.3*shell, -3.2*shell),
        ("skirt_front", 0, 0, -1.2*shell),
        ("skirt_front_l", -13.8*shell, 5.5*shell, -11.5*shell),
        ("skirt_front_c", -3.8*shell, 6.2*shell, 2.6*shell),
        ("skirt_front_r", -2.8*shell, 3.4*shell, 3.9*shell),
        ("petticoat", 0, 0, -.65*pale),
        ("petticoat_l", -9*pale, 7.0*pale, -8.8*pale),
        ("petticoat_c", -2.8*pale, 4.1*pale, 2.2*pale),
        ("petticoat_r", -1.8*pale, 2.8*pale, 3.1*pale),
        ("skirt_back", -2.0*back_red, 1.5*back_red, -1.70*back_red),
        ("skirt_back_l", -12.5*back_red, 10.2*back_red, -6.7*back_red),
        ("skirt_back_r", 1.1*back_red, 3.1*back_red, 2.55*back_red),
        ("petticoat_back", -3.2*back_pale, 4.6*back_pale, -1.0*back_pale),
        ("petticoat_back_l", -10.2*back_pale, 13.2*back_pale, -5.6*back_pale),
        ("petticoat_back_r", 2.2*back_pale, 2.5*back_pale, 3.2*back_pale),
        ("skirt_gap_tab", 6.9*gap, 17.0*gap, -8.8*gap),
        ("skirt_bow", 0, 0, -7.5*bow),
    ):
        translate(name, x, y, frame)
        rotate(name, angle, frame)
    translate("skirt_lift_outer", 0., 25.4*max(0,shell), frame)
    translate("skirt_lift_inner", 0., 24.2*max(0,pale), frame)

fire.name = "背面射击｜四层裙摆 12 帧循环"
scene["开枪动作"] = fire.name
scene["开枪循环"] = "第 1 帧是原图裙姿，第 12 帧裙骨回位，第 13 帧为接缝"
scene["裙层深度"] = "红后裙〈白后衬〈腰臀底片／双腿〈白前衬〈红前裙〈右侧包边"
scene["参考来源"] = "参考视频第 15 帧附近作为起势，第 22 帧看提摆节拍，图 3 最接近第 39 帧。源片 24 帧每秒，零基编号。"
scene["裙摆说明"] = "外裙先抬，衬裙滞后，画面右侧固定段随右腿。腿间垂片骨 skirt_gap_tab。"
scene["说明"] = "采用 v006 身体、腿部和脚步曲线。四层裙装各有独立控制。"
scene.timeline_markers.clear()
for frame, label in ((1,"原图裙姿"), (3,"射击峰值"), (5,"红外裙外甩到顶"), (6,"浅衬裙跟上"),
                     (9,"垂片反摆"), (12,"裙骨回位")):
    scene.timeline_markers.new(label, frame=frame)

# Put the new far-side sheet and the lower tab under explicit control in all actions.
for action, end, frames in ((idle, 97, (1, 25, 49, 73, 97)),
                            (review, 49, (1, 11, 16, 21, 32, 39, 49))):
    rig.animation_data.action = action
    for frame in frames:
        if action == idle:
            sway = math.sin(2*math.pi*(frame-1)/(end-1)) if frame not in (1,end) else 0
        else:
            sway = {1:0,11:.32,16:.86,21:1,32:.72,39:.29,49:0}[frame]
        for name, x, y, angle in (
            ("petticoat_back", -2.2*sway, 4.5*sway, -.95*sway),
            ("petticoat_back_l", -4.4*sway, 8.4*sway, -2.2*sway),
            ("petticoat_back_r", 1.8*sway, 4.0*sway, 2.0*sway),
            ("skirt_gap_tab", 4.0*sway, 11.0*sway, -5.5*sway),
        ):
            translate(name, x, y, frame)
            rotate(name, angle, frame)

rig.animation_data.action = fire
scene.frame_start, scene.frame_end = 1, 12
scene.name = "Live2D｜背面射击循环 v007"
scene.frame_set(1)
stage = root / ("draft_v007.blend" if args.draft else "live2d_reference_puppet_v007.blend")
bpy.ops.wm.save_as_mainfile(filepath=str(stage), compress=True)
print(json.dumps({"stage": str(stage), "bones":len(rig.data.bones), "layers":len(parts)}, ensure_ascii=True))

