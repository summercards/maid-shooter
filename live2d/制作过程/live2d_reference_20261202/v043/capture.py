import bpy,json
from pathlib import Path
r=Path(r"I:/工作项目/女仆射击/live2d")
o=r/"制作过程/live2d_reference_20261202/v043"
o.mkdir(exist_ok=True)
assert Path(bpy.data.filepath)==r/"live2d_reference_puppet_v042.blend"
p=o/"V042_胸部微调前.blend"
if not p.is_file():
    assert bpy.ops.wm.save_as_mainfile(filepath=str(p),relative_remap=False,copy=True,compress=True)=={"FINISHED"}
s=bpy.context.scene
arm=next(x for x in s.objects if x.type=="ARMATURE")
b=arm.pose.bones["bust"]
a=arm.animation_data
if a.action:
    bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
    print("bust curves",[(fc.data_path,fc.array_index,[(f,round(fc.evaluate(f),4)) for f in (1,7,11,16,22,28,32,37)]) for fc in bag.fcurves if '["bust"]' in fc.data_path])
for m in s.objects:
    if m.type!="MESH" or m.hide_render or "bust" not in m.vertex_groups:
        continue
    g=m.vertex_groups["bust"]
    print(m.get("layer_id"),[(v.index,[round(x,3) for x in m.matrix_world@v.co],round(w.weight,3)) for v in m.data.vertices for w in v.groups if w.group==g.index and w.weight>.01])
