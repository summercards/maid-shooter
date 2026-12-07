import bpy,json,hashlib
from pathlib import Path
out=Path(__file__).resolve().parent
v=Path(bpy.data.filepath).stem[-3:]
assert v in ("041","042")
scene=bpy.context.scene
assert scene.frame_end==37 and scene.render.fps==24
shoot=next(s for s in bpy.data.scenes if s.frame_end==12)
rig=next(o for o in scene.objects if o.type=="ARMATURE")
def dg(x):
    return hashlib.sha256(repr(x).encode()).hexdigest()
def curves(s):
    r=next(o for o in s.objects if o.type=="ARMATURE")
    ad=r.animation_data
    bag=ad.action.layers[0].strips[0].channelbag(ad.action_slot)
    return {f"{c.data_path}|{c.array_index}":dg((c.extrapolation,[m.type for m in c.modifiers],
                     [(k.co[:],k.handle_left[:],k.handle_right[:],k.interpolation) for k in c.keyframe_points])) for c in bag.fcurves}
obj={o.get("layer_id",o.name):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
feet={"shoe_left","shoe_right"}
allowed={"pelvis","chest","neck","head","bust","arm_upper_near","arm_fore_near","hand_near","hold_far","arm_upper_far","arm_fore_far","hand_far"}
upper={"torso","neck","arm_near","arm_far","hand_near","hand_far","gun","pelvis","skirt_bow","head_occlusion_collar"}
upper|={name for name in obj if name.startswith("head_")}
shape={k:dg(([p.co[:] for p in o.data.vertices],[(u.name,[p.uv[:] for p in u.data]) for u in o.data.uv_layers],
              [[(g.group,g.weight) for g in p.groups] for p in o.data.vertices],[m.name for m in o.data.materials]))
         for k,o in obj.items()}
def capture():
    dep=bpy.context.evaluated_depsgraph_get()
    return {k:[e.matrix_world@p.co for p in e.data.vertices] for k,o in obj.items() for e in [o.evaluated_get(dep)]}
def area(p,tri):
    a,b,c=[p[i] for i in tri]
    return ((b-a).cross(c-a)).z
scene.frame_set(1)
rest=capture()
tri={}
for k,o in obj.items():
    o.data.calc_loop_triangles()
    tri[k]=[(index,area(rest[k],index)) for t in o.data.loop_triangles for index in [tuple(t.vertices)] if abs(area(rest[k],index))>.00003]
minrat={}
motions=[]
for i in range(149):
    scene.frame_set(1+i//4,subframe=(i%4)*.25)
    data=capture()
    for k,values in data.items():
        if tri[k]:
            d=min(area(values,t)/a for t,a in tri[k])
            minrat[k]=min(d,minrat.get(k,1.))
    bones={}
    ratios={}
    for side in ("left","right"):
        for limb in ("thigh","calf"):
            b=rig.pose.bones[f"{limb}_{side}"]
            ratios[b.name]=b.length/b.bone.length
    for k in allowed:
        p=rig.pose.bones[k]
        mat=rig.matrix_world@p.matrix
        bones[k]=[mat.translation[:],[row[:] for row in mat.to_3x3()]]
    motions.append({"upper":{k:[p[:] for p in data[k]] for k in sorted(upper)},
                    "bones":bones,"feet":{k:[p[:] for p in data[k]] for k in sorted(feet)},"ratio":ratios})
if v=="042":
    assert min(minrat.values())>0,minrat
    outdir=out/"实渲";outdir.mkdir(exist_ok=True)
    scene.render.resolution_percentage=66
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    for f in range(1,39):
        scene.frame_set(f)
        scene.render.filepath=str(outdir/f"frame_{f:03d}.png")
        bpy.ops.render.render(write_still=True)
(out/f"capture_{v}.json").write_text(json.dumps({"samples":motions,"curves":curves(scene),"shoot":curves(shoot),"mesh":shape,
                                            "min_areas":minrat},ensure_ascii=False),"utf-8")
