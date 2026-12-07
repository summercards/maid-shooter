import bpy,json,hashlib
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
root=out.parents[2]
def state(file):
    bpy.ops.wm.open_mainfile(filepath=str(file))
    sc=bpy.context.scene
    stamp={}
    for obj in sc.objects:
        if obj.type=="MESH":
            m=obj.data
            stamp[obj.name]=[[list(v.co) for v in m.vertices],[list(p.vertices) for p in m.polygons],[[list(l.uv) for l in u.data] for u in m.uv_layers],
                [[(obj.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in m.vertices],list(obj.location),obj.hide_render]
        elif obj.type=="ARMATURE":
            stamp[obj.name]=[[(b.name,[list(r) for r in b.matrix_local],b.parent.name if b.parent else None) for b in obj.data.bones],
                [(a.name,[(f.data_path,f.array_index,[(list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation) for k in f.keyframe_points]) for f in a.fcurves]) for a in bpy.data.actions]]
    pose=[]
    rig=next(o for o in sc.objects if o.type=="ARMATURE")
    scr=[obj for obj in sc.objects if obj.type=="MESH" and obj.get("layer_id") in ("skirt_lace_back_join","skirt_lace","leg_left","skirt_lace_back")]
    for i in range(4,53):
        sc.frame_set(i//4,subframe=i%4/4)
        dg=bpy.context.evaluated_depsgraph_get()
        pose.append([[[tuple(v.co) for v in z.data.vertices] for z in (o.evaluated_get(dg),)] for o in scr])
    return stamp,pose
source=root/"live2d_reference_puppet_v027.blend"
a=state(source)
b=state(out/"v027_调整前现场.blend")
same={"source_geometry_uv_and_actions":a[0]==b[0],"sampled_pose":a[1]==b[1]}
assert all(same.values()),same
(out/"capture_compatible.json").write_text(json.dumps(same),"utf8")
print(json.dumps(same))

