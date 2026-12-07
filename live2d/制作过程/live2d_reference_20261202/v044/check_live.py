import bpy
from pathlib import Path
p=Path(bpy.data.filepath)
s=bpy.context.scene
assert p.name=="live2d_reference_puppet_v044.blend" and s.name.startswith("03")
assert s.frame_end==228 and len(bpy.data.scenes)==3
s.frame_set(192)
end=s.camera.location.x
s.frame_set(1)
assert s.camera.location.x>end
print({"file":str(p),"scene":s.name,"frame":s.frame_current,"end":end,"start":s.camera.location.x,
    "views":[(ar.spaces.active.region_3d.view_perspective,ar.spaces.active.shading.type) for ar in bpy.context.screen.areas if ar.type=="VIEW_3D"]})
