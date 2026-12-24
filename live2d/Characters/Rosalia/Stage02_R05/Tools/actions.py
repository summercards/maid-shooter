"""Author against the revised library and store the tie yaw in each local turn action."""
from pathlib import Path
import sys
import bpy

base=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(base/'Tools'))
from motion import clips, sample, bone

builder=base.parent/'Stage02_R03/Tools/actions.py'
sys.argv=['Blender','--','build']
exec(compile(builder.read_text(),str(builder),'exec'),{'__file__':__file__,'__name__':'__main__'})
for name,frames in clips.items():
    path=base/'Animations'/(name+'.blend')
    # Preserve the R04 override's per-action material selector on every retained part.
    before=base.parent/'Stage02_R04/Animations'/path.name
    bpy.ops.wm.open_mainfile(filepath=str(before),load_ui=False,use_scripts=False)
    old=bpy.context.scene
    old.frame_set(1)
    selectors={o['part']:float(o.color[2]) for o in old.objects if o.get('part')}
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    rig=scene['CharacterRig']
    action=rig.animation_data.action
    if name.startswith('Turn'):
        views='LB' if name=='Turn_Left_Back' else 'BR'
        for f in range(1,frames+1):
            pose=sample(name,f)[0]
            for v in views:
                key=bone(v,'Hair')
                b=rig.pose.bones[key]
                b.rotation_euler.y=pose[key][3]
                b.keyframe_insert(data_path='rotation_euler',index=1,frame=f,group=key)
    for channel in action.layers[0].strips[0].channelbags[0].fcurves:
        if '.Lock.' in channel.data_path or (name.startswith('Turn') and 'Hair' in channel.data_path):
            for pt in channel.keyframe_points:
                pt.interpolation='BEZIER'
                pt.handle_left_type='AUTO_CLAMPED'
                pt.handle_right_type='AUTO_CLAMPED'
            channel.update()
    scene.frame_set(1)
    bpy.context.view_layer.update()
    for ob in scene.objects:
        if ob.get('part') in selectors and ob.color[2]!=selectors[ob.get('part')]:
            ob.color[2]=selectors[ob['part']]
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True,relative_remap=False)
    print('HAIR ACTION',name,frames,flush=True)

