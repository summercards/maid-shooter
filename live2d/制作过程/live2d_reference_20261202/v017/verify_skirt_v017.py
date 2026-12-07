from pathlib import Path
import hashlib
import json
import sys
import bpy

root=Path(__file__).resolve().parent
baseline="--baseline" in sys.argv
scene=bpy.context.scene
rig,=[o for o in scene.objects if o.type=="ARMATURE"]
parts={o.get("layer_id",o.name):o for o in scene.objects if o.type=="MESH"}
assert len(parts)==29 and len(rig.data.bones)==83
def digest(payload):
    return hashlib.sha256(json.dumps(payload,sort_keys=True).encode()).hexdigest()
def curves(action):
    return digest({c.data_path+"/"+str(c.array_index):[
        (tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),k.interpolation,k.easing)
        for k in c.keyframe_points] for c in action.fcurves})
active=rig.animation_data.action
actions=(active,scene["待机动作对象"],scene["高抬动作对象"])
record={"meshes":{},"bones":{},"actions":[curves(action) for action in actions],"poses":{}}
scene.frame_set(1)
for n,ob in parts.items():
    source=ob.data.uv_layers["Source pixels"]
    record["meshes"][n]=digest({
        "parent":ob.parent.name if ob.parent else None,"position":tuple(ob.location),
        "vertices":[tuple(v.co) for v in ob.data.vertices],
        "faces":[tuple(f.vertices) for f in ob.data.polygons],
        "weights":[tuple((ob.vertex_groups[g.group].name,g.weight) for g in v.groups) for v in ob.data.vertices],
        "uv":[tuple(item.uv) for item in source.data],
        "rig":[(m.type,m.name) for m in ob.modifiers]})
for b in rig.data.bones:
    record["bones"][b.name]=digest((b.parent.name if b.parent else None,[tuple(row) for row in b.matrix_local]))
for a,end,step in zip(actions,(13,97,49),(.25,.5,.5)):
    rig.animation_data.action=a
    samples=[]
    for k in range(round((end-1)/step)+1):
        f=1+k*step
        scene.frame_set(int(f),subframe=f-int(f))
        deps=bpy.context.evaluated_depsgraph_get()
        values=[]
        for n,ob in sorted(parts.items()):
            e=ob.evaluated_get(deps)
            values.append((n,[tuple(e.matrix_world@v.co) for v in e.data.vertices],
                           e.hide_render))
        samples.append(digest(values))
    record["poses"][a.name]=samples
rig.animation_data.action=active
scene.frame_set(1)
if baseline:
    (root/"pose_baseline.json").write_text(json.dumps(record,ensure_ascii=False),encoding="utf8")
else:
    assert record==json.loads((root/"pose_baseline.json").read_text("utf8"))
    layout=json.loads((root/"live2d_reference_atlas_v017.json").read_text("utf8"))
    atlas_sha=layout["atlas_sha256"]
    assert scene["主贴图 SHA256"]==atlas_sha
    uv_receipt=hashlib.sha256(json.dumps({ob.name:{m.name:[tuple(v.uv) for v in m.data] for m in ob.data.uv_layers} for ob in parts.values()},sort_keys=True).encode()).hexdigest()
    assert uv_receipt==scene["原图集 UV SHA256"]
    connected=set()
    sampler_count=0
    for name,obj in parts.items():
        assert obj.data.uv_layers.active.name=="Atlas UV",name
        assert obj.data.uv_layers.active.active_render
        for mat in obj.data.materials:
            for node in mat.node_tree.nodes:
                if node.type!="TEX_IMAGE":
                    continue
                connected.add(node.image)
                sampler_count+=1
                src,=node.inputs["Vector"].links
                assert src.from_node.type=="UVMAP"
                uv=obj.data.uv_layers[src.from_node.uv_map]
                part_key=src.from_node.name.split(" · ")[1]
                l,t,r,b=layout["rectangles"][part_key]["rect"]
                for entry in uv.data:
                    x,y=entry.uv.x*1024,(1-entry.uv.y)*1024
                    assert l+.49<=x<=r-.49 and t+.49<=y<=b-.49,part_key
    img,=connected
    assert tuple(img.size)==(1024,1024) and sampler_count==32
    assert hashlib.sha256(bytes(img.packed_file.data)).hexdigest()==atlas_sha
    (root/"native_qa_v017.json").write_text(json.dumps({"atlas_images":len(connected),"atlas_bound_samplers":sampler_count,
                    "mesh_objects":len(parts),"rig_bones":len(rig.data.bones),
                    "identical_motion_samples":sum(len(k) for k in record["poses"].values()),
                    "uvs_inside_their_rectangles":True}),encoding="utf8")
render_dir=root/("renders_original" if baseline else "renders_candidate")
render_dir.mkdir(exist_ok=True)
def render(stem,frame):
    scene.frame_set(frame)
    scene.render.filepath=str(render_dir/(stem+".png"))
    bpy.ops.render.render(write_still=True)
for f in range(1,14):
    render(f"frame_{f:02d}",f)
skirts=("skirt_front","skirt_back","skirt_lace","skirt_lace_back")
keys=(1,4,6,9)
for key in skirts+("skirt_edge","leg_right"):
    previous={o.name:o.hide_render for o in parts.values()}
    for o in parts.values():
        if o!=parts[key]:o.hide_render=True
    for f in keys:
        render(f"{key}_{f:02d}",f)
    for o in parts.values():
        o.hide_render=previous[o.name]
if not baseline:
    for key in skirts:
        part=parts[key]
        old=part.hide_render
        part.hide_render=True
        for f in keys:
            render(f"without_{key}_{f:02d}",f)
        part.hide_render=old
print("Blender skirt verification:",render_dir)
