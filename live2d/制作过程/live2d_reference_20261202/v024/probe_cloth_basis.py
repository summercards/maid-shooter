import bpy,json
import numpy as np
from pathlib import Path
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
sc=bpy.context.scene
cam=sc.camera
w,h=sc.render.resolution_x,sc.render.resolution_y
parts={o.get("layer_id"):o for o in sc.objects if o.type=="MESH"}
frames=np.linspace(1,13,49)
def project(v):
    q=world_to_camera_view(sc,cam,v)
    return (q.x*w,(1-q.y)*h)
def coords(o):
    return np.array([project(o.matrix_world@v.co) for v in o.data.vertices])
def evaluate(o):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    return coords(o.evaluated_get(dg))
delta=12.
payload={}
for key in ("skirt_lace","skirt_lace_back"):
    ob=parts[key]
    m=ob.data
    m.calc_loop_triangles()
    faces=np.array([list(t.vertices) for t in m.loop_triangles])
    init=np.array([list(v.co) for v in m.vertices],np.float32)
    rest=coords(ob)
    O=Vector(project(ob.matrix_world@Vector((0,0,0))))
    x=Vector(project(ob.matrix_world@Vector((1,0,0))))-O
    y=Vector(project(ob.matrix_world@Vector((0,1,0))))-O
    B=Matrix((x,y)).transposed().inverted()
    states=[]
    basis=[]
    for f in frames:
        sc.frame_set(int(f),subframe=float(f%1))
        m.vertices.foreach_set("co",init.flatten())
        m.update()
        a=evaluate(ob)
        states.append(a)
        local=[]
        for v in (Vector((delta,0)),Vector((0,delta))):
            offset=B@v
            b=init+np.array([offset.x,offset.y,0.],np.float32)
            m.vertices.foreach_set("co",b.flatten())
            m.update()
            local.append((evaluate(ob)-a)/delta)
        basis.append(np.stack(local,axis=-1))
        m.vertices.foreach_set("co",init.flatten())
        m.update()
    payload[key+"_p"]=np.array(states)
    payload[key+"_A"]=np.array(basis)
    payload[key+"_rest"]=rest
    payload[key+"_tri"]=faces
np.savez_compressed(out/"cloth_deform_inputs.npz",**payload)
print("captured",[(k,v.shape) for k,v in payload.items()])

