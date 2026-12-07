from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parent
old=root.parent/'v015/live2d_reference_atlas_v015.png'
new=root/'live2d_reference_atlas_v016.png'
old=Image.open(old).convert('RGBA')
new=Image.open(new).convert('RGBA')
layout=json.loads((root.parent/'v015/live2d_reference_atlas_v015.json').read_text('utf8'))
body=json.loads((root/'repaint_stats_v016.json').read_text('utf8'))
layout['atlas_sha256']=body['atlas_sha256']
layout['paint_revision']={'model':body['direct_generator'],'old_sha256':body['source']}
(root/'live2d_reference_atlas_v016.json').write_text(json.dumps(layout,indent=2,ensure_ascii=False)+'\n','utf8')

def board(size):
    art=Image.new('RGB',size,'#2d3644')
    draw=ImageDraw.Draw(art)
    for y in range(0,size[1],18):
        for x in range(0,size[0],18):
            if (x//18+y//18)%2:
                draw.rectangle((x,y,x+17,y+17),fill='#374455')
    return art

sheet=board(new.size)
sheet.paste(new,(0,0),new)
sheet.save(root/'atlas_preview_v016.png',optimize=True)
font='C:/Windows/Fonts/msyh.ttc'
title=ImageFont.truetype(font,34)
label=ImageFont.truetype(font,19)
views=[('酒红外裙前片','skirt_front'),('白衬裙前片','skirt_lace'),('上衣','torso'),
       ('颈部','neck'),('头发','hair_front')]
o=Image.new('RGB',(1556,658),'#121923')
d=ImageDraw.Draw(o)
d.text((18,12),'Image 2 重绘 · 同一图集位置前后对照',font=title,fill='white',anchor='lt')
for j,(which,src) in enumerate([('v015 原图',old),('v016 重绘',new)]):
    y=72+j*282
    for i,(caption,key) in enumerate(views):
        x=18+i*305
        d.text((x,y),which+' · '+caption,font=label,fill='#dfe7f3',anchor='lt')
        tex=src.crop(layout['rectangles'][key]['rect'])
        im=board((285,226))
        gain=min((im.width-18)/tex.width,(im.height-18)/tex.height)
        tex=tex.resize((round(tex.width*gain),round(tex.height*gain)),Image.Resampling.LANCZOS)
        im.paste(tex,((im.width-tex.width)//2,(im.height-tex.height)//2),tex)
        o.paste(im,(x,y+31))
o.save(root/'atlas_paint_comparison_v016.png',optimize=True)

