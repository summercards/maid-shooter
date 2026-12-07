from pathlib import Path
import math
import sys
import json
import cv2
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageFont

out=Path(__file__).parent
source=Image.open(sys.argv[1]).convert("RGBA")
px=np.asarray(source)
H,W=px.shape[:2]
s=4
# Trace the underside seam from the far left roll to the right-most turn.
# Each cubic ends on the fold's actual painted highlight or inner crease.
seam_start=(-24,794)
seam=[
 ((31,794),(103,791),(125,789)),
 ((137,759),(141,723),(144,685)),
 ((153,650),(177,597),(192,558)),
 ((207,554),(239,554),(234,568)),
 ((220,585),(289,577),(306,552)),
 ((323,518),(345,476),(370,447)),
 ((389,453),(415,477),(409,492)),
 ((400,518),(460,538),(504,534)),
 ((524,532),(531,525),(532,513)),
 ((547,474),(555,460),(566,452)),
 ((594,458),(621,478),(625,499)),
 ((614,516),(626,536),(653,543)),
 ((677,554),(711,553),(722,539)),
 ((724,524),(743,491),(752,473)),
 ((782,474),(803,492),(792,515)),
 ((761,530),(777,551),(807,565)),
 ((830,575),(865,579),(873,570)),
 ((884,565),(866,551),(882,542)),
 ((896,535),(903,533),(909,533)),
 ((925,536),(923,572),(924,585)),
 ((921,611),(914,626),(933,638)),
 ((956,659),(1014,650),(1030,640)),
 ((1035,631),(1016,627),(1018,618)),
 ((1035,606),(1063,600),(1087,600)),
 ((1092,626),(1094,678),(1092,706)),
 ((1089,724),(1106,741),(1135,745)),
 ((1159,750),(1183,738),(1200,735)),
 ((1203,763),(1205,795),(1209,816)),
 ((1209,833),(1231,844),(1255,842)),
 ((1280,838),(1293,821),(1315,819)),
 ((1319,841),(1318,864),(1319,881)),
 ((1326,891),(1340,897),(1340,911)),
 ((1355,922),(1401,931),(1470,934)),
]
outline=[seam_start]
pos=np.array(seam_start,np.float32)
for a,b,c in seam:
    a,b,c=map(lambda p: np.array(p,np.float32),(a,b,c))
    for t in np.linspace(0,1,max(12,round(np.linalg.norm(c-pos)/2)))[1:]:
        outline.append(tuple((1-t)**3*pos+3*(1-t)**2*t*a+3*(1-t)*t*t*b+t**3*c))
    pos=c
poly=outline+[(W+20,-20),(-20,-20)]
mask=Image.new("L",(W*s,H*s),0)
ImageDraw.Draw(mask).polygon([(round(x*s),round(y*s)) for x,y in poly],fill=255)
front_fraction=np.asarray(mask.resize((W,H),resample=Image.Resampling.LANCZOS)).astype(np.float32)/255
# Smooth the matte from the true alpha envelope. Outside RGB is replaced by
# 4 px of clean same-fabric color plus transparent black elsewhere.
a=px[:,:,3].astype(np.float32)
labels,n=ndi.label(a>=69)
areas=np.bincount(labels.ravel())
areas[0]=0
body=labels==areas.argmax()
a2=np.where(ndi.binary_dilation(body,iterations=1),np.clip((a-43)/(248-43),0,1),0)
rect=[int(x) for x in Image.fromarray(np.rint(a2*255).astype(np.uint8)).getbbox()]
rgb=px[:,:,:3].astype(np.float32).copy()
opaque=a2>=.9
dist,idx=ndi.distance_transform_edt(~opaque, return_indices=True)
near_rgb=rgb[idx[0],idx[1]]
edge_blend=np.clip((.87-a2)/.54,0,1)
rgb=rgb*(1-edge_blend[:,:,None])+near_rgb*edge_blend[:,:,None]
rgb[dist>5]=0
front_alpha=a2*front_fraction

# Behind the curved hem, the supplied pixels are already finished. Extend
# only the cloth hidden by the front. The excess folds back under the lip.
Y,X=np.mgrid[0:H,0:W]
behind=(front_fraction<.2)&(a2>=.9)
first=np.argmax(behind,axis=0)
last=H-np.argmax(behind[::-1],axis=0)-1
good=behind.any(axis=0)&(last-first>=12)
columns=np.flatnonzero(good)
assert len(columns)>1100
upper=np.interp(np.arange(W),columns,first[good]).astype(np.float32)
low=np.interp(np.arange(W),columns,last[good]).astype(np.float32)
margin=np.clip(.09*(low-upper),3,38)
under_amount=np.maximum(0,upper[None,:]-Y)
# Keep each rear pleat in the same column while moving inward from its edge.
source_x=np.broadcast_to(np.clip(np.arange(W),columns[0],columns[-1]),(H,W)).astype(np.float32)
source_y=np.clip(upper[None,:]+margin[None,:]+np.sqrt(under_amount)*.90,
                 upper[None,:]+1,low[None,:]-3).astype(np.float32)
continuation=cv2.remap(rgb,source_x,source_y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
nearest=ndi.distance_transform_edt(~behind,return_distances=False,return_indices=True)
dst_x=np.clip(np.rint(source_x).astype(int),0,W-1)
dst_y=np.clip(np.rint(source_y).astype(int),0,H-1)
good_sample=behind[dst_y,dst_x]
continuation[~good_sample]=rgb[nearest[0,dst_y[~good_sample],dst_x[~good_sample]],
                               nearest[1,dst_y[~good_sample],dst_x[~good_sample]]]
shadow=np.clip(under_amount/295.,0,1)*.18
continuation=continuation*(1-shadow[:,:,None])+np.array([144,109,130])[None,None,:]*shadow[:,:,None]
# Seam anchor is local to the material, so moving either layer does not
# reveal the old white lip baked onto the other panel.
dist_to_behind=ndi.distance_transform_edt(~behind)
clean_near=rgb[nearest[0],nearest[1]]
harmonize=np.clip((dist_to_behind-3)/32,0,1)
continued=clean_near*(1-harmonize[:,:,None])+continuation*harmonize[:,:,None]
rear_rgb=rgb.copy()
rear_rgb[~behind]=continued[~behind]
rear_alpha=a2.copy()
# Keep the opaque material and a narrow color bleed on the unused padding.
def write(name,pixels,alpha):
    alpha=np.rint(alpha*255).astype(np.uint8)
    lab,n=ndi.label(alpha>=128)
    assert n==1,(name,n)
    dist,indices=ndi.distance_transform_edt(alpha<190,return_indices=True)
    rgba=np.zeros(px.shape,np.uint8)
    rgba[:,:,:3]=np.rint(pixels).clip(0,255).astype(np.uint8)
    fix=(alpha<13)&(dist<=4)
    rgba[fix,:3]=rgba[indices[0,fix],indices[1,fix],:3]
    rgba[(alpha==0)&(dist>4),:3]=0
    rgba[:,:,3]=alpha
    img=Image.fromarray(rgba)
    img.save(out/f"{name}.png",optimize=True)
    return img
Image.fromarray(np.dstack((np.rint(rgb).astype(np.uint8),np.rint(a2*(1-front_fraction)*255).astype(np.uint8)))).save(out/"back_observed.png",optimize=True)
front=write("front",rgb,front_alpha)
back=write("back",rear_rgb,rear_alpha)
source_copy=Image.fromarray(np.dstack((np.rint(rgb).astype(np.uint8),np.rint(a2*255).astype(np.uint8))))
source_copy.save(out/"clean_source.png",optimize=True)
preview=Image.new("RGB",(1536,1088),"#151e2d")
d=ImageDraw.Draw(preview); font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",27)
for n,(item,title) in enumerate([(source_copy,"白衬原图净边"),(front,"白衬前片 · 保留翻褶"),(back,"白衬后片 · 独立补绘内侧"),(None,"分片复合")]):
    x=18+(n%2)*765; y=16+(n//2)*536
    d.text((x+4,y),title,font=font,fill="#e1edff")
    item=Image.alpha_composite(back,front) if item is None else item
    item=item.resize((722,542),Image.Resampling.LANCZOS)
    item=item.crop((0,47,722,538))
    bg=Image.new("RGBA",(731,485),(70,81,97,255))
    bg.alpha_composite(item,(4,-2))
    preview.paste(bg.convert("RGB"),(x,y+39))
preview.save(out/"proof.png",optimize=True)
check=Image.alpha_composite(Image.new("RGBA",source.size,(62,71,89,255)),source_copy)
dr=ImageDraw.Draw(check)
dr.line(outline,fill=(0,210,140,255),width=3)
check.convert("RGB").save(out/"seam_trace.png")
(out/"report.json").write_text(json.dumps({
    "canvas":[W,H],
    "clean_source_bbox":rect,
    "front_alpha_bbox":front.getchannel("A").getbbox(),
    "rear_alpha_bbox":back.getchannel("A").getbbox(),
    "original_rgba_fully_removed_weak_specks":int(np.count_nonzero((px[:,:,3]>0)&(a2==0))),
    "front_exact_foreground_rgb_count":int(np.count_nonzero((front_alpha>.98)&(np.round(rgb).astype(np.uint8)==px[:,:,:3]).all(axis=2))),
    "rear_direct_visible_rgb_count":int(np.count_nonzero(behind&(np.round(rgb).astype(np.uint8)==px[:,:,:3]).all(axis=2))),
},ensure_ascii=False,indent=2),"utf-8")
print((out/"report.json").read_text("utf-8"))

