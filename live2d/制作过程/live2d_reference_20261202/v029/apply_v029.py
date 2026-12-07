import bpy,json
from pathlib import Path
from mathutils import Vector,Matrix
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
root=out.parents[2]
source=out/"v028_调整前现场.blend"
dest=root/"live2d_reference_puppet_v029.blend"
assert Path(bpy.data.filepath)==source and not dest.exists()
s=bpy.context.scene
rig=next(o for o in s.objects if o.type=="ARMATURE")
names=("lace_return_top_edge","lace_return_top_in")
joint=next(o for o in s.objects if o.get("layer_id")=="skirt_lace_back_join")
bound={g.index for g in joint.vertex_groups if g.name in names}
assert {v.index for v in joint.data.vertices if any(g.group in bound and g.weight>0 for g in v.groups)}=={0,1,2,3}
assert all(not any(g.name in names for g in o.vertex_groups) for o in s.objects if o.type=="MESH" and o!=joint)
assert all(not rig.pose.bones[n].children for n in names)
fit=json.loads((out/"upper_stitch_v029.json").read_text("utf8"))
cam=s.camera
w,h=s.render.resolution_x,s.render.resolution_y
world=rig.matrix_world.copy()
def screen(p):
    q=world_to_camera_view(s,cam,p)
    return Vector((q.x*w,(1-q.y)*h))
base=screen(world.translation)
x=screen(world.translation+Vector((1.,0.,0.)))-base
y=screen(world.translation+Vector((0.,1.,0.)))-base
camera_inverse=Matrix((x,y)).transposed().inverted()
xy=camera_inverse@Vector((0.,-1.))
unit=world.to_3x3().inverted()@Vector((xy.x,xy.y,0.))
inward=camera_inverse@Vector((.60,0.))
left_inward=world.to_3x3().inverted()@Vector((inward.x,inward.y,0.))
offsets={n:{} for n in names}
for f,lift in zip(fit["frames"],fit["lift_px"]):
    if lift==0.:
        continue
    s.frame_set(int(f),subframe=f%1.)
    bpy.context.view_layer.update()
    for n in names:
        bone=rig.pose.bones[n]
        direction=unit+left_inward if n=="lace_return_top_edge" else unit
        change=bone.matrix.to_3x3().inverted()@direction*lift
        assert abs(change.z)<1.e-5
        offsets[n][f]=tuple(change)
a=rig.animation_data.action
for name,pose in offsets.items():
    for axis in (0,1):
        curve=a.fcurves.find(rig.pose.bones[name].path_from_id("location"),index=axis)
        pts={k.co.x:k for k in curve.keyframe_points}
        assert set(pose).issubset(pts)
        for value,delta in pose.items():
            pt=pts[value]
            pt.co.y+=delta[axis]
        curve.update()
s.frame_set(5)
assert "FINISHED" in bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
directory=out/"renders";directory.mkdir(exist_ok=True)
for i in range(2,27):
    f=i/2
    s.frame_set(int(f),subframe=f%1.)
    s.render.filepath=str(directory/f"f_{i:02d}.png")
    bpy.ops.render.render(write_still=True)


