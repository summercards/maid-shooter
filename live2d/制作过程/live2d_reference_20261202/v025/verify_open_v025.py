import bpy, json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
target=root/"live2d_reference_puppet_v025.blend"
assert Path(bpy.data.filepath)==target,bpy.data.filepath
assert bpy.context.scene.frame_current==1
parts={o.get("layer_id"):o for o in bpy.context.scene.objects if o.type=="MESH"}
assert all(not parts[k].hide_render and not parts[k].hide_get() for k in ("skirt_lace","skirt_lace_back"))
assert "前衬转折" not in parts["skirt_lace"]
print(json.dumps({"version":target.name,"frame":bpy.context.scene.frame_current,"mode":bpy.context.mode}))

