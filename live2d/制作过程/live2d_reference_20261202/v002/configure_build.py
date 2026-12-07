from pathlib import Path

root = Path(__file__).resolve().parent
script = (root.parent / "build_puppet_final.py").read_text(encoding="utf-8-sig")

def replace(old, new):
    global script
    if old not in script:
        raise ValueError(old)
    script = script.replace(old, new, 1)

def replace_function(name, until, body):
    global script
    begin = script.index("\ndef " + name + "(") + 1
    end = script.index("\ndef " + until + "(", begin)
    script = script[:begin] + body.strip() + "\n\n" + script[end:]

replace("from array import array\n", "from mathutils.geometry import delaunay_2d_cdt\n")
replace('ShellStorm2-work/live2d_reference_20261202")', 'ShellStorm2-work/live2d_reference_20261202/v002")')
replace('SCENE_NAME = "Live2D｜参考图面片"', 'SCENE_NAME = "Live2D｜整片蒙皮 v002"')
replace('OWNER = "live2d_reference_20261202"', 'OWNER = "live2d_reference_20261202_v002"')
replace('SCALE = 0.01', 'TOPOLOGY = WORK / "topology.json"\nSCALE = 0.01')
replace('    ("gun", "hand_near", (1191, 270), (1269, 235), "枪械", True),',
        '    ("gun", "hand_near", (1191, 270), (1269, 235), "枪械", True),\n'
        '    ("hold_far", "gun", "wrist_far", "hand_far", "手臂", False),')
replace("            bone.parent = arm.edit_bones[parent]\n", '''            bone.parent = arm.edit_bones[parent]
            if name in {"arm_fore_far", "hand_far", "arm_fore_near", "hand_near", "calf_left", "calf_right", "foot_left", "foot_right"}:
                bone.use_connect = (bone.head - bone.parent.tail).length < 1e-6
''')
replace('if pb.name == "root" else', 'if pb.name in {"root", "hold_far"} else')
replace('    rig["使用"] = "姿态模式绕骨骼本地 Z 轴转动。左右以参考画面为准。帧 1 为静止，帧 25 为关节测试。"\n', '''    for name in ("arm_upper_far", "arm_fore_far"):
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
''')
replace("tex.interpolation = 'Closest'", "tex.interpolation = 'Linear'")
replace_function("make_piece", "make_animation", r'''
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
        [Vector(p) for p in authored], [], [list(range(len(outline)))], 0.00001, False, 
    ) if False else delaunay_2d_cdt(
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
'''.replace("""    positions, _edges, triangles, _verts_ids, _edge_ids, _face_ids = delaunay_2d_cdt(
        [Vector(p) for p in authored], [], [list(range(len(outline)))], 0.00001, False, 
    ) if False else delaunay_2d_cdt(
""", """    positions, _edges, triangles, _verts_ids, _edge_ids, _face_ids = delaunay_2d_cdt(
"""))
replace_function("make_animation", "make_camera", r'''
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
''')
replace('source = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))',
        'source = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))\nshapes = json.loads(TOPOLOGY.read_text(encoding="utf-8-sig"))')
replace('scene["说明"] = "透明贴图三角面片 · 画面左右 · 正交镜头 · 层顺序由面片深度决定"',
        'scene["说明"] = "贴轮廓的整体连续网格，关节带局部加点，透明贴图叠层。Pose Mode 调整骨骼，Tab 查看所选面片网格。"')
replace('rig, height, i * 0.012)\n           for', 'rig, height, i * 0.012, shapes[layer["id"]])\n           for')
replace('arm.display_type = \'STICK\'', 'arm.display_type = \'STICK\'')
(root / "build_puppet_v002.py").write_text(script, encoding="utf-8")
smoke = script.replace('WORK / "layers" / "layers.json"', 'WORK.parent / "layers" / "layers.json"')
smoke = smoke.replace('WORK / "topology.json"', 'WORK / "topology_smoke.json"')
smoke = smoke.replace('WORK / "standalone_working.blend"', 'WORK / "standalone_smoke.blend"')
(root / "build_smoke_v002.py").write_text(smoke, encoding="utf-8")

