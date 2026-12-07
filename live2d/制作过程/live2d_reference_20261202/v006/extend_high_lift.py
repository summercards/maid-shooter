from pathlib import Path
root=Path(__file__).resolve().parent
p=root/"build_v006.py"
s=p.read_text(encoding="utf8")
def edit(old,new):
    global s
    assert old in s,old
    s=s.replace(old,new,1)
edit('MANIFEST = WORK / "layers" / "layers.json"',
'''MANIFEST = WORK / "high_lift_source/layers/layers.json"
if not MANIFEST.exists():
    MANIFEST = WORK / "layers/layers.json"
LIFT_PROFILE_FILE = WORK / "high_lift_profile.json"''')
edit('    ("skirt_yoke", "pelvis", (809,198),',
'''    ("skirt_lift_outer", None, (781,195), (781,163), "裙摆｜高抬", False),
    ("skirt_lift_inner", None, (823,212), (823,180), "裙摆｜高抬", False),
    ("skirt_yoke", "pelvis", (809,198),''')
edit('"膝踝支撑":"THEME03"}', '"膝踝支撑":"THEME03", "裙摆｜高抬":"THEME05"}')
edit('    for side in ("left","right"):\n        for segment,target_name',
'''    for name in ("skirt_lift_outer","skirt_lift_inner"):
        ctrl=rig.pose.bones[name]
        ctrl.lock_location=(True,False,True)
        ctrl.lock_rotation=(True,True,True)
        ctrl["抬起范围"]="本地 Y 位移 0–0.30 控制由版型形状校正的抬升"
    for side in ("left","right"):
        for segment,target_name''')
at=s.index("def make_piece(")
s=s[:at]+'''def profile_value(field,x):
    values=LIFT_PROFILE[field]
    t=max(0.0,min(len(values)-1.00001,x-LIFT_PROFILE["x_origin"]))
    i=int(t)
    return values[i]*(1-(t-i))+values[i+1]*(t-i)

def add_lift_shape(obj,part,positions,left,top,rig):
    if part not in {"skirt_front","skirt_lace","skirt_back","skirt_edge"}:
        return
    obj.shape_key_add(name="Basis",from_mix=False)
    key=obj.shape_key_add(name="高抬版型",from_mix=False)
    key.slider_min,key.slider_max=0.0,1.0
    cloth=part=="skirt_lace"
    for i,(x,y) in enumerate(positions):
        screen_x,screen_y=left+x,top+y
        axis=profile_value("inner_pivot" if cloth else "pivot",screen_x)
        scale=profile_value("inner_scale" if cloth else "scale",screen_x)
        if part=="skirt_back":
            scale=1-(1-scale)*.43*(1-smooth(screen_y,327,408))
        uplift=max(0.0,screen_y-axis)*(1-scale)
        key.data[i].co.y+=uplift*SCALE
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


'''+s[at:]
edit('    mod = obj.modifiers.new("骨骼蒙皮",',
'''    add_lift_shape(obj,layer["id"],positions,left,top,rig)
    mod = obj.modifiers.new("骨骼蒙皮",''')
edit('    idle=rig.animation_data.action\n    idle.name="背面待机｜双脚支撑"',
'''    for name in ("skirt_lift_outer","skirt_lift_inner"):
        for frame in (1,97):
            set_plane_translation(rig.pose.bones[name],0.,0.,frame)
    idle=rig.animation_data.action
    idle.name="背面待机｜双脚支撑"''')
edit('    action=rig.animation_data.action\n    action.name="背面开枪｜12 帧循环"',
'''    for name in ("skirt_lift_outer","skirt_lift_inner"):
        for frame in (1,13):
            set_plane_translation(rig.pose.bones[name],0.,0.,frame)
    action=rig.animation_data.action
    action.name="背面开枪｜12 帧循环"''')
at=s.index("def make_camera(")
s=s[:at]+'''def make_lift_review(scene,rig):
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


'''+s[at:]
edit('CONTACTS = json.loads(CONTACT_FILE.read_text(encoding="utf-8-sig"))',
'''CONTACTS = json.loads(CONTACT_FILE.read_text(encoding="utf-8-sig"))
LIFT_PROFILE = json.loads(LIFT_PROFILE_FILE.read_text(encoding="utf-8-sig"))''')
edit('make_fire_animation(scene, rig, flash_collection, height)',
'''make_fire_animation(scene, rig, flash_collection, height)
make_lift_review(scene,rig)''')
(root/"build_high_v006.py").write_text(s,encoding="utf8")

