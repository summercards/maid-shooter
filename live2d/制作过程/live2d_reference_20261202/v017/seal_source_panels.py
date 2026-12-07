from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import numpy as np
from scipy import ndimage
from PIL import Image,ImageDraw,ImageFont

root=Path(__file__).resolve().parent
plates=root/'skirt_parts_v017'
plates.mkdir(exist_ok=True)
parts=[('red','front','酒红外裙 · 前片'),('red','back','酒红外裙 · 后片'),
       ('white','front','白色衬裙 · 前片'),('white','back','白色衬裙 · 后片')]
title=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',32)
label=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',23)
dest=Image.new('RGB',(1372,1040),'#151c27')
d=ImageDraw.Draw(dest)
d.text((17,15),'新附件拆分 · 四张独立透明裙片',font=title,fill='#eef2f8')
with ZipFile(root/'skirt_parts_v017.zip','w',compression=ZIP_DEFLATED,compresslevel=6) as z:
    for i,(family,side,caption) in enumerate(parts):
        file=f'{family}_{side}.png'
        image=np.array(Image.open(root/family/(side+'.png')).convert('RGBA'))
        a=image[:,:,3]
        tags,n=ndimage.label(a>=12)
        counts=np.bincount(tags.ravel())
        counts[0]=0
        body=tags==counts.argmax()
        assert body.sum()>50000
        tiny=(a>=12)&~body
        assert tiny.sum()<40
        a[(a<10)|tiny]=0
        assert ndimage.label(a>=12)[1]==1
        good=Image.fromarray(image)
        good.save(plates/file,optimize=True)
        z.write(plates/file,file)
        x,y=17+(i%2)*679,75+(i//2)*467
        d.text((x,y),caption,font=label,fill='#e1e9f4')
        card=Image.new('RGB',(660,422),'#2e3847')
        cg=ImageDraw.Draw(card)
        for yy in range(0,422,20):
            for xx in range(0,660,20):
                if (xx//20+yy//20)%2:
                    cg.rectangle((xx,yy,xx+19,yy+19),fill='#394655')
        good=good.resize((559,420),Image.Resampling.LANCZOS)
        card.paste(good,((660-559)//2,1),good)
        dest.paste(card,(x,y+32))
dest.save(root/'split_parts_preview_v017.png',optimize=True)
p=root/'fit_atlas_v017.py'
s=p.read_text('utf-8-sig').replace("src=root/family/(side+'.png')","src=root/'skirt_parts_v017'/(family+'_'+side+'.png')")
p.write_text(s,encoding='utf8')

