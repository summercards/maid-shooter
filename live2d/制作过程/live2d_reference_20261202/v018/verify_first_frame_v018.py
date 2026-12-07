from pathlib import Path
import hashlib
import json
import sys
import bpy

root=Path(__file__).resolve().parent
s=bpy.context.scene
s.frame_set(1)
targets=("skirt_front","skirt_back","skirt_lace","skirt_lace_back")
out={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH"}
def sha(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True).encode()).hexdigest()
def curves(action):
    return [(f.data_path,f.array_index,[(tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.interpolation)
             for p in f.keyframe_points]) for f in action.fcurves]
data={"non_skirt_meshes":{},"actions":{},"rigs":{}}
for ident,o in sorted(out.items()):
    if ident in targets:
        continue
    data["non_skirt_meshes"][ident]=sha([list(o.location),[tuple(v.co) for v in o.data.vertices],
        [tuple(p.vertices) for p in o.data.polygons],
        {layer.name:[tuple(item.uv) for item in layer.data] for layer in o.data.uv_layers}])
for action in bpy.data.actions:
    data["actions"][action.name]=sha(curves(action))
for o in s.objects:
    if o.type=="ARMATURE":
        data["rigs"][o.name]=sha([(b.name, [tuple(row) for row in b.matrix_local]) for b in o.data.bones])
if "--baseline" in sys.argv:
    (root/"first_frame_baseline_v018.json").write_text(json.dumps(data,ensure_ascii=False),encoding="utf8")
    raise SystemExit(0)
assert data==json.loads((root/"first_frame_baseline_v018.json").read_text("utf8"))
assert s.name.endswith("v018") and s["裙装定位帧"]==1 and s.frame_current==1
layout=json.loads((root/"live2d_reference_atlas_v018.json").read_text("utf8"))
def used_images(obj):
    return [n.image for m in obj.data.materials if m and m.node_tree
            for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image]
nodes=[i for o in out.values() for i in used_images(o)]
assert len(nodes)==32
only,=set(nodes)
assert tuple(only.size)==(1024,1024)
assert hashlib.sha256(bytes(only.packed_file.data)).hexdigest()==layout["atlas_sha256"]
for ident in targets:
    o=out[ident]
    assert o.modifiers[0].type=="ARMATURE"
    assert len(used_images(o))==1
    for v in o.data.vertices:
        assert abs(sum(g.weight for g in v.groups)-1)<2e-6
    mesh=o.data
    mesh.calc_loop_triangles()
    assert all(p.area>1e-8 and p.normal.z>.99 for p in mesh.polygons)
    a,b,c,d=layout["rectangles"][ident]["rect"]
    uv=mesh.uv_layers.active
    assert uv.name=="Atlas UV"
    assert all(a<=p.uv.x*1024<=c and b<=(1-p.uv.y)*1024<=d for p in uv.data)
assert [out[k].location.z for k in ("skirt_back","skirt_lace_back","leg_right","skirt_lace","skirt_front","skirt_edge")]==sorted(
    out[k].location.z for k in ("skirt_back","skirt_lace_back","leg_right","skirt_lace","skirt_front","skirt_edge"))
(root/"native_qa_v018.json").write_text(json.dumps({"verified_frame":1,"packed_atlas":True,
         "direct_panels":len(targets),"other_meshes_unchanged":len(data["non_skirt_meshes"]),
         "rig_objects_unchanged":len(data["rigs"]),"actions_unchanged":len(data["actions"]),
         "uv_in_direct_atlas_cells":True,"positive_surface_orientation":True,
         "normalized_weights":True}),encoding="utf8")

