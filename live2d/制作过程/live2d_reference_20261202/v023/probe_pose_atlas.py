import sys, bpy, json, hashlib
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
base=out.parents[2]/"live2d_reference_puppet_v022.blend"
keys=("skirt_back","skirt_lace_back","pelvis","leg_left","leg_right","skirt_lace","skirt_front","skirt_edge")
frames=range(1,14)
def snap(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    sc=bpy.context.scene
    w,h=sc.render.resolution_x,sc.render.resolution_y
    parts={o.get("layer_id",o.name):o for o in sc.objects if o.type=="MESH"}
    rig=next(o for o in sc.objects if o.type=="ARMATURE")
    active_slot=rig.animation_data.action_slot
    def mat(m):
        tree=m.node_tree
        return {"method":m.surface_render_method,"nodes":{n.name:[n.type,{s.name:list(s.default_value) if hasattr(s.default_value,"__len__") and not isinstance(s.default_value,str) else s.default_value for s in n.inputs if hasattr(s,"default_value") and not s.is_linked}] for n in tree.nodes},"links":[[l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name] for l in tree.links]}
    def project(o,v):
        q=world_to_camera_view(sc,sc.camera,o.matrix_world@v.co)
        return [q.x*w,(1-q.y)*h,q.z]
    mesh_meta={}
    for k in keys:
        ob=parts[k]
        mesh=ob.data
        mesh.calc_loop_triangles()
        uv=mesh.uv_layers.active.data
        verts=[project(ob,v) for v in mesh.vertices]
        st={}
        for tri in mesh.loop_triangles:
            for index,lp in zip(tri.vertices,tri.loops):
                st[index]=[uv[lp].uv[0]*1024,(1-uv[lp].uv[1])*1024]
        mesh_meta[k]={"triangles":[list(t.vertices) for t in mesh.loop_triangles],"xy":verts,
          "uv":[st[i] for i in range(len(verts))],"mat":[mat(m) for m in mesh.materials],"depth":float(ob.location.z),
          "weights":[{ob.vertex_groups[g.group].name:g.weight for g in v.groups} for v in mesh.vertices],
          "hidden":[ob.hide_render,ob.hide_get(),ob.hide_viewport]}
    def digest(d):
        return hashlib.sha256(json.dumps(d,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    doc={"dimensions":[w,h],"meshes":mesh_meta,"motion":{},"digest":{}}
    all_keys={o.get("layer_id",o.name):o for o in sc.objects if o.type=="MESH"}
    for frame in frames:
        sc.frame_set(frame)
        dg=bpy.context.evaluated_depsgraph_get()
        ors={k:ob.evaluated_get(dg) for k,ob in all_keys.items()}
        traj={k:[project(o,v) for v in o.data.vertices] for k,o in ors.items()}
        doc["motion"][str(frame)]={k:traj[k] for k in keys}
        doc["digest"][str(frame)]=digest(traj)
    doc["actions"]={a.name:digest([(f.data_path,f.array_index,
       [[list(k.co),list(k.handle_left),list(k.handle_right),k.interpolation] for k in f.keyframe_points]) for f in a.fcurves]) for a in bpy.data.actions}
    return doc
a=snap(base)
b=snap(out/"v022_before_lining_changes.blend")
report={k:a[k]==b[k] for k in a}
(out/"base_projection.json").write_text(json.dumps(b,ensure_ascii=True),"utf8")
(out/"base_disk_live_comparison.json").write_text(json.dumps(report),"utf8")
print(report)

