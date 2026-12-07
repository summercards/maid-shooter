from project_layers import *
import itertools
d=out.parent/"v027"
plan=json.loads((d/"seam_positions_v027.json").read_text())
state=json.loads((d/"blend_projection_v027.json").read_text())
join="join"
rear="skirt_lace_back"
array=np.asarray(state["poses"],np.float32)[:,:,:2]
# Develop the little facing in camera XY from the three consecutive lift poses.
# This keeps the original artwork upright in the exposed portion of the seam.
ref=np.mean(array[[16,20,24]],axis=0)
ref_origin=ref[4].copy()
developed=ref-ref_origin+np.array([80.,80.])
test_basis=np.mean(np.linalg.norm(np.diff(ref[::2],axis=0),axis=-1))
mesh[join]={"triangles":state["tri"],"uv":developed.tolist()}
rqa=[]
vis=[]
stage=[]
for i,frame in enumerate(plan["frames"]):
    _,lod=compose(frame)
    attr=raster(join,array[i],want_map=True)+.5
    have=attr[...,0]>0.
    front,l,outer,back=[lod[k][...,3] for k in ("skirt_lace","leg_left","skirt_front",rear)]
    other=np.maximum.reduce([front,l,outer,lod["pelvis"][...,3],lod["skirt_edge"][...,3]])
    if 4.0<=frame<=8.75:
        vis.extend(attr[(other<.48)&have][::4].tolist())
    tip=np.asarray(plan["tip"][i])
    mapuv=raster("skirt_lace",raw["motion"][f"{frame:.2f}"]["skirt_lace"],want_map=True)
    white=(front>.52)&(mapuv[...,0]>4)&(mapuv[...,0]<47)
    T=xy[0,:,0]
    tip_y=int(np.floor(tip[1]))
    for y in range(tip_y-10,tip_y+14):
        yy=y-roi[1]
        thigh=np.flatnonzero((l[yy]>.56)&(T>tip[0]-9)&(T<tip[0]+55))
        if len(thigh)==0: continue
        xleg=T[thigh[0]]
        fr=np.flatnonzero(white[yy]&(T>tip[0]-17)&(T<xleg+3))
        if y<tip_y and len(fr): inside=T[fr[-1]]-.75
        else:
            t=np.clip((y-tip_y)/15.,0.,1.)
            inside=(tip[0]+1.)*(1.-t)+(xleg+1.5)*t
        region=(T>=inside)&(T<=xleg+.15)&(outer[yy]<.65)
        essential=region&(np.maximum.reduce([front[yy],l[yy],back[yy]])<.52)
        assert np.all(have[yy][essential]),(frame,y)
        rqa.extend(attr[yy][essential].tolist())
    if frame in (4.,5.,6.,7.,8.,9.):
        stage.append((int(frame),lod,array[i]))
need=np.unique(np.round(np.array(rqa),2),axis=0)-80.
visible=np.unique(np.round(np.array(vis),2),axis=0)-80.
stock=np.ascontiguousarray(atlas[421:568,504:710,3])
assert len(need)>100
print("coverage samples",len(need),"exposed samples",len(visible),"reference blade",ref,flush=True)
def xform(coords,c):
    x,y=coords.T
    u0,v0,scale,tilt,ratio=c
    angle=np.radians(tilt)
    cos,sin=np.cos(angle),np.sin(angle)
    return np.stack([u0+scale*(cos*x+sin*y),v0+scale*ratio*(-sin*x+cos*y)],axis=-1)
def alpha(coords,c):
    p=xform(coords,c)-np.array([504.5,421.5])
    return cv2.remap(stock,np.asarray(p,np.float32).reshape(-1,1,2),None,cv2.INTER_LINEAR).ravel()
bounds=developed-80.
pool=[]
for u,v,k,angle,r in itertools.product(range(518,594,2),range(491,558),(.66,.74,.83,.90),(-14,-7,0,7,14),(.94,1.,1.08)):
    c=(u,v,k,angle,r)
    corner=xform(bounds,c)
    if not (corner[:,0].min()>510.5 and corner[:,0].max()<704.5 and corner[:,1].min()>434 and corner[:,1].max()<560.4): continue
    # Most combinations cannot reach the existing hem.
    if corner[:,1].max()<529.:continue
    sampled=alpha(need,c)
    if sampled.min()<.62:continue
    exposed=alpha(visible,c)
    cut_idx=np.flatnonzero(exposed<.55)
    cut=len(cut_idx)
    if not (15<cut<1100):continue
    seam=visible[cut_idx]
    fringe=np.count_nonzero(seam[:,1]<-8)
    # Reward a range of horizontal positions on the lower border, while
    # keeping transparency out of the upper overlap.
    span=float(np.ptp(seam[:,0]))
    cost=abs(k-.735)*75+abs(angle)*.22+abs(r-1.)*70+fringe*6
    score=min(cut,160)*.66+span*1.5-cost
    pool.append((score,cut,span,int(fringe),float(sampled.min()),c))
pool.sort(key=lambda t:-t[0])
print("accepted",len(pool),flush=True)
for c in pool[:22]:print(c)
assert pool
picked=[]
for c in pool:
    cc=c[-1]
    if all(abs(cc[0]-p[-1][0]) + abs(cc[1]-p[-1][1])*1.2 + abs(cc[3]-p[-1][3])*.18>6 for p in picked):
        picked.append(c)
    if len(picked)==7:break
def reveal(params,part,points):
    uv=xform(bounds,params)
    patch=raster(join,points,uv=uv)
    img=np.full((*xy.shape[:2],3),.235,np.float32)
    for name,px in part.items():
        a=px[...,3:]
        img=px[...,:3]*a+img*(1-a)
        if name==rear:
            a=patch[...,3:]
            img=patch[...,:3]*a+img*(1-a)
    return Image.fromarray(np.uint8(np.clip(img,0,1)*255+.5))
w,h=200,175
can=Image.new("RGB",(w*(len(picked)+1),h*3),(39,42,46))
for i,a in enumerate([None]+picked):
    for j,f in enumerate((5,6,7)):
        _,parts,pts=next(e for e in stage if e[0]==f)
        if a:
            im=reveal(a[-1],parts,pts).crop((618-roi[0],245-roi[1],726-roi[0],339-roi[1]))
        else:
            R=Image.open(d/"renders"/f"frame_{2*f:02d}.png").convert("RGBA").crop((618,245,726,339))
            B=Image.new("RGBA",R.size,(61,61,65,255));B.alpha_composite(R)
            im=B.convert("RGB")
        im=im.resize((w-3,h-17),Image.Resampling.LANCZOS)
        x,y=i*w,j*h
        can.paste(im,(x,y))
        ImageDraw.Draw(can).text((x+4,y+h-15),f"{i} · F{f}",fill="white")
can.save(out/"downward_candidates.jpg",quality=96)
(out/"downward_uv_candidates.json").write_text(json.dumps([{"params":a[-1],"uv":xform(bounds,a[-1]).tolist(),"metrics":list(a[:-1])} for a in picked],indent=2),"utf8")

