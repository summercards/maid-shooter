"""Rosalia R05 review. Compose only the source and single-layer EEVEE renders."""
import csv,functools,hashlib,json,subprocess,shutil,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import cv2
from locks import ROOT,OLD,CHECKS,NAMES,LABELS,key,save_json
from motion import clips,combo
D=ROOT/'Review'
cache,prior=map(Path,sys.argv[1:3])
W,H=1280,720
ff=shutil.which('ffmpeg') or str(Path.home()/'.local/bin/ffmpeg')
ink='#f6f4f7'
quiet='#c0bece'
base='#191a23'
panel='#343543'
rule='#515464'
rose='#f5a9c6'
colors={'Thread':'#ffc276','Air':'#79e0e2','Core':'#a8bafe','Wave':'#ff9fbe','Spiral':'#bfe59b'}
order=['Thread','Air','Core','Wave','Spiral']
labelled={'Left':'左视','Right':'右视','Back':'正背'}
poses=['Left','Back','Right']
local={'Left':(745,12,1339,406),'Back':(643,4,1098,307),'Right':(729,35,1254,385)}
studies={'Left':'Settle_Left','Back':'Idle_Back','Right':'Settle_Right'}
parts={'Left':(771,64,1233,316),'Back':(686,58,984,269),'Right':(835,88,1223,332)}
angles=json.loads((CHECKS/'逐帧骨链位置.json').read_text())
movement=json.loads((CHECKS/'长发测量.json').read_text())['movement']
front=['Settle_Left','Settle_Right']
body=['Idle_'+p for p in poses]+['Fire_'+p for p in poses]+['Turn_Left_Back','Turn_Back_Right']
combo_plan=[(p,quick) for quick in (True,False) for p in ('Left','Right')]
def title(n):
    if n.startswith('Turn'):
        return '左视与正背互转' if n=='Turn_Left_Back' else '正背与右视互转'
    kind,side=n.split('_')
    return labelled[side]+dict(Settle='到位回摆',Fire='连续攻击',Idle='待机')[kind]
chapters=[title(n) for n in front]+['三视角单层动画']+[labelled[p]+'骨链慢放' for p in poses]+[title(n) for n in body]+[labelled[s]+('快移衔接' if quick else '慢移衔接') for s,quick in combo_plan]
cv2.setNumThreads(1)

@functools.lru_cache()
def font(pt,bold):
    return ImageFont.truetype('/System/Library/Fonts/Hiragino Sans GB.ttc',pt,index=int(bold))
def txt(im,xy,text,size=18,color=ink,bold=False,anchor='lt'):
    ImageDraw.Draw(im).text(xy,text,fill=color,font=font(size,bold),anchor=anchor)
def tile(im,box,shade=panel):
    ImageDraw.Draw(im).rounded_rectangle(box,radius=9,fill=shade)
def line(im,a,b,shade=rule,w=1):
    ImageDraw.Draw(im).line([a,b],fill=shade,width=w)
def surface(title,tag):
    im=Image.new('RGB',(W,H),base)
    txt(im,(28,22),'罗莎莉娅   /   长卷发动态验收     •     R05',17,rose)
    txt(im,(27,55),title,32,ink,True)
    txt(im,(1252,68),tag,18,quiet,False,'rt')
    return im

@functools.lru_cache(32)
def source(folder,mode,name,f,box,lock=None):
    suffix='_'+lock if lock else ''
    path=folder/mode/f'{name}_{f:04d}{suffix}.png'
    with Image.open(path) as frame:
        dx=600 if frame.width<1000 else 0
        return frame.crop((box[0]-dx,box[1],box[2]-dx,box[3])).convert('RGBA')
def paste(im,src,rect):
    x,y,r,b=rect
    scale=min((r-x)/src.width,(b-y)/src.height)
    w,h=round(src.width*scale),round(src.height*scale)
    at=(x+(r-x-w)//2,y+(b-y-h)//2)
    resized=cv2.resize(np.asarray(src),(w,h),interpolation=cv2.INTER_LINEAR if scale>=1 else cv2.INTER_AREA)
    overlay=Image.fromarray(resized)
    im.paste(overlay,at,overlay)
    return np.array(at),np.array([w/src.width,h/src.height])
def graph(im,name,f,lock,box,registration,thick=2):
    place,scale=registration
    points=angles[name][str(f)][key(name.split('_')[-1][0],lock)]['screen']
    arc=[tuple(np.rint(place+(np.array(pt)-box[:2])*scale).astype(int)) for pt in points]
    d=ImageDraw.Draw(im)
    for weight,tint in [(thick+2,'#302638'),(thick,colors[lock])]:
        d.line(arc,fill=tint,width=weight,joint='curve')
    for i,(x,y) in enumerate(arc):
        radius=thick+(3 if i==0 else 2 if i==6 else 1)
        d.ellipse((x-radius,y-radius,x+radius,y+radius),fill=colors[lock],outline='#241b2a',width=1)

def layer_card(im,place,side,name,f,lock,show):
    x,y,w,h=place
    tile(im,(x,y,x+w,y+h))
    box=parts[side]
    art=source(cache,'split',name,f,box,lock)
    reg=paste(im,art,(x+4,y+6,x+w-4,y+h-6))
    if show:graph(im,name,f,lock,box,reg,1)

def grid(t=None):
    still=t is None
    w,h=(1872,1090) if still else (W,H)
    im=Image.new('RGB',(w,h),base)
    txt(im,(28,23),'罗莎莉娅   /   R05      •      15 束长卷发     90 根骨骼',21 if still else 17,rose)
    txt(im,(27,61 if still else 49),'三视角长发分层与骨链' if still else '分层慢放',38 if still else 29,ink,True)
    txt(im,(w-29,75 if still else 60),'发根连接头部，每束六节，按远近顺序排列' if still else '左、右回摆  /  正背待机     0.5 倍速',22 if still else 17,quiet,False,'rt')
    start=326 if still else 97
    pad,gap=(27,12) if still else (25,9)
    col=(w-start-pad+gap)//5
    row=278 if still else 163
    y0=186 if still else 137
    for j,lock in enumerate(order):
        x=start+j*col
        txt(im,(x+5,y0-(43 if still else 30)),LABELS[lock],24 if still else 18,colors[lock],True)
        txt(im,(x+col-gap-5,y0-(39 if still else 28)),lock,19 if still else 15,quiet,False,'rt')
    for i,side in enumerate(poses):
        name=studies[side]
        f=1 if still else 1+(t//2)%(clips[name]-1)
        y=y0+i*row
        if still:
            name='Idle_'+side
            tile(im,(pad,y,start-gap,y+row-gap),'#2b2c39')
            txt(im,(pad+12,y+13),labelled[side],23,ink,True)
            box=local[side]
            paste(im,source(cache,'native',name,1,box),(pad+4,y+45,start-gap-5,y+row-gap-3))
        else:
            txt(im,(27,y+54),labelled[side],19,ink,True)
            txt(im,(28,y+86),f'F{f:02d}',15,quiet)
        for j,lock in enumerate(order):
            layer_card(im,(start+j*col,y,col-gap,row-gap),side,name,f,lock,still)
    txt(im,(28,h-(48 if still else 70)),'单层取自绑定工程，圆点标记真实关节。暗部和搭口在合成时由相邻发束或发饰遮挡。' if still else '五列均为单独渲染。看亮色细卷先展开，底层跟随，远端再回卷。',21 if still else 18,quiet)
    return im

def study(side,t):
    name=studies[side]
    f=min(clips[name],1+t//3)
    tx='待机' if side=='Back' else '回摆'
    im=surface(labelled[side]+'骨链慢放',tx+f'    /    F{f:02d}    /    1/3 倍速')
    box=local[side]
    tile(im,(27,112,708,606))
    reg=paste(im,source(cache,'native',name,f,box),(30,115,705,603))
    for lock in ['Thread','Wave']:
        graph(im,name,f,lock,box,reg,2)
    for j,lock in enumerate(('Wave','Thread')):
        y=112+252*j
        tile(im,(722,y,1252,y+242))
        txt(im,(738,y+14),LABELS[lock],19,colors[lock],True)
        record=movement[name][key(side[0],lock)]
        p=record['joint_peak_frames']
        txt(im,(1236,y+16),f'首节 F{p[0]:02d}     末节 F{p[-1]:02d}',17,ink,False,'rt')
        b=parts[side]
        reg=paste(im,source(cache,'split',name,f,b,lock),(730,y+36,1248,y+239))
        graph(im,name,f,lock,b,reg,2)
    txt(im,(29,633),'右侧标注首、末节相对头部向上转动的峰值帧。骨链依次转动，卷梢最后跟上。',18,quiet)
    return im

def sequence(n,t):
    N=clips[n]
    if n.startswith('Turn'):
        return [(i,False,'正放') for i in range(1,N+1)][t] if t<N else (55,False,'换向') if t<60 else (55-(t-60),True,'反放') if t<115 else (1,True,'归位')
    if n.startswith('Settle'):
        if t<N:return (t+1,False,'原速')
        return (min(35,1+(t-N)//2),False,'半速' if t<105 else '归位')
    if n.startswith('Idle'):
        return (t%(N-1)+1,False,'原速循环')
    return (1+t%12,False,'原速循环') if t<48 else (1+((t-48)//2)%12,False,'半速循环')
def compare(n,t,plan=None,heading=None):
    if plan:
        n,f=plan[t]
        rev=n=='Turn_Left_Back'
        mode=title(n)
    else:
        f,rev,mode=sequence(n,t)
    kind=n.split('_')[0]
    box=(638,0,1339,466) if kind=='Turn' or plan else local[n.split('_')[-1]]
    im=surface(heading or title(n),f'{mode}     /     F{f:02d}     /     24 fps')
    for j,root in enumerate((prior,cache)):
        x=27+j*621
        tile(im,(x,111,x+604,594))
        txt(im,(x+15,126),'R04   修前' if not j else 'R05   修后',21,quiet if not j else rose,True)
        txt(im,(x+588,130),'后发、外卷两层' if not j else '五束长发，各六节',17,quiet,False,'rt')
        line(im,(x+14,164),(x+590,164))
        src=source(root,'reverse' if rev else 'native',n,f,box)
        paste(im,src,(x+3,173,x+601,584))
    if plan:
        tip='两版均按同一帧序播放。快移接回摆再进攻击，慢移接待机再进攻击。'
    elif kind=='Turn':
        tip='同一机位正放与反放。观察发束经过头后方时的收拢、换层与展开。'
    elif kind=='Settle':
        tip='观察发根先回正、主卷弯折、远端细卷继续上扬后再落下的先后顺序。'
    elif kind=='Idle':
        tip='留意底层长发的重量，以及亮色发梢与头部呼吸之间的时间差。'
    else:
        tip='先看连续四轮，再半速检查三轮。留意发梢在身体回正后的余摆。'
    txt(im,(29,632),tip,18,quiet)
    return im

def video_frame(j,t):
    if j<2:im=compare(front[j],t)
    elif j==2:im=grid(t)
    elif j<6:im=study(poses[j-3],t)
    elif j<14:im=compare(body[j-6],t)
    else:im=compare(None,t,combo(*combo_plan[j-14]),chapters[j])
    line(im,(28,686),(1252,686),rule,3)
    line(im,(28,686),(28+round(1224*(t+1)/120),686),rose,3)
    txt(im,(1250,636),f'{j+1:02d}  /  {len(chapters)}',16,rose,False,'rt')
    return im
def export():
    target=D/'Rosalia_R05_长发拆层与动态验收.mp4'
    temp=cache/'long_hair.mp4'
    meta=cache/'chapters.ffmeta'
    meta.write_text(';FFMETADATA1\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={j*5000}\nEND={(j+1)*5000}\ntitle={n}\n' for j,n in enumerate(chapters)))
    command=[ff,'-hide_banner','-loglevel','error','-f','rawvideo','-pixel_format','rgb24','-video_size','1280x720','-framerate','24','-i','pipe:0','-f','ffmetadata','-i',str(meta),'-map','0:v:0','-map_metadata','1','-map_chapters','1','-an','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-bf','0','-g','120','-keyint_min','120','-sc_threshold','0','-pix_fmt','yuv420p','-movflags','+faststart','-y',str(temp)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as player:
        for j,n in enumerate(chapters):
            for t in range(120):
                player.stdin.write(video_frame(j,t).tobytes())
            print('ENCODED',n,flush=True)
        player.stdin.close()
        assert player.wait()==0
    temp.replace(target)
    return target
def verify(path,n=120):
    subprocess.run([ff,'-v','error','-xerror','-i',str(path),'-map','0:v:0','-f','null','-'],check=True)
    stream=cv2.VideoCapture(str(path))
    assert stream.get(cv2.CAP_PROP_FPS)==24
    total=0
    while True:
        ok,picture=stream.read()
        if not ok:break
        assert picture.shape[:2]==(720,1280)
        if n>120 and total%120==24:
            cv2.imwrite(str(cache/f'chapter{total//120:02}.jpg'),picture)
        total+=1
    stream.release()
    assert total==n,(path,total,n)
    return dict(file=path.name,frames=total,seconds=total/24,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
def audit(movie):
    report=verify(movie,120*len(chapters))
    meta=subprocess.check_output([ff,'-v','error','-i',str(movie),'-f','ffmetadata','-'],text=True)
    assert meta.count('[CHAPTER]')==len(chapters)
    report.update(fps=24,size=[1280,720],chapters=chapters,actions={},source_sha256=hashlib.sha256((ROOT/'Rosalia_Base.blend').read_bytes()).hexdigest())
    out=D/'动作同帧对照'
    out.mkdir(exist_ok=True)
    for i,n in enumerate(front+body):
        path=out/(n+'_5s.mp4')
        start=(i if i<2 else i+4)*5
        subprocess.run([ff,'-v','error','-ss',str(start),'-i',str(movie),'-t','5','-map','0:v:0','-map_chapters','-1','-an','-c:v','copy','-movflags','+faststart','-y',str(path)],check=True)
        report['actions'][n]=verify(path)
    save_json(CHECKS/'成片核验.json',report)
    print('VERIFIED',report['frames'],len(report['actions']),flush=True)
if __name__=='__main__':
    if '--draft' in sys.argv:
        for i in [0,1,6,7,8,11,12,13,2,3,4,5]:
            try:video_frame(i,10).save(cache/f'test{i}.jpg',quality=94)
            except FileNotFoundError:pass
    else:
        grid().save(D/'三视角长发分层与骨链.png')
        audit(export())
