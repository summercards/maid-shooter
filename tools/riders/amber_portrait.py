"""Register the original left dialogue drawing without resampling or reshaping it.
The previous decomposition supplies hidden overlaps and expression variants only.
Run in the same Python environment as dialogue_amber.py.
"""
import json
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

ROOT=Path(__file__).resolve().parents[2]
PREV=ROOT/'live2d/Characters/Amber/Dialogue_NB3'
ART=PREV.with_name('Dialogue_R02')
REVIEW=ART/'Review'
PIECES=ART/'Art/Layers'
PIECES.mkdir(exist_ok=True,parents=True)
W,H=760,941
rgb=np.array(Image.open(ART/'Source/Amber.jpg').convert('RGB'))[:,:W].copy()
Y,X=np.mgrid[:H,:W]
def poly(*points):
    pts=np.asarray(points,np.int32).reshape(-1,2)
    return cv.fillPoly(np.zeros((H,W),np.uint8),[pts],1).astype(bool)
def dilate(m,r):
    if not r:return m
    return cv.dilate(m.astype('uint8'),cv.getStructuringElement(cv.MORPH_ELLIPSE,(2*r+1,2*r+1))).astype(bool)
def erode(m,r):return ~dilate(~m,r)
def nearest(pixels,mask):
    y,x=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    return pixels[y,x]
def byte(v):return np.clip(np.round(v),0,255).astype('uint8')
def matte():
    # A JPEG checkerboard is baked into the supplied reference. Protect interior
    # highlights by restricting the key to a narrow outer contour and hair gaps.
    torso=poly(267,239,281,234,303,232,354,228,423,218,428,246,433,254,434,270,
      442,281,451,288,463,288,480,298,505,303,517,308,529,319,535,331,552,338,570,349,
      586,365,597,383,600,403,597,420,590,434,580,445,566,453,548,458,548,533,
      570,553,573,560,570,568,564,570,579,582,598,602,682,675,706,699,708,707,
      704,713,716,725,716,732,711,736,735,761,739,769,736,776,725,785,716,779,
      687,755,680,762,674,756,669,758,646,739,641,740,638,736,625,728,619,734,
      612,735,604,732,591,732,583,725,576,728,567,720,561,720,550,706,537,697,
      549,745,555,753,572,801,586,822,582,833,568,847,565,871,560,907,550,940,
      228,940,215,901,199,874,181,830,155,811,147,792,165,761,183,707,168,707,
      151,693,147,686,166,657,163,656,179,636,179,632,210,597,223,591,256,585,
      272,591,283,584,291,578,311,560,318,549,259,541,227,536,201,531,179,521,
      155,505,143,499,137,492,136,476,146,451,169,404,196,363,216,337,221,322,
      224,308,229,302,232,295,237,288,242,273,250,260,259,248)
    # Closed negative spaces between locks and above the head.
    a=rgb.astype('f')
    low=a.min(2)
    chroma=np.ptp(a,axis=2)
    possible=(low>207)&(chroma<19)
    _,cc,stats,_=cv.connectedComponentsWithStats(possible.astype('uint8'))
    holes=[k for k,(x,y,w,h,n) in enumerate(stats) if k and (
        (x<1 and y<1) or (x>260 and y<26) or
        (x>=455 and 80<y<248) or (x<273 and 175<y<225)
        or (x>306 and x<437 and 227<y<252))]
    hair=~np.isin(cc,holes)
    hair&=poly(179,0,531,0,534,245,443,245,429,258,315,256,264,242,206,239,179,222)
    # Keep only ink connected to the main silhouette, plus its wisps.
    _,heads,s,_=cv.connectedComponentsWithStats(hair.astype('uint8'))
    hair&=s[heads,4]>6
    # The fine light bands between two dark hair lines are hair highlights.
    hair|=poly(363,22,393,31,413,41,431,55,445,67,462,84,470,94,432,77,388,54)
    hair|=poly(241,115,258,98,263,181,247,217,235,194,229,168,233,140)
    hair|=poly(453,86,489,113,502,134,486,119)
    body=torso & (Y>=225)
    body=(erode(body,5)|(dilate(body,5)&(cc!=1)))
    body&=(Y>=232)|torso
    solid=hair|body
    # Refine the scope rail independently of the light upper sleeve.
    rail=poly(567,572,604,592,708,682,721,711,695,703,619,640)
    solid[rail]&=~possible[rail]
    # Reject stray background marks on JPEG block boundaries.
    _,islands,sz,_=cv.connectedComponentsWithStats(solid.astype('uint8'))
    solid&=(sz[islands,4]>30)
    # Colour estimates for subpixel linework. Remove the light matte from
    # edge texels only; preserve every RGB channel throughout the interior.
    edge=solid&~erode(solid,1)
    strength=np.maximum((235-low)/76,(chroma-6)/30)
    weight=np.where(edge,np.clip(strength,.035,1),solid.astype('f'))
    col=a.copy()
    ids=(weight<1)&edge
    w=weight[ids,None]
    col[ids]=np.maximum(0,(col[ids]-232*(1-w))/w)
    col[~solid]=0
    return np.dstack([byte(col),byte(weight*255)])
subject=matte()
def on(img,color):
    base=Image.new('RGBA',img.size,color)
    base.alpha_composite(img)
    return base.convert('RGB')
if __name__=='__main__':
    on(Image.fromarray(subject),'#543451').save(REVIEW/'contour.png')

# Label exactly one visible owner per pixel. The paths are in the unscaled
# reference space. They never change the position or color of a visible mark.
def owners():
    head=poly(170,0,540,0,540,255,433,253,426,247,425,234,418,232,
       425,230,431,220,419,220,412,216,419,218,420,185,372,200,
       356,232,359,239,360,252,330,249,310,237,295,233,281,234,268,240,160,239)
    body=~head
    waist=body&poly(80,560,240,557,278,573,291,577,321,577,352,581,
          377,583,526,646,572,785,635,867,642,945,95,945)
    rifle=body&poly(68,232,286,233,300,233,312,237,327,246,338,262,343,289,
          338,312,326,343,309,362,295,373,298,381,344,417,390,454,
          418,483,435,483,442,487,448,479,453,477,458,479,475,496,474,503,481,506,
          485,505,490,498,498,493,504,493,514,501,547,530,753,626,754,814,643,762,
          572,761,543,726,530,673,522,660,512,655,494,711,491,716,435,703,445,640,
          424,624,418,612,407,614,381,616,369,606,374,614,349,592,352,586,341,562,
          333,551,261,543,147,531,81,492)
    face=poly(274,153,279,147,276,126,287,134,299,143,312,151,304,141,321,149,
        315,139,336,148,324,134,322,108,326,127,324,77,347,94,364,102,
        385,113,390,125,390,150,386,160,395,148,398,134,399,150,393,170,
        392,176,399,166,406,153,410,133,420,120,429,120,440,132,442,145,
        439,152,431,160,421,166,414,167,411,171,401,191,391,202,372,220,358,231,
        353,233,334,227,316,220,309,215,303,208,299,197,287,179,278,172)
    head|=face
    ear=poly(420,162,426,161,428,172,435,181,436,190,431,201,414,196,
          414,188,418,177,422,168)&((rgb[:,:,0]>130)|(rgb[:,:,1]<104))
    rear=head&~face
    specs=poly(246,125,232,116,226,92,235,75,253,55,275,44,
           313,24,340,15,363,19,385,31,413,70,387,59,375,52,366,61,330,65,
           320,67,309,65,294,51,286,52,276,88,253,109)
    # The accessory rests above the animated bangs. Its gaps belong to hair.
    clip=poly(365,76,368,73,384,79,390,67,396,70,391,81,407,90,
        404,96,388,88,381,102,375,99,380,85)
    masks=dict(nape=np.zeros((H,W),bool),
          backHair=rear&(Y>=114),neck=~head&(Y<248),torso=~head&(Y>=248),
          waist=waist,rifle=rifle,face=face,earring=ear,
          eyeL=poly(277,162,283,157,297,151,310,153,317,164,311,174,302,182,285,180,278,174),
          eyeR=poly(338,126,346,116,358,111,372,109,387,111,388,120,380,131,361,141,343,141),
          lip=poly(329,187,345,183,354,184,353,196,332,200,329,195),
          fringe=rear&(Y<114),goggles=specs,clip=clip)
    # The earring crosses both the neck and bob. No other accessory sits over it.
    owner=np.full((H,W),'',dtype='<U10')
    for name,m in masks.items():owner[m]=name
    owner[ear]='earring'
    chin=poly(304,210,318,217,354,230,361,228,373,220,364,229,355,234,337,230,313,221)
    owner[chin]='face'
    owner[(owner=='rifle')&(Y>721)&(X<552)]='waist'
    owner[(owner=='backHair')&poly(400,187,414,168,420,168,415,190,407,194)]='neck'
    owner[subject[:,:,3]==0]=''
    assert np.all(owner[subject[:,:,3]>0]!='')
    return owner

previous=json.loads((PREV/'Art/placement.json').read_text())
def old(name):
    info=previous['parts'][name]
    layer=Image.new('RGBA',(W*2,H*2))
    layer.paste(Image.open(PREV/f'Art/Layers/{name}.png'),(round(info['x']*2),round(info['y']*2)))
    return np.array(layer.resize((W,H),Image.Resampling.LANCZOS))

def build_layers(owner):
    # Reveal artwork is confined to pixels *under* another opaque layer. The
    # original painting is copied last on the visible part, without filtering.
    layers={}
    opaque=subject[:,:,3]==255
    def visible(name):
        return owner==name
    def region(*names): return np.isin(owner,names)&opaque
    def make(name,under=None,patch=None):
        top=visible(name)
        out=np.zeros_like(subject)
        if under is not None:
            behind=under&opaque&~top
            if patch is None:patch=nearest(rgb,erode(top,2) if erode(top,2).any() else top)
            out[behind,:3]=patch[behind,:3]
            out[behind,3]=255
        out[top]=subject[top]
        layers[name]=out
    def fill(name,mask):
        # Use NB3 only for the occluded overlap. Feather the occluded side
        # into neighbouring seam colours, never into the original top pixels.
        top=visible(name)
        edge=nearest(rgb,erode(top,3))
        back=old(name)
        weight=(back[:,:,3]/255)*np.minimum(1,distance_transform_edt(~top)/5)
        pixels=byte(edge*(1-weight[:,:,None])+back[:,:,:3]*weight[:,:,None])
        make(name,mask,pixels)

    # In the rear bob, continue the painted wisps underneath the shifting tips.
    depth=old('nape')
    nape=poly(253,118,286,85,413,86,465,145,457,211,435,231,409,226,
           360,243,333,245,276,228,255,200)
    back=old('backHair')
    shade=np.where((depth[:,:,3]>160)[:,:,None],depth[:,:,:3],[102,81,111])
    cut=region('backHair','face','fringe','earring','goggles','clip')
    make('nape',cut&nape,byte(np.where((back[:,:,3]>190)[:,:,None],back[:,:,:3],shade)))
    # Neck stops behind the jaw. It follows the chest at the choker.
    neck=region('face','backHair','earring')&poly(337,206,407,165,421,167,
           425,210,426,248,361,248,355,225)
    patch=old('torso')
    neck|=region('torso')&(Y<253)&(X>354)&(X<427)
    make('neck',neck,byte(np.where((patch[:,:,3]>160)[:,:,None],patch[:,:,:3],[226,151,145])))
    armUnder=poly(268,251,313,237,336,244,404,268,534,319,548,563,508,640,
                401,658,309,591,319,532,273,392)
    fill('torso',region('rifle','waist')&armUnder)
    # Complete the top of the shoulder only where it was hidden by the
    # lower bob. Keep it attached to the shirt during the entrance rebound.
    join=poly(275,233,309,224,341,237,355,245,360,259,285,263)
    top=region('backHair','rifle')&join
    y,x=np.where(top)
    layers['torso'][y,x,:3]=rgb[270, np.clip(x,292,333)]
    layers['torso'][y,x,3]=255
    fill('waist',region('rifle')&poly(299,572,419,577,509,633,534,680,504,748,333,720))
    # One or two texels behind stationary internal seams avoid bilinear
    # transparency when the portrait is displayed at fractional scale.
    make('rifle',region('backHair')&dilate(visible('rifle'),3)&(Y>231))
    # Extend the cheek under the fringe with skin samples from the same face.
    # Eyelid and lip cutouts have a separate, clean backing for expression changes.
    bare=region('eyeL','eyeR','lip')
    clean=rgb.copy()
    for name,lower,upper in [('eyeL',[255,211,191],[247,178,168]),
                             ('eyeR',[255,216,201],[253,188,174]),
                             ('lip',[255,215,200],[255,209,194])]:
        part=visible(name)
        rows=Y[part]
        t=((rows-rows.min())/max(1,np.ptp(rows)))[:,None]
        clean[part]=byte(np.array(lower)*t+np.array(upper)*(1-t))
    skin=nearest(clean,erode(visible('face')|bare,3))
    fillFace=region('fringe','backHair','earring','clip')&dilate(visible('face'),11)
    # Soften skin left behind closed eyelids without blurring the iris.
    for name in ('eyeL','eyeR','lip'):
        m=visible(name)
        ring=dilate(m,6)&visible('face')
        ring&=(rgb[:,:,0]>221)&(rgb[:,:,1]>139)
        if ring.any():
            pad=nearest(rgb,ring)
            colour=cv.GaussianBlur(pad,(0,0),4)
            clean[m]=byte(.38*clean[m]+.62*colour[m])
    skin[bare]=clean[bare]
    make('face',bare|fillFace,skin)
    fill('backHair',region('fringe','earring','goggles')&dilate(visible('backHair'),10)&nape)
    for k in ['earring','eyeL','eyeR','lip']: make(k)
    for k in ['blinkL','blinkR','voice']:layers[k]=old(k)
    make('fringe',region('clip','goggles')&erode(cut,1))
    make('goggles')
    make('clip')
    # A small shared border at static joins eliminates subpixel transparency.
    # Where the sheets already contain painted overlaps, keep those unchanged.
    for name,above in [('fringe',['clip','goggles']),('backHair',['fringe','earring','eyeL','eyeR']),
          ('torso',['rifle','waist']),('neck',['face','backHair','earring']),
          ('face',['fringe','backHair']),('nape',['neck','fringe'])]:
        pix=region(*above)&dilate(visible(name),2)&(layers[name][:,:,3]==0)
        layers[name][pix]=subject[pix]
    return layers

hidden={'blinkL','blinkR','voice'}
def merge(layers,hide):
    output=Image.new('RGBA',(W,H))
    for name,img in layers.items():
        if name not in hide:output.alpha_composite(Image.fromarray(img))
    return output

def package(layers,paint):
    from psd_tools import PSDImage
    from psd_tools.api.layers import PixelLayer
    from rectpack import newPacker
    psd=PSDImage.new('RGBA',(W,H))
    psd._background_color=None
    packer=newPacker(rotation=False)
    packer.add_bin(1024,2048)
    parts={}
    for name,rgba in layers.items():
        box=Image.fromarray(rgba).getbbox()
        x,y,x1,y1=box
        crop=Image.fromarray(rgba).crop(box)
        crop.save(PIECES/(name+'.png'))
        layer=PixelLayer.frompil(crop,psd,name=name,top=y,left=x)
        layer.visible=name not in hidden
        parts[name]=dict(x=x,y=y,w=crop.width,h=crop.height)
        packer.add_rect(crop.width+12,crop.height+12,name)
    packer.pack()
    assert len(packer.rect_list())==len(parts)
    atlas=Image.new('RGBA',(1024,max(y+h for _,x,y,w,h,n in packer.rect_list())))
    for _,x,y,w,h,n in packer.rect_list():
        cell=Image.open(PIECES/(n+'.png'))
        atlas.paste(cell,(x+6,y+6))
        parts[n].update(u=x+6,v=y+6)
    out=ROOT/'public/riders'
    for img,name in [(atlas,'amber-talk'),(paint,'amber-dialogue')]:
        target=out/(name+'.webp')
        img.save(target,lossless=True,exact=True,method=5)
        assert np.array_equal(np.array(img),np.array(Image.open(target)))
    meta=json.dumps(dict(width=atlas.width,height=atlas.height,scale=1,parts=parts),indent=2)+'\n'
    (ROOT/'src/amberParts.json').write_text(meta)
    (ART/'Art/placement.json').write_text(meta)
    psd.save(ART/'Amber_Dialogue.psd')
    assert len(PSDImage.open(ART/'Amber_Dialogue.psd'))==len(layers)
    print('Built',atlas.size,len(parts),'layers')

if __name__=='__main__':
    import sys
    layers=build_layers(owners())
    result=merge(layers,hidden)
    assert np.array_equal(subject,np.array(result)), 'Part overlaps changed the source'
    result.save(REVIEW/'rest.png')
    on(merge(layers,{'eyeL','eyeR','lip'}),'#6b5079').crop((175,0,530,272)).save(REVIEW/'expression.png')
    if '--check' not in sys.argv:package(layers,result)
