import bpy,json
from pathlib import Path
p=Path(r"I:/工作项目/女仆射击/live2d")
assert Path(bpy.data.filepath)==p/"live2d_reference_puppet_v030.blend",bpy.data.filepath
assert bpy.context.scene.frame_current==1
parts={o.get("layer_id"):o for o in bpy.context.scene.objects if o.type=="MESH"}
assert all(not parts[k].hide_get() and not parts[k].hide_render for k in ("hair_front","hair_back","hair_fringe"))
w,=bpy.context.window_manager.windows
a=[r for r in w.screen.areas if r.type=="IMAGE_EDITOR"]
assert a and all(r.spaces.active.image.name=="live2d_reference_atlas_v030.png" for r in a)
print(json.dumps({"version":Path(bpy.data.filepath).name,"frame":bpy.context.scene.frame_current,"right_atlas":a[0].spaces.active.image.name,"hair_layers":3}))

