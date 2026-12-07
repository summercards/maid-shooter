import bpy, json
s=bpy.context.scene
o=next(x for x in s.objects if x.get("layer_id")=="arm_near")
def pose(f):
    s.frame_set(f)
    d=bpy.context.evaluated_depsgraph_get()
    e=o.evaluated_get(d)
    return [e.matrix_world@v.co for v in e.data.vertices]
def area(v,key):
    a,b,c=[v[i] for i in key]
    return (b-a).cross(c-a).z
o.data.calc_loop_triangles()
a,b=pose(1),pose(210)
rows=[(tuple(t.vertices),area(a,t.vertices),area(b,t.vertices)) for t in o.data.loop_triangles if area(a,t.vertices)*area(b,t.vertices)<0]
print("BAD",rows)
for i,a in enumerate(b):
    print("POS",i,round(a.x*100,2),round(941-a.y*100,2))

