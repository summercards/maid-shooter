from pathlib import Path
import json,math
import cv2
from PIL import Image,ImageDraw,ImageFont
import numpy as np

root=Path(__file__).resolve().parent
sheet=Image.open(root.parent/'v018/live2d_reference_atlas_v018.png').convert('RGBA')
layout=json.loads((root/'skirt_targets_v019.json').read_text('utf8'))
record=json.loads((root/'native_qa_v019.json').read_text('utf8'))
font='C:/Windows/Fonts/msyh.ttc'
big=ImageFont.truetype(font,31)
medium=ImageFont.truetype(font,19)
caption=ImageFont.truetype(font,17)
mono=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',18)
keys={'skirt_front':'酒红外裙前片','skirt_back':'酒红外裙后片','skirt_lace':'白衬裙前片','skirt_lace_back':'白衬裙后片'}

def make_bg(wh):
    unt=Image.new('RGB',wh,'#343f4d')
    p=ImageDraw.Draw(unt)
    for y in range(0,wh[1],18):
        for x in range(0,wh[0],18):
            if (x//18+y//18)%2:p.rectangle((x,y,x+17,y+17),fill='#3e4b59')
    return unt

def snug(im,pad=3):
    x,y,r,b=im.getchannel('A').getbbox()
    return im.crop((max(0,x-pad),max(0,y-pad),min(im.width,r+pad),min(im.height,b+pad)))

def panel(im,size):
    im=im.copy()
    gain=min((size[0]-18)/im.width,(size[1]-18)/im.height)
    nw,nh=round(im.width*gain),round(im.height*gain)
    im=im.resize((nw,nh),Image.Resampling.LANCZOS)
    background=make_bg(size)
    ox,oy=(size[0]-nw)//2,(size[1]-nh)//2
    background.paste(im,(ox,oy),im)
    return background,(ox,oy),gain

big_board=Image.new('RGB',(1444,958),'#131a24')
d=ImageDraw.Draw(big_board)
d.text((19,15),'第 1 帧 · PNG 原轮廓和低密度裙片对照',font=big,fill='#f0f3f9')
metrics={}
for j,(key,tag) in enumerate(keys.items()):
    x=18+j*355
    box=layout[key]
    l,t,r,b=box['atlas_rect']
    tex=sheet.crop((l,t,r,b))
    rendered=Image.open(root/'render_v019'/f'{key}_01.png').convert('RGBA')
    data=np.asarray(rendered)[:,:,3]
    w,h=rendered.size
    angle=math.radians(box['angle_deg'])
    m=np.array([[math.cos(angle),-math.sin(angle)],[math.sin(angle),math.cos(angle)]])*box['scale']
    ref=np.array([box['alpha_left'],box['alpha_top']])
    pivot=np.array(box['pivot_uv'])
    tform=np.array([box['left'],box['top']])+box['scale']*(pivot-ref)+m@(np.array([l+.5,t+.5])-pivot)-.5
    transform=np.column_stack([m,tform])
    expect=cv2.warpAffine(np.asarray(tex)[:,:,3],transform,(w,h),flags=cv2.INTER_LINEAR)
    src=expect>=128
    dst=data>=128
    ov=np.count_nonzero(src&dst)/np.count_nonzero(src|dst)
    metrics[key]={'rendered_alpha_iou':round(ov,6),'cutoff_128_difference_pixels':int(np.count_nonzero(src!=dst))}
    assert ov>.985,(key,ov)
    title=tag+' · '+str(record['parts'][key]['count'])+' 顶点'
    d.text((x,67),title,font=medium,fill='#e5edf6')
    base,_,_=panel(tex,(333,228))
    big_board.paste(base,(x,103))
    d.text((x,341),'图集 PNG · 等比显示',font=caption,fill='#bac7d6')
    grouped,_,_=panel(snug(rendered), (333,228))
    big_board.paste(grouped,(x,373))
    d.text((x,611),'Blender · 第 1 帧独立实渲',font=caption,fill='#bac7d6')
    grid,(px,py),gain=panel(tex,(333,228))
    draw=ImageDraw.Draw(grid)
    spans=[]
    for u,high,low in box['columns_uv']:
        span=[(px+gain*(u-l),py+gain*(high+(low-high)*step-t)) for step in box['rows']]
        draw.line(span,fill='#dfad5a',width=1)
        spans.append(span)
    for j1 in range(1,len(spans)):
        for r1 in range(len(box['rows'])):
            draw.line([spans[j1-1][r1],spans[j1][r1]],fill='#dfad5a',width=1)
            if r1>0:
                line=[spans[j1-1][r1-1],spans[j1][r1]] if (j1+r1)%2 else [spans[j1-1][r1],spans[j1][r1-1]]
                draw.line(line,fill='#dfad5a',width=1)
    big_board.paste(grid,(x,645))
    d.text((x,884),'蒙皮网格 · 轮廓由透明贴图确定',font=caption,fill='#bac7d6')
big_board.save(root/'png_uv_alignment_v019.png',optimize=True)
record['silhouette']=metrics
(root/'combined_qa_v019.json').write_text(json.dumps(record,indent=2),encoding='utf8')
print(json.dumps(metrics))

motion=Image.new('RGB',(1120,496),'#141b24')
draw=ImageDraw.Draw(motion)
draw.text((20,12),'Blender 实渲 · 第 1 帧和裙骨抬摆验证',font=big,fill='#edf2f9')
for j,f in enumerate((1,6)):
    x=20+j*550
    draw.text((x,61),f'第 {f} 帧'+(' · 原比例' if f==1 else ' · 裙骨驱动'),font=medium,fill='#dce6f1')
    im=Image.open(root/'render_v019'/f'frame_{f:02}.png').convert('RGBA').crop((607,139,993,447))
    im=im.resize((492,393),Image.Resampling.LANCZOS)
    background=Image.new('RGB',(526,407),'#394555')
    background.paste(im,(17,7),im)
    motion.paste(background,(x,89))
motion.save(root/'blender_skin_pose_v019.png',optimize=True)

