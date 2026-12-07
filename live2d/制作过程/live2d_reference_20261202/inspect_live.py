import bpy
import json
print(json.dumps({
    "version": bpy.app.version_string,
    "filepath": bpy.data.filepath,
    "is_dirty": bpy.data.is_dirty,
    "active_scene": bpy.context.scene.name,
    "scenes": [{"name":s.name, "objects":len(s.objects)} for s in bpy.data.scenes],
    "mode": bpy.context.mode,
    "screens": [s.name for s in bpy.data.screens],
}, ensure_ascii=True))

