import bpy,json,hashlib
from pathlib import Path
out=Path(__file__).resolve().parent
scene=bpy.context.scene
new=Path(bpy.data.filepath).stem.endswith("v035")
dig=lambda value:hashlib.sha256(repr(value).encode()).hexdigest()
rig=next(o for o in scene.objects if o.type=="ARMATURE")
aa=rig.animation_data
bag=aa.action.layers[0].strips[0].channelbag(aa.action_slot)
objs={o.name:o for o in scene.objects if o.type=="MESH"}
frames={}
for index in range(49):
    scene.frame_set(1+index//4,subframe=(index%4)/4)
    graph=bpy.context.evaluated_depsgraph_get()
    row=[]
    for o in objs.values():
        if o.hide_render:continue
        e=o.evaluated_get(graph)
        row.append([o.name,[[round(v,6) for v in e.matrix_world@p.co] for p in e.data.vertices]])
    frames[index]=dig(row)
shapes={name:dig((o.get("layer_id"),[(uv.name,[tuple(l.uv) for l in uv.data]) for uv in o.data.uv_layers],
                 [(m.type,m.name) for m in o.modifiers],o.hide_render)) for name,o in objs.items()}
curves=dig([(fc.data_path,fc.array_index,[(tuple(p.co),tuple(p.handle_left),tuple(p.handle_right),p.interpolation)
                                         for p in fc.keyframe_points]) for fc in bag.fcurves])
settings=[scene.frame_start,scene.frame_end,scene.render.fps,scene.render.fps_base]
(out/("verify_035.json" if new else "verify_live.json")).write_text(json.dumps([frames,shapes,curves,settings]),"utf-8")
if new:
    a=bpy.data.images["live2d_parts_atlas_v035.png"]
    assert a.packed_file.data==(out/a.name).read_bytes()
    scene.render.film_transparent=True
    scene.render.image_settings.file_format="PNG"
    for f in range(1,14):
        scene.frame_set(f)
        scene.render.filepath=str(out/f"new_{f:02d}.png")
        bpy.ops.render.render(write_still=True)
