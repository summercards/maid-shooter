from project_layers import *
import itertools
d=out.parent/"v027"
plan=json.loads((d/"seam_positions_v027.json").read_text())
state=json.loads((d/"blend_projection_v027.json").read_text())
join="join"
rear="skirt_lace_back"
mesh[join]={"triangles":state["tri"],"uv":[[i%2,(i//2)/4] for i in range(10)]}
array=np.array(state["poses"],np.float32)
samples=[]
near=[]
stage=[]
color_samples=[]
points=[]
for i,frame in enumerate(plan["frames"]):
    _,lod=compose(frame)
    attr=raster(join,array[i,:,:2],want_map=True)+.5
    have=attr[...,0]>-.01
    front,l,outer,back=[lod[k][...,3] for k in ("skirt_lace","leg_left","skirt_front",rear)]
    other=np.maximum.reduce([front,l,outer,lod["pelvis"][...,3],lod["skirt_edge"][...,3]])
    exposed=(other<.48)&have
    tip=np.asarray(plan["tip"][i])
    visible=exposed&(attr[...,0]<.32)
    color_samples.extend(attr[visible][::6].tolist())
    # Same forward-hem / thigh band used for v027 acceptance.
    mapuv=raster("skirt_lace",raw["motion"][f"{frame:.2f}"]["skirt_lace"],want_map=True)
    white=(front>.52)&(mapuv[...,0]>4)&(mapuv[...,0]<47)
    T=xy[0,:,0]
    tip_y=int(np.floor(tip[1]))
    pixel=[]
    for y in range(tip_y-10,tip_y+14):
        yy=y-roi[1]
        thigh=np.flatnonzero((l[yy]>.56)&(T>tip[0]-9)&(T<tip[0]+55))
        if len(thigh)==0:continue
        xleg=T[thigh[0]]
        fr=np.flatnonzero(white[yy]&(T>tip[0]-17)&(T<xleg+3))
        if y<tip_y and len(fr):
            inside=T[fr[-1]]-.75
        else:
            t=np.clip((y-tip_y)/15.,0.,1.)
            inside=(tip[0]+1.)*(1.-t)+(xleg+1.5)*t
        region=(T>=inside)&(T<=xleg+.15)&(outer[yy]<.65)
        need=region&(np.maximum.reduce([front[yy],l[yy],back[yy]])<.52)
        assert np.all(have[yy][need]),(frame,y)
        pixel.extend(attr[yy][need].tolist())
    points.append(np.asarray(pixel,np.float32).reshape(-1,2))
    if frame in (4.,5.,6.,7.,8.,9.):
        stage.append((int(frame),lod,array[i,:,:2]))
need=np.round(np.vstack(points),3)
sample=np.round(np.array(color_samples),3)
need=np.unique(need,axis=0)
sample=np.unique(sample,axis=0)
print("essential samples",len(need),"visible samples",len(sample),
      "required s min",need.min(0).tolist(), "visible s min",sample.min(0).tolist(),flush=True)
def remap_xy(coords,a):
    s,t=coords.T
    x,x1,y,y1,h,tilt=a
    return [x+(x1-x)*t+tilt*s,y+(y1-y)*t-h*s]
alpha_crop=np.ascontiguousarray(atlas[424:567,500:712,3])
def remap_alpha(coords,a):
    x,y=remap_xy(coords,a)
    z=np.stack((x-500.5,y-424.5),axis=-1).astype(np.float32).reshape(-1,1,2)
    return cv2.remap(alpha_crop,z,None,cv2.INTER_LINEAR).ravel()
candidates=[]
for x,span in itertools.product(range(523,588,3),[25,28,32,36]):
    x1=x+span
    if min(x,x1)<517 or max(x,x1)>613:continue
    lo=min(x,x1)
    # Approximation of the diagonal curvature of the source hem.
    if lo<530:
        b0=536+(x-527)*.67
        b1=536+(x1-527)*.67
    else:
        b0=min(554,541+(x-534)*.46)
        b1=min(554,541+(x1-534)*.46)
    for lift in range(-5,7):
        for h in (39,44,49,54,59):
            for tilt in (-8,0,9,18):
                a=(x,x1,b0+lift,b1+lift,h,tilt)
                if min(x+tilt,x1+tilt)<518:continue
                chk=remap_alpha(need,a)
                if chk.min()<.55: continue
                values=remap_alpha(sample,a)
                trim=int((values<.48).sum())
                if trim==0:continue
                cuts=np.flatnonzero((values<.62)&(sample[:,0]>.015))
                if not len(cuts):continue
                breadth=len(np.unique(np.floor(sample[cuts,1]*16)))
                trim_score=(min(trim,250)-max(0,trim-250)*.20)+breadth*7
                # Keep representative scale near the existing rear lining.
                balance=abs(h-47)*.75+abs(abs(span)-30)*1.2+abs(tilt-4)*.25
                candidates.append((trim_score-balance,trim,int(breadth),float(chk.min()),a))
candidates.sort(key=lambda row:-row[0])
print("accepted",len(candidates),flush=True)
for c in candidates[:14]:print(c)
(out/"uv_candidates.json").write_text(json.dumps(candidates[:180],indent=2),"utf8")
def vertex_uv(a):
    s=np.array([[i%2,(i//2)/4] for i in range(10)])
    return np.stack(remap_xy(s,a),axis=-1)
def preview(a,lod,z):
    uu=vertex_uv(a)
    patch=raster(join,z,uv=uu)
    q=np.full((*xy.shape[:2],3),.235,dtype=np.float32)
    for name,img in lod.items():
        aa=img[...,3:]
        q=img[...,:3]*aa+q*(1-aa)
        if name==rear:
            aa=patch[...,3:]
            q=patch[...,:3]*aa+q*(1-aa)
    return Image.fromarray(np.uint8(np.clip(q,0,1)*255.+.5))
unique=[]
for c in candidates:
    row=c[-1]
    if all(abs(row[0]-p[-1][0])+abs(row[1]-p[-1][1])+abs(row[2]-p[-1][2])>5 for p in unique):
        unique.append(c)
    if len(unique)==6: break
current=[0,0,0,1,None]
pick=[current]+unique
cw,ch=225,201
board=Image.new("RGB",(cw*len(pick),ch*3),(36,38,42))
for i,c in enumerate(pick):
    for j,fn in enumerate((5,6,7)):
        _,ls,z=next(item for item in stage if item[0]==fn)
        a=c[-1]
        if a is None:
            rendered=Image.open(d/"renders"/f"frame_{fn*2:02d}.png").convert("RGBA")
            pix=Image.new("RGBA",rendered.size,(60,60,60,255))
            pix.alpha_composite(rendered)
            crop=pix.crop((618,245,726,339)).convert("RGB")
        else:
            im=preview(a,ls,z).convert("RGB")
            crop=im.crop((618-roi[0],245-roi[1],726-roi[0],339-roi[1]))
        crop=crop.resize((cw-3,ch-18),Image.Resampling.LANCZOS)
        x,y=i*cw,j*ch
        board.paste(crop,(x,y))
        ImageDraw.Draw(board).text((x+5,y+ch-15),f"{i} | f{fn} {c[1]}",fill="white")
board.save(out/"uv_candidates_preview.jpg",quality=94)
(out/"uv_candidate_picks.json").write_text(json.dumps([a[-1] for a in pick],indent=2),"utf8")


