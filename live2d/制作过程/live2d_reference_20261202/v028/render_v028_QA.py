from project_layers import *
plan=json.loads((out.parent/"v027/seam_positions_v027.json").read_text())
test=json.loads((out.parent/"v027/blend_projection_v027.json").read_text())
REAR="skirt_lace_back"
JOIN="join"
mesh[JOIN]={"uv":json.loads((out/"chosen_uv_v028.json").read_text("utf8"))["uv"],"triangles":test["tri"]}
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
rows=report("upright UV seam",lambda z:z)
assert len(rows)==49 and all(n>0 and gaps==0 for _,n,gaps,_ in rows),[(f,g) for f,n,g,_ in rows if g]
overlap=[]
for i,f in enumerate(plan["frames"]):
    _,layers=compose(f)
    a=synth(np.array(test["poses"][i]))[...,3]
    overlap.append([f,*[int(((a>.65)&(layers[k][...,3]>.65)).sum()) for k in ("skirt_lace",REAR)]])
assert min(n for _,n,m in overlap)>10 and min(m for _,n,m in overlap)>10
dst=out/"renders"
src=out.parent/"v027/renders"
def im(folder,i,name="frame"):
    return Image.open(folder/f"{name}_{i:02d}.png").convert("RGBA")
def rgb(frame):
    b=Image.new("RGBA",frame.size,(61,63,66,255));b.alpha_composite(frame)
    return b.convert("RGB")
identical=np.array_equal(np.asarray(im(dst,2)),np.asarray(im(dst,26)))
assert identical,"Loop changed"
delta=[]
for i in range(2,27):
    a,b=np.asarray(im(src,i)),np.asarray(im(dst,i))
    px=np.any(a!=b,axis=-1)
    outside=px.copy();outside[235:400,600:790]=False
    assert not np.any(outside),i
    delta.append([i/2,int(px.sum())])
assert all(n>0 for _,n in delta)
# At the lift apex the visible rear insert uses the existing bounded seam.
# Inspect the low edge of the new alpha cut relative to the old carrier.
a=np.asarray(im(dst,12,"join_only"))[...,3]
test_shape=np.asarray(test["poses"][20])
map_old=raster(JOIN,test_shape,want_map=True)
inside=map_old[...,0]>0.
fy,fx=roi[1],roi[0]
crop=a[fy:roi[3],fx:roi[2]]
cut=inside&(crop<90)&(xy[...,0]>638)&(xy[...,0]<677)&(xy[...,1]>276)&(xy[...,1]<310)
assert cut.any()
render={"whole_half_frame_renders":25,"coverage_samples_on_frames":49,"test_pixels":sum(n for _,n,g,_ in rows),
        "gap_pixels":sum(g for _,n,g,_ in rows),"front_min_overlap_px":min(n for _,n,m in overlap),
        "rear_min_overlap_px":min(m for _,n,m in overlap),"loop_return_identical":identical,
        "alpha_clipped_around_downward_hem":int(cut.sum()),"changed_pixels_per_frame":delta}
(out/"render_v028_QA.json").write_text(json.dumps(render,indent=2),"utf8")
print(json.dumps({k:v for k,v in render.items() if k!="changed_pixels_per_frame"}))

