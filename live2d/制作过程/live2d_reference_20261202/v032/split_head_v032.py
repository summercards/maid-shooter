from pathlib import Path
from PIL import Image, ImageDraw
import sys,json
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np,cv2
from scipy.ndimage import distance_transform_edt,binary_fill_holes
raw=np.asarray(Image.open(o/"新头部原画.png").convert("RGBA"),np.float32)/255.
raw[...,3]=np.clip((raw[...,3]-10/255)/(243/255),0,1)
rgb=raw[...,:3]
alpha=raw[...,3]
r,g,b=np.moveaxis(rgb,-1,0)
def polygon(l):
    image=np.zeros(alpha.shape,np.uint8)
    cv2.fillPoly(image,[np.asarray(l,np.int32)],1)
    return image.astype(bool)
def close(m,px=5):
    return cv2.morphologyEx(np.uint8(m),cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(px,px))).astype(bool)
def largest(mask):
    _,ids,stats,_=cv2.connectedComponentsWithStats(np.uint8(mask))
    return ids==(int(np.argmax(stats[1:,-1]))+1)
bow_box=[(258,263),(338,248),(435,259),(502,291),(540,314),(570,312),(590,333),(634,329),
         (682,347),(731,385),(769,435),(794,488),(780,516),(712,556),(649,592),(605,597),(569,574),
         (548,559),(537,614),(516,723),(516,844),(499,858),(446,828),(429,809),(388,824),(368,823),
         (374,770),(405,672),(438,595),(464,530),(446,506),(415,545),(391,605),(370,678),(343,772),
         (319,757),(274,704),(223,725),(218,710),(245,652),(268,607),(303,555),(319,507),(286,503),
         (253,486),(249,460),(257,387),(261,346)]
bow_temp=(r-g>.095)&(r-b>.044)&(g<r*.785)&(b<r*.866)&polygon(bow_box)&(alpha>.15)
bow=binary_fill_holes(largest(close(bow_temp,9)))

# Anti-alias the material edge before registration. Remove pink spill in the
# original ribbon matte while leaving its line work and interior pixels intact.
bow=cv2.morphologyEx(np.uint8(bow),cv2.MORPH_OPEN,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(5,5))).astype(bool)
bow=cv2.GaussianBlur(np.float32(bow),(0,0),1.7)>.47
bow=(bow&(alpha>.03))

side_bound=[
 (1110,213),(1137,215),(1150,231),(1151,261),(1141,300),(1119,359),(1094,420),(1073,476),
 (1058,516),(1052,549),(1053,587),(1058,621),(1064,662),(1076,695),(1092,716),(1074,707),
 (1058,695),(1046,675),(1030,650),(1029,688),(1036,724),(1050,752),(1080,778),(1116,802),
 (1094,804),(1068,794),(1041,778),(1014,753),(1002,785),(993,825),(987,866),(993,910),
 (1005,945),(1024,977),(1058,1008),(1015,1009),(976,991),(949,972),(921,975),(896,949),
 (877,918),(868,883),(864,846),(864,809),(868,773),(878,728),(888,678),(899,634),
 (910,594),(905,572),(896,558),(877,552),(903,516),(925,476),(949,432),(972,393),
 (996,356),(1023,311),(1044,271),(1070,238),(1095,218)]
side_region=polygon(side_bound)
# Face and ear are one head plate. Color-assisted edges keep the small ear rim
# and the eye in this plate, including the warmer original outline pixels.
face_zone=[
 (1206,449),(1223,492),(1234,538),(1240,582),(1216,625),(1185,663),(1167,697),(1163,723),
 (1175,745),(1203,758),(1230,782),(1234,1000),(1047,1022),(746,972),(763,914),(784,876),
 (804,842),(821,803),(825,751),(821,712),(809,669),(805,618),(812,586),(825,552),
 (857,533),(888,538),(918,552),(966,561),(998,564),(1039,551),(1060,532),
 (1079,510),(1113,481),(1160,453)]
face_core=[
 (1197,498),(1200,517),(1195,552),(1188,588),(1178,621),(1173,660),(1167,692),(1168,722),
 (1188,752),(1219,771),(1234,1019),(1029,1010),(998,929),(985,896),(988,853),(999,810),
 (1025,762),(1054,774),(1065,778),(1048,746),(1032,701),(1036,672),(1060,681),(1055,634),
 (1045,595),(1061,573),(1093,561),(1130,541),(1161,521)]
ear_core=[(823,607),(831,585),(846,568),(860,560),(882,560),(898,571),(906,588),(910,619),
 (902,652),(897,680),(886,710),(873,721),(853,712),(838,691),(827,657)]
neck_core=[(807,851),(824,809),(832,763),(834,716),(850,726),(872,744),(869,792),(861,835),
 (858,868),(863,899),(876,921),(857,924),(815,918),(780,906),(785,882)]
warm=(r-b>.084)&(g-b>-.012)&(r>.38)
skin=polygon(face_zone)&warm
skin=close(skin,5)|(polygon(face_core)|polygon(ear_core)|polygon(neck_core))
# Keep hand-traced near locks in front where real silver pixels cross the face.
saturation=(r-b>.077)&(g-b>.006)
side=side_region&(~(skin&saturation))&(alpha>.03)
skin=(skin&(~side))&(alpha>.02)
far_front=[
 (1094,221),(1160,168),(1275,182),(1414,319),(1470,546),(1470,825),(1244,839),
 (1211,824),(1211,789),(1193,760),(1176,743),(1160,718),(1160,687),(1174,656),
 (1179,625),(1198,575),(1201,539),(1210,491),(1198,463),(1181,454),(1161,480),
 (1137,512),(1118,537),(1074,574),(1051,584),(1039,575),(1061,522),(1080,462),
 (1099,402),(1111,348),(1121,300),(1126,253)]

# The remaining detached strands on the right belong to the fringe.
far_flyaways=polygon([(1160,123),(1510,123),(1510,831),(1191,831),
                       (1154,756),(1150,676),(1182,525),(1223,336),(1224,228)])
front_face_edge=polygon([(1036,605),(1206,617),(1167,701),(1188,746),(1227,780),
                         (1238,1010),(964,1021),(955,947),(1002,790),(1030,738)])
skin=skin|(front_face_edge&warm&(~side)&(alpha>.02))
fringe=(polygon(far_front)|far_flyaways)&(~side)&(~skin)&(alpha>.02)
# Assign isolated boundary fragments to their adjacent material region.
occupied=skin|side|fringe
isolated=(~largest((~occupied)&(alpha>.005)))&(~occupied)&(alpha>.005)&(~bow)
# Crown flyaways at the top move with the rear/crown plate.
isolated[:195]=False
if isolated.any():
    nearest_owner=distance_transform_edt(~occupied,return_distances=False,return_indices=True)
    iy,ix=nearest_owner[:,isolated]
    skin[isolated]=skin[iy,ix]
    side[isolated]=side[iy,ix]
    fringe[isolated]=fringe[iy,ix]
face_bridge=polygon([(844,650),(885,597),(929,583),(975,597),(1011,638),(1025,689),
                     (1038,749),(1017,857),(1014,929),(1003,947),(956,951),
                     (900,926),(855,897),(832,846)])

owner=np.zeros(alpha.shape,np.uint8)
owner[skin]=1
owner[fringe]=2
owner[side]=3
owner[bow]=4
visible=alpha>.005
head_names=["back","face","fringe","side","bow"]
reg=np.load(o/"registration_v032.npz")
warp=reg["warp"]
artdir=o/"分层发片";artdir.mkdir(exist_ok=True)
def to_premul(rgba):
    q=rgba.copy();q[...,:3]*=q[...,3:];return q
def to_image(q):
    q=q.copy()
    q[...,:3]/=np.maximum(q[...,3:],.0001)
    return Image.fromarray(np.uint8(np.clip(q,0,1)*255+.5),"RGBA")
def warp_artist(full):
    return to_image(cv2.remap(to_premul(full),warp,None,cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT))
imglist={}
seed_facts={}
for i,name in enumerate(head_names):
    solid=(owner==i)&visible
    distance,nearest=distance_transform_edt(~solid,return_indices=True)
    colors=rgb[nearest[0],nearest[1]]

    disallow=(owner<=i)

    pad={"back":30,"face":28,"fringe":18,"side":5,"bow":0}[name]
    alpha_halo=np.clip((pad-distance)/3.,0.,1.)
    alpha_halo[disallow|(~visible)|(alpha<.97)]=0.

    if i==0:
        alpha_halo[(owner==4)&(alpha>.98)]=1.
        # Follow the nape/crown silhouette, limiting the front/back overlap.
        far_zone=polygon([(1160,115),(1518,112),(1518,1050),(931,1050),(925,960),
                          (964,743),(1086,540),(1140,336)])
        alpha_halo[far_zone&(owner!=4)]*=.45
    elif i==1:
        alpha_halo[face_bridge&(owner==3)&(alpha>.98)]=1.

    a=np.zeros(raw.shape,np.float32)
    # Feather newly covered seams and omit cutout color from the exterior.
    a[...,:3]=colors
    a[...,3]=alpha_halo
    a[solid]=raw[solid]
    # Inside the pad, gently soften the nearest-color reconstruction.
    smoothed=cv2.GaussianBlur(colors,(0,0),3.3 if i else 4.5)
    fill=(a[...,3]>.001)&~solid
    a[fill,:3]=smoothed[fill]

    if i==4:
        safe=np.clip(.5+cv2.GaussianBlur(np.float32(bow),(0,0),1.35)*1.8-.9,0,1)
        a[...,3]*=safe
    b=warp_artist(a)
    b.save(artdir/f"{i+1:02}_{name}.png",optimize=True)
    imglist[name]=b
    seed_facts[name]={"source_color":int(solid.sum()),"underlap":int(fill.sum()),"alpha_bounds":b.getbbox()}
# Inspect all layers over dark gray, and the pre-rig composite.
board=Image.new("RGB",(3*427,2*343),(42,45,51))
labels={"back":"01 back + crown","face":"02 face + ear","fringe":"03 front bangs","side":"04 near-side locks","bow":"05 bow","all":"Rejoined"}
items=list(imglist.items())
com=Image.new("RGBA",next(iter(imglist.values())).size)
for name,a in items:com.alpha_composite(a)
com.save(o/"重组对位.png",optimize=True)
items.append(("all",com))
for j,(k,a) in enumerate(items):
    x,y=j%3*427+7,j//3*343+4
    b=Image.new("RGBA",a.size,(59,63,69,255));b.alpha_composite(a)
    b.thumbnail((411,315),Image.Resampling.LANCZOS)
    board.paste(b.convert("RGB"),(x,y))
    ImageDraw.Draw(board).text((x,y+b.height+8),labels[k],fill="white")
board.save(o/"head_layers_check.jpg",quality=96)
(o/"segmentation_v032.json").write_text(json.dumps(seed_facts,indent=2),"utf8")
print(json.dumps(seed_facts))

