from pathlib import Path
import sys, json
from collections import deque
from PIL import Image, ImageDraw, ImageFont
import numpy as np

root=Path(__file__).resolve().parent
old=root.parent/'v013'/'final_renders'
new=root/'renders'
font='C:/Windows/Fonts/msyh.ttc'
heading=ImageFont.truetype(font,25)
label=ImageFont.truetype(font,17)
background='#101821'
panels=[
 ('白衬裙前后交叠 · 第 4 帧', 'frame_04.png',(600,220,893,408)),
 ('白衬前片末端 · 第 4 帧', 'skirt_lace_04.png',(600,248,856,401)),
 ('右腿根 · 第 4 帧单层', 'leg_right_04.png',(738,229,974,420)),
 ('外裙右侧衣边 · 第 3 帧', 'frame_03.png',(819,275,984,501)),
]

def read(path):
 return Image.open(path).convert('RGBA')

def cell(image, box, size):
 i=image.crop(box)
 i.thumbnail(size,Image.Resampling.LANCZOS)
 scale=min(size[0]/i.width,size[1]/i.height)
 i=i.resize((round(i.width*scale),round(i.height*scale)),Image.Resampling.LANCZOS)
 image=Image.new('RGB',size,'#384351')
 image.paste(i,((size[0]-i.width)//2,(size[1]-i.height)//2),i)
 return image

def grid(title,data,out):
 w,h=299,230
 im=Image.new('RGB',(len(data[0])*(w+20)+28,len(data)*(h+69)+64),background)
 dr=ImageDraw.Draw(im)
 dr.text((20,12),title,font=heading,fill='#ebf1f8')
 for j,row in enumerate(data):
  for i,(caption,image,box) in enumerate(row):
   x,y=20+i*(w+20),57+j*(h+69)
   dr.text((x,y),caption,font=label,fill='#e1eaf3')
   im.paste(cell(image,box,(w,h)),(x,y+29))
 im.save(out)
before=[]
after=[]
for title,filename,box in panels:
 before.append(('v013 · '+title,read((old if filename.startswith('frame_') else old/'layers')/filename),box))
 after.append(('v014 · '+title,read(new/filename),box))
grid('裙摆与腿根 · Blender 前后对照',[before,after],root/'layer_join_review_v014.png')
sheets=[]
for title,ident in [('酒红前片','skirt_front'),('白衬前片','skirt_lace'),('白衬后片','skirt_lace_back'),('酒红后片','skirt_back')]:
 im=read(new/(ident+'_04.png'))
 box=im.getchannel('A').getbbox()
 sheets.append((title+' · 第 4 帧独立渲染',im,box))
grid('四张独立裙片与抬起姿势',[sheets,[(f'合成 · 第 {i} 帧',read(new/f'frame_{i:02}.png'),(595,152,1005,478)) for i in (1,4,6,10)]],root/'skirt_layers_review_v014.png')
frames=[cell(read(new/f'frame_{i:02}.png'),(470,57,1418,920),(700,637)) for i in range(1,13)]
frames[0].save(root/'rear_layers_v014.webp',save_all=True,append_images=frames[1:],duration=[42,42,41]*4,loop=0,quality=92)
region=(607,305,680,368)

def region_alpha(path,box):
 return np.asarray(read(path).crop(box))[:,:,3]>=128

def count_components(mask):
 tracked=mask.copy()
 result=[]
 for y,x in np.argwhere(mask):
  if not tracked[y,x]:
   continue
  queue=deque([(y,x)])
  tracked[y,x]=False
  length=0
  while queue:
   iy,ix=queue.popleft()
   length+=1
   for ny,nx in [(iy-1,ix),(iy+1,ix),(iy,ix-1),(iy,ix+1)]:
    if 0<=ny<mask.shape[0] and 0<=nx<mask.shape[1] and tracked[ny,nx]:
     tracked[ny,nx]=False
     queue.append((ny,nx))
  result.append(length)
 return sorted(result,reverse=True)

depth={}
for f in (3,4,6):
 frame=np.asarray(read(new/f'frame_{f:02}.png')).astype(int)
 for layer in ('skirt_lace','skirt_lace_back','skirt_front','skirt_back'):
  toggled=np.asarray(read(new/f'without_{layer}_{f:02}.png')).astype(int)
  delta=np.abs(frame-toggled).max(axis=2)
  depth[f'{layer}_{f:02}']=int(np.count_nonzero(delta[170:450,580:980]>7))
  assert depth[f'{layer}_{f:02}']>50

joining=np.array_equal(np.asarray(read(new/'frame_01.png')),np.asarray(read(new/'frame_13.png')))
assert joining
unchanged_shoes=all(np.array_equal(np.asarray(read(new/f'frame_{f:02}.png').crop((472,792,1174,916))),np.asarray(read(old/f'frame_{f:02}.png').crop((472,792,1174,916)))) for f in range(1,14))
assert unchanged_shoes
leg_box=(744,203,965,414)
report={
 'closing_render_pixel_identical':joining,
 'shoe_renders_equal_to_v013_at_each_frame':unchanged_shoes,
 'layer_visibility_above_delta_7':depth,
 'front_white_annotated_opaque_pixels_before_after':[int(region_alpha(p/'skirt_lace_04.png',region).sum()) for p in (old/'layers',new)],
 'front_white_lowest_annotated_y_before_after':[int(np.where(region_alpha(p/'skirt_lace_04.png',region))[0].max()+region[1]) for p in (old/'layers',new)],
 'isolated_leg_visible_components_before_after':[count_components(region_alpha(p/'leg_right_04.png',leg_box)) for p in (old/'layers',new)],
}
(root/'render_metrics_v014.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(report,ensure_ascii=False))

