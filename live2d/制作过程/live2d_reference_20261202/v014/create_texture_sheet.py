from pathlib import Path
import hashlib
import json
import math

from PIL import Image, ImageDraw, ImageFont, ImageOps

root=Path(__file__).resolve().parent
source=root/'texture_sheet_sources'
packed=json.loads((source/'index.json').read_text('utf8'))
canvas=Image.new('RGB',(3200,2304),'#141922')
draw=ImageDraw.Draw(canvas)
fonts=Path('C:/Windows/Fonts')
headline=ImageFont.truetype(str(fonts/'msyhbd.ttc'),73)
section=ImageFont.truetype(str(fonts/'msyhbd.ttc'),38)
name_font=ImageFont.truetype(str(fonts/'msyh.ttc'),27)
meta=ImageFont.truetype(str(fonts/'msyh.ttc'),23)
size_font=ImageFont.truetype(str(fonts/'consola.ttf'),22)
used=set()

def draw_type(location,value,font,color='#e7eaf0'):
    draw.text(location,value,font=font,fill=color,anchor='lt')

def block(left,top,width,title,color):
    draw_type((left,top),title,section)
    draw.rounded_rectangle((left,top+53,left+width,top+57),radius=2,fill=color)

def columns(left,width,count,gap=20):
    step=(width+gap)/count
    return [(round(left+j*step),round(left+(j+1)*step-gap)) for j in range(count)]

def checkerboard(width,height):
    image=Image.new('RGBA',(width,height),'#303946')
    brush=ImageDraw.Draw(image)
    size=20
    for y in range(0,height,size):
        for x in range(0,width,size):
            if (x//size+y//size)%2:
                brush.rectangle((x,y,min(x+size-1,width-1),min(y+size-1,height-1)),fill='#3a4553')
    return image

def tile(edges,top,height,key,title,type_override=None):
    assert key not in used,key
    used.add(key)
    x,right=edges
    w=right-x
    p=source/(key+'.png')
    data=packed[key]
    assert hashlib.sha256(p.read_bytes()).hexdigest()==data['sha256']
    im=Image.open(p).convert('RGBA')
    assert list(im.size)==data['size']
    alpha=im.getchannel('A')
    visible=alpha.point(lambda pixel: 255 if pixel>=4 else 0).getbbox()
    assert visible and alpha.getextrema()[0]==0,(key,im.size)
    # Crop only the preview's empty margin. Source pixels are read directly
    # from each baked or hand-painted PNG packed into the Blender file.
    im=im.crop((max(0,visible[0]-3),max(0,visible[1]-3),
                min(im.width,visible[2]+3),min(im.height,visible[3]+3)))
    draw.rounded_rectangle((x,top,right,top+height),radius=15,fill='#232b37',outline='#3f4958',width=2)
    board=checkerboard(w-22,height-89)
    scale=min((board.width-36)/im.width,(board.height-32)/im.height,3.5)
    pic=im.resize((max(1,round(im.width*scale)),max(1,round(im.height*scale))),
                  Image.Resampling.LANCZOS)
    board.alpha_composite(pic,((board.width-pic.width)//2,(board.height-pic.height)//2))
    canvas.paste(board.convert('RGB'),(x+11,top+11))
    draw_type((x+15,top+height-64),title,name_font,'#f2f4f9')
    dim=f"{data['size'][0]} × {data['size'][1]} px"
    draw_type((x+16,top+height-28),dim,size_font,'#aeb8c9')
    if type_override:
        draw.text((right-14,top+height-21),type_override,font=meta,fill='#d7b089',anchor='rm')

m=60
width=3080
draw_type((m,45),'角色贴图总览',headline)
draw_type((m,132),'v014  ·  28 张角色贴图  +  2 张腿部备用贴图  +  2 张特效',meta,'#b8c3d1')

y=194
all8=columns(m,width,8)
skirts=[
 ('skirt_front','酒红外裙 · 前片'),('skirt_back','酒红外裙 · 后片'),
 ('skirt_lace','白色衬裙 · 前片'),('skirt_lace_back','白色衬裙 · 后片'),
 ('skirt_edge','右侧滚边'),('skirt_bow','腰后蝴蝶结'),
 ('pelvis_left','画面左胯'),('pelvis_right','画面右胯')]
block(m,y,all8[5][1]-m,'裙摆','#a85c74')
block(all8[6][0],y,all8[7][1]-all8[6][0],'胯部','#ac796a')
for edges,(key,title) in zip(all8,skirts):
    tile(edges,y+73,350,key,title)

y=648
block(m,y,width,'腿部、短袜与鞋','#ae8f6f')
legs=[
 ('leg_left','画面左腿',None),('leg_right','画面右腿',None),
 ('leg_left_lift','画面左腿 · 抬裙','备用'),('leg_right_lift','画面右腿 · 抬裙','备用'),
 ('sock_left','画面左短袜',None),('sock_right','画面右短袜',None),
 ('shoe_left','画面左鞋',None),('shoe_right','画面右鞋',None)]
for edges,(key,title,optional) in zip(all8,legs):
    tile(edges,y+73,580,key,title,optional)

y=1332
regions=[(60,1007),(1095,1273),(2396,744)]
for (x,w),title,color in zip(regions,['身体与手臂','头发与脸部','枪械与特效'],['#9e7876','#8d829d','#a85c74']):
    block(x,y,w,title,color)
upper=y+73
lower=upper+377
body=[
 ('torso','躯干与上衣'),('neck','颈部'),('arm_far','远侧手臂'),
 ('arm_near','近侧手臂'),('hand_far','远侧手'),('hand_near','近侧手与腕带')]
x,w=regions[0]
for r in (0,1):
    for edges,(key,title) in zip(columns(x,w,3),body[r*3:r*3+3]):
        tile(edges,(upper,lower)[r],357,key,title)
x,w=regions[1]
hair=[('hair_back','后发'),('hair_front','刘海与侧发'),('hair_bow','发饰蝴蝶结')]
for edges,(key,title) in zip(columns(x,w,3),hair):
    tile(edges,upper,357,key,title)
face=[('face','侧脸与耳朵'),('eye','眼睛'),('brow','眉毛'),('mouth','嘴线')]
for edges,(key,title) in zip(columns(x,w,4),face):
    tile(edges,lower,357,key,title)
x,w=regions[2]
tile((x,x+w),upper,357,'gun','枪体与背带')
for edges,(key,title) in zip(columns(x,w,2),[('flash_impact','枪口火花'),('flash_bloom','枪口光晕')]):
    tile(edges,lower,357,key,title)
draw_type((m,2217),'棋盘格标示透明区域。各贴图单独等比缩放，标注为原始像素尺寸。',meta,'#b8c3d1')
assert used==set(packed),(set(packed)-used,used-set(packed))
file=root/'live2d_reference_v014_texture_sheet.png'
canvas.save(file,optimize=True)
with Image.open(file) as check:
    check.verify()
print(json.dumps({'included':len(used),'size':canvas.size,'saved':str(file)},ensure_ascii=True))


