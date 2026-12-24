"""Blender -b --factory-startup --python-exit-code 1 -P tools/riders/rig.py
Package unmodified GLB + FBX files and the original material and shape drivers.
No animation resampling or rendering is performed.
"""
import bpy, json, gzip, re, shutil
from pathlib import Path

root = Path(__file__).resolve().parents[2]
out = root/'public/riders'
for hero, directory in [('rose','V091_Blender'), ('amber','Characters/Amber/Stage03'), ('rosalia','Characters/Rosalia/Stage03')]:
    src = root/'live2d'/directory
    export = src/'Export'
    def pack(path, name):
        (out/f'{hero}-{name}.gz').write_bytes(gzip.compress(path.read_bytes(), compresslevel=5, mtime=0))
    # Amber NB3 keeps Stage03's rig and replaces only its colour pages.
    # Rebuild Rev04 with tools/riders/amber_nb3.py after source changes.
    model = root/'live2d/Characters/Amber/Rev04_NB3/Export/Amber_Base.glb' if hero=='amber' else next(export.glob('*.glb'))
    pack(model,'model.glb')
    for f in export.glob('*.fbx'):
        pack(f,f.name)
    shutil.copyfile(next((src/'Textures').glob('*Coverage.png')), out/f'{hero}-coverage.png')
    data = dict(parts=[], drivers={})
    if hero=='rose':
        bpy.ops.wm.open_mainfile(filepath=str(src/'Maid_Base.blend'))
        for ob in bpy.context.scene.objects:
            if ob.type!='MESH' or not ob.data.shape_keys: continue
            entries={}
            for d in ob.data.shape_keys.animation_data.drivers:
                var=d.driver.variables[0].targets[0].data_path
                bone,axis=re.search(r'bones\["(.*?)"\].location\[(\d)\]',var).groups()
                assert d.driver.expression=='v*100'
                entries[d.data_path.split('"')[1]]=[bone,int(axis),100,-1]
            data['drivers'][ob.name]=entries
    elif hero=='amber':
        data['parts']=['AM_'+p for p in json.loads((src/'Source/Timeline.json').read_text())['parts']]
        for obj,shapes in json.loads((src/'Source/ShapeDrivers.json').read_text()).items():
            entries={}
            for shape,drv in shapes.items():
                var=drv['variables'].get('t',drv['variables'].get('w'))
                bone,axis=re.search(r'bones\["(.*?)"\].location\[(\d)\]',var).groups()
                view=re.search('v==(\\d)',drv['expression'])
                entries[shape]=[bone,int(axis),1,int(view[1]) if view else -1]
            data['drivers'][obj]=entries
    else:
        data['parts']=json.loads((src/'Textures/Rosalia_Coverage.json').read_text())['column_objects']
    (out/f'{hero}-rig.json').write_text(json.dumps(data,separators=(',',':')))
