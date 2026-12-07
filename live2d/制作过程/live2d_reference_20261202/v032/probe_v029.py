import bpy,json
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
s=bpy.context.scene
s.frame_set(1)
r=next(o for o in s.objects if o.type=="ARMATURE")
ob={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
keys=("hair_back","hair_front","hair_bow","face","eye","brow","mouth","neck","torso","arm_near")
def screen(p):
    q=world_to_camera_view(s,s.camera,p)
    return [q.x*s.render.resolution_x,(1-q.y)*s.render.resolution_y,q.z]
scene={}
for k in keys:
    o=ob[k]
    m=o.data
    m.calc_loop_triangles()
    scene[k]={"z":o.location.z,"matrix":[list(w) for w in o.matrix_world],"vertices":[screen(o.matrix_world@v.co) for v in m.vertices],
              "tris":[list(f.vertices) for f in m.loop_triangles],
              "weights":[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in m.vertices]}
a=r.animation_data.action
bs=("head","hair_back","hair_front","hair_bow","eye","neck")
actions={b:{k.data_path+"#"+str(k.array_index):[(p.co.x,p.co.y) for p in k.keyframe_points] for k in a.fcurves if f'["{b}"]' in k.data_path} for b in bs}
for b in bs:
    scene[b+"_bone"]={"head":screen(r.matrix_world@r.pose.bones[b].bone.head_local),
                       "tail":screen(r.matrix_world@r.pose.bones[b].bone.tail_local),"tracks":actions[b]}
(out/"geometry_v029.json").write_text(json.dumps(scene,ensure_ascii=False),"utf8")
print(json.dumps({k:{"depth":scene[k]["z"],"weights":sorted({g for v in scene[k]["weights"] for g in v})} for k in keys}))
print(json.dumps({k:[round(v,2) for v in scene[k+"_bone"]["head"]] for k in bs}))
folder=out/"before";folder.mkdir(exist_ok=True)
def render(label,f):
    s.frame_set(f)
    s.render.filepath=str(folder/f"{label}_{f:02d}.png")
    bpy.ops.render.render(write_still=True)
for f in range(1,14):render("frame",f)
flags={o:o.hide_render for o in ob.values()}
for k in ("hair_front","hair_back","hair_bow","face","eye","brow","mouth"):ob[k].hide_render=True
render("head_hidden",1)
for o,h in flags.items():o.hide_render=h

