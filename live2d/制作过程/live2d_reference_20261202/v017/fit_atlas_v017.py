from pathlib import Path
import hashlib
import json

import cv2
from PIL import Image, ImageDraw, ImageFont
import numpy as np
from scipy import ndimage
from hem_to_reference import restore_endpoint_profile

root=Path(__file__).resolve().parent
previous=root.parent/'v016'
old_path=previous/'live2d_reference_atlas_v016.png'
old=Image.open(old_path).convert('RGBA')
meta=json.loads((previous/'live2d_reference_atlas_v016.json').read_text('utf8'))
layout=meta['rectangles']
size=meta['size'][0]
guard=meta['guard_each_px']
assert size==1024 and guard==5
pairs={
 'skirt_front':('red','front'),
 'skirt_back':('red','back'),
 'skirt_lace':('white','front'),
 'skirt_lace_back':('white','back'),
}
attached=(Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-477208d2-7220-4151-be91-4446ebfd14e8.png"),Path(r"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-e03529a9-cf9e-4a04-a0a1-3699eca1ba27.png"))

def fingerprint(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
assert fingerprint(old_path)==meta['atlas_sha256']

def connected(shape):
    tags,n=ndimage.label(shape)
    hist=np.bincount(tags.ravel(),minlength=n+1)
    hist[0]=0
    return tags==hist.argmax(),hist[1:]

def silhouette_bounds(solid):
    y,x=np.where(solid)
    cols=np.unique(x)
    top=np.full(solid.shape[1],solid.shape[0],dtype=float)
    bottom=np.full(solid.shape[1],-1.,dtype=float)
    np.minimum.at(top,x,y)
    np.maximum.at(bottom,x,y)
    xx=np.arange(solid.shape[1])
    # Pixel boundaries, in a coordinate system with centers at x+.5/y+.5.
    return cols[0],cols[-1]+1,np.interp(xx,cols,top[cols]),np.interp(xx,cols,bottom[cols]+1)

def tidy_target(alpha,support):
    part,counts=connected(alpha>=120)
    assert part.sum()>=5000
    void=ndimage.binary_fill_holes(part)&~part
    tagged,n=ndimage.label(void)
    small=np.bincount(tagged.ravel())
    if n:
        part|=void&(small[tagged]<=6)
    source=alpha.astype(np.float32)/255
    dist=ndimage.distance_transform_edt(~part)
    source=np.where(dist<=1.8,source,0)
    x=ndimage.gaussian_filter(source,.53)
    shifted=np.clip((x-.06)/.90,0,1)
    shift=np.where(ndimage.distance_transform_edt(support<100)<=.9,shifted,0)
    y=np.rint(shift*255).astype(np.uint8)
    revised,hist=connected(y>=130)
    assert len([n for n in hist if n>5])==1
    cover=(revised&part).sum()/(revised|part).sum()
    assert cover>.977,cover
    return y,cover

def safe_texture(src):
    alpha=src[:,:,3]
    solid,n=connected(alpha>=110)
    assert solid.sum()>5000
    cover=solid.sum()/max(1,(alpha>=110).sum())
    assert cover>.995,cover
    core=(alpha>=230)&solid
    good=ndimage.binary_erosion(core,iterations=1)
    iy,ix=ndimage.distance_transform_edt(~good,return_indices=True,return_distances=False)
    rgb=src[iy,ix,:3]
    return rgb,solid,cover

def align_texture(src,target,panel_id):
    rgb,solid,src_contiguous=safe_texture(src)
    a,b,st,sb=silhouette_bounds(solid)
    c,d,tt,tb=silhouette_bounds(target>=128)
    h,w=target.shape
    k=3
    y,x=((q+.5)/k for q in np.mgrid[:h*k,:w*k])
    u=np.clip((x-c)/max(1,d-c),0,1)
    xmap=a+u*(b-a)
    full=np.arange(src.shape[1])
    sy0=np.interp(xmap-.5,full,st)
    sy1=np.interp(xmap-.5,full,sb)
    ty0=np.interp(x-.5,np.arange(w),tt)
    ty1=np.interp(x-.5,np.arange(w),tb)
    t=np.clip((y-ty0)/np.maximum(1.4,ty1-ty0),0,1)
    # Match the waist and lip positions without lowering the hanging hem
    # or shifting the original plane relative to the side trim.
    sample_mode=ndimage.gaussian_filter1d
    smooth_source_end=np.interp(xmap-.5,full,sample_mode(sb,src.shape[1]*.029))
    smooth_target_end=np.interp(x-.5,np.arange(w),sample_mode(tb,w*.029))
    stable_t=np.clip((y-ty0)/np.maximum(2,smooth_target_end-ty0),0,1)
    stable=sy0+stable_t*np.maximum(1,smooth_source_end-sy0)
    exact=sy0+t*np.maximum(1,sy1-sy0)
    q=np.clip((t-.28)/.72,0,1)
    balance=q*q*(3-2*q)
    ymap=stable*(1-balance)+exact*balance
    sx=np.clip(xmap-.5,0,src.shape[1]-1)
    sy=np.clip(ymap-.5,0,src.shape[0]-1)
    tex=cv2.remap(rgb,sx.astype(np.float32),sy.astype(np.float32),cv2.INTER_CUBIC,
                 borderMode=cv2.BORDER_REPLICATE)
    tex=np.array(Image.fromarray(tex).resize((w,h),Image.Resampling.LANCZOS))
    return tex,src_contiguous

def bleed_rgb(view):
    alpha=view[:,:,3]
    safe=(alpha>=50)
    dy,ind=ndimage.distance_transform_edt(~safe,return_indices=True)
    spread=(alpha==0)&(dy<=7)
    view[spread,:3]=view[ind[0][spread],ind[1][spread],:3]
    y,x=alpha.shape
    assert not (alpha[:guard].any() or alpha[-guard:].any() or alpha[:,:guard].any() or alpha[:,-guard:].any())

out=np.array(old)
original=out.copy()
touched=np.zeros((size,size),bool)
stats={}
for tile,(family,side) in pairs.items():
    src=root/'skirt_parts_v017'/(family+'_'+side+'.png')
    pixels=np.array(Image.open(src).convert('RGBA'))
    l,t,r,b=layout[tile]['rect']
    support=np.array(Image.open(root/(tile+'_support.png')).convert('L'))
    target,np_iou=tidy_target(original[t:b,l:r,3],support)
    target,endpoint=restore_endpoint_profile(tile,layout[tile]["rect"],target)
    rgb,coherent=align_texture(pixels,target,tile)
    out[t:b,l:r,:3]=rgb
    out[t:b,l:r,3]=target
    x1,y1,x2,y2=layout[tile]['allocation']
    tile_patch=out[y1:y2,x1:x2]
    bleed_rgb(tile_patch)
    touched[y1:y2,x1:x2]=True
    stats[tile]={'source_sha256':fingerprint(src),'continuous_at_alpha_110':coherent,
                 'atlas_outline_iou':round(float(np_iou),6),'source_dimensions':[pixels.shape[1],pixels.shape[0]], 'reference_endpoint_fit': endpoint,
                 'rgb_mean_change_opaque':round(float(np.abs(original[t:b,l:r,:3].astype(int)-rgb.astype(int))[target>=128].mean()),3)}
assert np.array_equal(out[~touched],original[~touched])
png=root/'live2d_reference_atlas_v017.png'
Image.fromarray(out).save(png,optimize=True)
meta['atlas_sha256']=fingerprint(png)
meta['skirt_source_attachments']=[fingerprint(p) for p in attached]
meta['updated_rectangles']=list(pairs)
(root/'live2d_reference_atlas_v017.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n','utf8')
(root/'fit_v017.json').write_text(json.dumps({'texture_scope_exact':True,'atlas_sha256':meta['atlas_sha256'],
         'attachments':meta['skirt_source_attachments'],'regions':stats},ensure_ascii=False,indent=2)+'\n','utf8')

def board(s):
    pic=Image.new('RGB',s,'#2e3743')
    d=ImageDraw.Draw(pic)
    for y in range(0,s[1],18):
        for x in range(0,s[0],18):
            if (x//18+y//18)%2:
                d.rectangle((x,y,x+17,y+17),fill='#394554')
    return pic

preview=board((1024,1024))
present=Image.fromarray(out)
preview.paste(present,(0,0),present)
preview.save(root/'atlas_preview_v017.png',optimize=True)
labels={'skirt_front':'酒红外裙前片','skirt_back':'酒红外裙后片','skirt_lace':'白衬裙前片','skirt_lace_back':'白衬裙后片'}
title=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',30)
label=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',20)
proof=Image.new('RGB',(1396,640),'#141a23')
d=ImageDraw.Draw(proof)
d.text((20,16),'裙片原画替换 · 原图集槽位对照',font=title,fill='#edf1f8')
for j,(which,image) in enumerate([('v016',old),('v017',present)]):
    y=68+j*278
    for i,key in enumerate(pairs):
        x=18+i*345
        d.text((x,y),which+' · '+labels[key],font=label,fill='#e1e8f2')
        tex=image.crop(layout[key]['rect'])
        card=board((322,225))
        ratio=min((card.width-10)/tex.width,(card.height-10)/tex.height)
        tex=tex.resize((round(tex.width*ratio),round(tex.height*ratio)),Image.Resampling.LANCZOS)
        card.paste(tex,((322-tex.width)//2,(225-tex.height)//2),tex)
        proof.paste(card,(x,y+36))
proof.save(root/'atlas_slot_comparison_v017.png',optimize=True)
print(json.dumps(stats,ensure_ascii=False))


