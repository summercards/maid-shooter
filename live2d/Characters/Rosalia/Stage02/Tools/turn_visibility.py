"""Configure existing angle masks for asynchronous paired plate changes during the two turns.
MaterialFrame.location.x is 0 for ordinary clips, 10+t for L→B, 20+t for B→R.
t is the normalized 0..1 playback time, so reverse playback is identical.
"""
import bpy
from pathlib import Path

def threshold(name):
    # The hair, torso, shoulders and supporting legs form one registered silhouette.
    # Their endpoints project at different positions in each authored angle.
    # The hanging chain is the independent secondary pass.
    return .52 if name.startswith('Chain') else .505

def configure(rig,objects):
    counts=0
    for ob in objects:
        key=ob.get('part')
        if not key or ob.type!='MESH' or ob.get('view') not in ('L','B','R'):continue
        masks=[m for m in ob.modifiers if m.type=='MASK' and m.name.startswith('View')]
        if len(masks)!=1:continue
        path=masks[0].path_from_id('invert_vertex_group')
        d=ob.animation_data.drivers.find(path).driver
        var=d.variables.get('turn') or d.variables.new()
        var.name='turn';var.type='SINGLE_PROP';var.targets[0].id=rig
        var.targets[0].data_path='pose.bones["MaterialFrame"].location[0]'
        idx='LBR'.index(ob['view']);t=threshold(key.split('_',1)[-1])
        d.expression=f'(turn >= {20+t} if {idx} == 2 else (turn < {20+t} if {idx} == 1 else 0)) if turn >= 19 else ((turn >= {10+t} if {idx} == 1 else (turn < {10+t} if {idx} == 0 else 0)) if turn >= 9 else view == {idx})'
        counts+=1
    return counts

if __name__=='__main__':
    scene=bpy.context.scene;rig=scene['CharacterRig']
    assert configure(rig,scene.objects)==64
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=bpy.data.filepath,compress=True)
