from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parent
shots=root/'renders_v022'
def src(f):
    return Image.open(shots/f'frame_{f:02}.png').convert('RGBA')
end=np.abs(np.asarray(src(1)).astype(int)-np.asarray(src(13)).astype(int))
assert np.count_nonzero(end.max(axis=2)>1)==0
ref=Image.open(shots/'v021_authored_06.png').convert('RGBA')
body_rect=(490,74,1307,906)
dress_rect=(605,139,995,447)
paint='#354252'
def plaque(im,crop,w,h):
    p=Image.new('RGB',(w,h),paint)
    t=im.crop(crop)
    ratio=min(w/t.width,h/t.height)
    t=t.resize((int(t.width*ratio),int(t.height*ratio)),Image.Resampling.LANCZOS)
    p.paste(t,((w-t.width)//2,(h-t.height)//2),t)
    return p

font='C:/Windows/Fonts/msyh.ttc'
large=ImageFont.truetype(font,29)
small=ImageFont.truetype(font,19)
board=Image.new('RGB',(1638,828),'#161e29')
pen=ImageDraw.Draw(board)
pen.text((20,16),'v022 · 保留手调峰值，补齐裙摆过渡',font=large,fill='#ecf2f8')
row=[(ref,'v021 手调第 6 帧'),(src(6),'v022 第 6 帧'),(src(6),'第 6 帧 · 全身'),(src(1),'第 1 帧')]
for i,(im,text) in enumerate(row):
    x=20+i*404
    pen.text((x,70),text,font=small,fill='#e1e7f0')
    board.paste(plaque(im,body_rect if i==2 else dress_rect,388,332),(x,104))
for i,f in enumerate((3,5,7,9)):
    x=20+i*404
    pen.text((x,459),f'第 {f} 帧',font=small,fill='#e1e7f0')
    board.paste(plaque(src(f),dress_rect,388,332),(x,493))
board.save(root/'blender_waist_transition_v022.png',optimize=True)
previews=[plaque(src(f),body_rect,695,695) for f in range(1,13)]
previews[0].save(root/'cycle_preview_v022.webp',save_all=True,append_images=previews[1:],duration=[42,42,41]*4,loop=0,quality=92)
(root/'render_boundary_v022.json').write_text(json.dumps({'first_vs_closing_rgba_exact':bool((end==0).all()),
    'first_vs_closing_max_channel_difference':int(end.max()),'rendered_frames':13},indent=2),'utf8')
print(json.dumps({'loop_rgb_peak_difference':int(end.max())}))

