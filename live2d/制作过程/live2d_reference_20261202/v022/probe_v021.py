from pathlib import Path
import bpy,json,hashlib,sys
from bpy_extras.object_utils import world_to_camera_view
s=bpy.context.scene
r,=[o for o in s.objects if o.type=="ARMATURE"]
a=r.animation_data.action
frames=(1,2,3,4,5,6,7,8,9,10,11,12,13)
base={}
for f in frames:
    s.frame_set(f)
    base[f]={b.name:{"loc":list(b.location),"rot":list(b.rotation_euler),"quat":list(b.rotation_quaternion),
          "scale":list(b.scale),"mode":b.rotation_mode,"parent":b.parent.name if b.parent else None} for b in r.pose.bones}
s.frame_set(1)
g={}
for o in s.objects:
    if o.type!="MESH":continue
    name=o.get("layer_id",o.name)
    datum={"location":list(o.location),"world_scale":list(o.matrix_world.to_scale()),"vertices":len(o.data.vertices),
          "hide_render":o.hide_render,"is_hidden":o.hide_get(),
          "mesh_hash":hashlib.sha256(json.dumps([list(v.co) for v in o.data.vertices]).encode()).hexdigest()}
    if name.startswith("skirt"):
        collection=[]
        for v in o.data.vertices:
            w=world_to_camera_view(s,s.camera,o.matrix_world@v.co)
            collection.append({"idx":v.index,"xy":[round(w.x*s.render.resolution_x,5),round((1-w.y)*s.render.resolution_y,5)],
                     "weights":{o.vertex_groups[z.group].name:z.weight for z in v.groups}})
        datum["bindings"]=collection
    g[name]=datum
raw={"active":a.name,"scene":s.name,"bones":len(r.data.bones),"poses":base,"parts":g,
     "curve_keys":{f.data_path+"@"+str(f.array_index):[list(k.co) for k in f.keyframe_points] for f in a.fcurves}}
p=Path(__file__).resolve().parent/sys.argv[-1]
p.write_text(json.dumps(raw,ensure_ascii=False),"utf8")
print(p.name)

