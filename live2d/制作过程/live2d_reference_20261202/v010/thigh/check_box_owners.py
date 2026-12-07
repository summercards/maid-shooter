from pathlib import Path
from PIL import Image
import json, numpy as np
p=Path(__file__).parent
w=p.parent.parent
m=json.loads((w/'v009/source/layers.json').read_text(encoding='utf-8'))
rows={q['id']:q for q in m['layers']}
frames=w/'v008/final_renders/layers'
ranges=json.loads((p/'annotation_registration.json').read_text())['boxes_world']
W,H=m['canvas']
for i,bb in enumerate(ranges,1):
 L,T=bb[0];R,B=bb[1];s=np.s_[T:B,L:R]
 print(i,(L,T,R,B))
 for k in ('skirt_back','skirt_lace_back','skirt_front','skirt_lace','skirt_edge','leg_left','leg_right'):
  q=rows[k]
  if (frames/(k+'_10.png')).exists():
   j=Image.open(frames/(k+'_10.png')).convert('RGBA')
   a=np.asarray(j)[...,3]
  else:
   a=np.zeros((H,W),np.uint8)
   x,y,r,b=q['bbox']
   a[y:b,x:r]=np.asarray(Image.open(w/'v009/source'/q['file']).convert('RGBA'))[...,3]
  print(k,int((a[s]>128).sum()))

