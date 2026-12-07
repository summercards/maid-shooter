import bpy,json,hashlib
import numpy as np
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
root=out.parents[2]
base=root/"live2d_reference_puppet_v026.blend"
live=out/"v026_调整前现场.blend"
keep=("skirt_back","skirt_lace_back","pelvis","leg_left","leg_right","skirt_lace","skirt_front","skirt_edge")
def read(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    s=bpy.context.scene
    w,h=s.render.resolution_x,s.render.resolution_y
    parts={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
    rig=next(o for o in s.objects if o.type=="ARMATURE")
    frames=np.linspace(1,13,49)
    def pix(o,v):
        p=world_to_camera_view(s,s.camera,o.matrix_world@v.co)
        return [p.x*w,(1-p.y)*h]
    def info(o):
        m=o.data
        m.calc_loop_triangles()
        uv=m.uv_layers.active.data
        st={vt:[uv[l].uv[0]*1024,(1-uv[l].uv[1])*1024] for t in m.loop_triangles for vt,l in zip(t.vertices,t.loops)}
        return {"xy":[pix(o,v) for v in m.vertices],"uv":[st[i] for i in range(len(m.vertices))],"triangles":[list(t.vertices) for t in m.loop_triangles],
                "weights":[{o.vertex_groups[g.group].name:g.weight for g in v.groups} for v in m.vertices],"modifier_dq":o.modifiers[0].use_deform_preserve_volume}
    raw={"parts":{k:info(parts[k]) for k in keep},"motion":{},"bones":{},"all_pose":{}}
    for f in frames:
        s.frame_set(int(f),subframe=float(f%1))
        dg=bpy.context.evaluated_depsgraph_get()
        t={}
        for k,o in parts.items():
            e=o.evaluated_get(dg)
            t[k]=[pix(e,v) for v in e.data.vertices]
        raw["motion"][f"{f:.2f}"]={k:t[k] for k in keep}
        raw["all_pose"][f"{f:.2f}"]=hashlib.sha256(json.dumps(t,sort_keys=True).encode()).hexdigest()
    a=rig.animation_data.action
    raw["actions"]={a.name:hashlib.sha256(json.dumps([[(c.data_path,c.array_index),[(list(p.co),list(p.handle_left),list(p.handle_right),p.interpolation) for p in c.keyframe_points]] for c in a.fcurves]).encode()).hexdigest()
                    for a in bpy.data.actions}
    for b in rig.pose.bones:
        if b.name.startswith(("cloth_lace_far_01","cloth_lace_far_02","crest_lace_far","skirt_lift_inner")):
            bone_name=b.name
            raw["bones"][bone_name]={"parent":b.parent.name if b.parent else None,
               "deform":b.bone.use_deform,"use":[k for k,o in parts.items() if b.name in o.vertex_groups and any(g.group==o.vertex_groups[b.name].index and g.weight>0 for v in o.data.vertices for g in v.groups)],
               "children":[z.name for z in b.children],
               "paths":{f"{c.data_path}#{c.array_index}":[list(p.co) for p in c.keyframe_points] for c in a.fcurves if b.path_from_id() in c.data_path}}
    return raw
a=read(base)
b=read(live)
print({k:a[k]==b[k] for k in a},flush=True)
assert a==b,"live baseline contains edits beyond frame/view"
(out/"projected_v026_checked.json").write_text(json.dumps(a,ensure_ascii=True),"utf8")
print({k:[v["parent"],v["use"],v["children"],list(v["paths"])] for k,v in a["bones"].items()})


