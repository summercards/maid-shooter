from pathlib import Path
from PIL import Image
from scipy import ndimage as n
import numpy as np
root=Path(r"I:/工作项目/shellstrom2/ShellStorm2-work/live2d_reference_20261202/v017")
for family in ("red","white"):
 for panel in ("front","back"):
  file=root/family/(panel+".png")
  im=np.array(Image.open(file).convert("RGBA"))
  m=im[...,3]
  stats={}
  for threshold in (1,4,8,16,64,128,225):
   ink=m>=threshold
   l,k=n.label(ink)
   cc=sorted(np.bincount(l.ravel())[1:],reverse=True)
   stats[threshold]=[len(cc),sum(cc[1:])]
  visible=m>=128
  holes=(n.binary_fill_holes(visible)&~visible).sum()
  print(family,panel,im.shape[:2],stats,"holes",holes)

