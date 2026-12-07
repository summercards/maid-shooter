from pathlib import Path
import json
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parent
parent=root.parent/'v018'
doc=json.loads((parent/'live2d_reference_atlas_v018.json').read_text('utf8'))
atlas=Image.open(parent/'live2d_reference_atlas_v018.png').convert('RGBA')
placement={
 'skirt_front':{'left':623,'top':185,'scale':1.18,'angle_deg':2.8,'columns':16,'rows':[0.,.33,.68,1.]},
 'skirt_back':{'left':624,'top':187,'scale':1.201,'angle_deg':0.,'columns':15,'rows':[0.,.33,.68,1.]},
 'skirt_lace':{'left':648,'top':209,'scale':1.10,'angle_deg':2.4,'columns':16,'rows':[0.,.33,.68,1.]},
 'skirt_lace_back':{'left':653,'top':196,'scale':1.052,'angle_deg':0.,'columns':13,'rows':[0.,.33,.68,1.]},
}
base=root/'placements_v019.json'
if base.is_file():
    placement=json.loads(base.read_text('utf8'))
else:
    base.write_text(json.dumps(placement,indent=2),encoding='utf8')
for key,meta in placement.items():
    x0,y0,x1,y1=doc['rectangles'][key]['rect']
    a=np.asarray(atlas.crop((x0,y0,x1,y1)))[:,:,3]
    ys,xs=np.where(a>=3)
    xleft=max(0.,xs.min()-.9)
    xright=min(a.shape[1],xs.max()+1.9)
    min_y=np.full(a.shape[1],-1.)
    max_y=np.full(a.shape[1],-1.)
    min_y[:]=a.shape[0]
    np.minimum.at(min_y,xs,ys)
    np.maximum.at(max_y,xs,ys+1)
    plane_x=np.linspace(xleft,xright,meta['columns'])
    coord=[]
    for i,x in enumerate(plane_x):
        # An envelope based on both neighboring spans includes every visible texel.
        l=max(0,int(np.floor(plane_x[max(0,i-1)]))-1)
        r=min(a.shape[1],int(np.ceil(plane_x[min(len(plane_x)-1,i+1)]))+1)
        before=max(0.,float(min_y[l:r].min()-1.25))
        after=min(a.shape[0],float(max_y[l:r].max()+1.25))
        assert after>before,key
        coord.append([float(x+x0),float(before+y0),float(after+y0)])
    opaque=np.where(a>=128)
    meta.update({'columns_uv':coord,'alpha_left':int(opaque[1].min()+x0),
                 'alpha_top':int(opaque[0].min()+y0),
                 'pivot_uv':[float(x0+.51*(x1-x0)),float(y0+.24*(y1-y0))],
                 'atlas_rect':[x0,y0,x1,y1]})
(root/'skirt_targets_v019.json').write_text(json.dumps(placement,indent=2),encoding='utf8')

