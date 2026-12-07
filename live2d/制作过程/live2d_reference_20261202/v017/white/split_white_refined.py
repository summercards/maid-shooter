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

# Preserve the visible rear cloth. Solve hidden material from interior
# donor colors and the original upper diagonal pleats, avoiding the light
# turned hem pixels on both sides of the separating contour.
Y,X=np.mgrid[0:H,0:W]
behind=(front_fraction<.2)&(a2>=.9)
seen_dist=ndi.distance_transform_edt(behind)
core=behind&(seen_dist>15)
lookup=ndi.distance_transform_edt(~core,return_distances=False,return_indices=True)
donor=rgb[lookup[0],lookup[1]]
dist=ndi.distance_transform_edt(~behind)
near_dist=ndi.distance_transform_edt(~core)
radial_bottom_tint=np.array([59,40,53],dtype=np.float32)[None,None,:]
hidden_upper=cv2.GaussianBlur(rgb,(0,0),2.0)*.60+radial_bottom_tint
# Steer matching cloth rather than copying bent lip features into the
# deep rear. An 8 px blur acts only on the hidden nearest-sample field.
donor_soft=cv2.GaussianBlur(donor.astype(np.float32),(0,0),8.5)
transition=np.clip((dist-10.)/125.,0,1)
transition=transition*transition*(3.-2.*transition)
hidden=(1-transition[:,:,None])*donor_soft+transition[:,:,None]*hidden_upper
# Smooth an RGB grade over the invisible top with no alpha/shape change.
high_shadow=np.clip((580-Y)/440,0,1)[:,:,None]
hidden=hidden*(1-.055*high_shadow)+np.array([117,81,103])[None,None,:]*.055*high_shadow
exact=np.clip((seen_dist-1)/16,0,1)
exact=exact*exact*(3-2*exact)
rear_rgb=rgb*exact[:,:,None]+hidden*(1-exact[:,:,None])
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
    "rear_direct_visible_rgb_count":int(np.count_nonzero((exact==1)&(np.round(rgb).astype(np.uint8)==px[:,:,:3]).all(axis=2))),
},ensure_ascii=False,indent=2),"utf-8")
print((out/"report.json").read_text("utf-8"))

