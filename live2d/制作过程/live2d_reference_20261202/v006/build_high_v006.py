import hashlib
import json
from mathutils.geometry import delaunay_2d_cdt
from math import cos, hypot, pi, radians, sin
from pathlib import Path

import bpy
from mathutils import Vector

WORK = Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v006")
STANDALONE = WORK / "standalone_working.blend"
MANIFEST = WORK / "final_layers/layers/layers.json"
if not MANIFEST.exists():
    MANIFEST = WORK / "layers/layers.json"
LIFT_PROFILE_FILE = WORK / "high_lift_profile.json"
CONTACT_FILE = WORK / "cloth_contacts.json"
SCENE_NAME = "Live2D｜背面开枪循环 v006"
OWNER = "live2d_reference_20261202_v006"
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
    ("bust", "chest", (1000, 305), (1022, 339), "胸部", True),
    ("neck", "chest", "neck", "head", "躯干", True),
    ("head", "neck", "head", "head_tip", "躯干", True),
    ("thigh_left", "pelvis", "hip_left", "knee_left", "腿", True),
    ("knee_guide_left", None, "knee_left", (680,501), "膝踝支撑", False),
    ("knee_guide_right", None, "knee_right", (944,501), "膝踝支撑", False),
    ("calf_left", "thigh_left", "knee_left", "ankle_left", "腿", True),
    ("foot_left", None, "ankle_left", "toe_left", "腿", True),
    ("thigh_right", "pelvis", "hip_right", "knee_right", "腿", True),
    ("calf_right", "thigh_right", "knee_right", "ankle_right", "腿", True),
    ("foot_right", None, "ankle_right", "toe_right", "腿", True),
    ("arm_upper_near", "chest", "shoulder_near", "elbow_near", "手臂", True),
    ("arm_fore_near", "arm_upper_near", "elbow_near", "wrist_near", "手臂", True),
    ("hand_near", "arm_fore_near", "wrist_near", "hand_near", "手臂", True),
    ("arm_upper_far", "chest", "shoulder_far", "elbow_far", "手臂", True),
    ("arm_fore_far", "arm_upper_far", "elbow_far", "wrist_far", "手臂", True),
    ("hand_far", "arm_fore_far", "wrist_far", "hand_far", "手臂", True),
    ("skirt_lift_outer", None, (781,195), (781,163), "裙摆｜高抬", False),
    ("skirt_lift_inner", None, (823,212), (823,180), "裙摆｜高抬", False),
    ("skirt_yoke", "pelvis", (809,198), (813,252), "裙摆｜上层", True),
    ("skirt_back", "pelvis", (796, 245), (793, 383), "裙摆｜后侧", True),
    ("skirt_back_l", "skirt_back", (720, 236), (666, 367), "裙摆｜后侧", True),
    ("skirt_back_r", "skirt_back", (865, 255), (934, 389), "裙摆｜后侧", True),
    ("skirt_front", "pelvis", (801, 219), (808, 322), "裙摆｜外裙", True),
    ("skirt_front_l", "skirt_front", (719, 233), (657, 316), "裙摆｜外裙", True),
    ("skirt_front_c", "skirt_front", (795, 215), (821, 303), "裙摆｜外裙", True),
    ("skirt_front_r", "skirt_front", (875, 233), (944, 370), "裙摆｜外裙", True),
    ("petticoat", "pelvis", (800, 229), (807, 331), "裙摆｜衬裙", True),
    ("petticoat_l", "petticoat", (718, 235), (660, 324), "裙摆｜衬裙", True),
    ("petticoat_c", "petticoat", (792, 223), (819, 315), "裙摆｜衬裙", True),
    ("petticoat_r", "petticoat", (865, 241), (926, 373), "裙摆｜衬裙", True),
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
            "头发":"THEME06", "脸部":"THEME08", "枪械":"THEME07", "胸部":"THEME08",
            "裙摆｜外裙":"THEME05", "裙摆｜衬裙":"THEME06", "裙摆｜后侧":"THEME09", "裙摆｜上层":"THEME05", "膝踝支撑":"THEME03", "裙摆｜高抬":"THEME05"}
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

def interpolate_distance(field, x, y):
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
        return skirt_weights(part, x, y)
    if part.startswith(("gun", "weapon", "magazine")):
        return (("gun", 1.0),)
    if part in {"pelvis", "hip", "hips", "pelvis_cloth"}:
        return (("pelvis", 1.0),)
    if part.startswith(("torso", "body", "chest", "waist")):
        chest = smooth(along(x, y, "pelvis", "chest"), 41, 149)
        waist_suture=(1-smooth(x,901,965))*smooth(y,212,281)
        chest*=1-.67*waist_suture
        # Restrict the secondary motion to the covered blouse below the shoulder straps.
        bust = 0.94 * smooth(x, 957, 997) * (1.0-smooth(x, 1037, 1067))
        bust *= smooth(y, 300, 331)
        return (("pelvis", (1-bust)*(1-chest)), ("chest", (1-bust)*chest), ("bust", bust))
    if part in {"neck", "neck_fill"}:
        return blend("chest", "neck", smooth(along(x, y, "neck", "head"), -10, 21))
    for side in ("left", "right"):
        if side not in part:
            continue
        thigh, calf, foot = (f"{bone}_{side}" for bone in ("thigh", "calf", "foot"))
        if part.startswith(("shoe", "foot")):
            return ((foot, 1.0),)
        if part.startswith(("thigh", "knee", "calf", "shin", "sock", "garter", "leg")):
            return leg_skin(side,x,y)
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
        if name in {"calf_left","calf_right"}:
            bone.inherit_scale = 'NONE' 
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
        pb.lock_location = (False, False, True) if pb.name in {"root", "hold_far", "pelvis", "bust", "chest", "skirt_front_l", "skirt_front_c", "skirt_front_r", "skirt_back_l", "petticoat_l", "petticoat_c", "petticoat_r", "skirt_yoke", "knee_guide_left", "knee_guide_right", "foot_left", "foot_right"} else (True, True, True)
        pb.lock_scale = (True, True, True)
    for name in ("arm_upper_far", "arm_fore_far"):
        bone = rig.pose.bones[name]
        bone.lock_ik_x, bone.lock_ik_y = True, True
    for name in ("skirt_lift_outer","skirt_lift_inner"):
        ctrl=rig.pose.bones[name]
        ctrl.lock_location=(True,False,True)
        ctrl.lock_rotation=(True,True,True)
        ctrl["抬起范围"]="本地 Y 位移 0–0.30 控制由版型形状校正的抬升"
    for side in ("left","right"):
        for segment,target_name in (("thigh",f"knee_guide_{side}"),("calf",f"foot_{side}")):
            segment_pose=rig.pose.bones[f"{segment}_{side}"]
            follow=segment_pose.constraints.new("STRETCH_TO")
            follow.name="平面膝踝轨迹"
            follow.target=rig
            follow.subtarget=target_name
            follow.rest_length=segment_pose.bone.length
            follow.volume='NO_VOLUME'
            follow.keep_axis='PLANE_Z'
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
    rig["使用"] = "开枪循环 1–12 帧。动作编辑器可切换到双脚支撑待机（1–97 帧）。"
    rig["支撑"] = "足骨固定鞋底，knee_guide_left/right 调整画面内膝位。大腿和小腿沿控制点跟踪，保持宽度。"
    rig["裙层接触"] = "外裙覆盖衬裙，右裙贴合段共享右腿权重。独立上裙骨为 skirt_yoke。"
    rig["衣料"] = "外裙与衬裙各有左、中、右摆动骨。后裙两侧独立。胸部 bust 为上衣局部蒙皮骨。"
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

def profile_value(field,x):
    values=LIFT_PROFILE[field]
    t=max(0.0,min(len(values)-1.00001,x-LIFT_PROFILE["x_origin"]))
    i=int(t)
    return values[i]*(1-(t-i))+values[i+1]*(t-i)

def prevent_cloth_folds(mesh, distance, stitching):
    """Preserve triangle orientation when the projected cloth compresses."""
    positions=[v.co.copy() for v in mesh.vertices]
    edges={}
    constraints=[]
    for face in mesh.polygons:
        a,b,c=face.vertices
        x0,x1,x2=(positions[index].x for index in (a,b,c))
        coefficient=(x2-x1,x0-x2,x1-x0)
        area=(positions[b]-positions[a]).cross(positions[c]-positions[a]).z
        constraints.append(((a,b,c),coefficient,area*(.19-1.0)))
        for edge in face.edge_keys:
            edges[edge]=edges.get(edge,0)+1
    outline={v for edge,n in edges.items() if n==1 for v in edge}
    mobility=[(.34 if i in outline else 1.0)*(.50 if shift<.003 else 1.0)
              * (1.0-.94*stitching[i]) for i,shift in enumerate(distance)]
    final=list(distance)
    for _ in range(300):
        worst=0.
        for indices,coefficients,limit in constraints:
            below=limit-sum(c*final[i] for i,c in zip(indices,coefficients))
            worst=max(worst,below)
            if below>1e-9:
                length=sum(c*c*mobility[i] for i,c in zip(indices,coefficients))
                for index,c in zip(indices,coefficients):
                    final[index]=max(0.,final[index]+below*c*mobility[index]/length)
        if worst<1e-9:
            break
    return final


def add_lift_shape(obj,part,positions,left,top,rig):
    if part not in {"skirt_front","skirt_lace","skirt_back","skirt_edge"}:
        return
    obj.shape_key_add(name="Basis",from_mix=False)
    key=obj.shape_key_add(name="高抬版型",from_mix=False)
    key.slider_min,key.slider_max=0.0,1.0
    cloth=part=="skirt_lace"
    shifts=[]
    stitching=[]
    for x,y in positions:
        screen_x,screen_y=left+x,top+y
        axis=profile_value("inner_pivot" if cloth else "pivot",screen_x)
        scale=profile_value("inner_scale" if cloth else "scale",screen_x)
        if part=="skirt_back":
            scale=1-(1-scale)*.43*(1-smooth(screen_y,327,408))
        uplift=max(0.0,screen_y-axis)*(1-scale)
        contact=right_thigh_contact(screen_x,screen_y)
        pinned=smooth(contact,.38,.90)
        stitching.append(pinned)
        shifts.append(uplift*SCALE*(1-pinned))
    fitted=prevent_cloth_folds(obj.data,shifts,stitching)
    for i,shift in enumerate(fitted):
        key.data[i].co.y+=shift
    obj["防折叠校正像素"]=round(max(abs(a-b) for a,b in zip(shifts,fitted))/SCALE,4)
    ctl="skirt_lift_inner" if cloth or part=="skirt_back" else "skirt_lift_outer"
    driver=key.driver_add("value").driver
    driver.type='SCRIPTED'
    driver.expression='min(1.0,max(0.0,height/0.30))'
    var=driver.variables.new()
    var.name="height"
    var.type='TRANSFORMS'
    target=var.targets[0]
    target.id=rig
    target.bone_target=ctl
    target.transform_type='LOC_Y'
    target.transform_space='LOCAL_SPACE'
    obj["lift_control"]=ctl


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
    add_lift_shape(obj,layer["id"],positions,left,top,rig)
    mod = obj.modifiers.new("骨骼蒙皮", 'ARMATURE')
    mod.object = rig
    mod.use_vertex_groups = True
    mod.use_bone_envelopes = False
    mod.use_deform_preserve_volume = layer["group"] in {"腿部","裙摆"}
    if layer["id"] in {"skirt_front","skirt_lace","skirt_back","skirt_edge"}:
        obj["right_contact_coefficients"] = [right_thigh_contact(left+x,top+y) for x,y in positions]
    return obj


def make_idle_animation(scene, rig):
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
        set_plane_translation(rig.pose.bones["knee_guide_left"],0.105*breath,-0.035*breath,frame)
        set_plane_translation(rig.pose.bones["knee_guide_right"],-0.032*breath,-0.018*breath,frame)
        p = rig.pose.bones["pelvis"]
        p.location.x = 0.023*sway
        p.location.y = -0.038*breath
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
            "skirt_yoke": -.98*breath*sin(wave+.50),
            "skirt_front": 1.2*breath*sin(wave+0.25),
            "skirt_front_l": 6.0*breath*sin(wave+1.30),
            "skirt_front_c": 5.5*breath*sin(wave+0.60),
            "skirt_front_r": 4.5*breath*sin(wave-0.04),
            "petticoat": 0.8*breath*sin(wave-0.38),
            "petticoat_l": 4.5*breath*sin(wave+0.55),
            "petticoat_c": 4.4*breath*sin(wave+0.02),
            "petticoat_r": 3.9*breath*sin(wave-0.65),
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

def put_flash_sprite(layer, rig, collection, height):
    image = mark(bpy.data.images.load(str(WORK.parent / "v004" / layer["file"]), check_existing=False))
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
    obj.location=point((1287,236),height,0.8 if layer["key"]=="flash_impact" else 0.81)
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
    for name in ("chest", "skirt_front_l", "skirt_front_c", "skirt_front_r", "skirt_back_l", "petticoat_l", "petticoat_c", "petticoat_r", "skirt_yoke"):
        for frame in (1,97):
            set_plane_translation(rig.pose.bones[name],0.,0.,frame)
    for name in ("skirt_lift_outer","skirt_lift_inner"):
        for frame in (1,97):
            set_plane_translation(rig.pose.bones[name],0.,0.,frame)
    idle=rig.animation_data.action
    idle.name="背面待机｜双脚支撑"
    scene["待机动作"] = idle.name
    scene["待机动作对象"] = idle
    scene["待机范围"] = [1,97]
    for layer in json.loads((WORK.parent/"v004"/"flash_assets.json").read_text("utf8")):
        put_flash_sprite(layer,rig,flash_collection,height)

    rig.animation_data.action=None
    # The rear clip's first two impact peaks are 12 source frames apart.
    # Upper-body compression leads, then the garment and blouse settle in order.
    recoil=(0.0,0.64,1.0,0.72,0.40,0.12,-0.19,-0.29,-0.21,-0.10,-0.02,0.0,0.0)
    outer =(0.0,0.10,0.35,0.68,1.00,0.76,0.22,-0.12,-0.19,-0.11,-0.04,0.0,0.0)
    inner =(0.0,0.0,0.13,0.37,0.64,0.92,0.72,0.25,-0.37,-0.55,-0.30,-0.09,0.0)
    ribbon=(0.0,0.24,0.80,1.0,0.62,0.08,-0.53,-0.57,-0.20,0.12,0.08,0.0,0.0)
    blouse=(0.0,-0.16,-0.55,-0.83,-0.61,0.26,0.84,0.46,-0.22,-0.30,-0.13,0.0,0.0)
    rebound=(0.0,0.0,0.0,0.12,0.58,0.96,1.0,0.74,0.41,0.12,0.02,0.0,0.0)
    # Waist translation tracks the preparation, compression and delayed release
    # in the rear-view clip. The upper body rebounds as the waist unloads.
    waist_x=(0.0,-0.073,-0.222,-0.236,-0.174,-0.112,-0.054,0.018,0.031,0.018,0.009,0.0,0.0)
    waist_y=(0.0,-0.142,-0.235,-0.227,-0.140,-0.071,-0.034,-0.010,-0.010,-0.004,-0.003,0.0,0.0)
    for i,(kick, shell, lining, bow, chest_follow, lift) in enumerate(zip(recoil,outer,inner,ribbon,blouse,rebound)):
        frame=i+1
        waist_ref_x=-0.102*kick-0.058*shell+0.073*lift
        waist_ref_y=-0.107*max(kick,0)-0.016*max(shell,0)
        set_plane_translation(rig.pose.bones["pelvis"],waist_x[i],waist_y[i],frame)
        set_plane_translation(rig.pose.bones["knee_guide_left"],.308*kick+.036*lining,-.097*kick,frame)
        set_plane_translation(rig.pose.bones["knee_guide_right"],-.066*kick-.021*shell,-.023*kick,frame)
        set_plane_translation(rig.pose.bones["chest"],-0.127*kick+0.013*lift+waist_ref_x-waist_x[i],
                              0.005*kick+0.169*lift+waist_ref_y-waist_y[i],frame)
        set_plane_translation(rig.pose.bones["bust"],-0.026*chest_follow,0.059*chest_follow,frame)
        hem_crest = 1.0 if frame == 5 else 0.4 if frame == 6 else 0.0
        set_plane_translation(rig.pose.bones["skirt_yoke"],-.035*shell,.065*shell-.020*kick,frame)
        set_plane_translation(rig.pose.bones["skirt_front_l"],-0.136*shell-0.030*hem_crest,0.174*shell,frame)
        set_plane_translation(rig.pose.bones["skirt_front_c"],-0.045*shell,0.226*shell,frame)
        set_plane_translation(rig.pose.bones["skirt_front_r"],-0.032*shell,0.116*shell,frame)
        set_plane_translation(rig.pose.bones["skirt_back_l"],-0.137*shell-0.035*lining-0.028*hem_crest,0.098*shell+0.028*lining,frame)
        set_plane_translation(rig.pose.bones["petticoat_l"],-0.054*lining,0.124*lining,frame)
        set_plane_translation(rig.pose.bones["petticoat_c"],-0.026*lining,0.150*lining,frame)
        set_plane_translation(rig.pose.bones["petticoat_r"],-0.013*lining,0.070*lining,frame)
        rotation={
            "pelvis":-1.30*kick+0.95*lift, "chest":-0.63*kick+0.65*lift, "neck":0.88*kick+0.45*lift,
            "head":-1.58*kick+1.08*bow+1.1*lift,
            "arm_upper_near":-4.6*kick-12.1*lift, "arm_fore_near":7.6*kick+4.6*lift,
            "hand_near":2.05*kick,
            "skirt_yoke":-3.2*shell+.95*kick,
            "skirt_front":-1.03*shell, "skirt_front_l":-12.2*shell,
            "skirt_front_c":4.1*shell, "skirt_front_r":5.3*shell,
            "petticoat":-0.70*lining, "petticoat_l":-7.7*lining,
            "petticoat_c":3.1*lining, "petticoat_r":3.9*lining,
            "skirt_back":-1.55*lining, "skirt_back_l":-6.5*shell-0.7*lining,
            "skirt_back_r":2.85*lining, "skirt_bow":-7.5*bow,
            "hair_back":-2.8*bow, "hair_front":2.2*bow, "hair_bow":-3.1*bow,
            "bust":3.95*chest_follow,
        }
        for name, angle in rotation.items():
            pb=rig.pose.bones[name]
            pb.rotation_euler.z=radians(angle)
            pb.keyframe_insert(data_path="rotation_euler",index=2,frame=frame,group=name)
        rig["flash_impact"]=0.82 if frame==2 else 0.
        rig["flash_bloom"]=1.0 if frame==3 else 0.18 if frame==4 else 0.
        for prop in ("flash_impact","flash_bloom"):
            rig.keyframe_insert(data_path=f'["{prop}"]',frame=frame,group="参考闪光")
    for name in ("skirt_lift_outer","skirt_lift_inner"):
        for frame in (1,13):
            set_plane_translation(rig.pose.bones[name],0.,0.,frame)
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

def make_lift_review(scene,rig):
    shooting=rig.animation_data.action
    keyed={(c.data_path,c.array_index) for c in shooting.fcurves if c.data_path.startswith("pose.bones[")}
    rig.animation_data.action=None
    for bone in rig.pose.bones:
        bone.location=(0,0,0)
        bone.rotation_euler=(0,0,0)
    # Ensure choosing this action from a loaded motion resets those transforms.
    for path,index in sorted(keyed):
        for frame in (1,49):
            rig.keyframe_insert(data_path=path,index=index,frame=frame,group=path.split('"')[1])
    for key in ("flash_impact","flash_bloom"):
        rig[key]=0.
        for frame in (1,49):
            rig.keyframe_insert(data_path=f'["{key}"]',frame=frame,group="闪光")
    for frame,outer,inner in ((1,0,0),(6,.08,0),(11,.62,.36),(16,1.0,.74),
                              (21,1.0,1.0),(25,.96,1.0),(32,.72,.82),
                              (39,.26,.44),(45,.06,.12),(49,0,0)):
        set_plane_translation(rig.pose.bones["skirt_lift_outer"],0.,.30*outer,frame)
        set_plane_translation(rig.pose.bones["skirt_lift_inner"],0.,.30*inner,frame)
    action=rig.animation_data.action
    action.name="裙摆高抬｜标线与腰臀底片验收"
    action.use_fake_user=True
    scene["高抬动作对象"]=action
    scene["高抬动作"]=action.name
    scene["高抬范围"]=[1,49]
    for frame,label in ((1,"原姿势"),(16,"外裙抬至标线"),(21,"白衬跟随 / 腰臀底片"),(49,"回落")):
        action.pose_markers.new(label).frame=frame
    rig.animation_data.action=shooting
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
CONTACTS = json.loads(CONTACT_FILE.read_text(encoding="utf-8-sig"))
LIFT_PROFILE = json.loads(LIFT_PROFILE_FILE.read_text(encoding="utf-8-sig"))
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
scene["说明"] = "背面开枪和支撑待机。右腿采用画面内膝踝轨迹。红裙上片、白衬裙、贴腿缝合区各有专属控制。"
scene["裙层深度"] = "后片内衬〈右腿〈躯干接边〈腰臀底片〈白衬裙〈红外裙〈包边"
scene["视频取样"] = "使用开头背面段，参考 0.833–1.333 秒的闪光间距与动作节拍。"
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
make_idle_animation(scene, rig)
flash_collection = group_collection(scene.collection, "04｜枪口闪光")
make_fire_animation(scene, rig, flash_collection, height)
make_lift_review(scene,rig)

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





