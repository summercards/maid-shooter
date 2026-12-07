from pathlib import Path

root=Path(__file__).resolve().parent
source=root.parent/"v004/matched"
text=(source/"build_matched.py").read_text("utf-8-sig")

def clip(before,after):
    global text
    if before not in text:
        raise ValueError(before)
    text=text.replace(before,after,1)

clip('live2d_reference_20261202/v004/matched")','live2d_reference_20261202/v006")')
clip('MANIFEST = WORK.parent / "wide_sway_trial" / "layers" / "layers.json"',
'''MANIFEST = WORK / "layers" / "layers.json"
CONTACT_FILE = WORK / "cloth_contacts.json"''')
clip('str(WORK.parent / layer["file"])','str(WORK.parent / "v004" / layer["file"])')
clip('(WORK.parent/"flash_assets.json")','(WORK.parent/"v004"/"flash_assets.json")')
clip('背面开枪循环 v005','背面开枪循环 v006')
clip('live2d_reference_20261202_v005','live2d_reference_20261202_v006')
clip('from math import cos, pi, radians, sin','from math import cos, hypot, pi, radians, sin')

clip('    ("calf_left", "thigh_left",',
'''    ("knee_guide_left", None, "knee_left", (680,501), "膝踝支撑", False),
    ("knee_guide_right", None, "knee_right", (944,501), "膝踝支撑", False),
    ("calf_left", "thigh_left",''')
clip('    ("skirt_back", "pelvis", (796, 245),',
'''    ("skirt_yoke", "pelvis", (809,198), (813,252), "裙摆｜上层", True),
    ("skirt_back", "pelvis", (796, 245),''')
clip('"裙摆｜外裙":"THEME05", "裙摆｜衬裙":"THEME06", "裙摆｜后侧":"THEME09"}',
     '"裙摆｜外裙":"THEME05", "裙摆｜衬裙":"THEME06", "裙摆｜后侧":"THEME09", "裙摆｜上层":"THEME05", "膝踝支撑":"THEME03"}')

a=text.index('def skirt_weights(')
b=text.index('def skin(',a)
text=text[:a]+'''def interpolate_distance(field, x, y):
    xmin,ymin = CONTACTS["origin"]
    step=CONTACTS["step"]
    rows=CONTACTS[field]
    col=(x-xmin)/step
    row=(y-ymin)/step
    c,r=int(col//1),int(row//1)
    if r<0 or c<0 or r+1>=len(rows) or c+1>=len(rows[r]):
        return 99.0
    u,v=col-c,row-r
    t=rows[r][c]*(1-u)+rows[r][c+1]*u
    b=rows[r+1][c]*(1-u)+rows[r+1][c+1]*u
    return (1-v)*t+v*b

def mix_fields(first, second, factor):
    weights={}
    for values, influence in ((first,1-factor),(second,factor)):
        for bone, weight in values:
            weights[bone]=weights.get(bone,0.0)+weight*influence
    return tuple(weights.items())

def leg_skin(side, x, y):
    thigh,calf,foot=(f"{name}_{side}" for name in ("thigh","calf","foot"))
    # Both sides of the joint share a wide smooth transition. The lower ankle
    # becomes foot-driven before reaching the fixed shoe rim.
    knee = smooth(along(x,y,f"knee_{side}",f"ankle_{side}"),-44,43)
    ankle = smooth(along(x,y,f"ankle_{side}",f"toe_{side}"),-39,11)
    hip = smooth(y, 326, 441) if side=="left" else smooth(y, 345, 454)
    return (("pelvis",(1-knee)*(1-hip)),(thigh,(1-knee)*hip),
            (calf,knee*(1-ankle)),(foot,knee*ankle))

def right_thigh_contact(x,y):
    # Separate a joined side of the skirt from the freely moving cloth lip.
    # The contact band is derived from the actual right-thigh texture.
    on_thigh=1-smooth(interpolate_distance("thigh",x,y),1,18)
    along_side=smooth(x,890,921)*(1-smooth(x,955,980))
    height=smooth(y,284,329)*(1-smooth(y,393,425))
    return min(1.0,1.22*on_thigh*along_side*height)

def yoke_weight(x,y):
    cloth=smooth(y,195,213)*(1-smooth(y,227,263))
    between=smooth(x,661,716)*(1-smooth(x,895,934))
    waist=smooth(hypot(x-850,y-195),11,43)
    return .91*cloth*between*waist

def skirt_weights(part,x,y):
    if part == "skirt_bow":
        return blend("pelvis","skirt_bow",smooth(hypot(x-853,y-195),12,65))
    left=1-smooth(x,724,800)
    right=smooth(x,825,905)
    middle=max(0.,1-left-right)
    root=.48*smooth(y,220,296)
    zones=(("_l",.91*left*smooth(y,230,311)),
           ("_c",.95*middle*smooth(y,223,305)),
           ("_r",.92*right*smooth(y,249,359)))
    free=1-sum(w for _,w in zones)
    hem=zones+(("",root*free),)
    base=(("pelvis",(1-root)*free),)
    outer=base + tuple(("skirt_front"+suffix,w) for suffix,w in hem)
    cover=yoke_weight(x,y)
    outer=mix_fields(outer,(("skirt_yoke",1.),),cover)
    if part=="skirt_lace":
        inner=base+tuple(("petticoat"+suffix,w) for suffix,w in hem)
        beneath=1-smooth(interpolate_distance("outer",x,y),0.5,16.5)
        right_seam=smooth(x,899,932)*smooth(y,286,348)
        left_seam=(1-smooth(x,651,690))*smooth(y,276,328)
        inner=mix_fields(inner,outer,max(.90*beneath,right_seam,left_seam,cover))
        return mix_fields(inner,leg_skin("right",x,y),right_thigh_contact(x,y))
    if part=="skirt_back":
        l=left*.84*smooth(y,253,361)
        r=right*.85*smooth(y,250,370)
        u=.56*smooth(y,235,373)
        lining=(("skirt_back_l",l),("skirt_back_r",r),
                ("skirt_back",u*(1-l-r)),("pelvis",(1-u)*(1-l-r)))
        # Couple the upper seam. The free hanging rear section keeps its phase.
        outside=1-smooth(interpolate_distance("outer",x,y),2,21)
        fastening=.48*outside*(1-smooth(y,299,357))
        lining=mix_fields(lining,outer,max(cover*.70,fastening))
        return mix_fields(lining,leg_skin("right",x,y),.84*right_thigh_contact(x,y))
    return mix_fields(outer,leg_skin("right",x,y),right_thigh_contact(x,y))


'''+text[b:]
clip('        chest = smooth(along(x, y, "pelvis", "chest"), 41, 149)',
'''        chest = smooth(along(x, y, "pelvis", "chest"), 41, 149)
        waist_suture=(1-smooth(x,901,965))*smooth(y,212,281)
        chest*=1-.67*waist_suture''')
a=text.index('        if part.startswith(("thigh", "knee", "calf"')
b=text.index('    for side in ("near", "far"):',a)
text=text[:a]+'''        if part.startswith(("thigh", "knee", "calf", "shin", "sock", "garter", "leg")):
            return leg_skin(side,x,y)
'''+text[b:]

clip('        bone.use_deform = deform',
'''        bone.use_deform = deform
        if name in {"calf_left","calf_right"}:
            bone.inherit_scale = 'NONE' ''')
clip('"petticoat_r", "foot_left", "foot_right"} else',
     '"petticoat_r", "skirt_yoke", "knee_guide_left", "knee_guide_right", "foot_left", "foot_right"} else')
a=text.index('    for side in ("left", "right"):\n        for segment in')
b=text.index('    support = rig.pose.bones["arm_fore_far"]',a)
text=text[:a]+'''    for side in ("left","right"):
        for segment,target_name in (("thigh",f"knee_guide_{side}"),("calf",f"foot_{side}")):
            segment_pose=rig.pose.bones[f"{segment}_{side}"]
            follow=segment_pose.constraints.new("STRETCH_TO")
            follow.name="平面膝踝轨迹"
            follow.target=rig
            follow.subtarget=target_name
            follow.rest_length=segment_pose.bone.length
            follow.volume='NO_VOLUME'
            follow.keep_axis='PLANE_Z'
'''+text[b:]
clip('    rig["支撑"] = "foot_left/right 为固定支撑骨。移动 pelvis 可屈膝与移重心，双腿 IK 保持脚底。"',
'''    rig["支撑"] = "足骨固定鞋底，knee_guide_left/right 调整画面内膝位。大腿和小腿沿控制点跟踪，保持宽度。"
    rig["裙层接触"] = "外裙覆盖衬裙，右裙贴合段共享右腿权重。独立上裙骨为 skirt_yoke。"''')
clip('    mod.use_bone_envelopes = False\n    return obj',
'''    mod.use_bone_envelopes = False
    mod.use_deform_preserve_volume = layer["group"] in {"腿部","裙摆"}
    if layer["id"] in {"skirt_front","skirt_lace","skirt_back","skirt_edge"}:
        obj["right_contact_coefficients"] = [right_thigh_contact(left+x,top+y) for x,y in positions]
    return obj''')
clip('        sway = sin(t)*breath\n        wave = 2*t',
'''        sway = sin(t)*breath
        wave = 2*t
        set_plane_translation(rig.pose.bones["knee_guide_left"],0.105*breath,-0.035*breath,frame)
        set_plane_translation(rig.pose.bones["knee_guide_right"],-0.032*breath,-0.018*breath,frame)''')
clip('            "skirt_front": 1.2*breath*sin(wave+0.25),',
'''            "skirt_yoke": -.98*breath*sin(wave+.50),
            "skirt_front": 1.2*breath*sin(wave+0.25),''')
clip('"skirt_back_l", "petticoat_l", "petticoat_c", "petticoat_r"):', '"skirt_back_l", "petticoat_l", "petticoat_c", "petticoat_r", "skirt_yoke"):')
clip('        set_plane_translation(rig.pose.bones["pelvis"],waist_x[i],waist_y[i],frame)',
'''        set_plane_translation(rig.pose.bones["pelvis"],waist_x[i],waist_y[i],frame)
        set_plane_translation(rig.pose.bones["knee_guide_left"],.308*kick+.036*lining,-.097*kick,frame)
        set_plane_translation(rig.pose.bones["knee_guide_right"],-.066*kick-.021*shell,-.023*kick,frame)''')
clip('        hem_crest = 1.0 if frame == 5 else 0.4 if frame == 6 else 0.0',
'''        hem_crest = 1.0 if frame == 5 else 0.4 if frame == 6 else 0.0
        set_plane_translation(rig.pose.bones["skirt_yoke"],-.035*shell,.065*shell-.020*kick,frame)''')
clip('            "skirt_front":-1.03*shell, "skirt_front_l":-12.2*shell,',
'''            "skirt_yoke":-3.2*shell+.95*kick,
            "skirt_front":-1.03*shell, "skirt_front_l":-12.2*shell,''')
clip('source = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))',
'''source = json.loads(MANIFEST.read_text(encoding="utf-8-sig"))
CONTACTS = json.loads(CONTACT_FILE.read_text(encoding="utf-8-sig"))''')
clip('scene["说明"] = "背面开枪循环（1–12 帧）和待机（1–97 帧）。鞋底固定，前景手臂、外裙、衬裙和上衣分别蒙皮。"',
'''scene["说明"] = "背面开枪和支撑待机。右腿采用画面内膝踝轨迹。红裙上片、白衬裙、贴腿缝合区各有专属控制。"
scene["裙层深度"] = "后片内衬〈右腿〈白衬裙〈红外裙〈包边"''')
(root/"build_v006.py").write_text(text,encoding="utf8")
smoke=text.replace('MANIFEST = WORK / "layers" / "layers.json"','MANIFEST = WORK.parent / "v004/wide_sway_trial/layers/layers.json"')
smoke=smoke.replace('WORK / "cloth_contacts.json"','WORK / "cloth_contacts_smoke.json"')
smoke=smoke.replace('WORK / "topology.json"','WORK / "topology_smoke.json"')
smoke=smoke.replace('WORK / "standalone_working.blend"','WORK / "standalone_smoke.blend"')
(root/"build_smoke.py").write_text(smoke,encoding="utf8")
(root/"pack_v006.py").write_text((source/"pack_matched.py").read_text("utf8"),encoding="utf8")

