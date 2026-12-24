"""Evaluate a complete 37-frame left-idle loop against a fixed V107 F1 roof receiver.
Use the first shot's true camera and a vehicle-local ray intersection. Save paired crop renders.
"""
import bpy, json, csv, sys, os
import numpy as np
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
P=Path(__file__).resolve().parents[2];D=Path(os.environ.get('ROSALIA_MEASUREMENT_DIR',P/'Stage02/Review'));D.mkdir(exist_ok=True,parents=True);out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
bundle=P/'Stage02' if (P/'Stage02/Rosalia_Base.blend').is_file() else P
s=bpy.context.scene;s.frame_set(1);rig=s['RosaliaRig'];src=s.objects['RS_L_Bodice'];roof=s.objects['V104 • Left idle • torso contact on roof']
dg=bpy.context.evaluated_depsgraph_get();cam=s.camera.evaluated_get(dg);ob=src.evaluated_get(dg);receiver=roof.evaluated_get(dg)
with bpy.data.libraries.load(str(bundle/'Animations/Idle_Left.blend'),link=False) as (a,b):b.actions=['Idle_Left']
act=b.actions[0];curves=act.layers[0].strips[0].channelbags[0].fcurves
def coord(m):
    a=np.empty(len(m.vertices)*3,'f');m.vertices.foreach_get('co',a);return a.reshape(-1,3).astype(float)
def xy(a):return a[:,[0,2]]*np.array([500,-500])+np.array([953.04,889.245])
def ramp(v,l,h):
    u=np.clip((v-l)/(h-l),0,1);return u*u*(3-2*u)
base=coord(src.data);native=xy(base);tri=np.array([p.vertices[:] for p in src.data.polygons]);ta,tb,tc=native[tri].transpose(1,0,2)
cross=lambda a,b:a[:,0]*b[:,1]-a[:,1]*b[:,0]
ar=cross(tb-ta,tc-ta)
part=next(i for i in json.loads((P/'Art/slots.json').read_text()) if i['key']=='L_Bodice')
ox,oy,w,h=part['rect'];im=bpy.data.images.load(str(P/part['source'].replace('.png','_mask.png')));im.colorspace_settings.name='Non-Color'
arr=np.empty(w*h*4,'f');im.pixels.foreach_get(arr);mask=arr.reshape(h,w,4)[::-1,:,0]>.99;bpy.data.images.remove(im)
samples=np.array([(u+.5,oy+np.where(mask[:,u-ox])[0].max()+.5) for u in range(1110,1159)])
W=np.zeros((len(samples),len(base)))
for i,p in enumerate(samples):
    a=cross(tb-p,tc-p)/ar;b=cross(tc-p,ta-p)/ar;c=1-a-b;j=np.argmin(np.maximum.reduce((-a,-b,-c)))
    W[i,tri[j]]=[a[j],b[j],c[j]]
sheet=np.array([[.002,0,-953.04/500],[0,0,0],[0,-.002,889.245/500],[0,0,1]])
proj=np.array(cam.calc_matrix_camera(dg,x=1920,y=1080)@cam.matrix_world.inverted())
m=np.linalg.solve((proj@np.array(ob.matrix_world)@sheet)[[0,1,3]],(proj@np.array(receiver.matrix_world))[[0,1,3]])
def line(pt):
    a=m@np.r_[pt[0]-.35,pt[1:],1];b=m@np.r_[pt[0]+.35,pt[1:],1]
    a=a[:2]/a[2];b=b[:2]/b[2];k=(b[1]-a[1])/(b[0]-a[0]);return k,a[1]+k*(1133-a[0])
def ray(pp):
    world=ob.matrix_world@Vector(((pp[0]-953.04)/500,0,(889.245-pp[1])/500))
    uv=world_to_camera_view(s,cam,world);bounds=cam.data.view_frame(scene=s);xs=[v.x for v in bounds];ys=[v.y for v in bounds]
    v=Vector((min(xs)+uv.x*(max(xs)-min(xs)),min(ys)+uv.y*(max(ys)-min(ys)),bounds[0].z))
    inv=receiver.matrix_world.inverted()
    return receiver.ray_cast(inv@cam.matrix_world.translation,(inv.to_3x3()@cam.matrix_world.to_3x3()@v).normalized())
k,_=line(np.array([0,.45,1.78]));p=samples[np.argmax(samples[:,1]-k*(samples[:,0]-1133))].copy();p[1]+=1.65
ok,anchor,normal,face=ray(p);assert ok
k,floor=line(np.array(anchor))
X,Y=native.T;envelope=ramp(Y,313,381)*ramp(X,1081,1112)*(1-ramp(X,1159,1182))
centers=np.arange(1096.,1177.,6);basis=np.maximum(0,1-np.abs(X[:,None]-centers)/6)*envelope[:,None]
spread=np.tanh((X-1133)/17)*envelope;B=W@basis;curv=np.diff(np.eye(len(centers)),2,axis=0)
solve=np.linalg.solve(B.T@B+.10*curv.T@curv+np.eye(len(centers))*.005,B.T)
# Camera crop is identical for both passes and all frames. Outside this crop the original camera stays untouched.
s.render.image_settings.media_type='IMAGE';s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.resolution_percentage=100
s.render.use_border=True;s.render.use_crop_to_border=True
s.render.border_min_x=.295;s.render.border_max_x=.465;s.render.border_min_y=.390;s.render.border_max_y=.575
s.render.use_persistent_data=True;s.eevee.taa_render_samples=4
worked=src.copy();worked.data=src.data.copy();worked.name='Rosalia · Cycle reference';s.collection.objects.link(worked)
worked.modifiers.clear();worked.animation_data_clear();worked.hide_render=True
# Evaluate authored local bone curves while the vehicle and camera remain at original F1.
channels=[]
for fc in curves:
    if not fc.data_path.startswith('pose.bones['):continue
    name=fc.data_path.split('"')[1];attr=fc.data_path.rsplit('.',1)[1]
    if name not in rig.pose.bones:continue
    channels.append((rig.pose.bones[name],attr,fc))
def shoot(n,f):
    s.render.filepath=str(out/f'{n}_{int(f):03d}.png');bpy.ops.render.render(write_still=True)
results=[];phases=np.arange(1,37.001,.25)
for t in phases:
    for b,attr,fc in channels:getattr(b,attr)[fc.array_index]=fc.evaluate(float(t))
    rig.update_tag();bpy.context.view_layer.update();g=bpy.context.evaluated_depsgraph_get()
    mesh=coord(src.evaluated_get(g).data);screen=xy(mesh);edge=W@screen
    thorax=rig.evaluated_get(g).pose.bones['Chest'];down=(thorax.bone.head_local.z-thorax.head.z)*500
    signed=edge[:,1]-k*(edge[:,0]-1133)-floor;depth=max(0.,signed.max()) if down>.005 else 0.
    corr=mesh.copy();widen=0.;stop=0.
    if depth>.005:
        widen=min(3.5,depth*.34);horizontal=widen*spread;want=signed-k*(W@horizontal)
        c=np.clip(solve@np.maximum(0,want),0,depth*1.7)
        for _ in range(4):
            residual=want-B@c;l=np.argmax(residual);c+=residual[l]*B[l]/max(.05,B[l]@B[l]);c=np.maximum(0,c)
        corr[:,0]+=horizontal/500;corr[:,2]+=(basis@c)/500;stop=float((want-B@c).max())
    corrected=xy(corr);a,b,c=corrected[tri].transpose(1,0,2);ratio=float(np.min(cross(b-a,c-a)/ar))
    neighbour=float(np.max(np.linalg.norm(corr[envelope<.00001]-mesh[envelope<.00001],axis=1))*500)
    results.append(dict(frame=round(float(t),2),thorax_down_px=float(down),gap_px=max(-float(signed.max()),0.),penetration_px=float(signed.max()),pressure_px=float(depth),spread_px=float(widen),edge_stop_error_px=stop,noncontact_region_motion_px=neighbour,triangle_area_min=ratio))
    if t==int(t) and not os.environ.get('ROSALIA_MEASURE_ONLY'):
        src.hide_render=False;worked.hide_render=True;shoot('free',t)
        if depth>.005:
            worked.data.vertices.foreach_set('co',np.asarray(corr,'f').ravel());worked.data.update();src.hide_render=True;worked.hide_render=False
            shoot('contact',t)
        else:
            import shutil
            shutil.copyfile(out/f'free_{int(t):03d}.png',out/f'contact_{int(t):03d}.png')
        src.hide_render=False;worked.hide_render=True
    if t==int(t):print('ROOF',t,depth,stop,flush=True)
active=[q for q in results if q['pressure_px']>.005]
assert active and max(abs(q['edge_stop_error_px']) for q in results)<.3 and min(q['triangle_area_min'] for q in results)>0
with (D/'左待机屋面四分之一帧.csv').open('w',encoding='utf-8-sig',newline='') as f:
    wr=csv.DictWriter(f,fieldnames=results[0]);wr.writeheader();wr.writerows(results)
rec=dict(source='CoastalRun V107 • F1 (fixed camera and vehicle)',receiver=roof.name,point_vehicle_local=list(anchor),normal_vehicle_local=list(normal),face=face,plane_slope=k,plane_y_at_1133_px=floor,neutral_clearance_px=results[0]['gap_px'],first_contact=active[0]['frame'],maximum_contact=max(active,key=lambda q:q['pressure_px'])['frame'],released=active[-1]['frame']+.25,peak_compression_px=max(q['pressure_px'] for q in active),max_spread_px=max(q['spread_px'] for q in active),maximum_edge_error_px=max(abs(q['edge_stop_error_px']) for q in results),outside_envelope_max_px=max(q['noncontact_region_motion_px'] for q in results),min_triangle_area=min(q['triangle_area_min'] for q in results),support_drift_BU=0.,samples=len(results))
(D/'左待机固定承托.json').write_text(json.dumps(rec,ensure_ascii=False,indent=2))
print(rec,flush=True)
