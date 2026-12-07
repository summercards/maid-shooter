from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json
out=Path(__file__).resolve().parent
sys.path.insert(0,str(out.parent/"_pydeps"))
import numpy as np
base=out.parent/"v025/renders"
new=out/"renders"
def load(dir,f,stem="frame"):
    return Image.open(dir/(f"{stem}_{f:02d}.png")).convert("RGBA")
def rgba(f,dir=new,stem="frame"):
    return np.asarray(load(dir,f,stem))
def blend(im):
    background=Image.new("RGBA",im.size,(60,61,63,255))
    background.alpha_composite(im)
    return background.convert("RGB")
frame=6
guide=json.loads((out/"annotation_registered.json").read_text())["mark"]
width,height=377,235
crop=(613,224,753,314)
canvas=Image.new("RGB",(3*width,2*(height+26)+46),(30,32,36))
draw=ImageDraw.Draw(canvas)
font=ImageFont.truetype(r"C:/Windows/Fonts/msyh.ttc",17)
draw.text((12,9),"白色后衬搭口 · Blender 实渲关键帧",font=font,fill="white")
for j,(folder,label) in enumerate(((base,"v025"),(new,"v026"))):
    for i,f in enumerate((5,6,7)):
        x,y=i*width+6,38+j*(height+26)
        pic=blend(load(folder,f).crop(crop))
        pic=pic.resize((width-12,height),Image.Resampling.LANCZOS)
        canvas.paste(pic,(x,y))
        draw.text((x,y+height+3),f"{label} · 第 {f} 帧",font=font,fill="#dbe0e8")
canvas.save(out/"v026_seam_comparison.png",optimize=True)
start,end=rgba(1),rgba(13)
assert np.array_equal(start,end)
change=[]
for f in range(1,13):
    a=rgba(f)
    b=rgba(f,base)
    diff=np.any(a!=b,axis=-1)
    rows,cols=np.nonzero(diff)
    bounds=[int(cols.min()),int(rows.min()),int(cols.max()),int(rows.max())] if len(rows) else []
    change.append([f,int(diff.sum()),bounds])
print("Changes",change)
marked=np.array(guide)
x=np.rint(marked[:,0]+4).astype(int)
y=np.rint(marked[:,1]-3).astype(int)
a=rgba(6)
without=rgba(6,stem="without_rear")
old=rgba(6,base)
visible=np.max(np.abs(a.astype(int)-without.astype(int)),axis=2)>3
section=(np.max(np.abs(old[y,x,:3].astype(int)-a[y,x,:3].astype(int)),axis=-1)>7)
print("Visible near seam",float(visible[y,x].mean()),"new rear",float(section.mean()),"joined pixel patch",int(visible[266:301,627:672].sum()))
(out/"render_v026_QA.json").write_text(json.dumps({"changes_by_frame":change,"frame6_new_rear_under_mark_fraction":float(section.mean()),
    "frame6_visible_rear_handoff_pixels":int(visible[266:301,627:672].sum()),"loop_identical":True},indent=2),"utf8")
z=[blend(load(new,f).resize((1000,563),Image.Resampling.LANCZOS)) for f in range(1,13)]
z[0].save(out/"v026_loop.webp",save_all=True,append_images=z[1:],duration=[42,41]*6,loop=0,quality=86,method=5)


