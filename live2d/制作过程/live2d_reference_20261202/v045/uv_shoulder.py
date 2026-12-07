import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector
from mathutils.geometry import barycentric_transform
s=bpy.context.scene
s.frame_set(228)
d=bpy.context.evaluated_depsgraph_get()
o=next(o for o in s.objects if o.get("layer_id")=="torso")
e=o.evaluated_get(d)
e.data.calc_loop_triangles()
fr=s.render.resolution_x,s.render.resolution_y
v=[world_to_camera_view(s,s.camera,e.matrix_world@v.co) for v in e.data.vertices]
v=[Vector((q.x*fr[0],(1-q.y)*fr[1],0)) for q in v]
u=e.data.uv_layers.active.data
def within(a,b,c,p):
    z=[(y-x).cross(p-x).z for x,y in ((a,b),(b,c),(c,a))]
    return min(z)>=-1e-7 or max(z)<=1e-7
for y in (160,169,177,185,193,201,209,218,228):
    row=[]
    for x in (985,1006,1019,1028,1037,1046,1055,1064,1073,1082):
        p=Vector((x,y,0))
        uv=None
        for t in e.data.loop_triangles:
            a,b,c=[v[i] for i in t.vertices]
            if within(a,b,c,p):
                uv=barycentric_transform(p,a,b,c,*[Vector((*u[i].uv,0)) for i in t.loops])
                break
        row.append((x,[round(uv[i],3) for i in (0,1)]) if uv else (x,None))
    print("projection",y,row)
print("material",[(n.name,n.image.name) for n in o.data.materials[0].node_tree.nodes if n.type=="TEX_IMAGE"])
