"""Assemble the four-chapter review from the registered art, native camera and actual Blender frames."""
import functools, json, math, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
P=Path(__file__).resolve().parents[1];A=P/'Art';R=P/'Review';D=R/'Checks';C=R/'Car'
seq=Path(sys.argv[1])
W,H=1920,1080
BG='#171721';PANEL='#252633';PANEL2='#292b39';INK='#f7eff6';MUTED='#bcb8ca';ROSE='#ff709f';LILAC='#c3a7ef';RULE='#444152';GOLD='#e6c98d'
fontfiles={'cn':'/System/Library/Fonts/Hiragino Sans GB.ttc','latin':'/System/Library/Fonts/Times.ttc','mono':'/System/Library/Fonts/SFNSMono.ttf'}
@functools.lru_cache(maxsize=64)
def font(size,style='cn'):return ImageFont.truetype(fontfiles[style],size)
def text(im,xy,s,size=26,color=INK,style='cn',anchor=None):
    ImageDraw.Draw(im).text(xy,s,font=font(size,style),fill=color,anchor=anchor)
def line(im,points,color=RULE,width=1):ImageDraw.Draw(im).line(points,fill=color,width=width)
def rect(im,box,fill=PANEL):ImageDraw.Draw(im).rectangle(box,fill=fill)
@functools.lru_cache(maxsize=180)
def load(path):
    with Image.open(path) as f:return f.convert('RGBA')
def put(im,tile,xy):
    if tile.mode=='RGBA':im.paste(tile,xy,tile)
    else:im.paste(tile,xy)
def fit(im,tile,box,bg=None,up=True):
    x,y,r,b=box
    if bg:rect(im,box,bg)
    scale=min((r-x)/tile.width,(b-y)/tile.height)
    if not up:scale=min(1.,scale)
    t=tile.resize((max(1,round(tile.width*scale)),max(1,round(tile.height*scale))),Image.Resampling.LANCZOS)
    pos=(int((x+r-t.width)/2),int((y+b-t.height)/2));put(im,t,pos)
    return pos,t.size
views='LBR';ZH={'L':'左视','B':'正背','R':'右视'}
centers={'L':1043,'B':983,'R':899}
def camera(im,tile,box,v,span=(847,919),cy=478):
    x=centers[v];w,h=span;kx=tile.width/1672;ky=tile.height/941
    crop=(round((x-w/2)*kx),round((cy-h/2)*ky),round((x+w/2)*kx),round((cy+h/2)*ky))
    return fit(im,tile.crop(crop),box)
def grid(im,box):
    x,y,r,b=box;rect(im,box)
    for yy in range(y+80,b,80):line(im,[(x,yy),(r,yy)],'#2d2e3c')
    for xx in range(x+80,r,80):line(im,[(xx,y),(xx,b)],'#2d2e3c')
def top(title,chapter,subtitle=''):
    im=Image.new('RGB',(W,H),BG)
    text(im,(52,22),'ROSALIA',29,LILAC,'latin');text(im,(210,23),'罗莎莉娅  /  第一阶段',23,MUTED)
    text(im,(1866,25),f'可动基础模型    ·    R01    /    {chapter}',22,MUTED,anchor='ra')
    text(im,(51,63),title,43)
    if subtitle:text(im,(1866,91),subtitle,23,MUTED,anchor='rm')
    line(im,[(52,140),(1868,140)],RULE)
    return im
def lower(im,chapter,note,t,local=None):
    line(im,[(52,983),(1868,983)])
    text(im,(53,1000),chapter,25,LILAC);text(im,(405,1000),note,24,MUTED)
    stamp=f'{t//24:02d}s  {t%24:02d}f'
    if local is not None:stamp=f'F{local:03d}   /   '+stamp
    text(im,(1866,1007),stamp,23,INK,'mono',anchor='ra')
    line(im,[(52,1061),(1868,1061)],RULE,2)
    line(im,[(52,1061),(52+int(1816*(t+1)/1440),1061)],ROSE,3)
    return im
def panel(im,box,title,tag=''):
    x,y,r,b=box;grid(im,box);text(im,(x+20,y+11),title,28)
    if tag:text(im,(r-15,y+20),tag,19,LILAC,anchor='ra')
def mark(im,x,y,label,side=1,dy=0):
    d=ImageDraw.Draw(im);d.ellipse((x-5,y-5,x+5,y+5),fill=ROSE,outline=INK,width=1)
    d.line([(x,y),(x+side*20,y+dy),(x+side*53,y+dy)],fill=ROSE,width=2)
    tx=x+side*58;text(im,(tx,y+dy),label,19,INK,anchor='lm' if side>0 else 'rm')

parts=json.loads((A/'slots.json').read_text());pivs=json.loads((A/'pivots.json').read_text())
quality=json.loads((D/'实渲轮廓.json').read_text());checks=json.loads((D/'母版重开.json').read_text())
plates={v:load(A/f'Poses/{v}.png') for v in views};renders={v:load(D/f'{v}_render.png') for v in views}
pieces={v:[(t,load(P/t['source'])) for t in parts if t['view']==v] for v in views}
columns=[(52,162,644,939),(665,162,1257,939),(1278,162,1870,939)]

def trio(proof=False):
    im=top('三视角定姿' if not proof else '绑定极值与归位','01 / 04' if not proof else '04 / 04','V091 正交机位  ·  同一比例尺')
    for (x,y,r,b),v in zip(columns,views):
        desc={'L':'图 1 全身','B':'两侧推定','R':'图 2 全身'}[v] if not proof else f'{checks["views"][v]} 个面片'
        panel(im,(x,y,r,b),ZH[v],desc)
        if not proof:
            camera(im,plates[v],(x+12,240,r-12,874),v)
            line(im,[(x+20,876),(r-20,876)],RULE)
            footer={'L':'向画面右侧持物，左半近像校色','B':'后发、双肩遮挡与裙褶按两侧推定','R':'向画面左侧持物，保留腰链与十字坠'}[v]
            text(im,(x+18,892),footer,21,MUTED)
    return im
def sources():
    im=top('原始参考与正背依据','01 / 04','图 1 左视  ·  图 2 右视')
    panel(im,(52,162,891,940),'图 1','1670 × 941')
    ref=load(P/'References/01_Left.jpg');ref=ref.copy()
    ImageDraw.Draw(ref).rectangle((730,50,1534,930),outline='#c13c78',width=5)
    fit(im,ref,(66,259,877,795))
    text(im,(73,828),'右半全身定姿',29);text(im,(73,873),'左半近像核对眼色、玫瑰发结与随身道具。',23,MUTED)
    panel(im,(912,162,1332,940),'图 2','1086 × 1448')
    fit(im,load(P/'References/02_Right.jpg'),(931,230,1314,836))
    text(im,(932,859),'鞋带、卷发和腰链取自原图。',22,MUTED)
    panel(im,(1353,162,1870,940),'正背','推定标注')
    tile=plates['B'].crop((688,34,1113,445));pos,size=fit(im,tile,(1368,255,1851,729))
    for px,py,title,sgn,dy in [(818,127,'发束走向',-1,-24),(997,183,'后肩',1,-24),(934,310,'后腰裙褶',-1,35)]:
        xx=round(pos[0]+(px-688)*size[0]/425);yy=round(pos[1]+(py-34)*size[1]/411);mark(im,xx,yy,title,sgn,dy)
    text(im,(1375,791),'持物位于躯干前方。',23,MUTED);text(im,(1375,832),'坠饰在后腰结的画面左侧。',23,MUTED)
    return im

def explode(v,strength,kind='wide',mark_laps=False):
    im=Image.new('RGBA',(1672,941))
    for t,layer in pieces[v]:
        n=t['name'];x,y,w,h=t['rect'];sg=-1 if v=='R' else 1
        if kind=='wide':
            if n.startswith('Hair'):dx,dy=-sg*(44 if 'Trail' in n or 'Curl' in n else 15),-53 if 'Rose' not in n else -93
            elif n in ('Prop','Hand.Far','Hand.Near'):dx,dy=sg*75,-11 if n=='Prop' else 17
            elif n.startswith(('Sleeve','UpperArm','Arm.')):dx,dy=sg*48,27
            elif n.startswith(('Waist','Chain')):dx,dy=9,-48
            elif n.startswith('Skirt.Outer'):dx,dy=(-46 if n.endswith('L') else 46),-24
            elif n.startswith('Leg'):dx,dy=(-19 if n.endswith('L') else 19),20
            elif n.startswith('Shoe'):dx,dy=(-19 if n.endswith('L') else 19),40
            elif n=='Head':dx,dy=sg*17,-25
            else:dx=dy=0
        else:
            dx=dy=0
            if v=='L' and n.startswith(('Sleeve.Near','Hand.Near')):dx,dy=1,-8
            elif v=='B' and n=='Waist.Bow':dx,dy=-2,-8
            elif v=='R' and n.startswith('Skirt.Outer'):dx,dy=0,-10
        if mark_laps and strength>0:
            mask=np.array(load(P/t['source'].replace('.png','_mask.png')))[:,:,0]==120
            ir=np.array(layer);ir[mask,:3]=np.uint8(ir[mask,:3]*(1-strength*.8)+np.array([252,185,86])*strength*.8)
            layer=Image.fromarray(ir)
        im.alpha_composite(layer,(round(x+strength*dx),round(y+strength*dy)))
    return im
def ease(f):return math.sin(math.pi*(f-1)/119)**2
def layers_base():
    im=top('原位拼回与拆件','02 / 04','左视  ·  22 件')
    for box,title,tag in [((52,163,947,943),'同画布定稿','原图可见像素'),((969,163,1870,943),'RGBA 分件','拆开 → 原位')]:
        panel(im,box,title,tag)
    camera(im,plates['L'],(81,228,918,895),'L',span=(1000,1020),cy=480)
    return im
def lap_base():
    im=top('抬起遮挡层，检查搭口','02 / 04','金色标出揭开的补画')
    for v,bx,lab in zip(views,columns,['手腕与袖口','后腰结与裙腰','外裙与里衬']):
        panel(im,bx,ZH[v],lab)
        text(im,(bx[0]+18,224),'原位',21,MUTED);text(im,(bx[0]+18,593),'抬层／归位',21,MUTED)
    return im
lapbox={'L':(1224,272,1375,374),'B':(790,184,1021,317),'R':(850,289,1075,432)}
def atlas_frame():
    im=top('两张固定 UV 图集','03 / 04','1024 × 1024 / 页  ·  RGBA8 彩页  ·  RGBA16 部件 ID')
    for page,(x,y,r,b) in enumerate([(52,162,947,944),(969,162,1870,944)],1):
        panel(im,(x,y,r,b),f'第 {page} 页',('左视 + 正背' if page==1 else '右视'))
        text(im,(x+20,887),f'{41 if page==1 else 23} 个格位    ·    3 px 外扩    ·    Alpha 差异 0 px',22,MUTED)
    return im
atlas_pairs={}
for page in (1,2):
    pair=[]
    for kind in ('Color','ID'):
        rgba=load(P/f'Textures/Rosalia_{page}_{kind}.png');pane=Image.new('RGB',rgba.size,PANEL2);put(pane,rgba,(0,0))
        for t in (p for p in parts if p['page']==page):
            x,y,w,h=t['slot'];ImageDraw.Draw(pane).rectangle((x-2,y-2,x+w+1,y+h+1),outline='#504e5f',width=1)
        pair.append(pane.resize((630,630),Image.Resampling.LANCZOS))
    atlas_pairs[page]=pair

def details():
    im=top('细边、持握与纹样','03 / 04','上排装箱前  ·  下排固定 UV 实渲')
    zones=[('L',(1090,78,1265,218),'发饰与发丝'),('L',(1240,244,1439,365),'持物与指尖'),('R',(735,485,993,680),'花纹与袜口')]
    for bx,(v,roi,name) in zip(columns,zones):
        x,y,r,b=bx;panel(im,bx,name,ZH[v]);pair=Image.new('RGB',(int((r-x)-30),598),PANEL2)
        for j,img in enumerate((plates[v],renders[v])):
            cut=img.crop(roi);fit(pair,cut,(0,j*300,pair.width,j*300+284));text(pair,(9,j*300+8),'装箱前' if j==0 else '固定 UV',20,LILAC)
        im.paste(pair,(x+15,245));text(im,(x+18,878),f'本视角轮廓交并比  {quality[v]["silhouette_iou"]*100:.2f}%',22,MUTED)
    return im
def pair_base(v):
    im=top('三姿定稿与母版实渲','04 / 04','V091 Review Camera  ·  1672 × 941  ·  无光照')
    for box,title,img in [((52,162,947,941),'三姿定稿',plates[v]),((969,162,1870,941),'Blender 母版实渲',renders[v])]:
        panel(im,box,title,ZH[v]);x,y,r,b=box;camera(im,img,(x+22,223,r-22,923),v)
    return im
def solo_base():
    im=top('胸廓固定，主体与下缘分别试摆','04 / 04','独立试摆回放  ·  0.5×')
    for v,box in [('L',(52,162,947,941)),('R',(969,162,1870,941))]:
        panel(im,box,ZH[v],'同机位局部')
        x,y,r,b=box;text(im,(x+23,232),'静止',22,MUTED);text(im,(x+23,584),'单骨位移',22,MUTED)
        roi=solo_roi[v];fit(im,renders[v].crop(roi),(x+70,255,r-53,564))
    return im
solo_roi={'L':(1033,215,1282,412),'R':(764,218,1012,385)}
def car_frame(v):
    cn={'L':'左视','B':'正背','R':'右视'}[v];n={'L':1,'B':217,'R':88}[v]
    im=top('原车、原挂点、原机位','04 / 04',f'Coastal Run V107   ·   {cn}   ·   原镜头 F{n:04d}')
    for box,nm,key in [((52,162,947,945),'原角色','original'),((969,162,1870,945),'罗莎莉娅','Rosalia')]:
        x,y,r,b=box;panel(im,box,nm,'1920 × 1080')
        actual=load(C/f'{v}_{key}.png');fit(im,actual,(x+12,226,r-12,713))
        # Use the same source-space crops in each baseline / replacement pair.
        crops={'L':[(295,847,475,1003),(645,461,901,638)],'B':[(649,856,835,1023),(1117,829,1320,1003)],'R':[(1528,876,1795,1078),(1240,441,1518,625)]}[v]
        for j,roi in enumerate(crops):
            left=x+18+j*int((r-x-32)/2);right=left+int((r-x-44)/2)
            fit(im,actual.crop(roi),(left,747,right,912),bg=PANEL2)
        text(im,(x+22,916),'车厢脚位',17,MUTED);text(im,(x+int((r-x)/2)+8,916),'另一侧脚位' if v=='B' else '前身与车顶',17,MUTED)
    return im

bases=[trio(),sources(),layers_base(),lap_base(),atlas_frame(),details(),None,trio(True),solo_base()]+[car_frame(v) for v in views]
# The exported pose plate also serves as a human-readable handoff image.
poster=bases[0].copy();lower(poster,'三视角定姿','图 1 左视  /  正背推定  /  图 2 右视',0);poster.save(R/'三姿定稿.png')
source_plate=bases[1].copy();lower(source_plate,'依据与推定','两张原图保存在 References',120);source_plate.save(R/'三姿依据.png')
pairs={v:pair_base(v) for v in views}
for v,bx in zip(views,columns):
    x,y,r,b=bx;fit(bases[3],plates[v].crop(lapbox[v]),(x+20,266,r-20,539))
chapnames=['三姿与原图','拆件与补画','图集与 UV','母版与绑定']
def build(t):
    segment=t//120;f=t%120+1;ch=0 if segment<2 else 1 if segment<4 else 2 if segment<6 else 3
    im=bases[segment].copy() if segment!=6 else pairs[views[(f-1)//40]].copy()
    local=None
    if segment==0:note='定姿按同一画幅与比例尺展示'
    elif segment==1:note='玫红框标出图 1 采用的全身像'
    elif segment==2:
        amount=ease(f);camera(im,explode('L',amount),(995,228,1844,895),'L',span=(1000,1020),cy=480)
        note='原位重叠时，三姿 RGBA 最大差值均为 0';local=f
    elif segment==3:
        strength=ease(f)
        for v,bx in zip(views,columns):
            x,y,r,b=bx;frame=explode(v,strength,'lift',True)
            fit(im,frame.crop(lapbox[v]),(x+20,633,r-20,902))
        note='袖口与后腰结抬起 8 px，右外裙抬起 10 px';local=f
    elif segment==4:
        w=min(1,max(0,(f-36)/18))*min(1,max(0,(111-f)/15))
        for page,left in ((1,185),(2,1103)):
            a,b=atlas_pairs[page];im.paste(Image.blend(a,b,w),(left,239))
        note='部件 ID 最近邻采样，透明边与彩页逐像素对位'
    elif segment==5:note='同一原画区域对照，保留线稿、玫瑰纹样与透明发梢'
    elif segment==6:
        name=views[(f-1)//40];note=f'{ZH[name]}  ·  原画与实渲共用相机与裁切'
    elif segment==7:
        for v,bx in zip(views,columns):
            x,y,r,b=bx
            with Image.open(seq/f'{v}_{f:04d}.png') as frame:camera(im,frame,(x+12,239,r-12,874),v)
        label='肩肘与握持' if f<=20 else '屈膝与脚底' if f<=40 else '骨盆侧移' if f<=60 else '头轴与发束' if f<=80 else '衣摆与卷发' if f<=100 else '胸部单骨' if f<120 else '归位'
        note=f'{label}  ·  原速 24 fps  ·  每视角 120 帧';local=f
    elif segment==8:
        # Repeat the last 20 real probe frames at half speed.
        idx=101+((f-1)//2)%20
        for v,(x,_,r,_) in [('L',(52,0,947,0)),('R',(969,0,1870,0))]:
            with Image.open(seq/f'{v}_solo_{idx:04d}.png') as frame:
                roi=solo_roi[v];scaled=tuple(round(p*(frame.width/1672 if i%2==0 else frame.height/941)) for i,p in enumerate(roi))
                fit(im,frame.crop(scaled),(x+70,605,r-53,913))
        note=('主体独立位移' if idx<=110 else '下缘独立位移')+'  ·  相邻面片最大位移 0 px';local=idx
    else:
        view=views[segment-9];local={'L':1,'B':217,'R':88}[view]
        note='新旧实例世界矩阵与镜头矩阵差值均为 0' if view!='R' else '右视近侧鞋底超出原画框，完整脚位见三姿图'
    return lower(im,chapnames[ch],note,t,local)

if __name__=='__main__':
    dest=R/'Rosalia_第一阶段_四章对照.mp4'
    with tempfile.TemporaryDirectory() as tmp:
        meta=Path(tmp)/'chapters.txt'
        breaks=[0,10000,20000,30000,60000]
        meta.write_text(';FFMETADATA1\ntitle=罗莎莉娅 · 第一阶段\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={breaks[i]}\nEND={breaks[i+1]}\ntitle={title}\n' for i,title in enumerate(chapnames)))
        cmd=['ffmpeg','-nostdin','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size',f'{W}x{H}','-framerate','24','-i','pipe:0','-f','ffmetadata','-i',str(meta),'-map','0:v','-map_metadata','1','-map_chapters','1','-c:v','libx264','-pix_fmt','yuv420p','-preset','fast','-crf','18','-g','48','-movflags','+faststart',str(dest)]
        enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        try:
            for t in range(1440):
                frame=build(t);enc.stdin.write(frame.tobytes())
                if t%120==0:print('encoded',t,flush=True)
        finally:enc.stdin.close()
        if enc.wait()!=0:raise RuntimeError('MP4 encoding failed')
    print('saved',dest)
