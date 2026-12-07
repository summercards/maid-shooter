from pathlib import Path
import bpy
import json
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
s.frame_set(1)
d=bpy.context.evaluated_depsgraph_get()
parts={}
for ob in s.objects:
    if ob.get("layer_id") not in ("skirt_front","skirt_back","skirt_lace","skirt_lace_back","skirt_bow","skirt_edge"):
        continue
    eval=ob.evaluated_get(d)
    cam=lambda p: world_to_camera_view(s,s.camera,p)
    delta=max((ob.matrix_world@x.co-eval.matrix_world@y.co).length for x,y in zip(ob.data.vertices,eval.data.vertices))
    p=[cam(eval.matrix_world@v.co) for v in eval.data.vertices]
    xs=[u.x*s.render.resolution_x for u in p]
    ys=[(1-u.y)*s.render.resolution_y for u in p]
    parts[ob["layer_id"]]={"geom_px":[min(xs),min(ys),max(xs),max(ys)],"scale":[],"vertices":len(p),
        "delta_3d":delta,"modifiers":[[m.type,m.use_deform_preserve_volume] for m in ob.modifiers]}
o=Path(__file__).resolve().parent/"frame1_old_surface.json"
o.write_text(json.dumps(parts,indent=2),encoding="utf8")
print(json.dumps(parts,ensure_ascii=True))

