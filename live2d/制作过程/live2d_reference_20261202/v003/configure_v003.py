from pathlib import Path

root = Path(__file__).resolve().parent
s = (root.parent / "v002/build_puppet_v002.py").read_text(encoding="utf-8-sig")

def change(old, new):
    global s
    if old not in s:
        raise ValueError(old)
    s = s.replace(old, new, 1)

change("from math import radians", "from math import cos, pi, radians, sin")
change("live2d_reference_20261202/v002", "live2d_reference_20261202/v003")
change('SCENE_NAME = "Live2D｜整片蒙皮 v002"', 'SCENE_NAME = "Live2D｜双脚支撑待机 v003"')
change('OWNER = "live2d_reference_20261202_v002"', 'OWNER = "live2d_reference_20261202_v003"')
change('("foot_left", "calf_left",', '("foot_left", None,')
change('("foot_right", "calf_right",', '("foot_right", None,')
change('    ("neck", "chest", "neck", "head", "躯干", True),', '''    ("bust", "chest", (1000, 305), (1022, 339), "胸部", True),
    ("neck", "chest", "neck", "head", "躯干", True),''')
change('    ("skirt_back", "pelvis", (797, 253), (773, 391), "衣装", True),\n'
       '    ("skirt_front", "pelvis", (823, 215), (866, 355), "衣装", True),', '''    ("skirt_back", "pelvis", (796, 245), (793, 383), "裙摆｜后侧", True),
    ("skirt_back_l", "skirt_back", (720, 236), (666, 367), "裙摆｜后侧", True),
    ("skirt_back_r", "skirt_back", (865, 255), (934, 389), "裙摆｜后侧", True),
    ("skirt_front", "pelvis", (801, 219), (808, 322), "裙摆｜外裙", True),
    ("skirt_front_l", "skirt_front", (719, 233), (657, 316), "裙摆｜外裙", True),
    ("skirt_front_c", "skirt_front", (795, 215), (821, 303), "裙摆｜外裙", True),
    ("skirt_front_r", "skirt_front", (875, 233), (944, 370), "裙摆｜外裙", True),
    ("petticoat", "pelvis", (800, 229), (807, 331), "裙摆｜衬裙", True),
    ("petticoat_l", "petticoat", (718, 235), (660, 324), "裙摆｜衬裙", True),
    ("petticoat_c", "petticoat", (792, 223), (819, 315), "裙摆｜衬裙", True),
    ("petticoat_r", "petticoat", (865, 241), (926, 373), "裙摆｜衬裙", True),''')
change('"头发":"THEME06", "脸部":"THEME08", "枪械":"THEME07"}', '''"头发":"THEME06", "脸部":"THEME08", "枪械":"THEME07", "胸部":"THEME08",
            "裙摆｜外裙":"THEME05", "裙摆｜衬裙":"THEME06", "裙摆｜后侧":"THEME09"}''')
change("def skin(layer, x, y):", '''def skirt_weights(part, x, y):
    if part == "skirt_bow":
        spread = ((x - 853) ** 2 + (y - 195) ** 2) ** 0.5
        return blend("pelvis", "skirt_bow", smooth(spread, 12, 65))
    # The three hem areas overlap in weight and share the anchored waistband.
    l = 1.0 - smooth(x, 724, 800)
    r = smooth(x, 825, 905)
    c = max(0., 1.0 - l - r)
    left_hem = smooth(y, 239, 318)
    centre_hem = smooth(y, 223, 305)
    right_hem = smooth(y, 249, 359)
    if part == "skirt_back":
        left = l * 0.84 * smooth(y, 253, 361)
        right = r * 0.85 * smooth(y, 250, 370)
        base = 0.56 * smooth(y, 235, 373)
        return (("skirt_back_l", left), ("skirt_back_r", right),
                ("skirt_back", base * (1-left-right)), ("pelvis", (1-base)*(1-left-right)))
    if part == "skirt_edge":
        x_attach = smooth(x, 880, 949)
        y_attach = smooth(y, 254, 367)
        edge = 0.78 * max(x_attach, y_attach) * right_hem
        base = 0.30 * smooth(y, 227, 330)
        return (("skirt_front_r", edge), ("skirt_front", base*(1-edge)),
                ("pelvis", (1-base)*(1-edge)))
    family = "petticoat" if part == "skirt_lace" else "skirt_front"
    left, mid, right = 0.91*l*left_hem, 0.95*c*centre_hem, 0.92*r*right_hem
    remaining = 1.0 - left - mid - right
    cloth_root = 0.48 * smooth(y, 220, 296)
    return ((family+"_l", left), (family+"_c", mid), (family+"_r", right),
            (family, cloth_root*remaining), ("pelvis", (1.0-cloth_root)*remaining))

def skin(layer, x, y):''')
old = '''    if part.startswith("skirt"):
        if any(s in part for s in ("bow", "ribbon")):
            return blend("pelvis", "skirt_bow", smooth(((x - 853)**2 + (y - 195)**2)**0.5, 9, 68))
        skirt = "skirt_back" if any(s in part for s in ("back", "rear", "inner")) else "skirt_front"
        fitted_side_seams = smooth(x, 650, 724) * (1.0 - smooth(x, 882, 962))
        return blend("pelvis", skirt, smooth(y, 212, 320) * fitted_side_seams)'''
change(old, '''    if part.startswith("skirt"):
        return skirt_weights(part, x, y)''')
change('        return blend("pelvis", "chest", smooth(along(x, y, "pelvis", "chest"), 41, 149))', '''        chest = smooth(along(x, y, "pelvis", "chest"), 41, 149)
        # Restrict the secondary motion to the covered blouse below the shoulder straps.
        bust = 0.94 * smooth(x, 957, 997) * (1.0-smooth(x, 1037, 1067))
        bust *= smooth(y, 300, 331)
        return (("pelvis", (1-bust)*(1-chest)), ("chest", (1-bust)*chest), ("bust", bust))''')
change('{"root", "hold_far"}', '{"root", "hold_far", "pelvis", "bust", "foot_left", "foot_right"}')
change('    support = rig.pose.bones["arm_fore_far"].constraints.new("IK")', '''    for side in ("left", "right"):
        for segment in ("thigh", "calf"):
            leg = rig.pose.bones[f"{segment}_{side}"]
            leg.lock_ik_x, leg.lock_ik_y = True, True
        ankle = rig.pose.bones[f"calf_{side}"].constraints.new("IK")
        ankle.name = "固定鞋底与踝点"
        ankle.target = rig
        ankle.subtarget = f"foot_{side}"
        ankle.chain_count = 2
        ankle.use_stretch = False
        ankle.iterations = 160
    support = rig.pose.bones["arm_fore_far"].constraints.new("IK")''')
change('    rig["使用"] = "姿态模式绕骨骼本地 Z 轴转动。左右以参考画面为准。第 1 帧为原姿势，第 31 帧为屈肘与屈膝试动。"', '''    rig["使用"] = "待机 1–97 帧，姿态模式绕骨骼本地 Z 轴转动。左右以参考画面为准。"
    rig["支撑"] = "foot_left/right 为固定支撑骨。移动 pelvis 可屈膝与移重心，双腿 IK 保持脚底。"
    rig["衣料"] = "外裙与衬裙各有左、中、右摆动骨。后裙两侧独立。胸部 bust 为上衣局部蒙皮骨。"''')

a = s.index("def make_animation(")
b = s.index("def make_camera(",a)
s = s[:a] + '''def make_animation(scene, rig):
    end = 97
    # Rear-view fabric reference: the broad outer shape lifts first, then the
    # pale hem follows and settles. Foot controls receive no action channels.
    for frame in range(1, end + 1, 4):
        t = 2*pi*(frame-1)/(end-1)
        breath = (1-cos(t))*0.5
        if frame in (1, end):
            breath = 0
        sway = sin(t)*breath
        wave = 2*t
        p = rig.pose.bones["pelvis"]
        p.location.x = 0.023*sway
        p.location.y = -0.064*breath
        p.keyframe_insert(data_path="location", index=0, frame=frame, group=p.name)
        p.keyframe_insert(data_path="location", index=1, frame=frame, group=p.name)
        bust = rig.pose.bones["bust"]
        bust.location.x = 0.012*breath*sin(wave-0.65)
        bust.location.y = 0.030*breath*sin(wave-1.00)
        bust.keyframe_insert(data_path="location", index=0, frame=frame, group=bust.name)
        bust.keyframe_insert(data_path="location", index=1, frame=frame, group=bust.name)
        rotation = {
            "pelvis": 0.37*sway,
            "chest": 0.66*breath*sin(wave+0.19),
            "bust": 1.22*breath*sin(wave-0.65),
            "neck": -0.38*breath*sin(wave-0.30),
            "head": 0.52*breath*sin(wave-0.67),
            "hair_back": 1.8*breath*sin(wave-0.78),
            "hair_front": 1.9*breath*sin(wave-1.00),
            "hair_bow": 2.2*breath*sin(wave-1.08),
            "arm_upper_near": 0.75*breath*sin(wave+0.10),
            "arm_fore_near": -1.2*breath*sin(wave-0.12),
            "hand_near": 0.4*breath*sin(wave+0.22),
            "skirt_front": 1.2*breath*sin(wave+0.25),
            "skirt_front_l": 7.4*breath*sin(wave+1.30),
            "skirt_front_c": 6.8*breath*sin(wave+0.60),
            "skirt_front_r": 6.0*breath*sin(wave-0.04),
            "petticoat": 0.8*breath*sin(wave-0.38),
            "petticoat_l": 5.5*breath*sin(wave+0.55),
            "petticoat_c": 5.4*breath*sin(wave+0.02),
            "petticoat_r": 4.6*breath*sin(wave-0.65),
            "skirt_back": 1.7*breath*sin(wave-0.68),
            "skirt_back_l": 3.5*breath*sin(wave-0.29),
            "skirt_back_r": 3.9*breath*sin(wave-0.96),
            "skirt_bow": 6.0*breath*sin(wave-1.04),
        }
        for name, angle in rotation.items():
            pb = rig.pose.bones[name]
            pb.rotation_euler.z = radians(angle)
            pb.keyframe_insert(data_path="rotation_euler", index=2, frame=frame, group=name)
    rig.animation_data.action.name = "背面待机｜双脚支撑与裙摆回落"
    rig.animation_data.action.use_fake_user = True
    scene.frame_start, scene.frame_end = 1, end
    scene.render.fps = 24
    for frame,label in ((1,"原姿势 / 双脚落点"), (45,"外裙抬起"), (53,"衬裙滞后"), (64,"布料回落"), (97,"循环回位")):
        scene.timeline_markers.new(label, frame=frame)
    scene.frame_set(1)

''' + s[b:]
change('scene["说明"] = "贴轮廓的整体连续网格，关节带局部加点，透明贴图叠层。Pose Mode 调整骨骼，Tab 查看所选面片网格。"', '''scene["说明"] = "背面待机。鞋底固定，双腿和远侧手臂采用平面 IK。外裙、衬裙和胸部都有独立蒙皮。"
scene["视频取样"] = "0–1.67 秒，镜头转到侧面前的背视片段。"''')
(root / "build_puppet_v003.py").write_text(s, encoding="utf-8")
smoke = s.replace('WORK / "layers" / "layers.json"', 'WORK.parent / "v002" / "layers" / "layers.json"')
smoke = smoke.replace('WORK / "topology.json"', 'WORK / "topology_smoke.json"')
smoke = smoke.replace('WORK / "standalone_working.blend"', 'WORK / "standalone_smoke.blend"')
(root / "build_smoke_v003.py").write_text(smoke, encoding="utf-8")

