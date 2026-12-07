import bpy
import hashlib
import json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
stage=root / "历史归档/迁移前"
before=stage / "v022_迁移前现场.blend"
after=root / "live2d_reference_puppet_v022.blend"

def sample(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    s=bpy.context.scene
    initial=s.frame_current
    meshes=sorted((obj for obj in s.objects if obj.type=="MESH"),key=lambda obj:obj.name)
    armatures=sorted((obj for obj in s.objects if obj.type=="ARMATURE"),key=lambda obj:obj.name)
    rig_data=tuple((rig.name,rig.animation_data.action.name,tuple(b.name for b in rig.pose.bones)) for rig in armatures)
    uv_data=[(obj.name,[(layer.name,[tuple(uv.vector) for uv in layer.uv]) for layer in obj.data.uv_layers])
             for obj in meshes]
    materials=[(obj.name,[slot.material.name if slot.material else None for slot in obj.material_slots]) for obj in meshes]
    sig=hashlib.sha256()
    sample_frames=[(frame,0.0) for frame in range(s.frame_start,s.frame_end+1)]
    sample_frames += [(frame,0.5) for frame in range(s.frame_start,s.frame_end)]
    for frame,subframe in sample_frames:
        s.frame_set(frame,subframe=subframe)
        deps=bpy.context.evaluated_depsgraph_get()
        for rig in armatures:
            live=rig.evaluated_get(deps)
            for bone in live.pose.bones:
                sig.update(repr(tuple(tuple(float(v) for v in row) for row in bone.matrix)).encode())
        for obj in meshes:
            live=obj.evaluated_get(deps)
            sig.update(repr((live.hide_render,tuple(tuple(r) for r in live.matrix_world),
                             tuple(tuple(v.co) for v in live.data.vertices))).encode())
    packed={img.name:hashlib.sha256(bytes(img.packed_file.data)).hexdigest()
            for img in bpy.data.images if img.packed_file and img.users}
    return {"frames":len(sample_frames),"meshes":len(meshes),"frame":initial,"pose_mesh_sha":sig.hexdigest(),
            "uv_sha":hashlib.sha256(repr(uv_data).encode()).hexdigest(),"rig":rig_data,"materials":materials,"packed":packed}

old=sample(before)
new=sample(after)
for field in old:
    assert new[field]==old[field],field
assert len(new["rig"])==1 and len(new["rig"][0][2])==86
assert all(Path(path).is_relative_to(root) and Path(path).exists()
           for path in bpy.utils.blend_paths(absolute=True,packed=True))
assert Path(bpy.path.abspath(bpy.context.scene.render.filepath)).is_dir()
master_result={key:new[key] for key in ("frames","meshes","frame","pose_mesh_sha","uv_sha","packed")}
bpy.ops.wm.open_mainfile(filepath=str(root/"live2d_reference_puppet_v003.blend"))
assert bpy.context.scene.camera
legacy={"file":"live2d_reference_puppet_v003.blend","objects":len(bpy.context.scene.objects),
        "external_unpacked_images":[i.name for i in bpy.data.images 
                                   if i.users and i.source=="FILE" and not i.packed_file and not Path(bpy.path.abspath(i.filepath)).is_file()]}
assert not legacy["external_unpacked_images"],legacy
master_result["legacy"]=legacy
(stage/"migration_regression.json").write_text(json.dumps(master_result,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps(master_result,ensure_ascii=True))

