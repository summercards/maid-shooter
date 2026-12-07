from pathlib import Path
import bpy,json
import numpy as np
from math import radians
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parent
s=bpy.context.scene
rig,=[j for j in s.objects if j.type=="ARMATURE"]
parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
tags=("skirt_front","skirt_lace","skirt_back","skirt_lace_back","skirt_edge","skirt_bow")
objects=[parts[k] for k in tags]
def points():
    bpy.context.view_layer.update()
    deps=bpy.context.evaluated_depsgraph_get()
    result=[]
    for o in objects:
        e=o.evaluated_get(deps)
        result.extend([world_to_camera_view(s,s.camera,e.matrix_world@v.co) for v in e.data.vertices])
    return np.array([(v.x*s.render.resolution_x,(1-v.y)*s.render.resolution_y) for v in result])
s.frame_set(1)
start=points()
s.frame_set(6)
peak=points()
D,units=[],[]
for pb in rig.pose.bones:
    b=pb.name
    if not b.startswith("cloth_"):continue
    if b.endswith("_fold"):
        M=(rig.matrix_world.to_3x3()@pb.bone.matrix_local.to_3x3()).inverted()
        for t,axis in (("x",Vector((.01,0,0))),("up",Vector((0,.01,0)))):
            orig=pb.location.copy()
            delta=M@axis
            pb.location=orig+delta
            D.append(points()-peak)
            units.append({"bone":b,"path":"location","unit":list(delta),"tag":t})
            pb.location=orig
    elif b.endswith("_hem"):
        orig=pb.rotation_euler.z
        pb.rotation_euler.z=orig+radians(1)
        D.append(points()-peak)
        units.append({"bone":b,"path":"rotation_euler","index":2,"unit":radians(1),"tag":"rotate"})
        pb.rotation_euler.z=orig
        orig=pb.scale.y
        pb.scale.y=orig+.01
        D.append(points()-peak)
        units.append({"bone":b,"path":"scale","index":1,"unit":.01,"tag":"stretch"})
        pb.scale.y=orig
groups={}
offset=0
for k,o in zip(tags,objects):
    o.data.calc_loop_triangles()
    idx=list(range(offset,offset+len(o.data.vertices)))
    groups[k]={"indices":idx,"triangles":[list(offset+n for n in f.vertices) for f in o.data.loop_triangles]}
    offset+=len(idx)
np.savez_compressed(root/"native_cloth_basis_v020.npz",jacobian=np.stack(D,axis=-1),rest=start,peak=peak)
(root/"cloth_solve_meta.json").write_text(json.dumps({"variables":units,"groups":groups},indent=2),"utf8")
print(json.dumps({"vertex_samples":len(start),"pose_channels":len(units),"final_restore":float(np.max(np.abs(points()-peak)))},ensure_ascii=True))

