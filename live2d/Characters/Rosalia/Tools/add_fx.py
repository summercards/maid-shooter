"""Extend the independently built puppet for the animation stage with FBX-serializable event controls."""
import bpy,json,math
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parents[1];s=bpy.context.scene;r=s['CharacterRig'];D=bpy.data
assert Path(D.filepath).resolve()==(P/'Rosalia_Base.blend').resolve() and not D.actions and not D.libraries
assert 'MaterialFrame' not in r.data.bones
bpy.context.preferences.filepaths.save_version=0
piv=json.loads((P/'Art/pivots.json').read_text());r.select_set(True);bpy.context.view_layer.objects.active=r
grp=r.data.collections.new('Events')
bpy.ops.object.mode_set(mode='EDIT')
for i,n in enumerate(['MaterialFrame','FX.Flash','FX.Case']):
    b=r.data.edit_bones.new(n);b.head=(i*.024,0,0);b.tail=(i*.024,0,.045);b.use_deform=False;b.parent=r.data.edit_bones['Root'];grp.assign(b)
bpy.ops.object.mode_set(mode='OBJECT')
m=D.materials.new('M02_Flash');m.use_nodes=True;m.surface_render_method='BLENDED';m.use_transparency_overlap=False;m['material_ID']=2
q=D.images.load(str(P/'Textures/Rosalia_FX.png'));q.pack();q.filepath='//Textures/Rosalia_FX.png'
nt=m.node_tree;nt.nodes.clear();node=nt.nodes.new
uv=node('ShaderNodeUVMap');uv.uv_map='AtlasUV';tex=node('ShaderNodeTexImage');tex.image=q;tex.extension='CLIP'
tr=node('ShaderNodeBsdfTransparent');em=node('ShaderNodeEmission');mix=node('ShaderNodeMixShader');out=node('ShaderNodeOutputMaterial')
for src,dst in [(uv.outputs[0],tex.inputs[0]),(tex.outputs[0],em.inputs[0]),(tex.outputs[1],mix.inputs[0]),(tr.outputs[0],mix.inputs[1]),(em.outputs[0],mix.inputs[2]),(mix.outputs[0],out.inputs[0])]:nt.links.new(src,dst)
for obj,x,y in [(uv,-600,80),(tex,-365,80),(tr,-110,250),(em,-110,80),(mix,150,180),(out,370,180)]:obj.location=(x,y)
def variable(driver,name,path):
    v=driver.variables.new();v.name=name;v.type='SINGLE_PROP';v.targets[0].id=r;v.targets[0].data_path=path
def xyz(x,y):return ((x-953.04)/500,0,(889.245-y)/500)
for i,v in enumerate('LBR'):
    col=D.collections['Rosalia · '+['Left','Back','Right'][i]]
    for effect in ('Flash','Case'):
        if effect=='Flash':
            cx,cy=piv[v]['Muzzle'];w,h={'L':(108,86),'R':(101,76),'B':(69,46)}[v]
            angle={'L':0,'R':math.pi,'B':-1.03}[v];rect=(2,6,124,102);offset=0
        else:
            cx,cy=piv[v]['Grip'];cx+=9 if v=='L' else -8 if v=='R' else 0;cy-=5
            w,h={'L':(16,20),'R':(15,19),'B':(9,13)}[v];angle={'L':0,'R':2.9,'B':.25}[v];rect=(155,30,30,33);offset=-w/2
        vertices=[]
        for a,b in [(0,0),(0,1),(1,1),(1,0)]:
            dx=offset+a*w;dy=(b-.51)*h
            vertices.append(xyz(cx+dx*math.cos(angle)-dy*math.sin(angle),cy+dx*math.sin(angle)+dy*math.cos(angle)))
        name='RS_FX_'+v+'_'+effect;me=D.meshes.new(name);me.from_pydata(vertices,[],[(0,1,2),(0,2,3)]);me.update()
        o=D.objects.new(name,me);col.objects.link(o);o.parent=r;o['fx_type']=effect;o['view']=v;o.location.y=(-.025 if v=='B' else -.092)
        me.materials.append(m);layer=me.uv_layers.new(name='AtlasUV');x,y,w,h=rect
        coords=[(x/256,1-y/128),(x/256,1-(y+h)/128),((x+w)/256,1-(y+h)/128),((x+w)/256,1-y/128)]
        for loop in me.loops:layer.data[loop.index].uv=coords[loop.vertex_index]
        g=o.vertex_groups.new(name='Grip' if v=='L' else v+'.Grip');g.add(list(range(4)),1,'REPLACE')
        mo=o.modifiers.new('Held prop','ARMATURE');mo.object=r
        gate=o.vertex_groups.new(name='EventMask');mk=o.modifiers.new('Angle and event','MASK');mk.vertex_group=gate.name
        dr=mk.driver_add('invert_vertex_group').driver;variable(dr,'view','["View"]');path='pose.bones["FX.'+effect+'"].location[1]';variable(dr,'event',path)
        dr.expression=f'view == {i} and event > 0.001'
        if effect=='Case':
            o.shape_key_add(name='Basis')
            for key,dx,dy,expr in [('Travel',(-38 if v=='R' else 46),72,'min(1,max(0,event))'),('Arc',2,-36,'max(0,4*event*(1-event))')]:
                shape=o.shape_key_add(name=key);pivot=sum(map(Vector,vertices),Vector())/4
                for vert in shape.data:
                    mov=Vector((dx/500,0,-dy/500));dg=vert.co-pivot
                    if key=='Travel':mov+=Vector((-dg.x-dg.z,0,dg.x-dg.z))
                    vert.co+=mov
                d=shape.driver_add('value').driver;variable(d,'event',path);d.expression=expr
r['Stage']=2;s.frame_set(1);bpy.context.view_layer.update()
assert not D.actions and len([o for o in s.objects if o.get('fx_type')])==6
bpy.ops.wm.save_as_mainfile(filepath=str(P/'Rosalia_Base.blend'),compress=True,relative_remap=False)
