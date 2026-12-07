from pathlib import Path
from PIL import Image
import json
import sys

work=Path(__file__).parents[2]
texture_root=Path(sys.argv[1]) if len(sys.argv)>1 else work/"layers"
source=Image.open(work/"reference_chroma_key.png").convert("RGBA")
layers={x["id"]:x for x in json.loads((texture_root/"layers.json").read_text(encoding="utf-8-sig"))["layers"]}
checklist = (
    ("arm_upper_near",(1098,237,1125,273),"blue_magenta",True),
    ("arm_upper_near",(1132,290,1158,306),"olive_dark",True),
    ("arm_upper_near",(1158,283,1180,320),"near_white",False),
    ("gun",(1142,267,1181,343),"light_skin",False),
    ("gun",(1228,251,1260,277),"light_skin",False),
    ("hair_back",(936,191,963,200),"skin_cream",True),
    ("hair_back",(997,201,1060,219),"skin_cream",False),
    ("face",(1094,237,1113,246),"dark",True),
    ("skirt_front",(684,246,732,283),"light_skin",True),
    ("skirt_front",(790,265,825,294),"light_skin",True),
    ("skirt_front",(826,291,950,389),"light_skin",True),
    ("skirt_back",(866,275,967,386),"light_skin",False),
    ("thigh_right",(878,268,925,320),"dark",False),
    ("thigh_right",(790,320,829,395),"dark",False),
    ("sock_left",(517,812,564,831),"dark",True),
    ("sock_right",(1080,819,1128,836),"dark",True),
)
def mismatch_type(kind,rgba):
    r,g,b,a=rgba
    if a < 175: return False
    if kind=="blue_magenta": return r>100 and b>82 and g<105 and b-g>20
    if kind=="olive_dark": return 58<r<190 and g>67 and g>=r*.80 and b<g*.79
    if kind=="near_white": return min(r,g,b)>224 and abs(r-b)<24
    if kind=="skin_cream": return r>=224 and g>=165 and r>g and abs(g-b)<25
    if kind=="light_skin": return r>=205 and r-g>36 and r-b>36 and abs(g-b)<26
    if kind=="dark": return max(r,g,b)<132 and min(r,g,b)<97
    raise ValueError(kind)
for name,region,kind,copied_only in checklist:
    alias = {'arm_upper_near':'arm_near', 'thigh_right':'leg_right'}
    if name not in layers: name = alias.get(name,name)
    if name not in layers: continue
    info=layers[name]
    image=Image.open(texture_root/info["file"]).convert("RGBA")
    x0,y0,x1,y1=info["bbox"]
    a,b,c,d=region
    points=[]
    for x in range(max(x0,a),min(x1,c)):
        for y in range(max(y0,b),min(y1,d)):
            p=image.getpixel((x-x0,y-y0))
            q=source.getpixel((x,y))
            delta=sum(abs(u-v) for u,v in zip(p,q))
            if mismatch_type(kind,p) and (not copied_only or delta<6):
                points.append((x,y,p,delta))
    if points:
        selected=[points[i] for i in ((len(points)-1)//5, (len(points)-1)//2, 4*(len(points)-1)//5)]
        report=[(x,y,p[:3],delta) for x,y,p,delta in selected]
        print(f"{name} {region} {kind}, {len(points)} matching candidates, samples {report}")

