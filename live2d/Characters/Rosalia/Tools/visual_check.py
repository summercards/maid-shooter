"""Audit native albedo renders and every decoded probe image against the locked silhouettes."""
from pathlib import Path
import json,csv,sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd
P=Path(__file__).resolve().parents[1];D=P/'Review/Checks';seq=Path(sys.argv[1])
out={};video=[];flags=[]
for v in 'LBR':
    a=np.array(Image.open(P/f'Art/Poses/{v}.png').convert('RGBA'))
    b=np.array(Image.open(D/f'{v}_render.png').convert('RGBA'))
    def measure(a,b):
        aa=a[:,:,3]>=128;bb=b[:,:,3]>=128;common=aa&bb
        e=np.abs(a.astype('int16')-b.astype('int16'))
        return dict(silhouette_iou=round(float(common.sum()/(aa|bb).sum()),7),rgb_mae=round(float(e[common,:3].mean()),5),alpha_mismatch_px=int((aa^bb).sum()),bbox=list(Image.fromarray(bb).getbbox()))
    out[v]=measure(a,b)
    rest=np.array(Image.open(seq/f'{v}_0001.png').convert('RGBA'))
    far=cv2.distanceTransform((rest[:,:,3]>196).astype('uint8'),cv2.DIST_L2,5)>3.5
    maximum=0;motion=0
    for f in range(1,121):
        im=np.array(Image.open(seq/f'{v}_{f:04d}.png').convert('RGBA'))
        diff=int(np.any(rest!=im,axis=2).sum());motion=max(diff,motion)
        holes=nd.binary_fill_holes(im[:,:,3]>100)&(im[:,:,3]<50)&far
        n,lab,st,cent=cv2.connectedComponentsWithStats(holes.astype('uint8'))
        count=0
        for i in range(1,n):
            area=int(st[i,4])
            if area>=2:
                count+=area
                if area>=3:flags.append([v,f,area,tuple(np.round(cent[i]*2).astype(int))])
        maximum=max(count,maximum)
        video.append(dict(view=v,frame=f,change_px=diff,interior_open_px=count))
    assert np.array_equal(rest,np.array(Image.open(seq/f'{v}_0120.png').convert('RGBA')))
    assert motion>100
    out[v].update(checked_probe_frames=120,maximum_changed_px=motion,max_interior_open_px_at_half_scale=maximum)
with (D/'试摆画面逐帧.csv').open('w',newline='',encoding='utf-8-sig') as s:
    w=csv.DictWriter(s,fieldnames=video[0]);w.writeheader();w.writerows(video)
(D/'实渲轮廓.json').write_text(json.dumps(out,indent=2))
print(out);print('opening candidates',sorted(flags,key=lambda t:-t[2])[:28])
