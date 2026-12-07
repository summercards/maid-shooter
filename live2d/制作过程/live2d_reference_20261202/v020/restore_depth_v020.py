import bpy
from pathlib import Path
import json
root=Path(__file__).resolve().parent
s=bpy.context.scene
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
source=json.loads((root.parent/"v017/blender_support_v017.json").read_text("utf8"))["objects"]
ob=parts["skirt_front"]
before=ob.location.z
ob.location.z=source["skirt_front"]["loc"][2]
depth=("skirt_back","skirt_lace_back","pelvis","leg_right","skirt_lace","skirt_front","skirt_edge","skirt_bow")
after=[parts[k].location.z for k in depth]
assert after==sorted(set(after))
s.frame_set(1)
t=root/"v019_depth_restored.blend"
bpy.ops.wm.save_as_mainfile(filepath=str(t),compress=True,relative_remap=False)
(root/"z_restore_v020.json").write_text(json.dumps({"layer":"skirt_front","before":before,"after":ob.location.z,"layer_depths":dict(zip(depth,after))},indent=2),"utf8")
directory=root/"baseline"
directory.mkdir(exist_ok=True)
def shot(f,path):
    s.frame_set(f)
    s.render.filepath=str(directory/path)
    bpy.ops.render.render(write_still=True)
for f in (1,4,5,6,7,12,13):shot(f,f"frame_{f:02}.png")
keep={o.name:o.hide_render for o in parts.values()}
for target in ("skirt_back","skirt_lace_back","skirt_lace","skirt_front","skirt_edge","pelvis"):
    for o in parts.values(): o.hide_render=parts[target]!=o
    shot(6,target+"_06.png")
for o in parts.values():o.hide_render=keep[o.name]

