"""Blender -b --factory-startup --disable-autoexec -P <this> -- <package> <base.blend> <report.json>"""
import bpy
import json
import sys
from pathlib import Path

package, base, report = map(Path, sys.argv[sys.argv.index('--') + 1:])
package = package.resolve()
clips = {**{'Idle_'+side:37 for side in ('Left','Back','Right')},
         **{'Fire_'+side:12 for side in ('Left','Back','Right')},
         'Turn_Left_Back':55,'Turn_Back_Right':55,'Settle_Left':35,'Settle_Right':35}
errors = []
def check(ok, label):
    if not ok:
        errors.append(label)
def read(p):
    bpy.ops.wm.open_mainfile(filepath=str(p), load_ui=False, use_scripts=False)
    return bpy.context.scene
def vec(v):
    return [round(float(x), 7) for x in v]
s = read(package / base)
rig = s['CharacterRig']
cam = s.camera
world = [vec(row) for row in rig.matrix_world]
identity = [[int(i==j) for j in range(4)] for i in range(4)]
check(all(abs(world[i][j]-identity[i][j])<1e-5 for i in range(4) for j in range(4)), 'rig world transform')
check(s.unit_settings.system=='METRIC' and abs(s.unit_settings.scale_length-1)<1e-6,'world units')
check(not any(not a.library for a in bpy.data.actions),'base local Action count')
bones={n:vec(rig.data.bones[n].head_local) for n in ('Root','Foot.L','Foot.R','Hips','Chest','Head') if n in rig.data.bones}
check(bones.get('Root')==[0,0,0],'Root origin')
data={'base':str(base),'world_matrix':world,'unit':[s.unit_settings.system,s.unit_settings.scale_length],
      'rest_bone_heads_BU':bones,'review_camera':{'world_matrix':[vec(row) for row in cam.matrix_world],
      'type':cam.data.type,'ortho_scale':cam.data.ortho_scale,'shift':[cam.data.shift_x,cam.data.shift_y],
      'resolution':[s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage],
      'pixel_aspect':[s.render.pixel_aspect_x,s.render.pixel_aspect_y]},'clips':{}}
check(set(p.stem for p in (package/'Animations').glob('*.blend'))==set(clips),'source clip set')
for name,end in clips.items():
    path=package/'Animations'/(name+'.blend')
    if not path.is_file():
        continue
    s=read(path)
    rig=s['CharacterRig']
    a=rig.animation_data.action if rig.animation_data else None
    names=[x.name for x in bpy.data.actions if not x.library]
    fps=s.render.fps/s.render.fps_base
    keys=list(a.frame_range) if a else []
    data['clips'][name]={'fps':fps,'scene':[s.frame_start,s.frame_end],'action_range':keys,'local_actions':names}
    check(abs(fps-24)<1e-6 and (s.frame_start,s.frame_end)==(1,end) and names==[name] and a and a.name==name and keys==[1,end],name+' timing or local Action')
data['errors']=errors
report.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
if errors:
    raise RuntimeError(str(errors))
