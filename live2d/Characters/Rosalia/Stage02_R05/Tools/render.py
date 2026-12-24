"""EEVEE renders from cold-opened linked sources, including individual lock passes."""
from pathlib import Path
import sys
import bpy

sys.path.insert(0,str(Path(__file__).resolve().parent))
from locks import ROOT,OLD,NAMES
from motion import clips
args=sys.argv[sys.argv.index('--')+1:]
cache=Path(args[0])
modes=args[1:]
short={'Idle_Left':[1,8,15,23,29],'Idle_Back':[1,12,22,30],'Idle_Right':[1,12,22,30],
       'Settle_Left':[4,7,10,13,16,20,25],'Settle_Right':[4,7,10,13,16,20,25],
       'Fire_Back':[3,5,8],'Fire_Right':[4,7],'Fire_Left':[4,7],
       'Turn_Left_Back':[15,20,23,24,25,26,27,28,29,30,31,32,36,41], 'Turn_Back_Right':[11,17,21,23,25,27,29,31,34,38]}
import os
include=os.environ.get('ROSALIA_CLIPS','').split(',')
for mode in modes:
    folder=cache/mode
    folder.mkdir(exist_ok=True,parents=True)
    for name,count in clips.items():
        if include[0] and name not in include:
            continue
        if mode=='reverse' and not name.startswith('Turn'):
            continue
        if mode=='split' and not (name.startswith('Idle') or name.startswith('Settle')):
            continue
        base=OLD if mode=='old' or os.getenv('ROSALIA_REFERENCE')=='R04' else ROOT
        bpy.ops.wm.open_mainfile(filepath=str(base/'Animations'/(name+'.blend')),load_ui=False,use_scripts=False)
        s=bpy.context.scene
        s.render.resolution_percentage=100
        s.eevee.taa_render_samples=6
        s.render.image_settings.file_format='PNG'
        s.render.image_settings.color_mode='RGBA'
        s.render.image_settings.compression=35
        s.render.use_persistent_data=True
        if mode=='preview':
            frames=short[name]
        elif mode=='reverse':
            frames=range(count,0,-1)
        elif mode=='split':
            frames=range(1,count+1) if name.startswith('Settle') or name=='Idle_Back' else [1]
        else:
            frames=range(1,count+1)
        targets=NAMES if mode=='split' else ['']
        if mode=='split' and os.getenv('ROSALIA_LOCK'):
            targets=[os.environ['ROSALIA_LOCK']]
        if mode in ('preview','split'):
            s.render.use_border=True
            s.render.use_crop_to_border=True
            s.render.border_min_x=600/1672
            s.render.border_max_x=1340/1672
            s.render.border_min_y=(941-393)/941
            s.render.border_max_y=1
        for target in targets:
            if target:
                for ob in s.objects:
                    if ob.type=='MESH':
                        ob.hide_render=not ob.get('part','').endswith('_Hair.'+target)
            for f in frames:
                suffix='_'+target if target else ''
                dest=folder/f'{name}_{f:04d}{suffix}.png'
                if dest.is_file() and dest.stat().st_size>=12:
                    with dest.open('rb') as stream:
                        stream.seek(-12,2)
                        if stream.read()==bytes.fromhex('0000000049454e44ae426082'):
                            continue
                s.frame_set(f)
                s.render.filepath=str(dest)
                bpy.ops.render.render(write_still=True)
        print('FINISHED',mode,name,flush=True)

