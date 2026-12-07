from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,sys,math
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import cv2,numpy as np
raw=json.loads((o/"qa_base.json").read_text("utf-8"))
new=json.loads((o/"qa_v034.json").read_text("utf-8"))
for field in ("curves","base_textures","unchanged_uvs","samples"):
    assert raw[field]==new[field], field
assert new["bones"]-raw["bones"]==6
def load(folder,k,f=None):
    base=o/folder
    name=f"{k}_{f:02d}.png" if f is not None else f"{k}.png"
    return Image.open(base/name).convert("RGBA")
def show(im,box,scale):
    p=im.crop(box).resize((round((box[2]-box[0])*scale),round((box[3]-box[1])*scale)),Image.Resampling.BICUBIC)
    blank=Image.new("RGBA",p.size,(64,68,73,255));blank.alpha_composite(p)
    return blank.convert("RGB")
def ccm(im,n=8):
    a=np.asarray(im)[...,3]
    _,labs,stats,_=cv2.connectedComponentsWithStats(np.uint8(a>n))
    return sorted([int(x[-1]) for x in stats[1:]],reverse=True)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",20)
renders="验收实渲"
reference="原始单层"
changes=("arm_near","gun","skirt_bow")
assets={r:ccm(load(renders,r,1)) for r in changes}
for role,size in assets.items():
    assert len(size)==1, (role,size)
diff=np.abs(np.asarray(load(renders,"whole",1),np.int16)-np.asarray(load(renders,"whole",13),np.int16))
assert diff.max()==0
report={"native_rendered_frames":[1,13],"unchanged_old_curves":len(raw["curves"]),
        "subframe_samples":len(new["samples"]),"waist_bow_area_ratio":new["motion"]["bow_faces"],
        "loop_difference":int(diff.max()),"cutout_component_sizes":assets}
tips=new["motion"]["relative_bow_tips"]
p=np.array([v["waist_bow_drop_tip"] for v in tips.values()])
report["waist_bow_drop_motion_px_max"]=float(np.linalg.norm(p-p[0],axis=1).max()*100)
(o/"验收结果.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf-8")
print(json.dumps(report,ensure_ascii=False))
region=(704,137,1360,392)
w,h=round((region[2]-region[0])*1.0),round((region[3]-region[1])*1.0)
image=Image.new("RGB",(w*3+48,(h+44)*5+12),(30,32,38))
draw=ImageDraw.Draw(image)
for j,f in enumerate(range(1,14)):
    p=show(load(renders,"whole",f),region,1.0)
    x,y=12+j%3*(w+12),12+j//3*(h+44)
    image.paste(p,(x,y))
    draw.text((x,y+h+8),f"第 {f:02d} 帧",font=font,fill=(232,231,234))
image.save(o/"V034_逐帧验收.png",optimize=True)
main=Image.new("RGB",(1320,858),(30,32,38))
d=ImageDraw.Draw(main)
tasks=[
    ("肩膀、腕部与枪械",(980,166,1307,369),"whole",1,2.0),
    ("腰后结心与右下垂带",(716,134,945,253),"skirt_bow",1,2.32),
]
for j,(label,box,k,f,scale) in enumerate(tasks):
    row=12 if j==0 else 470
    for i,(tag,directory) in enumerate((("V033",reference),("V034",renders))):
        x=6+658*i
        old_f=f if (k=="whole" or i>0) else None
        img=show(load(directory,k,old_f),box,scale)
        main.paste(img,(x,row))
        d.text((x+4,row+img.height+7),f"{tag} · {label}",font=font,fill=(223,227,233))
main.crop((0,0,1320,797)).save(o/"V034_修整前后对照.png",optimize=True)
preview=[show(load(renders,"whole",f),region,1.12) for f in range(1,13)]
d=[round(1000*(i+1)/24)-round(1000*i/24) for i in range(12)]
preview[0].save(o/"V034_循环预览.webp",save_all=True,append_images=preview[1:],duration=d,loop=0,quality=93,method=5)
