import bpy,json,hashlib
from pathlib import Path
out=Path(__file__).resolve().parent
s=bpy.context.scene
rig=next(o for o in s.objects if o.type=="ARMATURE")
a=rig.animation_data
bag=a.action.layers[0].strips[0].channelbag(a.action_slot)
is_new=Path(bpy.data.filepath).stem.endswith("v034")
meshes={o.get("layer_id",o.name):o for o in s.objects if o.type=="MESH" and not o.hide_render}
changed=("arm_near","skirt_bow","gun")
save=lambda data:hashlib.sha256(data).hexdigest()
def hash_geos(objects,graph):
    result={}
    for k,o in objects.items():
        e=o.evaluated_get(graph)
        result[k]=save(repr([tuple(round(f,7) for f in e.matrix_world@v.co) for v in e.data.vertices]).encode())
    return result
metadata={"unchanged_uvs":{k:save(repr([(uv.name,[tuple(l.uv) for l in uv.data]) for uv in o.data.uv_layers]).encode())
                            for k,o in meshes.items() if k not in (*changed,"torso","hand_far")},
          "base_textures":{im.name:save(im.packed_file.data) for im in bpy.data.images
                           if im.name.startswith(("live2d_reference_atlas","live2d_head_atlas")) and im.packed_file},
          "curves":{f"{fc.data_path}@{fc.array_index}":[[tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.interpolation] for p in fc.keyframe_points]
                    for fc in bag.fcurves if '["waist_bow_' not in fc.data_path},
          "samples":[],"motion":{},"bones":len(rig.data.bones)}
arm=meshes["arm_near"]
gun=meshes["gun"]
bow=meshes["skirt_bow"]
if is_new:
    asset=bpy.data.images["live2d_parts_atlas_v034.png"]
    assert save(asset.packed_file.data)==save((out/asset.name).read_bytes())
    assert all(o.data.shape_keys is None and o.animation_data is None for o in (arm,gun,bow))
    assert set(g.name for g in gun.vertex_groups)=={"gun"}
    assert rig.data.bones["waist_bow_knot"].parent.name=="pelvis"
    for o in (gun,bow,arm):
        assert any(m.type=="ARMATURE" and m.object==rig for m in o.modifiers)
        assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in o.data.vertices)
        uv_layer=o.data.uv_layers.active
        assert all(0<=p.uv.x<=1 and 0<=p.uv.y<=1 for p in uv_layer.data)
        assert next(n for n in o.data.materials[0].node_tree.nodes if n.type=="UVMAP").uv_map==uv_layer.name

def area(vertices,tri):
    x,y,z=(vertices[i] for i in tri)
    a,b=y-x,z-x
    return a.x*b.y-a.y*b.x
bow.data.calc_loop_triangles()
tris=[tuple(t.vertices) for t in bow.data.loop_triangles]
rest=[area([v.co for v in bow.data.vertices],t) for t in tris]
min_area,max_area=1.0,1.0
poses={}
for snap in range(49):
    s.frame_set(1+snap//4,subframe=(snap%4)/4)
    deps=bpy.context.evaluated_depsgraph_get()
    metadata["samples"].append(hash_geos({k:o for k,o in meshes.items() if k not in ("gun","skirt_bow")},deps))
    if is_new:
        e=bow.evaluated_get(deps)
        vs=[e.matrix_world@v.co for v in e.data.vertices]
        relative=[area(vs,t)/ref for t,ref in zip(tris,rest)]
        min_area=min(min(relative),min_area)
        max_area=max(max(relative),max_area)
        pb=rig.pose.bones
        knot_motion=pb["waist_bow_knot"].matrix.inverted()
        poses[snap]={key:list(knot_motion@pb[key].tail) for key in
                ("waist_bow_left_tip","waist_bow_right","waist_bow_drop_tip")}
        assert min(relative)>0,(snap,min(relative))
        assert abs(e.matrix_world.translation.z-.228)<.0041
        # Grip and all original effects retain their common parent action and Z stack.
        assert max((gun.evaluated_get(deps).matrix_world@v.co).z for v in gun.data.vertices)<meshes["hand_near"].location.z
metadata["motion"]={"bow_faces":[min_area,max_area],"relative_bow_tips":poses}
(out/("qa_v034.json" if is_new else "qa_base.json")).write_text(json.dumps(metadata,ensure_ascii=False),"utf-8")
if is_new:
    destination=out/"验收实渲";destination.mkdir(exist_ok=True)
    s.render.image_settings.file_format="PNG"
    s.render.film_transparent=True
    def render(frame,role):
        s.frame_set(frame)
        s.render.filepath=str(destination/f"{role}_{frame:02d}.png")
        bpy.ops.render.render(write_still=True)
    for f in range(1,14):
        render(f,"whole")
    for role in changed:
        for k,o in meshes.items():
            o.hide_render=k!=role
        for f in (1,3,6,9,13):
            render(f,role)
