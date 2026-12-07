from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import sys,json
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np
renders=out/"renders"
versions=["v023","v024","v025"]
bg=(60,62,66,255)
font=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",17)
head=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",20)
def load(dir,f,stem="frame"):
    return Image.open(dir/(f"{stem}_{f:02d}.png")).convert("RGBA")
def composite(a):
    b=Image.new("RGBA",a.size,bg)
    b.alpha_composite(a)
    return b.convert("RGB")
width,col_height=397,247
canvas=Image.new("RGB",(3*width,2*col_height+43),(32,34,39))
d=ImageDraw.Draw(canvas)
d.text((10,8),"恢复 v023 白色前衬 · Blender 实渲",font=head,fill="#f4f6f8")
for j,f in enumerate((1,6)):
    for i,v in enumerate(versions):
        pic=composite(load(out.parent/v/"renders",f).crop((601,170,987,411)))
        x,y=i*width+6,j*col_height+39
        pic.thumbnail((width-12,col_height-33),Image.Resampling.LANCZOS)
        canvas.paste(pic,(x,y))
        d.text((x,y+pic.height+4),f"{v} · 第 {f} 帧",font=font,fill="#dce0e6")
canvas.save(out/"v025_rear_lining_comparison.png",optimize=True)
seq=[composite(load(renders,f).resize((1000,563),Image.Resampling.LANCZOS)) for f in range(1,13)]
seq[0].save(out/"v025_loop.webp",save_all=True,append_images=seq[1:],duration=[42,41]*6,loop=0,quality=86,method=5)
def array(f,stem="frame",directory=renders):
    return np.asarray(load(directory,f,stem))
assert np.array_equal(array(1),array(13))
record={}
for f in range(1,13):
    now=array(f)
    previous=array(f,directory=out.parent/"v024/renders")
    changed=np.max(np.abs(now.astype(int)-previous.astype(int)),axis=-1)>0
    outside=changed.copy()
    outside[212:377,594:780]=False
    if outside.any():
        yy,xx=np.nonzero(outside)
        raise RuntimeError((f,int(outside.sum()),int(xx.min()),int(xx.max()),int(yy.min()),int(yy.max())))
    remove=array(f,"without_rear")
    visible=np.max(np.abs(now.astype(int)-remove.astype(int)),axis=-1)>3
    side=int(visible[246:350,594:668].sum())
    inside=int(visible[343:382,750:833].sum())
    assert side==0 and inside>450,(f,side,inside)
    record[f]={"rear_pixels_in_left_marked_area":side,"rear_pixels_between_legs":inside,"outside_left_skirt_pixels_changed":0}
(out/"render_qa_v025.json").write_text(json.dumps(record,indent=2),"utf8")
print(json.dumps(record))


