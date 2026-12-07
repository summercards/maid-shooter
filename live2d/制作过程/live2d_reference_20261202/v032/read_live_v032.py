import bpy,json
from pathlib import Path
s=bpy.context.scene
print(json.dumps({"path":bpy.data.filepath,"dirty":bpy.data.is_dirty,"frame":s.frame_current,
 "views":[[a.x,a.width,a.type,(a.spaces.active.image.name if a.type=="IMAGE_EDITOR" and a.spaces.active.image else "")] for a in bpy.context.screen.areas],
 "body":[(o.name,o.get("layer_id"),round(o.location.z,4)) for o in s.objects if o.type=="MESH" and (o.get("layer_id") or "").startswith(("torso","arm","neck","chest","breast"))]},ensure_ascii=True))
