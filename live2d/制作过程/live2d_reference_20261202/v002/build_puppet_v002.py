import hashlib
import json
from mathutils.geometry import delaunay_2d_cdt
from math import radians
from pathlib import Path

import bpy
from mathutils import Vector

WORK = Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v002")
STANDALONE = WORK / "standalone_working.blend"
MANIFEST = WORK / "layers" / "layers.json"
SCENE_NAME = "Live2D｜整片蒙皮 v002"
OWNER = "live2d_reference_20261202_v002"
TOPOLOGY = WORK / "topology.json"
SCALE = 0.01

J = {
    "root": (800, 840),
    "pelvis": (808, 288), "chest": (982, 260), "neck": (1048, 216),
    "head": (1089, 174), "head_tip": (1073, 113),
    "hip_left": (724, 295), "knee_left": (671, 534), "ankle_left": (539, 813), "toe_left": (576, 857),
    "hip_right": (843, 322), "knee_right": (959, 534), "ankle_right": (1099, 821), "toe_right": (1138, 866),
    "shoulder_near": (1046, 239), "elbow_near": (1147, 341), "wrist_near": (1171, 292), "hand_near": (1196, 274),
    "shoulder_far": (1002, 232), "elbow_far": (1117, 288), "wrist_far": (1240, 265), "hand_far": (1265, 258),
}
BONES = [
    ("root", None, "root", (800, 760), "躯干", False),
    ("pelvis", "root", "pelvis", (808, 238), "躯干", True),
    ("chest", "pelvis", "pelvis", "chest", "躯干", True),
    ("neck", "chest", "neck", "head", "躯干", True),
    ("head", "neck", "head", "head_tip", "躯干", True),
    ("thigh_left", "pelvis", "hip_left", "knee_left", "腿", True),
    ("calf_left", "thigh_left", "knee_left", "ankle_left", "腿", True),
    ("foot_left", "calf_left", "ankle_left", "toe_left", "腿", True),
    ("thigh_right", "pelvis", "hip_right", "knee_right", "腿", True),
    ("calf_right", "thigh_right", "knee_right", "ankle_right", "腿", True),
    ("foot_right", "calf_right", "ankle_right", "toe_right", "腿", True),
    ("arm_upper_near", "chest", "shoulder_near", "elbow_near", "手臂", True),
    ("arm_fore_near", "arm_upper_near", "elbow_near", "wrist_near", "手臂", True),
    ("hand_near", "arm_fore_near", "wrist_near", "hand_near", "手臂", True),
    ("arm_upper_far", "chest", "shoulder_far", "elbow_far", "手臂", True),
    ("arm_fore_far", "arm_upper_far", "elbow_far", "wrist_far", "手臂", True),
    ("hand_far", "arm_fore_far", "wrist_far", "hand_far", "手臂", True),
    ("skirt_back", "pelvis", (797, 253), (773, 391), "衣装", True),
    ("skirt_front", "pelvis", (823, 215), (866, 355), "衣装", True),
    ("skirt_bow", "pelvis", (853, 195), (806, 164), "衣装", True),
    ("hair_back", "head", (1033, 125), (989, 186), "头发", True),
    ("hair_front", "head", (1113, 114), (1138, 196), "头发", True),
    ("hair_bow", "head", (1000, 129), (977, 151), "头发", True),
    ("eye", "head", (1109, 181), (1116, 190), "脸部", True),
    ("brow", "head", (1105, 174), (1118, 178), "脸部", True),
    ("mouth", "head", (1111, 220), (1102, 225), "脸部", True),
    ("gun", "hand_near", (1191, 270), (1269, 235), "枪械", True),
    ("hold_far", "gun", "wrist_far", "hand_far", "手臂", False),
]
PALETTES = {"躯干":"THEME04", "腿":"THEME03", "手臂":"THEME02", "衣装":"THEME05",
            "头发":"THEME06", "脸部":"THEME08", "枪械":"THEME07"}
CATEGORY_ORDER = ["腿部", "臀部", "裙摆", "身体", "手臂", "头发", "脸部", "枪械"]

def mark(block):
    block["live2d_owner"] = OWNER
    return block

def point(position, height, z=0.0):
    x, y = J[position] if isinstance(position, str) else position
    return Vector((x * SCALE, (height - y) * SCALE, z))

def smooth(value, start, end):
    t = min(1.0, max(0.0, (value - start) / (end - start)))
    return t * t * (3.0 - 2.0 * t)

def along(x, y, start, end):
    ax, ay = J[start]
    ex, ey = J[end]
    dx, dy = ex - ax, ey - ay
    return ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy) ** 0.5

def blend(a, b, t):
    return ((a, 1.0 - t), (b, t))

def skin(layer, x, y):
    part = layer["id"].lower()
    if part in {"face", "ear", "face_base", "ear_near", "head_base"}:
        return (("head", 1.0),)
    if part.startswith(("eye", "iris", "pupil", "sclera", "eyelash", "lid")):
        return (("eye", 1.0),)
    if part.startswith(("brow", "eyebrow")):
        return (("brow", 1.0),)
    if part.startswith(("mouth", "lip")):
        return (("mouth", 1.0),)
    if part.startswith("hair"):
        if any(s in part for s in ("bow", "ribbon")):
            return blend("head", "hair_bow", smooth(y, 125, 157))
        if any(s in part for s in ("back", "nape", "rear")):
            sway = smooth(y, 135, 192)
            nape_anchor = smooth(y, 171, 194) * (1.0 - smooth(x, 967, 1014))
            return (("neck", nape_anchor), ("head", (1.0 - nape_anchor) * (1.0 - sway)),
                    ("hair_back", (1.0 - nape_anchor) * sway))
        return blend("head", "hair_front", smooth(y, 124, 194))
    if part.startswith("skirt"):
        if any(s in part for s in ("bow", "ribbon")):
            return blend("pelvis", "skirt_bow", smooth(((x - 853)**2 + (y - 195)**2)**0.5, 9, 68))
        skirt = "skirt_back" if any(s in part for s in ("back", "rear", "inner")) else "skirt_front"
        fitted_side_seams = smooth(x, 650, 724) * (1.0 - smooth(x, 882, 962))
        return blend("pelvis", skirt, smooth(y, 212, 320) * fitted_side_seams)
    if part.startswith(("gun", "weapon", "magazine")):
        return (("gun", 1.0),)
    if part in {"pelvis", "hip", "hips", "pelvis_cloth"}:
        return (("pelvis", 1.0),)
    if part.startswith(("torso", "body", "chest", "waist")):
        return blend("pelvis", "chest", smooth(along(x, y, "pelvis", "chest"), 41, 149))
    if part in {"neck", "neck_fill"}:
        return blend("chest", "neck", smooth(along(x, y, "neck", "head"), -10, 21))
    for side in ("left", "right"):
        if side not in part:
            continue
        thigh, calf, foot = (f"{bone}_{side}" for bone in ("thigh", "calf", "foot"))
        if part.startswith(("shoe", "foot")):
            return ((foot, 1.0),)
        if part.startswith(("thigh", "knee", "calf", "shin", "sock", "garter", "leg")):
            k = smooth(along(x, y, f"knee_{side}", f"ankle_{side}"), -24, 25)
            a = smooth(along(x, y, f"ankle_{side}", f"toe_{side}"), -16, 18)
            h = smooth(along(x, y, f"hip_{side}", f"knee_{side}"), -3, 75)
            hem_edge = 1.0 - smooth(x, 653, 684) if side == "left" else smooth(x, 914, 953)
            h *= 1.0 - 0.90 * hem_edge * (1.0 - smooth(y, 372, 431))
            return (("pelvis", (1-k)*(1-h)), (thigh, (1-k)*h), (calf, k*(1-a)), (foot, k*a))
    for side in ("near", "far"):
        if side not in part:
            continue
        upper, fore, hand = (f"{bone}_{side}" for bone in ("arm_upper", "arm_fore", "hand"))
        if part.startswith(("arm", "forearm", "hand", "finger", "cuff", "wrist")):
            # A bisector separates the upper arm and forearm at sharp elbows.
            shoulder, elbow, wrist = (Vector(J[f"{joint}_{side}"]) for joint in ("shoulder", "elbow", "wrist"))
            bisector = ((elbow - shoulder).normalized() + (wrist - elbow).normalized()).normalized()
            elbow_t = smooth((Vector((x, y)) - elbow).dot(bisector), -13, 14)
            wrist_t = smooth(along(x, y, f"wrist_{side}", f"hand_{side}"), -8, 12)
            if part.startswith(("hand", "finger", "cuff", "wrist")):
                elbow_t = 1.0
                wrist_t = smooth(along(x, y, f"wrist_{side}", f"hand_{side}"), -4, 6)
            elif "fore" not in part and "upper" in part:
                wrist_t = 0.0
            s = smooth(along(x, y, f"shoulder_{side}", f"elbow_{side}"), -5, 14)
            return (("chest", (1-elbow_t)*(1-s)), (upper, (1-elbow_t)*s),
                    (fore, elbow_t*(1-wrist_t)), (hand, elbow_t*wrist_t))
    # Categories cover cosmetic overlays that use the same motion as their host.
    category = layer["group"]
    default = {"臀部":"pelvis", "裙摆":"skirt_front", "身体":"chest", "头发":"head", "脸部":"head", "枪械":"gun"}
    if category in default:
        WARNING_IDS.add(part)
        return ((default[category], 1.0),)
    raise ValueError(f"Missing bone binding for {part!r} in {category!r}")

def group_collection(parent, name):
    new = mark(bpy.data.collections.new(name))
    parent.children.link(new)
    return new

def make_rig(scene, collection, height):
    arm = mark(bpy.data.armatures.new("Live2D planar skeleton"))
    rig = mark(bpy.data.objects.new("RIG｜面片骨架", arm))
    collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.select_set(True)
    rig.show_in_front = True
    arm.display_type = 'STICK'
    bpy.ops.object.mode_set(mode='EDIT')
    for name, parent, head, tail, category, deform in BONES:
        bone = arm.edit_bones.new(name)
        bone.head = point(head, height)
        bone.tail = point(tail, height)
        bone.align_roll(Vector((0, 0, 1)))
        if parent:
            bone.parent = arm.edit_bones[parent]
            if name in {"arm_fore_far", "hand_far", "arm_fore_near", "hand_near", "calf_left", "calf_right", "foot_left", "foot_right"}:
                bone.use_connect = (bone.head - bone.parent.tail).length < 1e-6
        bone.use_deform = deform
    bpy.ops.object.mode_set(mode='OBJECT')
    for category, palette in PALETTES.items():
        collection = arm.collections.new(category)
        for name, _, _, _, group, _ in BONES:
            if group == category:
                collection.assign(arm.bones[name])
                arm.bones[name].color.palette = palette
    for pb in rig.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.lock_rotation = (True, True, False)
        pb.lock_location = (False, False, True) if pb.name in {"root", "hold_far"} else (True, True, True)
        pb.lock_scale = (True, True, True)
    for name in ("arm_upper_far", "arm_fore_far"):
        bone = rig.pose.bones[name]
        bone.lock_ik_x, bone.lock_ik_y = True, True
    support = rig.pose.bones["arm_fore_far"].constraints.new("IK")
    support.name = "远手保持握点"
    support.target = rig
    support.subtarget = "hold_far"
    support.chain_count = 2
    support.use_stretch = False
    support.iterations = 128
    grip = rig.pose.bones["hand_far"].constraints.new("COPY_ROTATION")
    grip.name = "握持方向跟随枪体"
    grip.target = rig
    grip.subtarget = "hold_far"
    grip.owner_space = 'POSE'
    grip.target_space = 'POSE'
    rig["使用"] = "姿态模式绕骨骼本地 Z 轴转动。左右以参考画面为准。第 1 帧为原姿势，第 31 帧为屈肘与屈膝试动。"
    rig["远手"] = "hold_far 随枪体移动，由双骨 IK 驱动远侧手臂。移动 hold_far 可校准握点。"
    return rig

def create_material(part, image):
    mat = mark(bpy.data.materials.new(f"{part}｜RGBA"))
    mat.use_nodes = True
    mat.surface_render_method = 'BLENDED'
    mat.use_transparency_overlap = False
    nodes = mat.node_tree.nodes
    nodes.clear()
    tex = nodes.new('ShaderNodeTexImage')
    tex.location = (-520, 70)
    tex.image = image
    tex.interpolation = 'Linear'
    tex.extension = 'CLIP'
    color = nodes.new('ShaderNodeEmission')
    color.location = (-270, 15)
    trans = nodes.new('ShaderNodeBsdfTransparent')
    trans.location = (-270, -120)
    mix = nodes.new('ShaderNodeMixShader')
    mix.location = (-35, 75)
    output = nodes.new('ShaderNodeOutputMaterial')
    output.location = (190, 75)
    links = mat.node_tree.links
    links.new(tex.outputs['Color'], color.inputs['Color'])
    links.new(tex.outputs['Alpha'], mix.inputs[0])
    links.new(trans.outputs[0], mix.inputs[1])
    links.new(color.outputs[0], mix.inputs[2])
    links.new(mix.outputs[0], output.inputs[0])
    return mat

def make_piece(layer, collection, rig, canvas_height, z, shape):
    left, top, right, bottom = layer["bbox"]
    width, height = right - left, bottom - top
    image = mark(bpy.data.images.load(str(MANIFEST.parent / layer["file"]), check_existing=False))
    if tuple(image.size) != (width, height):
        raise ValueError(f"Layer image dimensions differ from bbox: {layer['id']}")
    image.name = f"{layer['id']}.png"
    image.alpha_mode = 'STRAIGHT'
    image.colorspace_settings.name = 'sRGB'
    outline = shape["outline"]
    authored = outline + shape["anchors"]
    positions, _edges, triangles, _verts_ids, _edge_ids, _face_ids = delaunay_2d_cdt(
        [Vector(p) for p in authored], [], [list(range(len(outline)))], 1, 0.00001, False,
    )
    if not triangles or any(len(f) != 3 for f in triangles):
        raise ValueError(f"Invalid contour for {layer['id']}")
    pivot = point(layer["pivot"], canvas_height, z)
    coords = [point((left + x, top + y), canvas_height, z) - pivot for x, y in positions]
    faces = []
    for a, b, c in triangles:
        cross = (coords[b] - coords[a]).cross(coords[c] - coords[a])
        if abs(cross.z) < 1e-8:
            raise ValueError(f"Degenerate triangle on {layer['id']}")
        faces.append((a, b, c) if cross.z > 0 else (a, c, b))
    mesh = mark(bpy.data.meshes.new(f"{layer['id']}｜连续轮廓"))
    mesh.from_pydata(coords, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="Source pixels")
    for loop in mesh.loops:
        x, y = positions[loop.vertex_index]
        uv.data[loop.index].uv = (x / width, 1.0 - y / height)
    mesh.materials.append(create_material(layer["id"], image))
    image.pack()
    order = int(layer["order"])
    obj = mark(bpy.data.objects.new(f"{order+1:02d}｜{layer['name']}", mesh))
    collection.objects.link(obj)
    obj.location = pivot
    obj.parent = rig
    obj["layer_id"] = layer["id"]
    obj["source_bbox"] = list(layer["bbox"])
    obj["source_pivot"] = list(layer["pivot"])
    obj["draw_order"] = order
    obj["hidden_fill_px"] = int(layer.get("hidden_fill_px", 0))
    obj["轮廓点"] = len(outline)
    obj["内部控制点"] = len(shape["anchors"])
    groups = {}
    for i, (x, y) in enumerate(positions):
        weights = [(bone, weight) for bone, weight in skin(layer, left+x, top+y) if weight > 0.0001]
        total = sum(weight for _, weight in weights)
        for bone, weight in weights:
            if bone not in groups:
                groups[bone] = obj.vertex_groups.new(name=bone)
            groups[bone].add([i], weight / total, 'REPLACE')
    mod = obj.modifiers.new("骨骼蒙皮", 'ARMATURE')
    mod.object = rig
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False
    return obj


def make_animation(scene, rig):
    poses = {
        1: {},
        16: {"chest":1.3, "neck":-.55, "head":1.0, "hair_back":2.6, "hair_front":-2.3,
             "hair_bow":-2.5, "skirt_front":1.8, "skirt_back":-1.4, "skirt_bow":2.4,
             "arm_upper_near":1.3, "arm_fore_near":-2.2},
        31: {"chest":0.8, "neck":-0.6, "head":-1.1, "hair_back":-2.0, "hair_front":2.7,
             "hair_bow":2.0, "skirt_front":-2.0, "skirt_back":1.6, "skirt_bow":-2.8,
             "arm_upper_near":4.0, "arm_fore_near":-6.0, "hand_near":1.6,
             "thigh_left":2.5, "calf_left":-7.0, "foot_left":2.8,
             "thigh_right":-2.0, "calf_right":6.5, "foot_right":-2.6},
        46: {"chest":0.4, "neck":0.5, "head":1.0, "hair_front":-1.8,
             "skirt_front":0.7, "skirt_back":-0.8, "skirt_bow":1.1,
             "arm_upper_near":-1.0, "arm_fore_near":2.1, "hand_near":-0.8,
             "thigh_left":0.7, "calf_left":-2.0, "thigh_right":-0.7, "calf_right":2.1},
        61: {},
    }
    animated = sorted({bone for moves in poses.values() for bone in moves})
    for frame, values in poses.items():
        for name in animated:
            pb = rig.pose.bones[name]
            pb.rotation_euler.z = radians(values.get(name, 0.0))
            pb.keyframe_insert(data_path="rotation_euler", index=2, frame=frame, group=name)
    rig.animation_data.action.name = "整片蒙皮｜屈肘、屈膝与回位"
    rig.animation_data.action.use_fake_user = True
    scene.frame_start, scene.frame_end = 1, 61
    scene.render.fps = 24
    scene.timeline_markers.new("原姿势", frame=1)
    scene.timeline_markers.new("呼吸和发丝", frame=16)
    scene.timeline_markers.new("屈肘与屈膝", frame=31)
    scene.timeline_markers.new("回到原姿势", frame=61)
    scene.frame_set(1)


def make_camera(scene, collection, width, height):
    data = mark(bpy.data.cameras.new("原图等比正交镜头"))
    camera = mark(bpy.data.objects.new("正交镜头｜原图画布", data))
    collection.objects.link(camera)
    camera.location = (width * SCALE / 2, height * SCALE / 2, 30)
    camera.rotation_euler = (0, 0, 0)
    data.type = 'ORTHO'
    data.ortho_scale = width * SCALE
    data.clip_end = 100
    data.passepartout_alpha = 0.95
    scene.camera = camera
    scene.render.engine = 'BLENDER_EEVEE_NEXT'
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.filepath = "//puppet_render.png"
    return camera

source = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
shapes = json.loads(TOPOLOGY.read_text(encoding="utf-8-sig"))
width, height = source["canvas"]
layers = sorted(source["layers"], key=lambda item: item["order"])
assert len({layer["id"] for layer in layers}) == len(layers)
assert len({layer["order"] for layer in layers}) == len(layers)

existing = bpy.data.scenes.get(SCENE_NAME)
if existing and existing.get("live2d_owner") != OWNER:
    raise RuntimeError("A user scene already has the intended name")
scene = mark(bpy.data.scenes.new(SCENE_NAME + "｜制作中"))
scene.world = mark(bpy.data.worlds.new("Live2D background"))
bpy.context.window.scene = scene
if existing:
    owned_objects = [o for o in existing.objects if o.get("live2d_owner") == OWNER]
    bpy.data.scenes.remove(existing)
    for obj in owned_objects:
        bpy.data.objects.remove(obj, do_unlink=True)
    for blocks in (bpy.data.collections, bpy.data.meshes, bpy.data.materials, bpy.data.images, bpy.data.armatures, bpy.data.cameras, bpy.data.worlds):
        for block in list(blocks):
            if block.users == 0 and block.get("live2d_owner") == OWNER:
                blocks.remove(block)
scene.name = SCENE_NAME
scene["说明"] = "贴轮廓的整体连续网格，关节带局部加点，透明贴图叠层。Pose Mode 调整骨骼，Tab 查看所选面片网格。"
scene["source_resolution"] = [width, height]
scene["layer_manifest_sha256"] = hashlib.sha256(MANIFEST.read_bytes()).hexdigest()
parts = group_collection(scene.collection, "01｜分层面片")
control = group_collection(scene.collection, "02｜骨架")
stage = group_collection(scene.collection, "03｜预览")
collections = {}
for group in CATEGORY_ORDER + sorted({layer["group"] for layer in layers} - set(CATEGORY_ORDER)):
    collections[group] = group_collection(parts, group)
rig = make_rig(scene, control, height)
WARNING_IDS = set()
objects = [make_piece(layer, collections[layer["group"]], rig, height, i * 0.012, shapes[layer["id"]])
           for i, layer in enumerate(layers)]
make_camera(scene, stage, width, height)
make_animation(scene, rig)

bpy.context.view_layer.objects.active = rig
rig.select_set(True)
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type == 'VIEW_3D':
        space = area.spaces.active
        space.region_3d.view_perspective = 'CAMERA'
        space.region_3d.view_camera_zoom = 11
        space.region_3d.view_camera_offset = (0, 0)
        space.show_region_ui = False
        space.shading.type = 'MATERIAL'
        space.shading.studiolight_background_alpha = 0.0
        space.shading.background_type = 'WORLD'
        space.overlay.show_overlays = False

bpy.data.libraries.write(str(STANDALONE), {scene}, path_remap='NONE', compress=True)
print(json.dumps({"scene": scene.name, "parts": len(objects), "bones": len(rig.data.bones),
                  "vertices": sum(len(o.data.vertices) for o in objects),
                  "triangles": sum(len(o.data.polygons) for o in objects),
                  "groups": {name: len(c.objects) for name, c in collections.items()},
                  "categorical_bindings": sorted(WARNING_IDS), "standalone_bytes": STANDALONE.stat().st_size},
                 ensure_ascii=True))





