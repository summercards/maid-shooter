from PIL import Image
from pathlib import Path
from scipy import ndimage as ndi
import numpy as np,sys,json
p=Path(__file__).parent
src=Image.open(sys.argv[1])
ref=Image.open(p/'reference_chroma_key.png')
m=json.loads((p/'layers/layers.json').read_text(encoding='utf8'))
for q in ['pelvis','arm_far','leg_left','leg_right','arm_near','gun','hair_back','skirt_front','skirt_back']:
 a=next(l for l in m['layers'] if l['id']==q)
 l,t,r,b=a['bbox']
 mat=np.asarray(Image.open(p/'layers'/a['file']))[...,3]
 obj=mat>90
 cs,n=ndi.label(obj,structure=np.ones((3,3),int))
 cc=np.bincount(cs.ravel())
 valid=np.argsort(cc[1:])[::-1]+1
 print(q,'components',[(int(cc[i]),(int(np.where(cs==i)[1].min())+l,int(np.where(cs==i)[0].min())+t),(int(np.where(cs==i)[1].max())+l,int(np.where(cs==i)[0].max())+t)) for i in valid[:7]])
 print('  mean',[(int(cc[i]),np.round(np.asarray(Image.open(p/'layers'/a['file']))[cs==i,:3].mean(0)).astype(int).tolist()) for i in valid[:7]])
 holes=ndi.binary_fill_holes(obj)&~obj
 labels,n=ndi.label(holes)
 sizes=np.bincount(labels.ravel())
 for i in np.argsort(sizes[1:])[::-1][:6]+1:
  if sizes[i]<5:continue
  yy,xx=np.nonzero(labels==i); x,y=int(xx[len(xx)//2])+l,int(yy[len(yy)//2])+t
  print(' hole',int(sizes[i]),(x,y),src.getpixel((x,y)),ref.getpixel((x,y)))


