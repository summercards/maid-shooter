import bpy, json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v024"
target=root/"live2d_reference_puppet_v023.blend"
assert Path(bpy.data.filepath)==target, bpy.data.filepath
s=bpy.context.scene
rig=next(o for o in s.objects if o.type=="ARMATURE")
acts=rig.animation_data.action
guide=[b for b in rig.pose.bones if any(i in b.name.lower() for i in ('bust','chest','breast'))]
def props(b):
    return {"parent":b.parent.name if b.parent else "", "rotation_mode":b.rotation_mode,
            "head_local":list(b.bone.head_local), "tail_local":list(b.bone.tail_local),
            "matrix_local":[list(r) for r in b.bone.matrix_local], "lock_location":list(b.lock_location),
            "lock_rotation":list(b.lock_rotation), "constraints":[c.type for c in b.constraints]}
meta={"active":str(target),"dirty":bpy.data.is_dirty,"frame":s.frame_current,"fps":s.render.fps/s.render.fps_base,"bones":{b.name:props(b) for b in guide},
      "curves":{(c.data_path+"#"+str(c.array_index)):{"keys":[list(k.co) for k in c.keyframe_points],
          "samples":[c.evaluate(f/4) for f in range(4,53)],"modifiers":[m.type for m in c.modifiers]}
                for c in acts.fcurves if any(('["%s"]'%b.name) in c.data_path for b in guide)},
      "meshes_with_bust":{o.get("layer_id",o.name):[(v.index,list(o.matrix_world@v.co),[(o.vertex_groups[g.group].name,g.weight) for g in v.groups])
                        for v in o.data.vertices if any("bust" in o.vertex_groups[g.group].name.lower() and g.weight>0.001 for g in v.groups)]
                        for o in s.objects if o.type=="MESH" and any("bust" in g.name.lower() for g in o.vertex_groups)}}
backup=out/"v023_调整前现场.blend"
assert not backup.exists()
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(backup),copy=True,relative_remap=False,compress=True)
(out/"rig_inputs.json").write_text(json.dumps(meta,ensure_ascii=True),"utf8")
print(json.dumps({"frame":meta["frame"],"dirty":meta["dirty"],"bones":list(meta["bones"]),"fps":meta["fps"],
   "mesh_counts":{k:len(v) for k,v in meta["meshes_with_bust"].items()},"curve_channel_count":len(meta["curves"])},ensure_ascii=True))

