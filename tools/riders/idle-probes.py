# From project root: blender -b --factory-startup -P tools/riders/idle-probes.py
import bpy,json
from pathlib import Path
out={}
for view in ['Left','Back','Right']:
 bpy.ops.wm.open_mainfile(filepath=str(Path('live2d/V091_Blender/Animations/Idle_'+view+'.blend').resolve()),load_ui=False)
 s=bpy.context.scene
 r=bpy.data.objects['Maid']
 out[view]=[]
 for i in range(1,38):
  s.frame_set(i)
  out[view].append([round(v,7) for name in ['Hips','Shin.L','Shin.R','Foot.L','Foot.R'] for x,y,z in [r.pose.bones[name].head] for v in [x,z,-y]])
json.dump(out,open('tests/idle-source.json','w'))
