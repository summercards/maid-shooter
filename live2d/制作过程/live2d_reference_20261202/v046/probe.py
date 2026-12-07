import bpy
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
s.frame_set(228)
d=bpy.context.evaluated_depsgraph_get()
obj={n.get("layer_id"):n for n in s.objects if n.type=="MESH" and not n.hide_render}
for k in ("skirt_front","skirt_back","skirt_lace","skirt_lace_back","skirt_edge"):
    e=obj[k].evaluated_get(d)
    xy=[e.matrix_world @ v.co for v in e.data.vertices]
    print("SK",k,len(xy),[(i,int(100*v.x),round(941.-v.y*100,1)) for i,v in enumerate(xy)])
