"""Measure every sampled Action in its freshly reopened linked file, including weighted rim motion."""
import bpy,numpy as np,json,csv,sys,math
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parents[2];D=P/'Stage02/Review';sys.path.insert(0,str(P/'Stage02/Tools'))
from motion import clips,bone,sample,soles,smooth
bundle=P/'Stage02' if (P/'Stage02/Rosalia_Base.blend').is_file() else P
dg=None
def xyz(m):
    a=np.empty(len(m.vertices)*3,'float32');m.vertices.foreach_get('co',a);return a.reshape(-1,3)
def signed(a,tri):
    pts=a[tri][:,:,[0,2]];b=pts[:,1]-pts[:,0];c=pts[:,2]-pts[:,0];return b[:,0]*c[:,1]-b[:,1]*c[:,0]
def point(px,py,verts,faces):
    q=verts[:,[0,2]]*np.array([500,-500])+np.array([953.04,889.245]); target=np.array([px,py]);hits=q[faces]
    p0=hits[:,0];a=hits[:,1]-p0;b=hits[:,2]-p0;d=target-p0
    cross=lambda a,b:a[:,0]*b[:,1]-a[:,1]*b[:,0]
    det=cross(a,b);u=cross(d,b)/det;v=cross(a,d)/det
    inside=np.where((u>=-1e-5)&(v>=-1e-5)&(u+v<=1.00001))[0]
    if len(inside)==0:
        i=int(np.argmin(np.linalg.norm(q-target,axis=1)));return np.array([i,i,i]),np.array([1,0,0])
    j=inside[0];return faces[j],np.array([1-u[j]-v[j],u[j],v[j]])
contacts=json.loads((P/'Review/Car/原位替换.json').read_text())
checks={};rows=[];roof=[];joints=[]
for name,N in clips.items():
    bpy.ops.wm.open_mainfile(filepath=str(bundle/'Animations'/(name+'.blend')),load_ui=False,use_scripts=False)
    s=bpy.context.scene;r=s['CharacterRig']
    assert r.override_library and r.animation_data.action.name==name and len(bpy.data.actions)==1 and s.render.fps==24 and s.frame_end==N
    objs={ob['part']:ob for ob in s.objects if ob.type=='MESH' and ob.get('part') and ob.name.startswith('RS_')}
    base={k:xyz(o.data) for k,o in objs.items()};tri={k:np.array([list(p.vertices) for p in o.data.polygons]) for k,o in objs.items()}
    areas={k:signed(a,tri[k]) for k,a in base.items()}
    init={};vkeys=[];pixmax=0;mxfoot=0;mxsoleerror=0.;amin=1.;bad={}
    for f in range(1,N+1):
        s.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
        E=r.evaluated_get(dg);view=int(E['View']);assert view==round(E.pose.bones['MaterialFrame'].location.z)
        er=[o.evaluated_get(dg) for o in objs.values()];vis={ob['part']:ob for ob in er if len(ob.data.vertices)}
        assert 10<len(vis)<32
        negatives={};peak=0.;foot=0;soleerror=0.;minimum=1.
        for k,ob in vis.items():
            g=xyz(ob.data);delta=g-base[k];peak=max(peak,float(np.max(np.linalg.norm(delta,axis=1)))*500)
            if '_Shoe.' in k:
                foot=max(foot,float(np.max(np.linalg.norm(delta,axis=1)))*500)
                expected=np.zeros(2)
                if name.startswith('Turn'):
                    a,b=('L','B') if name=='Turn_Left_Back' else ('B','R')
                    side=int(k.endswith('.R'));t=smooth((f-1)/(N-1))
                    expected=(1-t)*np.array(soles[a][side])+t*np.array(soles[b][side])-soles[k[0]][side]
                soleerror=max(soleerror,float(np.max(np.linalg.norm(delta[:,[0,2]]*np.array([500,-500])-expected,axis=1))))
            rat=signed(g,tri[k])/areas[k];minimum=min(minimum,float(rat.min()));ct=int((rat<=0).sum())
            if ct:negatives[k]=ct;bad[k]=max(ct,bad.get(k,0))
        mxsoleerror=max(mxsoleerror,soleerror)
        vkeys.append([(k.split('_')[0],k.split('_')[1]) for k in vis]);amin=min(amin,minimum);mxfoot=max(mxfoot,foot);pixmax=max(peak,pixmax)
        current='LBR'[view];pb=lambda n:E.pose.bones[bone(current,n)]
        body=pb('Chest');bp='Bodice';bottom=0;mainrelative=lowerrelative=0
        if current!='B' and current+'_'+bp in vis:
            k=current+'_'+bp;ob=vis[k];g=xyz(ob.data);x,y=contacts[current]['contacts']['Bodice']['orthographic_px']
            ix,w=point(x,y,base[k],tri[k]);free=np.asarray(w@g[ix]);rest=np.asarray(w@base[k][ix])
            bound=np.array(body.matrix@body.bone.matrix_local.inverted()@Vector(rest))
            bottom=(rest[2]-free[2])*500
            mid=pb('Bust');low=pb('Bust.Lower')
            def relative(b):
                expected=body.matrix@body.bone.matrix_local.inverted()@b.bone.head_local;return round(float((expected.z-b.head.z)*500),4)
            mainrelative=relative(mid);lowerrelative=relative(low)
            if name=='Idle_Left':
                roof.append({'frame':f,'free_edge_x_px':round(953.04+500*free[0],5),'free_edge_y_px':round(889.245-500*free[2],5),'delta_down_px':round(bottom,5),'thorax_down_px':round((body.bone.head_local.z-body.head.z)*500,5),'relative_to_ribcage_px':round((bound[2]-free[2])*500,5),'part':k,'vertices':ix.tolist(),'weights':w.tolist()})
        row=dict(clip=name,frame=f,view=current,visible_parts=len(vis),mesh_displacement_max_px=round(peak,4),foot_displacement_px=round(foot,4),sole_path_error_px=round(soleerror,5),signed_area_min=round(minimum,5),inverted_triangles=sum(negatives.values()),chest_down_px=round(float((body.bone.head_local.z-body.head.z)*500),4),main_relative_px=mainrelative,lower_relative_px=lowerrelative,lower_outline_down_px=round(bottom,4),flash=round(E.pose.bones['FX.Flash'].location.y,4),case=round(E.pose.bones['FX.Case'].location.y,4))
        rows.append(row)
        source_pose=sample(name,f)
        assert abs(row['case']-source_pose[-1])<1e-3 and row['flash']==source_pose[-2]
        if f in (1,N):assert peak<.001,(name,f,peak)
    checks[name]=dict(frames=N,max_sole_path_error_px=round(mxsoleerror,6),local_action=r.animation_data.action.name,local_count=len(bpy.data.actions),fps=s.render.fps,linked=bpy.data.libraries[0].filepath,maximum_foot_displacement_px=round(mxfoot,5),min_triangle_area=round(amin,6),negative_triangles_by_part=bad,peak_displacement_px=round(pixmax,4))
    print('CHECK',name,checks[name],flush=True)
    if name=='Idle_Left':(D/'左待机自由下缘.json').write_text(json.dumps(roof,indent=2,ensure_ascii=False))
with (D/'十段动作逐帧.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
(D/'动作源实测.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
