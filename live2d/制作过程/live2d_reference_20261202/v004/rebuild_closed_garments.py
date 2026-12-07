"""Closed, fabric-only opacity plates for the rear-view animation."""
from pathlib import Path
import sys
root = Path(__file__).parent
project = root.parent
sys.path.insert(0,str(project/"_pydeps"))
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator
import hashlib
import json
import numpy as np
import shutil

prev=project/"v003"
srcdir=prev/"layers"
outdir=root/"layers"
outdir.mkdir(parents=True,exist_ok=True)
manifest=json.loads((srcdir/"layers.json").read_text(encoding="utf-8"))
W,H=manifest["canvas"]
Y,X=np.ogrid[:H,:W]
names=("skirt_back","skirt_lace","skirt_front","skirt_edge")
rows={q["id"]:q for q in manifest["layers"]}
struct=np.ones((3,3),bool)
old={}
for row in manifest["layers"]:
    left,top,right,bottom=row["bbox"]
    image=np.zeros((H,W,4),np.uint8)
    image[top:bottom,left:right]=np.asarray(Image.open(srcdir/row["file"]).convert("RGBA"))
    old[row["id"]]=image
base_image=np.asarray(Image.open(prev/"layers_composite.png").convert("RGBA"))
fg=base_image[...,:3].astype(np.float32)
alpha=base_image[...,3]
frontmost=np.full((H,W),-1,np.int16)
for row in manifest["layers"]:
    frontmost[old[row["id"]][...,3]>=128]=row["order"]
G=np.asarray(Image.open(project/"image26"/"garment_parts.png").convert("RGB"),np.float32)
topy=np.interp(np.arange(W),[622,644,650,674,690,719,738,759,783,807,832,855,876,892,909,930,953,970],
               [319,273,243,220,210,197,190,184,183,187,192,194,201,212,230,263,326,387])[None,:]
rightx=np.interp(np.arange(H),[186,203,223,244,268,292,324,346,370,387,402,421,431],
                [873,897,909,919,932,942,950,955,964,971,973,963,958])[:,None]

def circle(r):
    yy,xx=np.ogrid[-r:r+1,-r:r+1]
    return xx*xx+yy*yy<=r*r

def keep_one(mask):
    ids,_=ndi.label(mask,structure=struct)
    pops=np.bincount(ids.ravel())
    pops[0]=0
    return ids==pops.argmax() if pops.max()>0 else mask

def signed_feather(binary):
    dr=ndi.distance_transform_edt(binary)-ndi.distance_transform_edt(~binary)
    dr=ndi.gaussian_filter(dr,.75)
    return np.float32(np.clip((dr+1.05)/2.10,0,1))

def shape(points):
    im=Image.new("1",(W,H))
    draw=ImageDraw.Draw(im)
    pp=np.array(points,float)
    curve=[]
    for i,p1 in enumerate(pp):
        p0,p2,p3=(pp[(i+j)%len(pp)] for j in (-1,1,2))
        for t in np.linspace(0.,1.,8,endpoint=False):
            r=.5*(2*p1+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
            curve.append(tuple(np.round(r).astype(int)))
    draw.polygon(curve,fill=1)
    return np.asarray(im,dtype=bool)

# Broad support remains concealed by the dark outer body at the reference
# pose. It should become cream fabric as the upper edge lifts by 18-22 px.
support=shape([(646,321),(647,281),(666,249),(694,219),(723,200),(753,190),
    (789,187),(825,188),(861,196),(892,215),(916,245),(939,282),(951,330),
    (954,363),(946,381),(928,379),(912,369),(889,351),(861,332),(835,311),
    (808,297),(782,286),(755,274),(725,263),(696,276),(678,302),(666,338)])
front_round=(Y>=topy-2)&(X<=rightx)&(X>=619)&(Y<=423)
front_shape=old["skirt_front"][...,3]>=128
front_shape &= front_round
front_shape=keep_one(front_shape)
front_shape=ndi.binary_closing(front_shape,circle(4))
front_shape=ndi.binary_fill_holes(front_shape)
front_shape=ndi.binary_opening(front_shape,circle(1))
front_shape=keep_one(front_shape)
rear_shape=keep_one(old["skirt_back"][...,3]>=128)
rear_shape=ndi.binary_fill_holes(ndi.binary_closing(rear_shape,circle(4)))
rear_shape=ndi.binary_opening(rear_shape,circle(1))
later_front=front_shape|(old["skirt_edge"][...,3]>190)|(old["skirt_bow"][...,3]>190)
old_lace=keep_one(old["skirt_lace"][...,3]>=128)
lace_spread=ndi.distance_transform_edt(~old_lace)<=23
# Underpaint from folded cream fabric in the reference direction, without
# expanding the opaque exterior into the original green-screen silhouette.
lace_shape=(old_lace| (support&lace_spread&later_front&(alpha>=244)))
lace_shape=ndi.binary_fill_holes(ndi.binary_closing(lace_shape,circle(4)))
lace_shape=keep_one(ndi.binary_opening(lace_shape,circle(1)))
# Reconstruct the full turn over the last scallops. The old seam ended in
# thin zigzags inside a thick strip, which looked like torn cloth in motion.
heeled_lace=shape([(845,252),(857,241),(886,239),(911,254),(932,281),(949,322),
    (953,350),(950,368),(947,382),(942,377),(939,366),(938,359),(931,350),
    (923,343),(917,334),(908,329),(902,331),(897,325),(895,313),(889,307),
    (881,306),(875,311),(866,308),(856,302),(852,292),(847,288)])
section=(X>=852)&(Y>=283)
lace_shape=(lace_shape&~section) | (lace_shape&section&heeled_lace) | (
    heeled_lace&section&(alpha>194)&(ndi.distance_transform_edt(~lace_shape)<9.7))
lace_shape=keep_one(ndi.binary_fill_holes(ndi.binary_closing(lace_shape,circle(3))))

edge_shape=keep_one(old["skirt_edge"][...,3]>=128)
edge_shape&=(Y<382)&(Y>=197)
edge_shape=keep_one(ndi.binary_fill_holes(ndi.binary_closing(edge_shape,circle(3))))
edge_shape=ndi.binary_opening(edge_shape,circle(1))
# A full dark backing behind the trim makes an exposed edge a smooth physical
# seam. The extra panel covers the original boot side but stays below cream.
roll_backing=shape([(873,201),(885,207),(901,223),(917,246),(930,270),(941,298),
    (950,324),(959,351),(969,381),(970,395),(965,406),(957,395),(949,379),
    (940,350),(932,328),(922,305),(909,279),(898,252),(882,227),(871,213)])
backing=roll_backing & (alpha>243) & ((old["skirt_edge"][...,3]>100)|(old["skirt_front"][...,3]>180))
front_shape=keep_one(ndi.binary_fill_holes(ndi.binary_closing(front_shape|backing,circle(3))))
shapes={"skirt_front":front_shape,"skirt_back":rear_shape,"skirt_lace":lace_shape,"skirt_edge":edge_shape}

def nearest(mask):
    return ndi.distance_transform_edt(~mask,return_distances=False,return_indices=True)

def donors(part,box):
    x0,y0,x1,y1=box
    yy,xx=np.mgrid[y0:y1,x0:x1]
    coords=np.column_stack((xx.ravel(),yy.ravel()))
    mappings={
        "skirt_front":(
            [(627,294),(646,257),(680,222),(735,190),(783,184),(830,198),(878,208),
             (910,251),(932,313),(948,361),(962,413),(807,252),(765,251),(714,236)],
            [(35,283),(63,210),(118,146),(237,76),(332,55),(457,69),(552,112),
             (633,183),(690,267),(720,331),(744,433),(402,207),(304,203),(213,180)]),
        "skirt_lace":(
            [(649,326),(664,279),(695,245),(726,226),(761,241),(792,248),(820,251),
             (848,262),(880,289),(910,317),(932,350),(946,376),(798,217),(854,229)],
            [(812,378),(819,300),(878,235),(933,193),(999,212),(1065,228),(1123,245),
             (1188,256),(1263,285),(1341,321),(1410,351),(1490,408),(1092,200),(1212,222)]),
        "skirt_back":(
            [(634,290),(687,236),(734,215),(793,204),(843,210),(890,241),(937,316),(952,405),(800,407)],
            [(807,282),(921,188),(1004,125),(1121,67),(1215,78),(1346,135),(1470,267),(1504,409),(1176,296)]),
        "skirt_edge":(
            [(879,204),(894,226),(909,253),(922,278),(932,303),(944,329),(956,357),(963,375),
             (888,227),(925,312)],
            [(1084,506),(1133,526),(1170,570),(1204,633),(1231,709),(1250,775),(1282,864),(1291,912),
             (1128,553),(1227,752)]),
    }
    src,dst=mappings[part]
    mapper=RBFInterpolator(np.asarray(src,float),np.asarray(dst,float),
        kernel="thin_plate_spline",smoothing=30.)
    uv=mapper(coords).reshape(y1-y0,x1-x0,2)
    p=np.stack([ndi.map_coordinates(G[...,ch],uv[...,::-1].transpose(2,0,1),
               order=1,mode="constant",cval=242) for ch in range(3)],-1)
    r,g,b=p.transpose(2,0,1)
    if part=="skirt_lace":
        safe=(uv[...,0]>782)&(uv[...,1]>160)&(uv[...,1]<454)&(r>142)&(g>111)&(b>93)&(r-b>13)&(r-b<83)
        p=p*np.array([.91,.88,.97])+np.array([6.,4.,2.])
    elif part=="skirt_edge":
        safe=(uv[...,0]>1067)&(uv[...,1]>494)&(r-g>11)&(r-b>8)
        p=p*np.array([.98,.94,.99])+np.array([5.,0.,0.])
    elif part=="skirt_back":
        safe=(uv[...,0]>780)&(uv[...,1]>60)&(uv[...,1]<448)&(r-g>31)&(b<120)&(g<103)
        p=p*np.array([.46,.52,.56])+np.array([5.,8.,8.])
    else:
        safe=(uv[...,0]<758)&(uv[...,1]>20)&(uv[...,1]<460)&(r-g>21)&(r-b>17)&(g<132)
    return p,safe

def paint(part,binary):
    rows_y,cols_x=np.nonzero(binary)
    x0,y0,x1,y1=max(0,cols_x.min()-5),max(0,rows_y.min()-5),min(W,cols_x.max()+6),min(H,rows_y.max()+6)
    sl=np.s_[y0:y1,x0:x1]
    sy,sx=np.mgrid[y0:y1,x0:x1]
    original=old[part][sl]
    R,G,B=original[...,:3].astype(np.int16).transpose(2,0,1)
    solid=original[...,3]>=170
    actual=frontmost[sl]==rows[part]["order"]
    top_shine=np.abs(sy-topy[0,sx])<5
    if part=="skirt_lace":
        bad=(R<111)|((R-B)>51)|((G-B)>15)
        # Render a creamy material with mauve folds. Warm skin and dark
        # burgundy bleed from the old cut cannot propagate into this plate.
        base=np.array([204.,174.,182.])
    elif part=="skirt_front":
        bad=((R>144)&((R-G)<27)&~top_shine) | ((R>173)&((R-B)>51)&(G>86)&~top_shine)
        bad|=(R>155)&(sx>906)&((R-G)<42)
        base=np.array([94.,40.,51.])
    elif part=="skirt_back":
        bad=(R>132)|((R>95)&((G>71)|(R-B>66)))
        base=np.array([50.,24.,36.])
    else:
        bad=((R>138)&(R-B>62)) | ((R>152)&(G-B>20))
        base=np.array([187.,150.,154.])
    copies=solid & binary[sl] & ~bad
    if not copies.any():
        raise RuntimeError("No reliable source paint "+part)
    use_coords=nearest(copies)
    extended=original[use_coords[0],use_coords[1],:3].astype(np.float32)
    dist=ndi.distance_transform_edt(~copies)
    blur=ndi.gaussian_filter(extended,(3.1,3.1,0))
    grad=ndi.gaussian_filter(extended,(7.5,7.5,0))
    theta=np.arctan2((sx-800)*.92,np.maximum(sy-170,11))
    fan=np.cos(theta*25+.43*np.sin(theta*7))+.3*np.cos(theta*46)
    soft=base[None,None,:]+fan[...,None]*np.array([14.,10.,12.])
    dt=np.clip(dist/18,0,1)[...,None]
    paint=extended*(1-dt)+(.56*blur+.15*grad+.29*soft)*dt
    donor,valid=donors(part,(x0,y0,x1,y1))
    donors_safe=ndi.gaussian_filter(valid.astype(float),1.6)*valid
    source_unreliable=(~copies)|~actual
    near_boundary=ndi.distance_transform_edt(binary[sl])<2.2
    weight=np.minimum(.85,dist/11*.75)*donors_safe*source_unreliable
    if part=="skirt_lace":
        extended_cream=(~actual)&(original[...,3]<150)&valid
        weight[extended_cream]=np.maximum(weight[extended_cream],.69)
    weight[copies&actual]=0
    paint=paint*(1-weight[...,None])+donor*weight[...,None]
    # Keep source folds on the broad surfaces. Restore the two deeper edge
    # seams as physically continuous dyed fabric before the color is feathered.
    if part=="skirt_front":
        contour=rightx[sy,0]
        seam=np.clip((sx-contour+28)/10,0,1)*np.clip((sy-220)/23,0,1)
        seam*=1-np.clip((sy-411)/10,0,1)*.10
        q=(sx-contour+16)/12
        glint=np.exp(-q*q)
        folds=np.cos((sx-contour)*.24+.08*(sy-221))
        c1=np.dstack((52+79*glint+6*folds,19+39*glint+4*folds,27+45*glint+5*folds))
        stitch=(np.exp(-((sx-contour+5.2)/1.35)**2)*11)[...,None]
        c1+=stitch*np.array([1.,.50,.57])
        d=np.clip((donors_safe*.38)[...,None],0,.38)
        c1=c1*(1-d)+donor*d
        amount=(.96*seam)[...,None]
        paint=paint*(1-amount)+c1*amount
    elif part=="skirt_back":
        seam=np.clip((681-sx)/27,0,1)*np.clip((sy-257)/18,0,1)
        roll=.5+.5*np.cos((sx-642)*.115+(sy-284)*.031)
        c1=np.dstack((36+24*roll,14+14*roll,24+14*roll))
        d=np.clip((donors_safe*.32)[...,None],0,.32)
        c1=c1*(1-d)+donor*d
        amount=(.93*seam)[...,None]
        paint=paint*(1-amount)+c1*amount
    elif part=="skirt_lace":
        right_join=np.clip((sx-861)/18,0,1)*np.clip((sy-302)/17,0,1)
        body=(old[part][sl][...,3]>=222) & ~bad & actual
        # The existing cream crest and highlights stay in place. Color the
        # missing stitches along the lower fold as a single continuous seam.
        blend=(right_join*(~body)*.61)[...,None]
        q=(.53*blur+.27*grad+.20*soft)
        a=donors_safe[...,None]*.46
        q=q*(1-a)+donor*a
        paint=paint*(1-blend)+q*blend
    elif part=="skirt_edge":
        top=np.clip((231-sy)/17,0,1)
        limit=top*(.46+.24*donors_safe)
        margin=np.stack((181+20*fan,121+17*fan,133+18*fan),axis=-1)
        a=donors_safe[...,None]*.40
        margin=margin*(1-a)+donor*a
        paint=paint*(1-limit[...,None])+margin*limit[...,None]

    # Blend the reconstructed seams to the retained source colors.
    feather_inside=ndi.gaussian_filter((~copies).astype(float),.70)*.34
    round_color=ndi.gaussian_filter(paint,(.95,.95,0))
    feather_inside[copies&actual]=0
    op=signed_feather(binary[sl])
    op[~binary[sl]& (op<.12)]=0
    final=paint*(1-feather_inside[...,None])+round_color*feather_inside[...,None]
    final[op<=0]=0
    crop=np.dstack((np.uint8(np.clip(np.round(final),0,255)),np.uint8(np.round(op*255))))
    return (int(x0),int(y0),int(x1),int(y1)),crop,int((weight>.08).sum()),int((bad & solid & binary[sl]).sum())

def crop_padded(arr):
    y,x=np.where(arr[...,3]>0)
    l,t,r,b=max(0,int(x.min())-4),max(0,int(y.min())-4),min(W,int(x.max())+5),min(H,int(y.max())+5)
    return (l,t,r,b),arr[t:b,l:r].copy()

def pad_color(arr):
    mask=arr[...,3]>0
    if not mask.any():
        return arr
    ix=nearest(mask)
    off=~mask&(ndi.distance_transform_edt(~mask)<=3)
    arr[off,:3] = arr[ix[0][off],ix[1][off],:3]
    return arr

replacements={}
reports={}
for k in names:
    q=rows[k]
    box,img,donor_count,color_repairs=paint(k,shapes[k])
    x0,y0,x1,y1=box
    full=np.zeros_like(old[k])
    full[y0:y1,x0:x1]=img
    new=full[...,3]>=128
    old_shape=old[k][...,3]>=128
    # Retain stable source opacity wherever the material plate deliberately
    # does not alter a border pixel.
    safe=ndi.distance_transform_edt(new)>1.55
    full[safe,3]=255
    replacements[k]=full
    disjoint=ndi.label(new,struct)[1]
    interior_void=ndi.binary_fill_holes(new)&~new
    reports[k]=dict(alpha_components=int(disjoint),enclosed_holes_pixels=int(interior_void.sum()),
        closed_or_extended_texels=int((new&~old_shape).sum()),removed_fragment_texels=int((old_shape&~new).sum()),
        image26_added_texels=donor_count,non_fabric_repainted_texels=color_repairs)

# The bow preserves its open ribbon loops. Remove only disconnected dust, no
# change to the solid knot or its intended negative spaces.
bow=old["skirt_bow"].copy()
comps,_=ndi.label(bow[...,3]>12,struct)
pop=np.bincount(comps.ravel())
dust=(comps>0)&(pop[comps]<12)
bow[dust]=0
replacements["skirt_bow"]=bow

def composite(data):
    image=Image.new("RGBA",(W,H))
    for row in manifest["layers"]:
        part=row["id"]
        im=data.get(part,old[part])
        image.alpha_composite(Image.fromarray(im))
    return image

# At the few removed old-effect points, keep the original full rest canvas
# opaque by returning dark or skin-colored support to the underlying part.
rest0=np.asarray(composite(replacements))
underfill=(alpha>190)&(rest0[...,3]<170)&(X>613)&(X<977)&(Y>175)&(Y<427)
if underfill.any():
    slots={
        "torso":underfill&(X>=934)&(Y<352),
        "leg_right":underfill&(X>=786)&(X<951)&(Y>=326),
        "leg_left":underfill&(X>=653)&(X<786)&(Y>=310),
    }
    fixed=np.logical_or.reduce(list(slots.values()))
    slots["skirt_back"]=underfill&~fixed&(ndi.distance_transform_edt(~shapes["skirt_back"])<=2)
    for target,zone in slots.items():
        im=replacements.get(target,old[target].copy())
        if target=="skirt_back":
            valid=im[...,3]>230
            ix=nearest(valid)
            im[zone,:3]=im[ix[0][zone],ix[1][zone],:3]
        else:
            valid=(im[...,3]>225)&(im[...,0]>120)
            ix=nearest(valid)
            im[zone,:3]=im[ix[0][zone],ix[1][zone],:3]
        im[zone,3]=alpha[zone]
        replacements[target]=im

rest=composite(replacements)
rest.save(root/"layers_composite.png")
shutil.copy2(prev/"reference_chroma_key.png",root/"reference_chroma_key.png")
for row in manifest["layers"]:
    k=row["id"]
    path=outdir/row["file"]
    if k not in replacements:
        shutil.copy2(srcdir/row["file"],path)
        continue
    box,local=crop_padded(replacements[k])
    row["bbox"]=list(box)
    row["order"]=int(row["order"])
    Image.fromarray(pad_color(local)).save(path)
    if k in reports:
        cover=(replacements[k][...,3]>=128)&(frontmost>row["order"])
        row["hidden_fill_px"]=int(cover.sum())
        row["guide_hidden_px"]=reports[k]["image26_added_texels"]
        row["visible_px"]=int(((replacements[k][...,3]>=128)&(frontmost<=row["order"])).sum())
        row["substantial_alpha_components"]=reports[k]["alpha_components"]

manifest["texture_treatment"]="Closed fabric opacity plates, material-only garment repaint and concealed 18–22 px support"
(outdir/"layers.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
new_rest=np.asarray(rest,dtype=np.int16)
old_rest=base_image.astype(np.int16)
stats = dict(version="v004",rear_reference_time=[0.,1.67],cloth_only=reports,
    canvas_changed_pixels=int(np.any(new_rest!=old_rest,axis=2).sum()),
    canvas_changed_pixels_by_16_or_more=int((np.abs(new_rest-old_rest).max(axis=2)>=16).sum()),
    silhouette_iou=float(((new_rest[...,3]>=128)&(old_rest[...,3]>=128)).sum()/
                          ((new_rest[...,3]>=128)|(old_rest[...,3]>=128)).sum()),
    garment_region_mae_0_255=float(np.abs(new_rest-old_rest)[133:435,607:981].mean()),
    petticoat_support_target_px=22)
lace=replacements["skirt_lace"][...,3]>=128
outer=replacements["skirt_front"][...,3]>=128
lace_exposed=lace&~outer
overlap=lace&outer
passages=ndi.distance_transform_edt(~lace_exposed)
stats["petticoat_overlap_area_px"]=int(overlap.sum())
stats["petticoat_overlap_pixels_at_least_18_px_from_exposed_hem"]=int((overlap&(passages>=18)).sum())
stats["petticoat_overlap_pixels_at_least_22_px_from_exposed_hem"]=int((overlap&(passages>=22)).sum())
(root/"raster_check.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(stats,ensure_ascii=False,indent=2))

