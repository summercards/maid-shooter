from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
import numpy as np

old=root.parent/"v008/final_renders"
current=root/"renders"
def shot(folder,n):
    return Image.open(folder/f"frame_{n:02}.png").convert("RGBA")
def array(im):
    return np.asarray(im,dtype=np.int16)
first=array(shot(current,1))
seam=np.array_equal(first,array(shot(current,13)))
max_changed=0
stable_box=((487,861,597,904),(1067,870,1165,904))
frames=[]
pixel_delta={}
for f in range(1,14):
    image=shot(current,f)
    frames.append(image)
    sample=array(image)
    for x0,y0,x1,y1 in stable_box:
        max_changed=max(max_changed,int(np.count_nonzero(np.any(
            sample[y0:y1,x0:x1]!=first[y0:y1,x0:x1],axis=2))))
    baseline=array(shot(old,f))
    affected=np.any(sample!=baseline,axis=2)
    by,bx=np.nonzero(affected)
    if bx.size:
        assert bx.min()>600 and bx.max()<985 and by.min()>160 and by.max()<420
    pixel_delta[str(f)]=int(affected.sum())

assert seam and max_changed==0
assert all(pixel_delta[str(f)]==0 for f in (5,6,7))
a=array(shot(old,1))[:,:,3]>=128
b=first[:,:,3]>=128
assert np.array_equal(a,b)

out={"frames":13,"keep_first_silhouette_exact":True,"loop_rgba_equal":bool(seam),
     "shoe_changed_pixels":max_changed,"changed_pixels_vs_v008":pixel_delta,
     "peak_5_6_7_rgba_exact":True}
(root/"render_checks_v009.json").write_text(json.dumps(out,indent=2),encoding="utf8")
print(json.dumps(out))

def plate(image,box,size):
    base=Image.new("RGBA",size,"#354153")
    base.alpha_composite(image.crop(box).resize(size,Image.Resampling.LANCZOS))
    return base.convert("RGB")

board=Image.new("RGB",(1160,375),"#17202d")
d=ImageDraw.Draw(board)
fonts=Path("C:/Windows/Fonts")
bold=ImageFont.truetype(str(fonts/"msyhbd.ttc"),27)
label=ImageFont.truetype(str(fonts/"msyh.ttc"),18)
d.text((23,14),"同一张内搭贴图 · 循环逐帧",font=bold,fill="#edf3fc")
for i,n in enumerate((1,3,4,6,9)):
    x=20+i*226
    board.paste(plate(frames[n-1],(625,170,969,480),(216,250//1)),(x,74))
    d.text((x,338),f"第 {n} 帧",font=label,fill="#e3ecf9")
board.save(root/"single_atlas_sequence_v009.png",optimize=True)

views=[plate(im,(471,56,1415,920),(633,579)) for im in frames[:12]]
views[0].save(root/"rear_fire_v009.webp",save_all=True,append_images=views[1:],duration=[42,42,41]*4,
              loop=0,quality=90,method=5)
