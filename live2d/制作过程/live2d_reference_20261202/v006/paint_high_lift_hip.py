"""Hand-authored rear-view ivory undergarment and seamless thigh roots."""
from pathlib import Path
import sys
root=Path(__file__).parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
from scipy import ndimage as ndi
import hashlib
import json
import numpy as np
import shutil

source=root/"layers"
target=root/"high_lift_source"
out=target/"layers"
out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((source/"layers.json").read_text(encoding="utf-8"))
W,H=manifest["canvas"]
Y,X=np.ogrid[:H,:W]
m={row["id"]:row for row in manifest["layers"]}
transparent=np.zeros((H,W,4),np.uint8)
base={}
for part,row in m.items():
    l,t,r,b=row["bbox"]
    im=transparent.copy()
    im[t:b,l:r]=np.array(Image.open(source/row["file"]).convert("RGBA"))
    base[part]=im

# Curved sewing pattern drawn directly in original still coordinates. The
# outline and each fabric seam are constructed, not sampled from the texture
# that previously joined the thighs.
waist=[(665,255),(673,230),(689,215),(711,204),(737,196),(763,192),
       (788,191),(814,193),(842,199),(867,204),(891,213),(906,224),
       (920,239),(930,257)]
leg_r=[(930,257),(933,272),(930,285),(924,298),(913,300),(899,297),
       (883,296),(869,299),(854,304),(840,312),(825,322),(813,331),
       (802,340),(792,346)]
leg_l=[(792,346),(783,343),(771,332),(758,319),(744,308),(730,299),
       (716,293),(700,290),(686,291),(674,296),(664,302),(661,288),(661,273),(665,255)]
center=[(788,191),(786,208),(780,227),(776,250),(777,272),(781,296),
        (788,323),(792,346)]
waist_low=[(663,266),(675,246),(693,230),(714,219),(740,211),(766,207),
           (788,206),(812,208),(836,214),(861,218),(883,227),(902,241),
           (916,256),(930,273)]

class Art:
    def __init__(self, box, supersample=3):
        self.l,self.t,self.r,self.b=box
        self.w,self.h=self.r-self.l,self.b-self.t
        self.z=supersample
        yy,xx=np.mgrid[self.t:self.b,self.l:self.r]
        self.x,self.y=xx.astype(float),yy.astype(float)
    def coords(self,points):
        return [((x-self.l+.5)*self.z,(y-self.t+.5)*self.z) for x,y in points]
    @staticmethod
    def spline(nodes,closed=False):
        points=np.array(nodes,float)
        last=len(points)
        out=[]
        limit=last if closed else last-1
        def get(i):
            return points[i%last] if closed else points[min(max(0,i),last-1)]
        for i in range(limit):
            p0,p1,p2,p3=(get(i+j) for j in (-1,0,1,2))
            for t in np.arange(12)/12:
                q=.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
                out.append(tuple(q))
        if not closed:
            out.append(tuple(points[-1]))
        return out
    def supersampled(self,points,width=None):
        im=Image.new("L",(self.w*self.z,self.h*self.z),0)
        d=ImageDraw.Draw(im)
        samples=self.coords(self.spline(points,closed=(width is None)))
        if width is None:
            d.polygon(samples,fill=255)
        else:
            d.line(samples,fill=255,width=max(1,round(width*self.z)),joint="curve")
        return np.asarray(im.resize((self.w,self.h),Image.Resampling.LANCZOS),np.float32)/255.
    def distance(self,points):
        return ndi.distance_transform_edt(~(self.supersampled(points,1)>0.18))

def lerp(a,b,t):
    return np.asarray(a)*(1-t[...,None])+np.asarray(b)*t[...,None]

def smooth(v,a=0.,b=1.):
    q=np.clip((v-a)/(b-a),0,1)
    return q*q*(3-2*q)

def pigments(img):
    return img[...,:3].astype(np.float32).transpose(2,0,1)

def draw_pants():
    art=Art((646,180,947,359))
    x,y=art.x,art.y
    rim=waist+leg_r[1:]+leg_l[1:-1]
    alpha=art.supersampled(rim)
    alpha[alpha<.013]=0
    main=alpha>.25
    inward=ndi.distance_transform_edt(main)
    shape_center=np.interp(np.arange(art.t,art.b),[p[1] for p in center],[p[0] for p in center])[:,None]
    left=smooth(shape_center-x,-6,14)
    right=1-left
    # Two differing fabric panels fitted to the contour of the rear figure.
    # The diffuse light, waist crease and stitch edges are painted in shape space.
    left_glow=np.exp(-((x-734)/65)**2-((y-249)/67)**2)
    right_glow=np.exp(-((x-859)/66)**2-((y-259)/67)**2)
    side_fall=smooth(np.maximum(679-x,x-909),0,37)
    y_edge=smooth(y,285,353)
    bottom_crease=np.exp(-((x-790)/15)**2-((y-331)/25)**2)
    left_dark=np.asarray((126,99,122),float)
    left_light=np.asarray((224,200,209),float)
    right_dark=np.asarray((128,104,128),float)
    right_light=np.asarray((235,214,224),float)
    a=(.25+.67*left_glow)*(1-.23*y_edge)*(1-.22*side_fall)
    b=(.30+.65*right_glow)*(1-.20*y_edge)*(1-.24*side_fall)
    rgb=lerp(right_dark,right_light,b)*right[...,None]+lerp(left_dark,left_light,a)*left[...,None]
    rgb-=bottom_crease[...,None]*np.array([14.,14.,15.])
    # Distances to hand-placed fold centerlines produce coherent folds
    # running from the upper anchor to the leg bindings.
    dents=[
        ([(691,229),(703,248),(715,266),(722,285)],7.2,13.0),
        ([(716,215),(730,230),(745,255),(753,278),(757,296)],8.1,16.0),
        ([(760,209),(761,234),(772,263),(779,289),(783,317)],6.0,16.0),
        ([(813,211),(811,228),(809,255),(809,286),(805,311)],6.1,12.5),
        ([(858,219),(847,240),(839,263),(834,287)],9.0,10.2),
        ([(904,237),(890,249),(877,268),(867,286)],8.5,11.4),
        ([(771,317),(785,328),(791,345)],4.0,14.4),
        ([(823,316),(809,330),(795,343)],3.4,12.5),
    ]
    for pl,width,depth in dents:
        distance=art.distance(pl)
        ends=np.minimum(((x-pl[0][0])**2+(y-pl[0][1])**2)**.5,
                        ((x-pl[-1][0])**2+(y-pl[-1][1])**2)**.5)
        sh=np.exp(-(distance/width)**2)*smooth(ends,1,18)
        rgb-=sh[...,None]*np.array([depth,depth*.86,depth*.83])
        zipline=[(a+width*.68,b-1.4) for a,b in pl]
        cream=np.exp(-(art.distance(zipline)/(width*.63))**2)*smooth(ends,3,15)
        rgb+=cream[...,None]*np.array([depth*.52,depth*.47,depth*.56])
    # Sewn waistband, fabric bindings and the sewn central connecting line.
    band=art.supersampled(waist+waist_low[::-1])
    band_trim=np.exp(-(art.distance(waist_low)/2.7)**2)*band
    upper_fade=np.exp(-(art.distance(waist)/4.2)**2)*band
    band_base=rgb*(.90)+np.array([18.,13.,17.])
    band_base+=upper_fade[...,None]*np.array([9.,8.,11.])
    band_base-=band_trim[...,None]*np.array([21.,19.,17.])
    rgb=lerp(rgb,band_base,band)
    bottom_path=leg_r+leg_l[1:-1]
    bottom_bind=art.distance(bottom_path)
    binding=np.exp(-((bottom_bind-3.4)/2.1)**2)*(bottom_bind<8.0)
    rgb=lerp(rgb,rgb*.83+np.array([28.,23.,32.]),binding*.92)
    cast=np.exp(-(bottom_bind/1.45)**2)
    rgb-=cast[...,None]*np.array([44.,37.,40.])
    mid=art.distance(center)
    seam_dim=np.exp(-((mid-.05)/1.3)**2)
    seam_glow=np.exp(-(art.distance([(x+2.05,y) for x,y in center])/1.08)**2)
    rgb-=seam_dim[...,None]*np.array([30.,27.,29.])
    rgb+=seam_glow[...,None]*np.array([12.,11.,15.])
    # Tiny thread changes preserve the textile reading at 1:1.
    woven=.92*np.cos((x+y)*1.47)+.52*np.sin(x*.77-y*.64)
    rgb+=woven[...,None]*np.array([1.,.88,.84])
    stitch=(((x+1.55*y)%5.2)<2.4)&(bottom_bind>4.2)&(bottom_bind<5.25)&main
    rgb[stitch]+=np.array([10.,9.,11.])
    rgb*=1-.17*np.exp(-(inward/1.66)**2)[...,None]
    result=np.dstack((np.rint(rgb.clip(0,255)).astype(np.uint8),np.rint(alpha*255).astype(np.uint8)))
    full=transparent.copy()
    full[art.t:art.b,art.l:art.r]=result
    return full,{"painted_pixels":int((alpha>.5).sum()),
                "rendered_waist_panel_width":art.w,"analytic_seams":11}

pants,paint_stats=draw_pants()
old_rest=np.array(Image.open(root/"layers_composite.png").convert("RGBA"))
# Preserve the contour of the visible still. The only new cloth outside the
# preexisting body pixels would be a corner hidden by the skirt front.
j=pants[...,3]>0
safe=(old_rest[...,3]>24)
safe|=ndi.binary_dilation(old_rest[...,3]>195,iterations=1)
pants[j&~safe,3]=0

def line_distance(points):
    im=Image.new("L",(W,H),0)
    ImageDraw.Draw(im).line(Art.spline(points),fill=255,width=2)
    return ndi.distance_transform_edt(~(np.asarray(im)>12))

def world_shape(points):
    im=Image.new("L",(W,H),0)
    ImageDraw.Draw(im).polygon(Art.spline(points,closed=True),fill=255)
    return np.asarray(im)>120

def chair_leg(part):
    art=base[part].copy()
    r,g,b=pigments(art)
    shape=art[...,3]>=128
    clipped=art[...,3]>0
    if part=="leg_left":
        seam=[(663,346),(671,315),(681,288),(692,273),(703,253),(722,255),(740,262),
              (756,272),(771,278),(780,291)]
        body=[(660,360),(667,328),(676,291),(683,261),(699,238),(716,224),
              (738,219),(759,228),(771,247),(781,272),(780,302),(774,328),(764,350),
              (722,375),(680,373)]
        center=np.interp(np.arange(H),[212,253,309,365,411],[724,725,717,712,696])[:,None]
        width=np.interp(np.arange(H),[212,270,340,411],[45,57,56,49])[:,None]
        highlight=np.exp(-((X-center+12)/(width*.59))**2-((Y-318)/83)**2)
        blush=np.exp(-((X-728)/82)**2-((Y-291)/67)**2)
    else:
        seam=[(784,325),(793,299),(805,278),(818,270),(832,284),(846,281),(859,296),
              (872,307),(885,304),(897,315),(910,330),(922,337),(936,356),(945,375)]
        body=[(778,325),(783,300),(796,273),(819,251),(846,251),(872,265),
              (901,290),(925,320),(944,355),(952,379),(938,393),(902,386),
              (864,370),(829,355),(803,342)]
        center=np.interp(np.arange(H),[241,284,323,367,409],[835,851,870,886,909])[:,None]
        width=np.interp(np.arange(H),[241,273,330,410],[45,64,64,58])[:,None]
        highlight=np.exp(-((X-center+7)/(width*.73))**2-((Y-345)/89)**2)
        blush=np.exp(-((X-864)/88)**2-((Y-315)/75)**2)
    rad=(X-center)/np.maximum(width,1)
    fall=np.clip((abs(rad)-.32)*.76,0,.49)
    new_rgb=np.dstack((238+14*highlight-21*fall+3*blush,
                     177+30*highlight-47*fall-4*blush,
                     164+34*highlight-42*fall+5*blush))
    # Keep each true outer skin rim and the formed thighs beyond the new
    # attachment. One synthetic shading field fills the old duplicated hem.
    distance=line_distance(seam)
    blend=1-smooth(distance,7,20)
    y_min=240 if part=="leg_left" else 251
    y_max=365 if part=="leg_left" else 390
    footprint=world_shape(body)
    touched=footprint&(Y>y_min)&(Y<y_max)
    foreign=(r-g<34)|(r-b<29)|(r<197)|((r-g>59)&(g<167))
    shape_margin=ndi.distance_transform_edt(shape)<2.3
    cap_hides=(pants[...,3]>=228)
    underlap=footprint&cap_hides
    filled=(underlap & (art[...,3]<220) &
            ((ndi.distance_transform_edt(~shape)<6.0)|(Y>245)))
    target=clipped&touched
    amount=np.maximum(blend*(.86+.13*foreign),underlap*.84)*target
    amount=np.minimum(amount,np.where(shape_margin&~underlap,.29,1.))
    amount=np.maximum(amount,filled*.94)
    if part=="leg_right":
        # The old petticoat's baked coral/white scallops followed this much
        # wider trace than the original opacity mask. Draw the whole ribbon
        # as clean skin and taper into the intact leg shading below it.
        sunk=np.interp(np.arange(W),[788,810,829,846,866,882,900,918,934,950],
                        [318,289,295,296,312,318,332,345,366,387])[None,:]
        band=(X>=803)&(X<952)&(Y>273)&(Y<397)&(abs(Y-sunk)<31)
        fade=(1-smooth(abs(Y-sunk),15,31))*(1-smooth(X,947,952))
        local=(r-g>52)|(r-g<37)|(r-b<45)|(r<216)|(g-b>25)
        guide=band*clipped*fade*(.67+.33*local)
        # Preserve only the real outside highlight late in the silhouette,
        # not the detached, curved predecessor highlight inside the mesh.
        guide*=np.where((X>=947)&(Y>373)&shape_margin,.34,1.0)
        amount=np.maximum(amount,guide)
    else:
        strip=(X>=659)&(X<778)&(Y>=276)&(Y<330)&(distance<16)
        guide=(1-smooth(distance,5,16))*.93*strip*clipped
        amount=np.maximum(amount,guide)

    new=lerp(art[...,:3].astype(float),new_rgb,amount)
    art[amount>0,:3]=np.rint(new[amount>0]).clip(0,255).astype(np.uint8)
    art[filled,3]=255
    # Remove the buried predecessor mask sprouts which can project around
    # the new fitted pants at large rotation.
    off=clipped&cap_hides&~footprint&(Y<304)&(X>646)&(X<945)

    if part=="leg_left":
        # Retire the left cap which previously showed above the new waistband.
        upper=(Y<258)&(X<685)&(X>638)&~cap_hides
        tip=(Y<237)&(X<724)&(X>644)&~cap_hides
    else:
        # The bright pink wing at the wearer-right waist was former lace
        # artwork on the thigh. The bodice is independent above the join.
        limit=np.interp(np.arange(H),[222,238,252,267,280,297,313,331,350,372,392,408],
                        [884,901,912,920,926,930,933,936,941,946,952,959])[:,None]
        upper=(Y<409)&(Y>219)&(X>limit+.65)&(X<975)&~cap_hides
        tip=(Y<259)&(X>789)&(X<930)&~cap_hides
        rim=(Y>255)&(Y<405)&(X>=limit-1.0)&(X<=limit+.65)&~cap_hides
        coverage=np.clip((limit+.65-X)/1.65,0,1)
        art[rim,3]=np.rint(art[rim,3]*coverage[rim]).astype(np.uint8)
    off|=(upper|tip)&clipped
    art[off]=0
    return art,{"repainted_pixels":int((amount>0).sum()),
                "covered_join_alpha_filled_px":int(filled.sum()),
                "retired_old_hidden_spur_px":int(off.sum())}

left,left_stats=chair_leg("leg_left")
right,right_stats=chair_leg("leg_right")
replace={"pelvis":pants,"leg_left":left,"leg_right":right}

# Same 26 IDs. New underwear now sits over skin rather than behind it.
order=list(m)
order.remove("pelvis")
order.insert(order.index("leg_right")+1,"pelvis")
long=Image.new("RGBA",(W,H))
newrows=[]
for idx,part in enumerate(order):
    row=m[part]
    row["order"]=idx
    if part=="pelvis":
        row["name"]="臀部｜完整绘制内搭短裤"
        row["material_role"]="Opaque hand-painted cloth, above both thigh ArtMeshes and below the skirts"
    if part not in replace:
        shutil.copy2(source/row["file"],out/row["file"])
        long.alpha_composite(Image.fromarray(base[part]))
        newrows.append(row)
        continue
    im=replace[part]
    yy,xx=np.nonzero(im[...,3]>0)
    l,t,r,b=max(int(xx.min())-4,0),max(int(yy.min())-4,0),min(int(xx.max())+5,W),min(int(yy.max())+5,H)
    crop=im[t:b,l:r].copy()
    active=crop[...,3]>0
    coords=ndi.distance_transform_edt(~active,return_distances=False,return_indices=True)
    off=(~active)&(ndi.distance_transform_edt(~active)<3.4)
    crop[off,:3]=crop[coords[0][off],coords[1][off],:3]
    Image.fromarray(crop).save(out/row["file"])
    long.alpha_composite(Image.fromarray(im))
    row["bbox"]=[l,t,r,b]
    row["visible_px"]=int((im[...,3]>=128).sum())
    row["hidden_fill_px"]=int(((im[...,3]>=128)&(base["skirt_lace"][...,3]>=128)).sum())
    if part=="pelvis":
        row["guide_hidden_px"]=0
        row["patch_px"]=paint_stats["painted_pixels"]
    newrows.append(row)
manifest["layers"]=newrows
manifest["texture_treatment"]="V006 high-lift independent stitched undergarment over fresh hip-to-thigh supports"
(out/"layers.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding="utf-8")
long.save(target/"layers_composite.png")
shutil.copy2(root/"reference_chroma_key.png",target/"reference_chroma_key.png")

# Proof shows resting fit, garment fully isolated, and the actual skin layer
# relationship under an intentionally removed outer front/white underdress.
proof=Image.new("RGBA",(1324,288),(40,50,63,255))
box=(635,185,949,367)
font=ImageFont.truetype("C:/Windows/Fonts/consola.ttf",15)
draw=ImageDraw.Draw(proof)
no_skirt=Image.new("RGBA",(W,H))
for part in order:
    if part not in {"skirt_back","leg_left","leg_right","pelvis","sock_left","sock_right","shoe_left","shoe_right"}:
        continue
    no_skirt.alpha_composite(Image.fromarray(replace.get(part,base[part])))
options=[(Image.fromarray(old_rest),"Previous V6 rest"),(long,"New rest fit"),
         (no_skirt,"Exposed cloth & leg joins"),(Image.fromarray(pants),"New cloth isolated")]
for i,(picture,name) in enumerate(options):
    x=12+i*329
    q=picture.crop(box)
    proof.alpha_composite(q,(x,48))
    draw.text((x,21),name,fill="white",font=font)
proof.save(target/"new_hip_layer_proof.png")

pixels=np.asarray(long)
start=old_rest[...,3]>=128
end=pixels[...,3]>=128
checks={"mode":"V006 high lift","source":"rear shot visible garment design at 0–1.67s and the original still",
       "garment":"New opaque waist belt, two panels, center fitting seam and curved leg bindings",
       "layers":len(newrows),"old_hip_texels_reused":0,"hip":paint_stats,
       "upper_legs":{"left":left_stats,"right":right_stats},
       "rest_silhouette_iou":float((start&end).sum()/(start|end).sum()),
       "rest_changed_px":int(np.any(pixels!=old_rest,axis=2).sum()),
       "manifest_sha256":hashlib.sha256((out/"layers.json").read_bytes()).hexdigest(),
       "pelvis_above_legs":m["pelvis"]["order"]>max(m["leg_left"]["order"],m["leg_right"]["order"])}
(target/"raster_check.json").write_text(json.dumps(checks,indent=2,ensure_ascii=False),encoding="utf-8")
print(json.dumps(checks,indent=2,ensure_ascii=False))

