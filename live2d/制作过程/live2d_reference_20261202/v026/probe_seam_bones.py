import bpy,json
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
s=bpy.context.scene
w,h=s.render.resolution_x,s.render.resolution_y
rig=next(o for o in s.objects if o.type=="ARMATURE")
rear=next(o for o in s.objects if o.get("layer_id")=="skirt_lace_back")
bones=["cloth_lace_far_01_fold","cloth_lace_far_01_hem","cloth_lace_far_02_fold","cloth_lace_far_02_hem"]
for other in s.objects:
    if other.type=="MESH" and other!=rear:
        assert not {g.name for g in other.vertex_groups}&set(bones),other.name
assert all(not rig.pose.bones[n].constraints for n in bones)
def capture():
    bpy.context.view_layer.update()
    a=rear.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v=[world_to_camera_view(s,s.camera,a.matrix_world@v.co) for v in a.data.vertices]
    return np.array([(x.x*w,(1-x.y)*h) for x in v])
frames=np.linspace(1,13,49)
scale=.12
state=[]
jac=[]
for f in frames:
    s.frame_set(int(f),subframe=float(f%1))
    start=capture()
    state.append(start)
    cols=[]
    for bone in (rig.pose.bones[n] for n in bones):
        old=bone.location.copy()
        for direction in (Vector((scale,0,0)),Vector((0,scale,0))):
            bone.location=old+direction
            cols.append((capture()-start)/scale)
        bone.location=old
    jac.append(np.stack(cols,axis=-1))
np.savez_compressed(out/"seam_bone_basis.npz",frames=frames,poses=np.array(state),influence=np.array(jac),bones=np.array(bones))
print("rear vertex groups probed",bones,np.array(jac).shape)

