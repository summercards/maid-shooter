from project_layers import *
d=out.parent/"v027"
ref=json.loads((d/"blend_projection_v027.json").read_text("utf8"))
fit=json.loads((d/"seam_positions_v027.json").read_text("utf8"))
old=np.array(ref["poses"])[:,:,:2]
frames=np.asarray(fit["frames"])
raw_uv=json.loads((out/"uv_difference_from_disk.json").read_text("utf8"))["live_uv"]["skirt_lace_back_join"][0]
coords={i:[1024*u,1024*(1-v)] for i,(u,v) in raw_uv}
mesh["join"]={"uv":[coords[i] for i in range(10)],"triangles":ref["tri"]}
target_rows={}
target=[] 
requirements=[]
for i,f in enumerate(frames):
    if f<3.75 or f>9.5:
        target.append([])
        requirements.append(0.)
        continue
    p=old[i]
    _,layers=compose(f)
    front=layers["skirt_lace"][...,3]
    blockers=np.maximum.reduce([layers[k][...,3] for k in ("leg_left","pelvis","skirt_front","skirt_edge","skirt_lace_back")])
    patch=raster("join",p)[...,3]
    x0,y0=fit["tip"][i]
    xx,yy=xy[...,0],xy[...,1]
    u=(xx-p[0,0])/(p[1,0]-p[0,0])
    line=p[0,1]+u*(p[1,1]-p[0,1])
    region=(xx>x0+6.5)&(xx<x0+42)&(u>0.08)&(u<.84)&(yy>line-17)&(yy<line+1.1)
    miss=region&(front<.53)&(blockers<.47)&(patch<.51)
    q=[]
    for y,x in zip(*np.nonzero(miss)):
        if front[y-14:y,x].max()>.65 and patch[y+1:y+16,x].max()>.7:
            q.append([int(x+roi[0]),int(y+roi[1])])
    # The three registered boxes supply exact in-context samples.
    if f in (5.,7.,8.):
        q=np.unique(np.vstack((np.asarray(q,int).reshape(-1,2),np.load(out/f"hole_pixels_{int(f)}.npy"))),axis=0).tolist()
    target_rows[str(f)]=q
    target.append(q)
    if len(q)>=2:
        q=np.asarray(q)
        border=np.interp(q[:,0]+.5,p[:2,0],p[:2,1])
        required=max(0.,float((border-(q[:,1]+.5)).max()+1.15))
    else:
        required=0.
    requirements.append(required)
requirements=np.asarray(requirements)
# Pad only around the affected segment for smooth subframe in/out.
decay=(1.,.88,.60,.33,.12)
env=np.array([max(requirements[j]*decay[abs(i-j)] for j in range(max(0,i-4),min(len(frames),i+5)))
              for i in range(len(frames))])
report=[]
for i,f in enumerate(frames):
    if len(target[i]):
        p=old[i].copy()
        v=env[i]
        p[:2,1]-=v
        p[2:4,1]-=v*.5
        a=raster("join",p)[...,3]
        selected=np.asarray(target[i])
        hits=a[selected[:,1]-roi[1],selected[:,0]-roi[0]]
        assert hits.min()>=.64, (f,v,len(hits),hits.min())
        report.append([f,len(selected),round(float(hits.min()),3)])
print("requested lifts",[(float(f),round(float(e),2)) for f,e in zip(frames,env) if e>0])
print("affected samples",len(report),"points",sum(n for _,n,_ in report),"peak lift",env.max())
(out/"upper_stitch_v029.json").write_text(json.dumps({"frames":frames.tolist(),"lift_px":env.tolist(),
            "test_holes":target_rows,"analytic_pass":report},indent=2),"utf8")

