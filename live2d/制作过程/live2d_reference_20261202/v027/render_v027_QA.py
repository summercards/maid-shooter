from project_layers import *
plan=json.loads((out/"seam_positions_v027.json").read_text())
test=json.loads((out/"blend_projection_v027.json").read_text())
REAR="skirt_lace_back"
JOIN="join"
mesh[JOIN]={"uv":test["uv"],"triangles":test["tri"]}
def synth(points):
    return raster(JOIN,points)
def criterion(i,z):
    f=plan["frames"][i]
    tip=np.array(plan["tip"][i])
    _,lay=compose(f)
    taper=lay["skirt_lace"][...,3]
    thigh=lay["leg_left"][...,3]
    skirt=lay["skirt_front"][...,3]
    real=synth(z)[...,3]
    rear=lay[REAR][...,3]
    where=xy[...,0]
    T=where[0]
    uv_map=raster("skirt_lace",raw["motion"][f"{f:.2f}"]["skirt_lace"],want_map=True)
    opaque=(taper>.52)&(uv_map[...,0]>4)&(uv_map[...,0]<47)
    y0=int(np.floor(tip[1]))
    tested=0
    err=[]
    for y in range(y0-10,y0+14):
        yy=y-roi[1]
        body=np.flatnonzero((thigh[yy]>.56)&(T>tip[0]-9)&(T<tip[0]+55))
        if len(body)==0:continue
        xleg=T[body[0]]
        fr=np.flatnonzero(opaque[yy]&(T>tip[0]-17)&(T<xleg+3))
        if y<y0 and len(fr):
            xl=T[fr[-1]]-0.75
        else:
            u=np.clip((y-y0)/15.,0.,1.)
            xl=(tip[0]+1.0)*(1-u)+(xleg+1.5)*u
        region=(T>=xl)&(T<=xleg+.15)&(skirt[yy]<.65)
        selected=np.flatnonzero(region)
        tested+=len(selected)
        high=np.maximum.reduce([taper[yy],thigh[yy],rear[yy],real[yy]])
        holes=selected[high[selected]<.52]
        err.extend([(float(T[h]),y) for h in holes])
    return tested,err
def report(label,deflate):
    vals=[]
    for i,z in enumerate(test["poses"]):
        # Keep the test on the actual evaluated mesh.
        z=np.asarray(z)
        z2=deflate(z.copy())
        n,err=criterion(i,z2)
        vals.append([plan["frames"][i],n,len(err),err])
    print(label,"worst",max(v[2] for v in vals),"total",sum(v[2] for v in vals),
          [(v[0],v[1],v[2]) for v in vals if v[2]>0])
    return vals
rows=report("final seam",lambda z:z)
assert len(rows)==49
assert all(n>0 and gaps==0 for _,n,gaps,_ in rows),[(f,gaps) for f,_,gaps,_ in rows if gaps]
overlap=[]
for i,f in enumerate(plan["frames"]):
    _,layers=compose(f)
    a=synth(np.array(test["poses"][i]))[...,3]
    n=int(((a>.65)&(layers["skirt_lace"][...,3]>.65)).sum())
    m=int(((a>.65)&(layers[REAR][...,3]>.65)).sum())
    overlap.append([f,n,m])
assert min(n for _,n,m in overlap)>10
assert min(m for _,n,m in overlap)>10
render=out/"renders"
def rgba(i,tag="frame"):
    return np.asarray(Image.open(render/f"{tag}_{i:02d}.png").convert("RGBA"))
assert np.array_equal(rgba(2),rgba(26))
space=[]
for f in range(1,13):
    a=rgba(f*2)
    b=rgba(f*2,"unjoined")
    ds=np.any(a!=b,axis=2)
    y,x=np.nonzero(ds)
    assert ds.any(),f
    assert x.min()>=608 and x.max()<=782 and y.min()>=237 and y.max()<=398,(f,int(x.min()),int(x.max()),int(y.min()),int(y.max()))
    space.append([f,int(ds.sum())])
clip=[]
for i in range(2,26):
    ai=Image.open(render/f"frame_{i:02d}.png").convert("RGBA")
    bg=Image.new("RGBA",ai.size,(60,62,66,255))
    bg.alpha_composite(ai)
    clip.append(bg.convert("RGB").resize((1000,563),Image.Resampling.LANCZOS))
clip[0].save(out/"v027_loop.webp",save_all=True,append_images=clip[1:],duration=[21,21,20]*8,loop=0,quality=86,method=5)
qa={"actual_blender_renders":len(list(render.glob("frame_*.png"))),"integer_frames_checked":len(space),
     "seam_quarter_frame_checks":len(rows),"seam_band_pixels_checked":sum(n for _,n,_,_ in rows),
     "seam_hole_pixels":sum(g for _,_,g,_ in rows),"front_overlap_px_min":min(n for _,n,m in overlap),
     "rear_overlap_px_min":min(m for _,n,m in overlap),"first_return_identical":True,
     "localized_render_only":True,"per_frame_pixels":space}
(out/"render_v027_QA.json").write_text(json.dumps(qa,indent=2),"utf8")
print(json.dumps(qa))

