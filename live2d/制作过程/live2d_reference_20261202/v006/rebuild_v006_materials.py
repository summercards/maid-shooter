"""Material separation and protected upper-body underpaint for the rear rig."""
from pathlib import Path
import sys
root=Path(__file__).parent
work=root.parent
sys.path.insert(0,str(work/"_pydeps"))
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi
import hashlib
import json
import numpy as np
import shutil

source_root=work/"v004"/"wide_sway_trial"
source=source_root/"layers"
out=root/"layers"
out.mkdir(exist_ok=True)
manifest=json.loads((source/"layers.json").read_text(encoding="utf-8"))
W,H=manifest["canvas"]
Y,X=np.ogrid[:H,:W]
structure=np.ones((3,3),bool)
rows={a["id"]:a for a in manifest["layers"]}
plate={}
base={}
for part,row in rows.items():
    l,t,r,b=row["bbox"]
    img=np.zeros((H,W,4),np.uint8)
    img[t:b,l:r]=np.array(Image.open(source/row["file"]).convert("RGBA"))
    base[part]=img
    plate[part]=img.copy()
report={}
rest=np.array(Image.open(source_root/"layers_composite.png").convert("RGBA"))

def trace(points):
    d=Image.new("1",(W,H))
    pr=ImageDraw.Draw(d)
    ps=np.array(points,float)
    line=[]
    for i,b in enumerate(ps):
        a,c,e=(ps[(i+j)%len(ps)] for j in (-1,1,2))
        for t in np.arange(7)/7:
            p=.5*((2*b)+(-a+c)*t+(2*a-5*b+4*c-e)*t*t+(-a+3*b-3*c+e)*t*t*t)
            line.append(tuple(np.rint(p).astype(int)))
    pr.polygon(line,fill=1)
    return np.asarray(d,bool)

def line_distance(points):
    path=Image.new("1",(W,H))
    ImageDraw.Draw(path).line(points,fill=1,width=2)
    return ndi.distance_transform_edt(~np.asarray(path,bool))

def fade(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def channels(rgba):
    return rgba[...,:3].astype(np.float32).transpose(2,0,1)

def foreground_above(part):
    wanted=rows[part]["order"]
    op=np.zeros((H,W),bool)
    for name,row in rows.items():
        if row["order"]>wanted:
            op|=(base[name][...,3]==255)
    return op

def use_paint(img,target,weights):
    w=np.clip(weights,0,1)[...,None]
    paint=img[...,:3]*(1-w)+target*w
    touched=(weights>0)&(img[...,3]>0)
    img[touched,:3]=np.rint(paint[touched]).clip(0,255).astype(np.uint8)
    return int(touched.sum())

def sample_fill(img,mask,seed,sd=2.5):
    if not (seed.any() and mask.any()):
        return np.zeros(img.shape[:2]+(3,),np.float32)
    n=ndi.distance_transform_edt(~seed,return_distances=False,return_indices=True)
    q=img[n[0],n[1],:3].astype(np.float32)
    dist=ndi.distance_transform_edt(~seed)
    sm=ndi.gaussian_filter(q,(sd,sd,0))
    w=fade(dist/8)[...,None]
    return q*(1-w)+sm*w

# The dark outer drape remains distinct from the cream. The left/rear wine base
# is dark because it is shaded, not because the piece is a different fabric.
for part in ("skirt_front","skirt_back"):
    im=plate[part]
    r,g,b=channels(im)
    level=.89 if part=="skirt_front" else .91
    palette=np.stack((r*.981+1.,g*level+1.,b*.934+1.),axis=-1)
    tint=im[...,3]>0
    use_paint(im,palette,tint)
    report[part]={"deep_red_texels":int(tint.sum())}

front=plate["skirt_front"]
r,g,b=channels(front)
joint=trace([(866,208),(884,202),(905,225),(923,252),(944,289),(947,323),
             (937,348),(922,325),(900,290),(890,261),(875,230)])
# The source's black-white points through this joint were the cut edge of a
# neighboring piece. Keep a subdued red seam with a narrow stitch glint.
foreign=joint & (front[...,3]>0) & ((r<34)|((g>118)&(r-g<42))|((r-b>66)&(g>84)))
protected=foreground_above("skirt_front")
cloth_seed=(front[...,3]>225)&(r>61)&(r<154)&(g>22)&(g<86)&(b>28)&(b<113)&~foreign
local=sample_fill(front,foreign,cloth_seed,2.7)
line=np.exp(-((X-(875+.44*(Y-215)))/9)**2)
seam=np.dstack((52+52*line,17+24*line,26+26*line))
local=.66*local+.34*seam
strength=ndi.gaussian_filter(foreign.astype(np.float32),1.0)
strength=np.maximum(strength,.94*foreign)
strength*=joint&(front[...,3]>0)
report["skirt_front"]["right_join_texels"]=use_paint(front,local,strength)

# Repaint the petticoat with neutral ivory highlights over cool shading; reject
# red or black borrowed pixels before whitening. Keep its connector concealed
# in the rest pose so the shape can fully separate from the outer drape.
lace=plate["skirt_lace"]
r,g,b=channels(lace)
dense=lace[...,3]>=128
covered=foreground_above("skirt_lace")
lower_right=trace([(879,301),(908,305),(926,319),(941,340),(951,357),(952,378),(942,382),
                  (933,367),(918,350),(900,335),(887,324)])
connector=(covered&lower_right)&(ndi.distance_transform_edt(~dense)<6.5)&(lace[...,3]<253)
new=connector & (rest[...,3]>235)
strong=dense&~((r<118)|((r-b)>58)|((g-b)>19))
guide=sample_fill(lace,new | ~strong,strong,2.2)
lace[new,:3]=np.rint(guide[new]).clip(0,255).astype(np.uint8)
lace[new,3]=255
r,g,b=channels(lace)
m=.2126*r+.7152*g+.0722*b
# Textured neutral white. Highlights stay bright while the woven shadows have
# enough cooler gray to distinguish the outer from the inner sheet.
luminance=np.clip(m*.936+29.4,0,253)
chroma=r-(g+b)*.5
warm=np.clip(chroma*.145,0,7.8)
ivory=np.stack((luminance+warm+2.3,luminance+1.2,luminance+1.8+np.clip((b-g)*.19,0,4)),axis=-1)
dirty=(lace[...,3]>0)&((r<117)|((r-b)>58)|((g-b)>20))&~new
ref=guide@np.array([.2126,.7152,.0722])
ref=np.clip(ref*.936+29.4,0,247)
replacement=np.dstack((ref+4,ref+2,ref+4))
ivory[dirty]=replacement[dirty]
report["skirt_lace"]={"ivory_texels":use_paint(lace,ivory,lace[...,3]>0),
                     "connected_right_overlap_px":int(new.sum()),"foreign_pigment_px":int(dirty.sum())}

roll=plate["skirt_edge"]
r,g,b=channels(roll)
glow=np.clip((g-104)/52,0,1)*np.clip((r-141)/51,0,1)
lum=.2126*r+.7152*g+.0722*b
white=np.dstack((np.minimum(lum+15,255),np.minimum(lum+10,253),np.minimum(lum+13,254)))
report["skirt_edge"]={"ivory_piping_texels":use_paint(roll,white,glow*(roll[...,3]>0)*.77)}

# Restore the upper body support where the original static scallop was
# copied into the leg artwork. Darkness now follows the independently
# moving white garment instead of imprinting the old outline on the leg.
outline={
"leg_left":[(662,344),(665,326),(669,307),(674,288),(683,278),(694,276),(701,267),(703,254),
    (712,253),(715,259),(724,262),(730,255),(738,251),(745,257),(751,265),(758,271),(773,277),(779,284)],
"leg_right":[(783,328),(789,307),(799,286),(811,274),(818,267),(825,279),(832,287),(841,280),(851,283),
    (858,297),(869,307),(879,311),(886,302),(897,308),(900,322),(912,330),(921,330),(928,342),
    (934,352),(940,363),(946,375)]
}
top_shapes={
"leg_left":[(656,340),(661,313),(666,291),(674,263),(681,240),(693,226),(717,219),(746,221),
    (764,244),(775,266),(779,289),(774,319),(765,347),(731,365),(686,363)],
"leg_right":[(782,329),(786,302),(800,272),(823,250),(850,251),(876,266),(905,297),(929,324),
    (942,351),(948,377),(932,392),(889,381),(846,362),(809,349)]
}
for part in ("leg_left","leg_right"):
    skin=plate[part]
    r,g,b=channels(skin)
    op=skin[...,3]>0
    above=foreground_above(part)
    curve=line_distance(outline[part])
    zone=(Y>=221)&(Y<385)&(X>=646)&(X<947)
    foreign=(r<166)|((r-g)<21)|((r-b)<18)|((g-b)>33)
    # Baked shadow beneath the old hem is too saturated and sharp. Broader
    # normal body shading below the seam remains unchanged.
    pre_violet=(r-b<37)&(g<136)&(r<209)
    dark_edge=(r<223)&(g<158)&((r-g)>52)&((r-b)>52)
    fringe=(curve<13)&(foreign|pre_violet|dark_edge)&zone
    lane=trace(top_shapes[part])&zone
    hidden=lane&above&op&(Y<338)
    thin=(ndi.binary_fill_holes(ndi.binary_closing((skin[...,3]>165)&lane,iterations=2)) &
          lane & above & (skin[...,3]<116) & (rest[...,3]>=235) & (curve<20))
    # Avoid opening a severe notch when the lace floats away from the thigh.
    safe=op&(skin[...,3]>234)&(r>=192)&(g>=108)&(b>=99)&(r-b>22)&(r-g>23)&(g-b<28)
    safe &= ~ndi.binary_dilation(fringe|hidden,iterations=2)
    # Seed with the undistorted lower/source thigh colors, then extend into
    # the upper covered region as a gently changing continuance.
    safe &= ((Y>=285)&(Y<439))
    with_holes=fringe|hidden|thin
    estimate=sample_fill(skin,with_holes,safe,4.0)
    d=ndi.distance_transform_edt(~safe)
    if part=="leg_left":
        shade=np.exp(-((X-719)/62)**2-((Y-280)/66)**2)
    else:
        shade=np.exp(-((X-836)/76)**2-((Y-304)/86)**2)
    warm_skin=np.dstack((225+15*shade,149+29*shade,143+26*shade))
    t=fade(d/25)*.47
    estimated=estimate*(1-t[...,None])+warm_skin*t[...,None]
    stain=np.maximum(fringe*.76,ndi.gaussian_filter(fringe.astype(float),1.55)*.91)
    stain*=zone&(curve<18)
    stain=np.maximum(stain,(hidden*.92))
    stain=np.maximum(stain,thin*.99)
    skin[thin,3]=255
    report[part]={"upper_tissue_texels":use_paint(skin,estimated,stain),
                  "concealed_alpha_repaired_px":int(thin.sum())}


# In the east half, the fake fringe was baked into the original skin layer.
# Follow the source scallops as a color-repair mask but draw a continuous
# thigh now. Preserve the natural rim light along the real outside outline.
right=plate["leg_right"]
r,g,b=channels(right)
center_y=np.interp(np.arange(W),
    [780,792,807,819,832,846,860,872,884,897,910,922,934,946,955],
    [331,304,283,272,286,280,298,310,303,316,329,339,353,373,386])[None,:]
lane=(X>790)&(X<952)&(abs(Y-center_y)<20)&(Y<381)
skin_op=right[...,3]>0
rim=(ndi.distance_transform_edt(right[...,3]>115)<3)&(X>932)&(Y>359)
wrong=lane&skin_op&~rim&(((r-g)<38)&((r-b)<45)&(g>122) | (r<163) |
                        ((r-g)>65)&(g<142)&(r<225) | ((g-b)>30)&(r<238))
wrong|=ndi.binary_dilation(wrong,iterations=1)&lane&skin_op&~rim&((r-b)<52)
original=base["leg_right"]
a,gg,bb=channels(original)
seed=(original[...,3]>238)&(a>191)&(a-gg>20)&(a-bb>22)&(gg-bb<24)&(Y>=300)&(Y<431)
seed&=(abs(Y-center_y)>18)&(Y>=center_y+12)&(X>788)&(X<972)
fill=sample_fill(original,wrong,seed,3.7)
color=np.exp(-((X-828)/65)**2-((Y-309)/82)**2)
skin=np.dstack((223+17*color,145+30*color,139+27*color))
fill=.70*fill+.30*skin
soft=np.maximum(wrong*.985,ndi.gaussian_filter(wrong.astype(float),1.4)*.94)*lane
report["leg_right"]["remaining_baked_white_or_wine_px"]=use_paint(right,fill,soft)
# A closed, quiet gray-violet waistcloth supports the upper seam from behind.
# Keep the original central seam and soft shadow in the visible part.
pelvis=plate["pelvis"]
r,g,b=channels(pelvis)
cover=foreground_above("pelvis")
valid=(pelvis[...,3]>240)&~cover&(r>80)&(g>55)&(b>=g-1)&(r-b<46)
overlap=(pelvis[...,3]>0)&cover
center=trace([(754,263),(768,246),(784,244),(800,251),(818,263),(831,284),
              (822,307),(809,327),(792,338),(775,325),(762,304),(752,283)])
foreign=center&(pelvis[...,3]>0)&(r>153)&(r-b>39)&(r-g>38)
ref=sample_fill(pelvis,overlap|foreign,valid,5.2)
x=(X-784)
warp=(.52+.48*np.cos(x*.125+(Y-260)*.031))
spot=np.exp(-(x/33)**2-((Y-284)/65)**2)
mu=np.dstack((133+32*warp+11*spot,95+31*warp+8*spot,115+33*warp+8*spot))
finish=.41*ref+.59*mu
wt=np.maximum((overlap*.87),(foreign*.76))
qt=ndi.gaussian_filter(wt.astype(float),1.3)
wt=np.maximum(wt,qt*.8)
report["pelvis"]={"upper_waistcloth_texels":use_paint(pelvis,finish,wt),
                  "removed_baked_peach_px":int(foreign.sum())}

# The right body garment owns no second pale strip. Behind the moving roll,
# use the real wine garment palette with softened texture, leaving shoulder
# skin and the visible leather strap untouched.
torso=plate["torso"]
r,g,b=channels(torso)
remnant=trace([(885,270),(888,248),(898,225),(909,221),(924,234),(936,247),
               (944,265),(949,282),(952,304),(944,325),(929,330),(913,319),
               (900,302),(892,285)])
brown=(X>=929)&(X<=977)&(Y>242)&(Y<341)&(r>54)&(r<151)&(g>20)&(g<96)&(b<121)&(torso[...,3]>228)
covered=foreground_above("torso")
contam=remnant&(Y>234)&(((r>158)&(g>102))|((r<43)&(X>=906))|
    ((r-g)>92)|((torso[...,3]<144)&(X>=907)))&(covered|(X<931))
repair=remnant&covered&(torso[...,3]<160)&(X>898)&(Y>246)&(Y<320)
bodice=sample_fill(torso,contam|repair,brown&~contam,4.8)
shoulder=np.exp(-((X-933)/28)**2-((Y-276)/55)**2)
wine=np.dstack((57+62*shoulder,23+32*shoulder,37+39*shoulder))
bodice=.70*bodice+.30*wine
torso[repair,3]=255
weights=ndi.gaussian_filter((contam|repair).astype(float),1.65)*.99
weights=np.maximum(weights,(contam|repair)*.97)*remnant
report["torso"]={"duplicate_right_hem_pigment_px":int(contam.sum()),
                 "concealed_alpha_repaired_px":int(repair.sum()),
                 "corrected_bodice_texels":use_paint(torso,bodice,weights)}

affected=set(report)
output=Image.new("RGBA",(W,H))
for part,row in rows.items():
    im=plate[part]
    if part not in affected:
        shutil.copy2(source/row["file"],out/row["file"])
        output.alpha_composite(Image.fromarray(im))
        continue
    x,y=np.where(im[...,3]>0)[::-1]
    l,t,r,b=max(0,int(x.min())-4),max(0,int(y.min())-4),min(W,int(x.max())+5),min(H,int(y.max())+5)
    box=[l,t,r,b]
    block=im[t:b,l:r].copy()
    vis=block[...,3]>0
    edt=ndi.distance_transform_edt(~vis)
    coords=ndi.distance_transform_edt(~vis,return_distances=False,return_indices=True)
    border=(~vis)&(edt<4)
    block[border,:3]=block[coords[0][border],coords[1][border],:3]
    Image.fromarray(block).save(out/row["file"])
    output.alpha_composite(Image.fromarray(block),dest=(l,t))
    row["bbox"]=box
    opaque=im[...,3]>=128
    visible=opaque&~foreground_above(part)
    row["hidden_fill_px"]=int((opaque&~visible).sum())
    row["visible_px"]=int(visible.sum())
    chunks,_=ndi.label(opaque,structure=structure)
    sizes=np.bincount(chunks.ravel())[1:]
    row["substantial_alpha_components"]=int((sizes>=30).sum())
    report[part]["alpha_components_over_30_px"]=row["substantial_alpha_components"]
    report[part]["rgba_changed_px"]=int(np.any(im!=base[part],axis=2).sum())

manifest["texture_treatment"]="V006 deep wine outer, white petticoat, repaired dormant thigh hem and right bodice support"
(out/"layers.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
output.save(root/"layers_composite.png")
shutil.copy2(work/"v004"/"reference_chroma_key.png",root/"reference_chroma_key.png")
result=np.asarray(output).astype(np.int16)
delta=abs(result-rest.astype(np.int16))
r0=rest[...,3]>=128
r1=result[...,3]>=128
check={"version":"v006","source":"V5 amplified sway trial","areas":report,
       "rest_silhouette_iou":float((r0&r1).sum()/(r0|r1).sum()),"rgba_changed_px":int((delta.max(axis=2)>0).sum()),
       "outside_hem_rgb_footprint_px":int(((delta.max(axis=2)>0)&((Y>=439)|(Y<=138)|(X<620)|(X>970))).sum()),
       "manifest_sha256":hashlib.sha256((out/"layers.json").read_bytes()).hexdigest()}
(root/"raster_check.json").write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(check,ensure_ascii=False,indent=2))

