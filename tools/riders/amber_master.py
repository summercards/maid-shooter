"""Run Blender -b --factory-startup --python-exit-code 1 -P tools/riders/amber_master.py after amber_nb3.py."""
import bpy, json, shutil
from pathlib import Path

A=Path(__file__).resolve().parents[2]/'live2d/Characters/Amber'
src=A/'Stage03'
dst=A/'Rev04_NB3'
for folder in ['Source','Animations','Export','Review','Tools']:
    (dst/folder).mkdir(parents=True,exist_ok=True)
for folder,pattern in [('Animations','*.blend'),('Export','*.fbx'),('Tools','attach_action.py'),
                       ('Source','*.json'),('Textures','*.png')]:
    for path in (src/folder).glob(pattern):
        if not path.name.endswith('_Color.png'):
            shutil.copyfile(path,dst/folder/path.name)
for v in 'LBR':
    shutil.copyfile(dst/f'Art/{v}.png',dst/f'Source/{v}.png')

base=dst/'Amber_Base.blend'
bpy.ops.wm.open_mainfile(filepath=str(src/base.name),load_ui=False,use_scripts=False)
bpy.context.preferences.filepaths.save_version=0
for im in bpy.data.images:
    path=dst/im.filepath[2:]
    assert path.is_file()
    if path.name.endswith('_Color.png') or path.parent.name=='Source':
        if im.packed_file: im.unpack(method='REMOVE')
        relative=im.filepath
        im.filepath=str(path)
        im.reload()
        im.filepath=relative
        blob=path.read_bytes()
        im.pack(data=blob,data_len=len(blob))
        assert bytes(im.packed_file.data)==blob,im.name
bpy.ops.wm.save_as_mainfile(filepath=str(base),relative_remap=False,compress=True)
bpy.ops.wm.open_mainfile(filepath=str(base),load_ui=False,use_scripts=False)
assert not bpy.data.actions and not bpy.data.libraries
assert len(bpy.context.scene['CharacterRig'].data.bones)==99
for im in bpy.data.images:
    assert im.packed_file and bytes(im.packed_file.data)==(dst/im.filepath[2:]).read_bytes(),im.name
report={}
for path in sorted((dst/'Animations').glob('*.blend')):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    assert {Path(bpy.path.abspath(lib.filepath)).resolve() for lib in bpy.data.libraries}=={base}
    assert scene['CharacterRig'].animation_data.action.name==path.stem
    assert scene.render.fps==24 and scene.frame_start==1
    for name in ['Amber_1_Color.png','Amber_2_Color.png']:
        assert bytes(bpy.data.images[name].packed_file.data)==(dst/'Textures'/name).read_bytes()
    report[path.stem]=scene.frame_end
assert sum(report.values())==327 and len(report)==10
(dst/'Review/blender.json').write_text(json.dumps(report,indent=2))
print('PASS',report)
