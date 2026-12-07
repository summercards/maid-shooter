import math
from pathlib import Path
import bpy
from mathutils import Vector, Matrix
from mathutils.geometry import barycentric_transform

folder=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name.endswith("（V046）") and s.frame_end==228
s.name="03｜镜头左移・手臂比例（V047）"
arm=next(o for o in s.objects if o.get("layer_id")=="arm_near")
view=next(m.object for m in arm.modifiers if m.name.startswith("第二层"))
body=next(m.object for m in arm.modifiers if m.name=="骨骼蒙皮")
modifier=next(m for m in arm.modifiers if m.object==view)

def project():
    dg=bpy.context.evaluated_depsgraph_get()
    ob=arm.evaluated_get(dg)
    return [(ob.matrix_world@v.co).to_2d() for v in ob.data.vertices]

# Calibrate the view with a neutral hold pose. The original idle rig still
# deforms the mesh before the view offsets are applied.
s.frame_set(192)
legacy=project()
modifier.show_viewport=False
raw=project()
modifier.show_viewport=True
arm.data.calc_loop_triangles()
triangles=[t.vertices[:] for t in arm.data.loop_triangles]

def find_view_point(p):
    planar=Vector((*p,0.))
    for ids in triangles:
        corners=[raw[i].to_3d() for i in ids]
        a,b,c=corners
        signs=[(v-u).cross(planar-u).z for u,v in ((a,b),(b,c),(c,a))]
        if min(signs)<-1e-9 and max(signs)>1e-9:
            continue
        target=[legacy[i].to_3d() for i in ids]
        return barycentric_transform(planar,*corners,*target).to_2d()
    nearest=min(range(len(raw)),key=lambda i:(raw[i]-p).length_squared)
    return p + legacy[nearest]-raw[nearest]

pose=body.pose.bones
project_bone=lambda v:(body.matrix_world@v).to_2d()
shoulder=project_bone(pose["arm_upper_near"].head)
elbow=project_bone(pose["arm_fore_near"].head)
wrist=project_bone(pose["hand_near"].head)
new_shoulder=find_view_point(shoulder)+Vector((-.158,0.))
new_wrist=find_view_point(wrist)
prev_elbow=find_view_point(elbow)
upper_length=(elbow-shoulder).length
lower_length=(wrist-elbow).length
axis=new_wrist-new_shoulder
distance=axis.length
direction=axis.normalized()
arc=(upper_length**2-lower_length**2+distance**2)/(2*distance)
assert abs(arc)<upper_length
offset=math.sqrt(upper_length**2-arc**2)
normal=Vector((-direction.y,direction.x))
branches=[new_shoulder+direction*arc+normal*t*offset for t in (-1.,1.)]
new_elbow=min(branches,key=lambda p:(p-prev_elbow).length_squared)
print("IK", [tuple(round(v,4) for v in q) for q in (shoulder,elbow,wrist,new_shoulder,new_elbow,new_wrist)])

def turn(start,end,new_start,new_end):
    a=(end-start).normalized()
    b=(new_end-new_start).normalized()
    cos=a.dot(b)
    sin=a.x*b.y-a.y*b.x
    rot=Matrix(((cos,-sin),(sin,cos)))
    return lambda p:new_start+rot@(p-start)
upper=turn(shoulder,elbow,new_shoulder,new_elbow)
fore=turn(elbow,wrist,new_elbow,new_wrist)
calibration={
    "arm_upper_near":lambda p,i:upper(p),
    "arm_fore_near":lambda p,i:fore(p),
    "chest":lambda p,i:legacy[i].lerp(p+new_shoulder-shoulder,.69),
    "hand_near":lambda p,i:legacy[i],
}
desired=[]
for v in arm.data.vertices:
    p=raw[v.index]
    ws=[(arm.vertex_groups[g.group].name,g.weight) for g in v.groups]
    available=[(calibration[name],w) for name,w in ws if name in calibration]
    # The small interior triangle beside the elbow hinge spans both bones.
    # Keep its center in the same blend band as the two adjacent vertices.
    elbow_transition={19:.66,20:.87}
    if v.index in elbow_transition:
        w=elbow_transition[v.index]
        available=[(calibration["arm_upper_near"],w),(calibration["arm_fore_near"],1.-w)]
    assert abs(sum(w for _,w in available)-1.)<1e-6
    target=sum((f(p,v.index)*w for f,w in available),Vector((0.,0.)))
    desired.append(target-p)
bounds=[(min(v[i] for v in desired)-.0001,max(v[i] for v in desired)+.0001) for i in (0,1)]
corners=[(bounds[0][i],bounds[1][j]) for i,j in ((0,0),(1,0),(0,1),(1,1))]
old_bones=set(view.data.bones.keys())
active=bpy.context.view_layer.objects.active
selection=tuple(bpy.context.selected_objects)
for o in selection:
    o.select_set(False)
view.hide_set(False)
view.select_set(True)
bpy.context.view_layer.objects.active=view
bpy.ops.object.mode_set(mode="EDIT")
tag="近侧手臂等长转视角"
names=[]
for i in range(4):
    bone=view.data.edit_bones.new(f"近侧手臂比例.{i+1}")
    bone.head=(9.30+i*.25,6.66,0.)
    bone.tail=(bone.head.x,bone.head.y+.18,0.)
    names.append(bone.name)
bpy.ops.object.mode_set(mode="OBJECT")
bank=view.data.collections.new(tag)
for name in names:
    bone=view.data.bones[name]
    for other in tuple(bone.collections):
        other.unassign(bone)
    bank.assign(bone)
groups=arm.vertex_groups
for g in tuple(groups):
    if g.name in old_bones:
        groups.remove(g)
weights=[groups.new(name=n) for n in names]
for i,p in enumerate(desired):
    x=(p.x-bounds[0][0])/(bounds[0][1]-bounds[0][0])
    y=(p.y-bounds[1][0])/(bounds[1][1]-bounds[1][0])
    for g,w in zip(weights,((1-x)*(1-y),x*(1-y),(1-x)*y,x*y)):
        if w>0.:
            g.add([i],w,"REPLACE")
for n,shift in zip(names,corners):
    b=view.pose.bones[n]
    for f,q in ((1,0.), (33,.043), (74,.228), (114,.48), (152,.79), (179,.955), (192,1.), (228,1.)):
        b.location=(shift[0]*q,shift[1]*q,0.)
        b.keyframe_insert(data_path="location",frame=f,group=tag)
ad=view.animation_data
for fc in ad.action.layers[0].strips[0].channelbag(ad.action_slot).fcurves:
    if fc.group and fc.group.name==tag:
        for k in fc.keyframe_points:
            k.handle_left_type=k.handle_right_type="AUTO_CLAMPED"
        fc.update()

arm["错位控制组"]=tag
arm["投影标定"]="只校正近侧肩、肘和前臂。握持顶点沿用 V046。"
for o in bpy.context.selected_objects:
    o.select_set(False)
view.hide_set(True)
for o in selection:
    if not o.hide_get():
        o.select_set(True)
bpy.context.view_layer.objects.active=active
s.frame_set(1)
bpy.context.preferences.filepaths.save_version=0
target=folder.parents[2]/"live2d_reference_puppet_v047.blend"
assert bpy.ops.wm.save_as_mainfile(filepath=str(target),relative_remap=False,compress=True)=={"FINISHED"}
print("V047 saved")



