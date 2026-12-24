"""Read-only original V091 cameras, pose silhouettes and bone anchors."""
import bpy
from bpy_extras.object_utils import world_to_camera_view
from pathlib import Path
import json
D=Path(__file__).resolve().parents[1]
out={}
for view,name in zip('LBR',('Left','Back','Right')):
    f=D.parents[1]/'V091_Blender'/'Animations'/f'Idle_{name}.blend'
    bpy.ops.wm.open_mainfile(filepath=str(f),load_ui=False,use_scripts=False)
    s=bpy.context.scene
    s.frame_set(1)
    rig=s['CharacterRig']
    dg=bpy.context.evaluated_depsgraph_get()
    r=rig.evaluated_get(dg)
    keys=['Root','Foot.L','Foot.R','Hips','Chest','Head','Neck','Grip','Hand.L','Hand.R','Knee.L','Knee.R','Shoulder.L','Shoulder.R','UpperArm.Near','UpperArm.Far','Hand.Near','Hand.Far','Weapon']
    def project(pt):
        n=world_to_camera_view(s,s.camera,r.matrix_world @ pt)
        return [round(n.x*s.render.resolution_x,3),round((1-n.y)*s.render.resolution_y,3)]
    out[view]={n:project(r.pose.bones[n].head) for n in keys if n in r.pose.bones}
    out[view]['rest']={n:[round(x,7) for x in r.data.bones[n].head_local] for n in keys if n in r.data.bones}
    s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
    s.render.film_transparent=True;s.render.filepath=str(D/'Review/Checks'/('V091_'+view+'.png'))
    bpy.ops.render.render(write_still=True)
    print('ANCHORS',view,{k:v for k,v in out[view].items() if k!='rest'})
(D/'Review/Checks/V091_anchors.json').write_text(json.dumps(out,indent=2))
