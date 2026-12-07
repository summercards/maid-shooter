from pathlib import Path
from PIL import Image,ImageDraw
import sys,json,hashlib
out=Path(__file__).resolve().parent
root=out.parents[2]
sys.path.insert(0,str(out.parent/"_pydeps"))
import cv2,numpy as np
src={key:np.asarray(Image.open(out/f"{key}_cutout.png").convert("RGBA"),np.float32)/255. for key in ("crown","back","fringe")}
# Landmark fit against the kept master. Front fringe and crown roots overlap.
fits={
    "crown":[984.,76.,35.,127.,.146,.127,-.003],
    "back":[935.,88.,53.,131.,.151,.115,.004],
    "fringe":[1036.,96.,336.,69.,.143,.106,-.005],
}
world={
    "crown":[980,72,1147,172],
    "back":[930,101,1110,218],
    "fringe":[1029,91,1164,236],
}
tile={
    "crown":[486,708,626,847],
    "back":[486,571,652,698],
}
occ=np.array(Image.open(out/"occupied_uv.png"))>0
# Same sampling density as the surrounding head tiles. The atlas gap is
# clear in every original material's UV footprint, including secondary UVs.
w,h=112,116
W,H=w+8,h+8
ii=cv2.integral(occ.astype(np.uint8))
free=ii[H:,W:]-ii[:-H,W:]-ii[H:,:-W]+ii[:-H,:-W]
ys,xs=np.where(free==0)
ok=(xs>=6)&(ys>=8)&(xs+W<1018)&(ys+H<1016)
xs,ys=xs[ok],ys[ok]
assert len(xs)>0
best=np.argmin((xs-193)**2+(ys-32)**2)
left,top=int(xs[best]+4),int(ys[best]+4)
tile["fringe"]=[left,top,left+w,top+h]
assert not occ[top-3:top+h+3,left-3:left+w+3].any()
def source_grid(name,xx,yy):
    x0,y0,sx0,sy0,kx,ky,skew=fits[name]
    if name=="back":
        s=np.linspace(-2,1255,3000)
        to=y0+(s-sy0)*ky+22.*np.clip((640.-s)/(640.-131.),0,1.22)**2
        assert np.all(np.diff(to)>0)
        delta=np.interp(xx,[930,944,957,975,991,1012,1033,1058,1079,1110],
                        [0,5,15,16,13,8,4,5,1,0])
        before=yy.copy()
        for _ in range(8):
            t=np.clip((before-146.)/37.,0.,1.)
            before=yy-delta*t*t*(3.-2.*t)
        sy=np.interp(before,to,s,left=-5,right=1260)
    elif name=="fringe":
        s=np.linspace(-2,1255,3000)
        t=np.clip((s-690.)/495.,0,1)
        to=y0+(s-sy0)*ky+10.5*t*t*(3.-2.*t)
        sy=np.interp(yy,to,s,left=-5,right=1260)
    else:
        sy=(yy-y0)/ky+sy0
    sx=(xx-x0-skew*(sy-sy0))/kx+sx0
    if name=="fringe":
        # Match the original ear tip, leaving the original eye opening clear.
        t=np.clip((sy-590.)/490.,0.,1.)
        bend=12.*t*t*(3.-2.*t)
        for _ in range(4):
            dest=(xx-x0-skew*(sy-sy0)-bend*np.clip((855.-sx)/420.,0.,1.))/kx+sx0
            sx=dest
    return np.stack([sx,sy],axis=-1).astype(np.float32)
def sample(name,screenrect,size):
    x0,y0,x1,y1=screenrect
    w,h=size
    # Start with alpha-premultiplied source pixels to avoid a pale keying halo.
    raw=src[name].copy()
    raw[...,:3]*=raw[...,3:]
    ss=3
    xx,yy=np.meshgrid(x0+(np.arange(w*ss)+.5)*(x1-x0)/(w*ss),y0+(np.arange(h*ss)+.5)*(y1-y0)/(h*ss))
    coords=source_grid(name,xx,yy)
    warped=cv2.remap(raw,coords,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
    warped=cv2.resize(warped,(w,h),interpolation=cv2.INTER_AREA)
    warped[...,:3]/=np.maximum(warped[...,3:],.001)
    warped=np.uint8(np.clip(warped,0,1)*255.+.5)
    warped[warped[...,3]==0]=0
    return warped
base=np.array(Image.open(out/"source_packed.png").convert("RGBA"))
page=base.copy()
allowed=np.zeros(page.shape[:2],bool)
report={}
for name in ("crown","back","fringe"):
    a,b,c,d=tile[name]
    chunk=sample(name,world[name],(c-a,d-b))
    # Retain the whole slot rectangle from the original placement.
    page[b:d,a:c]=chunk
    allowed[b:d,a:c]=True
    alpha=Image.fromarray(chunk[...,3])
    box=alpha.getbbox()
    report[name]={"tile":tile[name],"screen_box":world[name],"alpha_bounds":box,"active_pixels":int((chunk[...,3]>127).sum())}
    assert box and report[name]["active_pixels"]>2500
    Image.fromarray(chunk,"RGBA").save(out/f"atlas_{name}.png")
    print(name,report[name])
assert np.array_equal(page[~allowed],base[~allowed])
f=root/"live2d_reference_atlas_v030.png"
assert not f.exists()
Image.fromarray(page,"RGBA").save(f,optimize=True)
fp=hashlib.sha256(f.read_bytes()).hexdigest()
(o:=out/"hair_fit_manifest.json").write_text(json.dumps({"parts":report,"atlas_sha256":fp,"fit":fits},indent=2),encoding="utf8")



