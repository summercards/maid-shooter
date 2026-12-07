from pathlib import Path
import hashlib
import json
import math
import random
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage

root=Path(__file__).resolve().parent
source=root.parent/'v014'/'texture_sheet_sources'
size=1024
guard=5
index=json.loads((source/'index.json').read_text('utf8'))
live=json.loads((root/'live_probe.json').read_text('utf8'))

def key_for(layer,node):
    if layer=='pelvis':
        return {'左胯｜独立贴图':'pelvis_left','右胯｜独立贴图':'pelvis_right'}[node]
    return layer+'_lift' if layer.startswith('leg_') and node=='抬摆时的大腿原色贴图' else layer

tiles={}
for mesh in live['objects']:
    xmin,ymin,xmax,ymax=mesh['uv'][mesh['active_uv']]
    for node in mesh['nodes']:
        key=key_for(mesh['id'],node['name'])
        w,h=node['size']
        assert index[key]['size']==[w,h] and node['space']=='sRGB'
        x0=min(0,math.floor(xmin*w-1.5))
        y0=min(0,math.floor((1-ymax)*h-1.5))
        x1=max(w,math.ceil(xmax*w+1.5))
        y1=max(h,math.ceil((1-ymin)*h+1.5))
        tiles[key]={'id':key,'objects':mesh['id'],'original_wh':(w,h),
                    'expanded_box':(x0,y0,x1,y1),
                    'source_sha256':index[key]['sha256']}
assert len(tiles)==32 and set(tiles)==set(index)

def scaled_items(scale):
    scaled=[]
    for key,part in tiles.items():
        x0,y0,x1,y1=part['expanded_box']
        w,h=x1-x0,y1-y0
        sw,sh=(w,h) if w*h<=3650 else (round(w*scale),round(h*scale))
        scaled.append((key,sw+2*guard,sh+2*guard))
    return scaled

def overlap(a,b):
    return a[0]<b[2] and a[2]>b[0] and a[1]<b[3] and a[3]>b[1]

def cut_free(rect,used):
    x0,y0,x1,y1=rect
    l,t,r,b=used
    if not overlap(rect,used):
        return [rect]
    out=[]
    if l>x0:
        out.append((x0,y0,l,y1))
    if t>y0:
        out.append((x0,y0,x1,t))
    if r<x1:
        out.append((r,y0,x1,y1))
    if b<y1:
        out.append((x0,b,x1,y1))
    return out

def compact(rects):
    def included(a,b):
        return a[0]>=b[0] and a[1]>=b[1] and a[2]<=b[2] and a[3]<=b[3]
    distinct=list(dict.fromkeys(rects))
    return [r for i,r in enumerate(distinct) if not any(i!=j and included(r,s) for j,s in enumerate(distinct))]

def pack(items,rotation,heuristic):
    free=[(0,0,size,size)]
    placed={}
    for key,w,h in items:
        best=None
        for f in free:
            x0,y0,x1,y1=f
            dx,dy=x1-x0,y1-y0
            for tw,th,turned in ([(w,h,False),(h,w,True)] if rotation and w!=h else [(w,h,False)]):
                if tw>dx or th>dy:
                    continue
                sx,sy=dx-tw,dy-th
                score=(min(sx,sy),max(sx,sy)) if heuristic==0 else (dx*dy-tw*th,min(sx,sy))
                value=(score,y0,x0,turned)
                if best is None or value<best[0]:
                    best=(value,(x0,y0,x0+tw,y0+th),turned)
        if best is None:
            return None
        _,area,turned=best
        placed[key]=(area,turned)
        free=compact([piece for f in free for piece in cut_free(f,area)])
    return placed

def search(scale,rotation,tries=100):
    block=scaled_items(scale)
    if sum(w*h for _,w,h in block)>size*size:
        return None
    rng=random.Random(513)
    orderkey=[
        lambda t:t[1]*t[2],lambda t:max(t[1:]),lambda t:t[1]+t[2],lambda t:t[1],lambda t:t[2],
        lambda t:min(t[1:]),lambda t:t[1]*t[2]**.7,lambda t:t[1]**.7*t[2]]
    for attempt in range(tries):
        if attempt<len(orderkey):
            order=sorted(block,key=orderkey[attempt],reverse=True)
        else:
            variability=rng.choice((.13,.23,.5))
            base=rng.choice(orderkey[:4])
            order=sorted(block,key=lambda t:base(t)*rng.uniform(1-variability,1+variability),reverse=True)
        for h in (0,1):
            if result:=pack(order,rotation,h):
                return result
    return None

def optimum(rotation):
    for cent in range(100,72,-1):
        if sorted_tiles:=search(cent/100,rotation,tries=121):
            return cent/100,sorted_tiles
    raise RuntimeError('Unable to fit 32 textures with five-pixel margins')

start=time.monotonic()
straight=optimum(False)
rotated=optimum(True)
scale,positions=rotated if rotated[0]>=straight[0]+.0199 else straight
print(f"Packing scale: {scale:.0%}, upright {straight[0]:.0%}, rotatable {rotated[0]:.0%} in {time.monotonic()-start:.2f}s",flush=True)

atlas=Image.new('RGBA',(size,size))
labels={}
for key,(outer,turned) in positions.items():
    part=tiles[key]
    png=source/(key+'.png')
    assert hashlib.sha256(png.read_bytes()).hexdigest()==part['source_sha256']
    w,h=part['original_wh']
    x0,y0,x1,y1=part['expanded_box']
    base=Image.new('RGBA',(x1-x0,y1-y0))
    base.paste(Image.open(png).convert('RGBA'),(-x0,-y0))
    l,t,r,b=outer
    inner=(l+guard,t+guard,r-guard,b-guard)
    il,it,ir,ib=inner
    iw,ih=ir-il,ib-it
    resized=(ih,iw) if turned else (iw,ih)
    base=base.resize(resized,Image.Resampling.LANCZOS)
    if turned:
        base=base.transpose(Image.Transpose.ROTATE_270)
    buf=np.zeros((b-t,r-l,4),np.uint8)
    buf[guard:-guard,guard:-guard]=np.asarray(base)
    alpha=buf[:,:,3]
    assert np.any(alpha)
    near_opaque=alpha>=32
    dist,ind=ndimage.distance_transform_edt(~near_opaque,return_indices=True)
    edge=(alpha==0)&(dist<=guard+3)
    buf[edge,:3]=buf[ind[0][edge],ind[1][edge],:3]
    atlas.paste(Image.fromarray(buf),(l,t))
    part.update(rect=inner,resampled_native_wh=resized,allocation=outer,clockwise=turned)
    labels[key]=part

rects=list(positions.values())
for i,(a,_) in enumerate(rects):
    assert all(0<=v<=size for v in a)
    assert all(not overlap(a,b) for b,_ in rects[i+1:])
a=np.array(atlas)[:,:,3]
for key,(rect,_) in positions.items():
    l,t,r,b=rect
    alpha=a[t:b,l:r]
    assert not (alpha[:guard].any() or alpha[-guard:].any() or alpha[:,:guard].any() or alpha[:,-guard:].any()),key
out=root/'live2d_reference_atlas_v015.png'
atlas.save(out,optimize=True)
report={'size':(size,size),'guard_each_px':guard,'minimum_between_contents_px':2*guard,'larger_source_linear_scale':scale,
        'atlas_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'rectangles':labels}
(root/'live2d_reference_atlas_v015.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

board=Image.new('RGB',(size,size),'#27313d')
d=ImageDraw.Draw(board)
for y in range(0,size,24):
    for x in range(0,size,24):
        if (x//24+y//24)%2:
            d.rectangle((x,y,x+23,y+23),fill='#354252')
board.paste(atlas,(0,0),atlas)
board.save(root/'atlas_preview_v015.png',optimize=True)
print(json.dumps({'tiles':len(labels),'atlas_size':size,'scale':scale,'rotated':sum(t[1] for t in positions.values()),
                  'guard':guard,'atlas_sha256':report['atlas_sha256']},ensure_ascii=True))

