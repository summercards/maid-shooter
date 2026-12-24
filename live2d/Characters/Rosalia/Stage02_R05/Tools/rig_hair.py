"""Create the parented, constant-length FK locks and reskin the registered hair art."""
from pathlib import Path
import json
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parent))
from locks import ART,ROOT,OLD,CHECKS,NAMES,PATHS,LABELS,box,chain,key,save_json

data=bpy.data
bpy.ops.wm.open_mainfile(filepath=str(OLD/'Rosalia_Base.blend'),load_ui=False)
bpy.context.preferences.filepaths.save_version=0
scene=bpy.context.scene
rig=scene['CharacterRig']
rows={r['key']:r for r in json.loads((ART/'slots.json').read_text())}
pivots=json.loads((ART/'pivots.json').read_text())
skin=json.loads((OLD/'Art/skin.json').read_text())
def point(u,v):
    return ((u-953.04)/500,-.07,(889.245-v)/500)

def root(view):
    return 'Hair' if view=='L' else view+'.Hair'

def curve(view,lock):
    origin=np.array(box(view)[:2],float)
    path=np.array(PATHS[view][lock],float)+origin
    path[0]=pivots[view]['Hair']
    return path

for name in ['L.png','B.png','R.png','Rosalia_1_Color.png','Rosalia_2_Color.png','Rosalia_1_ID.png','Rosalia_2_ID.png']:
    old=data.images[name]
    rel=old.filepath
    fresh=data.images.load(str(ROOT/rel[2:]),check_existing=False)
    fresh.colorspace_settings.name=old.colorspace_settings.name
    fresh.pack()
    fresh.filepath=rel
    old.user_remap(fresh)
    data.images.remove(old)
    fresh.name=name

anchors={}
for view in 'LBR':
    for part in ['Hair.Trail','Hair.Curl']:
        tag=view+'_'+part
        obj=data.objects['RS_'+tag]
        anchors[view]=(obj.users_collection[0],obj.data.materials[0])
        mesh=obj.data
        data.objects.remove(obj,do_unlink=True)
        data.meshes.remove(mesh)
        del skin[tag]

bpy.context.view_layer.objects.active=rig
rig.select_set(True)
groups={v:rig.data.collections.new(v+' · 长卷发 / Hair locks') for v in 'LBR'}
bpy.ops.object.mode_set(mode='EDIT')
guide={}
for view in 'LBR':
    for lock in NAMES:
        joints=curve(view,lock)
        parent=rig.data.edit_bones[root(view)]
        names=chain(view,lock)
        for j,name in enumerate(names):
            b=rig.data.edit_bones.new(name)
            b.head=point(*joints[j])
            b.tail=point(*joints[j+1])
            b.parent=parent
            b.use_connect=j>0
            b.use_deform=True
            b.inherit_scale='NONE'
            b.align_roll(Vector((0,-1,0)))
            groups[view].assign(b)
            parent=b
        guide[key(view,lock)]=dict(name=LABELS[lock],parent=root(view),bones=names,points=joints.tolist())
bpy.ops.object.mode_set(mode='OBJECT')
for view in 'LBR':
    for lock in NAMES:
        for n in chain(view,lock):
            pb=rig.pose.bones[n]
            pb.rotation_mode='XYZ'
            pb.lock_location=(True,True,True)
            pb.lock_scale=(True,True,True)
            pb.lock_rotation=(True,True,False)
            pb.bone.color.palette='THEME0'+str(1+NAMES.index(lock))
            assert (pb.bone.matrix_local.to_3x3()@Vector((0,0,1))).y<-.999

# Hair turns around the vertical head axis in 3D. Project the posed depth back onto
# the character's ordered cutout planes; leave X and Z from the armature untouched.
project=data.node_groups.new('长发 · 正交投影到所属层','GeometryNodeTree')
for direction in ('INPUT','OUTPUT'):
    project.interface.new_socket(name='Geometry',in_out=direction,socket_type='NodeSocketGeometry')
def node(name,x,y):
    n=project.nodes.new(name)
    n.location=(x,y)
    return n
entry=node('NodeGroupInput',-540,210)
position=node('GeometryNodeInputPosition',-540,-50)
flat=node('ShaderNodeVectorMath',-300,-45)
flat.operation='MULTIPLY'
flat.inputs[1].default_value=(1,0,1)
move=node('GeometryNodeSetPosition',-60,210)
out=node('NodeGroupOutput',180,210)
project.links.new(position.outputs['Position'],flat.inputs[0])
project.links.new(entry.outputs[0],move.inputs['Geometry'])
project.links.new(flat.outputs['Vector'],move.inputs['Position'])
project.links.new(move.outputs['Geometry'],out.inputs[0])

def smooth(t):
    u=np.clip(t,0,1)
    return u*u*(3-2*u)

def skin_weights(points,joints,view,lock):
    # Bisectors give a moving cross-section along each painted bend. Limit a sharp
    # hook's influence on an earlier part of the lock which happens to lie nearby.
    side=np.sign(joints[-1,0]-joints[0,0])
    sections=np.diff(joints,axis=0)
    lengths=np.linalg.norm(sections,axis=1)
    tangent=sections/lengths[:,None]
    planes=[]
    for j in range(1,len(joints)-1):
        normal=tangent[j-1]+tangent[j]
        normal/=np.linalg.norm(normal)
        lateral=.31 if j<5 else .15
        normal=(1-lateral)*normal+lateral*np.array([side,0])
        normal/=np.linalg.norm(normal)
        width=.62*(lengths[j-1]+lengths[j])*.5
        distance=(points-joints[j])@normal
        # At a returned hook the same X can meet the lock twice. Use oblique
        # cross sections through the bend, then let distance follow the descending tip.
        x,y=(points-joints[j]).T
        if view=='R':
            if lock=='Wave' and j>=3:
                down=np.maximum(0,points[:,1]-joints[4,1]-11)
                distance,width={3:(x+.21*down,40),4:(x+.35*y+.34*np.maximum(0,y-28),40),
                                5:(.23*x+.94*y,43)}[j]
            if lock=='Thread' and j>=4:
                distance,width={4:(x+.72*y,42),5:(.56*x+.82*y,32)}[j]
            if lock=='Core' and j>=3:
                distance,width={3:(x+.08*y,34),4:(x+.21*y,35),5:(.84*x+.44*y,36)}[j]
            if lock=='Spiral' and j>=2:
                down=np.maximum(0,points[:,1]-joints[4,1]-11)
                start=smooth((points[:,0]-joints[2,0]-12)/44)
                distance,width={2:(x+.17*y,32),3:(x+.15*y,35),
                                4:(x+.37*y,38),5:(.46*x+.85*y,37)}[j]
            if lock=='Air':width*=1.16
        if view=='B' and lock in ('Wave','Spiral') and j>=3:
            width*=1.29
        if view=='L' and lock in ('Air','Wave','Thread'):width*=1.26
        planes.append(smooth(.5+distance/(2*width)))
    # Map to a monotone material coordinate, then blend locally at articulation pivots.
    travel=np.minimum.accumulate(np.stack(planes),axis=0)
    return np.diff(np.vstack([np.ones(len(points)),travel,np.zeros(len(points))]),axis=0)*-1

def geometry(row,depth):
    points=[]
    ids={}
    uv=[]
    faces=[]
    def vertex(x,y):
        if (x,y) not in ids:
            ids[(x,y)]=len(points)
            points.append((x,y))
        return ids[(x,y)]
    for island in row['islands']:
        x0,y0,w,h=island['rect']
        sx,sy,sw,sh=island['slot']
        for y in range(y0,y0+h,4):
            for x in range(x0,x0+w,4):
                quads=[(x,y),(x,y+4),(x+4,y+4),(x+4,y)]
                for tri in ((0,1,2),(0,2,3)):
                    face=[]
                    for index in tri:
                        px,py=quads[index]
                        face.append(vertex(px,py))
                        uv.append(((sx+(px-x0)*sw/w)/1024,1-(sy+(py-y0)*sh/h)/1024))
                    faces.append(tuple(face))
    x,y=np.array(points).T
    vertices=np.column_stack(((x-953.04)/500,np.full(len(x),-.07-depth),(889.245-y)/500))
    mesh=data.meshes.new('Rosalia.Mesh.'+row['key'])
    mesh.from_pydata(vertices.tolist(),[],faces)
    mesh.update()
    mesh.uv_layers.new(name='AtlasUV').data.foreach_set('uv',np.array(uv,'f').ravel())
    return mesh,np.array(points)

def drive(fcurve,expr):
    d=fcurve.driver
    d.type='SCRIPTED'
    for name,path in [('u','pose.bones["Turn.Head"].location[0]'),('t','pose.bones["MaterialFrame"].location[0]'),('v','["View"]')]:
        var=d.variables.new()
        var.name=name
        var.type='SINGLE_PROP'
        var.targets[0].id=rig
        var.targets[0].data_path=path
    assert len(expr)<250
    d.expression=expr

def visibility(ob,view,lock,gate,depth):
    order={'Air':.38,'Thread':.56,'Core':.50,'Wave':.46,'Spiral':.55}
    offset=order[lock]-.5
    def window(centre,duration):
        lo=centre-duration*.5
        value=f'min(1,max(0,(u-{lo:.4f})/{duration:.4f}))'
        return value if view=='B' else '1-'+value
    # Each curl keeps its outline while it turns. The head covers the root exchanges.
    rear=view=='B'
    bias=-.006 if rear else .006
    left=window(.571+offset*.52+bias,.036 if lock in ('Thread','Air') else .050)
    right=window(.496+.28*offset+bias,.105)
    expression={'L':left,'R':right,'B':f'({left} if t<19 else {right})'}[view]
    enabled={'L':'9<t<19','B':'9<t<22','R':'19<t<22'}[view]
    drive(ob.driver_add('color',3),f'(.465+.07*({expression})) if {enabled} else 1')
    drive(gate.driver_add('invert_vertex_group'),f'(({expression})>.00001 if {enabled} else 0) if t>9 else v=={"LBR".index(view)}')
    if lock in ('Wave','Spiral') and view!='L':
        drive(ob.driver_add('location',1),f'{depth}+.025*4*u*(1-u) if t>19 else {depth}')
    # Uniform ID coverage avoids clipping the hair from the middle at a view change.
    ob.color=(1.,1.,1.,1.)
    for attr in ('RS.Sweep','RS.Pelvis'):
        a=ob.data.attributes.new(attr,'FLOAT','POINT')
        a.data.foreach_set('value',np.full(len(ob.data.vertices),.5,'f'))

for view in 'LBR':
    collection,material=anchors[view]
    for lock in NAMES:
        tag=key(view,lock)
        row=rows[tag]
        depth=-.045-.0016*row['rank']-(.00022 if view!='B' else 0)
        mesh,xy=geometry(row,depth)
        mesh.materials.append(material)
        ob=data.objects.new('RS_'+tag,mesh)
        collection.objects.link(ob)
        ob.parent=rig
        ob.location.y=depth
        ob['part']=tag
        ob['view']=view
        ob['source_rect']=row['rect']
        ob['depth_rank']=row['rank']
        ob['uv_island_count']=len(row['islands'])
        weights=skin_weights(xy,curve(view,lock),view,lock)
        assert weights.min()>-1e-8 and np.max(abs(weights.sum(0)-1))<1e-7
        summary={}
        for n,wt in zip(chain(view,lock),weights):
            vg=ob.vertex_groups.new(name=n)
            for j in np.flatnonzero(wt>1e-8):
                vg.add([int(j)],float(wt[j]),'REPLACE')
            summary[n]=[0,round(float(wt.max()),5)]
        deformer=ob.modifiers.new('长发骨链 · FK','ARMATURE')
        deformer.object=rig
        deformer.use_deform_preserve_volume=True
        projector=ob.modifiers.new('相机深度 · 各束遮挡','NODES')
        projector.node_group=project
        ob.vertex_groups.new(name='ViewMask')
        gate=ob.modifiers.new('View · '+view,'MASK')
        gate.vertex_group='ViewMask'
        visibility(ob,view,lock,gate,depth)
        skin[tag]=dict(groups=summary,vertices=len(xy),triangles=len(mesh.polygons))
        guide[tag]['weighted_vertices']=[int(np.count_nonzero(w>.01)) for w in weights]

save_json(ART/'skin.json',skin)
save_json(ART/'长发骨链.json',guide)
rig['Revision']='Stage02 R05'
rig['LongHair']='15 locks · 6 FK segments each'
for block in list(data.texts):
    if block.name.startswith('R03 · 次级动作编辑'):
        block.clear()
        block.write('裙摆使用 Flex.HemMid、HemFront、HemSide、Lining 的局部 X/Y 关键帧。长发编辑见 R05 · 长卷发骨链。')
data.texts.new('R05 · 长卷发骨链').write('L、B、R 分别对应左视、正背、右视。每个角度的长卷发骨骼集合包含 Air 上飞发、Thread 远端细卷、Core 底层、Wave 主波浪、Spiral 近侧卷。每束由 01 至 06 顺次连接，局部 Z 轴旋转从头部传至梢端。Hair 是各角度发根，在转身中随头转向。各动作按 24 fps 在本地 Action 编辑。')
scene.frame_set(1)
bpy.context.view_layer.update()
assert len(rig.data.bones)==185 and not data.actions
assert len([o for o in scene.objects if o.get('part')])==72
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'Rosalia_Base.blend'),compress=True,relative_remap=False)
print('R05',len(rig.data.bones),'bones',len(skin),'meshes',flush=True)

