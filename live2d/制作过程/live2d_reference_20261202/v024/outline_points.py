from plan_projection_v024 import *
for f in (1,5,6,8,9):
    _,l=compose(f)
    print("FRAME",f)
    for y in (242,255,270,280,290,300,310,317,323,329,335,341,350,355,370):
        ranges=[]
        for k in ("skirt_lace_back","skirt_lace","leg_left","skirt_front"):
            xs=np.flatnonzero(l[k][y-roi[1],:150,3]>.5)+roi[0]
            ranges.append((int(xs[0]),int(xs[-1])) if len(xs) else ())
        vis=np.flatnonzero((l["skirt_lace_back"][y-roi[1],:150,3]>.5)&(l["skirt_lace"][y-roi[1],:150,3]<.5)&(l["leg_left"][y-roi[1],:150,3]<.5)&(l["skirt_front"][y-roi[1],:150,3]<.5))+roi[0]
        print(y,*ranges,"visible",int(vis.min()) if len(vis) else None,int(vis.max()) if len(vis) else None)
for k in ("skirt_lace_back","skirt_lace"):
    print(k)
    z=mesh[k]
    for i,(p,uv) in enumerate(zip(z['xy'],z['uv'])):
        if p[0]<740:
            print(i,[round(t,1) for t in p[:2]],[round(t,1) for t in uv],max(z["weights"][i].items(),key=lambda item:item[1])[0])

