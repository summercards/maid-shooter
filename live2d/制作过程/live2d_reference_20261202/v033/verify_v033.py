import bpy,json,hashlib,math
from pathlib import Path
from bpy_extras.object_utils import world_to_camera_view
out=Path(__file__).resolve().parent
tag=Path(bpy.data.filepath).stem[-4:]
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=="ARMATURE")
parts={o.get("layer_id",o.name):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
animated={n:f"head_v032_{n}" for n in ("fringe","side","bow")}
other={k:o for k,o in parts.items() if k not in animated.values()}
hashbytes=lambda b:hashlib.sha256(b).hexdigest()
def digest(v):
    return hashbytes(repr(v).encode())
size=(scene.render.resolution_x,scene.render.resolution_y)
def world_screen(world):
    p=world_to_camera_view(scene,scene.camera,world)
    return [p.x*size[0],(1-p.y)*size[1],world.z]

def matrices(a):
    return [tuple(r) for r in a]
baseline_bones={}
for b in rig.data.bones:
    baseline_bones[b.name]=[
        b.parent.name if b.parent else None,
        matrices(b.matrix_local),
        b.use_deform,
    ]
action=rig.animation_data.action
def curve_summary(action,slot):
    bag=action.layers[0].strips[0].channelbag(slot)
    return {f"{f.data_path}@{f.array_index}":{
            "keys":[[tuple(k.co),tuple(k.handle_left),tuple(k.handle_right),
                     k.interpolation,k.handle_left_type,k.handle_right_type] for k in f.keyframe_points],
            "modifier_types":[m.type for m in f.modifiers],
            "extrapolate":f.extrapolation,
        } for f in bag.fcurves}
all_curves=curve_summary(action,rig.animation_data.action_slot)
atlases={img.name:hashbytes(img.packed_file.data) for img in bpy.data.images
         if img.name in ("live2d_reference_atlas_v023.png","live2d_head_atlas_v032.png")}
raw_geometry={k:digest(([tuple(v.co) for v in o.data.vertices],matrices(o.matrix_world),
                        [list(p.vertices) for p in o.data.polygons],
                        [(uv.name,[tuple(l.uv) for l in uv.data]) for uv in o.data.uv_layers],
                        [slot.material.name for slot in o.material_slots]))
              for k,o in parts.items()}
def area(points,vertices):
    a,b,c=(points[i] for i in vertices)
    return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def epoints(o,d):
    ev=o.evaluated_get(d)
    return [world_screen(ev.matrix_world@v.co) for v in ev.data.vertices]
triangles={}
rest_areas={}
for role,k in animated.items():
    obj=parts[k]
    assert len(obj.modifiers)==1 and obj.modifiers[0].type=="ARMATURE" and obj.modifiers[0].object==rig
    assert obj.data.shape_keys is None and obj.animation_data is None
    assert all(abs(sum(g.weight for g in v.groups)-1)<1e-5 for v in obj.data.vertices)
    obj.data.calc_loop_triangles()
    tri=[tuple(p.vertices) for p in obj.data.loop_triangles]
    triangles[role]=tri
    p=[world_screen(obj.matrix_world@v.co) for v in obj.data.vertices]
    rest_areas[role]=[area(p,t) for t in tri]
region_data={}
for idx in range(49):
    frame=1+idx//4
    scene.frame_set(frame,subframe=(idx%4)/4)
    deps=bpy.context.evaluated_depsgraph_get()
    other_evaluations={k:epoints(o,deps) for k,o in other.items()}
    occ=min(v[2] for k in ("head_occlusion_collar","arm_near") for v in other_evaluations[k])
    current={n:epoints(parts[k],deps) for n,k in animated.items()}
    ranges={n:[area(vertices,t)/rest_areas[n][i] for i,t in enumerate(triangles[n])]
            for n,vertices in current.items()}
    region_data[idx]={"other":{k:digest([tuple(round(f,6) for f in p) for p in pts])
                               for k,pts in other_evaluations.items()},
                      "roles":current,"area":{n:[min(vals),max(vals)] for n,vals in ranges.items()},
                      "occlusion":occ-max(p[2] for pts in current.values() for p in pts)}
flash={}
for key in ("flash_impact","flash_bloom"):
    nt=parts[key].active_material.node_tree
    strength=nt.nodes.get("闪光强度")
    print(key,[(x.name,x.type) for x in nt.nodes], bool(nt.animation_data),bool(parts[key].animation_data))
    by_frame=[]
    for frame in range(1,14):
        scene.frame_set(frame)
        by_frame.append([frame, list(parts[key].scale), strength.outputs[0].default_value])
    flash[key]=by_frame
data={"scene_range":[scene.frame_start,scene.frame_end],"fps":scene.render.fps/scene.render.fps_base,
      "atlases":atlases,"bones":baseline_bones,"curves":all_curves,"mesh_identity":raw_geometry,
      "samples":region_data,"muzzle_fx":flash}
(out/f"probe_{tag}.json").write_text(json.dumps(data,ensure_ascii=False),"utf-8")
if tag=="v033":
    assert min(r["occlusion"] for r in region_data.values())>0
    assert min(min(pair) for r in region_data.values() for pair in r["area"].values())>0
    outdir=out/"renders"
    outdir.mkdir(exist_ok=True)
    for f in range(1,14):
        scene.frame_set(f)
        scene.render.filepath=str(outdir/f"frame_{f:02d}.png")
        bpy.ops.render.render(write_still=True)
    old_vis={obj:obj.hide_render for obj in scene.objects if obj.type=="MESH"}
    for n,k in animated.items():
        for obj in old_vis:
            obj.hide_render=obj!=parts[k]
        for f in (1,4,5,6,9,13):
            scene.frame_set(f)
            scene.render.filepath=str(outdir/f"{n}_{f:02d}.png")
            bpy.ops.render.render(write_still=True)
    for obj,flag in old_vis.items():
        obj.hide_render=flag
