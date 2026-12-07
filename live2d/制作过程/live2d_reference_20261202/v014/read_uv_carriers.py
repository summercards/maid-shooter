from pathlib import Path
import bpy,json
root=Path(__file__).resolve().parent
s=bpy.context.scene
out={}
carriers={}
for frame in (1,3,4,6):
    s.frame_set(frame)
    dg=bpy.context.evaluated_depsgraph_get()
    keys=("leg_right","skirt_lace","skirt_lace_back","skirt_front","skirt_back","skirt_edge")
    for obj in s.objects:
        name=obj.get("layer_id")
        if name not in keys:continue
        e=obj.evaluated_get(dg)
        pix=[e.matrix_world@z.co for z in e.data.vertices]
        uv=obj.data.uv_layers.active.data
        bbox=list(obj["source_bbox"])
        src=[None for z in e.data.vertices]
        for loop in obj.data.loops:
            x,y=uv[loop.index].uv
            src[loop.vertex_index]=(bbox[0]+x*(bbox[2]-bbox[0]),bbox[1]+(1-y)*(bbox[3]-bbox[1]))
        carriers[f"{name}_{frame:02}"]={"p":[(p.x*100,941-p.y*100) for p in pix],
                             "uv":src,"tris":[list(f.vertices) for f in obj.data.polygons],"bbox":bbox,"z":obj.location.z}
(root/"screen_uv_anchors.json").write_text(json.dumps(carriers),encoding="utf8")
