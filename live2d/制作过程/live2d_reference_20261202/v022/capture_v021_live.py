from pathlib import Path
import bpy,json
root=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v022")
old=Path(r"I:/工作项目/shellstrom2/ShellStorm2-backup/2026-12-04_live2d_reference_v022/before_edits/v021_live_before_v022.blend")
old.parent.mkdir(parents=True,exist_ok=True)
assert not old.exists()
s=bpy.context.scene
p=Path(bpy.data.filepath)
assert p.name=="live2d_reference_puppet_v021.blend"
r,=[o for o in s.objects if o.type=="ARMATURE"]
active=r.animation_data.action
lookup={
 "file":str(p),"frame":s.frame_current+s.frame_subframe,"mode":bpy.context.mode,
 "active":active.name,
 "scene":s.name,
 "frame_range":[s.frame_start,s.frame_end],
 "display":[r.show_in_front,r.data.display_type],
 "selection":[b.name for b in r.data.bones if b.select],
 "bones":{b.name:{"loc":list(b.location),"rot":list(b.rotation_euler),"quat":list(b.rotation_quaternion),
         "scale":list(b.scale),"mode":b.rotation_mode,"parent":b.parent.name if b.parent else None,
         "basis":[list(row) for row in b.matrix_basis]} for b in r.pose.bones},
 "objects":{o.get("layer_id",o.name):{"pos":list(o.location),"scale":list(o.scale),
          "hide":o.hide_get(),"data":o.data.name if o.data else None} for o in s.objects},
}
(root/"v021_live_pose.json").write_text(json.dumps(lookup,ensure_ascii=False,indent=2),"utf8")
bpy.ops.wm.save_as_mainfile(filepath=str(old),copy=True,compress=True)
print(json.dumps({k:lookup[k] for k in ("file","frame","mode","active","scene","frame_range","selection")},ensure_ascii=False))

