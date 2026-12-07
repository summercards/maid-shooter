from pathlib import Path
import bpy,hashlib,json
p=Path(bpy.data.filepath)
s=bpy.context.scene
assert p.name=="live2d_reference_puppet_v020.blend" and s.frame_current==6
r,=[o for o in s.objects if o.type=="ARMATURE"]
assert r.show_in_front and r.data.collections["布料｜峰值微调"].is_visible
keys=["crest_red_near","crest_lace_near","crest_red_far"]
assert bpy.context.mode=="POSE" and r==bpy.context.view_layer.objects.active
assert all(r.data.bones[k].select and not r.data.bones[k].hide for k in keys)
o=next(o for o in s.objects if o.get("layer_id")=="skirt_front")
assert abs(o.location.z-.204)<1e-6
assert len(r.data.bones)==86
areas=[(w,a) for w in bpy.context.window_manager.windows for a in w.screen.areas if a.type=="VIEW_3D"]
assert areas
for w,a in areas:
    settings=a.spaces.active
    settings.overlay.show_overlays=True
    settings.overlay.show_bones=True
    if hasattr(settings,"show_object_viewport_armature"):
        settings.show_object_viewport_armature=True
tex,=set(n.image for m in o.data.materials for n in m.node_tree.nodes if n.type=="TEX_IMAGE")
outside=Path(bpy.path.abspath(tex.filepath))
assert hashlib.sha256(bytes(tex.packed_file.data)).digest()==hashlib.sha256(outside.read_bytes()).digest()
w,a=max(areas,key=lambda it:it[1].width*it[1].height)
with bpy.context.temp_override(window=w,area=a):
    bpy.ops.screen.screenshot(filepath=r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v020/blender_bones_v020.png")
print(json.dumps({"file":p.name,"frame":s.frame_current,"mode":bpy.context.mode,"bones_in_front":r.show_in_front,
                  "visible_garment_collections":sum(c.is_visible for c in r.data.collections),"front_z":float(o.location.z)}))

