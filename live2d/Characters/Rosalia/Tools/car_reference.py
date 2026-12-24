"""Render the three reference frames in the private V107 copy, retaining the camera and mount transforms."""
import bpy,json
from pathlib import Path
P=Path(__file__).resolve().parents[1]
D=P/'Review/Car'
assert Path(bpy.data.filepath).resolve()==(D/'V107_Rosalia.blend').resolve()
s=bpy.context.scene
s.render.image_settings.media_type='IMAGE'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=15
mat=lambda m:[list(row) for row in m]
data={}
for view,frame in [('L',1),('B',217),('R',88)]:
    s.frame_set(frame);dg=bpy.context.evaluated_depsgraph_get()
    orig=s['CharacterRig'].evaluated_get(dg);cam=s.camera.evaluated_get(dg)
    data[view]=dict(frame=frame,rig=orig.name,parent=orig.parent.name,world=mat(orig.matrix_world),camera=cam.name,camera_matrix=mat(cam.matrix_world),lens=cam.data.lens,resolution=[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage])
    s.render.filepath=str(D/f'{view}_original.png')
    bpy.ops.render.render(write_still=True)
(D/'V107_camera.json').write_text(json.dumps(data,ensure_ascii=False,indent=2))
