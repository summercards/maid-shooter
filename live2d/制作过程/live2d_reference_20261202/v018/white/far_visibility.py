import sys
from pathlib import Path
import numpy as np
from PIL import Image
w=Path(sys.argv[1])
for version in ('renders_original','renders_candidate'):
 p=w/'v017'/version
 a=np.array(Image.open(p/'skirt_lace_back_01.png').convert('RGBA'))
 b=np.array(Image.open(p/'skirt_lace_01.png').convert('RGBA'))
 mask=a[:,:,3]>=128
 print(version,'far core',a.shape,[(x,int(np.flatnonzero(mask[:,x])[-1]) if mask[:,x].any() else 0) for x in [660,680,710,750,780,800,820,845,860,900,921,937]])
 print('any far white gap',int(mask[330:418,761:846].sum()))
 if (p/'without_skirt_lace_back_01.png').exists():
  e=np.array(Image.open(p/'frame_01.png').convert('RGBA')).astype(int)
  d=np.array(Image.open(p/'without_skirt_lace_back_01.png').convert('RGBA')).astype(int)
  touched=np.max(np.abs(e-d),axis=-1)
  y,x=np.nonzero(touched>3)
  print('pixel effect extent count', int(touched[330:418,761:846].max()), int((touched>3).sum()),[int(x.min()),int(y.min()),int(x.max()),int(y.max())])

