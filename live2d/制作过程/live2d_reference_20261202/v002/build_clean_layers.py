"""Extract clean source-aligned RGBA ArtMesh textures for the second puppet."""
from pathlib import Path
import sys
root = Path(__file__).parent
parent = root.parent
sys.path.insert(0, str(parent / "_pydeps"))
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator
import hashlib
import json

# Retain V1's detailed source tracing as the starting segmentation. Everything
# after tracing, including the matte and occluded art, is built again here.
trace_code = (parent / "extract_layer_assets.py").read_text(encoding="utf-8")
exec(trace_code[:trace_code.index("def local_mask_patch")],globals())
source_trace = {part["id"]:i for i,part in enumerate(layers)}
v2_names = {
    "arm_far": ("手臂｜远侧完整手臂","手臂",(1005,238),["arm_upper_far","arm_fore_far"]),
    "leg_left": ("腿部｜画面左连续腿面","腿部",(721,290),["thigh_left","calf_left"]),
    "leg_right": ("腿部｜画面右连续腿面","腿部",(842,321),["thigh_right","calf_right"]),
    "arm_near": ("手臂｜近侧连续手臂","手臂",(1044,234),["arm_upper_near","arm_fore_near"]),
}
order = [
    "skirt_back","arm_far","pelvis","leg_left","leg_right","sock_left","sock_right","shoe_left","shoe_right",
    "torso","neck","hair_back","gun","face","hair_front","hair_bow",
    "skirt_lace","skirt_front","skirt_edge","skirt_bow","arm_near","hand_far","hand_near","eye","brow","mouth",
]
traced = layers
layers=[]
old_owner=owner
owner=np.full((h,w),-1,np.int16)
for i,part in enumerate(order):
    if part in v2_names:
        title,category,joint,sources=v2_names[part]
        item=dict(id=part,name=title,group=category,pivot=joint,feature=False)
        owner[np.isin(old_owner,[source_trace[p] for p in sources])] = i
    else:
        original_i=source_trace[part]
        item=dict(traced[original_i])
        owner[old_owner==original_i] = i
    layers.append(item)
ix={part:i for i,part in enumerate(order)}
yy,xx=np.ogrid[:h,:w]

def move(source_id,destination,mask):
    owner[(owner==ix[source_id]) & mask]=ix[destination]

# Joint regions share a single field. Fix material ownership at the silhouette,
# most importantly the pink strap crossing the top of the near forearm.
gun_sliver=polygon([(1092,228),(1101,239),(1110,252),(1123,267),(1129,273),(1142,290),
    (1139,295),(1115,266),(1107,268),(1097,255),(1086,244)])
move("arm_near","gun",gun_sliver & (((g < 122) & (r < 202)) | ((g < 142)&(b > g+7))))
move("gun","arm_near",polygon([(1070,280),(1089,291),(1108,312),(1124,326),(1132,333),
    (1126,343),(1118,342),(1102,325),(1087,309),(1074,294)]) & (r>193)&(r-g>10)&(r-b>16))
move("hand_far","gun",polygon([(1212,266),(1235,266),(1235,275),(1231,279),(1221,289),(1213,289)])
     & ((r<105)|(g<60)|(b>r-16)))
move("hair_bow","hair_back",polygon([(965,185),(995,181),(996,211),(965,212)]) & (r>129)&(g>89))
move("hair_back","torso",polygon([(932,191),(950,189),(965,193),(973,199),(969,205),(934,203)])
     & ((r>208)&(g>157)&(b>135)&(r-b>15)))
move("face","gun",polygon([(1095,236),(1111,230),(1113,246),(1087,249)]) & (r<125)&(g<85))
move("sock_left","shoe_left",polygon([(509,817),(552,816),(574,823),(576,857),(506,857)])
     & (r<124)&(g<94))
move("sock_right","shoe_right",polygon([(1068,823),(1115,819),(1145,830),(1143,860),(1070,865)])
     & (r<124)&(g<94))
move("skirt_back","skirt_lace",polygon([(641,259),(747,227),(792,267),(748,305),(648,357)])
     & (r>139)&(g>106)&(b>101)&(r-b<50))
move("skirt_back","skirt_front",polygon([(632,234),(712,196),(887,182),(945,232),(935,310),(823,290),(681,327)])
     & (r<164)&(r-g>15)&(r-b>3))
move("skirt_front","leg_left",polygon([(650,354),(667,315),(673,297),(686,285),(699,274),(714,264),
    (743,280),(764,311),(774,352),(768,367),(735,357),(673,381)]) & (r>177)&(g>116)&(r-b>22))
move("skirt_front","leg_right",polygon([(779,304),(807,279),(836,279),(856,300),(884,314),(902,335),
    (916,346),(931,365),(937,384),(908,398),(853,394),(813,370)]) & (r>173)&(g>108)&(r-b>24))
# No one-pixel foreign tags inside a physical piece.
refinement_region=np.zeros((h,w),dtype=bool)
refinement_region[128:441,617:1297]=True
counts=np.zeros((h,w),np.uint8)
majority=owner.copy()
kernel=np.ones((3,3),np.uint8)
for part in order[:-3]:
    i=ix[part]
    vote=ndi.convolve((owner==i).astype(np.uint8),kernel)
    replace=vote>counts
    counts[replace]=vote[replace]
    majority[replace]=i
take=refinement_region & (counts>=7) & (owner>=0) & (a>225)
owner[take] = majority[take]
# Deliberate local seam ownership follows pigment and silhouette together.
upper_rim=(xx>1082)&(xx<1156)&(yy>225)&(yy<290)
prop_pink=(b>g+14)&(g<150)&(r>132)
prop_shade=(r<152)&(g<100)&(b>g-6)
move("arm_near","gun",upper_rim&(prop_pink|prop_shade))
olive=(r-g<17)&(g-b>16)&(g>73)&(r<212)
olive_area=(xx>1045)&(xx<1210)&(yy>283)&(yy<345)
move("arm_near","gun",olive&olive_area)
left_gun_shards=polygon([(1051,291),(1083,285),(1108,305),(1124,325),(1120,343),(1062,347)])
move("arm_near","gun",left_gun_shards&(r<127)&(g<95)&(b>g-8))
move("leg_right","skirt_back",(xx>772)&(xx<840)&(yy>=318)&(yy<412)&(r<120)&(g<85))
move("leg_right","skirt_front",polygon([(814,258),(854,252),(890,265),(930,300),(944,345),(939,397),
    (914,374),(885,343),(853,311),(820,288)]) &(r<157)&(g<119)&(b>g-13))
move("leg_right","skirt_lace",polygon([(815,268),(850,276),(878,292),(906,316),(925,344),(947,382),
    (939,393),(918,373),(896,350),(866,328),(839,313),(815,294)]) &(r>139)&(g>102)&(b>g-19)&(r-b<40))
move("leg_left","skirt_lace",polygon([(656,291),(677,265),(697,249),(718,237),(749,252),(774,275),
    (768,293),(747,286),(726,272),(702,276),(684,294),(661,331)]) &(r>134)&(g>103)&(b>g-22)&(r-b<32))
move("hair_back","hair_front",(xx>1107)&(yy<211))
move("hair_back","torso",(yy>197)&(xx<1064)&(r>208)&(b<r-16)&(g>b+3))
move("hair_bow","hair_back",(yy>194)&(r>144)&(g>91))
# Repair the projection of the white binding so it has a cloth-colored
# backing, instead of stealing pale islands from the adjacent leg.
move("skirt_back","leg_right",(xx>826)&(xx<955)&(yy>276)&(yy<406)&(r>152)&(g>94)&(r-b>24))
move("skirt_back","leg_left",(xx>648)&(xx<769)&(yy>273)&(yy<372)&(r>158)&(g>105)&(r-b>22))
# The deep burgundy rear lining occupies the inter-leg wedge and left turnback.
# Most of V1's pale/black spots came from unrelated front folds copied here.
rear_visible=polygon([(755,391),(767,352),(776,321),(787,316),(799,333),(809,359),
                     (822,379),(841,410),(813,421),(771,420)]) | (xx<659)
front_hem=(xx>657)&(yy<395)&~rear_visible
lace_color=(r>125)&(g>83)&(b>g-15)&(r-b<43)
move("skirt_back","skirt_lace",front_hem&lace_color)
move("skirt_back","skirt_front",front_hem)
move("skirt_back","skirt_edge",(xx>949)&(yy>347))
move("skirt_front","leg_right",polygon([(802,283),(839,293),(874,317),(913,339),(933,371),
    (928,389),(903,365),(863,340),(829,319),(811,312)])&(r>128)&(g<137)&(r-b>36))
move("gun","hand_near",polygon([(1159,280),(1171,282),(1184,293),(1204,291),(1207,306),(1185,313),
    (1176,310),(1167,302),(1159,296)]) & (r>215)&(g>156)&(b>133)&(r-b>15))
move("gun","torso",(xx<1064)&(yy>267))



def nearest(mask):
    return ndi.distance_transform_edt(~mask,return_distances=False,return_indices=True)

# Estimate the reference's green screen locally to avoid a magenta fringe when
# unpremultiplying a partially covered pixel. Keep unaffected source interiors.
bgseed=(excess>205)&~ndi.binary_dilation((a>175),iterations=3)
key_ix=nearest(bgseed)
observed_bg=ndi.gaussian_filter(rgb[tuple(key_ix)],(2.0,2.0,0))
solid=subject & (excess<=5) & (a>245)
min_indices=nearest(solid)
native_rgb=rgb[tuple(min_indices)]
green=np.array([-0.5,1.0,-0.5],np.float32)
expected_bg=observed_bg@green
expected_fg=native_rgb@green
observed=rgb@green
covered=np.clip((expected_bg-observed)/np.maximum(expected_bg-expected_fg,20.0),0,1)
covered[solid]=1.0
covered[~subject]=0.0
covered[covered<.045]=0.0
# Semi-transparent olive ghosts around the prop are keyed spill from source,
# distinct from the opaque hand, strap and dark prop shadows.
ghost_box=polygon([(1047,283),(1105,285),(1149,283),(1195,296),(1204,340),(1061,345)])
ghost=(excess>58)&ghost_box
covered[ghost]*=np.clip((115-excess[ghost])/57,0,1)
covered[olive & olive_area]*=np.clip((r-g+16)[olive & olive_area]/32,0,1)
matte=np.round(covered*255).astype(np.uint8)
active=matte>0
owner[~active]=-1
structure=np.ones((3,3),np.uint8)
# Specks disconnected from the skin's primary region inherit the closest
# actual neighbor so they cannot be lifted as stray fragments during posing.
for name in ("arm_near","leg_left","leg_right"):
    n=ix[name]
    lab,_=ndi.label((owner==n)&(matte>45),structure=structure)
    pop=np.bincount(lab.ravel())
    small=(lab!=0)&(pop[lab]<26)
    if name=="arm_near":
        near_foreign=small&(xx>1075)&(xx<1156)&(yy>228)&(yy<311)&(excess<36)
        owner[near_foreign]=ix["gun"]
        small&=~near_foreign
    outside=nearest((owner>=0)&(owner!=n)&(matte>45))
    owner[small] = owner[tuple(i[small] for i in outside)]
# Remove genuine green spill and olive leftovers that are not attached to
# either the full weapon or the independently masked holding hand.
gun_i=ix["gun"]
gun_region=owner==gun_i
parts,_=ndi.label(gun_region&(matte>28),structure=structure)
part_sizes=np.bincount(parts.ravel())
faint_floating=gun_region&(parts!=0)&(part_sizes[parts]<120)&olive_area&(
    ((excess>15)&(r<198)) | (((g-b)>14)&(r<172)))
matte[faint_floating]=0
active[faint_floating]=False
owner[faint_floating]=-1
# Decode the foreground estimate and use adjacent same-material color through
# the lowest-alpha fringe instead of amplifying noisy red/blue residuals.
estimate=np.clip((rgb-observed_bg*(1-covered[...,None]))/np.maximum(covered[...,None],.04),0,255)
mix=np.clip((covered-.25)/.65,0,1)
mix=np.maximum(.20,mix)
clean_rgb=np.clip(np.round(estimate*mix[...,None]+native_rgb*(1.0-mix[...,None])),0,255).astype(np.uint8)
clean_rgb[solid]=rgb[solid]
# Denoise low-alpha outliers: do not color-key the saturated pink prop itself.
corrected=(matte>0)&(matte<244)
green_leak=corrected&(clean_rgb[...,1].astype(np.int16)>np.maximum(clean_rgb[...,0],clean_rgb[...,2]).astype(np.int16)+7)
clean_rgb[green_leak]=native_rgb[green_leak].astype(np.uint8)

# A smooth, intentionally drawn occluded silhouette is used for each layer.
def rounded_shape(points):
    points=np.asarray(points,np.float64)
    if len(points)<3:
        return np.zeros((h,w),bool)
    smooth=[]
    for i,p1 in enumerate(points):
        p0,p2,p3=(points[(i+j)%len(points)] for j in (-1,1,2))
        for t in np.arange(8)/8:
            q=.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t)
            smooth.append(tuple(np.round(q).astype(int)))
    return polygon(smooth)

underpaint={
    "skirt_back":[(648,280),(680,233),(746,211),(822,202),(889,226),(920,271),
                  (942,337),(944,386),(921,405),(875,389),(823,408),(798,413),
                  (765,405),(732,374),(687,359),(650,341)],
    "arm_far":[(997,223),(1019,224),(1053,240),(1082,252),(1105,254),(1129,243),(1173,239),
               (1209,241),(1242,243),(1250,254),(1234,270),(1195,273),(1164,263),(1132,261),
               (1111,280),(1087,291),(1058,281),(1035,263),(1008,253)],
    "leg_left":[(665,376),(666,329),(673,284),(685,253),(708,237),(740,236),(766,251),
                (779,278),(776,316),(766,358),(756,399),(726,446),(694,467),(655,431)],
    "leg_right":[(782,340),(788,300),(805,271),(832,260),(860,270),(890,288),(918,320),
                 (936,357),(944,400),(934,424),(902,434),(871,414),(827,391),(803,366)],
    "sock_left":[(508,791),(531,787),(554,797),(562,815),(551,837),(533,847),(511,841),(506,819)],
    "sock_right":[(1075,793),(1100,795),(1125,808),(1132,828),(1118,850),(1097,848),(1079,837)],
    "pelvis":[(711,247),(735,229),(774,217),(813,219),(848,234),(872,257),(853,285),
              (831,307),(809,326),(798,341),(777,344),(765,321),(741,298),(719,276)],
    "torso":[(902,227),(940,196),(971,184),(1019,185),(1064,196),(1092,226),
             (1083,268),(1063,299),(1047,338),(1002,354),(958,346),(926,323),(903,283)],
    "neck":[(1035,183),(1042,169),(1060,161),(1075,168),(1082,185),(1087,206),
            (1085,224),(1064,231),(1043,225),(1032,212)],
    "hair_back":[(948,171),(950,137),(975,109),(1010,93),(1052,90),(1081,100),
                 (1101,127),(1096,164),(1071,190),(1051,207),(1023,213),(997,207),(969,203),(951,191)],
    "gun":[(1065,322),(1068,279),(1086,243),(1113,219),(1150,212),(1191,214),
           (1236,223),(1267,239),(1261,253),(1243,268),(1214,278),(1205,303),(1198,312),
           (1183,279),(1169,266),(1141,273),(1115,288),(1091,317),(1080,333)],
    "face":[(1037,155),(1049,133),(1073,120),(1102,124),(1129,140),(1140,167),
            (1130,195),(1117,214),(1122,222),(1114,233),(1097,246),(1082,233),
            (1061,212),(1046,186)],
    "hair_front":[(1024,111),(1051,85),(1080,82),(1115,94),(1142,124),(1152,161),
                  (1138,189),(1122,203),(1104,183),(1094,198),(1086,219),(1071,195),
                  (1077,167),(1052,162),(1028,146)],
    "skirt_lace":[(654,331),(662,280),(694,242),(725,223),(764,236),(798,254),(822,261),
                  (852,271),(879,291),(905,316),(922,344),(939,379),(923,383),(895,358),
                  (862,338),(831,325),(802,301),(769,291),(734,269),(691,284),(668,312)],
    "skirt_front":[(638,270),(675,224),(717,194),(773,178),(826,179),(880,189),(915,215),(942,247),
                   (939,296),(951,341),(963,381),(959,413),(938,391),(906,345),(876,315),
                   (841,293),(802,268),(769,253),(723,242),(678,285),(649,330),(632,321)],
    "skirt_edge":[(878,202),(901,216),(920,247),(937,283),(953,328),(968,371),
                  (957,376),(941,356),(919,318),(902,278),(889,247)],
    "arm_near":[(1009,235),(1021,214),(1037,196),(1059,194),(1078,205),(1098,226),
                (1114,247),(1131,272),(1145,290),(1154,297),(1165,278),(1173,276),(1185,276),
                (1188,291),(1184,312),(1171,341),(1159,357),(1139,354),(1120,342),(1095,320),
                (1071,294),(1051,275),(1036,276),(1025,267)],
    "hand_far":[(1223,271),(1236,254),(1247,244),(1256,246),(1265,260),(1261,275),(1245,286),(1230,290),(1221,284)],
    "hand_near":[(1159,276),(1172,258),(1194,256),(1206,260),(1209,273),(1206,293),
                 (1192,307),(1178,306),(1167,289)],
}
under_radius={
    "skirt_back":4,"arm_far":0,"leg_left":16,"leg_right":16,"sock_left":8,"sock_right":8,
    "pelvis":10,"torso":12,"neck":7,"hair_back":8,"gun":3,"face":10,"hair_front":6,
    "skirt_lace":8,"skirt_front":7,"skirt_edge":3,"arm_near":10,"hand_near":2,"hand_far":2,
}

def gaussian_paint(visible,rgba,part,xy):
    """Extend the correct material class and average at the source join."""
    y0,x0=xy
    R,G,B=rgba[...,:3].astype(np.int16).transpose(2,0,1)
    source_good=visible & (rgba[...,3]>240)
    delta=R-B
    if part in {"leg_left","leg_right","arm_near","hand_near","hand_far","face","neck"}:
        seed=source_good&(R>151)&(G>77)&(delta>13)&(R-G>12)
    elif part in {"skirt_back","skirt_front","pelvis"}:
        seed=source_good&(R-G>11)&(delta>2)
        if part=="skirt_back":
            seed&=(R<116)&(G<73)
    elif part in {"hair_back","hair_front"}:
        seed=source_good&(R>82)&(G>39)&(B>G-13)&(delta<53)
    elif part.startswith("sock") or part in {"skirt_lace","skirt_edge"}:
        seed=source_good&(R>125)&(G>91)&(B>88)&(delta<55)
    else:
        seed=source_good
    eroded=ndi.binary_erosion(seed,iterations=2)
    if eroded.any():
        seed=eroded
    fallback=seed if seed.any() else source_good
    if not fallback.any():
        fallback=visible
    if not fallback.any():
        return np.broadcast_to(np.array([188,123,118],np.float32),rgba[...,:3].shape).copy()
    idx=nearest(fallback)
    paint=rgba[idx[0],idx[1],:3].astype(np.float32)
    blend=ndi.gaussian_filter(paint,(4.0,4.0,0))
    distance=ndi.distance_transform_edt(~visible)
    t=np.clip(distance/13,0,.92)[...,None]
    return paint*(1-t)+blend*t

def smoothstep(a,b,v):
    t=np.clip((v-a)/(b-a),0.0,1.0)
    return t*t*(3.0-2.0*t)

def painted_volume(part,xy,shape):
    """Draw uninterrupted shade in the unsourced overlap, without borrowing
    an adjacent layer's pixels."""
    y,x=np.indices(shape)
    y=y+xy[0]
    x=x+xy[1]
    if part=="arm_far":
        mid=238+47*np.exp(-((x-1099)/72)**2)-.03*(x-1050)
        d=np.clip((y-mid)/20,-1.0,1.0)
        light=(1.0-d*d)*.78+.17*np.exp(-((x-1084)/100)**2)
        dark=.32*smoothstep(1060,1265,x)
        return np.stack((175+38*light-19*dark,111+31*light-16*dark,107+28*light-12*dark),axis=-1)
    if part=="neck":
        q=smoothstep(1026,1091,x)+.25*smoothstep(168,230,y)
        mag=np.exp(-((x-1073)/27)**2-((y-197)/40)**2)
        return np.stack((223+29*mag-10*q,153+43*mag-15*q,148+34*mag-11*q),axis=-1)
    if part=="skirt_back":
        angle=np.arctan2((x-799)*.93,np.maximum(y-174,1))
        pleat=np.cos(angle*16+.34*np.sin(angle*6))+.38*np.cos(angle*29)
        light=(.6+.4*smoothstep(195,400,y))*pleat
        fall=smoothstep(219,412,y)
        return np.stack((58+16*light-8*fall,28+8*light-4*fall,36+11*light-3*fall),axis=-1)
    if part in {"leg_left","leg_right"}:
        middle=727 if part=="leg_left" else 839
        roll=np.exp(-((x-middle+6)/52)**2-((y-278)/91)**2)
        fall=smoothstep(241,344,y)
        return np.stack((230+17*roll+4*fall,147+43*roll+16*fall,140+33*roll+17*fall),axis=-1)
    if part=="pelvis":
        line=smoothstep(723,834,x)*.66+smoothstep(225,346,y)*.32
        rib=np.cos((x-738-.34*(y-245))*.124)+.3*np.sin((x-713)*.16)
        return np.stack((167+23*rib-14*line,121+17*rib-16*line,130+20*rib-13*line),axis=-1)
    return None

# Registered image-2.6 artwork provides completed hair, skirt and hand-held
# prop colors where the attachment hides the original. Backgrounds and nearby
# sprites from the sheets are excluded per semantic donor.
donors={"upper":np.asarray(Image.open(parent/"image26"/"head_arm_legs_parts.png").convert("RGB"),np.float32),
        "skirt":np.asarray(Image.open(parent/"image26"/"garment_parts.png").convert("RGB"),np.float32)}
guide_pins = {
    "hair_back": ("upper",[(947,158),(955,188),(994,197),(1028,202),(1055,185),(1055,122),(1085,114),(1040,91),(998,108)],
                          [(112,163),(124,215),(176,235),(225,243),(263,214),(282,101),(357,102),(253,45),(162,82)]),
    "face": ("upper",[(1067,181),(1107,230),(1112,171),(1086,145)],
                     [(1227,156),(1326,231),(1333,126),(1261,77)]),
    "gun": ("upper",[(1067,321),(1078,253),(1112,241),(1143,233),(1158,261),(1183,257),(1179,189),(1209,308),(1263,226),(1292,236)],
                    [(1048,594),(1066,440),(1100,444),(1153,431),(1214,499),(1250,472),(1252,349),(1305,583),(1420,420),(1474,438)]),
    "skirt_back": ("skirt",[(625,286),(766,185),(881,208),(949,399),(680,360)],
                           [(802,328),(1074,58),(1362,122),(1477,387),(887,347)]),
    "skirt_front": ("skirt",[(645,280),(708,216),(797,191),(882,206),(927,290),(958,392)],
                            [(55,276),(166,154),(340,69),(528,100),(639,252),(730,421)]),
    "skirt_edge": ("skirt",[(887,217),(917,274),(938,321),(958,369)],
                           [(1086,507),(1164,595),(1235,720),(1279,910)]),
}
def donor_at(part,xy,shape):
    if part not in guide_pins:
        return None,None
    imagekey,anchors,uvs=guide_pins[part]
    image=donors[imagekey]
    y,x=np.indices(shape)
    grid=np.column_stack(((x+xy[1]).ravel(),(y+xy[0]).ravel()))
    tx=RBFInterpolator(np.array(anchors,dtype=float),np.array(uvs,dtype=float),kernel="thin_plate_spline", smoothing=20.0)
    uv=tx(grid).reshape((*shape,2))
    rgb=np.stack([ndi.map_coordinates(image[...,k],uv[...,::-1].transpose(2,0,1),
                     order=1,mode="constant",cval=245) for k in range(3)],axis=-1)
    R,G,B=rgb.transpose(2,0,1)
    if part=="hair_back":
        low=(uv[...,0]>73)&(uv[...,0]<455)&(uv[...,1]>15)&(uv[...,1]<297)
        eligible=low & (R>G+5) & (R>B+2)
        rgb=rgb*np.array([.92,.86,.88])+np.array([9.,8.,9.])
    elif part=="face":
        eligible=(uv[...,0]>1168)&(uv[...,0]<1347)&(uv[...,1]>51)&(uv[...,1]<266)&(R>199)&(R-G>14)&(R-B>13)
        rgb=rgb*np.array([.98,.94,.95])+np.array([3.,12.,7.])
    elif part=="gun":
        eligible=(uv[...,0]>1030)&(uv[...,0]<1485)&(uv[...,1]>330)&(uv[...,1]<629)
        eligible&=((R>G+9)|(R<102)|(B<G-6)) & (R<250)
    else:
        if part=="skirt_back":
            eligible=(uv[...,0]>789)&(uv[...,1]<450)&(R>G+36)&(R>B+25)&(G<85)&(B<115)
            rgb=rgb*np.array([.49,.56,.57])+np.array([3.,5.,7.])
        elif part=="skirt_front":
            eligible=(uv[...,0]<746)&(uv[...,1]<454)&(R>G+22)&(R>B+13)
        else:
            eligible=(uv[...,0]>1060)&(uv[...,1]>504)&(R>G+12)&(R>B+4)
    return rgb,eligible

# Pixel-perfect internal layer matte, with single-pixel coverage where the
# reference pixels below an independently moving overlay remain fully covered.
opaquergn=(matte==255)
opacity_ok=ndi.binary_erosion(opaquergn,iterations=1)
out_manifest=[]
rest=Image.new("RGBA",(w,h))
all_visible=(owner>=0)&active
face_index=ix["face"]
warped_features={}
for part,tracekey in (("eye","eye"),("brow","brow"),("mouth","mouth")):
    mask=polygon(traced[source_trace[tracekey]]["visible"]) & (owner==face_index)&(matte>246)
    mask=ndi.binary_closing(mask)&(owner==face_index)&(matte>246)
    warped_features[part]=mask
union_features=np.logical_or.reduce(list(warped_features.values()))
def light_edge_paint(img,mask,visible):
    # Extend RGB beyond the alpha edge for filtered Blender and Cubism renders.
    # Premultiplication treats this padding as transparent but avoids a black rim.
    if not mask.any():
        return
    xy=nearest(mask)
    dist=ndi.distance_transform_edt(~mask)
    outside=(~mask)&(dist<4.01)
    idx=np.nonzero(outside)
    img[idx[0],idx[1],:3]=img[xy[0][idx],xy[1][idx],:3]

def smooth_shell_coverage(hidden, visible, cover):
    # A one-pixel optically soft outer edge only affects new paint.
    if not hidden.any():
        return np.zeros(hidden.shape,np.uint8)
    edge=(~visible)&hidden&~ndi.binary_erosion(visible|hidden,iterations=1)
    result=hidden.astype(np.uint8)*255
    signed=ndi.gaussian_filter(hidden.astype(np.float32),.65)
    result[edge]=np.maximum(75,np.round(255*signed[edge])).astype(np.uint8)
    result[~cover]=0
    return result

def update_arm_far(visible,hidden):
    # This art is mostly behind the body/prop. A continuous bent skin card
    # occupies the solid source coverage and intact narrow cuff connection.
    domain=polygon([(991,217),(1051,222),(1083,245),(1110,249),(1169,244),(1255,239),
                    (1257,268),(1210,288),(1173,297),(1121,299),(1077,291),(1047,270),(999,257)])
    allowed=opacity_ok & (owner>ix["arm_far"]) & domain
    candidate=hidden.copy()
    closed=ndi.binary_closing(candidate,iterations=5)
    result=(candidate|closed)&allowed
    result &= ~((xx>=1110)&(xx<=1118)&(yy>260)&(yy<280))
    return result

for depth,part in enumerate(order):
    descriptor=layers[depth]
    feature=part in warped_features
    visible=warped_features[part] if feature else owner==depth
    should_cover=opacity_ok&(owner>depth)
    # A protected seam can extend only under a fully opaque higher piece.
    hidden = rounded_shape(underpaint.get(part,[])) & should_cover
    radius=under_radius.get(part,0)
    if radius and visible.any():
        nearby=(ndi.distance_transform_edt(~visible)<=radius)
        if part in {"arm_near","gun","hair_back","skirt_back","skirt_lace","skirt_front"}:
            wider=ndi.binary_dilation(rounded_shape(underpaint[part]),iterations=5)
            nearby &= wider
        hidden|=nearby&should_cover
    if part=="arm_far":
        hidden=update_arm_far(visible,hidden)
    elif part=="gun":
        stock=rounded_shape([(1064,331),(1066,292),(1082,250),(1093,230),(1112,224),(1123,237),(1125,253),
                            (1103,285),(1092,314),(1087,333),(1075,337)])
        receiver=rounded_shape([(1082,227),(1116,213),(1157,210),(1193,210),(1241,216),(1274,230),(1263,253),
                               (1232,261),(1210,269),(1181,269),(1170,277),(1155,268),(1132,262),(1111,265),(1095,252)])
        grip=rounded_shape([(1169,250),(1184,253),(1191,270),(1195,291),(1188,307),(1176,294),(1170,271)])
        clip=rounded_shape([(1199,253),(1214,260),(1221,287),(1234,320),(1226,333),(1210,334),(1201,303)])
        hidden &= stock|receiver|grip|clip
    elif part in {"leg_left","leg_right"}:
        sock=ix["sock_left" if part.endswith("left") else "sock_right"]
        at_seam=(ndi.distance_transform_edt(~visible)<=18)
        hidden|=at_seam&(owner==sock)&opacity_ok
        # Prevent hidden leg art from leaving skin-tone islands at skirt tips.
        if part=="leg_left":
            hidden &= (xx>=648)|(yy>500)
    elif part in {"skirt_back","skirt_lace","neck","hair_back","gun","face","pelvis"}:
        fill=ndi.binary_fill_holes(hidden|visible)&~visible
        hidden|=fill&should_cover
    hidden &= should_cover
    dx=bbox(visible|hidden,4)
    if dx is None:
        raise RuntimeError("No visible or painted content: "+part)
    x0,y0,x1,y1=dx
    sl=np.s_[y0:y1,x0:x1]
    vv=visible[sl]
    hh=hidden[sl]
    rgba=np.zeros((y1-y0,x1-x0,4),np.uint8)
    rgba[vv,:3]=clean_rgb[sl][vv]
    rgba[vv,3]=matte[sl][vv]
    if feature:
        rgba[vv,3]=255
    painted=gaussian_paint(vv,rgba,part,(y0,x0))
    distance=ndi.distance_transform_edt(~vv)
    volume=painted_volume(part,(y0,x0),vv.shape)
    if volume is not None:
        use=smoothstep(2,21,distance)[...,None]
        if part=="arm_far":
            use=np.ones((*vv.shape,1))*0.96
        elif part=="skirt_back":
            use=np.maximum(use,.30)
        painted=painted*(1-use)+volume*use
    guide,legal=donor_at(part,(y0,x0),vv.shape)
    guide_px=0
    if guide is not None and hh.any():
        raw=smoothstep(2.5,16,distance)
        # Color match each donor locally to retain the illustration's shading
        # at the visible/hidden join.
        power=.91 if part in {"hair_back","gun","skirt_back"} else .72
        weight=(raw * ndi.gaussian_filter(legal.astype(float),2.4) * legal * power)
        weight*=hh
        guide_px=int(np.count_nonzero(weight>.03))
        painted=painted*(1-weight[...,None])+guide*weight[...,None]
    rgba[hh,:3]=np.clip(np.round(painted[hh]),0,255).astype(np.uint8)
    rgba[hh,3]=smooth_shell_coverage(hh,vv,should_cover[sl])[hh]
    feature_patch=0
    if part=="face":
        mask=union_features[sl]
        seed=vv & (rgba[...,3]>243) & ~ndi.binary_dilation(mask,iterations=3) & (rgba[...,0]>177)
        if seed.any():
            ni=nearest(seed)
            paint=ndi.gaussian_filter(rgba[ni[0],ni[1],:3].astype(float),(1.3,1.3,0))
            rgba[mask,:3]=np.uint8(np.clip(paint[mask],0,255))
            feature_patch=int(mask.sum())
    light_edge_paint(rgba,rgba[...,3]>0,vv)
    filename=f"{depth+1:02d}_{part}.png"
    png=Image.fromarray(rgba)
    png.save(out/filename)
    rest.alpha_composite(png,dest=(x0,y0))
    solidmask=(rgba[...,3]>100)
    components,num=ndi.label(solidmask,structure=np.ones((3,3),np.uint8))
    sizes=np.bincount(components.ravel())[1:]
    out_manifest.append({k:descriptor[k] for k in ("id","name","group","pivot")} | {
        "order":depth,"file":filename,"bbox":dx,"hidden_fill_px":int(hh.sum()),
        "guide_hidden_px":guide_px,"visible_px":int(vv.sum()),"patch_px":feature_patch,
        "substantial_alpha_components":int((sizes>=30).sum())
    })

manifest={"canvas":[w,h],"order":"back-to-front","source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
          "texture_treatment":"local green-screen matte, same-material fringe color and continuous limb texture",
          "layers":out_manifest}
(out/"layers.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding="utf-8")
reference=Image.fromarray(np.dstack((np.where(active[...,None],clean_rgb,0),matte)))
reference.save(root/"reference_chroma_key.png")
rest.save(root/"layers_composite.png")
rest_pixels=np.asarray(rest).astype(np.int16)
reference_pixels=np.asarray(reference).astype(np.int16)
v1=np.asarray(Image.open(parent/"reference_chroma_key.png").convert("RGBA")).astype(np.int16)
overlap=(reference_pixels[...,3]>0)|(v1[...,3]>0)
rest_change=np.abs(rest_pixels-reference_pixels)[active]
base_change=np.abs(rest_pixels-v1)[overlap]/255
stats={
    "layers":len(out_manifest),"continuous_limbs":["leg_left","leg_right","arm_near","arm_far"],
    "overlap_px":int(sum(row["hidden_fill_px"] for row in out_manifest)),
    "image26_overlap_px":int(sum(row["guide_hidden_px"] for row in out_manifest)),
    "v2_composite_to_v2_matte_mae_0_255":float(rest_change.mean()),
    "v1_to_v2_opacity_iou":float(np.logical_and(v1[...,3]>128,rest_pixels[...,3]>128).sum()/
                               np.logical_or(v1[...,3]>128,rest_pixels[...,3]>128).sum()),
    "dominant_components":{row["id"]:row["substantial_alpha_components"] for row in out_manifest},
}
(root/"raster_check.json").write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding="utf-8")
print(json.dumps(stats,ensure_ascii=False,indent=2))

