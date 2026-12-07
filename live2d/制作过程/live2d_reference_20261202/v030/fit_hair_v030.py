from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import cv2,numpy as np
box=(917,65,1173,250)
SS=3
W,H=(box[2]-box[0])*SS,(box[3]-box[1])*SS
src={n:np.asarray(Image.open(out/f"{n}_cutout.png").convert("RGBA"),np.float32)/255. for n in ("crown","fringe","back")}
reference=Image.open(out/"before/frame_01.png").convert("RGBA").crop(box).resize((W,H),Image.Resampling.LANCZOS)
head=Image.open(out/"before/face_01.png").convert("RGBA").crop(box).resize((W,H),Image.Resampling.LANCZOS)
bow=Image.open(out/"before/hair_bow_01.png").convert("RGBA").crop(box).resize((W,H),Image.Resampling.LANCZOS)
basefit={
 "crown":[982,75,35,127,.148,.132,0.],
 "back":[935,89,53,131,.154,.115,0.],
 "fringe":[1034,94,336,69,.141,.113,0.],
}
opts={
 "A":basefit,
 "B":dict(basefit,crown=[984,76,35,127,.146,.126,-.003],back=[935,88,53,131,.151,.115,.006],
          fringe=[1036,96,336,69,.139,.106,-.005]),
 "C":dict(basefit,crown=[988,75,35,127,.142,.132,-.005],back=[935,93,53,131,.151,.112,.004],
          fringe=[1040,99,336,69,.133,.104,-.007]),
 "D":dict(basefit,crown=[980,75,35,127,.153,.137,0.],back=[936,90,53,131,.149,.114,.005],
          fringe=[1030,94,336,69,.144,.111,-.008])
}
def placed(name,params):
    x0,y0,sx0,sy0,kx,ky,skew=params
    a=src[name].copy()
    a[...,:3]*=a[...,3:]
    M=np.array([[kx*SS,skew*SS,(x0-box[0]-sx0*kx-sy0*skew)*SS],
                [0,ky*SS,(y0-box[1]-sy0*ky)*SS]],np.float32)
    warp=cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_LANCZOS4,borderMode=cv2.BORDER_CONSTANT)
    warp[...,:3]/=np.maximum(warp[...,3:],.001)
    return Image.fromarray(np.uint8(np.clip(warp,0,1)*255+.5),"RGBA")
def composite(name,config):
    background=Image.new("RGBA",(W,H),(63,65,69,255))
    background.alpha_composite(placed("back",config["back"]))
    background.alpha_composite(head)
    background.alpha_composite(placed("crown",config["crown"]))
    background.alpha_composite(placed("fringe",config["fringe"]))
    background.alpha_composite(bow)
    return background
panel=Image.new("RGB",(3*483,2*375),(35,38,44))
d=ImageDraw.Draw(panel)
for i,n in enumerate(("v029","A","B","C","D")):
    if n=="v029":
        im=Image.new("RGBA",(W,H),(63,65,69,255));im.alpha_composite(reference)
    else:
        im=composite(n,opts[n])
    im.thumbnail((470,336),Image.Resampling.LANCZOS)
    X,Y=i%3*483+5,i//3*375+6
    panel.paste(im.convert("RGB"),(X,Y))
    d.text((X,Y+im.height+7),n,fill="white")
panel.save(out/"head_fit_trials.jpg",quality=96)
(out/"fit_opts.json").write_text(json.dumps(opts,indent=2),"utf8")

