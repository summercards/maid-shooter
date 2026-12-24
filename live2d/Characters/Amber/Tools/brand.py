from pathlib import Path
from PIL import Image,ImageFont,ImageDraw,ImageOps
import functools,math,json
import numpy as np
P=Path(__file__).resolve().parents[1];S=P/'Source';A=P/'Art';D=P/'Review';C=D/'Checks';T=P/'Textures'
ink='#151924';paper='#f4f0e8';mute='#aab3c1';orange='#ff9b3c';teal='#73dfd3';line='#424859';surface='#222837'
names={'L':'左视','B':'正背','R':'右视'};labels={'L':'LEFT','B':'BACK','R':'RIGHT'}
pts=json.load(open(S/'anchors.json'))
def load(p):return Image.open(p).convert('RGBA')
@functools.lru_cache(None)
def font(sz,kind='c'):
 f,idx={'c':('Hiragino Sans GB.ttc',0),'b':('Hiragino Sans GB.ttc',2),'en':('Avenir Next.ttc',0),'mono':('Menlo.ttc',0),'din':('Supplemental/DIN Alternate Bold.ttf',0),'heavy':('Avenir Next.ttc',8)}[kind]
 return ImageFont.truetype('/System/Library/Fonts/'+f,sz,index=idx)
def txt(d,x,y,s,size=24,color=paper,kind='c',align='lm',outline=0):
 d.text((x,y),s,fill=color,font=font(size,kind),anchor=align,stroke_width=outline,stroke_fill=ink)
def put(bg,im,x,y):
 if im.mode=='RGBA':bg.paste(im,(round(x),round(y)),im.getchannel('A'))
 else:bg.paste(im,(round(x),round(y)))
def fit(a,w,h,q=Image.Resampling.LANCZOS):
 scale=min(w/a.width,h/a.height);return a.resize((round(a.width*scale),round(a.height*scale)),q)
def plot(a,im,box):
 x,y,w,h=box;z=fit(im,w,h);put(a,z,x+(w-z.width)/2,y+(h-z.height)/2)
def cog(d,x,y,r):
 poly=[]
 for i in range(10):
  for f,k in [(0,.812),(.16,.815),(.22,1),(.65,1),(.71,.815)]:
   t=(i+f)*math.tau/10;poly.append((x+r*k*math.cos(t),y+r*k*math.sin(t)))
 d.polygon(poly,fill=orange);d.ellipse((x-r*.52,y-r*.52,x+r*.52,y+r*.52),fill=ink);d.ellipse((x-r*.27,y-r*.27,x+r*.27,y+r*.27),fill=orange)
def gradient(w,h,t,b):
 c=np.linspace(t,b,h,dtype=np.uint8);return Image.fromarray(np.tile(c[:,None,:],(1,w,1)))
def skeleton(a,v,original=False):
 d=ImageDraw.Draw(a);q=pts[v]['source' if original else 'points'];L=teal if v!='B' else orange
 for pair in [['Head','Shoulder','Chest','Hips','Knee.L','Foot.L'],['Hips','Knee.R','Foot.R'],['Hair.L','Hair.R'],['Shoulder','Palm.R','Palm.L']]:
  path=[tuple(q[k]) for k in pair];d.line(path,fill=ink,width=4);d.line(path,fill=L,width=2)
 for i,k in enumerate(q):
  x,y=q[k];n=9 if original and v=='B' else 7
  d.ellipse((x-n,y-n,x+n,y+n),fill=ink,outline=L,width=2);d.ellipse((x-2,y-2,x+2,y+2),fill=L)
  if k in ['Hair.L','Hair.R']:continue
  side=-1 if k in ['Palm.R','Foot.R','Knee.R','Chest','Crown'] else 1
  if k in ['Palm.R','Palm.L']:side=-1 if q[k][0]<q['Palm.L' if k=='Palm.R' else 'Palm.R'][0] else 1
  yy=y+(-16 if k.startswith('Foot') else 15 if k=='Shoulder' else -15)
  if original and v=='B':yy-=7
  xx=x+side*15;msg=k+(' *' if v=='B' and k.startswith('Palm') else '')
  txt(d,xx,yy,msg,17 if original else 15,'white','mono','lm' if side>0 else 'rm',2)
 return a
def proof():
 for v in 'LBR':
  ref={'L':S/'01_Left.jpg','R':S/'02_Right.jpg','B':A/'Candidates/Back_Design.png'}[v];im=load(ref);b=Image.new('RGB',im.size,surface);put(b,im,0,0)
  skeleton(b,v,True).save(S/(v+'_source_anchors.jpg'),quality=96)
  z=Image.new('RGB',(1672,941),surface);put(z,load(S/(v+'.png')),0,0);skeleton(z,v).save(S/(v+'_anchors.jpg'),quality=97)
  m=load(S/(v+'.png')).getchannel('A');q=Image.new('RGBA',m.size,teal if v!='B' else orange);q.putalpha(m);q.save(S/(v+'_silhouette.png'))
 # Matched scale and shared vertical origin. No interface in the transparent plate.
 plate=Image.new('RGBA',(2670,941))
 for i,v in enumerate('LBR'):
  f=load(S/(v+'.png'));x0={'L':608,'B':523,'R':462}[v];plate.alpha_composite(f.crop((x0,0,x0+890,941)),(890*i,0))
 plate.save(D/'三姿定稿.png')
 w=2670;b=gradient(w,1230,[22,27,40],[43,49,64]);d=ImageDraw.Draw(b)
 cog(d,80,74,31);txt(d,137,76,'AMBER',58,paper,'heavy');txt(d,427,74,'琥珀',40,paper,'b')
 txt(d,w-50,73,'三视角定稿     /     第一阶段',29,mute,'b','rm');d.line((48,139,w-48,139),fill=line,width=2)
 for j,v in enumerate('LBR'):
  xo=890*j;mid=xo+445
  if j:d.line((xo,181,xo,1170),fill=line,width=2)
  txt(d,xo+45,199,'0'+str(j+1),25,orange,'mono');txt(d,xo+105,198,names[v],33,paper,'b');txt(d,xo+214,200,labels[v],20,mute,'en')
  txt(d,xo+842,199,{'L':'图 1 · 全身姿势','R':'图 2 · 全身姿势','B':'依据两侧推定'}[v],24,orange if v=='B' else mute,'c','rm')
  for y in (260,501,741,981,1147):
   d.line((xo+44,y,xo+65,y),fill='#5e677a',width=2);d.line((xo+822,y,xo+843,y),fill='#5e677a',width=2)
  d.line((xo+45,1147,xo+843,1147),fill=line,width=1)
 put(b,plate,0,240);b.save(D/'琥珀_三姿.jpg',quality=97,subsampling=0)
 b=Image.new('RGB',(2670,1000),ink);d=ImageDraw.Draw(b)
 for j,v in enumerate('LBR'):
  x0={'L':608,'B':523,'R':462}[v]
  z=load(S/(v+'_silhouette.png'));im=load(S/(v+'.png'));im=Image.blend(im,z,.34)
  im.alpha_composite(load(C/f'{v}_patches.png'));put(b,im.crop((x0,0,x0+890,941)),890*j,40)
  txt(d,890*j+32,39,names[v]+('   /   原图可见' if v!='B' else '   /   姿势及遮挡推定'),27,teal if v!='B' else orange,'b')
  txt(d,890*j+32,969,'橙色实块标记隐藏补画，未重绘可见区',21,mute)
 b.save(D/'三姿依据与补画.png')
if __name__=='__main__':proof()
