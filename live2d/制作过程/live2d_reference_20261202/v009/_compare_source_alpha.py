from pathlib import Path
import sys,json
base=Path(sys.argv[1])
sys.path.insert(0,str(base/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
import numpy as np
from scipy import ndimage as ndi

v8=base/"v008"
v9=base/"v009"
m=json.loads((v8/'source'/'layers.json').read_text(encoding='utf-8'))
layers={a['id']:a for a in m['layers']}
W,H=m['canvas']
pelvis=layers['pelvis']
box=pelvis['bbox']
l,t,r,b=box
old=np.array(Image.open(v8/'source'/pelvis['file']).convert('RGBA'))
generated=np.array(Image.open(v8/'hip/lift_rasters/pelvis_lift.png').convert('RGBA'))
static_with_generated_color=generated.copy()
static_with_generated_color[...,3]=old[...,3]
def layer_file(row,lift=False):
 if lift and row['id'] in {'leg_left','leg_right'}:
  return Image.open(v8/'hip/lift_rasters'/(row['id']+'_lift.png')).convert('RGBA')
 return Image.open(v8/'source'/row['file']).convert('RGBA')
def mix(p=None,lift=False):
 canvas=Image.new('RGBA',(W,H))
 for row in m['layers']:
  partid=row['id']
  if lift and partid in {'skirt_front','skirt_lace','skirt_bow','skirt_edge','skirt_lace_back'}:
   continue
  if partid=='pelvis' and p is not None:
   image=Image.fromarray(p)
  else:
   image=layer_file(row,lift=lift)
  canvas.alpha_composite(image,tuple(row['bbox'][:2]))
 return canvas
a0=mix()
a1=mix(generated)
a2=mix(static_with_generated_color)
b1=mix(generated,True)
b2=mix(static_with_generated_color,True)
crop=(623,172,971,402)
arrs=[np.array(u) for u in (a0,a1,a2,b1,b2)]
oldA=old[...,3]
newA=generated[...,3]
areas=[
 (newA>=128)&(oldA<128),
 (newA>=245)&(oldA<50),
 (newA<128)&(oldA>=128),
]
field=np.zeros((H,W),np.uint8)
for row in m['layers']:
 if row['order']<=pelvis['order'] or row['id'] in {'skirt_front','skirt_lace','skirt_bow','skirt_edge','skirt_lace_back'}:
  continue
 lx,ty,rx,by=row['bbox']
 rgba=np.array(layer_file(row,lift=True))
 field[ty:by,lx:rx]=np.maximum(field[ty:by,lx:rx],rgba[...,3])
risk=areas[1]&(field[t:b,l:r]<=50)
comp,n=ndi.label(risk,np.ones((3,3),bool))
n0=np.bincount(comp.ravel())
n0[0]=0
masks={}
for j,u in enumerate(areas):
 ys,xs=np.nonzero(u)
 masks[str(j)]={'pixels':int(u.sum()),'bbox':[int(xs.min())+l,int(ys.min())+t,int(xs.max())+l,int(ys.max())+t]}
report={
 "pelvis_bbox":box,
 "alpha_static_px":int((oldA>=128).sum()),"alpha_fixed_generated_px":int((newA>=128).sum()),
 "generated_coverage_vs_static":masks,
 "static_full_RGBA_changed_px_fixed":int((arrs[0]!=arrs[1]).any(axis=2).sum()),
 "static_full_RGBA_changed_px_fixed_RGB_static_alpha":int((arrs[0]!=arrs[2]).any(axis=2).sum()),
 "static_changed_alpha_px_fixed":int((arrs[0][...,3]!=arrs[1][...,3]).sum()),
 "static_V008_fixed_generation_q90_rgb_delta":float(np.quantile(abs(arrs[0][...,:3].astype(float)-arrs[1][...,:3]).max(axis=2)[(arrs[0]!=arrs[1]).any(axis=2)],.9)),
 "uncovered_at_peak_if_static_alpha_px":int(risk.sum()),
 "largest_peak_missing_component_px":int(n0.max()),
 "rest_matched_peak_pose_material_px_changed":int((arrs[3]!=arrs[4]).any(axis=2).sum()),
}
root=v9/'_source_review'
root.mkdir(exist_ok=True)
(root/'coverage.json').write_text(json.dumps(report,indent=2))
proof=Image.new('RGBA',(1092,520),(37,49,62,255))
draw=ImageDraw.Draw(proof)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
for i,(q,label) in enumerate(zip((a0,a1,a2,b1,b2),
      ('V008 rest input','Fixed Image 2 RGBA at rest','Generated RGB + old alpha at rest',
       'Peak source: fixed Image 2 RGBA','Peak source: generated RGB / old alpha'))):
 x=i%3*362;y=i//3*252
 proof.alpha_composite(q.crop(crop),(x+7,y+25))
 draw.text((x+8,y+4),label,fill='white',font=font)
proof.save(root/'coverage.png')
print(json.dumps(report,indent=2))

