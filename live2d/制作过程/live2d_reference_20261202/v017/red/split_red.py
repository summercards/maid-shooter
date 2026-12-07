from pathlib import Path
import sys,json
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
from PIL import Image,ImageDraw,ImageFont
import cv2

src,dest=Path(sys.argv[1]),Path(sys.argv[2])
orig=np.array(Image.open(src).convert("RGBA"))
h,w=orig.shape[:2]
a0=orig[:,:,3]
yy,xx=np.mgrid[:h,:w]
tags,n=ndi.label(a0>=138)
counts=np.bincount(tags.reshape(-1))
counts[0]=0
shape=tags==np.argmax(counts)
shape=ndi.binary_closing(shape,iterations=2)
shape=ndi.binary_fill_holes(shape)
shape=ndi.binary_opening(shape,iterations=2)
safe_dt=ndi.distance_transform_edt(shape)
signed=safe_dt-ndi.distance_transform_edt(~shape)
outer=np.clip((ndi.gaussian_filter(signed,sigma=.82)-.38)*.71+.5,0,1).astype(np.float32)
# Near edge of the burgundy outer panel, including each rolled-under lip.
stops=np.float32([
    (-30,524),(65,523),(99,531),(125,547),(151,564),(166,578),(171,586),
    (182,572),(199,538),(216,501),(230,466),(236,453),(253,456),(278,463),
    (295,460),(308,450),(322,435),(344,409),(367,382),(389,357),(412,334),
    (437,337),(458,350),(478,373),(491,391),(483,403),(464,406),(445,406),
    (447,417),(464,438),(487,457),(515,473),(541,487),(566,493),(582,491),
    (589,484),(602,461),(619,440),(634,427),(653,436),(666,452),(688,473),
    (710,487),(724,488),(741,468),(754,447),(773,420),(796,431),(819,450),
    (835,469),(844,483),(842,492),(831,499),(817,504),(808,511),(810,522),
    (826,534),(852,545),(876,553),(894,554),(908,549),(915,533),(924,510),
    (947,512),(978,532),(1002,555),(1015,576),(1014,586),(1004,594),(982,604),
    (962,614),(957,623),(968,636),(992,650),(1019,661),(1046,668),(1068,667),
    (1079,662),(1080,653),(1065,640),(1055,625),(1068,617),(1089,619),
    (1116,629),(1145,646),(1166,666),(1171,675),(1163,684),(1151,692),
    (1148,698),(1162,704),(1182,707),(1208,718),(1230,729),(1243,740),
    (1246,751),(1236,767),(1216,782),(1195,792),(1177,803),(1169,813),
    (1174,822),(1194,825),(1224,821),(1260,818),(1292,819),(1320,826),
    (1344,840),(1343,853),(1327,868),(1302,881),(1287,890),(1280,897),
    (1282,912),(1304,936),(1324,950),(1334,960),(1370,968),(1490,976),
])
t=np.r_[0.,np.cumsum(np.linalg.norm(np.diff(stops,axis=0),axis=1))]
lines=np.column_stack([PchipInterpolator(t,stops[:,axis])(np.linspace(0,t[-1],2500)) for axis in (0,1)])
mult=3
p=Image.new('L',(w*mult,h*mult),0)
d=ImageDraw.Draw(p)
poly=np.vstack(((-50,-20),(w+60,-20),lines[::-1]))
d.polygon([tuple(v) for v in np.rint(poly*mult)],fill=255)
front_split=np.asarray(p.resize((w,h),Image.Resampling.LANCZOS),np.float32)/255.
front_split[front_split<.012]=0.
front_split[front_split>.988]=1.
front_a=front_split*outer
# Keep pure source colors inward of the original fringe. The translucent
# antialias uses opaque material color, never RGB from a transparent matte.
safe=(safe_dt>=2.5)&(a0>=225)
_,idxy=ndi.distance_transform_edt(~safe,return_indices=True)
raw=orig[:,:,:3]
stable=raw.copy()
ed=(outer>0)&~safe
stable[ed]=raw[idxy[0,ed],idxy[1,ed]]
front=np.dstack((stable,np.rint(front_a*255).astype(np.uint8)))

# Preserve lower rear-facing folds from the source. Sample only the real dark
# rear cloth for the area hidden by the front panel, with a radial fold fan
# aimed at the same waistband. Blend the short seam overlap under the lip.
rear_visible=(front_split<.012)&shape
def bounds_per_row(mask):
    a=np.where(mask,xx,w).min(axis=1).astype(np.float32)
    b=np.where(mask,xx,-1).max(axis=1).astype(np.float32)
    valid=np.flatnonzero(b>=a)
    return np.interp(np.arange(h),valid,a[valid]).astype(np.float32),np.interp(np.arange(h),valid,b[valid]).astype(np.float32)
left,right=bounds_per_row(shape)
u=np.clip((xx-left[:,None])/np.maximum(1,right-left)[:,None],0,1).astype(np.float32)
# A narrow band of actual far-side folds near the high hems carries pigment
# up to the waistband, while avoiding stitching and brighter near material.
# Pull the hidden fan from a deep, continuous lower strip. A soft blend is
# made on the already-visible side so the foreground seam never reappears
# painted inside the reconstructed far-side panel.
far_y=(780+100*np.clip((yy-120)/900,0,1)+36*(u-.5)**2).astype(np.float32)
far_iy=np.clip(np.rint(far_y).astype(np.int32),0,h-1)
far_x=(left[far_iy] + (right[far_iy]-left[far_iy])*(.14+.69*u)).astype(np.float32)
shadow_source=rear_visible&(safe_dt>=8)&(yy>=680)&(yy<=980)
nearest=ndi.distance_transform_edt(~shadow_source,return_distances=False,return_indices=True)
safe_raw=stable[nearest[0],nearest[1]]
mapped=cv2.remap(safe_raw,far_x,far_y,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
edge_dist=(ndi.distance_transform_edt(~(shape&(front_split>=.012)))*rear_visible).astype(np.float32)
blend=np.clip((edge_dist-5)/64.,0,1)[:,:,None]
blend=blend*blend*(3-2*blend)
graded=np.clip((530-yy)/550.,0,1)[:,:,None]
mapped*=1.-.17*graded
hidden=stable.astype(np.float32)*blend+mapped*(1.-blend)
replace=(shape & (edge_dist<69.)) | (outer>0)&(front_split>=.2)
back_rgb=stable.copy()
back_rgb[replace]=np.rint(np.clip(hidden[replace],0,255)).astype(np.uint8)
# Dilate RGB behind straight alpha for correct sampling at smaller atlas sizes.
def write(data,name):
    rgba=data.copy()
    mask=rgba[:,:,3]>=123
    d,idx=ndi.distance_transform_edt(~mask,return_indices=True)
    edge=(rgba[:,:,3]==0)&(d<5.1)
    rgba[edge,:3]=rgba[idx[0,edge],idx[1,edge],:3]
    rgba[(rgba[:,:,3]==0)&~edge,:3]=0
    Image.fromarray(rgba).save(dest/name,optimize=True)
back=np.dstack((back_rgb,np.rint(outer*255).astype(np.uint8)))
write(front,"front.png")
write(back,"back.png")

# Compare the plate split over a checkerboard. The visible combination is tested
# against the reference without desaturating either fabric side.
def fit(im,panel):
    rgb=Image.new('RGB',panel,'#3a4350')
    dd=ImageDraw.Draw(rgb)
    for b in range(0,panel[1],18):
        for a in range(0,panel[0],18):
            if (a//18 + b//18)%2: dd.rectangle((a,b,a+17,b+17),fill='#46515e')
    art=Image.fromarray(im)
    art.thumbnail((panel[0]-16,panel[1]-12),Image.Resampling.LANCZOS)
    rgb.paste(art,((panel[0]-art.width)//2,(panel[1]-art.height)//2),art)
    return rgb
z=Image.new("RGB",(1242,360),'#141c27')
d=ImageDraw.Draw(z)
f=ImageFont.truetype(r'C:/Windows/Fonts/msyh.ttc',21)
for i,(title,a) in enumerate([("附件原图",orig),("直接拆分：外裙前片",front),("后片：补到腰顶",back)]):
    x=16+i*409
    d.text((x,15),title,font=f,fill='white')
    z.paste(fit(a,(392,298)),(x,49))
z.save(dest/"split_review.png",optimize=True)
report={}
for data,part in [(front,"front"),(back,"back")]:
    alpha=data[:,:,3]
    nums=np.array(np.nonzero(alpha>=128))
    report[part]={"opaque_components":int(ndi.label(alpha>=128)[1]),
                  "alpha_bbox":tuple(map(int,[nums[1].min(),nums[0].min(),nums[1].max()+1,nums[0].max()+1])),
                  "opaque_px":int((alpha>=128).sum())}
report["back"]["source_visible_px"]=int(rear_visible.sum())
report["back"]["hidden_fill_px"]=int(replace.sum())
(dest/"red_metadata.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf8")
print(json.dumps(report,ensure_ascii=False))



