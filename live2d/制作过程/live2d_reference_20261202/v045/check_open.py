from pathlib import Path
import bpy
s=bpy.context.scene
assert Path(bpy.data.filepath).name=="live2d_reference_puppet_v045.blend"
assert s.name.endswith("（V045）") and s.frame_current==192 and len(bpy.data.scenes)==3
print(s.name,"frame",s.frame_current,"end",s.frame_end)
