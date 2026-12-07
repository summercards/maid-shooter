from layers23 import *
import hashlib
from PIL import ImageEnhance
project=out.parents[2]
layout=json.loads((out.parent/"v018/live2d_reference_atlas_v018.json").read_text("utf8"))["rectangles"]
def smooth_at(x,center,flat,radius):
    f=np.clip((radius-np.abs(x-center))/(radius-flat),0.,1.)
    return f*f*(3-2*f)
yy,xx=np.mgrid[:1024,:1024].astype(np.float32)
new=atlas.copy()
rear="skirt_lace_back"
rx,ry,ru,rv=layout[rear]["rect"]
white=project/"skirt_parts_v017/white_back.png"
source=Image.open(white).convert("RGBA")
# Rebuild the existing slot from the original clean transparent asset.
panel=np.asarray(source.resize((ru-rx,rv-ry),Image.Resampling.LANCZOS,box=layout[rear]["source_sample_box"]),np.float32).copy()/255
# Shade the far surface so the plane reads behind the white forward ruffle.
# The front and rear folds share the same hue, with less light inside the skirt.
rgb=panel[...,:3]
panel[...,:3]=rgb*np.array([.80,.75,.78])
new[ry:rv,rx:ru]=panel
area=np.s_[857:945,19:87]
weight=(smooth_at(xx[area],43,13,24)*smooth_at(yy[area],898,17,38))
def front_expansion(shift):
    altered=new.copy()
    xa=xx[area]+weight*shift*.83
    ya=yy[area]+weight*shift*.54
    fill=cv2.remap(atlas,xa,ya,cv2.INTER_LINEAR)
    current=altered[area]
    extend=np.clip(fill[...,3]-current[...,3],0,1)
    alpha=current[...,3]+extend
    current[...,:3]=np.divide(current[...,:3]*current[...,3:]+fill[...,:3]*extend[...,None],
                              alpha[...,None],out=current[...,:3].copy(),where=alpha[...,None]>1.e-5)
    current[...,3]=alpha
    return altered
front="skirt_lace"
rp="leg_right"
def changes(f,fit,leg):
    q=raw["motion"][str(f)]
    def transform(pos,fit):
        s,dx,dy=fit
        t=pos.copy()
        t[:,:2]=(pos[:,:2]-np.array([771,196]))*s+np.array([771+dx,196+dy])
        return t
    p=np.array(q[rear])
    u=np.array(mesh[rp]["uv"])
    r=np.array(q[rp])
    if leg:
        for i,t in {1:.22,2:.66,3:1.,4:.91,5:.32}.items():
            r[i,:2]+=(-5.5*t,-.6*t)
            u[i]+= (2.5*t,.15*t)
    return {rear:{"p":transform(p,fit)},rp:{"p":r,"uv":u}}
targets=[("base",(1,0,0),0.,False),("A",(1.34,12,4),4.8,True),
         ("B",(1.34,18,0),6.6,True),("C",(1.4,14,8),7.6,True)]
width,height=xy.shape[1],xy.shape[0]
canvas=Image.new("RGB",(width*4,(height+22)*3),(59,61,65))
for k,(name,fit,exp,leg) in enumerate(targets):
    for j,f in enumerate((1,5,6)):
        if name=="base":
            src=np.array(Image.open(out.parent/("v022/renders_v022/frame_%02d.png"%f)).crop(roi).convert("RGBA"))/255.
            aa=src[...,3:]
            im=src[...,:3]*aa+.235*(1.-aa)
        else:
            _,vis,im=composition(f,changes(f,fit,leg),front_expansion(exp))
        pic=RGB(im)
        x,y=k*width,j*(height+22)
        canvas.paste(pic,(x,y))
        ImageDraw.Draw(canvas).text((x+8,y+height+2),f"{name} | frame {f}",fill="#eeeeee")
canvas.save(out/"fit_preview.jpg",quality=94)

