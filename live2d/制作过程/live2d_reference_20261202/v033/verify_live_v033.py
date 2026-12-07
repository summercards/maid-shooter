import bpy,hashlib,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v033"
assert Path(bpy.data.filepath)==root/"live2d_reference_puppet_v033.blend"
s=bpy.context.scene
windows=list(bpy.context.window_manager.windows)
image=bpy.data.images.get("live2d_head_atlas_v033.png")
assert image and image.packed_file
assert hashlib.sha256(image.packed_file.data).digest()==hashlib.sha256((out/image.name).read_bytes()).digest()
assert any(a.type=="IMAGE_EDITOR" and a.spaces.active.image==image for w in windows for a in w.screen.areas)
rig=next(o for o in s.objects if o.type=="ARMATURE")
assert rig.animation_data.action.name=="背面射击｜V033 发饰随动循环"
assert next((c for c in rig.data.collections_all if c.name.startswith("V033｜")),None)
assert len(next(c for c in rig.data.collections_all if c.name.startswith("V033｜")).bones)==8
print(json.dumps({"blend":bpy.data.filepath,"frame":s.frame_current,"loop":[s.frame_start,s.frame_end],
                  "fps":s.render.fps/s.render.fps_base,"atlas":image.name,"head_bones":len(next(c for c in rig.data.collections_all if c.name.startswith("V033｜")).bones)},ensure_ascii=True))
