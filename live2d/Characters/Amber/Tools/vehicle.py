"""Mount the linked character in a private copy of Coastal Run, using the original parent and matrix."""
import bpy,math,json,sys
from pathlib import Path
from mathutils import Matrix,Vector
from bpy_extras.object_utils import world_to_camera_view
P=Path(__file__).resolve().parents[1];D=P/'Review'/'Car';s=bpy.context.scene;old=s['CharacterRig'];camera=s.camera
dest=D/'V107_Amber.blend'
bpy.context.preferences.filepaths.save_version=0
assert Path(bpy.data.filepath).resolve().parent==D.resolve()
def mat(m):return [[round(f,8) for f in line] for line in m]
def diff(a,b):return max(abs(b[i][j]-a[i][j]) for i in range(4) for j in range(4))
def vec(a):return [round(float(x),6) for x in a]
def screen(cam,p):
 q=world_to_camera_view(s,cam,p);return [round(float(q[0])*1920,2),round((1-float(q[1]))*1080,2)]
base=P/'Amber_Base.blend'
with bpy.data.libraries.load(str(base),link=True,relative=True) as (src,out):
 assert 'Amber_Character' in src.collections;out.collections=['Amber_Character']
link=out.collections[0];s.collection.children.link(link);bpy.context.view_layer.update()
ch=link.override_hierarchy_create(s,bpy.context.view_layer,do_fully_editable=True)
if link in list(s.collection.children):s.collection.children.unlink(link)
r=next(x for x in ch.all_objects if x.type=='ARMATURE')
r.parent=old.parent;r.matrix_parent_inverse=old.matrix_parent_inverse.copy();r.matrix_basis=old.matrix_basis.copy()
s['AmberRig']=r
original=bpy.data.collections['Maid_Character']
for o in list(original.all_objects):
 if o.type=='MESH':o.hide_render=True;o.hide_set(True)
original.hide_render=True
s.frame_set(1);bpy.context.view_layer.update()
print('LIB',[(l.name,l.filepath) for l in bpy.data.libraries],ch.name,r.name,len(ch.all_objects),len(s.objects),flush=True)
# Only the four sampled frames are for review. The scene does not contain new character actions.
data=json.load(open(D/'V107.json'));res={}
dr=r.driver_add('["View"]').driver;dr.type='SCRIPTED';dr.expression='2 if frame == 88 else (1 if frame == 217 else 0)'
for v,entry in data.items():s.timeline_markers.new('Amber · '+v,frame=entry['frame'])
s.frame_set(1);bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=True)
bpy.ops.wm.open_mainfile(filepath=str(dest),load_ui=False,use_scripts=False)
s=bpy.context.scene;r=s['AmberRig'];old=s['CharacterRig'];camera=s.camera
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
for v,entry in data.items():
 f=entry['frame'];k=v[0];s.frame_set(f);bpy.context.view_layer.update()
 dg=bpy.context.evaluated_depsgraph_get();E=r.evaluated_get(dg);O=old.evaluated_get(dg);cam=camera.evaluated_get(dg)
 assert bpy.data.collections['Maid_Character'].hide_render
 assert not any(o.type=='MESH' and not o.hide_render for o in list(old.children))
 visible=[o for o in s.objects if o.name.startswith('AM_') and o.type=='MESH' and len(o.evaluated_get(dg).data.vertices) and not o.hide_render]
 print('CHECK',v,f,r['View'],len(visible),[o.name for o in visible][:2],diff(O.matrix_world,E.matrix_world),diff(cam.matrix_world,entry['cam']),flush=True)
 assert len(visible)==dict(L=18,B=15,R=19)[k] and all(o.get('view')==k for o in visible)
 assert diff(O.matrix_world,E.matrix_world)<.000001 and diff(cam.matrix_world,entry['cam'])<.00001 and abs(cam.data.lens-entry['lens'])<.00001
 assert all(o.data.library and o.data.library.filepath.endswith('Amber_Base.blend') for o in visible)
 rec=res[v]=dict(frame=f,camera=camera.name,parent=r.parent.name,scale=vec(r.scale),old_matrix=mat(O.matrix_world),new_matrix=mat(E.matrix_world),transform_error=diff(O.matrix_world,E.matrix_world),camera_error=diff(cam.matrix_world,entry['cam']),lens_error=abs(cam.data.lens-entry['lens']),mesh_count=len(visible),library=visible[0].data.library.filepath)
 rec['matrices']={};rec['car_points']={}
 for o in visible:
  ob=o.evaluated_get(dg);rec['matrices'][o['slot']]=mat(ob.matrix_world)
 for name in ['Boot contact • 0','Boot contact • 1','Cab roof • chest contact shadow','V104 • Left idle • torso contact on roof']:
  ob=bpy.data.objects[name].evaluated_get(dg)
  cen=ob.matrix_world@(sum((Vector(p) for p in ob.bound_box),Vector())/8)
  rec['car_points'][name]={'screen':screen(cam,cen),'local':vec(E.matrix_world.inverted()@cen),'hidden':bool(ob.hide_render)}
 rec['cam_projection']=mat(cam.calc_matrix_camera(dg,x=1920,y=1080)@cam.matrix_world.inverted())
 s.render.filepath=str(D/(v+'_Amber.png'));bpy.ops.render.render(write_still=True)
(D/'mount.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
