from pathlib import Path
import bpy,json
root=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name.endswith("v020")
rig,=[o for o in s.objects if o.type=="ARMATURE"]
act=rig.animation_data.action
live=[(f.data_path,f.array_index,0. if 'pose.bones["crest_' in f.data_path else 1.)
      for f in act.fcurves if 'pose.bones["crest_' in f.data_path or
      ('pose.bones["cloth_' in f.data_path and f.data_path.endswith(".scale"))]
fallback={}
for alt_name in ("待机动作对象","高抬动作对象"):
    alt=s[alt_name]
    start,end=alt.frame_range
    hits=0
    for path,num,neutral in live:
        if alt.fcurves.find(path,index=num) is not None:
            continue
        bone=path.split('"')[1]
        fc=alt.fcurves.new(path,index=num,action_group=bone)
        for f in (start,end):
            p=fc.keyframe_points.insert(f,neutral)
            p.interpolation="CONSTANT"
        fc.update()
        hits+=1
    fallback[alt_name]=hits
s.frame_set(6)
d={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
atlas,=set(n.image for o in d.values() for m in o.data.materials if m and m.node_tree for n in m.node_tree.nodes if n.type=="TEX_IMAGE")
atlas.filepath="//live2d_reference_atlas_v018.png"
r=Path(bpy.data.filepath)
bpy.ops.wm.save_as_mainfile(filepath=str(r),compress=True,relative_remap=False)
print(json.dumps(fallback,ensure_ascii=True))

