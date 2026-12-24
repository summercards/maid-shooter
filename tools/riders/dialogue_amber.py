"""Assemble the one approved NB3 decomposition into a rig-ready PSD and Three.js colour atlas.
Python 3.12, numpy, scipy, pillow, opencv-python-headless, psd-tools.
All registrations are in the original 1670x941 plate's left portrait coordinates.
"""
from pathlib import Path
import json,sys
import cv2 as cv
import numpy as np
from PIL import Image
from scipy.interpolate import RBFInterpolator

root=Path(__file__).resolve().parents[2]
work=root/'live2d/Characters/Amber/Dialogue_NB3'
sheet=np.array(Image.open(work/'Art/Amber_parts.png').convert('RGBA'))
S=2
W,H=760*S,941*S
pieces=work/'Art/Layers'
pieces.mkdir(exist_ok=True)
_,labels,stats,_=cv.connectedComponentsWithStats(np.uint8(sheet[:,:,3]>70))
layers={}
def cut(rect,seed):
    x,y,w,h=rect
    tile=sheet[y:y+h,x:x+w].copy()
    i=labels[seed[1],seed[0]]
    assert i,(rect,seed)
    m=np.uint8(labels[y:y+h,x:x+w]==i)
    tile[:,:,3]*=cv.dilate(m,np.ones((5,5),np.uint8))
    return tile
def register(tile,points,frame,scale=(1,1)):
    x,y,w,h=frame
    coords=np.array(points,dtype='f').reshape(-1,4)
    tps=RBFInterpolator(coords[:,2:],coords[:,:2]*scale,smoothing=4)
    gy,gx=np.mgrid[:h*S+6:6,:w*S+6:6]
    field=tps(np.column_stack([gx.ravel()/S+x,gy.ravel()/S+y])).reshape(*gx.shape,2).astype('f')
    a,b=np.mgrid[:h*S,:w*S].astype('f')
    uv=cv.remap(field,b/6,a/6,cv.INTER_LINEAR)
    dest=np.zeros((H,W,4),np.uint8)
    dest[y*S:(y+h)*S,x*S:(x+w)*S]=cv.remap(tile,uv,None,cv.INTER_CUBIC)
    return dest
def mask(points,smooth=0):
    m=np.zeros((H,W),np.uint8)
    cv.fillPoly(m,[np.int32(np.array(points).reshape(-1,2)*S)],255,lineType=cv.LINE_AA)
    if smooth:m=cv.GaussianBlur(m,(0,0),smooth*S)
    return m
def select(img,m):
    out=img.copy()
    out[:,:,3]=cv.multiply(img[:,:,3],m,scale=1/255)
    return out
def place(img,rect):
    x,y,w,h=rect
    dst=np.zeros((H,W,4),'uint8')
    dst[S*y:S*(y+h),S*x:S*(x+w)]=cv.resize(img,(w*S,h*S),interpolation=cv.INTER_LANCZOS4)
    return dst
def part(name,img):
    assert img[:,:,3].max()>0,name
    img[img[:,:,3]<6]=0
    layers[name]=Image.fromarray(img)

body=register(cut((1180,125,775,845),(1650,480)),[
  231,4,355,200,332,16,425,208,230,45,356,243,331,60,430,258,178,75,332,253,
  122,78,286,244,12,242,225,319,121,291,300,362,175,325,331,418,
  193,443,367,477,302,415,441,452,467,427,539,490,480,386,548,458,
  552,307,598,402,463,229,537,356,375,95,473,291,482,158,534,322,
  290,378,409,430,177,557,289,600,460,586,534,682,304,572,423,640,
  203,481,324,545,470,486,548,551],(180,130,456,590),(775/559,845/610))
# One similarity transform keeps the barrel and the two hands rigid. Warp
# only the sleeve so its outer seam exactly meets the shoulder.
M=np.float32([[.575,-.025,131],[.025,.569,217]])
arm=cv.warpAffine(cut((42,1055,1100,960),(285,1205)),M*S,(W,H),flags=cv.INTER_CUBIC)
hips=register(cut((1104,1131,898,771),(1500,1380)),[
  0,144,147,685,144,18,259,587,332,56,427,625,483,78,523,669,
  180,3,295,578,95,215,226,737,191,194,300,716,318,293,407,795,
  528,283,567,801,548,310,585,823,327,352,410,839,
  43,322,179,823,94,422,217,918,100,470,231,959,336,471,427,959,
  485,469,549,966,427,305,497,811,9,280,150,795],
  (110,519,518,422),(898/550,771/472))
hair=register(cut((480,20,600,515),(748,130)),[
  213,72,316,42,165,33,265,24,287,60,349,38,389,44,404,42,
  43,267,220,145,90,430,244,227,110,362,253,193,176,403,291,219,
  196,285,292,142,274,293,333,147,277,146,322,75,375,241,397,113,
  365,370,389,178,440,269,423,124,461,309,441,145,402,505,427,249,
  511,365,483,178,571,368,504,179,580,240,499,116,288,497,351,250],
  (175,0,370,288))
# The rear locks sit behind the neck. Fill the occluded interval where the
# disconnected ends of the rear bob meet, so a head roll cannot show daylight.
under=np.zeros_like(hair)
outline=mask([260,131,310,46,397,80,446,127,461,168,468,202,459,221,443,236,
              449,228,437,234,425,237,408,235,378,241,330,245,273,213],.45)
under[:,:,:3]=[95,76,110]
under[:,:,3]=outline
# Shade the deeper hair with a second strip from the NB3 bob. Keep these
# roots anchored while the outer tips trail the head and uncover the nape.
lock=select(hair,mask([446,134,496,144,492,187,470,231,435,254,428,223,449,181],1.9))
underlay=Image.fromarray(under)
for dx in (-32,-17):
    tail=Image.fromarray(lock)
    tail=Image.blend(tail,Image.new('RGBA',tail.size,(65,45,81,0)),.36)
    underlay.alpha_composite(tail,(dx*S,-6*S))
part('nape',np.array(underlay))
rear=mask([178,103,265,110,344,199,388,176,452,112,490,111,529,109,530,280,180,280])
part('backHair',select(hair,rear))
# Keep exactly one left sleeve, with a wide overlap underneath at the armpit.
body=select(body,mask([197,367,260,326,266,272,308,242,315,207,625,161,638,739,172,739]))
part('torso',body)
part('waist',hips)
part('rifle',arm)
face=register(cut((75,50,360,520),(272,260)),[
   86,255,304,166,220,210,363,127,131,283,321,164,159,332,341,190,
   180,408,354,232,69,354,306,214,96,373,319,221,51,304,289,190,
   304,294,421,163,345,239,442,139,298,103,406,77,180,12,342,36,
   20,221,268,157, 45,238,280,161, 133,239,325,153, 182,193,342,123, 256,196,381,115,285,332,406,185,120,376,328,221,184,430,352,245,
   72,385,307,228,314,354,428,201,45,128,278,95],
   (207,6,269,313))
# Cut below the jaw along its lineart. Neck and collar move with the torso.
jaw=mask([247,15,450,17,454,160,451,202,415,207,408,176,401,188,391,201,375,216,357,233,351,234,336,230,316,220,317,237,298,237,299,212,270,190,245,154])
face=select(face,jaw)
ear=mask([416,164,425,162,444,175,437,206,410,205,410,187])
jewel=select(face,ear)
face=select(face,255-ear)
# Keep the exact painted eyes and lip from the supplied portrait. Blend the
# separated skin behind them into the NB3 face using a skin-only gradient.
reference=Image.open(work/'Source/Amber.jpg').convert('RGBA').crop((0,0,760,941))
ref=np.array(reference.resize((W,H),Image.Resampling.LANCZOS))
def lift(name,poly,clean,colour):
    m=mask(poly,.65)
    q=mask(clean,1.2)
    y,x=np.where(q>0)
    t=np.clip((y/S-y.min()/S)/((y.max()-y.min())/S),0,1)
    skin=np.array(colour[:3])*(1-t[:,None])+np.array(colour[3:])*t[:,None]
    weight=q[y,x].astype('f')[:,None]/255
    face[y,x,:3]=np.uint8(skin*weight+face[y,x,:3]*(1-weight))
    layers[name]=Image.fromarray(select(ref,m))
lift('eyeL',[276,162,286,154,303,149,317,158,314,171,302,183,284,182,276,178],
    [276,156,296,149,311,150,316,168,303,184,283,181,277,175],[247,181,165,255,210,194])
lift('eyeR',[332,126,348,107,375,103,390,113,381,133,359,145,345,145],
    [336,124,351,108,382,102,398,112,378,135,350,146,342,143],[252,193,181,255,216,202])
lift('lip',[327,187,344,181,355,183,353,197,330,201],
    [328,188,343,181,357,184,352,198,329,201],[255,211,195,255,216,203])
# Extend the shaded neck under the jaw for the dialogue head roll.
neck=np.zeros_like(face)
neck[:,:,:3]=[224,145,143]
neck[:,:,3]=mask([358,214,410,155,418,173,418,222,359,224])
part('neck',neck)
part('face',face)
part('earring',jewel)
# Front fringe shares roots with back hair but ends above the face.
front=mask([168,0,544,0,544,135,488,149,455,131,432,110,403,145,398,183,
            373,182,376,128,344,104,336,149,318,151,289,154,275,171,
            298,213,275,215,219,170,173,162])
part('fringe',select(hair,front))
part('goggles',place(cut((574,616,342,190),(748,664)),(226,16,191,108)))
part('clip',place(cut((945,646,84,80),(987,680)),(365,66,44,39)))
part('blinkL',place(cut((683,907,83,39),(724,924)),(281,159,37,20)))
part('blinkR',place(cut((825,854,101,45),(869,880)),(340,117,47,20)))
part('voice',place(cut((784,978,57,42),(813,996)),(330,183,23,17)))
order=['nape','backHair','neck','torso','waist','rifle','face','earring','eyeL','eyeR','lip','blinkL','blinkR','voice','fringe','goggles','clip']
hidden={'blinkL','blinkR','voice'}
assembled=Image.new('RGBA',(W,H),(130,109,144,255))
for n in order:
    if n not in hidden:assembled.alpha_composite(layers[n])
assembled.resize((760,941),Image.Resampling.LANCZOS).convert('RGB').save(work/'Review/rest.png')
alt=Image.new('RGBA',(W,H),(131,110,146,255))
for n in order:
    if n not in {'eyeL','eyeR','lip'}:alt.alpha_composite(layers[n])
alt.crop((200*S,0,515*S,300*S)).save(work/'Review/expression.png')
if '--check' in sys.argv:sys.exit(0)

from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
from rectpack import newPacker, MaxRectsBssf
model=PSDImage.new('RGBA',(W,H))
# Keep alpha in the merged thumbnail as well as in all 17 layers.
model._background_color=None
packer=newPacker(rotation=False,pack_algo=MaxRectsBssf)
packer.add_bin(2048,3072)
parts={}
proof=Image.new('RGBA',(W,H))
for name in order:
    layer=layers[name]
    box=layer.getbbox()
    im=layer.crop(box)
    x,y=box[:2]
    if name not in hidden:proof.alpha_composite(layer)
    im.save(pieces/(name+'.png'))
    p=PixelLayer.frompil(im,model,name=name,top=y,left=x)
    p.visible=name not in hidden
    parts[name]=dict(x=x/S,y=y/S,w=im.width/S,h=im.height/S)
    packer.add_rect(im.width+14,im.height+14,name)
packer.pack()
assert len(packer.rect_list())==len(parts)
atlas=Image.new('RGBA',(2048,max(y+h for _,x,y,w,h,n in packer.rect_list())))
for _,x,y,w,h,n in packer.rect_list():
    cell=Image.open(pieces/(n+'.png'))
    atlas.paste(cell,(x+7,y+7))
    parts[n].update(u=x+7,v=y+7)
out=root/'public/riders'
atlas.save(out/'amber-talk.webp',method=5,quality=97,exact=True)
proof.crop((0,0,W,H)).resize((950,1176),Image.Resampling.LANCZOS).save(out/'amber-dialogue.webp',quality=95,method=5)
rig=dict(width=atlas.width,height=atlas.height,scale=S,parts=parts)
(root/'src/amberParts.json').write_text(json.dumps(rig,indent=2)+'\n')
(work/'Art/placement.json').write_text(json.dumps(rig,indent=2)+'\n')
model.save(work/'Amber_Dialogue.psd')
opened=PSDImage.open(work/'Amber_Dialogue.psd')
assert [s.name for s in opened]==order
print('PSD and atlas:',atlas.size,len(opened))
