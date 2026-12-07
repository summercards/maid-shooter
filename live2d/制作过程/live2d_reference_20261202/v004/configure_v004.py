from pathlib import Path
root=Path(__file__).resolve().parent
s=(root.parent/"v003/build_puppet_v003.py").read_text("utf-8-sig")

def repl(a,b):
    global s
    if a not in s:
        raise ValueError(a)
    s=s.replace(a,b,1)

repl("live2d_reference_20261202/v003","live2d_reference_20261202/v004")
repl("Live2D｜双脚支撑待机 v003","Live2D｜背面开枪循环 v004")
repl("live2d_reference_20261202_v003","live2d_reference_20261202_v004")
repl('def make_animation(scene, rig):','def make_idle_animation(scene, rig):')
repl('("root", "hold_far")', '("root", "hold_far")') if False else None
repl('if pb.name in {"root", "hold_far", "pelvis", "bust", "foot_left", "foot_right"} else',
     'if pb.name in {"root", "hold_far", "pelvis", "bust", "chest", "skirt_front_l", "skirt_front_c", "skirt_front_r", "petticoat_l", "petticoat_c", "petticoat_r", "foot_left", "foot_right"} else')
i=s.index("def make_camera(")
s=s[:i]+'''def put_flash_sprite(layer, rig, collection, height):
    image = mark(bpy.data.images.load(str(WORK / layer["file"]), check_existing=False))
    image.alpha_mode = 'STRAIGHT'
    image.pack()
    width, rows = image.size
    sx,sy = layer["pivot"]
    step = layer["px_scale"] * SCALE
    mesh = mark(bpy.data.meshes.new(layer["key"]+"｜参考闪光"))
    verts = [((x-sx)*step,(sy-y)*step,0) for x,y in ((0,rows),(width,rows),(width,0),(0,0))]
    mesh.from_pydata(verts, [], [(0,1,2,3)])
    uv = mesh.uv_layers.new(name="Source pixels")
    for i,(u,v) in enumerate(((0,0),(1,0),(1,1),(0,1))):
        uv.data[i].uv=(u,v)
    mat = create_material(layer["key"],image)
    nt=mat.node_tree
    mix=next(n for n in nt.nodes if n.type=="MIX_SHADER")
    tex=next(n for n in nt.nodes if n.type=="TEX_IMAGE")
    opacity=nt.nodes.new('ShaderNodeMath')
    opacity.name="闪光强度"
    opacity.operation='MULTIPLY'
    opacity.location = (-275,225)
    nt.links.new(tex.outputs["Alpha"],opacity.inputs[0])
    nt.links.new(opacity.outputs[0],mix.inputs[0])
    driver=opacity.inputs[1].driver_add("default_value").driver
    driver.type='AVERAGE'
    value=driver.variables.new()
    value.name='opacity'
    value.type='SINGLE_PROP'
    value.targets[0].id=rig
    value.targets[0].data_path=f'["{layer["key"]}"]'
    mesh.materials.append(mat)
    obj=mark(bpy.data.objects.new(layer["key"],mesh))
    collection.objects.link(obj)
    obj.parent=rig
    obj.location=point((1291,236),height,0.8 if layer["key"]=="flash_impact" else 0.81)
    grp=obj.vertex_groups.new(name="gun")
    grp.add([0,1,2,3],1.0,'REPLACE')
    ar=obj.modifiers.new("枪体随动",'ARMATURE')
    ar.object=rig
    obj["reference_source_frame"]=layer["frame_zero_based"]
    obj["flash_key"]=layer["key"]

def set_plane_translation(pb, x, y, frame):
    local = pb.bone.matrix_local.to_3x3().inverted() @ Vector((x,y,0))
    pb.location = local
    for axis in (0,1):
        pb.keyframe_insert(data_path="location",index=axis,frame=frame,group=pb.name)

def make_fire_animation(scene, rig, flash_collection, height):
    for prop in ("flash_impact","flash_bloom"):
        rig[prop]=0.
        rig.id_properties_ui(prop).update(min=0.,max=1.,description="随枪体移动的背视闪光明暗")
        rig.keyframe_insert(data_path=f'["{prop}"]',frame=1,group="参考闪光")
        rig.keyframe_insert(data_path=f'["{prop}"]',frame=97,group="参考闪光")
    idle=rig.animation_data.action
    idle.name="背面待机｜双脚支撑"
    scene["待机动作"] = idle.name
    scene["待机范围"] = [1,97]
    for layer in json.loads((WORK/"flash_assets.json").read_text("utf8")):
        put_flash_sprite(layer,rig,flash_collection,height)

    rig.animation_data.action=None
    # The rear clip's first two impact peaks are 12 source frames apart.
    # Upper-body compression leads, then the garment and blouse settle in order.
    recoil=(0.0,0.64,1.0,0.72,0.40,0.12,-0.19,-0.29,-0.21,-0.10,-0.02,0.0,0.0)
    outer =(0.0,0.10,0.35,0.68,1.00,0.76,0.22,-0.47,-0.67,-0.38,-0.15,0.0,0.0)
    inner =(0.0,0.0,0.13,0.37,0.64,0.92,0.72,0.25,-0.37,-0.55,-0.30,-0.09,0.0)
    ribbon=(0.0,0.24,0.80,1.0,0.62,0.08,-0.53,-0.57,-0.20,0.12,0.08,0.0,0.0)
    blouse=(0.0,-0.16,-0.55,-0.83,-0.61,0.26,0.84,0.46,-0.22,-0.30,-0.13,0.0,0.0)
    for i,(kick, shell, lining, bow, chest_follow) in enumerate(zip(recoil,outer,inner,ribbon,blouse)):
        frame=i+1
        set_plane_translation(rig.pose.bones["pelvis"],-0.021*kick,-0.039*max(kick,0),frame)
        set_plane_translation(rig.pose.bones["chest"],-0.116*kick,-0.039*kick,frame)
        set_plane_translation(rig.pose.bones["bust"],-0.018*chest_follow,0.044*chest_follow,frame)
        set_plane_translation(rig.pose.bones["skirt_front_l"],-0.039*shell,0.052*shell,frame)
        set_plane_translation(rig.pose.bones["skirt_front_c"],-0.026*shell,0.087*shell,frame)
        set_plane_translation(rig.pose.bones["skirt_front_r"],-0.020*shell,0.039*shell,frame)
        set_plane_translation(rig.pose.bones["petticoat_l"],-0.032*lining,0.041*lining,frame)
        set_plane_translation(rig.pose.bones["petticoat_c"],-0.018*lining,0.068*lining,frame)
        set_plane_translation(rig.pose.bones["petticoat_r"],-0.012*lining,0.032*lining,frame)
        rotation={
            "pelvis":-0.62*kick, "chest":-0.80*kick, "neck":0.88*kick,
            "head":-1.58*kick+1.08*bow,
            "arm_upper_near":-4.3*kick, "arm_fore_near":7.4*kick,
            "hand_near":2.05*kick,
            "skirt_front":-0.68*shell, "skirt_front_l":-7.1*shell,
            "skirt_front_c":2.4*shell, "skirt_front_r":4.0*shell,
            "petticoat":-0.44*lining, "petticoat_l":-5.1*lining,
            "petticoat_c":1.9*lining, "petticoat_r":3.0*lining,
            "skirt_back":-1.55*lining, "skirt_back_l":-4.4*lining,
            "skirt_back_r":2.85*lining, "skirt_bow":-7.5*bow,
            "hair_back":-2.8*bow, "hair_front":2.2*bow, "hair_bow":-3.1*bow,
            "bust":2.85*chest_follow,
        }
        for name, angle in rotation.items():
            pb=rig.pose.bones[name]
            pb.rotation_euler.z=radians(angle)
            pb.keyframe_insert(data_path="rotation_euler",index=2,frame=frame,group=name)
        rig["flash_impact"]=0.82 if frame==2 else 0.
        rig["flash_bloom"]=1.0 if frame==3 else 0.18 if frame==4 else 0.
        for prop in ("flash_impact","flash_bloom"):
            rig.keyframe_insert(data_path=f'["{prop}"]',frame=frame,group="参考闪光")
    action=rig.animation_data.action
    action.name="背面开枪｜12 帧循环"
    action.use_fake_user=True
    # Flash is sampled as exposure on a single animation frame.
    for curve in action.fcurves:
        if curve.data_path.startswith('["flash_'):
            for key in curve.keyframe_points:
                key.interpolation='CONSTANT'
    scene["开枪动作"]=action.name
    scene["开枪循环"]= "每 12 帧，帧 13 为第 1 帧的循环接缝"
    scene.frame_start,scene.frame_end=1,12
    scene.timeline_markers.clear()
    for frame,label in ((1,"预备"),(2,"闪光 / 后坐"),(5,"外裙抬起"),(6,"衬裙跟随"),(7,"胸部回弹"),(12,"回位")):
        scene.timeline_markers.new(label,frame=frame)
    scene.frame_set(1)

'''+s[i:]
repl('make_animation(scene, rig)', '''make_idle_animation(scene, rig)
flash_collection = group_collection(scene.collection, "04｜枪口闪光")
make_fire_animation(scene, rig, flash_collection, height)''')
repl('scene["说明"] = "背面待机。鞋底固定，双腿和远侧手臂采用平面 IK。外裙、衬裙和胸部都有独立蒙皮。"',
     'scene["说明"] = "背面开枪循环（1–12 帧）和待机（1–97 帧）。鞋底固定，前景手臂、外裙、衬裙和上衣分别蒙皮。"')
repl('rig["使用"] = "待机 1–97 帧，姿态模式绕骨骼本地 Z 轴转动。左右以参考画面为准。"',
     'rig["使用"] = "开枪循环 1–12 帧。动作编辑器可切换到双脚支撑待机（1–97 帧）。"')
repl('scene["视频取样"] = "0–1.67 秒，镜头转到侧面前的背视片段。"',
     'scene["视频取样"] = "使用开头背面段，参考 0.833–1.333 秒的闪光间距与动作节拍。"')
(root/"build_puppet_v004.py").write_text(s,encoding="utf8")
smoke=s.replace('WORK / "layers" / "layers.json"', 'WORK.parent / "v003" / "layers" / "layers.json"')
smoke=smoke.replace('WORK / "topology.json"', 'WORK / "topology_smoke.json"')
smoke=smoke.replace('WORK / "standalone_working.blend"', 'WORK / "standalone_smoke.blend"')
(root/"build_smoke_v004.py").write_text(smoke,encoding="utf8")
(root/"make_topology.py").write_text((root.parent/"v003/make_topology.py").read_text("utf-8-sig"),encoding="utf8")
(root/"pack_puppet_v004.py").write_text((root.parent/"v003/pack_puppet_v003.py").read_text("utf-8-sig"),encoding="utf8")

