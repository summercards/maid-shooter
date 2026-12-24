"""Compare true painted silhouettes and six shoe contacts with the three original V091 images."""
from pathlib import Path
import json
from PIL import Image
import numpy as np
P=Path(__file__).resolve().parents[1];D=P/'Review/Checks';piv=json.loads((P/'Art/pivots.json').read_text());old=json.loads((D/'V091_anchors.json').read_text())
res={}
def measure(path):
    mask=np.array(Image.open(path).convert('RGBA'))[:,:,3]>=128
    y,x=np.where(mask);l,t,r,b=int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)
    feet=[]
    for a,z in ((0,985),(985,1672)):
        iy,ix=np.where(mask[:,a:z]);floor=int(iy.max());feet.append([round(float(np.median(ix[iy>=floor-3]+a)),1),floor])
    return dict(bbox=[l,t,r,b],size=[r-l,b-t],occupancy_percent=[round((r-l)/1672*100,2),round((b-t)/941*100,2)],sole=feet,head_top=t)
for v in 'LBR':
    ref=measure(D/f'V091_{v}.png');cur=measure(D/f'{v}_render.png');art=measure(P/f'Art/Poses/{v}.png')
    ref['bone_anchors_px']={k:p for k,p in old[v].items() if k not in ('rest','Root')}
    cur['paint_anchors_px']={n:piv[v][n] for n in ('Shoulder','Hips','Head','Palm','Support','Grip','Muzzle')}
    res[v]=dict(V091=ref,Rosalia=cur,locked_art=art,sole_delta_render_to_baseline_px=(np.array(cur['sole'])-np.array(ref['sole'])).tolist())
(D/'三姿对齐.json').write_text(json.dumps(res,ensure_ascii=False,indent=2))
print({v:(r['V091']['sole'],r['Rosalia']['sole'],r['sole_delta_render_to_baseline_px']) for v,r in res.items()})
