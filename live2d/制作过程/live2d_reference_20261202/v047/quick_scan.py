import bpy,json
from mathutils import Vector
from pathlib import Path
o=Path(__file__).resolve().parent
s=bpy.context.scene
assert s.name.startswith("03") and s.frame_end==228
idle=next(c for c in bpy.data.scenes if c.frame_end==37)
rig=next(n for n in s.objects if n.type=="ARMATURE" and not n.name.startswith("转视角"))
ctrl=next(n for n in s.objects if n.type=="ARMATURE" and n!=rig)
objs={n.get("layer_id"):n for n in s.objects if n.type=="MESH" and not n.hide_render}
def take():
    d=bpy.context.evaluated_depsgraph_get()
    return {k:[e.matrix_world@p.co for p in e.data.vertices] for k,n in objs.items() for e in [n.evaluated_get(d)]}
def area(verts,a):
    x,y,z=[verts[i] for i in a]
    return ((y-x).cross(z-x)).z
def center(verts):
    return sum(verts,Vector())/len(verts)
s.frame_set(1)
base=take()
tri={}
for k,n in objs.items():
    n.data.calc_loop_triangles()
    tri[k]=[(tuple(p.vertices),area(base[k],p.vertices)) for p in n.data.loop_triangles if abs(area(base[k],p.vertices))>.000035]
minimum={}
maximum={}
flips={}
data={}
cam=s.camera
for f in range(1,230):
    s.frame_set(f)
    pts=take()
    for k in pts:
        if not tri[k]:continue
        vals=[area(pts[k],vs)/a for vs,a in tri[k]]
        minimum[k]=min(minimum.get(k,1),min(vals))
        maximum[k]=max(maximum.get(k,1),max(vals))
        if min(vals)<=0:flips.setdefault(k,[]).append([f,min(vals)])
    data[f]={"cam":cam.location.x,"pelvis":rig.pose.bones["pelvis"].head[:],
             "upper":[list(center(pts[k])) for k in ("head_v032_face","torso","gun")],
             "feet":[list(center(pts[k])) for k in ("shoe_left","shoe_right")]}
selected={}
for f in (1,7,80,170,192,205,229):
    s.frame_set(f)
    selected[f]={k:[p[:] for p in v] for k,v in take().items()}
bear={}
win=bpy.context.window
win.scene=idle
for f in (1,7,20,28,37):
    idle.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    old={k:[e.matrix_world@p.co for p in e.data.vertices]
         for n in idle.objects if n.type=="MESH" and not n.hide_render
         for k,e in [(n.get("layer_id"),n.evaluated_get(dg))]}
    bear[f]={k:[v[:] for v in vals] for k,vals in old.items()}
win.scene=s
r={"min_areas":minimum,"max_areas":maximum,"flips":flips,"samples":data,"selected":selected,"idle":bear}
(o/"初检.json").write_text(json.dumps(r,ensure_ascii=False),"utf-8")
print(json.dumps({"min_areas":minimum,"max_areas":maximum,"flips":{k:[len(q),q[0],min(v for f,v in q)] for k,q in flips.items()}},ensure_ascii=True))

