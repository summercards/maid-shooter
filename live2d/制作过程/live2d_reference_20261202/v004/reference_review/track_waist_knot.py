"""Track the attached red bow knot as an approximate waist landmark."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"_pydeps"))
import numpy as np
import cv2

SAMPLE_CELLS=((443,103,7,6),(448,104,9,7),(445,107,8,6))
SOURCE_POS=(446,104)

def load(path):
    return np.asarray(Image.open(path).convert("RGB"))

def project(x,y,reg):
    if reg is None: return int(x),int(y)
    return round(x*reg["scale"]+reg["x_offset"]),round(y*reg["scale"]+reg["y_offset"])

def score_frame(first,current,reg):
    score=[]
    scale=reg['scale'] if reg else 1
    radiusx, radiusy = round(20*scale),round(14*scale)
    for x,y,w,h in SAMPLE_CELLS:
        xp,yp=project(x,y,reg)
        u,v=round(w*scale),round(h*scale)
        search_x,search_y=xp-u-radiusx,yp-v-radiusy
        template=first[yp-v:yp+v+1,xp-u:xp+u+1].copy()
        search=current[search_y:yp+v+radiusy+1,search_x:xp+u+radiusx+1].copy()
        field=cv2.matchTemplate(search, template, cv2.TM_CCOEFF_NORMED)
        cv2.normalize(field, None)
        _,peak,_,xy=cv2.minMaxLoc(field)
        score.append((xy[0]-radiusx,xy[1]-radiusy,peak))
    return dict(dx_px=round(float(np.median([item[0] for item in score])),3),
                dy_px=round(float(np.median([item[1] for item in score])),3),
                correlation=round(float(np.median([item[2] for item in score])),3))

def read_sequence(root,frames,pattern,baseline,reg):
    images={i:load(root/(pattern%i)) for i in frames}
    return {i:score_frame(images[baseline],im,reg) for i,im in images.items()},images

def show(src,dst,srcimg,dstimg,reg,path):
    columns=((17,1),(19,2),(20,3),(22,5),(24,7),(27,10))
    width,height=176,154
    sheet=Image.new("RGB",(len(columns)*width,2*(height+23)),"#25313c")
    draw=ImageDraw.Draw(sheet)
    font=ImageFont.load_default(size=13)
    for col,(s,d) in enumerate(columns):
        for row,tag,i,frames,images,registration in (
            (0,"Source",s,src,srcimg,None),(1,"Blender",d,dst,dstimg,reg)):
            scale=registration['scale'] if registration else 1
            x,y=project(*SOURCE_POS,registration)
            dx,dy=frames[i]["dx_px"],frames[i]["dy_px"]
            vx,vy=round(31*scale),round(24*scale)
            crop=Image.fromarray(images[i][y-vy:y+vy,x-vx:x+vx]).resize((width,height),Image.Resampling.LANCZOS)
            x0,y0=col*width,row*(height+23)
            sheet.paste(crop,(x0,y0+23))
            draw.text((x0+5,y0+3),f'{tag} f{i} ({dx:+.0f},{dy:+.0f})',fill="white",font=font)
            cx=x0+width*(dx+vx)/(vx*2)
            cy=y0+23+height*(dy+vy)/(vy*2)
            draw.ellipse((cx-4,cy-4,cx+4,cy+4),outline='#ffd45c',width=2)
    sheet.save(path)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("silhouette_report",type=Path)
    p.add_argument("--report",type=Path,required=True)
    p.add_argument("--board",type=Path,required=True)
    a=p.parse_args()
    fitted=json.loads(a.silhouette_report.read_text(encoding='utf8'))
    dstroot=Path(fitted['sequence'])
    reg=fitted['registration']
    reference,srcimg=read_sequence(HERE/'frames',range(17,33),'frame_%03d.png',17,None)
    candidate,dstimg=read_sequence(dstroot,range(1,14),'frame_%02d.png',1,reg)
    a.report.write_text(json.dumps({'description':'Visual bow-knot proxy only; changing folds and view affect correlation.',
                                    'source':reference,'candidate':candidate},indent=2),encoding='utf8')
    show(reference,candidate,srcimg,dstimg,reg,a.board)
    print('Source x,y,confidence around first pulse')
    for i in range(17,28):
        print(i,reference[i])
    print('Blender x,y,confidence')
    for i in range(1,13):
        print(i,candidate[i])

if __name__=="__main__":
    main()
