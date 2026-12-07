from PIL import Image
from pathlib import Path
import statistics
out=Path(__file__).resolve().parent
for i in (0,9,17,18,19,20,21,22,23,24,25,27,29,31,32,33,34,35,36,37,39,40):
    img=Image.open(out/'frames'/f'frame_{i:03}.png').convert('RGB')
    px=img.load()
    bands=[]
    for yy in (228,271,294,331):
        runs=[]
        for x0,x1 in ((284,401),(432,581)):
            sel=[]
            for x in range(x0,x1):
                r,g,b=px[x,yy]
                if r>115 and g-max(r,b)<30:
                    sel.append(x)
            runs.append((min(sel), max(sel), statistics.median(sel)) if sel else None)
        bands.append(runs)
    print(i,bands)
