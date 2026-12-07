"""Source-matched two dimensional puppet texture extraction."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).parent / "_pydeps"))
from PIL import Image, ImageFilter, ImageDraw
import numpy as np
from scipy import ndimage as ndi
import json, hashlib

source = Path(sys.argv[1])
root = Path(__file__).parent
out = root / "layers"
out.mkdir(exist_ok=True)
im = Image.open(source).convert("RGB")
w, h = im.size
rgb = np.asarray(im, dtype=np.float32)
r, g, b = rgb.transpose(2, 0, 1)
# Preserve the exact subject pixels, with a soft and decontaminated chroma fringe.
excess = g - np.maximum(r, b)
value = np.clip((218.0 - excess) / 221.0, 0, 1)
major = (excess < 68)
main_cluster, count = ndi.label(major, structure=np.ones((3, 3), dtype=bool))
areas = np.bincount(main_cluster.ravel())
areas[0] = 0
# Several fine locks and trailing strands may be disjoint at 1:1.
active = (areas[main_cluster] >= 16) & (main_cluster != 0)
valid = ndi.binary_dilation(active, iterations=3)
valid[:, :489] = False
valid[:, 1299:] = False
valid[:71] = False
valid[900:] = False
value *= valid
key = np.full_like(rgb, (8, 239, 6))
divisor = np.maximum(value, .02)[..., None]
fg = np.round(np.clip((rgb-key*(1-value[...,None]))/divisor, 0, 255)).astype(np.uint8)
a = np.round(value * 255).astype(np.uint8)
subject = a > 0
layers = []
def add(id, name, group, pivot, visible, hidden, *, feature=False, color_filter=None):
    layers.append(dict(id=id,name=name,group=group,pivot=pivot,visible=visible,hidden=hidden,
                       feature=feature,color_filter=color_filter))

# Back-to-front draw order. All coordinates refer to the green-screen source canvas.
add("skirt_back","裙摆｜后侧内衬","裙摆",(800,250),
    [(622,245),(824,224),(888,234),(961,318),(982,426),(617,426)],
    [(625,255),(671,218),(852,215),(920,245),(967,340),(962,413),(930,414),(866,393),(804,414),(746,408),(684,382),(630,361)])
add("arm_upper_far","手臂｜远侧上臂","手臂",(1005,238),
    [(1023,266),(1059,267),(1082,292),(1094,312),(1078,326),(1044,324),(1034,309)],
    [(993,220),(1040,220),(1073,262),(1122,282),(1125,302),(1090,320),(1048,312),(1020,287)])
add("arm_fore_far","手臂｜远侧前臂","手臂",(1116,302),
    [(1062,303),(1095,303),(1119,289),(1154,292),(1178,300),(1199,288),(1210,283),(1248,265),(1246,278),(1226,296),(1194,315),(1155,325),(1091,326),(1062,323)],
    [(1092,295),(1116,283),(1160,281),(1200,269),(1248,255),(1250,277),(1220,298),(1160,320),(1113,320),(1090,315)])
add("calf_left","腿部｜画面左小腿","腿部",(665,539),
    [(612,530),(643,520),(704,545),(658,650),(623,695),(544,669),(558,599)],
    [(625,548),(635,516),(660,503),(685,509),(706,529),(696,566),(621,572)])
add("calf_right","腿部｜画面右小腿","腿部",(956,540),
    [(916,550),(910,531),(965,515),(996,526),(1052,590),(1086,680),(1008,706),(972,667)],
    [(913,549),(903,507),(933,495),(963,503),(987,522),(1000,555),(951,577),(929,571)])
add("sock_left","腿部｜画面左短袜","腿部",(539,817),
    [(550,650),(566,655),(580,656),(601,662),(617,676),(625,695),(587,790),(582,856),(493,874),(494,821)],
    [(507,801),(548,800),(575,812),(573,850),(507,853)])
add("sock_right","腿部｜画面右短袜","腿部",(1100,826),
    [(989,698),(1007,684),(1029,670),(1052,662),(1069,657),(1072,641),(1155,805),(1159,863),(1055,872)],
    [(1072,808),(1103,804),(1128,812),(1140,838),(1130,860),(1072,855)])
add("shoe_left","腿部｜画面左鞋","腿部",(539,817),
    [(493,843),(502,826),(508,815),(524,812),(535,815),(545,822),(554,829),(563,830),(563,814),(562,806),(578,815),(590,821),(602,849),(602,896),(490,898)],
    [(508,813),(516,806),(536,807),(555,819),(575,821),(588,841),(540,856),(503,847)])
add("shoe_right","腿部｜画面右鞋","腿部",(1100,826),
    [(1066,861),(1074,839),(1078,826),(1089,821),(1101,819),(1112,823),(1118,826),(1127,831),(1129,827),(1127,816),(1122,809),(1125,801),(1157,827),(1165,864),(1165,909),(1065,907)],
    [(1074,843),(1080,816),(1096,808),(1115,813),(1137,831),(1149,847),(1134,872),(1083,868)])
add("thigh_left","腿部｜画面左大腿","腿部",(721,290),
    [(652,390),(657,365),(660,347),(665,329),(670,308),(678,294),(684,280),(692,266),(715,239),(765,245),(785,278),(781,322),(775,349),(772,368),(766,393),(758,407),(747,430),(711,517),(704,548),(682,548),(655,545),(620,537),(634,497),(642,465)],
    [(651,370),(663,317),(674,281),(687,252),(710,235),(747,231),(778,250),(793,280),(790,318),(778,361),(762,395),(693,402)])
add("thigh_right","腿部｜画面右大腿","腿部",(842,321),
    [(791,296),(807,267),(834,269),(859,286),(908,311),(930,349),(936,368),(941,384),(951,401),(952,425),(980,489),(997,530),(996,548),(971,550),(942,554),(920,563),(898,521),(833,432),(813,409),(806,391),(795,370),(786,347),(782,327)],
    [(779,340),(774,303),(790,274),(816,258),(851,259),(892,276),(931,321),(950,370),(945,415),(912,434),(863,426),(815,392)])
add("pelvis","臀部｜衣物和连接底片","臀部",(803,289),
    [(726,243),(758,247),(773,259),(786,266),(806,262),(828,267),(814,277),(804,286),(793,298),(787,310),(786,320),(790,327),(789,333),(777,335),(769,331),(764,323),(761,313),(754,306),(739,292),(731,278),(724,268)],
    [(709,263),(722,231),(750,215),(794,211),(845,233),(873,268),(847,285),(822,306),(809,332),(795,350),(771,351),(752,329),(731,302)])
add("torso","身体｜躯干与上衣","身体",(975,265),
    [(883,263),(895,234),(913,219),(923,205),(934,199),(950,192),(961,192),(984,192),(1007,190),(1056,190),(1066,209),(1087,230),(1079,253),(1072,271),(1061,282),(1051,300),(1048,324),(1038,354),(984,357),(955,351),(928,324)],
    [(887,273),(901,225),(922,202),(939,188),(961,185),(987,187),(1013,192),(1040,193),(1072,201),(1091,224),(1088,272),(1059,315),(1045,341),(1011,349),(966,345),(919,328)])
add("neck","身体｜颈部","身体",(1047,211),
    [(1015,179),(1053,162),(1072,164),(1083,171),(1080,191),(1089,211),(1077,223),(1065,220),(1053,210),(1035,209),(1018,207)],
    [(1022,189),(1041,168),(1067,166),(1082,179),(1091,208),(1080,228),(1041,233),(1021,217)])
add("hair_back","头发｜后发与外轮廓","头发",(1032,148),
    [(928,193),(931,113),(970,82),(1012,69),(1104,66),(1143,100),(1160,155),(1161,200),(1152,211),(1144,210),(1119,211),(1085,205),(1068,203),(1053,204),(1037,208),(1027,207),(1010,205),(992,202),(975,203),(947,198)],
    [(940,132),(976,94),(1038,77),(1094,86),(1134,118),(1150,158),(1134,193),(1109,209),(1071,209),(1033,209),(985,203),(950,190)])
add("gun","枪械｜整体枪体与背带","枪械",(1183,273),
    [(1052,263),(1081,232),(1104,221),(1135,209),(1159,205),(1158,170),(1186,173),(1207,198),(1236,197),(1277,199),(1305,228),(1303,245),(1271,254),(1270,285),(1244,340),(1052,341)],
    [(1057,280),(1098,240),(1122,214),(1161,208),(1184,211),(1233,234),(1275,253),(1263,282),(1233,303),(1204,335),(1166,303),(1126,282),(1084,329),(1056,326)])
add("face","脸部｜侧脸与耳朵底片","脸部",(1085,193),
    [(1056,179),(1060,171),(1067,168),(1081,161),(1101,155),(1122,151),(1137,157),(1142,175),(1134,195),(1122,207),(1117,212),(1122,216),(1124,221),(1120,226),(1117,229),(1118,232),(1114,235),(1107,241),(1101,244),(1095,243),(1088,238),(1080,226),(1069,207),(1056,195)],
    [(1048,184),(1054,164),(1067,155),(1085,137),(1115,134),(1137,151),(1144,171),(1136,195),(1124,213),(1124,225),(1110,240),(1096,246),(1077,235),(1055,212)])
add("hair_front","头发｜刘海与侧发束","头发",(1098,120),
    [(1006,137),(1010,109),(1024,84),(1060,70),(1093,72),(1113,86),(1133,112),(1149,131),(1163,170),(1159,195),(1149,215),(1141,210),(1136,217),(1122,212),(1115,204),(1121,195),(1122,179),(1118,167),(1113,170),(1110,173),(1106,178),(1103,180),(1095,179),(1096,192),(1093,198),(1090,200),(1093,207),(1099,212),(1091,211),(1086,207),(1086,217),(1089,228),(1084,224),(1077,215),(1072,201),(1073,190),(1079,174),(1080,161),(1074,166),(1067,170),(1056,170),(1047,165),(1033,157),(1018,152)],
    [(1019,126),(1025,96),(1056,77),(1096,77),(1137,112),(1152,159),(1140,191),(1123,205),(1108,190),(1098,202),(1088,226),(1077,215),(1074,187),(1071,167),(1048,161),(1027,151)])
add("hair_bow","头发｜发饰蝴蝶结","头发",(1008,131),
    [(964,112),(973,108),(987,110),(1004,116),(1018,118),(1030,128),(1042,137),(1050,151),(1048,155),(1038,157),(1029,163),(1022,168),(1016,168),(1012,163),(1008,157),(1005,154),(1000,169),(992,187),(987,197),(983,193),(981,204),(971,206),(968,195),(964,190),(969,179),(971,165),(976,155),(980,148),(988,140),(979,145),(969,148),(963,147),(961,143),(961,137)],
    [(970,112),(1003,111),(1031,123),(1049,145),(1040,166),(1015,171),(1009,160),(993,190),(984,204),(967,203),(968,178)])
add("skirt_front","裙摆｜外层褶裙","裙摆",(802,226),
    [(617,237),(659,222),(701,195),(732,177),(801,178),(861,179),(915,198),(925,225),(942,255),(952,284),(950,315),(944,340),(952,358),(962,386),(976,408),(959,425),(926,407),(904,375),(885,356),(855,337),(822,316),(792,294),(758,277),(722,258),(694,290),(671,330),(654,382),(621,377),(615,338)],
    [(620,279),(660,228),(716,187),(785,178),(852,181),(910,205),(941,251),(944,301),(952,351),(971,404),(950,425),(915,402),(887,362),(839,322),(775,290),(711,270),(674,301),(647,370),(620,354)])
add("skirt_lace","裙摆｜内层荷叶边和包边","裙摆",(802,245),
    [(651,347),(648,339),(651,331),(649,325),(653,312),(651,304),(655,294),(660,285),(669,278),(686,259),(696,244),(705,232),(719,221),(733,226),(744,238),(746,247),(751,247),(762,257),(778,261),(795,260),(803,250),(815,247),(825,251),(838,263),(850,275),(862,268),(874,282),(877,295),(887,299),(889,310),(901,319),(903,332),(914,343),(917,361),(928,371),(939,376),(945,390),(935,387),(924,381),(914,375),(906,364),(898,352),(884,347),(875,345),(866,340),(858,330),(848,325),(841,325),(834,321),(828,320),(823,315),(819,308),(815,305),(812,300),(805,298),(800,294),(796,296),(789,295),(782,290),(777,283),(772,279),(768,279),(764,276),(759,279),(751,276),(746,273),(740,270),(733,261),(730,257),(726,256),(720,257),(718,263),(713,270),(707,273),(701,271),(697,267),(693,273),(686,281),(680,291),(672,302),(666,313),(661,329),(657,342)],
    [(649,329),(656,278),(698,232),(728,220),(768,248),(813,254),(842,267),(883,294),(916,329),(944,383),(926,398),(903,374),(875,355),(842,335),(797,316),(755,293),(715,265),(679,300),(661,348)],
    color_filter="lace")
add("skirt_edge","裙摆｜右侧白色滚边","裙摆",(889,218),
    [(873,206),(887,209),(894,218),(901,232),(909,247),(913,260),(923,272),(926,288),(937,308),(941,324),(953,344),(957,356),(966,371),(960,381),(949,369),(947,360),(938,350),(935,340),(931,330),(924,324),(923,315),(915,307),(914,299),(905,291),(902,281),(895,276),(894,267),(891,258),(890,248),(882,238),(878,228),(869,215)],
    [(865,207),(893,207),(916,242),(936,290),(957,345),(969,377),(947,378),(922,334),(905,296),(888,258)])
add("skirt_bow","裙摆｜腰后大蝴蝶结","裙摆",(845,192),
    [(726,188),(735,173),(749,167),(769,160),(792,161),(804,154),(810,150),(831,153),(837,158),(833,148),(831,143),(843,139),(866,143),(889,164),(898,184),(917,193),(925,199),(930,212),(928,228),(921,237),(908,234),(904,229),(893,215),(879,200),(864,203),(847,198),(834,195),(820,194),(801,185),(775,177),(743,183),(729,192)],
    [(800,166),(811,149),(837,144),(864,147),(896,176),(917,196),(932,212),(924,235),(904,226),(867,201),(833,194),(804,189)])
add("arm_upper_near","手臂｜近侧上臂","手臂",(1044,234),
    [(1005,228),(1016,218),(1028,211),(1042,207),(1059,208),(1072,212),(1085,220),(1097,231),(1108,247),(1117,262),(1129,274),(1140,290),(1149,298),(1159,317),(1149,331),(1131,343),(1124,347),(1111,339),(1103,329),(1092,317),(1081,306),(1070,293),(1061,282),(1054,271),(1048,275),(1041,282),(1033,291),(1025,293),(1024,275),(1020,262),(1011,251)],
    [(1006,229),(1021,208),(1057,198),(1082,207),(1111,228),(1125,264),(1147,290),(1168,318),(1154,346),(1126,356),(1100,321),(1074,292),(1054,279),(1027,287),(1012,257)])
add("arm_fore_near","手臂｜近侧前臂","手臂",(1147,338),
    [(1117,342),(1123,327),(1132,314),(1145,306),(1151,306),(1160,300),(1166,288),(1175,281),(1183,288),(1187,299),(1185,312),(1178,324),(1171,341),(1166,358),(1147,363),(1129,354)],
    [(1111,347),(1115,327),(1133,310),(1158,287),(1169,273),(1182,276),(1191,291),(1185,315),(1171,344),(1162,361),(1137,360)])
add("hand_far","手臂｜远侧握持手","手臂",(1237,270),
    [(1219,269),(1232,267),(1239,265),(1241,254),(1247,244),(1250,242),(1256,245),(1261,250),(1265,259),(1263,268),(1258,277),(1256,282),(1246,288),(1238,289),(1227,287),(1218,294),(1213,287)],
    [(1212,281),(1219,268),(1233,254),(1249,239),(1261,243),(1269,258),(1264,273),(1254,289),(1227,297),(1215,290)])
add("hand_near","手臂｜近侧握持手和腕带","手臂",(1175,288),
    [(1159,282),(1162,272),(1167,263),(1171,261),(1184,262),(1190,261),(1203,260),(1209,263),(1210,268),(1206,272),(1205,276),(1209,279),(1207,283),(1204,287),(1206,291),(1203,296),(1197,301),(1191,303),(1187,306),(1184,306),(1182,298),(1178,293),(1175,290),(1169,287),(1162,287)],
    [(1157,285),(1163,263),(1177,255),(1204,257),(1213,264),(1212,286),(1206,299),(1193,307),(1187,311),(1178,300),(1164,295)])
add("eye","脸部｜眼睛","脸部",(1107,185),
    [(1097,177),(1101,174),(1108,176),(1114,179),(1119,183),(1118,187),(1115,191),(1113,195),(1109,198),(1103,196),(1100,191),(1098,187)],
    [], feature=True)
add("brow","脸部｜眉毛","脸部",(1110,172),
    [(1104,169),(1109,168),(1113,169),(1117,172),(1118,175),(1114,174),(1109,172),(1104,172)],
    [], feature=True)
add("mouth","脸部｜嘴线","脸部",(1107,230),
    [(1102,228),(1106,227),(1111,229),(1111,232),(1107,234),(1102,232)],
    [], feature=True)

def polygon(points):
    if not points:
        return np.zeros((h,w), dtype=bool)
    mask=Image.new("1",(w,h),0)
    ImageDraw.Draw(mask).polygon(points,fill=1)
    return np.asarray(mask,dtype=bool)

owner = np.full((h,w), -1, dtype=np.int16)
ordinary = [i for i,item in enumerate(layers) if not item["feature"]]
for i in ordinary:
    item=layers[i]
    mask=polygon(item["visible"]) & subject
    if item["color_filter"] == "lace":
        # White cloth shares this band with the dark burgundy folded hem.
        light = (g > 103) & (b > 109) & ((r - b) < 55)
        mask &= ndi.binary_closing(ndi.binary_opening(light,iterations=1),iterations=2)
    if item["id"] == "skirt_front":
        # Broad traced sweep may cross the exposed thighs. Keep only burgundy
        # cloth at that edge; later lace tracing catches the light hem.
        skirt_rim=(r-g>16)&((r<163)|(g<118))&((r-b)>6)
        allowed=np.indices((h,w))[0] < 245
        allowed[:,925:] = False
        owner[mask & (allowed | skirt_rim)] = i
        continue
    owner[mask] = i

# Reassign isolated pixels on the color-traced skirt and thigh boundaries to
# their surrounding patch. Independent motion otherwise pulls those pixels out.
ribbon_region=np.zeros(owner.shape,dtype=bool)
ribbon_region[205:430,616:974]=True
seam_ids={i for i,part in enumerate(layers) if part["group"] in {"裙摆","腿部","臀部"}}
votes=np.zeros(owner.shape,dtype=np.uint8)
voted=owner.copy()
for index in seam_ids:
    support=ndi.convolve((owner==index).astype(np.uint8),np.ones((3,3),dtype=np.uint8),mode="constant")
    choose=support>votes
    voted[choose]=index
    votes[choose]=support[choose]
owner[ribbon_region & (votes>=6) & np.isin(owner,list(seam_ids)) & (a>245)] = voted[ribbon_region & (votes>=6) & np.isin(owner,list(seam_ids)) & (a>245)]
unassigned = (owner < 0) & subject
indices = ndi.distance_transform_edt(owner < 0, return_distances=False, return_indices=True)
owner[unassigned] = owner[tuple(ix[unassigned] for ix in indices)]
# Carve facial marks into independent sprites with independently painted skin under them.
face_idx = next(i for i,item in enumerate(layers) if item["id"] == "face")
feature_masks = {}
for i,item in enumerate(layers):
    if item["feature"]:
        feature_masks[i] = polygon(item["visible"]) & (owner == face_idx) & (a > 242)

def bbox(mask, pad=0):
    ys,xs=np.nonzero(mask)
    if not xs.size:
        return None
    return [max(0,int(xs.min())-pad),max(0,int(ys.min())-pad),
            min(w,int(xs.max())+pad+1),min(h,int(ys.max())+pad+1)]

def local_mask_patch(rgba, visible, hidden, pin, idx, offset):
    # Diffuse matching interior colors into the inferred underlap. Inference is
    # disabled on the originally visible pixels.
    if not hidden.any():
        return
    xo,yo=offset
    part=layers[idx]["id"]
    solid=visible & (rgba[...,3] > 248)
    seed=ndi.binary_erosion(solid,iterations=2)
    if not seed.any():
        seed=solid
    if not seed.any():
        seed=visible
    if seed.any():
        weights, coords=ndi.distance_transform_edt(~seed, return_indices=True)
        painted=rgba[coords[0],coords[1],:3].astype(np.float32)
        pre=ndi.gaussian_filter(painted,sigma=(2.8,2.8,0))
        # Blend the source edge to remove hairline breaks when a hinge opens.
        gain=np.clip(weights/12,0.0,0.68)[...,None]
        painted=painted*(1-gain)+pre*gain
    else:
        # Far upper arm is completely hidden in the source. Derive a soft
        # shaded sleeve/skin continuation from the visible shoulder palette.
        Y,X=np.indices(visible.shape)
        dd=np.clip((Y+yo-229.0)/85.0,0,1)
        light=np.exp(-(((X+xo)-1042)/42)**2-(((Y+yo)-247)/35)**2)
        painted=np.stack([223+20*light-22*dd,154+39*light-12*dd,151+26*light-10*dd],axis=-1)

    if part == "torso":
        Y,X=np.indices(visible.shape)
        nape=(Y+yo<210)&(X+xo>923)&(X+xo<1050)
        visible_skin=solid & (rgba[...,0]>212) & ((rgba[...,0].astype(int)-rgba[...,1])>22)
        if (nape&hidden).any() and visible_skin.any():
            skin_coords=ndi.distance_transform_edt(~visible_skin,return_distances=False,return_indices=True)
            skin=ndi.gaussian_filter(rgba[skin_coords[0],skin_coords[1],:3].astype(np.float32),(2.0,2.0,0))
            painted[nape]=.4*painted[nape]+.6*skin[nape]
    if part.startswith("arm_") and np.count_nonzero(solid) < 125:
        # Strong green reflections in this nearly occluded part are a matte
        # artefact. Keep its source silhouette, repaint only underneath.
        painted=.55*painted + .45*np.array([197,138,131])
    rgba[hidden,:3] = np.clip(np.round(painted[hidden]),0,255).astype(np.uint8)
    rgba[hidden,3] = 255


guides={}
def load_guide(name):
    path=root/"image26"/name
    return np.asarray(Image.open(path).convert("RGB"),np.float32) if path.exists() else None
def guide_add(part,file,source_pins,guide_pins,guide_transform,guide_filter):
    image=load_guide(file)
    if image is None:
        return
    source_pins=np.column_stack((np.asarray(source_pins,dtype=float),np.ones(len(source_pins))))
    uv=np.linalg.lstsq(source_pins,np.asarray(guide_pins,dtype=float),rcond=None)[0]
    guides[part]=(image,uv,np.asarray(guide_transform),guide_filter)
guide_add("face","head_arm_legs_parts.png",
          [(1067,181),(1107,230),(1112,171),(1086,145)],
          [(1227,156),(1326,231),(1333,126),(1261,77)],
          [(1.0,1.0,1.0),(-1.5,3.0,3.0)], "skin")
guide_add("skirt_back","garment_parts.png",
          [(625,286),(766,185),(881,208),(949,399),(680,360)],
          [(802,328),(1074,58),(1362,122),(1477,387),(887,347)],
          [(0.54,0.47,0.50),(8.0,10.0,10.0)], "cloth")

def refine_hidden_with_guide(rgba, visible, hidden, index, offset):
    donor=guides.get(layers[index]["id"])
    if donor is None or not hidden.any():
        return 0
    picture,uv,transform,filter_kind=donor
    yy,xx=np.indices(visible.shape)
    sampled=np.stack((xx+offset[0],yy+offset[1],np.ones_like(xx)),axis=-1)@uv
    coords=sampled[...,::-1].transpose(2,0,1)
    recolor=np.stack([ndi.map_coordinates(picture[...,i], coords, order=1, mode="constant", cval=244)
                      for i in range(3)],axis=-1)
    rr,gg,bb=recolor.transpose(2,0,1)
    if filter_kind == "skin":
        legal=(rr>190)&(rr-gg>17)&(rr-bb>14)&(gg>130)&(sampled[...,0]>1165)
    else:
        legal=(rr-gg>29)&(rr-bb>22)&(rr<219)&(sampled[...,0]>795)&(sampled[...,1]<452)
    if not (hidden & legal).any():
        return 0
    buffered=ndi.gaussian_filter(legal.astype(np.float32),2.7)
    boundary=ndi.distance_transform_edt(~visible)
    blend=np.clip((boundary-3.5)/15.0,0,.66)*buffered*legal
    blend*=hidden
    image=rgba[...,:3].astype(np.float32)
    output=image*(1-blend[...,None])+(recolor*transform[0]+transform[1])*blend[...,None]
    mask=blend>.02
    rgba[mask,:3]=np.clip(np.round(output[mask]),0,255).astype(np.uint8)
    return int(mask.sum())

draw_order=list(range(len(layers)))
lace=next(i for i,item in enumerate(layers) if item["id"]=="skirt_lace")
front=next(i for i,item in enumerate(layers) if item["id"]=="skirt_front")
draw_order[lace],draw_order[front]=draw_order[front],draw_order[lace]
depth=np.array([draw_order.index(i) for i in range(len(layers))])
owner_depth=np.where(owner<0,-1,depth[np.maximum(owner,0)])
opaque = ndi.binary_erosion(a > 251, iterations=1)
face_feature_union=np.logical_or.reduce(tuple(feature_masks.values()))
res = []
canvas = Image.new("RGBA",(w,h))
for rank,i in enumerate(draw_order):
    item=layers[i]
    feature=item["feature"]
    visible=feature_masks[i] if feature else (owner == i)
    explicit=polygon(item["hidden"])
    if feature or item["id"] == "skirt_bow":
        radius=0
    elif item["id"] in ("thigh_left","thigh_right","calf_left","calf_right","arm_upper_near","arm_fore_near"):
        radius=22
    elif item["id"] in ("skirt_lace","skirt_edge","skirt_front","skirt_back","hair_front","hair_back","torso","face","pelvis","gun"):
        radius=12
    else:
        radius=6
    protected=(owner_depth > rank) & opaque
    hidden=explicit & protected
    if radius and visible.any():
        hidden |= (ndi.distance_transform_edt(~visible) <= radius) & protected

    if item["id"] == "thigh_left":
        yy,xx=np.ogrid[:h,:w]
        hidden &= xx >= (647+np.clip((yy-310)/8,0,8))
    box=bbox(visible|hidden,2)
    if not box:
        print("No placed pixels",item["id"])
        continue
    x0,y0,x1,y1=box
    sl=np.s_[y0:y1,x0:x1]
    vv,hh=visible[sl],hidden[sl]
    rgba=np.zeros((y1-y0,x1-x0,4),np.uint8)
    rgba[vv,:3]=fg[sl][vv]
    rgba[vv,3]=a[sl][vv]
    local_mask_patch(rgba,vv,hh,item["pivot"],i,(x0,y0))
    guide_hidden_px=refine_hidden_with_guide(rgba,vv,hh,i,(x0,y0))
    if i == face_idx:
        # Restore the flat skin color underneath eye, brow and mouth, keeping
        # the exact source pixel colors when their own layers sit at rest.
        features = face_feature_union[sl]
        seed = (vv & ~ndi.binary_dilation(features,iterations=3) & (rgba[...,3]>249) &
                (rgba[...,0]>170) & ((rgba[...,0].astype(int)-rgba[...,1])>7))
        if seed.any():
            coords=ndi.distance_transform_edt(~seed,return_distances=False,return_indices=True)
            repaired=ndi.gaussian_filter(rgba[coords[0],coords[1],:3].astype(np.float32),(1.5,1.5,0))
            rgba[features,:3]=np.uint8(np.clip(repaired[features],0,255))
    filename=f'{i+1:02d}_{item["id"]}.png'
    output=Image.fromarray(rgba)
    output.save(out/filename,compress_level=6)
    canvas.alpha_composite(output,dest=(x0,y0))
    res.append({key:item[key] for key in ("id","name","group","pivot")}|{
        "file":filename,"bbox":box,"order":rank,"hidden_fill_px":int(hh.sum()),
        "guide_hidden_px":guide_hidden_px,
        "visible_px":int(vv.sum()),
        "patch_px":int(face_feature_union[sl].sum()) if i==face_idx else 0})
    print(item["id"],box,"visible",int(vv.sum()),"hidden",int(hh.sum()),"image guide",guide_hidden_px)
manifest={"canvas":[w,h],"order":"back-to-front","source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),
          "layers":res}
(out/"layers.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False),encoding="utf-8")
reference=Image.fromarray(np.dstack((np.where(subject[...,None],fg,0),a)))
reference.save(root/"reference_chroma_key.png")
canvas.save(root/"layers_composite.png")
# Render the layering masks independently from the reference color render.
palette=[(238,96,105),(129,183,97),(92,147,231),(210,138,226),(243,184,81),(99,203,208),(169,129,91)]
labeled=np.zeros((h,w,4),np.uint8)
for i,item in enumerate(layers):
    mask=feature_masks.get(i,owner==i)
    labeled[mask,:3]=palette[i%len(palette)]
    labeled[mask,3]=a[mask]
imdebug=Image.fromarray(labeled)
background=Image.new("RGBA",(w,h),(43,42,49,255))
background.alpha_composite(reference)
background.alpha_composite(Image.blend(Image.new("RGBA",(w,h)),imdebug,.35))
background.crop((485,66,1306,906)).save(root/"_partition_preview.png")
keyRGBA=np.asarray(reference).astype(np.int16)
canvasRGBA=np.asarray(canvas).astype(np.int16)
delta=np.abs((keyRGBA-canvasRGBA)[subject])
print("foreground matte pixels",int(subject.sum()),"unassigned fallback",int(unassigned.sum()),
      "composite mean absolute error",float(delta.mean()),"max",int(delta.max()))

