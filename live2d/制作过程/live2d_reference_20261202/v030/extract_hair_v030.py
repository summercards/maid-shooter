from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json,hashlib,shutil
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import cv2, numpy as np
from scipy.ndimage import distance_transform_edt
desk=Path(r"C:/Users/zhuangmenghong/Desktop/新建文件夹")
raw=out/"原始发片";raw.mkdir(exist_ok=True)
sources={"crown":"6a9996e0-0533-4b09-8672-83843e48174a",
         "fringe":"4008b3a3-9740-499e-beca-fe4b95873240",
         "back":"60935d70-fb31-40dc-b900-ed85f10adf02"}
names={"crown":"02_头顶","fringe":"03_刘海耳侧","back":"04_后发"}
def remove_white(image):
    rgb=np.asarray(image.convert("RGB"),dtype=np.float32)
    R,G,B=rgb.transpose(2,0,1)
    diff=np.maximum(R-G,R-B)
    darkness=255-np.min(rgb,axis=-1)
    definite=(diff>10)|((diff>4)&(darkness>32))
    n,labels,st,_=cv2.connectedComponentsWithStats(np.uint8(definite),8)
    solid=definite & (st[labels,cv2.CC_STAT_AREA]>=18)
    n,lab,st,_=cv2.connectedComponentsWithStats(np.uint8(~solid),8)
    area=st[:,cv2.CC_STAT_AREA]
    avg=np.bincount(lab.ravel(),weights=diff.ravel(),minlength=n)/np.maximum(1,area)
    enclosed=((area<=70)|((area<=3100)&(avg>3.5))|((area<=7200)&(avg>=5.35)))
    enclosed[0]=False
    filled=enclosed[lab]
    opaque=solid|filled
    distances,inds=distance_transform_edt(~opaque,return_indices=True)
    nearest=rgb[inds[0],inds[1]]
    key_base=np.array([252.,252.,253.],np.float32)
    tint=nearest-key_base
    alpha=(np.maximum(diff-1.9,0.)/np.maximum(np.maximum(nearest[...,0]-nearest[...,1],nearest[...,0]-nearest[...,2])-1.9,5.3))
    alpha=np.clip(alpha,0.,1.)
    alpha*=np.clip((2.8-distances)/1.8,0.,1.)
    alpha[opaque]=1.
    restored=np.clip((rgb-key_base*(1-alpha[...,None]))/np.maximum(alpha[...,None],.035),0,255)
    restored[alpha<.055]=0
    arr=np.dstack([restored,alpha*255]).round().astype(np.uint8)
    out_image=Image.fromarray(arr,"RGBA")
    return out_image
for key,uid in sources.items():
    p=desk/f"{uid}.png"
    source=raw/f"{names[key]}_原图.png"
    if not source.exists():
        shutil.copy2(p,source)
    assert hashlib.sha256(source.read_bytes()).digest()==hashlib.sha256(p.read_bytes()).digest()
    art=remove_white(Image.open(source))
    art.save(out/f"{key}_cutout.png",optimize=True)
    print(key,art.getchannel("A").getbbox(),int(np.count_nonzero(np.asarray(art)[...,3]>127)))
atlas=Image.open(out/"source_packed.png").convert("RGBA")
info=json.loads((out/"hair_geometry.json").read_text("utf8"))
for key in ("hair_front","hair_back","hair_bow","face"):
    v=[x[1] for x in info[key]["uv"]]
    box=tuple(int(func(t[a] for t in v))+q for func,a,q in ((min,0,-2),(min,1,-2),(max,0,3),(max,1,3)))
    crop=atlas.crop(box)
    crop.save(out/f"{key}_old.png")
old=Image.open(out.parent/"v029/renders/f_02.png").convert("RGBA")
b=Image.new("RGBA",(800,760),(63,66,70,255))
d=ImageDraw.Draw(b)
def panel(im,xy,size,title):
    a=im.convert("RGBA")
    a.thumbnail(size,Image.Resampling.LANCZOS)
    b.alpha_composite(a,xy)
    d.text((xy[0]+2,xy[1]+a.height+4),title,fill="white")
panel(old.crop((915,64,1170,262)).resize((380,294)),(8,8),(380,294),"Blender v029, frame 1")
panel(Image.open(out/"hair_front_old.png").resize((175,173)),(421,12),(175,173),"old front")
panel(Image.open(out/"hair_back_old.png").resize((195,150)),(605,12),(188,170),"old back")
for i,name in enumerate(("crown","fringe","back")):
    a=Image.open(out/f"{name}_cutout.png")
    panel(a.crop(a.getbbox()),(i*262+6,345),(252,315),name)
b.convert("RGB").save(out/"inputs.jpg",quality=95)

