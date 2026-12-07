from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"_pydeps"))
import numpy as np

REGIONS={
    "screen_left": {"x_range":(520,817),"y_samples":(437,470,500,530,560,590,620,645),"crop":(484,395,819,912)},
    "screen_right":{"x_range":(811,1113),"y_samples":(439,479,518,548,578,612,642,664),"crop":(803,395,1170,912)},
}

def edge_profile(mask,x_bounds,rows):
    x0,x1=x_bounds
    output=[]
    for row in rows:
        scans=[]
        for y in range(row-2,row+3):
            xx=np.nonzero(mask[y,x0:x1])[0]+x0
            if len(xx)>8:
                left,right=xx[0],xx[-1]
                scans.append((left,right,(left+right)/2,right-left+1))
        if not scans:
            raise ValueError(f"Empty leg cross section y{row} {x_bounds}")
        l,r,p,w=np.median(np.asarray(scans),axis=0)
        output.append({"y":row,"left_x":round(float(l),1),"right_x":round(float(r),1),
                       "center_x":round(float(p),1),"width":round(float(w),1)})
    return output

def format_extreme(leg,series):
    base=series[1][leg]
    extremes=[]
    for k,orig in enumerate(base):
        cand=[]
        for i in range(2,13):
            e=series[i][leg][k]
            cand.append((i,round(e["center_x"]-orig["center_x"],1),
                         round((e["width"]/orig["width"]-1)*100,1)))
        peak=max(cand,key=lambda v:abs(v[1]))
        wide=max(cand,key=lambda v:v[2])
        narrow=min(cand,key=lambda v:v[2])
        extremes.append({"y":orig["y"],"neutral_width_px":orig["width"],
                         "max_center_shift":{"frame":peak[0],"dx_px":peak[1]},
                         "max_expansion":{"frame":wide[0],"percent":wide[2]},
                         "max_compression":{"frame":narrow[0],"percent":narrow[2]}})
    return extremes

def make_board(frames,output):
    pick=(1,2,3,4,5,6,7,8,9,10,11,12,13)
    cols=7
    width=242
    height=147
    board=Image.new("RGB",(cols*width,2*height),"#262d38")
    draw=ImageDraw.Draw(board)
    font=ImageFont.load_default(size=14)
    box=(540,435,1088,689)
    for i,number in enumerate(pick):
        x,y=width*(i%cols),height*(i//cols)
        frame=frames[number].crop(box).resize((width-4,round((box[3]-box[1])*(width-4)/(box[2]-box[0]))),Image.Resampling.LANCZOS)
        draw.text((x+4,y+5),f"Frame {number:02d}",fill="#edf1f8",font=font)
        board.paste(frame,(x+2,y+28),frame)
    board.save(output)

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('sequence',type=Path)
    cli.add_argument('--prefix',type=Path,required=True)
    args=cli.parse_args()
    frames={i:Image.open(args.sequence/f'frame_{i:02}.png').convert("RGBA") for i in range(1,14)}
    series={}
    for n,img in frames.items():
        m=np.asarray(img)[:,:,3]>=178
        series[n]={leg:edge_profile(m,spec["x_range"],spec["y_samples"]) for leg,spec in REGIONS.items()}
    peaks={leg:format_extreme(leg,series) for leg in REGIONS}
    data={"sequence":str(args.sequence),"cross_sections":series,"peaks":peaks}
    args.prefix.with_suffix('.json').write_text(json.dumps(data,indent=2),encoding='utf8')
    make_board(frames,args.prefix.with_suffix('.png'))
    for part,items in peaks.items():
        print(part)
        for item in items:
            print(item)

if __name__=="__main__":
    main()

