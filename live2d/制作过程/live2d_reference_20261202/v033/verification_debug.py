import bpy,hashlib,json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
out=root/"制作过程/live2d_reference_20261202/v033"
print(bool(Path(bpy.data.filepath)==root/"live2d_reference_puppet_v033.blend"))
s=bpy.context.scene
windows=list(bpy.context.window_manager.windows)
image=bpy.data.images.get("live2d_head_atlas_v033.png")
print(bool(image and image.packed_file))
print(bool(hashlib.sha256(image.packed_file.data).digest()==hashlib.sha256((out/image.name).read_bytes()).digest()))
print(bool(any(a.type=="IMAGE_EDITOR" and a.spaces.active.image==image for w in windows for a in w.screen.areas)))
rig=next(o for o in s.objects if o.type=="ARMATURE")
print(bool(rig.animation_data.action.name=="背面射击｜V033 发饰随动循环"))
print(bool(rig.data.collections.get("V033｜头饰随动")))
print(bool(len(rig.data.collections["V033｜头饰随动"].bones)==8))
print(json.dumps({"blend":bpy.data.filepath,"frame":s.frame_current,"loop":[s.frame_start,s.frame_end],
                  "fps":s.render.fps/s.render.fps_base,"atlas":image.name,"head_bones":len(rig.data.collections["V033｜头饰随动"].bones)},ensure_ascii=True))
