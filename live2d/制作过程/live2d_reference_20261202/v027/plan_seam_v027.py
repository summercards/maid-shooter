from project_layers import *
KEY="skirt_lace"
REAR="skirt_lace_back"
FRAMES=np.linspace(1,13,49)
def forward_uv(k, pose, uv):
    src=np.asarray(mesh[k]["uv"])
    p=np.asarray(raw["motion"][f"{pose:.2f}"][k])
    for j,i,l in mesh[k]["triangles"]:
        edges=np.stack((src[i]-src[j],src[l]-src[j]),axis=-1)
        if abs(np.linalg.det(edges))<1.e-7:
            continue
        r,s=np.linalg.solve(edges,np.array(uv)-src[j])
        if min(r,s,1-r-s)>=-1.e-6:
            return p[j]+r*(p[i]-p[j])+s*(p[l]-p[j])
    raise RuntimeError(str(uv))
def contour(m,y,lo=617,hi=774):
    vec=m[int(np.clip(np.floor(y)-roi[1],0,m.shape[0]-1))]
    us=np.flatnonzero(vec[lo-roi[0]:hi-roi[0]]>.52)+lo
    if not len(us):
        raise RuntimeError((y,lo,hi))
    return float(us[0]),float(us[-1])
# UV remains inside the opaque, shaded pleats of the existing back lining.
UV=np.array([[542,481],[572,484],[539,497],[571,499],[546,517],[574,519]],float)
def shape(f):
    _,lay=compose(float(f))
    tip=forward_uv(KEY,f,(21,975.3))
    top=forward_uv(KEY,f,(13.8,951.0))
    ytop=tip[1]-min(18.5,max(10.,(tip[1]-top[1])*.78))
    ymid=tip[1]+2.4
    ylow=tip[1]+18.2
    leg=lay["leg_left"][...,3]
    back=lay[REAR][...,3]
    def top_left():
        # Start inside the front panel; interpolate between two opaque UV anchors.
        return float(forward_uv(KEY,f,(16.4,954.7))[0])+1.4
    topL,topR=contour(leg,ytop)
    midL,midR=contour(leg,ymid)
    lowL,lowR=contour(leg,ylow)
    mid_width=midL-tip[0]
    # The exposed seam is a narrow round return. As the front panel closes it,
    # retract most of the viewable edge into the leg.
    mid_left=min(midL+0.5,tip[0]+2.2-max(0.,mid_width-7.)*.48)
    low_left=lowL+2.1
    def right(y,left,extent):
        vec=back[int(y-roi[1])]
        opaque=np.flatnonzero(vec[50:150]>.78)+50+roi[0]
        first=float(opaque[0]) if opaque.size else left+30.
        return max(left+11.,min(extent-7.,max(left+23.,first+12.)))
    return np.array([[top_left(),ytop],[right(ytop,topL,topR),ytop],
        [mid_left,ymid],[right(ymid,midL,midR),ymid],
        [low_left,ylow],[right(ylow,lowL,lowR),ylow]]),tip
positions=[]
tips=[]
for f in FRAMES:
    p,tip=shape(float(f))
    positions.append(p)
    tips.append(tip)
positions=np.array(positions)
# Tuck the upper two anchors underneath the front folds. A wider covered
# overlap prevents the fabric opening between frames 6 and 7.
positions[:,0,1]-=5.
positions[:,1,1]-=11.
positions[:,0,0]-=.55
positions[:,2,0]-=1.55
tips=np.array(tips)
# Smooth quantization from rasterized thigh edges. The small right overlap
# keeps the lower return occluded while the front and rear change angles.
for i in range(1,len(positions)-1):
    positions[i,1::2,0]=.2*positions[i-1,1::2,0]+.6*positions[i,1::2,0]+.2*positions[i+1,1::2,0]
    positions[i,4,0]=.2*positions[i-1,4,0]+.6*positions[i,4,0]+.2*positions[i+1,4,0]
positions[-1]=positions[0]
assert np.all(positions[:,1::2,0]-positions[:,::2,0]>6)
assert np.all(np.diff(positions[:,::2,1],axis=1)>10)
faces=[(0,2,1),(1,2,3),(2,4,3),(3,4,5)]
out_data={"frames":FRAMES.tolist(),"positions":positions.tolist(),"triangles":faces,"uv":UV.tolist(),"tip":tips.tolist()}
(out/"seam_positions_v027.json").write_text(json.dumps(out_data),"utf8")
# Review the integrated rear seam in the production atlas before rigging.
mesh["rear_join_extension"]={"uv":UV,"triangles":faces}
def preview(f):
    i=int(round((f-1)*4))
    _,lay=compose(f)
    lay_new=raster("rear_join_extension",positions[i])
    img=np.full((*xy.shape[:2],3),.235,dtype=np.float32)
    for name,part in lay.items():
        alpha=part[...,3:]
        img=part[...,:3]*alpha+img*(1-alpha)
        if name==REAR:
            alpha=lay_new[...,3:]
            img=lay_new[...,:3]*alpha+img*(1-alpha)
    return Image.fromarray(np.uint8(np.clip(img,0,1)*255+.5))
cw,ch=258,170
canvas=Image.new("RGB",(cw*4,ch*3),(41,43,47))
for i in range(12):
    f=i+1
    x,y=i%4*cw,i//4*ch
    a=preview(f).crop((617-roi[0],247-roi[1],752-roi[0],377-roi[1]))
    a=a.resize((cw-8,ch-22),Image.Resampling.LANCZOS)
    canvas.paste(a,(x+4,y))
    ImageDraw.Draw(canvas).text((x+6,y+ch-18),str(f),fill="white")
canvas.save(out/"seam_geometry_preview.jpg",quality=96)
print({f:positions[(f-1)*4].round(1).tolist() for f in [1,4,5,6,7,8,12]})


