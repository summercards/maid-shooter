"""Build inside the independently registered Amber file; never open a second character."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
from math import ceil
P=Path(__file__).resolve().parents[1];S=P/'Source';D=P/'Review'
s=bpy.context.scene;api=bpy.data
source=Path(api.filepath)
assert source.name in ('Amber_Base.blend','Amber_Seed.blend') and s.name=='Amber'
assert len(api.libraries)==0 and len(api.meshes)==0 and list(s.objects.keys())==['Review Camera']
assert len(api.actions)==0 and not api.armatures
bpy.context.preferences.filepaths.save_version=0
parts=json.loads((P/'Art/slots.json').read_text());anchor=json.loads((S/'anchors.json').read_text())
base=json.loads((P.parent.parent/'制作文档/流程复核/V091_空间与动作基准.json').read_text())
assert (s.render.resolution_x,s.render.resolution_y,s.render.fps)==(1672,941,24)
assert abs(s.camera.data.ortho_scale-3.344)<1.e-6 and s.unit_settings.system=='METRIC'
s.render.engine='BLENDER_EEVEE';s.render.filter_size=.67;s.eevee.taa_render_samples=8;s.eevee.taa_samples=12
s.render.film_transparent=True;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0
s.frame_start=1;s.frame_end=37;s.frame_set(1);s.render.filepath='//Review/Amber_'
ch=api.collections['Amber_Character'];review=api.collections['Amber_Review']
def collection(name,parent):
 c=api.collections.new(name);parent.children.link(c);return c
views={v:collection(n,ch) for v,n in zip('LBR',['01 · Left','02 · Back','03 · Right'])}
refs=collection('Amber_Reference',s.collection);refs.hide_render=True;refs.hide_viewport=True
def xyz(x,y,d=-.07):return ((x-953.04)/500,d,(889.245-y)/500)
def tex(path,noncolor=False):
 im=api.images.load(str(path),check_existing=True);im.colorspace_settings.name='Non-Color' if noncolor else 'sRGB';im.pack();im.filepath='//'+str(path.relative_to(P));return im
mats=[]
for no,name in enumerate(['M00_LeftBack','M01_Right'],1):
 m=api.materials.new(name);m.use_nodes=True;m['material_ID']=no-1;m.surface_render_method='BLENDED';m.use_transparency_overlap=False
 tree=m.node_tree;nodes=tree.nodes;nodes.clear()
 def node(typ,x,y,label=''):
  q=nodes.new(typ);q.location=(x,y);q.label=label;return q
 uv=node('ShaderNodeUVMap',-840,120);uv.uv_map='AtlasUV'
 img=node('ShaderNodeTexImage',-610,185,'sRGB · Straight');img.image=tex(P/f'Textures/Amber_{no}_Color.png');img.interpolation='Linear';img.extension='EXTEND'
 ident=node('ShaderNodeTexImage',-610,-166,'RGBA16 · ID');ident.image=tex(P/f'Textures/Amber_{no}_ID.png',True);ident.interpolation='Closest';ident.extension='EXTEND'
 tr=node('ShaderNodeBsdfTransparent',-255,293);em=node('ShaderNodeEmission',-255,58,'Albedo');mix=node('ShaderNodeMixShader',40,200);out=node('ShaderNodeOutputMaterial',310,200)
 for a,b in [(uv.outputs[0],img.inputs[0]),(uv.outputs[0],ident.inputs[0]),(img.outputs[0],em.inputs[0]),(img.outputs[1],mix.inputs[0]),(tr.outputs[0],mix.inputs[1]),(em.outputs[0],mix.inputs[2]),(mix.outputs[0],out.inputs[0])]:tree.links.new(a,b)
 nodes.active=img;mats.append(m)
for v in 'LBR':
 o=api.objects.new('Guide.'+v,None);refs.objects.link(o);o.empty_display_type='IMAGE';o.data=tex(S/(v+'.png'));o.empty_display_size=3.344;o.rotation_euler[0]=math.pi/2;o.location=(-.23408,.12,.83749);o.color[3]=.43;o.hide_render=True
 o.hide_viewport=(v!='L')
# Stationary common controls, and two hidden copies with the same local motion and view-specific pivots.
arm=api.armatures.new('Amber');rig=api.objects.new('Amber',arm);ch.objects.link(rig);s['CharacterRig']=rig
rig['View']=0;rig.id_properties_ui('View').update(min=0,max=2,soft_min=0,soft_max=2,description='0 左视 / 1 正背 / 2 右视')
rig.property_overridable_library_set('["View"]',True)
rig['Guide']='View 0 左视 · 1 正背 · 2 右视 | 在姿态模式操作 Body 和 Details 骨骼'
rig.show_in_front=True;arm.display_type='STICK';rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
groups={k:arm.collections.new(k) for k in ('Body','Details','Contacts','Angle pivots')}
for name in ['Contacts','Angle pivots']:groups[name].is_visible=False
def bone(n,pt,parent='',length=.072,group='Body',deform=True):
 b=arm.edit_bones.new(n);b.head=pt;b.tail=Vector(pt)+Vector((0,0,length));b.use_deform=deform
 if parent:b.parent=arm.edit_bones[parent]
 groups[group].assign(b)
def bn(n,v):return n if v=='L' or n=='Root' else v+'.'+n
bone('Root',(0,0,0),length=.28,deform=False)
native=base['rest_bone_heads_BU'];mirror=[]
for v in 'LBR':
 q=anchor[v]['points']
 def build(n,point,parent,ln=.075,g='Body',deform=True):
  pos=native[n] if v=='L' and n in native else xyz(*point)
  bone(bn(n,v),pos,bn(parent,v),ln,g if v=='L' else 'Angle pivots',deform)
  if v!='L':mirror.append((bn(n,v),n))
 for n,par in [('Hips','Root'),('Chest','Hips'),('Head','Chest')]:build(n,q[n],par,.101)
 build('Hair',{'L':(1156,160),'B':(961,117),'R':(905,149)}[v],'Head',.075,'Details')
 build('Hem',{'L':(1151,341),'B':(970,221),'R':(846,329)}[v],'Chest',.052,'Details')
 build('Grip',q['Palm.R'],'Chest',.069)
 for side in 'LR':
  build('Foot.'+side,(q['Foot.'+side][0],q['Foot.'+side][1]-43),'Root',.082)
  build('Knee.'+side,q['Knee.'+side],'Root',.11)
  build('Contact.'+side,q['Palm.'+side],'Grip',.045,'Contacts',False)
  shoulder,elbow={'L':{'R':((1194,252),(1273,355)),'L':((1177,246),(1237,303))},'B':{'R':((1059,202),(1084,272)),'L':((932,198),(950,244))},'R':{'L':((809,228),(719,306)),'R':((853,252),(871,346))}}[v][side]
  build('Shoulder.'+side,shoulder,'Chest');build('Elbow.'+side,elbow,'Chest')
  t=next(i for i in parts if i['view']==v and i['name']=='Bag.'+side);x,y,w,h=t['rect']
  build('Bag.'+side,(x+w/2,y+h*.22),'Hips',.054,'Details')
bpy.ops.object.mode_set(mode='OBJECT')
for pb in rig.pose.bones:pb.rotation_mode='XYZ'
for copy,primary in mirror:
 c=rig.pose.bones[copy].constraints.new('COPY_TRANSFORMS');c.target=rig;c.subtarget=primary;c.target_space='LOCAL';c.owner_space='LOCAL';c.name='Shared motion'
for b in arm.bones:
 b.color.palette='THEME04' if b.name in ['Head','Hips','Chest','Root'] else 'THEME03' if b.name.startswith(('Knee','Foot')) else 'THEME09'
def smooth(x,a,b):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
def weights(t,x,y):
 v=t['view'];nm=t['name'];k=nm.split('.')[0];side=nm[-1];q=anchor[v]['points'];out={}
 def give(n,f):
  if f>1.e-8:out[bn(n,v)]=f
 if k in ['Leg','Band','Sock','Shoe']:
  ky=q['Knee.'+side][1];f=q['Foot.'+side][1]
  a=smooth(y,ky-156,ky+26);b=smooth(y,ky+44,f-115)
  if k=='Shoe':a=b=1
  give('Hips',1-a);give('Knee.'+side,a*(1-b));give('Foot.'+side,b)
 elif k=='Shorts':give('Hips',1)
 elif k=='Bag':
  a=smooth(y,t['rect'][1]+5,t['rect'][1]+t['rect'][3]*.88)
  if v=='L' and nm=='Bag.L':a*=smooth(x,853,897)
  give('Hips',1-a);give(nm,a)
 elif k=='Body':
  u={'L':smooth(x,1080,1163),'R':1-smooth(x,845,913),'B':1-smooth(y,195,246)}[v]
  e={'L':smooth(y,304,353)*smooth(x,1111,1150),'R':smooth(y,296,350)*(1-smooth(x,853,875)),'B':smooth(y,187,215)}[v]*.54
  give('Hips',1-u);give('Chest',u*(1-e));give('Hem',u*e)
 elif k=='Head':give('Head',1)
 elif k=='Hair':
  a=smooth(y,{'L':115,'R':118,'B':84}[v],{'L':216,'R':206,'B':167}[v]);give('Head',1-a);give('Hair',a)
 elif k=='Sleeve':
  z=smooth(y,t['rect'][1]+14,t['rect'][1]+t['rect'][3]*.93);give('Chest',1-z);give('Shoulder.'+side,z)
 elif k=='Arm':
  ex,ey=arm.bones[bn('Elbow.'+side,v)].head_local.x*500+953.04,889.245-arm.bones[bn('Elbow.'+side,v)].head_local.z*500
  sx=arm.bones[bn('Shoulder.'+side,v)].head_local.x*500+953.04;sy=889.245-arm.bones[bn('Shoulder.'+side,v)].head_local.z*500
  px,py=q['Palm.'+side];a=math.hypot(x-sx,y-sy);b=math.hypot(x-ex,y-ey);c=math.hypot(x-px,y-py)
  u=smooth(a/(a+b+.001),.18,.82);z=1-smooth(c/(c+b+.001),.13,.80)
  if v=='B':z=0
  give('Shoulder.'+side,(1-z)*(1-u));give('Elbow.'+side,(1-z)*u);give('Grip',z)
 else:give('Grip',1)
 total=sum(out.values());return {n:g/total for n,g in out.items()}
# Generate UVs from pixel edges. Pixel centres therefore map to (x+.5,y+.5).
for t in parts:
 v=t['view'];x0,y0,w,h=t['rect'];u0,v0,uw,vh=t['slot'];nm=t['name'];key=t['key']
 step=7 if nm.startswith(('Leg','Arm','Hair','Body','Bag','Sleeve')) else 12
 nx=max(2,ceil(w/step));ny=max(2,ceil(h/step));verts=[];faces=[];uv=[];ws=[]
 depth=-.064+t['depth']*.00325
 for j in range(ny+1):
  for i in range(nx+1):
   x=x0+w*i/nx;y=y0+h*j/ny;verts.append(xyz(x,y,0))
   uv.append(((u0+uw*i/nx)/1024,1-(v0+vh*j/ny)/1024));ws.append(weights(t,x,y))
   if i<nx and j<ny:
    z=j*(nx+1)+i;faces.extend([(z,z+nx+1,z+nx+2),(z,z+nx+2,z+1)])
 me=api.meshes.new('Grid_'+key);me.from_pydata(verts,[],faces);me.update()
 o=api.objects.new('AM_'+key,me);views[v].objects.link(o);o.parent=rig;o.location.y=depth;o['slot']=key;o['view']=v;o['depth_rank']=t['depth'];o['atlas']=t['page'];o['source_rect']=t['rect'];o['slot_rect']=t['slot']
 me.materials.append(mats[t['page']-1]);layer=me.uv_layers.new(name='AtlasUV')
 layer.data.foreach_set('uv',[f for loop in me.loops for f in uv[loop.vertex_index]])
 vg={n:o.vertex_groups.new(name=n) for n in sorted({n for ws1 in ws for n in ws1})}
 for j,w1 in enumerate(ws):
  for n,f in w1.items():vg[n].add([j],f,'REPLACE')
 de=o.modifiers.new('Amber · Skin','ARMATURE');de.object=rig;de.use_deform_preserve_volume=False
 # Native mask keeps the whole editable topology in the file; selected view is unmasked.
 gate=o.vertex_groups.new(name='ViewMask')
 md=o.modifiers.new('Angle · '+v,'MASK');md.vertex_group=gate.name
 d=md.driver_add('invert_vertex_group').driver;d.type='SCRIPTED';var=d.variables.new();var.name='view';var.type='SINGLE_PROP';var.targets[0].id=rig;var.targets[0].data_path='["View"]';d.expression='view == '+str('LBR'.index(v))
# The preview lights are independent of the unlit colour comparison.
for n,loc,energy in [('Key',(-2,-3,4),480),('Rim',(2,1,3),290)]:
 ld=api.lights.new('Review '+n,'AREA');ld.energy=energy;ld.shape='DISK';ld.size=4
 obj=api.objects.new(ld.name,ld);review.objects.link(obj);obj.location=loc;obj.rotation_euler=(Vector((0,0,1))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
if s.world is None:s.world=api.worlds.new('Amber · Studio')
s.world.color=(.055,.061,.078)
for area in bpy.context.screen.areas:
 if area.type=='VIEW_3D':
  a=area.spaces.active;a.region_3d.view_perspective='CAMERA';a.region_3d.view_camera_zoom=12;a.overlay.show_overlays=False;a.shading.type='MATERIAL';a.shading.studiolight_background_alpha=0.0
 if area.type=='PROPERTIES':area.spaces.active.context='OBJECT'
text=api.texts.new('Amber · 操作说明')
text.write('琥珀  |  Amber   ·   第一阶段\n\n默认显示左视。选中骨架 Amber，在对象属性 > 自定义属性 > View 输入 0 左视、1 正背、2 右视。\n打开叠加层后进入姿态模式，Body 和 Details 共用控制骨适用于三姿。\nFoot 固定鞋底，Knee 调屈膝，Hips 带动腰部。Grip 与两个 Contact 标记同动。\nHair 控制发梢，Bag.L / Bag.R 控制腰包，Hem 控制衣缘。Angle pivots 是各角度的局部轴心。\n参考图在默认隐藏的 Amber_Reference 集合中。独立源稿和遮罩见 Art。\n母版无本地动作。此版用于三姿和绑定验收。')
bpy.context.view_layer.update()
assert not api.actions and not api.libraries
print('BUILT',len(api.meshes),sum(len(a.vertices) for a in api.meshes),len(arm.bones))
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Amber_Work.blend'),compress=True)
