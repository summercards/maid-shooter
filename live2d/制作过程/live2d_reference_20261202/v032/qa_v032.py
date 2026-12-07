import bpy, hashlib, json, os
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view

out=Path(__file__).resolve().parent
scene=bpy.context.scene
version=Path(bpy.data.filepath).stem[-4:]
meshes={o.get("layer_id",o.name):o for o in scene.objects if o.type=="MESH"}
old_keys={"hair_back","hair_front","hair_bow","face","eye","brow","mouth"}
body={k:o for k,o in meshes.items() if k not in old_keys and not k.startswith(("head_v032_","v029_","head_occlusion_"))}
head={k:o for k,o in meshes.items() if k.startswith("head_v032_")}
rig=next(o for o in scene.objects if o.type=="ARMATURE")
expected=json.loads((out/"head_atlas_v032_layout.json").read_text("utf-8"))
h=lambda data:hashlib.sha256(data).hexdigest()
body_atlas=bpy.data.images["live2d_reference_atlas_v023.png"]
assert h(body_atlas.packed_file.data)==expected["body_atlas_sha256"]
identity={}
for key,obj in body.items():
    identity[key]={"transform":[list(row) for row in obj.matrix_world],
                   "slots":[m.name for m in obj.data.materials],
                   "uvs":h(str([tuple(l.uv) for uv in obj.data.uv_layers for l in uv.data]).encode()),
                   "materials":[(node.image.name,node.image.filepath) for m in obj.data.materials if m.use_nodes
                                for node in m.node_tree.nodes if node.type=="TEX_IMAGE" and node.image]}
if head:
    assert len(head)==5
    inactive={key for key,obj in meshes.items() if key.startswith("v029_") and obj.hide_render
              and all(c.hide_render and c.hide_viewport for c in obj.users_collection)}
    assert {k.removeprefix("v029_") for k in inactive}==old_keys
    assert not any(k in meshes for k in old_keys)
    new_atlas=bpy.data.images[expected["image"]]
    assert h(new_atlas.packed_file.data)==h((out.parents[2]/expected["image"]).read_bytes())
    for obj in head.values():
        assert obj.data.shape_keys is None and obj.animation_data is None
        assert obj.modifiers[0].type=="ARMATURE" and obj.modifiers[0].object==rig
        assert all(not v.groups or abs(sum(g.weight for g in v.groups)-1)<1e-6 for v in obj.data.vertices)
        assert all(v.groups for v in obj.data.vertices)
        assert all(n.uv_map in obj.data.uv_layers for n in obj.data.materials[0].node_tree.nodes if n.type=="UVMAP")
        assert [n.image for n in obj.data.materials[0].node_tree.nodes if n.type=="TEX_IMAGE"]==[new_atlas]

def evaluated(obj,graph):
    ev=obj.evaluated_get(graph)
    return [ev.matrix_world@v.co for v in ev.data.vertices]

def vertex_digest(coords):
    return h(str([[round(v,7) for v in c] for c in coords]).encode())

def signed_area(vs,ids):
    a,b,c=(vs[i] for i in ids)
    return (b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x)

tri={}
for k,o in head.items():
    o.data.calc_loop_triangles()
    tri[k]=[tuple(t.vertices) for t in o.data.loop_triangles]
rest={k:[signed_area([v.co for v in o.data.vertices],t) for t in tri[k]] for k,o in head.items()}
ratios={k:[] for k in head}
spans={k:0 for k in head}
head_at_start={}
body_poses={}
margin=1.0
for idx in range(49):
    frame=1+idx//4
    scene.frame_set(frame,subframe=(idx%4)/4)
    deps=bpy.context.evaluated_depsgraph_get()
    all_body={k:evaluated(o,deps) for k,o in body.items()}
    body_poses[idx]={k:vertex_digest(c) for k,c in all_body.items()}
    if head:
        collar=evaluated(meshes["head_occlusion_collar"],deps)
        body_min=min(v.z for v in (collar+all_body["arm_near"]))
        for k,obj in head.items():
            verts=evaluated(obj,deps)
            margin=min(margin,body_min-max(v.z for v in verts))
            ratios[k].extend(signed_area(verts,t)/a for t,a in zip(tri[k],rest[k]))
            if idx==0:
                head_at_start[k]=verts
            offsets=[(a-b).length for a,b in zip(head_at_start[k],verts)]
            spans[k]=max(spans[k],max(offsets))
            if idx==48:
                assert max(offsets)<.0001,(k,max(offsets))
result={"body_static":identity,"body_pose_hashes":body_poses,"atlas_sha256":h(body_atlas.packed_file.data),
        "sampled_poses":49,"depth_margin":margin if head else None,
        "area_ranges":{k:[min(r),max(r)] for k,r in ratios.items()},
        "max_motion":spans,"head_part_count":len(head)}
if head:
    assert margin>0,margin
    assert all(min(row)>0 for row in ratios.values())
    for name,span in spans.items():
        assert span>.0001,(name,span)
(out/f"qa_{version}.json").write_text(json.dumps(result,ensure_ascii=False,indent=2),"utf-8")

if head:
    folder=out/"renders"
    folder.mkdir(exist_ok=True)
    def render(f,name="frame"):
        scene.frame_set(f)
        scene.render.filepath=str(folder/f"{name}_{f:02d}.png")
        bpy.ops.render.render(write_still=True)
    for i in range(1,14):
        render(i)
    visibility={ob:ob.hide_render for ob in meshes.values()}
    for ob in head.values():
        ob.hide_render=True
    for f in (1,6,9,13):
        render(f,"head_hidden")
    for ob,flag in visibility.items():
        ob.hide_render=(ob not in head.values())
    for f in (1,6,9,13):
        render(f,"head_only")
