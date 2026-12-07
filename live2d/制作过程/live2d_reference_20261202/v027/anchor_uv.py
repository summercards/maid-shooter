from project_layers import *
def forward_uv(k, pose, uv):
    src=np.asarray(mesh[k]["uv"])
    p=np.asarray(raw["motion"][f"{pose:.2f}"][k])
    for tri in mesh[k]["triangles"]:
        j,i,l=tri
        u,v=src[i]-src[j],src[l]-src[j]
        if abs(np.linalg.det(np.stack((u,v),axis=-1)))<1e-7: continue
        r,s=(uv-src[j])@np.linalg.inv(np.stack((u,v),axis=-1)).T
        if min(r,s,1-r-s)>=-1.e-5:
            return tuple(p[j]+r*(p[i]-p[j])+s*(p[l]-p[j]))
    raise ValueError(uv)
for f in range(1,13):
    point=forward_uv("skirt_lace",f,np.array((21,975.3)))
    _,parts=compose(f)
    print(f, tuple(round(a,1) for a in point),end=" ")
    x,y=point
    l=parts["leg_left"][...,3]
    for u in (-12,-3,7,16,22):
        yy=int(y+u-roi[1])
        vals=np.flatnonzero(l[yy,:120]>.65)+roi[0]
        print((int(y+u),int(vals.min()) if len(vals) else None),end=" ")
    print()

