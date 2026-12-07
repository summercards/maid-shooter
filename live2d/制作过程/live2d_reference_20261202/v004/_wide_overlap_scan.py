from pathlib import Path
from PIL import Image
import json,numpy as np
from scipy import ndimage as ndi
p=Path(__file__).parent
items=json.loads((p/'layers/layers.json').read_text(encoding='utf-8'))['layers']
allim={}
for row in items:
 x,y,r,b=row['bbox']
 img=np.zeros((941,1672,4),np.uint8)
 img[y:b,x:r]=np.array(Image.open(p/'layers'/row['file']))
 allim[row['id']]=img
for key in ('skirt_back','skirt_lace','skirt_front','pelvis','leg_left','leg_right','torso'):
 idx=next(j for j,x in enumerate(items) if x['id']==key)
 arrays=np.stack([allim[x['id']][...,3] for x in items[idx+1:]],axis=-1)
 cover=arrays.max(axis=-1)==255
 rgba=allim[key]
 ids,ct=ndi.label(rgba[...,3]>=128,structure=np.ones((3,3),np.uint8))
 sizes=np.bincount(ids.ravel()); sizes[0]=0
 print(key)
 for i in np.argsort(sizes)[::-1][:5]:
  if not sizes[i]: break
  sub=ids==i
  y,x=np.nonzero(sub)
  print(int(sizes[i]),(int(x.min()),int(y.min()),int(x.max()),int(y.max())),
        'visible',int((sub&~cover).sum()),'mean',list(np.round(rgba[sub,:3].mean(axis=0)).astype(int)))

