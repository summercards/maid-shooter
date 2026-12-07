from pathlib import Path
from PIL import Image,ImageDraw
import statistics
p=Path(__file__).resolve().parent
outer=lambda v: v[3]>230 and 30<v[0]<150 and v[1]<v[0]*.66 and v[2]<v[0]*.87
def hem(im):
    cols={}
    for x in range(453,472):
        hits=[y for y in range(179,213) if outer(im.getpixel((x,y)))]
        if hits:
            cols[x]=max(hits)
    return cols
series={}
for ver,dir in (("V045",p.parent/"v045/实渲"),("V046",p/"实渲")):
    series[ver]={}
    for f in range(192,229):
        fp=dir/f"frame_{f:04d}.png"
        im=Image.open(fp).convert("RGBA")
        y=hem(im)
        left=statistics.median([z for x,z in y.items() if x<=458])
        right=statistics.median([z for x,z in y.items() if x>=467])
        series[ver][f]=(left,right,round(right-left,2))
    print(ver,"hem right-minus-left ranges, at f192, at f228:",
          min(v[2] for v in series[ver].values()),max(v[2] for v in series[ver].values()),series[ver][192],series[ver][228])
