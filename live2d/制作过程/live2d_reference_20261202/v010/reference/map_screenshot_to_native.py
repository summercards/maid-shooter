from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys,json
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"_pydeps"))
import numpy as np
import cv2

temp=Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp")
small=Image.open(temp/"codex-clipboard-5239951a-acec-4901-a354-c844d471ef91.png").convert('RGB')
big=Image.open(temp/"codex-clipboard-82b58a97-37b7-4c23-b7d8-83d6dcef94e7.png").convert('RGB')
seq=HERE.parents[1]/"v009"/"renders"
frames=[]
for idx in range(1,13):
    src=Image.open(seq/f"frame_{idx:02}.png").convert('RGBA')
    fill=Image.new('RGBA',src.size,(60,60,60,255))
    fill.alpha_composite(src)
    frames.append(np.asarray(fill.convert('RGB')))
region=(435,10,1457,631)
def luma(px):
    return cv2.cvtColor(px,cv2.COLOR_RGB2GRAY)
l,t,r,b=region
sample=luma(np.asarray(small))
coarse=[cv2.resize(luma(frame[t:b,l:r]),None,fx=.5,fy=.5,interpolation=cv2.INTER_AREA) for frame in frames]
fine=[luma(frame[t:b,l:r]) for frame in frames]
def find(frames,candidates,scales,factor):
    result=[]
    for scale in scales:
        p=cv2.resize(sample,None,fx=scale*factor,fy=scale*factor,interpolation=cv2.INTER_AREA)
        for i in candidates:
            record=frames[i]
            if p.shape[0]>record.shape[0] or p.shape[1]>record.shape[1]: continue
            s=cv2.matchTemplate(record,p,cv2.TM_CCOEFF_NORMED)
            _,val,_,xy=cv2.minMaxLoc(s)
            result.append([float(val),i,float(scale),xy[0]/factor+l,xy[1]/factor+t])
    return sorted(result,reverse=True)
a=find(coarse,range(len(coarse)),np.arange(.95,1.40,.022),.5)
best_half=a[0]
candidates=list(dict.fromkeys(row[1] for row in a[:16]))
best=find(fine,candidates,np.arange(best_half[2]-.026,best_half[2]+.027,.002),1)
score,idx,ratio,x,y=best[0]
def source_rect(rect):
    return [round((p*ratio+base),1) for p,base in zip(rect,[x,y,x,y])]
def viewport_map(rect):
    return [round((p-start)*span/length,1) for p,start,span,length in zip(rect,[301,80,301,80],[1672,941,1672,941],[1380,779,1380,779])]

box_refs=(
    ("left pale/scallop and upper thigh",(131,85,179,120)),
    ("center pale and face of right thigh",(251,112,295,146)),
    ("right pale/right binding join",(307,137,362,188)),
    ("right extreme wine tip",(360,190,386,222)),
)
outline_regions=(
    ("left free end",(797,337,847,388)),
    ("left upturned path",(819,266,889,344)),
    ("center seam shelf",(857,257,1017,301)),
    ("right transition into fixed piping",(1015,258,1046,319)),
)
report={"screenshot_small":{"matched_v009_frame":idx+1,"ncc":round(score,4),"native_scale":round(ratio,4),
                            "native_image_offset":[x,y],"boxes":[{"label":k,"screen_px":src,"native_px":source_rect(src)} for k,src in box_refs]},
        "screenshot_full":{"timeline_blender_frame":6,"viewport_screen_xyxy":[301,80,1681,859],
                            "marked_outline_screen_xyxy":[797,257,1046,388],
                            "marked_outline_native_xyxy":viewport_map([797,257,1046,388]),
                            "boxes":[{"label":k,"screen_px":src,"native_px":viewport_map(src)} for k,src in outline_regions]},
        "canvas":[1672,941]}
(HERE/"marked_regions_native.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report,indent=2),flush=True)

crop=(584,184,1005,449)
font=ImageFont.load_default(size=17)
panel=Image.new("RGB",(915,2*312),"#242e3a")
draw=ImageDraw.Draw(panel)
for row,(frame,info) in enumerate(((frames[idx],report['screenshot_small']),(frames[5],report['screenshot_full']))):
    pic=Image.fromarray(frame).crop(crop)
    d=ImageDraw.Draw(pic)
    for i,ref in enumerate(info['boxes']):
        area=tuple(round(v-crop[j%2]) for j,v in enumerate(ref['native_px']))
        d.rectangle(area,outline="#ef4d4b",width=2)
        d.text((area[0]+2,area[1]+1),str(i+1),font=font,fill='#fff4f1',stroke_width=1,stroke_fill='#7f1e12')
    yy=row*312+38
    draw.text((10,yy-29),f"Mapped onto Blender V009 frame {idx+1 if row==0 else 6}",fill="white",font=font)
    panel.paste(pic,(10,yy))
    for i,ref in enumerate(info['boxes']):
        draw.text((458,yy+14+i*53),f"{i+1}. {ref['label']}  {ref['native_px']}",fill='#e4edf5',font=font)
panel.save(HERE/"marked_regions_native.png")
