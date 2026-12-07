from project_layers import *
base=out.parent/"v027"
state=json.loads((base/"blend_projection_v027.json").read_text("utf8"))
raw_uv=json.loads((out/"uv_difference_from_disk.json").read_text("utf8"))["live_uv"]["skirt_lace_back_join"][0]
packed={i:[1024*u,1024*(1-v)] for i,(u,v) in raw_uv}
mesh["join"]={"uv":[packed[i] for i in range(len(packed))],"triangles":state["tri"]}
positions=np.asarray(state["poses"])[:,:,:2]
matches=json.loads((out/"registered_marks.json").read_text("utf8"))
for f,b in matches.items():
    fn=int(f)
    pos=positions[4*(fn-1)]
    _,l=compose(fn)
    surf=raster("join",pos)
    a=l["skirt_lace"][...,3]
    leg=l["leg_left"][...,3]
    body=np.maximum.reduce([leg,l["pelvis"][...,3],l["skirt_front"][...,3],l["skirt_lace_back"][...,3]])
    x0,y0,x1,y1=b["box"]
    r=np.s_[y0-roi[1]:y1+1-roi[1],x0-roi[0]:x1+1-roi[0]]
    pix=((a<.52)&(body<.52)&(surf[...,3]<.54))[r]
    # Keep the holes within the enclosed column between front cloth and the insert.
    window=[]
    for y,x in zip(*np.nonzero(pix)):
        X=x+x0-roi[0]
        Y=y+y0-roi[1]
        lower=surf[Y+1:Y+13,X,3].max()
        upper=a[Y-10:Y,X].max()
        is_side=x+x0>a.shape[1]*0
        if (lower>.65 and upper>.65
                and body[Y,X]<.38 and max(l["skirt_front"][Y,X,3],l["skirt_edge"][Y,X,3])<.35):
            window.append([x+x0,y+y0])
    print("frame",f,"upper ends",pos[:4].round(2).tolist(),"holes",len(window),window[:125])
    np.save(out/f"hole_pixels_{f}.npy",np.asarray(window,dtype=np.int32).reshape(-1,2))
    bkg=Image.open(out.parent/"v028/renders"/f"frame_{2*fn:02d}.png").convert("RGBA")
    custom=out/"before"/f"frame_{fn:02d}.png"
    if custom.exists():
        bkg=Image.open(custom).convert("RGBA")
    c=Image.new("RGBA",bkg.size,(61,64,67,255));c.alpha_composite(bkg)
    box=(x0-12,y0-8,x1+12,y1+10)
    z=5
    pic=c.crop(box).resize(((box[2]-box[0])*z,(box[3]-box[1])*z),Image.Resampling.NEAREST)
    draw=ImageDraw.Draw(pic)
    for x,y in window:
        k=(x-box[0])*z,(y-box[1])*z
        draw.point((k[0]+2,k[1]+2),fill="#72f3ab")
    for j in range(2):
        ref=[tuple((p-np.array(box[:2]))*z) for p in pos[j*2:j*2+2]]
        draw.line(ref,fill=("#66eaff" if j==0 else "#e7adff"),width=1)
    pic.convert("RGB").save(out/f"fit_trace_{f}.jpg",quality=95)


