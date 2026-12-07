from pathlib import Path
import json
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import numpy as np
from scipy.optimize import least_squares, lsq_linear

root=Path(__file__).resolve().parent
files=np.load(root/'native_cloth_basis_v020.npz')
J=files['jacobian'].astype(float)
p0=files['rest'].astype(float)
peak=files['peak'].astype(float)
m=json.loads((root/'cloth_solve_meta.json').read_text('utf8'))
groups,channels=m['groups'],m['variables']
positions={
 'skirt_front':[(619,12),(649,20),(680,27),(729,31),(780,27),(823,24),(862,18),(899,15),(929,8),(953,4),(971,1)],
 'skirt_lace':[(637,10),(663,19),(698,24),(739,28),(783,28),(825,25),(855,19),(885,15),(918,9),(947,3),(966,0)],
 'skirt_back':[(614,15),(646,25),(681,27),(725,25),(766,23),(803,21),(846,16),(883,11),(922,5),(968,2)],
 'skirt_lace_back':[(640,9),(660,12),(698,15),(729,16),(773,14),(809,12),(848,9),(891,6),(923,4)],
}
desired=np.zeros_like(peak)
importance=np.ones_like(peak)
for k,g in groups.items():
    ids=np.array(g['indices'])
    x=peak[ids,0]
    if k not in positions:
        importance[ids,:]=1.15 if k=='skirt_edge' else .75
        if k=='skirt_edge':
            desired[ids,1]=-.8
        continue
    assert len(ids)%4==0
    t=np.repeat([0.,.33,.68,1.],len(ids)//4)
    up=np.interp(x,*np.array(positions[k]).T)
    dawn=np.clip((725-x)/110,0,1)
    ratio=(.82+.18*(x<800))
    # Continuous lift in the cloth, with the upper seam secured and the right tip hanging.
    desired[ids,1]=-ratio*(up*(.14*dawn+(1-.14*dawn)*t**1.08))
    lean=np.interp(x,[617,664,710,770,823,879,922,970],[4.5,4.5,3,.5,-1.,-.5,1.8,2.])
    desired[ids,0]=lean*t*(.8 if k.endswith('_back') else 1.0)
    importance[ids,0]=np.interp(t,[0,1],[1.7,.76])
    importance[ids,1]=np.interp(t,[0,1],[2.25,1.12])
    if k.endswith('_back'):
        importance[ids,:]*=.84
flatJ=(J*importance[:,:,None]).reshape(-1,J.shape[-1])
flatT=(desired*importance).ravel()
limit={v:(low,high,ridge) for v,low,high,ridge in [('x',-14,14,.65),('up',-7,53,.25),('rotate',-14,14,.37),('stretch',-11,7,.38)]}
lo,hi,lam=map(np.array,zip(*(limit[c['tag']] for c in channels)))
smooth=[]
routes={}
for i,c in enumerate(channels):
    bones=c['bone'].split('_')
    key=(bones[1],bones[2],bones[4],c['tag'])
    routes.setdefault(key,[]).append((int(bones[3]),i))
for route in routes.values():
    inds=[i for _,i in sorted(route)]
    for a,b in zip(inds,inds[1:]):
        penalty=np.zeros(len(channels))
        penalty[a]=.47
        penalty[b]=-.47
        smooth.append(penalty)
smooth=np.array(smooth)
core=np.vstack((flatJ,np.diag(lam),smooth))
goal=np.r_[flatT,np.zeros(len(channels)+len(smooth))]
basic=lsq_linear(core,goal,bounds=(lo,hi)).x
tri=np.vstack([np.array(g['triangles']) for k,g in groups.items() if k in positions])
def edge_matrices(p):
    return np.stack((p[tri[:,1]]-p[tri[:,0]],p[tri[:,2]]-p[tri[:,0]]),axis=2)
inverse=np.linalg.inv(edge_matrices(p0))
def actual(p):
    change=np.einsum('vck,k->vc',J,p)
    return peak+change
def resid(p):
    mats=edge_matrices(actual(p))@inverse
    singular=np.linalg.svd(mats,compute_uv=False)
    det=np.linalg.det(mats)
    return np.r_[core@p-goal,
                  np.maximum(0,singular[:,0]-1.485)*68,
                  np.maximum(0,.64-singular[:,1])*68,
                  np.maximum(0,.51-det)*70]
best=least_squares(resid,basic,bounds=(lo,hi),max_nfev=28,ftol=.00042).x
actual_delta=actual(best)-peak
entry=[]
for i,(tag,sized) in enumerate(zip(channels,best)):
    if abs(sized)<.1: continue
    entry.append({**tag,'amount':float(sized)})
report={}
for k,g in groups.items():
    ids=np.array(g['indices'])
    selected=ids[-len(ids)//4:] if k in positions else ids
    report[k]=dict(actual_median_extra_lift_px=round(float(-np.median(actual_delta[selected,1])),3),
       actual_max_extra_lift_px=round(float(-np.min(actual_delta[selected,1])),3),
       desired_extra_lift_peak_px=round(float(-np.min(desired[selected,1])),3))
res={'crest_frame':6,'channels':entry,'predicted':report}
(root/'motion_fit_v020.json').write_text(json.dumps(res,indent=2),encoding='utf8')
print(json.dumps(report))

