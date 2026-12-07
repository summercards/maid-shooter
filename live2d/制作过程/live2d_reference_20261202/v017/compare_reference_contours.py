from pathlib import Path
import ast,sys,json
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from scipy.ndimage import gaussian_filter1d
root=Path(__file__).resolve().parent
source=root.parent/'v003/build_rear_garment_layers.py'
tree=ast.parse(source.read_text('utf8'))
paths={}
for node in tree.body:
 if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('fold_top','fold_bottom','right_correct') and isinstance(node.value,ast.List):
  paths[node.targets[0].id]=ast.literal_eval(node.value)
paths['fold_bottom']=[v for v in paths['fold_bottom'] if v[0]<838]+paths['right_correct']
def ycurve(points):
  x,y=zip(*points)
  path=[]
  for i in range(len(points)-1):
    a,b=points[i:i+2]
    for s in np.linspace(0,1,max(4,abs(a[0]-b[0])*4)+1):
      path.append((int(round(a[0]*(1-s)+b[0]*s)),a[1]*(1-s)+b[1]*s))
  out=np.full(1672,-1000.)
  px,py=zip(*path)
  np.maximum.at(out,list(px),py)
  return out
report={}
panes=[]
for figname,which in [('skirt_front','fold_top'),('skirt_lace','fold_bottom')]:
 im=Image.open(root/'renders_original'/f'{figname}_01.png').convert('RGBA')
 yy,xx=np.nonzero(np.asarray(im)[:,:,3]>=128)
 have=np.full(im.width,-1000.)
 np.maximum.at(have,xx,yy)
 wanted=ycurve(paths[which])
 common=(have>0)&(wanted>0)&(np.arange(im.width)>=674)&(np.arange(im.width)<=935)
 print(figname,[(x,round(have[x]-wanted[x],2)) for x in range(680,941,10) if common[x]])
 print('delta',np.percentile((have-wanted)[common],[0,10,25,50,75,90,100]))
 forsrc=[list(q) for q in paths[which]]
 report[figname]={'path':forsrc}
 box=(636,180,964,409)
 part=im.crop(box).resize(((box[2]-box[0])*2,(box[3]-box[1])*2))
 bg=Image.new('RGB',part.size,'#384350');bg.paste(part,(0,0),part)
 draw=ImageDraw.Draw(bg)
 draw.line([((x-box[0])*2,(y-box[1])*2) for x,y in paths[which]],fill='#44ff7a',width=2)
 for x in range(650,960,20):
  q=(x-box[0])*2
  draw.text((q,4),str(x),fill='#fafafa')
 panes.append(bg)
d=Image.new('RGB',(sum(i.width for i in panes),panes[0].height))
for i,p in enumerate(panes):d.paste(p,(i*p.width,0))
d.save(root/'frame1_trace_overlay.png')
(root/'original_fold_guides.json').write_text(json.dumps(report),encoding='utf8')


