import bpy
from pathlib import Path
r=Path(r"I:/工作项目/女仆射击/live2d")
base=r/"live2d_reference_puppet_v043.blend"
assert Path(bpy.data.filepath)==base
o=r/"制作过程/live2d_reference_20261202/v044"
p=o/"V043_转视角前现场.blend"
if not p.exists():
    assert bpy.ops.wm.save_as_mainfile(filepath=str(p),copy=True,relative_remap=False,compress=True)=={"FINISHED"}
s=bpy.context.scene
print(f"{s.name} {s.camera.location[:]} {s.camera.rotation_euler[:]} {s.camera.data.ortho_scale} {s.render.resolution_x}x{s.render.resolution_y}")
