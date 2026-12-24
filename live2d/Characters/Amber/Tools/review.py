"""Encode the stage-one review in 24 fps. Only the inspection sequence uses temporary probe frames."""
from brand import *
import subprocess,sys,math,os
from functools import lru_cache
W,H=1920,1080
tmp=Path(sys.argv[1]);duration=75
layers=json.load(open(A/'slots.json'));measured=json.load(open(C/'measured.json'))
car=json.load(open(D/'Car/mount.json'));bxs={'L':(608,0,1498,941),'B':(523,0,1413,941),'R':(462,0,1352,941)}
@lru_cache(maxsize=64)
def asset(p):return load(p)
@lru_cache(maxsize=16)
def getview(v,kind='raw'):
 p={'raw':S/(v+'.png'),'parts':C/(v+'_reassembled.png'),'atlas':C/(v+'_atlas.png'),'render':D/f'Amber_{v}.png','id':A/(v+'_ID.png'),'lap':C/f'{v}_patches.png'}[kind]
 return load(p).crop(bxs[v])
def smooth(t):t=min(1,max(0,t));return t*t*(3-2*t)
def ease(t,a,b):return smooth((t-a)/(b-a))
def window(t,a,b,c,d):return ease(t,a,b)*(1-ease(t,c,d))
def clock(t):return f'{int(t)//60:02}:{int(t)%60:02}'
def layout(ch,topic):
 a=gradient(W,H,[18,22,32],[29,35,48]);d=ImageDraw.Draw(a)
 cog(d,70,60,25);txt(d,114,61,'AMBER',41,paper,'heavy');txt(d,315,59,'琥珀',29,paper,'b')
 d.line((412,37,412,84),fill=line,width=2);txt(d,451,60,topic,34,paper,'b')
 for j,lab in enumerate(['三姿定稿','拆件补画','图集 UV','绑定实渲']):
  x=1166+j*182;col=orange if ch==j else mute;txt(d,x,61,f'0{j+1}',20,col,'mono');txt(d,x+36,60,lab,23,col,'b' if ch==j else 'c')
  if ch==j:d.rectangle((x,106,x+135,109),fill=orange)
 d.line((48,110,1872,110),fill=line,width=1);d.line((48,988,1872,988),fill=line,width=1)
 return a
def footer(a,seg,f,note,lab=''):
 d=ImageDraw.Draw(a);y=1030
 txt(d,49,y,clock((seg*120+f)/24),25,orange,'mono')
 txt(d,153,y,'/  01:15',21,mute,'mono');txt(d,318,y,note,23,paper,'c')
 if lab:txt(d,1540,y,lab,21,teal,'mono','rm')
 txt(d,1872,y,f'24 FPS    F{f+1:03} / 120',21,mute,'mono','rm')
 d.rectangle((0,1075,1920,1079),fill=line);d.rectangle((0,1075,round(W*(seg*120+f+1)/1800),1079),fill=orange)
 return a
def col(a,i,title,right='',c=teal):
 x=48+922*i;d=ImageDraw.Draw(a)
 d.rounded_rectangle((x,140,x+901,961),radius=18,fill=surface)
 txt(d,x+26,184,title,27,paper,'b')
 if right:txt(d,x+873,185,right,21,c,'mono','rm')
 d.line((x+26,219,x+874,219),fill=line)
def center(a,im,cx,cy):
 put(a,im,cx-im.width/2,cy-im.height/2)
def scene(a,i,im):center(a,fit(im,839,716,Image.Resampling.BICUBIC),498+922*i,589)
def label(d,x,y,t,color):
 d.rounded_rectangle((x,y-17,x+37,y+17),radius=5,fill=color);txt(d,x+18,y,t,21,ink,'en','mm')
def static(seg):
 if seg==0:
  a=layout(0,'原始参考');d=ImageDraw.Draw(a)
  for i,(x,w,k,cap) in enumerate([(48,1206,'01_Left','图 1     左视  ·  取右侧全身姿势'),(1275,597,'02_Right','图 2     右视')]):
   txt(d,x,176,cap,27,paper,'b');im=asset(S/(k+'.jpg'))
   txt(d,x+w,176,f'{im.width} × {im.height}',21,mute,'mono','rm')
   plot(a,im,(x,224,w,702))
  return a
 if seg==1:
  a=layout(0,'三姿与推定区域');d=ImageDraw.Draw(a)
  for j,v in enumerate('LBR'):
   x=48+616*j;mid=x+296;cc=orange if v=='B' else teal
   d.rounded_rectangle((x,140,x+592,959),radius=18,fill=surface)
   txt(d,x+25,187,names[v],31,paper,'b');txt(d,x+568,188,{'L':'图 1 可见','R':'图 2 可见','B':'两侧推定'}[v],24,cc,'b','rm')
   d.line((x+24,222,x+568,222),fill=line);d.line((x+28,836,x+565,836),fill=line)
   im=fit(getview(v),573,610);center(a,im,mid,541)
   txt(d,mid,897,{'L':'侧脸与风镜 · 右肩在前','B':'后脑与背部印花 · 双手藏于身前','R':'后发与腰包 · 左臂在前'}[v],22,paper,'c','mm')
  return a
 if 2<=seg<=4:
  v='LBR'[seg-2];a=layout(1,names[v]+'  /  拆开与归位')
  col(a,0,'定稿原位',f'{labels[v]}   /   1672 × 941');col(a,1,'拆件与搭口',str(len([i for i in layers if i['view']==v]))+'   PARTS',orange)
  scene(a,0,getview(v));return a
 if seg in (5,6):
  p=seg-4;m=json.load(open(C/f'Atlas_{p}.json'));a=layout(2,'第 '+str(p)+' 页  /  '+('左视与正背' if p==1 else '右视'))
  col(a,0,'彩页','sRGB   /   RGBA 8');col(a,1,'部件 ID','NON-COLOR   /   RGBA 16',orange)
  for j in range(2):
   x=141+922*j;d=ImageDraw.Draw(a);d.rectangle((x,235,x+713,948),fill='#30384a')
   for it in layers:
    if it['page']!=p:continue
    u,y,w,h=[t*714/1024 for t in it['slot']];d.rectangle((x+u,235+y,x+u+w,235+y+h),outline='#4b5568')
  return a
 if seg==7:
  a=layout(2,'装箱前后  /  细边核对')
  col(a,0,'装箱前 · 原画分件','L  /  B  /  R');col(a,1,'固定 UV · 图集拼回','L  /  B  /  R',orange)
  for j,v in enumerate('LBR'):
   x0,y0={'L':(1111,84),'B':(787,190),'R':(723,188)}[v]
   for i in [0,1]:
    im=asset((S/f'{v}.png') if i==0 else (C/f'{v}_atlas.png'));box=(x0-49,y0,x0+316,y0+111)
    c=im.crop(box).resize((730,222),Image.Resampling.BICUBIC);y=234+j*238
    d=ImageDraw.Draw(a);x=154+i*922;d.rectangle((x,y,x+730,y+222),fill='#333c4f');put(a,c,x,y)
    txt(d,x-54,y+111,v,25,teal if i==0 else orange,'en','mm')
  return a
 if 8<=seg<=10:
  v='LBR'[seg-8];a=layout(3,names[v]+'  /  关节试摆与归位')
  col(a,0,'三姿定稿',labels[v]+'   /   SOURCE');col(a,1,'Blender 母版实渲','EEVEE   /   1.0×',orange)
  scene(a,0,getview(v));return a
 k=['L','B','R','L_close'][seg-11];f=car[k]['frame'];a=layout(3,'V107   /   '+{'L':'左视','B':'正背','R':'右视','L_close':'车顶近景'}[k])
 for i,tag in enumerate(['V107','Amber']):
  col(a,i,['原角色 · 原车挂点','琥珀 · 原位替换'][i],f'V107    /    F{f:04}',[teal,orange][i])
  im=asset(D/'Car'/f'{k}_{tag}.png');put(a,im.resize((866,487),Image.Resampling.LANCZOS),66+i*922,243)
  x0,y0={'L':(229,865),'B':(543,875),'R':(1056,940),'L_close':(506,670)}[k]
  sub=im.crop((x0,y0,x0+864,y0+140));put(a,sub,66+i*922,789)
  txt(ImageDraw.Draw(a),68+i*922,760,'局部原尺寸  /  '+('车顶与衣缘' if k=='L_close' else '货斗与鞋底'),19,mute,'c')
 return a
def compose(seg,f,bg):
 a=bg.copy();d=ImageDraw.Draw(a);lab=''
 if seg==0:
  note='图 1 左侧近景补充发饰与服装细节，右侧全身姿势用于左视。'
  if 26<=f<104:
   x=48+round(733*1206/1670);y=235;d.rounded_rectangle((x,y+9,1247,906),radius=10,outline=orange,width=4)
 elif seg==1:
  note='三姿同尺度。正背的后脑轮廓、橙色齿轮位置和手臂遮挡由两侧推定。'
  if 39<=f<=95:
   for j,v in enumerate('LBR'):
    left=48+j*616+296-286.5;top=541-303
    for k in ['Head','Knee.L','Knee.R','Foot.L','Foot.R','Hips','Shoulder']:
     x,y=pts[v]['points'][k];x=left+(x-bxs[v][0])*573/890;y=top+y*573/890;c=orange if v=='B' else teal
     d.ellipse((x-6,y-6,x+6,y+6),fill=ink,outline=c,width=3)
   lab='ANCHORS'
 elif 2<=seg<=4:
  v='LBR'[seg-2];q=window(f,6,32,48,76);off=window(f,71,79,89,102);over=window(f,74,84,92,103)
  base=Image.new('RGBA',(1110,1130));scale=(716/941)-.14*q
  for t in reversed(layers):
   if t['view']!=v:continue
   name=t['name'];k=name.split('.')[0];x,y,w,h=t['rect'];x-=bxs[v][0];key=t['key']
   dx=(x+w/2-445)*.24;dy=(y+h/2-470)*.135
   j=-1 if name.endswith('.L') else 1
   if k=='Bag':dx+=j*64;dy-=45
   if k=='Hair':dx+=55*(-1 if v!='R' else 1);dy-=43
   if k=='Head':dy-=34
   if k=='Sleeve':dy-=30;dx+=30*j
   if k=='Arm':dy+=29;dx+=j*20
   if k=='Body':dy+=18
   if k=='Leg':dx+=j*15;dy+=10
   if k=='Shoe':dy+=20
   if k=='Band':dx-=38
   if k=='Prop':dy-=38
   lift=off if k in ['Bag','Sleeve','Hair'] else 0
   xx=round(110+x+dx*q+lift*j*19);yy=round(95+y+dy*q-lift*23)
   base.alpha_composite(asset(P/t['file']),(xx,yy))
  if over>0:
   marks=getview(v,'lap').copy();marks.putalpha(marks.getchannel('A').point(lambda a:round(a*over*.84)));base.alpha_composite(marks,(110,95))
  if f>=103:
   ref=Image.new('RGBA',base.size);ref.alpha_composite(getview(v),(110,95))
   base=Image.blend(base,ref,window(f,103,110,113,119))
  im=base.resize((round(1110*scale),round(1130*scale)),Image.Resampling.BICUBIC)
  # Internal layer animation stays inside the same comparison window; crop only transparent margin.
  crop=im.getbbox()
  if crop:put(a,im.crop(crop),1420-im.width/2+crop[0],589-im.height/2+crop[1])
  note='从定稿拆开各层，抬起衣袖、发束与腰包。橙色标出隐藏补画，末段原位叠化。'
  lab='LAYERS' if f<71 else 'UNDERLAP' if f<103 else 'RGBA  =  0 DELTA'
 elif seg in (5,6):
  p=seg-4;amt=window(f,26,53,76,104)
  color,ids=thumbs[p]
  put(a,Image.blend(color,ids,amt),141,235);put(a,ids,1063,235)
  stats=json.load(open(C/f'Atlas_{p}.json'));note=f"1024 × 1024   ·   {stats['格位数']} 格   ·   格位占比 {stats['矩形占整页比例']:.1%}   ·   有效像素 {stats['格内有效像素占整页比例']:.1%}   ·   Alpha 差异 0 像素"
  lab='COLOR  /  ID'
 elif seg==7:
  x=round(730*(.5-.5*math.cos(math.pi*f/119)))
  for i in [0,1]:
   x1=154+i*922+x;d.line((x1,234,x1,933),fill=orange,width=2)
  note='同位置放大 2 倍，依次看左视发丝、正背腰包和右视肩线。';lab='2.0×'
 elif 8<=seg<=10:
  v='LBR'[seg-8];im=load(tmp/(v+f'{f+1:03}.png')).crop(bxs[v])
  scene(a,1,im);phase='静止' if f==0 else '抬臂与手部接触' if f<26 else '屈膝与固定脚底' if f<51 else '骨盆侧移' if f<74 else '转头和衣领搭接' if f<96 else '发梢、腰包与衣缘回摆' if f<118 else '归位'
  note=f'{names[v]}    /    {phase}       ·       原速试摆，鞋底固定。母版不保存测试动作。'
  lab=f"IoU F001  {measured[v]['render']['silhouette_iou']*100:.2f}%"
 else:
  k=['L','B','R','L_close'][seg-11];cap={'L':'右鞋部分被货斗侧板遮挡。','B':'肩与手臂收在身前，前身接触处被腰部遮挡。','R':'左鞋下缘在原镜头画外。','L_close':'保留原车顶近景的景深与曝光。'}[k]
  note='原挂点、相机与实例变换相同。'+cap;lab='SCALE  1.09×'
  z=window(f,28,46,83,98)
  if z>0:
   for i in range(2):
    im=asset(D/'Car'/f"{k}_{['V107','Amber'][i]}.png")
    xx,yy={'L':(581,630),'B':(967,577),'R':(1450,614),'L_close':(849,544)}[k];zoom=1+z*.34;w=1920/zoom;h=1080/zoom
    x0=(1920-w)*xx/1920;y0=(1080-h)*yy/1080
    im=im.resize((866,487),Image.Resampling.BILINEAR,box=(x0,y0,x0+w,y0+h));put(a,im,66+i*922,243)
   lab='REVIEW  1.34×' if z>.995 else 'REVIEW ZOOM'
 return footer(a,seg,f,note,lab)
thumbs={p:[load(T/f'Amber_{p}_{k}.png').resize((714,714),Image.Resampling.LANCZOS) for k in ['Color','ID']] for p in [1,2]}
if __name__=='__main__':
 test='--test' in sys.argv
 if test:
  sheet=Image.new('RGB',(3*640,5*360),ink)
 else:
  meta=tmp/'chapters.ffmeta';meta.write_text(';FFMETADATA1\ntitle=琥珀 · 第一阶段 | 三视角可动基础模型\n'+''.join(f'[CHAPTER]\nTIMEBASE=1/1000\nSTART={start*1000}\nEND={end*1000}\ntitle={name}\n' for start,end,name in [(0,10,'01 三姿定稿'),(10,25,'02 拆件补画'),(25,40,'03 图集与固定 UV'),(40,75,'04 绑定实渲与车载替换')]))
  cmd=['ffmpeg','-v','error','-y','-f','rawvideo','-s','1920x1080','-pix_fmt','rgb24','-r','24','-i','-','-i',str(meta),'-map','0:v:0','-map_metadata','1','-map_chapters','1','-c:v','libx264','-threads','4','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-movflags','+faststart','-g','48','-an',str(D/'Amber_第一阶段_四章对照.mp4')]
  proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
 for seg in range(15):
  print('shot',seg+1,flush=True);bg=static(seg)
  for f in ([41 if seg!=5 else 3] if test else range(120)):
   a=compose(seg,f,bg)
   if test:sheet.paste(a.resize((640,360),Image.Resampling.LANCZOS),((seg%3)*640,(seg//3)*360))
   else:proc.stdin.write(a.tobytes())
 if test:sheet.save('/tmp/amb_sheets.jpg',quality=94)
 else:proc.stdin.close();assert proc.wait()==0
