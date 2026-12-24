"""Exercise the cold master in memory. The 120 review samples are temporary binding tests."""
from pathlib import Path
import bpy,csv,json,math,sys
import numpy as np
from mathutils import Matrix
P=Path(__file__).resolve().parents[1];D=P/'Review/Checks'
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;r=s['CharacterRig'];parts=json.loads((P/'Art/slots.json').read_text())
assert not bpy.data.actions
def bname(v,n):return n if v=='L' else v+'.'+n
def clear():
    for p in r.pose.bones:p.matrix_basis=Matrix.Identity(4)
def pulse(f,lo,hi):
    return math.sin(math.pi*(f-lo)/(hi-lo))**2 if lo<f<hi else 0.
def pose(v,f,key=False):
    arm=pulse(f,1,21);knee=pulse(f,21,41);hip=pulse(f,41,61);head=pulse(f,61,81);cloth=pulse(f,81,101)
    main=pulse(f,101,111);lower=pulse(f,111,120);sign=-1 if v=='R' else 1
    def put(n,x=0,z=0,turn=0):
        bone=r.pose.bones[bname(v,n)];bone.location=(x/500,z/500,0);bone.rotation_euler[2]=math.radians(turn)
        if key:
            bone.keyframe_insert(data_path='location',frame=f,group=bone.name)
            bone.keyframe_insert(data_path='rotation_euler',index=2,frame=f,group=bone.name)
    put('Shoulder',0,2.6*arm);put('Elbow',1.1*sign*arm,7*arm)
    put('Grip',1.3*sign*arm,3.6*arm)
    put('Knee.L',-5.5*knee,-2.2*knee);put('Knee.R',6*knee,-2*knee)
    put('Hips',sign*6.5*hip,-3*hip-2.2*knee)
    put('Head',sign*1.1*head,1.2*head,sign*1.7*head)
    put('Hair',-sign*2.1*(head+cloth),2.1*cloth,.48*sign*cloth)
    put('Curl',-sign*2.4*cloth,2.2*cloth,-sign*.45*cloth)
    put('Hem',0,2*cloth);put('Hem.L',-2.3*cloth,3.9*cloth);put('Hem.R',2.4*cloth,4.8*cloth)
    put('Lining',0,1*cloth);put('Bow',sign*1.3*cloth,1.3*cloth)
    if v!='B':
        put('Bust',0,-4.8*main);put('Bust.Lower',0,-5.2*lower)
    r.update_tag()
def get_geo(ob,dg):
    mesh=ob.evaluated_get(dg).data;a=np.empty(len(mesh.vertices)*3,'float32');mesh.vertices.foreach_get('co',a);return a.reshape(-1,3)
def draw(path):
    s.render.filepath=str(path);bpy.ops.render.render(write_still=True)
if '--solo-native' in sys.argv:
    for v in 'LR':
        r['View']='LBR'.index(v);clear();s.render.resolution_percentage=100
        for f in range(101,121):
            pose(v,f);bpy.context.view_layer.update()
            draw(out/f'{v}_solo_{f:04d}.png')
    raise SystemExit(0)
rows=[];summary={};records={}
for v in 'LBR':
    r['View']='LBR'.index(v);clear();r.update_tag();bpy.context.view_layer.update()
    obs={t['name']:s.objects['RS_'+t['key']] for t in parts if t['view']==v}
    dg=bpy.context.evaluated_depsgraph_get();base={n:get_geo(ob,dg) for n,ob in obs.items()}
    faces={n:np.array([list(f.vertices) for f in ob.data.polygons]) for n,ob in obs.items()}
    def areas(n,points):
        tr=points[faces[n]][:,:,[0,2]]
        a=tr[:,1]-tr[:,0];b=tr[:,2]-tr[:,0];return a[:,0]*b[:,1]-a[:,1]*b[:,0]
    refarea={n:areas(n,p) for n,p in base.items()}
    maximum_foot=maximum_grip=maximum_reset=0.;min_ratio=1.
    solo={}
    for f in range(1,121):
        pose(v,f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
        xyz={n:get_geo(ob,dg) for n,ob in obs.items()}
        disp={n:a-base[n] for n,a in xyz.items()}
        maxes={n:float(np.linalg.norm(p,axis=1).max()*500) for n,p in disp.items()}
        foot=max(maxes['Shoe.L'],maxes['Shoe.R'])
        grip=0.
        if 'Prop' in obs:
            delta=disp['Prop'].mean(axis=0)
            grip=max(float(np.linalg.norm(disp[n]-delta,axis=1).max()*500) for n in ('Hand.Near','Hand.Far'))
        area=min(float(np.min(areas(n,p)/refarea[n])) for n,p in xyz.items())
        min_ratio=min(min_ratio,area);maximum_foot=max(maximum_foot,foot);maximum_grip=max(maximum_grip,grip)
        if f in (1,120):maximum_reset=max(maximum_reset,max(maxes.values()))
        if f in (106,115) and v!='B':
            solo['main' if f==106 else 'lower']=dict(frame=f,body_max_px=maxes['Bodice'],other_mesh_max_px=max(val for n,val in maxes.items() if n!='Bodice'),target=bname(v,'Bust' if f==106 else 'Bust.Lower'))
        row=dict(view=v,frame=f,foot_px=round(foot,6),grip_relative_px=round(grip,6),triangle_area_min_ratio=round(area,5),max_displacement_px=round(max(maxes.values()),4))
        rows.append(row)
        if f in (11,31,51,71,91) or (v!='B' and f in (106,115)):
            s.render.resolution_percentage=100;draw(D/f'{v}_probe_{f:03d}.png')
    assert maximum_foot<.001 and maximum_grip<.001 and maximum_reset<.001 and min_ratio>.15,(v,maximum_foot,maximum_grip,maximum_reset,min_ratio)
    for entry in solo.values():assert entry['body_max_px']>3.5 and entry['other_mesh_max_px']<.001,entry
    summary[v]=dict(sample_count=120,max_foot_px=maximum_foot,max_hand_vs_prop_px=maximum_grip,return_max_px=maximum_reset,min_triangle_signed_area_ratio=min_ratio,single_bone=solo)
    # Let the native renderer play the same evaluated controls as a temporary 24 fps test.
    clear()
    for f in range(1,121):pose(v,f,key=True)
    action=r.animation_data.action;action.name='Transient binding probe '+v
    s.frame_start=1;s.frame_end=120;s.render.resolution_percentage=50;s.render.image_settings.compression=8
    s.render.filepath=str(out/f'{v}_');s.render.use_file_extension=True;s.render.use_overwrite=True;s.render.use_placeholder=False
    s.eevee.taa_render_samples=4;s.render.use_persistent_data=True
    s.frame_set(1);bpy.ops.render.render(animation=True)
    if v!='B':
        s.render.resolution_percentage=100;s.eevee.taa_render_samples=8
        s.frame_start=101;s.frame_end=120;s.render.filepath=str(out/f'{v}_solo_')
        bpy.ops.render.render(animation=True)
    r.animation_data.action=None;bpy.data.actions.remove(action);clear();s.frame_set(1);s.eevee.taa_render_samples=8
    print('PROBE',v,summary[v],flush=True)
assert not bpy.data.actions
with (D/'绑定试摆逐帧.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    w=csv.DictWriter(stream,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
(D/'绑定试摆.json').write_text(json.dumps(summary,indent=2))
