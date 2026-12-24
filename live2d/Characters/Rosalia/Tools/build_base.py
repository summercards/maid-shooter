"""Build Rosalia's weighted puppet from the registered, independently created empty base."""
from pathlib import Path
from math import pi, hypot
import json
import bpy
from mathutils import Vector

P=Path(__file__).resolve().parents[1];A=P/'Art';D=P/'Review/Checks'
s=bpy.context.scene;api=bpy.data
assert s.get('character_id')=='Rosalia' and not api.meshes and not api.armatures and not api.libraries and not api.actions
assert s.camera.name=='Review Camera' and s.unit_settings.system=='METRIC'
bpy.context.preferences.filepaths.save_version=0
s.name='Rosalia'
s.render.engine='BLENDER_EEVEE'
s.eevee.taa_render_samples=8;s.eevee.taa_samples=16
s.render.filter_size=.62;s.render.film_transparent=True
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA';s.render.image_settings.compression=20
s.view_settings.view_transform='Standard';s.view_settings.look='None';s.view_settings.exposure=0;s.view_settings.gamma=1
s.render.resolution_x=1672;s.render.resolution_y=941;s.render.resolution_percentage=100
s.frame_start=1;s.frame_end=37;s.frame_set(1)
s.render.filepath='//Review/Rosalia_'
rows=json.loads((A/'slots.json').read_text())
support=json.loads((A/'mesh_support.json').read_text())
piv=json.loads((A/'pivots.json').read_text())
ref=json.loads((D/'V091_anchors.json').read_text())

def collection(name,parent):
    c=api.collections.new(name);parent.children.link(c);return c

def image(path,nc=False):
    q=api.images.load(str(path));q.colorspace_settings.name='Non-Color' if nc else 'sRGB'
    q.pack();q.filepath='//'+str(path.relative_to(P));return q

def xyz(x,y,depth=-.07):
    return ((x-953.04)/500,depth,(889.245-y)/500)

ch=collection('Rosalia_Character',s.collection)
views={v:collection('Rosalia · '+label,ch) for v,label in zip('LBR',['Left','Back','Right'])}
studio=collection('Rosalia_Review',s.collection)
cam=s.camera;s.collection.objects.unlink(cam);studio.objects.link(cam);s.camera=cam
guides=collection('Rosalia_Reference',s.collection);guides.hide_render=True;guides.hide_viewport=True
for v in 'LBR':
    obj=api.objects.new('Guide.'+v,None);guides.objects.link(obj)
    obj.empty_display_type='IMAGE';obj.data=image(A/f'Poses/{v}.png');obj.empty_display_size=3.344
    obj.location=(-.23408,.18,.83749);obj.rotation_euler.x=pi/2;obj.color[3]=.45;obj.hide_render=True;obj.hide_viewport=v!='L'
mats=[]
for page,matname in enumerate(('M00_LeftBack','M01_Right'),1):
    mat=api.materials.new(matname);mat.use_nodes=True;mat['material_ID']=page-1
    mat.surface_render_method='BLENDED';mat.use_transparency_overlap=False
    tree=mat.node_tree;nodes=tree.nodes;nodes.clear()
    def node(name,x,y,label=''):
        o=nodes.new(name);o.location=(x,y);o.label=label;return o
    uv=node('ShaderNodeUVMap',-780,80);uv.uv_map='AtlasUV'
    colour=node('ShaderNodeTexImage',-570,180,'Rosalia · sRGB / Alpha');colour.image=image(P/f'Textures/Rosalia_{page}_Color.png');colour.extension='EXTEND'
    ids=node('ShaderNodeTexImage',-570,-120,'部件 ID · RGBA16');ids.image=image(P/f'Textures/Rosalia_{page}_ID.png',True);ids.extension='EXTEND';ids.interpolation='Closest'
    flat=node('ShaderNodeEmission',-260,90,'无光照定稿');tr=node('ShaderNodeBsdfTransparent',-260,270)
    mix=node('ShaderNodeMixShader',0,195);out=node('ShaderNodeOutputMaterial',215,195)
    for a,b in [(uv.outputs[0],colour.inputs[0]),(uv.outputs[0],ids.inputs[0]),(colour.outputs[0],flat.inputs[0]),(colour.outputs[1],mix.inputs[0]),(tr.outputs[0],mix.inputs[1]),(flat.outputs[0],mix.inputs[2]),(mix.outputs[0],out.inputs[0])]:tree.links.new(a,b)
    nodes.active=colour;mats.append(mat)
arm=api.armatures.new('Rosalia_Rig');rig=api.objects.new('Rosalia',arm);ch.objects.link(rig)
s['CharacterRig']=rig;ch['character_id']='Rosalia';rig.show_in_front=True
rig['View']=0;rig.id_properties_ui('View').update(min=0,max=2,default=0,description='0 左视 · 1 正背 · 2 右视')
rig.property_overridable_library_set('["View"]',True)
rig['Stage']=1;arm.display_type='STICK';rig.select_set(True);bpy.context.view_layer.objects.active=rig
groups={name:arm.collections.new(name) for name in ['Common','L · Left','B · Back','R · Right']}
def bn(v,n):return n if v=='L' or n=='Root' else v+'.'+n
def add(name,head,parent,group,length=.065,deform=True):
    b=arm.edit_bones.new(name);b.head=head;b.tail=Vector(head)+Vector((0,0,length))
    if parent:b.parent=arm.edit_bones[parent]
    b.use_deform=deform;b.use_connect=False;groups[group].assign(b)
    return b
bpy.ops.object.mode_set(mode='EDIT')
add('Root',(0,0,0),None,'Common',.15,False)
for v,groupname in zip('LBR',['L · Left','B · Back','R · Right']):
    q=piv[v];q['Cloth.Support']=q['Chest']
    for side in ('L','R'):q['Hem.'+side]=[q['Hem'][0]+(-54 if side=='L' else 54),q['Hem'][1]+28]
    q['Lining']=[q['Hem'][0],q['Hem'][1]+50];q['Charm']=q['Bow']
    graph=[('Hips','Root'),('Chest','Hips'),('Neck','Chest'),('Head','Neck'),('Shoulder','Chest'),('Elbow','Shoulder'),('Grip','Chest'),('Palm','Grip'),('Support','Grip'),('Muzzle','Grip'),('Knee.L','Root'),('Knee.R','Root'),('Foot.L','Root'),('Foot.R','Root'),('Hem','Hips'),('Hem.L','Hem'),('Hem.R','Hem'),('Lining','Hem'),('Bow','Hips'),('Charm','Bow'),('Hair','Head'),('Curl','Hair'),('Fringe','Head'),('Rose','Head')]
    if v!='B':graph += [('Cloth.Support','Chest'),('Bust','Chest'),('Bust.Lower','Cloth.Support')]
    for n,parent in graph:
        if v=='L' and n in ('Foot.L','Foot.R','Chest','Head','Hips'):
            head=tuple(ref[v]['rest'][n])
        elif n.startswith('Foot.'):
            head=xyz(*ref[v][n])
        else:head=xyz(*q[n])
        add(bn(v,n),head,bn(v,parent),groupname,.045 if n in ('Palm','Support','Muzzle','Bust.Lower','Charm') else .075,deform=n not in ('Muzzle','Cloth.Support'))
bpy.ops.object.mode_set(mode='OBJECT')
for pb in rig.pose.bones:pb.rotation_mode='XYZ'
for bone in arm.bones:
    bone.color.palette='THEME03' if ('Foot' in bone.name or 'Knee' in bone.name) else 'THEME04' if 'Bust' in bone.name else 'THEME09'

def smooth(x,a,b):
    u=min(1,max(0,(x-a)/(b-a)));return u*u*(3-2*u)
def mixpair(a,b,t):return {a:1-t,b:t}

def weights(view,name,x,y,rect):
    q=piv[view];ox,oy,w,h=rect;u=(x-ox)/w;v=(y-oy)/h
    if name.startswith('Shoe'):return {name.replace('Shoe','Foot'):1}
    if name.startswith('Leg'):
        side=name[-1];ky=q['Knee.'+side][1];fy=q['Foot.'+side][1]
        bend=smooth(y,ky-144,ky+50);pin=smooth(y,ky+30,fy-34)
        return {'Hips':1-bend,'Knee.'+side:bend*(1-pin),'Foot.'+side:bend*pin}
    if name=='Hip':return {'Hips':1}
    if name.startswith('Skirt.'):
        lower='Lining' if name.endswith('Lining') else 'Hem.'+name[-1]
        y0=q['Hem'][1];fall=smooth(y,y0+3,max(y0+48,oy+h*.85));waist=smooth(y,y0-22,y0+22)
        return {'Hips':1-waist,'Hem':waist*(1-fall),lower:waist*fall}
    if name=='Waist.Bow':return mixpair('Hips','Bow',.28+.72*smooth(y,oy+8,oy+h*.91))
    if name=='Chain':return mixpair('Hips','Charm',.33+.67*smooth(y,oy,oy+h*.9))
    if name=='Head':return {'Head':1}
    if name=='Hair.Crown':return {'Head':1}
    if name=='Hair.Rose':return mixpair('Head','Rose',.35+.6*smooth(v,.15,.9))
    if name=='Hair.Fringe':return mixpair('Head','Fringe',.73*smooth(v,.2,.95))
    if name.startswith('Hair'):
        dx=x-q['Hair'][0];dy=y-q['Hair'][1];swing=smooth(hypot(dx,dy),23,153)
        curl=smooth(hypot(dx,dy),103,275)*(.83 if name=='Hair.Curl' else .30)
        return {'Head':1-swing,'Hair':swing*(1-curl),'Curl':swing*curl}
    if name=='Bodice':
        hx,hy=q['Hips'];cx,cy=q['Chest'];dx=cx-hx;dy=cy-hy
        body=smooth(((x-hx)*dx+(y-hy)*dy)/(dx*dx+dy*dy+1),.05,.9)
        if view=='B':return mixpair('Hips','Chest',body)
        bx,by=q['Bust'];lx,ly=q['Bust.Lower'];radius=64 if view=='L' else 53
        # The visible lower fabric is bound separately, and fades at the neckline and side seam.
        dx=abs(x-bx);side=1-smooth(dx,radius*.43,radius*1.4)
        free=.94*side*smooth(y,by-41,by-1)
        bottom=.94*smooth(y,by-1,ly-4)
        return {'Hips':(1-free)*(1-body),'Chest':(1-free)*body,'Bust':free*(1-bottom),'Bust.Lower':free*bottom}
    if name=='UpperArm':
        d=hypot(x-q['Shoulder'][0],y-q['Shoulder'][1]);return mixpair('Chest','Shoulder',smooth(d,3,42))
    if name in ('Sleeve.Near','Sleeve.Far','Arm.Far'):
        wrist='Palm' if name=='Sleeve.Near' else 'Support'
        px,py=q[wrist];ex,ey=q['Elbow'];sx,sy=q['Shoulder']
        a=hypot(x-px,y-py);b=hypot(x-ex,y-ey);c=hypot(x-sx,y-sy)
        hold=1-smooth(a/(a+b+.001),.19,.73);bend=smooth(c/(c+b+.001),.18,.80)
        return {'Shoulder':(1-hold)*(1-bend),'Elbow':(1-hold)*bend,wrist:hold}
    if name in ('Prop','Hand.Near','Hand.Far'):return {{'Prop':'Grip','Hand.Near':'Palm','Hand.Far':'Support'}[name]:1}
    raise ValueError(name)

skin={}
for t in rows:
    view=t['view'];key=t['key'];name=t['name'];x0,y0,w,h=t['rect'];u0,v0,uw,vh=t['slot']
    layout=support[key];nx,ny=layout['nx'],layout['ny']
    point_id={};verts=[];uv=[];faces=[];values=[]
    def point(i,j):
        if (i,j) in point_id:return point_id[i,j]
        index=len(verts);point_id[i,j]=index
        x=x0+w*i/nx;y=y0+h*j/ny;verts.append(xyz(x,y,0))
        uv.append(((u0+uw*i/nx)/1024,1-(v0+vh*j/ny)/1024))
        ws={bn(view,n):a for n,a in weights(view,name,x,y,t['rect']).items() if a>1e-6}
        total=sum(ws.values());assert total>0
        values.append({n:a/total for n,a in ws.items()});return index
    for idx in layout['cells']:
        j,i=divmod(idx,nx);tl=point(i,j);tr=point(i+1,j);bl=point(i,j+1);br=point(i+1,j+1)
        faces.extend([(tl,bl,br),(tl,br,tr)])
    me=api.meshes.new('Rosalia.Mesh.'+key);me.from_pydata(verts,[],faces);me.update()
    ob=api.objects.new('RS_'+key,me);views[view].objects.link(ob);ob.parent=rig
    ob.location.y=-.045-.0016*t['rank'];ob['part']=key;ob['view']=view;ob['source_rect']=t['rect'];ob['slot_rect']=t['slot'];ob['depth_rank']=t['rank']
    me.materials.append(mats[t['page']-1]);layer=me.uv_layers.new(name='AtlasUV');layer.data.foreach_set('uv',[z for loop in me.loops for z in uv[loop.vertex_index]])
    groups_for={n:ob.vertex_groups.new(name=n) for n in sorted({k for ws in values for k in ws})}
    for vi,ws in enumerate(values):
        for n,a in ws.items():groups_for[n].add([vi],a,'REPLACE')
    mod=ob.modifiers.new('Rosalia · Skin','ARMATURE');mod.object=rig
    gate=ob.vertex_groups.new(name='ViewMask');mod=ob.modifiers.new('View · '+view,'MASK');mod.vertex_group=gate.name
    d=mod.driver_add('invert_vertex_group').driver;v=d.variables.new();v.name='view';v.type='SINGLE_PROP';v.targets[0].id=rig;v.targets[0].data_path='["View"]'
    d.type='SCRIPTED';d.expression='view == '+str('LBR'.index(view))
    skin[key]=dict(groups={n:[round(min(ws.get(n,0) for ws in values),5),round(max(ws.get(n,0) for ws in values),5)] for n in groups_for},vertices=len(verts),triangles=len(faces))

for name,loc,power in [('Key',(-3,-3,4),470),('Fill',(3,-2,2),240)]:
    data=api.lights.new('Review '+name,'AREA');data.energy=power;data.size=4
    obj=api.objects.new(data.name,data);studio.objects.link(obj);obj.location=loc;obj.rotation_euler=(Vector((0,0,1))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
if s.world is None:s.world=api.worlds.new('Rosalia Studio')
s.world.color=(.06,.06,.07)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active;sp.region_3d.view_perspective='CAMERA';sp.region_3d.view_camera_zoom=8;sp.overlay.show_overlays=False;sp.shading.type='MATERIAL';sp.shading.studiolight_background_alpha=0
    elif area.type=='PROPERTIES':area.spaces.active.context='OBJECT'
api.texts.new('罗莎莉娅 · 母版操作').write('选择骨架 Rosalia，在对象自定义属性 View 填 0 左视、1 正背、2 右视。骨架属性中的三个骨骼集对应三视角。Root 控制整套角色，Foot 固定鞋底，Grip 及其 Palm、Support 子骨维持持物接触。左视直接使用骨名，正背和右视分别以 B. 和 R. 开头。发梢、裙片、主体与下缘可独立试摆。\n彩页和 ID 已内嵌，图像也保存在 Textures。Art 下的 ORA 保留逐层落点与原始分辨率。')
bpy.context.view_layer.update()
assert not api.actions and not api.libraries
(A/'skin.json').write_text(json.dumps(skin,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Rosalia_Base.blend'),compress=True,relative_remap=False)
print('SAVED',len(rows),'meshes',len(arm.bones),'bones',sum(len(o.vertices) for o in api.meshes),'vertices')
