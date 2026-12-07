"""Redraw the four fabric sheets on clean, individually shaped alpha mattes."""
from pathlib import Path
from shutil import copyfile
import hashlib,json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
from PIL import Image
import cv2
import numpy as np

root0=root.parent/"v013"
base=root0/"source"
doc=json.loads((base/"layers.json").read_text("utf8"))
rows={q["id"]:q for q in doc["layers"]}
shape=json.loads((root/"screen_uv_anchors.json").read_text("utf8"))
out=root/"source"
out.mkdir(exist_ok=True)
names=("skirt_front","skirt_back","skirt_lace","skirt_lace_back")
report={}
def read(p):return np.array(Image.open(p).convert("RGBA"))
def hash_of(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def s(x,a,b):
    u=np.clip((x-a)/(b-a),0,1)
    return u*u*(3-2*u)
def grid(key):
    x,y,x1,y1=rows[key]["bbox"]
    return np.mgrid[y:y1,x:x1]
def smoothline(stops,at):
    q=np.array(stops,float)
    fit=PchipInterpolator(q[:,0],q[:,1])
    return fit(np.clip(at,q[0,0],q[-1,0]))

def authoring_support(name):
    part=shape[name+"_01"]
    l,t,r,b=part["bbox"]
    raw=np.zeros((b-t,r-l),np.uint8)
    ring=np.array(part["uv"])-[l,t]
    for f in part["tris"]:
        cv2.fillConvexPoly(raw,np.rint(ring[f]*16).astype(np.int32),255,shift=4)
    return raw

def radius(r):
    p=np.arange(-r,r+1)
    return p[:,None]**2+p[None,:]**2<=r*r+.2
def keep_largest(a):
    tags,n=ndi.label(a)
    c=np.bincount(tags.ravel());c[0]=0
    return tags==np.argmax(c)
def cleaned_mask(name,current):
    before=current[:,:,3]
    a=before>=108
    # Use one broad cloth sheet per side. Local closings join matte breaks
    # and eliminate hairline torn tips while preserving the hem rhythm.
    h=ndi.binary_fill_holes(a)&~a
    label,_=ndi.label(h)
    size=np.bincount(label.ravel())
    a|=h&(size[label]<=96)
    middle=ndi.binary_closing(a,structure=radius(3 if "lace" in name else 2))
    b=ndi.binary_opening(middle,structure=radius(2))
    Y,X=grid(name)
    if name=="skirt_lace":
        # Rounded lower end of the far-left facing in the exact user ROI.
        edge=smoothline([(265,626),(282,631),(300,636),(311,642),(320,649),(330,661),(344,681),(358,693)],Y)
        b &= (X>=edge)|(X>=706)
        rght=smoothline([(340,951),(354,946),(366,943),(375,945),(387,945)],Y)
        b &= (Y<340)|(X<rght)
    elif name=="skirt_lace_back":
        # A dense shaded hanging panel replaces the two fragile threads at
        # the end. The broad left fold lies behind the thigh and red pleats.
        edge=smoothline([(286,646),(301,650),(313,656),(321,665),(331,691)],Y)
        b &= (X>edge)|(X>=720)|(Y<286)
        b &= (Y<333)|(X<920)
    elif name=="skirt_front":
        rght=smoothline([(345,958),(364,954),(382,954),(397,954),(410,953),(421,946)],Y)
        b &= (Y<346)|(X<=rght)
    elif name=="skirt_back":
        b=ndi.binary_closing(b,structure=radius(3))
    else:
        raise ValueError(name)
    b&=authoring_support(name)>20
    b=keep_largest(b)
    # Smooth subpixel opacity of the re-inked outline from its signed
    # distance. Interiors are fully opaque and not a washed paper mask.
    signed=ndi.distance_transform_edt(b)-ndi.distance_transform_edt(~b)
    soft=ndi.gaussian_filter((signed>.0).astype(float),.63)
    opacity=np.rint(np.clip((soft-.06)/.88,0,1)*255).astype(np.uint8)
    assert ndi.label(opacity>=128)[1]==1, name
    return opacity

def limits(a):
    yy,xx=np.nonzero(a)
    x=np.unique(xx)
    high=[yy[xx==i].min() for i in x]
    low=[yy[xx==i].max() for i in x]
    q=np.arange(a.shape[1])
    return x,np.interp(q,x,high),np.interp(q,x,low)

def redraw(name,base_rgba,new_alpha):
    raw=root/"image2"/f"{name}_raw.png"
    donor=read(raw)
    rr,gg,bb=donor[:,:,:3].astype(np.int16).transpose(2,0,1)
    model_mask=(donor[:,:,3]>190)&~((gg>rr+20)&(bb>rr+22))
    model_mask=ndi.binary_fill_holes(keep_largest(model_mask))
    inside=ndi.binary_erosion(model_mask,iterations=3)
    if inside.sum()<34000:raise RuntimeError(f"Missing garment reply: {name}")
    cal=np.asarray(donor[:,:,:3])
    yi,xi=ndi.distance_transform_edt(~inside,return_indices=True,return_distances=False)
    safe=cal[yi,xi]
    ux,v0,v1=limits(model_mask)
    tx,t0,t1=limits(new_alpha>=128)
    yy,xx=np.mgrid[:new_alpha.shape[0],:new_alpha.shape[1]]
    X=2+ux[0]+(ux[-1]-ux[0]-4)*np.clip((xx-tx[0])/max(1,tx[-1]-tx[0]),0,1)
    V0=np.interp(X,np.arange(len(v0)),v0)+3
    V1=np.interp(X,np.arange(len(v1)),v1)-3
    p=np.clip((yy-t0)/np.maximum(9,t1-t0),0,1)
    Y=V0+np.maximum(1,V1-V0)*p
    mapped=np.stack([ndi.map_coordinates(safe[:,:,i],[Y,X],order=1,mode="nearest") for i in range(3)],axis=2).astype(float)
    fg=new_alpha>=240
    palette=base_rgba[:,:,3]>=230
    goal=np.median(base_rgba[palette,:3],axis=0)
    delta=goal-np.median(mapped[fg],axis=0)
    mapped+=np.clip(delta,-37,37)*.84
    if name=="skirt_lace_back":
        mapped*=.89
        mapped[:,:,0]*=.965
    if name=="skirt_back":
        mapped*=.89+.07*(1-p[:,:,None])
    if name=="skirt_front":
        y,x=grid(name)
        inside_turn=s(x,920,958)*s(y,321,397)
        mapped*=1-.12*inside_turn[:,:,None]
    color=np.rint(np.clip(mapped,0,255)).astype(np.uint8)
    report[name]={"model":"gpt-image-2","donor_sha256":hash_of(raw),
                  "alpha_pixels_changed":int(np.count_nonzero(base_rgba[:,:,3]!=new_alpha)),
                  "opaque_sheet_count":1,"raw_art_pixels":int(inside.sum())}
    return np.dstack((color,new_alpha))

registration=json.loads((root.parent/"v012/registration.json").read_text("utf8"))
registered_source=cv2.warpAffine(
    np.array(Image.open(registration["source_file"]).convert("RGB")),
    np.array(registration["matrix"]),(1672,941),flags=cv2.INTER_LINEAR,
    borderMode=cv2.BORDER_REPLICATE)
def clean_root(pixels):
    y,x=grid("leg_right")
    # The cut follows the unobstructed source limb and sits inside the
    # underwear seam. Outside the repaired root, color and alpha stay exact.
    inner=smoothline([(239,833),(248,826),(258,808),(273,794),(287,786),
                      (302,787),(311,790),(320,796),(330,801),(345,807),
                      (360,811),(376,819),(392,827),(405,836),(422,848)],y)
    outer=smoothline([(229,898),(245,906),(259,905),(274,911),(290,916),
                      (307,916),(319,920),(333,925),(350,933),(369,939),
                      (390,947),(416,956),(427,962)],y)
    upper=smoothline([(785,300),(798,280),(813,268),(829,260),(849,254),
                      (868,253),(886,254),(902,260),(910,271),(917,288)],x)
    side_trim=(1-s(x,inner-.55,inner+.7))
    side_trim=np.maximum(side_trim,s(x,outer-.55,outer+.7))
    top_trim=(1-s(y,upper-.7,upper+.6))*(1-s(y,276,304))
    trim=np.maximum(side_trim,top_trim)
    strength=1-s(y,405,430)
    before=pixels.copy()
    confidence=s(y,287,302)*(1-s(y,331,355))
    # Recover the original skin in the narrow source gap next to old cloth.
    join=confidence*s(x,902,912)*(1-s(x,outer-1,outer+.3))
    alpha=np.maximum(before[:,:,3],255*join)
    pixels[:,:,3]=np.rint(alpha*(1-strength*trim)).astype(np.uint8)
    rim=np.maximum(s(x,outer-20,outer-5)*(1-s(y,343,378)),
                   (1-s(x,inner+2,inner+9))*s(y,317,336)*(1-s(y,391,427)))
    rim=np.maximum(rim,(1-s(y,upper+1,upper+8))*(1-s(y,275,302)))
    sample_x=np.minimum(np.maximum(x,inner+2.8),np.maximum(inner+2.8,outer-4.5))
    sample_y=np.maximum(y,upper+3)
    donor=np.stack([ndi.map_coordinates(registered_source[:,:,i],[sample_y,sample_x],
                    order=1,mode="nearest") for i in range(3)],axis=-1)
    amount=(np.maximum(rim,join)*(pixels[:,:,3]>0))[:,:,None]
    pixels[:,:,:3]=np.rint(before[:,:,:3]*(1-amount)+donor*amount).astype(np.uint8)
    solid=pixels[:,:,3]>=130
    core=keep_largest(solid)
    scraps=(y<425)&(pixels[:,:,3]>0)&(ndi.distance_transform_edt(~core)>2.3)
    pixels[scraps,3]=0
    assert np.array_equal(before[y>=430],pixels[y>=430])
    assert np.any(before[:,:,3]!=pixels[:,:,3])
    return {"removed_root_texels":int(np.count_nonzero(before[:,:,3]>pixels[:,:,3])),
            "restored_skin_texels":int(np.count_nonzero((before[:,:,:3]!=pixels[:,:,:3]).any(axis=2))),
            "detached_texels_removed":int(scraps.sum())}

for row in doc["layers"]:
    n=row["id"]
    if n in names:
        before=read(base/row["file"])
        new=redraw(n,before,cleaned_mask(n,before))
        if n=="skirt_front":front_art=new
        row["file"]=f"{n}_v014.png"
        Image.fromarray(new).save(out/row["file"])
        row["model"]="gpt-image-2"
        row["v014_texture"]=True
    elif n=="skirt_edge":
        prev=read(base/row["file"])
        y,x=grid(n)
        # The binding stays aligned to the returned red hem, and ends at a
        # rounded fold above its lowest extension.
        last=smoothline([(335,950),(349,951),(361,947),(373,941),(384,936)],y)
        prev[:,:,3]=np.rint(prev[:,:,3]*(1-s(y,337,355)*s(x,last-1,last+2))).astype(np.uint8)
        muted=s(y,338,377)*s(x,919,949)
        prev[:,:,:3]=np.rint(prev[:,:,:3]*(1-.10*muted[:,:,None])).astype(np.uint8)
        row["file"]="skirt_binding_v014.png"
        Image.fromarray(prev).save(out/row["file"])
        row["v014_texture"]=True
    elif n=="leg_right":
        result={}
        for key,kind,sha in (("file","base","texture_sha256"),("v010_lift_alpha","lift","v010_lift_alpha_sha256")):
            before=read(base/row[key])
            result[kind]=clean_root(before)
            row[key]=f"leg_right_v014_{kind}.png"
            Image.fromarray(before).save(out/row[key])
            row[sha]=hash_of(out/row[key])
        report[n]=result
        row["v014_texture"]=True
    else:
        copyfile(base/row["file"],out/row["file"])
        if n=="leg_left":copyfile(base/row["v010_lift_alpha"],out/row["v010_lift_alpha"])
    row["texture_sha256"]=hash_of(out/row["file"])
doc["texture_treatment"]="V014 four independently redrawn fabric shells, front and back alpha/edge moulding, and stray garment pixels removed from right thigh root."
target=out/"layers.json"
target.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
(root/"art_stats_v014.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps({"manifest_sha256":hash_of(target),"layers":report}))
