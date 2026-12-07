from pathlib import Path
import bpy,json
s=bpy.context.scene
s.frame_set(1)
p=Path(__file__).resolve().parent
out={}
for o in s.objects:
    n=o.get("layer_id")
    if n not in {"pelvis","leg_left","leg_right"}:continue
    points=[o.matrix_world@v.co for v in o.data.vertices]
    out[n]={"points":[[float(v.x*100),float(941-v.y*100)] for v in points],
            "faces":[list(a.vertices) for a in o.data.polygons]}
(p/"uv_carriers_at_rest.json").write_text(json.dumps(out),encoding="utf8")
