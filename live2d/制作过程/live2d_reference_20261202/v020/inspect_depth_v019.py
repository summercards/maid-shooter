from pathlib import Path
import bpy,json,hashlib,sys
from bpy_extras.object_utils import world_to_camera_view
p=Path(__file__).resolve().parent
s=bpy.context.scene
s.frame_set(1)
rig,=[o for o in s.objects if o.type=="ARMATURE"]
arc=lambda a:hashlib.sha256(json.dumps(a,sort_keys=True).encode()).hexdigest()
rows={}
for o in s.objects:
    r={"name":o.name,"kind":o.type,"loc":list(o.location),"dloc":list(o.delta_location),"scale":list(o.scale),
       "parent":o.parent.name if o.parent else None,"world_pos":list(o.matrix_world.translation),
       "rot":list(o.rotation_euler),"xys_hash":None,"zs_hash":None,"n":0}
    if o.type=="MESH":
        r["xys_hash"]=arc([[v.co.x,v.co.y] for v in o.data.vertices])
        r["zs_hash"]=arc([float(v.co.z) for v in o.data.vertices])
        r["n"]=len(o.data.vertices)
    rows[o.get("layer_id",o.name)]=r
bcol={c.name:{"visible":c.is_visible,"bones":[b.name for b in c.bones]} for c in rig.data.collections}
groups={}
for o in s.objects:
    ident=o.get("layer_id","")
    if not ident.startswith("skirt"):continue
    agg={}
    for vertex in o.data.vertices:
        for g in vertex.groups:
            name=o.vertex_groups[g.group].name
            agg[name]=agg.get(name,0)+g.weight
    groups[ident]=dict(sorted(agg.items(),key=lambda a:-a[1]))
action=rig.animation_data.action
fc={}
for f in action.fcurves:
    if any(name in f.data_path for name in ("cloth_","skirt","petticoat")):
        fc[f.data_path+":"+str(f.array_index)]=[f.evaluate(i) for i in range(1,14)]
info={"scene":s.name,"camera":s.camera.name,"frame":s.frame_current,"objects":rows,
      "rig":rig.name,"collections":bcol,"show_in_front":rig.show_in_front,"show_bone_flags":rig.data.display_type,
      "overlays": [(a.spaces.active.overlay.show_overlays,a.spaces.active.overlay.show_bones) for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type=="VIEW_3D"],
      "groups":groups,"action":action.name,"fc":fc}
file=(p/"base_v019_state.json") if "--baseline" in sys.argv else (p/"live_v019_state.json")
file.write_text(json.dumps(info,ensure_ascii=False,indent=2),"utf8")
print(file)

