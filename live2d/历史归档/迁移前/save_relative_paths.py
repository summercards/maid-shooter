import bpy, hashlib, json
from pathlib import Path
root=Path(r"I:/工作项目/女仆射击/live2d")
work=root/"制作过程/live2d_reference_20261202"
stage=root/"历史归档/迁移前"
master=root/"live2d_reference_puppet_v022.blend"
assert Path(bpy.data.filepath)==master and not bpy.data.is_dirty
assert not bpy.data.libraries
source=work/"standalone_working.blend"
assert source.is_file()
baseline=json.loads((stage/"relocated_readonly.json").read_text("utf8"))
assert bpy.context.scene.frame_current==baseline["frame"]==6
hash_data=lambda b: hashlib.sha256(b).hexdigest()
before_hash=hash_data(master.read_bytes())
atlas_destinations={
    "live2d_reference_atlas_v018.png": [root/"live2d_reference_atlas_v018.png"],
    "live2d_reference_atlas_v016.png": [
        work/"v016/live2d_reference_atlas_v016.png",
        root/"历史归档/2026-12-03_live2d_reference_v017/original_tree/art_source/characters/live2d_reference_study/live2d_reference_atlas_v016.png"
    ]
}
image_paths={}
for image in bpy.data.images:
    if image.source not in {"FILE","SEQUENCE","MOVIE"} or image.users==0:
        continue
    assert image.name in atlas_destinations and image.packed_file, image.name
    digest=hash_data(bytes(image.packed_file.data))
    matching=[candidate for candidate in atlas_destinations[image.name]
              if candidate.is_file() and hash_data(candidate.read_bytes())==digest]
    if not matching:
        # Preserve the exact embedded bytes if older work-in-progress copies differ.
        destination=work/"历史贴图"/image.name
        destination.parent.mkdir(exist_ok=True)
        assert not destination.exists() or hash_data(destination.read_bytes())==digest
        if not destination.exists():
            destination.write_bytes(bytes(image.packed_file.data))
        matching=[destination]
    image_paths[image.name]=(image,matching[0],digest)
weak_references=[]
for prop in bpy.data.bl_rna.properties:
    if prop.type=="COLLECTION":
        for item in getattr(bpy.data,prop.identifier):
            if isinstance(item,bpy.types.ID) and item.library_weak_reference:
                w=item.library_weak_reference
                assert Path(w.filepath).name==source.name and not w.is_property_readonly("filepath"),item.name
                weak_references.append(w)
assert len(weak_references)==65
def relative(value):
    return "//" + value.relative_to(root).as_posix()
new_render=root/"制作过程/渲染输出"
new_render.mkdir(exist_ok=True)
for image,destination,digest in image_paths.values():
    rel=relative(destination)
    image.filepath=rel
    image.packed_files[0].filepath=rel
    assert Path(bpy.path.abspath(image.filepath))==destination
for entry in weak_references:
    entry.filepath=relative(source)
s=bpy.context.scene
s.render.filepath=relative(new_render)+"/"
paths=list(bpy.utils.blend_paths(absolute=True,packed=True))
assert all(Path(v).is_relative_to(root) and Path(v).exists() for v in paths),sorted(set(paths))
prefs=bpy.context.preferences.filepaths
preference=prefs.save_version
try:
    prefs.save_version=0
    assert 'FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(master),compress=True,relative_remap=False)
finally:
    prefs.save_version=preference
rig=next(obj for obj in s.objects if obj.type=="ARMATURE")
report={"master":str(master),"frame":s.frame_current,"frame_range":[s.frame_start,s.frame_end],"mode":bpy.context.mode,
        "bones":len(rig.data.bones),"action":rig.animation_data.action.name,
        "images":{name:{"path":relative(path),"sha256":digest} for name,(_,path,digest) in image_paths.items()},
        "weak_metadata_paths_relocated":len(weak_references),"render_output":s.render.filepath,
        "path_targets":sorted(set(paths)),"before_sha256":before_hash,"after_sha256":hash_data(master.read_bytes())}
(stage/"blender_migration_verified.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8")
print(json.dumps(report,ensure_ascii=True))

