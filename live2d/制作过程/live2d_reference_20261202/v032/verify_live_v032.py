import bpy, json, hashlib
from pathlib import Path
s=bpy.context.scene
w=bpy.context.window or bpy.context.window_manager.windows[0]
assert Path(bpy.data.filepath).name=="live2d_reference_puppet_v032.blend"
images=[(i.name,tuple(i.size),hashlib.sha256(i.packed_file.data).hexdigest()) for i in bpy.data.images
        if i.name in ("live2d_reference_atlas_v023.png","live2d_head_atlas_v032.png")]
editors=[(a.x,a.width,a.type,(a.spaces.active.image.name if a.type=="IMAGE_EDITOR" and a.spaces.active.image else ""))
         for a in w.screen.areas]
assert any(row[3]=="live2d_head_atlas_v032.png" for row in editors)
print(json.dumps({"current":bpy.data.filepath,"frame":s.frame_current,"start":s.frame_start,"end":s.frame_end,
 "images":images,"views":editors,"head_parts":[o.name for o in s.objects if o.get("layer_id","").startswith("head_v032_")],
 "view_modes":[(a.spaces.active.shading.type,a.spaces.active.region_3d.view_perspective) for a in w.screen.areas if a.type=="VIEW_3D"]},ensure_ascii=True))
