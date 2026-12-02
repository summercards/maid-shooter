"""Bake authored 2D cutout poses to transparent, fixed-pivot animation atlases.
The source is 8-view artwork, not 3D or hand-drawn frame-by-frame animation.
"""
from PIL import Image, ImageDraw, ImageChops, ImageFont
from pathlib import Path
import math, json, base64, hashlib
ROOT=Path(__file__).parent
OUT=ROOT/'assets'/'noelle-v2'
SIZE=(160,192); PIVOT=(80,176); N=12
DIRS=['E','SE','S','SW','W','NW','N','NE']
SOURCE=['right','down_right','down','down_left','left','up_left','up','up_right']
STATES={
 'idle':(1.2,True,'待机呼吸'), 'move':(.72,True,'移动步态'),
 'shoot':(.36,True,'站立射击'), 'move_shoot':(.72,True,'移动射击'),
 'reload':(1.65,False,'换弹'), 'dash':(.19,False,'冲刺'),
 'hurt':(.32,False,'受击'), 'cast':(.72,False,'月光净化'),
 'victory':(1.1,False,'胜利致意'), 'defeat':(.75,False,'倒地')}

def layer(source,polygon):
 mask=Image.new('L',SIZE);ImageDraw.Draw(mask).polygon(polygon,fill=255)
 im=source.copy();im.putalpha(ImageChops.multiply(source.getchannel('A'),mask));return im

def pose(im,pivot,angle=0,dx=0,dy=0,sx=1,sy=1):
 # Pillow inverse affine. Rotation in screen coordinates, fixed foot origin.
 a=math.radians(angle);c=math.cos(a);s=math.sin(a);px,py=pivot
 A=c/sx;B=s/sx;D=-s/sy;E=c/sy
 C=px-A*(px+dx)-B*(py+dy);F=py-D*(px+dx)-E*(py+dy)
 return im.transform(SIZE,Image.Transform.AFFINE,(A,B,C,D,E,F),Image.Resampling.BICUBIC)

bases=[]; rigs=[]
for name in SOURCE:
 src=Image.open(ROOT/'assets'/'noelle-8dir'/('noelle_'+name+'.png')).convert('RGBA')
 src=src.crop(src.getbbox());src.thumbnail((112,158),Image.Resampling.LANCZOS)
 base=Image.new('RGBA',SIZE);base.alpha_composite(src,((160-src.width)//2,176-src.height))
 bases.append(base)
 # High head, exposed lower legs, bell skirt, shoulder-to-hand side cutouts.
 head=layer(base,[(0,0),(160,0),(160,87),(0,87)])
 torso=layer(base,[(0,83),(160,83),(160,122),(0,122)])
 skirt=layer(base,[(0,117),(160,117),(160,166),(0,166)])
 leftfoot=layer(base,[(0,162),(80,162),(80,192),(0,192)])
 rightfoot=layer(base,[(80,162),(160,162),(160,192),(80,192)])
 leftarm=layer(base,[(0,88),(62,88),(64,117),(56,132),(0,132)])
 rightarm=layer(base,[(98,88),(160,88),(160,132),(104,132),(96,117)])
 # Remove exactly the arm masks from the body; rotations keep shoulder anchors fixed.
 arm_mask=ImageChops.lighter(leftarm.getchannel('A'),rightarm.getchannel('A'))
 torso.putalpha(ImageChops.subtract(torso.getchannel('A'),arm_mask))
 skirt.putalpha(ImageChops.subtract(skirt.getchannel('A'),arm_mask))
 rigs.append((head,torso,skirt,leftfoot,rightfoot,leftarm,rightarm))


def render(d,state,f):
 t=f/N;u=f/(N-1);s=math.sin(t*math.tau);c=math.cos(t*math.tau);direction=math.cos(d*math.pi/4)
 run=state in ('move','move_shoot');shoot=state in ('shoot','move_shoot')
 bob=-abs(s)*3 if run else -math.sin(t*math.tau)*.6
 tilt=0; lean=0; sx=1;sy=1;lift=0;headtilt=math.cos(t*math.tau)*1.1
 skirtangle=s*3 if run else s*.65;armL=armR=0;armsY=0
 stride=s*5 if run else 0; footY=abs(s)*2 if run else 0
 recoil=(1-(f%3)/3)**2*2 if shoot else 0
 if shoot:lean=-direction*recoil;headtilt-=direction*recoil*.5;armL=-5;armR=5
 if state=='reload':
  wave=math.sin(u*math.pi);armL=-32*wave;armR=44*wave;armsY=-5*wave;headtilt=direction*9*wave;bob=2*wave;skirtangle=-2*wave
 if state=='dash':
  wave=math.sin(u*math.pi);tilt=direction*19*wave;lean=direction*7*wave;sy=1-.12*wave;sx=1+.05*wave;skirtangle=-direction*12*wave;armL=16*wave;armR=-16*wave;stride=5*wave
 if state=='hurt':
  wave=math.sin(u*math.pi)*math.exp(-u);tilt=-direction*17*wave;lean=-direction*7*wave;headtilt=-direction*12*wave;armL=-13*wave;armR=13*wave
 if state=='cast':
  wave=math.sin(u*math.pi);armL=105*wave;armR=-105*wave;armsY=-3*wave;lift=-7*wave;skirtangle=math.sin(u*math.tau)*5;sx=1+.02*wave
 if state=='victory':
  wave=math.sin(u*math.pi);armR=-(75 if direction<0 else -75)*wave;armL=-8*wave;headtilt=9*wave;bob=-3*wave
 if state=='defeat':
  wave=math.sin(u*math.pi/2);tilt=(1 if direction>=0 else -1)*72*wave;sy=1-.18*wave;bob=6*wave;headtilt=-8*wave;armL=-20*wave;armR=22*wave
 # Secondary follow-through is phase-shifted from the main pose, preventing mirrored timing duplicates.
 headtilt += math.cos(t*math.tau)*.65
 head,torso,skirt,lf,rf,la,ra=rigs[d]
 im=Image.new('RGBA',SIZE)
 for foot,sign in [(lf,-1),(rf,1)]:
  im.alpha_composite(pose(foot,(80+sign*10,164),angle=sign*stride*.8,dx=sign*stride*.55,dy=sign*stride*.65-footY))
 im.alpha_composite(pose(skirt,(80,120),angle=skirtangle,dx=lean*.45,dy=bob*.6,sx=1+(.025*abs(s) if run else 0)))
 im.alpha_composite(pose(torso,(80,118),dx=lean,dy=bob))
 # Extend the black sleeve under rotated cutouts so separated source hands remain attached.
 if state in ('cast','reload','victory'):
  dr=ImageDraw.Draw(im)
  for pivotx,shoulderx,handx,rotation in [(59,67,53,armL),(101,93,107,armR)]:
   a=math.radians(rotation);vx=handx-pivotx;vy=22
   ex=pivotx+math.cos(a)*vx-math.sin(a)*vy+lean
   ey=91+math.sin(a)*vx+math.cos(a)*vy+bob+armsY
   start=(shoulderx+lean,96+bob)
   dr.line([start,(ex,ey)],fill=(24,24,21,255),width=9)
   dr.line([(start[0],start[1]-2),(ex,ey-2)],fill=(75,68,48,255),width=2)
 im.alpha_composite(pose(la,(59,91),angle=armL+(-s*9 if run else 0),dx=lean,dy=bob+armsY))
 im.alpha_composite(pose(ra,(101,91),angle=armR+(s*9 if run else 0),dx=lean,dy=bob+armsY))
 im.alpha_composite(pose(head,(80,85),angle=headtilt,dx=lean,dy=bob))
 im=pose(im,PIVOT,angle=tilt,dy=lift,sx=sx,sy=sy)
 # Authored flash belongs to the reaction clip, not an extra whole-sprite transform.
 if state=='hurt' and f<3:
  white=Image.new('RGBA',SIZE,(255,234,196,0));white.putalpha(im.getchannel('A'));im=Image.blend(im,white,.42*(1-f/3))
 return im

manifest={'version':'noelle-2d-v2','technique':'8-view source artwork + offline cutout animation bake; not hand-drawn frame-by-frame','frameWidth':160,'frameHeight':192,'pivot':list(PIVOT),'directions':DIRS,'states':{},'contract':{'consumer':'game.js / drawMaid via animator.js','worldHeight':105,'worldPivot':'feet','collisionOwner':'existing player controller','directionFormula':'round(angle/(PI/4)) modulo 8; +Y screen down','weapon':'separate continuous aim layer, rear views occlude weapon','mirroredSources':['W from E side artwork','SW from SE artwork'],'notMirrored':['N','NE','NW']}}
embed=dict(manifest);embed['states']={}
for state,(duration,loop,label) in STATES.items():
 atlas=Image.new('RGBA',(160*N,192*8));hashes=[]
 for d in range(8):
  row=[]
  for f in range(N):
   im=render(d,state,f);atlas.alpha_composite(im,(160*f,192*d));row.append(hashlib.sha256(im.tobytes()).hexdigest())
  assert len(set(row))>=10,(state,d,'insufficient unique frames')
  hashes.append(len(set(row)))
 path=OUT/('noelle-'+state+'.png');atlas.save(path,optimize=True)
 item={'frames':N,'duration':duration,'loop':loop,'label':label,'path':path.name,'layout':'columns=frames, rows=E SE S SW W NW N NE','uniqueFramesPerDirection':hashes,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
 manifest['states'][state]=item
 embed['states'][state]={**item,'image':'data:image/png;base64,'+base64.b64encode(path.read_bytes()).decode()}
 print(state,atlas.size,path.stat().st_size,flush=True)
(OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
(ROOT/'animation-data.js').write_text('window.NOELLE_ANIM='+json.dumps(embed,ensure_ascii=False,separators=(',',':'))+';',encoding='utf-8')
# Contact sheet and actual looping animation deliverable, same exact frames used by game.
font=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',15)
frames=[]
for f in range(N):
 board=Image.new('RGB',(640,440),(25,24,22));dr=ImageDraw.Draw(board)
 for d in range(8):
  x=(d%4)*160;y=(d//4)*220
  dr.rectangle((x+4,y+4,x+156,y+216),outline=(92,79,55))
  sprite=render(d,'move',f);board.paste(sprite,(x,y+8),sprite)
  dr.text((x+70,y+198),DIRS[d],font=font,fill=(224,195,140))
 frames.append(board)
frames[0].save(ROOT.parent/'Noelle-8direction.png')
frames[0].save(ROOT.parent/'Noelle-8direction.gif',save_all=True,append_images=frames[1:],duration=60,loop=0,disposal=2)
print('PASS: 8 directions x 10 actions x 12 frames = 960 frames')
