"""Read-only sampling of a private copy of the vehicle master for overlay QA."""
import bpy,math,json
from mathutils import Vector
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'Review'/'Car'
s=bpy.context.scene;old=s['CharacterRig'];cam=s.camera
def mat(m):return [[round(f,8) for f in line] for line in m]
def vec(t):return [round(float(n),6) for n in t]
print('driver',old.name,old.parent.name,mat(old.matrix_basis),mat(old.matrix_parent_inverse),[(c.name,c.type) for c in old.constraints])
for o in [bpy.data.objects['G001_leg_left'],bpy.data.objects['G015_torso'],bpy.data.objects['G005_shoe_left']]:print(o.name,o.parent.name,mat(o.matrix_basis),mat(o.matrix_parent_inverse),o.hide_render)
print('REND',s.render.engine,s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.render.fps,s.render.image_settings.file_format,s.eevee.taa_render_samples)
print('EXT',[(i.name,i.filepath) for i in bpy.data.images if not i.packed_file and i.source=='FILE'][:12])
print('CHEST',[o.name for o in s.objects if any(n in o.name.lower() for n in ('shadow','contact','cab roof','boots on','lark •'))][:25])
out={}
for v,f in [('L',1),('B',217),('R',88),('L_close',1050)]:
 s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get();O=old.evaluated_get(dg);C=cam.evaluated_get(dg)
 info=out[v]=dict(frame=f,mat=mat(O.matrix_world),cam=mat(C.matrix_world),lens=C.data.lens,shift=[C.data.shift_x,C.data.shift_y],rig=old.name,hook=old.parent.name,chain=[old.parent.name,old.parent.parent.name,old.parent.parent.parent.name],feet={n:vec(O.pose.bones[n].head) for n in ['Foot.L','Foot.R','Hips','Head','Chest']})
 print(v,info)
 s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.filepath=str(D/(v+'_V107.png'));bpy.ops.render.render(write_still=True)
(D/'V107.json').write_text(json.dumps(out,indent=2,ensure_ascii=False))
