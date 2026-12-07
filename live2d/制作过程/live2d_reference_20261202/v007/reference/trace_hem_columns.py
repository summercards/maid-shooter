from pathlib import Path
from PIL import Image
import json
import sys
import re
p=Path(__file__).resolve().parent
sys.path.insert(0,str(p.parents[1]/'_pydeps'))
import numpy as np
source=p.parents[1]/'v004'/'reference_review'/'frames'
meta=json.loads((p/'clipboard_metadata.json').read_text(encoding='utf-8-sig'))
match=json.loads((p/'rear_reference_matches.json').read_text(encoding='utf8'))[2]
las=Image.new("RGB",(864,480),"#06e905")
x0,y0,x1,y1=match['source_bbox']
artwork=Image.open(meta[1]['FullName']).convert("RGB").resize((x1-x0,y1-y0),Image.Resampling.LANCZOS)
las.paste(artwork,(x0,y0))
clips=[("f15",Image.open(source/'frame_015.png'),(444,101)),
       ("f19",Image.open(source/'frame_019.png'),(440,112)),
       ("f22",Image.open(source/'frame_022.png'),(425,111)),
       ("f32",Image.open(source/'frame_032.png'),(435,118)),
       ("f39",Image.open(source/'frame_039.png'),(437,116)),
       ("fig3",las,(437,116))]
def cls(c):
    r,g,b=map(int,c)
    if g-max(r,b)>40: return '.'
    if (g<111 and r-g>11 and r-b>7) or (r<88 and g<85 and b<105): return 'R'
    if r>127 and g>103 and r-g<46 and r-b<44 and abs(g-b)<29: return 'W'
    if r>155 and r-g>40 and r-b>33: return 'S'
    return '?'
for name,i,(kx,ky) in clips:
    print(name,(kx,ky))
    pix=np.asarray(i.convert('RGB'))
    for region,offs in [('left',(-110,-101,-92)),('center',(-66,-50,-35)),('right',(-4,10,25))]:
        print(region,end=': ')
        for o in offs:
            x=kx+o
            y1=min(221,ky+112)
            colors=np.median(pix[ky+4:y1,x-2:x+3],axis=1)
            labels=''.join(cls(c) for c in colors)
            spans=[(m.group()[0],m.start()+ky+4,m.end()+ky+3) for m in re.finditer(r'(.)\1*',labels) if len(m.group())>=3]
            print(x,spans,end='  ')
        print()
