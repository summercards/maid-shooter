"""Build a labelled, 24 fps phase-two comparison with the real native renders of every source frame."""
import json,csv,subprocess,sys,math,functools
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
P=Path(__file__).resolve().parents[2];D=P/'Stage02/Review';sys.path.insert(0,str(P/'Stage02/Tools'))
from motion import clips
frames=Path(sys.argv[1]);roof_frames=Path(sys.argv[2]);W,H=1440,810
bg='#191923';panel='#282936';muted='#bcb6c8';ink='#f7f0f5';accent='#ff86ad';light='#cfb5f1';rule='#454253'
@functools.lru_cache(maxsize=12)
def font(size):return ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',size)
def text(im,xy,msg,size=22,color=ink,anchor=None):ImageDraw.Draw(im).text(xy,msg,font=font(size),fill=color,anchor=anchor)
def rect(im,box,color):ImageDraw.Draw(im).rectangle(box,fill=color)
def line(im,box,color=rule,w=1):ImageDraw.Draw(im).line(box,fill=color,width=w)
@functools.lru_cache(maxsize=28)
def img(path):
    with Image.open(path) as f:return f.convert('RGBA')
def fit(im,source,box):
    x,y,r,b=box;fac=min((r-x)/source.width,(b-y)/source.height)
    tile=source.resize((round(source.width*fac),round(source.height*fac)),Image.Resampling.LANCZOS)
    im.paste(tile,(int((x+r-tile.width)/2),int((y+b-tile.height)/2)),tile)
def crop_camera(source,anchor):
    box=(anchor-480,18,anchor+480,937)
    region=tuple(round(p*(source.width/1672 if i%2==0 else source.height/941)) for i,p in enumerate(box))
    return source.crop(region)
def new(title,sub):
    im=Image.new('RGB',(W,H),bg);text(im,(37,15),'ROSALIA   /   罗莎莉娅',20,light)
    text(im,(1398,18),'第二阶段  ·  绑定与动作',18,muted,'ra')
    text(im,(35,52),title,35);text(im,(1398,70),sub,18,muted,'rm')
    line(im,(36,111,1402,111))
    return im
def card(im,x,w,title):
    rect(im,(x,133,x+w,700),panel);text(im,(x+15,146),title,22,ink)
    line(im,(x+15,186,x+w-15,186))
def bottom(im,msg,total,local):
    line(im,(36,722,1404,722));text(im,(37,740),msg,20,muted)
    text(im,(1402,742),f'{total//24:02d}s  {total%24:02d}f   /   {local}',19,light,'ra')
    line(im,(37,792,1404,792));line(im,(37,792,37+1367*(total+1)/1920,792),accent,3)
    return im
def nd(name):
    return {'Left':'左视','Right':'右视','Back':'正背'}[name]
viewname={'L':'左视','R':'右视','B':'正背'};centers={'L':1042,'B':983,'R':900}
rows=list(csv.DictReader((D/'十段动作逐帧.csv').open(encoding='utf-8-sig')));data={(row['clip'],int(row['frame'])):row for row in rows}
@functools.lru_cache(maxsize=1)
def roof_samples():
    return {float(x['frame']):x for x in csv.DictReader((D/'左待机屋面四分之一帧.csv').open(encoding='utf-8-sig'))}
q=json.loads((D/'动作源实测.json').read_text())
clips_order=['Idle_Left','Fire_Left','Turn_Left_Back','Idle_Back','Fire_Back','Turn_Back_Right','Idle_Right','Fire_Right','Settle_Left','Settle_Right']
def description(clip):
    kind=clip.split('_')[0]
    return {'Idle':'待机循环','Fire':'连续攻击','Turn':'双向转场','Settle':'到位回摆'}[kind]
def angle(clip):return '左视 → 正背' if clip=='Turn_Left_Back' else '正背 → 右视' if clip=='Turn_Back_Right' else nd(clip.split('_')[1])
def clipframe(name,local):
    n=clips[name]
    if name.startswith('Turn'):
        return (min(55,local) if local<=60 else max(1,116-local))
    return (local-1)%n+1
def combo(v,fast):
    turn='Turn_Left_Back' if v=='L' else 'Turn_Back_Right'
    fs=list(range(1,56,2 if fast else 1))
    if v=='L':fs=fs[::-1]
    tail='Left' if v=='L' else 'Right'
    queue=[(turn,f) for f in fs]
    if fast:queue.extend(('Settle_'+tail,f) for f in range(1,36))
    else:queue.extend(('Idle_'+tail,f) for f in range(1,38))
    while len(queue)<120:
        queue.extend(('Fire_'+tail,f) for f in range(1,13))
    return queue[:120]
combos=[combo('L',False),combo('R',False),combo('L',True),combo('R',True)]
def source(clip,f):return img(frames/f'{clip}_{f:04d}.png')
@functools.lru_cache(maxsize=50)
def body_card(clip,f,ctr):return crop_camera(source(clip,f),ctr).resize((480,460),Image.Resampling.LANCZOS)
def move_card(im,x,img1):
    im.paste(img1,(x+4,208),img1)
def annotate(im,x,y,title,value):
    text(im,(x,y),title,18,muted);text(im,(x,y+32),value,24,ink)
def build(t):
    n=t//120;lf=t%120+1
    if n==0:
        im=new('绑定复核','第一阶段母版定姿  /  本阶段动作 F1')
        for i,v in enumerate('LBR'):
            x=36+i*463;card(im,x,442,viewname[v]+'  ·  同帧对照')
            a=img(P/f'Review/Checks/{v}_render.png')
            b=source('Idle_'+{'L':'Left','B':'Back','R':'Right'}[v],1)
            mix=(1-math.cos(math.pi*(lf-1)/119))/2
            src=crop_camera(a,centers[v]).resize((424,407),Image.Resampling.LANCZOS)
            dst=crop_camera(b,centers[v]).resize(src.size,Image.Resampling.LANCZOS)
            tile=Image.blend(src,dst,mix);im.paste(tile,(x+9,230),tile)
            text(im,(x+20,652),'定姿' if mix<.5 else '动作源 F1',20,light)
        return bottom(im,'三姿原位叠化  ·  动作源相对链接同一可编辑母版',t,'F001')
    if n==15:
        im=new('左待机  /  车顶固定承托','V107 原相机 F1  ·  车辆局部支撑点固定')
        f=(lf-1)%37+1 if lf<=37 else min(37,(lf-38)//2+1) if lf<=111 else 37
        for i,which in enumerate(['free','contact']):
            x=36+i*690;card(im,x,670,'自由动作' if i==0 else '局部承托')
            tile=img(roof_frames/f'{which}_{f:03d}.png')
            fit(im,tile,(x+12,220,x+658,630))
            rr=roof_samples()[f];label=f'胸廓下沉  {float(rr["thorax_down_px"]):.2f} px' if i==0 else f'压缩  {float(rr["pressure_px"]):.2f} px       切向外展  {float(rr["spread_px"]):.2f} px'
            text(im,(x+19,646),label,21,light)
        return bottom(im,'同机位同帧  ·  '+('1× 原速' if lf<=37 else '0.5× 慢放' if lf<=111 else '末帧归位')+'  ·  数值为正交角色面片像素',t,f'F{f:03d}')
    if n<=10:
        clip=clips_order[n-1];f=clipframe(clip,lf);title=angle(clip)+'  /  '+description(clip)
        subtitle=clip+f'    ·    1–{clips[clip]}    /    24 fps'
        note='各段在五秒预览内循环或停留' if not clip.startswith('Turn') else '前半正放，后半反放，两端保留定姿'
    else:
        ci=n-11;clip,f=combos[ci][lf-1];title=('慢移抵达' if ci<2 else '快移抵达')+'  /  '+('左侧' if ci%2==0 else '右侧')
        subtitle='移动 → 待机 → 攻击' if ci<2 else '快速移动 → 回摆 → 攻击'
        note='慢移按原速通过，接同侧待机及连续攻击' if ci<2 else '转场 2× 播放，回摆和攻击恢复 1×'
    row=data[(clip,f)];v=row['view'];ctr=980 if clip.startswith('Turn') else centers[v]
    im=new(title,subtitle);card(im,36,488,'定姿锚点  /  '+viewname[v]);card(im,542,488,'Blender 动作源');card(im,1048,355,'本地采样')
    l=crop_camera(img(P/f'Art/Poses/{v}.png'),ctr).resize((480,460),Image.Resampling.LANCZOS)
    move_card(im,36,l);move_card(im,542,body_card(clip,f,ctr))
    text(im,(1059,204),clip,19,light);annotate(im,1061,253,'当前帧',f'{f:02d}  /  {clips[clip]:02d}')
    if clip.startswith('Fire'):
        annotate(im,1061,351,'枪口火花','开启' if float(row['flash'])>.5 else '关闭');annotate(im,1061,449,'弹壳进度',f'{float(row["case"]):.2f}')
    elif clip.startswith('Turn'):
        annotate(im,1061,351,'当前姿态',viewname[v]);annotate(im,1061,449,'可见面片',row['visible_parts']+' 件')
    else:
        annotate(im,1061,351,'胸廓下沉',f'{float(row["chest_down_px"]):+.2f} px')
        annotate(im,1061,449,'下缘相对胸廓',f'{float(row["lower_relative_px"]):+.2f} px' if v!='B' else '背部遮挡')
    annotate(im,1061,548,'鞋底相对起始姿',f'{float(row["foot_displacement_px"]):.2f} px')
    return bottom(im,note,t,f'F{f:03d}')
if __name__=='__main__':
    dest=D/'Rosalia_第二阶段_动作与衔接.mp4';meta=D/'章节.txt'
    meta.write_text(';FFMETADATA1\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={s}\nEND={e}\ntitle={l}\n' for s,e,l in [(0,5000,'绑定复核'),(5000,55000,'十段动作'),(55000,75000,'快慢衔接'),(75000,80000,'车顶固定承托')]))
    enc=subprocess.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pixel_format','rgb24','-video_size','1440x810','-framerate','24','-i','pipe:0','-f','ffmetadata','-i',str(meta),'-map','0:v','-map_chapters','1','-c:v','libx264','-threads','3','-preset','veryfast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(dest)],stdin=subprocess.PIPE)
    try:
        for t in range(1920):
            if t==1800:
                # A batch render can reach the contact chapter while Blender is still
                # producing its paired original-camera images. The JSON is written last.
                import time
                deadline=time.monotonic()+900
                while not (D/'左待机固定承托.json').exists() and time.monotonic()<deadline:
                    time.sleep(3)
            enc.stdin.write(build(t).tobytes())
            if t%120==0:print('VIDEO',t,flush=True)
    finally:enc.stdin.close()
    assert enc.wait()==0
