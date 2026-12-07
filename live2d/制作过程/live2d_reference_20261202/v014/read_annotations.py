from pathlib import Path
import sys,json
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
import cv2
import numpy as np
src=root.parent/"v013"
det=cv2.SIFT_create(nfeatures=9000,contrastThreshold=.012)
refs={
 "lace":"4d3ef746-ce5b-4843-8324-62aa0650518f",
 "leg":"6d043758-cdb2-48ea-82b0-20ed292e4efd",
 "tail":"00ef3fab-d24e-4f76-b6e4-1051a682e6b8",
}
anchors={"lace":((44,68),(93,110)),"leg":((81,123),(121,161)),"tail":((10,0),(72,118))}
def im(p):
    return Image.open(p).convert("RGBA")
def cmp(a):
    x=np.asarray(a,dtype=float)
    return det.detectAndCompute(cv2.cvtColor((x[:,:,:3]*(x[:,:,3:]/255)+64*(1-x[:,:,3:]/255)).astype(np.uint8),cv2.COLOR_RGB2GRAY),None)
def find(d,k,p):
    z,h=cmp(im(p))
    m=cv2.BFMatcher().knnMatch(d,h,k=2)
    t=[a for a,b in m if a.distance<.70*b.distance]
    if len(t)<4:return
    xs=np.array([k[q.queryIdx].pt for q in t])
    ys=np.array([z[q.trainIdx].pt for q in t])
    T,v=cv2.estimateAffinePartial2D(xs,ys,method=cv2.RANSAC,ransacReprojThreshold=1.5)
    if T is None:return
    mask=v.ravel()!=0
    err=np.linalg.norm(xs[mask]@T[:,:2].T+T[:,2]-ys[mask],axis=1)
    return {"matrix":T.tolist(),"inliers":int(mask.sum()),"med":float(np.median(err))}
result={}
for tag,ident in refs.items():
    p=Path(f"C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-{ident}.png")
    ref=im(p)
    k,d=cmp(ref)
    trials=[]
    for fn in (src/"final_renders").glob("frame_*.png"):
        filt=src/"final_renders/layers"/f"leg_right_{fn.stem[-2:]}.png" if tag=="leg" else fn
        if not filt.exists():continue
        value=find(d,k,filt)
        if value:
            value["frame"]=int(fn.stem[-2:])
            trials.append(value)
    if trials:
        best=max(trials,key=lambda vv:(vv["inliers"],-vv["med"]))
        T=np.asarray(best["matrix"])
        best["marker_bbox"]=np.round(np.asarray(anchors[tag])@T[:,:2].T+T[:,2],2).tolist()
        result[tag]=best
(root/"annotation_alignment.json").write_text(json.dumps(result,indent=2),encoding="utf8")
print(json.dumps(result))
m=json.loads((src/"source/layers.json").read_text("utf8"))
dic={q["id"]:q for q in m["layers"]}
pieces=[("leg_right",(773,205,970,392)),("skirt_lace",(622,181,979,393)),
        ("skirt_lace_back",(644,195,954,353)),("skirt_front",(615,171,980,435)),("skirt_back",(612,179,973,428))]
board=Image.new("RGB",(5*373,285),"#162433")
d=ImageDraw.Draw(board)
for i,(tag,box) in enumerate(pieces):
    layer=Image.new("RGBA",(1672,941))
    row=dic[tag]
    layer.paste(im(src/"source"/row["file"]),tuple(row["bbox"][:2]))
    piece=layer.crop(box)
    bg=Image.new("RGBA",(368,266),"#465567")
    bg.alpha_composite(piece)
    x=i*373
    board.paste(bg.convert("RGB"),(x,0))
    for c in range(((box[0]+9)//10)*10,box[2],10):
        px=x+(c-box[0])
        d.line((px,0,px,265),fill="#687278")
        d.text((px,3),str(c),fill="white")
    for y in range(((box[1]+9)//10)*10,box[3],10):
        py=y-box[1]
        d.line((x,py,x+365,py),fill="#687278")
        d.text((x+4,py),str(y),fill="white")
    d.text((x+12,268),tag,fill="white")
board.save(root/"matte_mapping_grid.png")
