"""Render every source frame directly from the linked editable action files."""
import bpy,sys,os
from pathlib import Path
P=Path(__file__).resolve().parents[2];sys.path.insert(0,str(P/'Stage02/Tools'))
from motion import clips
bundle=P/'Stage02' if (P/'Stage02/Rosalia_Base.blend').is_file() else P
opts=sys.argv[sys.argv.index('--')+1:];dest=Path(opts[0]);dest.mkdir(parents=True,exist_ok=True)
for name in opts[1:] or clips:
    bpy.ops.wm.open_mainfile(filepath=str(bundle/'Animations'/(name+'.blend')),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.render.resolution_percentage=65;s.eevee.taa_render_samples=6
    s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.image_settings.compression=60
    s.render.filepath=str(dest/f'{name}_');s.render.use_file_extension=True;s.render.use_overwrite=True
    s.render.use_persistent_data=True
    if 'ROSALIA_FRAMES' in os.environ:
        s.frame_start,s.frame_end=map(int,os.environ['ROSALIA_FRAMES'].split('-'))
    bpy.ops.render.render(animation=True)
