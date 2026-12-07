from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
import numpy as np
import cv2
root=Path(__file__).resolve().parent
doc=json.loads((root.parent/'v016/live2d_reference_atlas_v016.json').read_text('utf8'))
uv=json.loads((root/'blender_support_v017.json').read_text('utf8'))['objects']
atlas=Image.open(root.parent/'v016/live2d_reference_atlas_v016.png')
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',15)
w=330; h=303
keys=['skirt_front','skirt_back','skirt_lace','skirt_lace_back','skirt_edge']
sheet=Image.new('RGB',(w*len(keys),h),'#1e2732')
for i,key in enumerate(keys):
 rect=doc['rectangles'][key]['rect']
 raw=atlas.crop(rect)
 support=np.zeros((raw.height,raw.width),np.uint8)
 for tri in uv[key]['uv_triangles']:
  xy=np.array(tri)*[1024,-1024]+[0,1024]
  xy-=[rect[0],rect[1]]
  cv2.fillConvexPoly(support,np.rint(xy*16).astype(np.int32),255,shift=4)
 Image.fromarray(support).save(root/(key+'_support.png'))
 x,y=i*w+12,42
 s=min((w-28)/raw.width,(h-59)/raw.height)
 sized=(round(raw.width*s),round(raw.height*s))
 raw=raw.resize(sized,Image.Resampling.LANCZOS)
 mask=Image.fromarray(support).resize(sized)
 pane=Image.new('RGB',sized,'#323d49')
 pane.paste(raw,(0,0),raw)
 d=ImageDraw.Draw(sheet)
 d.text((x,11),key,fill='white',font=font)
 sheet.paste(pane,(x,y))
 for xx, yy in np.argwhere((np.asarray(mask)>130)&(np.asarray(raw)[:,:,3]<20))[::13,::-1]:
  d.point((x+xx,y+yy),fill='#607883')
 before=np.asarray(atlas.crop(rect))[:,:,3]
 print(key,rect,uv[key]['loc'][2], np.count_nonzero(before>=128), int(np.count_nonzero(support)),
       'matte outside triangles',int(np.count_nonzero((before>=128)&(support<128))))
sheet.save(root/'atlas_v016_carriers.png')

