from pathlib import Path
import json
import numpy as np
from PIL import Image
from scipy import ndimage

root=Path(__file__).resolve().parent
projection=json.loads((root/'project_screen_v017.json').read_text('utf8'))['triangles']['1']
raw_guides=json.loads((root/'original_fold_guides.json').read_text('utf8'))

def ease(x,left,right):
    x=np.clip((x-left)/(right-left),0.,1.)
    return x*x*(3-2*x)

def screen_mapping(key,rect):
    x0,y0,x1,y1=rect
    X=np.full((y1-y0,x1-x0),np.nan,dtype=np.float32)
    Y=X.copy()
    shape=projection[key]
    for tr in shape['tri']:
        tex=np.array(tr['uv'])-[x0,y0]
        screen=np.array([shape['p'][i] for i in tr['v']])
        l,t=np.maximum(np.floor(tex.min(axis=0)).astype(int),0)
        r,b=np.minimum(np.ceil(tex.max(axis=0)).astype(int)+1,[x1-x0,y1-y0])
        if b<=t or r<=l:
            continue
        U=np.vstack((tex.T,np.ones(3)))
        if abs(np.linalg.det(U))<1e-7:
            continue
        y,x=np.mgrid[t:b,l:r]
        affine=np.vstack((x.ravel()+.5,y.ravel()+.5,np.ones(x.size)))
        bary=np.linalg.solve(U,affine)
        ok=(bary.min(axis=0)>=-1e-5).reshape(x.shape)
        sx,sy=(screen.T@bary).reshape(2,*x.shape)
        X[t:b,l:r][ok]=sx[ok]
        Y[t:b,l:r][ok]=sy[ok]
    return X,Y

def trace_profile(points):
    result=np.full(1672,-1000.)
    for a,b in zip(points,points[1:]):
        now=np.array(a)
        end=np.array(b)
        n=max(10,abs(a[0]-b[0])*5)
        line=now+np.linspace(0.,1,n)[:,None]*(end-now)
        x=np.rint(line[:,0]).astype(int)
        np.maximum.at(result,x,line[:,1])
    ok=np.flatnonzero(result>0)
    return np.interp(np.arange(1672),ok,result[ok])

def actual_profile(name):
    img=np.array(Image.open(root/'renders_original'/f'{name}_01.png').convert('RGBA'))
    ys,xs=np.nonzero(img[:,:,3]>=128)
    values=np.full(1672,-1000.)
    np.maximum.at(values,xs,ys)
    real=np.flatnonzero(values>0)
    return np.interp(np.arange(1672),real,values[real])

def restore_endpoint_profile(key,rect,target):
    if key not in raw_guides:
        return target, None
    sx,sy=screen_mapping(key,rect)
    x=np.nan_to_num(sx,nan=0.)
    y=np.nan_to_num(sy,nan=-9999.)
    base=ndimage.gaussian_filter1d(actual_profile(key),.66)
    ref=ndimage.gaussian_filter1d(trace_profile(raw_guides[key]['path']),.72)
    columns=np.arange(len(base))
    left=ease(columns,666,692)
    right=1.-ease(columns,928,947)
    if key=='skirt_front':
        ratio=.69*left*right
        lower,upper=-16,3.2
    else:
        ratio=.81*left*right
        lower,upper=-18,4.5
    delta=np.clip((ref-base)*ratio,lower,upper)
    start=np.interp(x,columns,base)
    limit=np.interp(x,columns,base+delta)
    change=np.interp(x,columns,delta)
    # The 0.5 offset accounts for pixel-center versus sampled integer profiles.
    lip=(1.-ease(y-limit-.46,-.64,.64))*255
    cur=target.astype(float)
    narrow=(np.isfinite(sx))&(y>=np.minimum(start,limit)-3.0)&(np.abs(change)>.45)
    dist=ndimage.distance_transform_edt(target<104)
    cut=narrow&(change<-.45)
    add=narrow&(change>.45)&(dist<=2.65)&(y<=limit+1)
    cur[cut]=np.minimum(cur[cut],lip[cut])
    cur[add]=np.maximum(cur[add],lip[add])
    out=np.rint(np.clip(cur,0,255)).astype(np.uint8)
    all_parts,_=ndimage.label(out>=115)
    mass=np.bincount(all_parts.ravel())
    mass[0]=0
    main=all_parts==mass.argmax()
    safe=ndimage.distance_transform_edt(~main)
    out[(safe>1.65)&(out>0)]=0
    changes=np.count_nonzero(target!=out)
    coverage=((target>=128)&(out>=128)).sum()/((target>=128)|(out>=128)).sum()
    assert coverage>.86,(key,coverage)
    return out,{"touched_texels":int(changes),"target_vs_base_iou":round(float(coverage),6),
                "median_shift_right_region_px":round(float(np.median(delta[830:937])),3)}

