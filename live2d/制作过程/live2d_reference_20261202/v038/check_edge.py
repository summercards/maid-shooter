import bpy
from pathlib import Path
s=bpy.context.scene
o=next(o for o in s.objects if o.get("layer_id")=="skirt_edge")
o.data.calc_loop_triangles()
mat=o.matrix_world
rest=[mat@v.co for v in o.data.vertices]
t=[tuple(x.vertices) for x in o.data.loop_triangles]
def area(p,ids):
    a,b,c=[p[i] for i in ids]
    return ((b-a).cross(c-a)).z
for f in (1,7,11,19,28):
    s.frame_set(f)
    d=bpy.context.evaluated_depsgraph_get()
    e=o.evaluated_get(d)
    p=[e.matrix_world@v.co for v in e.data.vertices]
    print("FRAME",f)
    for i,ids in enumerate(t):
        baseline=area(rest,ids)
        if abs(baseline)<.00003:continue
        ratio=area(p,ids)/baseline
        if not ratio<.35:continue
        print(i,ids,round(ratio,3),[(tuple(round(k,3) for k in rest[v]),[(o.vertex_groups[a.group].name,round(a.weight,2)) for a in o.data.vertices[v].groups]) for v in ids])
