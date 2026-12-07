from pathlib import Path
from PIL import Image,ImageDraw
import json,sys
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import cv2
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import distance_transform_edt, binary_fill_holes
data=json.loads((o/"V033_组件投影.json").read_text("utf-8"))["objects"]
base_atlas=np.asarray(Image.open(o/"live2d_reference_atlas_v023.png").convert("RGBA"),np.float32)/255.
factor=3
spec={
    "arm_near":(999.5,202.5,1198.5,365.5),
    "gun":(1054.5,165.5,1301.5,343.5),
    "skirt_bow":(719.5,132.5,940.5,243.5),
}
def coord_grid(box,scale):
    x,y,r,b=box
    yy,xx=np.mgrid[:int((b-y)*scale),:int((r-x)*scale)].astype(np.float32)
    return np.stack((x+(xx+.5)/scale,y+(yy+.5)/scale),axis=-1)
def sample(rgba,p):
    src=rgba.copy()
    src[...,0:3]*=src[...,3:]
    pixels=cv2.remap(src,p[...,0].astype(np.float32),p[...,1].astype(np.float32),
                     cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT)
    pixels[...,0:3]/=np.maximum(pixels[...,3:],1e-7)
    return np.clip(pixels,0,1)
def old_plate(role,grid):
    asset=data[role]
    p=np.asarray([v["screen"][:2] for v in asset["vertices"]])
    coords=np.array([[(u*1024,(1-v)*1024) for u,v in s] for ids,s in asset["faces"]]).reshape(-1,2)
    world=np.array([p[i] for ids,_ in asset["faces"] for i in ids])
    A=np.column_stack((world,np.ones(len(world))))
    M=np.linalg.lstsq(A,coords,rcond=None)[0]
    return sample(base_atlas,grid@M[:2]+M[2]-.5)
def as_image(rgba):
    return Image.fromarray(np.uint8(np.clip(rgba,0,1)*255+.5),"RGBA")
def curve(points):
    start=points[0]
    pts=[start]
    for a,b,c in points[1:]:
        u=np.linspace(0,1,40)[1:,None]
        pts.extend((1-u)**3*np.asarray(start)+3*u*(1-u)**2*np.asarray(a)+3*u*u*(1-u)*np.asarray(b)+u**3*np.asarray(c))
        start=c
    return np.array(pts)

arm_edge=[(1005.2,229.4),
    ((1017,219),(1025,213.1),(1037,210.3)),
    ((1048,208.8),(1059,208.1),(1067.8,211.9)),
    ((1079,217),(1085,228.4),(1090.3,238.7)),
    ((1096,249.8),(1100.3,258),(1108.4,268.6)),
    ((1117.5,279.8),(1127.7,292.2),(1134.6,298.4)),
    ((1139.3,303),(1144.3,307.8),(1148.2,310.1)),
    ((1156,307.5),(1162,299.6),(1165.5,289.2)),
    ((1169,280.8),(1172.4,275.7),(1179,275.6)),
    ((1186.6,275.7),(1190.5,282.5),(1189.1,290)),
    ((1187.8,298.1),(1181.5,307.9),(1178.3,318.2)),
    ((1175.8,330.2),(1169.9,342.9),(1163.0,351.2)),
    ((1159.2,358.2),(1155.5,358.3),(1148.8,356.2)),
    ((1136.8,354.3),(1125.3,343.3),(1116.8,336.4)),
    ((1105.1,326.2),(1094.3,315.4),(1084.8,306.0)),
    ((1074.4,294.8),(1063.2,279.9),(1053.1,268.9)),
    ((1046.0,273.2),(1042.5,280.2),(1033.6,288.5)),
    ((1030.8,291.1),(1027.5,291.6),(1023.6,292.8)),
    ((1023.6,281.5),(1022.0,269.8),(1019.2,262.2)),
    ((1015.3,254.0),(1010.5,251.0),(1008.1,244.2)),
    ((1006.1,239.4),(1004.9,235.5),(1005.2,229.4))
]
def cleaned_arm(grid):
    old=old_plate("arm_near",grid)
    ox,oy=spec["arm_near"][:2]
    n=4
    high=np.zeros((old.shape[0]*n,old.shape[1]*n),np.uint8)
    boundary=np.rint((curve(arm_edge)-np.array([ox,oy]))*factor*n-.5).astype(np.int32)
    cv2.fillPoly(high,[boundary],255)
    mask=cv2.resize(high,(old.shape[1],old.shape[0]),interpolation=cv2.INTER_AREA).astype(np.float32)/255.
    mask=cv2.GaussianBlur(mask,(0,0),.45)
    trusted=(old[...,3]>=.93)&(old[...,0]>.75)&(old[...,1]>.43)
    distances,nearest=distance_transform_edt(~trusted,return_indices=True)
    old_rgb=old[...,:3]
    no_rgb=(old[...,3]<.94)&(mask>0)
    source=old_rgb[nearest[0],nearest[1]]
    strength=np.clip((.94-old[...,3])/.30,0,1)*no_rgb
    # Neutralize retained green/brown source fringes within a fraction of a pixel.
    edge=cv2.erode(mask,np.ones((5,5),np.uint8))
    off_skin=(old_rgb[...,0]<.71)|(old_rgb[...,1]<.36)
    strength=np.maximum(strength,(mask-edge)*off_skin)
    old[...,0:3]=old_rgb*(1-strength[...,None])+source*strength[...,None]
    old[...,3]=mask
    return old

assets={
    "gun":("枪械_重绘完整稿.png",[
    ((94,926),(1065,327)),((188,947),(1082,333)),((206,792),(1090,303)),
    ((220,494),(1088,246)),((399,329),(1118,214)),((446,369),(1131,219)),
    ((491,421),(1147,228)),((663,182),(1171,185)),((700,262),(1179,202)),
    ((826,308),(1205,210)),((1090,278),(1257,209)),((1167,389),(1266,229)),
    ((1315,437),(1296,235)),((1303,477),(1294,241)),((1159,500),(1261,250)),
    ((1039,536),(1242,257)),((895,507),(1217,251)),((899,639),(1224,273)),
    ((920,759),(1225,294)),((994,881),(1233,319)),((907,947),(1215,331)),
    ((650,625),(1173,268)),((718,702),(1190,280)),((695,771),(1189,292)),
    ((666,845),(1180,309)),((578,550),(1157,253)),((486,572),(1142,261)),
    ((279,742),(1105,292)),((249,625),(1103,270)),((280,555),(1106,256)),
    ]),
    "skirt_bow":("腰后蝴蝶结_右下垂带.png",[
    ((38,473),(727,187)),((225,366),(746,177)),((460,304),(780,163)),
    ((626,326),(800,168)),((761,173),(812,151.5)),((847,230),(826,162)),
    ((1054,462),(850,193)),((1072,501),(855,195)),
    ((1001,510),(847,196)),((1244,456),(877,189)),((1505,445),(899,191)),
    ((1720,517),(921,203)),((1770,611),(932,219)),((1670,775),(925,232)),
    ((1543,756),(911,232)),((1452,738),(906,226)),((1335,765),(893,232)),
    ((1218,655),(872,218)),((1115,616),(861,212)),((1072,554),(855,202)),
    ])
}
def registered(role,grid):
    file,landmarks=assets[role]
    raw=np.asarray(Image.open(o/file).convert("RGBA"),np.float32)/255.
    alpha=raw[...,3]
    _,labels,stats,_=cv2.connectedComponentsWithStats(np.uint8(alpha>.16))
    major=labels==(1+int(np.argmax(stats[1:,-1])))
    # Reject disconnected alpha debris while retaining the transparent holes
    # and native antialias of the main silhouette.
    from scipy.ndimage import binary_dilation
    alpha*=binary_dilation(major,iterations=3)
    alpha[:]=np.clip((alpha-.037)/.963,0,1)
    src,dst=np.moveaxis(np.asarray(landmarks,np.float64),1,0)
    bounds=np.asarray(spec[role])
    norm=np.array([bounds[2]-bounds[0],bounds[3]-bounds[1]])
    d=(dst-bounds[:2])/norm
    corners=np.asarray([[-.22,-.25],[1.22,-.25],[1.22,1.25],[-.22,1.25]])
    affine=np.linalg.lstsq(np.column_stack((d,np.ones(len(d)))),src,rcond=None)[0]
    cornsrc=np.column_stack((corners,np.ones(len(corners))))@affine
    warper=RBFInterpolator(np.vstack((d,corners)),np.vstack((src,cornsrc)),smoothing=.0019,kernel="thin_plate_spline")
    fields=warper(((grid-bounds[:2])/norm).reshape(-1,2)).reshape(grid.shape)
    output=sample(raw,fields)
    dx=np.gradient(fields,axis=1)
    dy=np.gradient(fields,axis=0)
    jac=dx[...,0]*dy[...,1]-dx[...,1]*dy[...,0]
    nonpositive=int(((jac<=0)&(output[...,3]>.04)).sum())
    print(role,"alpha warp folds",nonpositive,"of",int((output[...,3]>.04).sum()))
    assert nonpositive==0,role
    if role=="skirt_bow":
        output[...,0:3]*=np.array([.98,.93,.89],np.float32)
    return output

renders=o/"原始单层"
out={}
positions={"gun":(8,8),"arm_near":(8,388),"skirt_bow":(516,8)}
atlas=Image.new("RGBA",(1024,1024))
layout={}
for role,box in spec.items():
    grid=coord_grid(box,factor)
    a=cleaned_arm(grid) if role=="arm_near" else registered(role,grid)
    im=as_image(a)
    im.save(o/f"{role}_v034.png",optimize=True)
    plate=im.resize((round((box[2]-box[0])*2),round((box[3]-box[1])*2)),Image.Resampling.LANCZOS)
    i,j=positions[role]
    atlas.paste(plate,(i,j))
    layout[role]={"screen":box,"tile":[i,j,i+plate.width,j+plate.height]}
    out[role]=(im,box)

# Remove isolated pixels that belonged to the neighboring components, without
# rescaling the original, unaffected pixels in those atlas tiles.
for role,location,erase in (
    ("torso",(516,264),[(1046,296.5),(1062,301),(1064.5,305.3),(1061.6,307),
                        (1045,303.1),(1043,298)]),
    ("hand_far",(736,264),[(1206,263),(1223.5,266.8),(1231,268),
                           (1232.5,271),(1229,277),(1230,285),(1228,303),(1206,303)]),
):
    asset=data[role]
    coords=np.array([[(u*1024,(1-v)*1024) for u,v in f] for ids,f in asset["faces"]]).reshape(-1,2)
    points=np.array([v["screen"][:2] for v in asset["vertices"]])
    world=np.array([points[i] for ids,_ in asset["faces"] for i in ids])
    affine=np.linalg.lstsq(np.column_stack((world,np.ones(len(world)))),coords,rcond=None)[0]
    lo=np.floor(coords.min(0)).astype(int)-2
    hi=np.ceil(coords.max(0)).astype(int)+2
    crop=np.uint8(np.clip(base_atlas[lo[1]:hi[1],lo[0]:hi[0]]*255+.5,0,255))
    boundary=(np.c_[erase,np.ones(len(erase))]@affine)-lo
    size=crop.shape[:2]
    high=np.zeros((size[0]*8,size[1]*8),np.uint8)
    cv2.fillPoly(high,[np.rint(boundary*8-.5).astype(np.int32)],255)
    opacity=cv2.resize(high,(size[1],size[0]),interpolation=cv2.INTER_AREA)/255.
    crop[...,3]=np.uint8(np.rint(crop[...,3]*(1-opacity)))
    atlas.paste(Image.fromarray(crop,"RGBA"),location)
    layout[role]={"tile":[*location,location[0]+size[1],location[1]+size[0]],
                  "source_origin":lo.tolist()}

atlas.save(o/"live2d_parts_atlas_v034.png",optimize=True)
(o/"layout_v034.json").write_text(json.dumps(layout,indent=2),"utf-8")
board=Image.new("RGB",(1152,730),(38,43,49))
dr=ImageDraw.Draw(board)
for n,role in enumerate(("skirt_bow","arm_near","gun")):
    im,box=out[role]
    x0,y0,x1,y1=box
    old=Image.open(renders/f"{role}.png").convert("RGBA").crop((int(x0),int(y0),int(x1),int(y1)))
    for col,content in enumerate((old,im)):
        ed=content.resize((int((x1-x0)*2),int((y1-y0)*2)),Image.Resampling.BICUBIC)
        bg=Image.new("RGBA",ed.size,(67,73,80,255));bg.alpha_composite(ed)
        x=n%2*568+6;y=n//2*376+7
        if n==0:
            y=4
            x=6+col*514
        elif n==1:
            x=6
            y=249
            if col==1:x=570
        else:
            # The arm and gun are also exported independently.
            break
        board.paste(bg,(x,y))
        dr.text((x+4,y+ed.height+7),f"{role} {'V033' if col==0 else 'V034'}",fill="white")
board.crop((0,0,1080,600)).save(o/"腰结与手臂贴图对照.png")
