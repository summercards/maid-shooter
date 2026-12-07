from pathlib import Path
import json,numpy as np
from scipy.optimize import least_squares
root=Path(__file__).resolve().parent
p=np.load(root/'native_candidate_v022.npz')
rest=np.load(root/'native_pelvis_v022.npz')
top=json.loads((root/'topology_v022.json').read_text('utf8'))
out={}
for name, (stretch, compress, area_goal) in {
    'skirt_front':(1.88,.39,.28),
    'skirt_lace':(1.68,.38,.26),
    'skirt_back':(1.84,.34,.26),
    'skirt_edge':(2.22,.41,.30)
}.items():
    d=p[name]
    a=rest[name]
    f=np.array(top[name],int)
    def edge(z):
        return np.stack([z[...,f[:,1],:]-z[...,f[:,0],:],z[...,f[:,2],:]-z[...,f[:,0],:]],axis=-1)
    base=np.linalg.inv(edge(d[0]))
    original=e=edge(d)@base
    def measures(m):
        det=m[...,0,0]*m[...,1,1]-m[...,1,0]*m[...,0,1]
        energy=np.sum(m*m,axis=(-1,-2))
        w=np.sqrt(np.maximum((energy+np.sqrt(np.maximum(0,energy*energy-4*det*det)))*.5,1e-9))
        return np.stack((w,np.abs(det)/w),axis=-1),det
    s,area=measures(original)

    invalid=(s[...,0].max(axis=0)>stretch)|(s[...,1].min(axis=0)<compress)|(area.min(axis=0)<area_goal)
    if not invalid.any(): continue
    touched=np.unique(f[invalid])
    near=np.any(np.isin(f,touched),axis=1)
    nodes=np.unique(f[near])
    eligible=np.linalg.norm(a[:,nodes]-d[:,nodes],axis=-1).max(axis=0)>.3
    nodes=nodes[eligible]
    movement=a[:,nodes]-d[:,nodes]
    burden=np.linalg.norm(movement,axis=-1).max(axis=0)
    def predict(amount):
        q=d.copy()
        q[:,nodes,:]+=movement*amount[None,:,None]
        return q
    def objective(amount):
        matrix=edge(predict(amount))@base
        sing,dt=measures(matrix)
        return np.r_[((burden/10+.35)*amount), 
                  np.maximum(0,sing[...,0]-stretch).ravel()*38,
                  np.maximum(0,compress-sing[...,1]).ravel()*60,
                  np.maximum(0,area_goal-dt).ravel()*57]
    opt=least_squares(objective,np.full(len(nodes),.05),bounds=(0.,.96),max_nfev=13,ftol=.001).x
    matrix=edge(predict(opt))@base
    sings,ending=measures(matrix)
    print(name,'initial',area.min(),'out',ending.min(),'smax',sings[...,0].max(),'smin',sings[...,1].min(),
            'touched',[(int(i),round(float(w),3)) for i,w in zip(nodes,opt) if w>.009],flush=True)
    out[name]={int(i):float(w) for i,w in zip(nodes,opt) if w>.009}
(root/'local_skin_fast_v022.json').write_text(json.dumps(out,indent=2),encoding='utf8')


