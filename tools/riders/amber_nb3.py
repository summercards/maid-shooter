"""Retarget the two approved NB3 sheets to Amber's authored 83 skinned meshes.
Run with Python 3.12, numpy, opencv-python-headless, pillow and scipy.
No generation, camera changes, new actions or Blender edits are involved.
"""
from pathlib import Path
import gzip, json, struct
import cv2 as cv
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
A = ROOT/'live2d/Characters/Amber'
OLD = A/'Stage03'
NEW = A/'Rev04_NB3'
NB = A/'Art/NB3_Amber_Test01'
PUB = ROOT/'public/riders'
SLOTS = json.loads((OLD/'Art/slots.json').read_text())
for sub in ['Art/Layers','Textures','Export','Review']:
    (NEW/sub).mkdir(parents=True,exist_ok=True)
def rgba(path):
    return np.array(Image.open(path).convert('RGBA'))
def u8(array):
    return np.clip(np.rint(array),0,255).astype(np.uint8)
def mix(a,b,weight):
    return u8(a+(b.astype('f')-a)*np.asarray(weight)[...,None])
def extend(im,mask):
    y,x=distance_transform_edt(~mask,return_distances=False,return_indices=True)
    return im[y,x]
def sample(src,xy):
    return cv.remap(src,xy.astype('f'),None,cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
def warp(src,coords,box):
    # Calibration pairs: cropped Stage03 L (footprint 816 x 822) -> sheet texels.
    # Interpolate a coarse displacement field, sample the actual art only once.
    x,y,w,h=box
    pairs=np.array(coords,dtype=float).reshape(-1,4)
    tps=RBFInterpolator(pairs[:,:2],pairs[:,2:],smoothing=2)
    gy,gx=np.mgrid[:h+5:5,:w+5:5]
    pts=np.stack([gx+x,gy+y],-1)
    mapped=tps(pts.reshape(-1,2)).reshape(pts.shape).astype('f')
    iy,ix=np.mgrid[:h,:w].astype('f')
    field=cv.remap(mapped,ix/5,iy/5,cv.INTER_LINEAR)
    return sample(src,field)

# Fitted to goggles, hair tips, iris, finger positions, gun, hem, band,
# knees, ankles and soles. Never mirror the right-facing pose into other views.
FULL=[
435,94,544,158, 467,57,580,123, 532,10,659,75, 583,15,720,78,
627,5,763,65, 645,50,783,113, 655,102,799,163, 645,131,787,199,
585,75,710,145, 562,45,688,105, 632,48,761,115, 612,116,739,193,
558,112,683,185, 559,137,684,209, 494,144,609,221, 471,138,582,213,
627,143,756,216, 603,174,730,256, 528,140,653,217, 572,141,699,218,
676,123,812,199, 732,137,880,214, 814,164,966,245, 791,185,942,273,
730,190,873,273, 729,245,874,332, 700,249,842,340, 693,199,841,278,
653,193,790,274, 641,214,776,303, 628,241,761,334, 669,232,804,326,
635,307,768,406, 609,295,739,390, 546,230,675,313, 597,194,726,279,
542,211,665,296, 548,256,670,347, 511,286,630,381, 449,276,564,370,
482,228,599,317, 417,169,527,248, 462,142,572,220, 446,187,560,269,
410,167,516,248, 458,252,568,346, 392,211,497,305, 439,202,548,291,
353,166,453,244, 297,168,391,247, 285,145,378,223, 193,184,274,271,
233,175,320,257, 173,229,253,321, 159,258,236,356, 202,227,283,317,
286,289,375,390, 313,316,409,420, 375,235,476,327, 455,296,571,405,
284,222,375,317, 163,330,242,426, 217,318,296,416, 272,368,363,474,
160,435,239,550, 232,459,322,572, 153,474,224,594, 220,493,303,618,
90,549,161,662, 166,584,241,706, 53,654,120,789, 93,668,168,806,
37,693,101,832, 87,693,158,836, 4,805,65,960, 25,694,87,835, 130,783,207,939,
82,757,151,904, 54,810,118,966, 320,336,425,447, 392,430,513,556,
493,423,614,541, 431,483,550,610, 510,463,630,581, 484,566,602,693,
564,532,688,651, 568,670,692,811, 611,659,742,795, 589,699,714,842,
648,697,768,836, 657,757,791,906, 589,816,713,973, 700,790,842,946,
627,818,753,976]
# Independent layer correspondences under moving occluders. The original
# depth masks split the groups much more finely than the second sheet does.
PARTS={
'Head.S':[558,111,128,143, 611,114,181,153, 626,145,204,181, 601,173,180,211,
          548,157,106,206, 573,77,149,114, 571,133,142,168, 594,148,163,188],
'Hair':[439,100,285,151, 493,140,341,216, 517,17,381,70, 594,12,452,62,
        571,94,409,158, 632,80,481,139, 626,140,475,224],
'Prop':[585,149,696,109, 672,122,811,78, 730,139,881,95, 813,163,966,122,
        642,183,769,150, 700,246,839,215, 728,237,878,205, 730,198,872,166,
        650,225,785,190, 604,215,718,189],
'Body':[415,171,103,304, 463,147,142,292, 545,139,188,286, 550,219,205,360,
        542,264,214,407, 500,287,179,428, 443,275,117,447, 410,240,76,384,
        472,233,165,409, 521,191,187,339],
'Shorts':[159,254,282,377, 189,188,303,317, 283,146,385,277, 410,170,480,293,
          454,250,523,363, 284,288,389,405, 378,234,453,355, 282,207,389,334],
'Arm.R':[541,202,583,344, 593,189,628,338, 631,304,635,444, 629,241,650,388,
         668,221,687,374, 684,204,711,351],
'Leg.L':[160,339,221,555, 272,361,308,594, 174,255,245,479, 282,302,335,519,
         210,230,288,459, 151,473,192,681, 210,495,253,702, 55,652,117,832, 94,670,153,844,
         37,693,96,882, 84,692,139,883, 7,804,69,982, 130,781,179,958],
'Leg.R':[292,295,479,517, 370,240,537,456, 451,288,611,515, 409,448,598,653,
         504,459,669,651, 569,669,745,836, 610,657,781,819, 588,700,774,885,
         646,698,827,881, 590,810,784,982, 694,792,879,961],
}
def part_name(name):
    if name.startswith('Hair.'):return 'Hair'
    if name.startswith('Sock.'):return name.replace('Sock','Leg')
    return name

def register(src,plate):
    # Dense residual alignment against the old seams. Limit correction so that
    # new facial expression and ink detail don't revert to the old features.
    reg=warp(plate,FULL,(0,0,816,822))
    def gray(a):
        return cv.cvtColor(mix(np.full_like(a[:,:,:3],83),a[:,:,:3],a[:,:,3]/255),cv.COLOR_RGB2GRAY)
    flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_MEDIUM)
    flow.setFinestScale(0)
    d=flow.calc(gray(src),gray(reg),None)
    d=cv.GaussianBlur(np.clip(d,-8,8),(0,0),2.3)
    y,x=np.mgrid[:822,:816]
    d*=np.clip(((x-604)**2+(y-111)**2-850)/900,0,1)[:,:,None]
    return sample(reg,np.stack((x,y),-1)+d)

def left_parts():
    original=rgba(OLD/'Source/L.png')[76:898,645:1461]
    plate=rgba(NB/'01_Amber.png')
    pieces=rgba(NB/'02_Amber_Parts.png')
    aligned=register(original,plate)
    aligned=cv.copyMakeBorder(aligned,4,4,4,4,cv.BORDER_CONSTANT)
    result={}
    for p in SLOTS:
        if p['view']!='L': continue
        name=p['name']
        img=rgba(OLD/p['file'])
        x,y,w,h=p['rect']
        vis=np.array(Image.open(OLD/f"Art/Masks/{p['key']}_visible.png"))>0
        patch=np.array(Image.open(OLD/f"Art/Masks/{p['key']}_patch.png"))>0
        assert not np.any((img[:,:,3]>0)&~(vis|patch))
        xx,yy=x-645,y-76
        crop=aligned[yy+4:yy+4+h,xx+4:xx+4+w]
        old=img[:,:,:3].copy()
        # Keep the fine original line only where ink falls outside the
        # assigned part (e.g. an eyelash, front strands or a tiny finger).
        conf=crop[:,:,3]/255.
        delta=np.max(np.abs(old.astype('f')-crop[:,:,:3]),axis=2)
        edge=distance_transform_edt(vis)
        if not name.startswith(('Head','Hair')):
            conf*=1-np.clip((4-edge)/3,0,1)*np.clip((delta-55)/110,0,1)
        paint=mix(old,crop[:,:,:3],conf)
        img[:,:,:3][vis]=paint[vis]
        if patch.any():
            key=part_name(name)
            nearest=extend(paint,vis)
            base=mix(old,nearest,.17)
            if key in PARTS:
                sheet=warp(pieces,PARTS[key],(xx,yy,w,h))
                diff=np.max(np.abs(old.astype('f')-sheet[:,:,:3]),axis=2)
                weight=(sheet[:,:,3]/255.)*np.clip((95-diff)/48,0,1)
                base=mix(base,sheet[:,:,:3],weight)
            img[:,:,:3][patch]=base[patch]
        result[name]=img
    return result

def other_view(p,left):
    # Match materials (not viewing direction). Keep back emblem, side-specific
    # buckles, socks, far hand and the hidden half of the rifle from Stage03.
    img=rgba(OLD/p['file'])
    name=p['name']
    ref=left.get(name,left.get(name.replace('.L','.R')))
    assert ref is not None,name
    a=img[:,:,:3].astype('f')
    inside=img[:,:,3]>120
    def stats(im):
        colors=im[:,:,:3][im[:,:,3]>120].astype('f')
        return np.percentile(colors,[15,50,85],axis=0)
    ref0=rgba(OLD/'Art/Layers'/('L_'+(name if name in left else name.replace('.L','.R'))+'.png'))
    # Learn the signed tonal differences from the same material in the
    # left pose. Preserve local shadows/highlights specific to this view.
    changes=np.clip(stats(ref)-stats(ref0),-15,15)
    shift=(a/255.)[:,:,None,:]
    tone=np.clip(1-abs(shift-np.array([.2,.5,.8])[None,None,:,None])/.35,0,1)
    a+=np.sum(changes*tone,axis=2)/np.maximum(.001,tone.sum(axis=2))
    # Reuse ink and texture on correspondingly shaped equipment via local UV.
    if name.startswith(('Bag','Flap','Buckle','Goggles','Clip','Shoe','Band')):
        h,w=a.shape[:2]
        src=ref.copy()
        if p['view']=='R' and name.startswith(('Clip','Goggles','Shoe')):src=src[:,::-1]
        c=cv.resize(src,(w,h),interpolation=cv.INTER_CUBIC)
        diff=np.max(abs(a-c[:,:,:3]),axis=2)
        a=mix(a,c[:,:,:3],.65*(c[:,:,3]/255.)*np.clip((48-diff)/30,0,1)).astype('f')
    # Sample only inside opaque material when restoring ink contrast.
    safe=extend(a,inside)
    a+=(a-cv.GaussianBlur(safe,(0,0),1.15))*.25
    img[:,:,:3][inside]=u8(a)[inside]
    return img

def pack_atlas():
    left=left_parts()
    pages={i:rgba(OLD/f'Textures/Amber_{i}_Color.png') for i in [1,2]}
    poses={v:Image.new('RGBA',(1672,941)) for v in 'LBR'}
    layers={}
    for p in reversed(SLOTS):
        view=p['view']
        pixels=left[p['name']] if view=='L' else other_view(p,left)
        assert np.array_equal(pixels[:,:,3],rgba(OLD/p['file'])[:,:,3])
        im=Image.fromarray(pixels)
        im.save(NEW/p['file'])
        poses[view].alpha_composite(im,p['rect'][:2])
        x,y,w,h=p['slot']
        thumb=np.array(im.resize((w,h),Image.Resampling.LANCZOS))
        cell=pages[p['page']][y:y+h,x:x+w]
        assert np.array_equal(thumb[:,:,3],cell[:,:,3]),p['key']
        mask=thumb[:,:,3]>0
        cell[:,:,:3][mask]=thumb[:,:,:3][mask]
        layers[p['key']]=int(mask.sum())
    assert len(layers)==83
    for i,page in pages.items():
        # Colour bleed into zero-alpha texels prevents a coloured fringe in
        # minified atlas samples, without changing any coverage or slot.
        page[:,:,:3]=extend(page[:,:,:3],page[:,:,3]>0)
        Image.fromarray(page).save(NEW/f'Textures/Amber_{i}_Color.png')
    (NEW/'Art/slots.json').write_text(json.dumps(SLOTS,ensure_ascii=False,indent=1))
    report={}
    for view,im in poses.items():
        ref=rgba(OLD/f'Source/{view}.png')
        current=np.array(im)
        assert np.array_equal(ref[:,:,3],current[:,:,3])
        im.save(NEW/f'Art/{view}.png')
        report[view]={'layers':len([k for k in layers if k.startswith(view+'_')]),
                      'changed':int(np.count_nonzero(np.any(ref!=current,axis=2)&(current[:,:,3]>0))),
                      'silhouette_delta':0}
    (NEW/'Review/atlas.json').write_text(json.dumps(report,indent=2))
    print(report)

def export_model():
    # Replace embedded PNG data and update offsets in one pass. No mesh,
    # skin, normal, animation, material or non-image buffer is regenerated.
    data=(OLD/'Export/Amber_Base.glb').read_bytes()
    end=20+struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:end])
    blob=data[end+8:]
    images={t['bufferView']:t['name'] for t in doc['images'] if t['name'].endswith('_Color')}
    assert set(images.values())=={'Amber_1_Color','Amber_2_Color'}
    binary=bytearray()
    for idx,v in enumerate(doc['bufferViews']):
        start=v.get('byteOffset',0)
        payload=blob[start:start+v['byteLength']]
        if idx in images:
            path=f'Textures/{images[idx]}.png'
            assert payload==(OLD/path).read_bytes()
            payload=(NEW/path).read_bytes()
        v.update(byteOffset=len(binary),byteLength=len(payload))
        binary.extend(payload)
        binary.extend(bytes(-len(binary)%4))
    doc['buffers'][0]['byteLength']=len(binary)
    meta=json.dumps(doc,separators=(',',':')).encode()
    meta+=b' '*(-len(meta)%4)
    glb=struct.pack('<4sIII4s',b'glTF',2,28+len(meta)+len(binary),len(meta),b'JSON')
    glb+=meta+struct.pack('<I4s',len(binary),b'BIN\0')+binary
    (NEW/'Export/Amber_Base.glb').write_bytes(glb)
    (PUB/'amber-model.glb.gz').write_bytes(gzip.compress(glb,compresslevel=5,mtime=0))

def portraits():
    plate=rgba(NB/'01_Amber.png')
    alpha=plate[:,:,3]
    # Remove isolated generation specks, retaining isolated wisps.
    alpha[alpha<12]=0
    plate[alpha==0]=0
    for name,box,size in [('full',(26,29,1006,1009),880),('face',(541,43,821,323),256)]:
        im=Image.fromarray(plate).crop(box).resize((size,size),Image.Resampling.LANCZOS)
        im.save(PUB/f'amber-{name}.webp',quality=96,method=6)
if __name__=='__main__':
    pack_atlas()
    export_model()
    portraits()
