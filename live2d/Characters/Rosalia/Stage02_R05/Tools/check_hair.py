"""Measure deformed edges under the same camera. Perform per-bone articulation and recovery trials."""
import bpy
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from locks import ROOT, OLD, CHECKS, NAMES, chain, key, save_json
from motion import clips, bone, views
def xyz(me):
    co=np.empty((len(me.vertices),3),np.float32)
    me.vertices.foreach_get('co',co.ravel())
    return co
def pixels(co):
    return co[:,[0,2]]*[500,-500]+[953.04,889.245]
def lengths(a):
    return np.sqrt(np.sum(a*a,axis=-1))
def islock(k):
    return k[2:].startswith('Hair.') and k[7:] in (*NAMES,'Trail','Curl')
def sample_edges(base,o,r):
    me=o.data
    xy=pixels(xyz(me))
    pairs=np.empty((len(me.edges),2),np.int32)
    me.edges.foreach_get('vertices',pairs.ravel())
    x,y,w,h=r['rect']
    tex=bpy.data.images.load(str(base/r['source'].replace('.png','_mask.png')),check_existing=False)
    pix=np.empty((h,w,4),'f')
    tex.pixels.foreach_get(pix.ravel())
    bpy.data.images.remove(tex)
    u,v=np.floor(xy[pairs].mean(1)-[x,y]+.001).astype(int).T
    vis=(u>=0)&(u<w)&(v>=0)&(v<h)&(pix[(h-1-v).clip(0,h-1),u.clip(0,w-1),0]>.98)
    a,b=pairs[vis].T
    d=lengths(xy[a]-xy[b])
    assert len(d)>0 and min(d)>.001
    return a,b,d
def load(base,name):
    bpy.ops.wm.open_mainfile(filepath=str(base/('Animations/'+name+'.blend' if name else 'Rosalia_Base.blend')),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    rig=scene['CharacterRig']
    assert len(rig.data.bones)==(185 if base==ROOT else 95)
    obs={o['part']:o for o in scene.objects if o.get('part')}
    assert len(obs)==(72 if base==ROOT else 63)
    if name:
        act=rig.animation_data.action
        assert scene.frame_current==scene.frame_start==1 and scene.frame_end==clips[name]
        assert not act.library and act.name==name and len(bpy.data.actions)==1
        assert bpy.data.libraries[0].filepath=='//../Rosalia_Base.blend'
        if base==ROOT:
            curves=act.layers[0].strips[0].channelbags[0].fcurves
            locks=[c for c in curves if '.Lock.' in c.data_path]
            assert len(locks)==(60 if name.startswith('Turn') else 30)
            assert all(c.data_path.endswith('rotation_euler') and c.array_index==2 for c in locks)
    else:
        assert not bpy.data.actions
    return scene,rig,obs

def evaluated(obs):
    bpy.context.view_layer.update()
    dg=bpy.context.evaluated_depsgraph_get()
    return {k:xyz(o.evaluated_get(dg).data) for k,o in obs.items() if o.evaluated_get(dg).data.vertices}
def articulation():
    trials={}
    for side,v in views.items():
        s,r,obs=load(ROOT,'Idle_'+side)
        r.animation_data.action=None
        original=evaluated(obs)
        for lock in NAMES:
            k=key(v,lock)
            for n in chain(v,lock):
                b=r.pose.bones[n]
                initial=b.rotation_euler.z
                b.rotation_euler.z=initial+.08
                after=evaluated(obs)
                dist={tag:float(max(lengths((after[tag]-pts)*500))) for tag,pts in original.items()}
                b.rotation_euler.z=initial
                reset=evaluated(obs)
                error=max(float(max(lengths((reset[tag]-pts)*500))) for tag,pts in original.items())
                moved=dist.pop(k)
                trials[n]={'own_max_px':round(moved,6),'other_max_px':max(dist.values()),'restored_error_px':error}
    return trials
def framehash(nonhair,ev):
    h=hashlib.sha256()
    for k in sorted(nonhair):
        ob=ev[k]
        h.update(k.encode())
        h.update(np.array(ob.matrix_world,'f').tobytes())
        h.update(np.array(ob.color,'f').tobytes())
        h.update(xyz(ob.data).tobytes())
    return h.digest()
def aggregate(arr):
    return {k:round(float(x),5) for k,x in zip(['mean','p95','p99','max'],[np.mean(arr),*np.percentile(arr,[95,99,100])])}
def review(base):
    current=base==ROOT
    part={r['key']:r for r in json.loads((base/'Art/slots.json').read_text())}
    records={}
    edges={}
    all_errors=[]
    per_clip={}
    for name,N in clips.items():
        s,r,obs=load(base,name)
        locks=[k for k in obs if islock(k)]
        other=set(obs)-set(locks)
        assert len(other)==57
        if not edges:
            edges={k:sample_edges(base,obs[k],part[k]) for k in locks}
        turning=name.startswith('Turn')
        errors=[]
        playback={}
        for tick in range(2,2*N+1):
            f=tick*.5
            s.frame_set(int(f),subframe=f%1)
            dg=bpy.context.evaluated_depsgraph_get()
            rig=r.evaluated_get(dg)
            ev={k:o.evaluated_get(dg) for k,o in obs.items()}
            active=[k for k in locks if ev[k].data.vertices]
            if not turning: assert len(active)==(5 if current else 2)
            strains=[]
            joints={}
            length_error=root_error=join_error=0.
            for k in active:
                if not turning:
                    xy=pixels(xyz(ev[k].data))
                    a,b,rest=edges[k]
                    strains.append(np.abs(lengths(xy[a]-xy[b])/rest-1)*100.)
                if current:
                    bones=[rig.pose.bones[n] for n in chain(k[0],k[7:])]
                    heads=np.asarray([tuple(b.head) for b in bones])
                    tails=np.asarray([tuple(b.tail) for b in bones])
                    lengths0=np.asarray([b.bone.length for b in bones])
                    length_error=max(length_error,float(max(abs(lengths(tails-heads)-lengths0))*500))
                    join_error=max(join_error,float(max(lengths(tails[:-1]-heads[1:]))*500))
                    tie=np.array(rig.pose.bones[bone(k[0],'Hair')].head)
                    root_error=max(root_error,float(lengths(heads[0]-tie)*500))
                    q=np.vstack([heads,tails[-1]])
                    head=rig.pose.bones[bone(k[0],'Head')]
                    inv=np.array((head.matrix@head.bone.matrix_local.inverted()).inverted())
                    local=pixels(q@inv[:3,:3].T+inv[:3,3])
                    joints[k]=dict(screen=pixels(q).round(3).tolist(),local=local.round(3).tolist())
            if current and tick%2==0:
                playback[int(f)]=joints
            a=np.concatenate(strains) if strains else []
            if len(a) and tick%2==0:
                errors.append(a)
            rec={'length_error_px':length_error,'joint_error_px':join_error,'tie_error_px':root_error,
                 'edge_p95_pct':round(float(np.percentile(a,95)),4) if len(a) else '',
                 'sampled_edges':len(a),'active_locks':len(active),'body':framehash(other,ev)}
            records[name,f]=rec
        if current:
            paths[name]=playback
        if errors:
            arr=np.concatenate(errors)
            all_errors.append(arr)
            per_clip[name]=aggregate(arr)
        print('EVAL',base.name,name,per_clip.get(name),flush=True)
    return records,{'by_action':per_clip,'fixed_angle':aggregate(np.concatenate(all_errors))}
paths={}
for b in (OLD,ROOT):load(b,None)
checks=articulation()
save_json(CHECKS/'逐骨试动.json',checks)
before,r04=review(OLD)
after,r05=review(ROOT)
save_json(CHECKS/'逐帧骨链位置.json',paths)
rows=[]
for t,a in after.items():
    n,f=t
    old=before[t]
    match=old['body']==a.pop('body')
    rows.append({'action':n,'frame':f,'other57_same':int(match),'R04_edge_p95_pct':old['edge_p95_pct'],**a})
with (CHECKS/'长发逐半帧.csv').open('w',encoding='utf-8-sig',newline='') as out:
    writer=csv.DictWriter(out,fieldnames=rows[0])
    writer.writeheader()
    writer.writerows(rows)
def stats(n):
    return max(a[n] for a in rows)
strokes={}
for name,path in paths.items():
    if name.startswith('Turn'):continue
    d={}
    for k in path[1]:
        q=np.array([parts[k]['local'] for parts in path.values()])
        heights=q[0,:,1]-q[:,:,1]
        # Peak uplift and angular peaks relative to the head, not the ground.
        dirs=np.diff(q,axis=1)
        turns=np.unwrap(np.arctan2(-dirs[:,:,1],dirs[:,:,0]),axis=0)
        angles=np.degrees(turns-turns[0])*(1 if k[0]=='R' else -1)
        d[k]={'vertical_range_px':np.round(np.ptp(heights,axis=0),2).tolist(),
              'tip_up_frame':int(heights[:,-1].argmax()+1),'tip_down_frame':int(heights[:,-1].argmin()+1),
              'joint_peak_frames':(angles.argmax(0)+1).tolist(),
              'end_distance_px':round(float(lengths(q[-1]-q[0]).max()),5)}
    strokes[name]=d
report=dict(frames=sum(clips.values()),sample_count=len(rows),other57_changed=sum(not q['other57_same'] for q in rows),
            max_bone_length_error_px=stats('length_error_px'),max_root_gap_px=stats('tie_error_px'),
            max_chain_gap_px=stats('joint_error_px'),tested_bones=len(checks),
            min_response_px=min(t['own_max_px'] for t in checks.values()),
            worst_other_px=max(t['other_max_px'] for t in checks.values()),
            worst_reset_px=max(t['restored_error_px'] for t in checks.values()),
            R04=r04,R05=r05,movement=strokes)
save_json(CHECKS/'长发测量.json',report)
print('REPORT',{k:v for k,v in report.items() if not isinstance(v,dict)},r04['fixed_angle'],r05['fixed_angle'])
assert len(rows)==644 and report['other57_changed']==0
assert len(checks)==90 and report['min_response_px']>.01 and report['worst_other_px']<.001
assert max(report[k] for k in ['max_bone_length_error_px','max_root_gap_px','max_chain_gap_px','worst_reset_px'])<.001
