"""Read-only V091 control geometry. No data is copied into the character file."""
import bpy,json
from pathlib import Path
P=Path(__file__).resolve().parents[1];data={}
for v,n in zip('LBR',['Left','Back','Right']):
 bpy.ops.wm.open_mainfile(filepath=str(P.parent.parent/f'V091_Blender/Animations/Idle_{n}.blend'),load_ui=False,use_scripts=False)
 s=bpy.context.scene;s.frame_set(1);r=s['CharacterRig'];p=lambda q:[round((q.x+.23408)*500+836,2),round((.83749-q.z)*500+470.5,2)]
 data[v]={b.name:[p(b.head),p(b.tail)] for b in r.pose.bones if not b.name.startswith(('B_','D_','K_','F_','C_','L_','S_')) and len(b.name)<20}
 print(v,len(data[v]),list(data[v].items())[:27])
(P/'Review/V091_controls.json').write_text(json.dumps(data,indent=1))
