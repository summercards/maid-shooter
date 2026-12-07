from pathlib import Path
from itertools import permutations
from hashlib import sha256
from PIL import Image
import json
o=Path(__file__).resolve().parent
root=o.parents[2]
names=("back","face","fringe","side","bow")
atlasname="live2d_head_atlas_v032.png"
limit=1024
padding=5
screen_x,screen_y=913,58
art={}
for index,name in enumerate(names,1):
    layer=Image.open(o/"分层发片"/f"{index:02}_{name}.png").convert("RGBA")
    box=layer.getbbox()
    art[name]=(layer, (max(0,box[0]-7),max(0,box[1]-7),min(layer.width,box[2]+7),min(layer.height,box[3]+7)))

def contained(inner,outer):
    return all((inner[0]>=outer[0],inner[1]>=outer[1],inner[2]<=outer[2],inner[3]<=outer[3]))

def pack(order,sizes):
    free=[(0,0,limit,limit)]
    result={}
    for name in order:
        w,h=sizes[name]
        choices=[]
        for x,y,r,b in free:
            wx,hy=r-x-w,b-y-h
            if wx>=0 and hy>=0:
                choices.append((min(wx,hy),max(wx,hy),y,x))
        if not choices:
            return
        _,_,y,x=min(choices)
        block=x,y,x+w,y+h
        result[name]=block
        updated=set()
        for l,t,r,b in free:
            if x>=r or y>=b or x+w<=l or y+h<=t:
                updated.add((l,t,r,b));continue
            if x>l: updated.add((l,t,x,b))
            if y>t: updated.add((l,t,r,y))
            if x+w<r: updated.add((x+w,t,r,b))
            if y+h<b: updated.add((l,y+h,r,b))
        free=sorted(f for f in updated if not any(g!=f and contained(f,g) for g in updated))
    return result

for pct in range(100,50,-1):
    sizes={n:(round((c-a)*pct/100)+2*padding,round((d-b)*pct/100)+2*padding)
           for n,(_, (a,b,c,d)) in art.items()}
    layouts=[boxes for order in permutations(names) if (boxes:=pack(order,sizes))]
    if layouts:
        def score(boxes):
            return (max(b for _,_,_,b in boxes.values()),max(r for _,_,r,_ in boxes.values()))
        packed=min(layouts,key=score)
        break
else:
    raise RuntimeError("Unable to fit five plates in the head atlas.")

atlas=Image.new("RGBA",(limit,limit))
manifest={}
for name in names:
    original,box=art[name]
    a,b,c,d=box
    l,t,r,bottom=packed[name]
    l+=padding;t+=padding;r-=padding;bottom-=padding
    assert r>l and bottom>t
    piece=original.crop(box).resize((r-l,bottom-t),Image.Resampling.LANCZOS)
    atlas.paste(piece,(l,t))
    manifest[name]={"tile":[l,t,r,bottom],
                    "screen_box":[screen_x+a/4,screen_y+b/4,screen_x+c/4,screen_y+d/4]}
atlas.save(root/atlasname,optimize=True)
payload={"image":atlasname,"size":limit,"source_scale":pct/100,"gutter_per_tile":padding,
         "art_sha256":sha256((o/"新头部原画.png").read_bytes()).hexdigest(),
         "body_atlas_sha256":sha256((root/"live2d_reference_atlas_v023.png").read_bytes()).hexdigest(),
         "parts":manifest}
(o/"head_atlas_v032_layout.json").write_text(json.dumps(payload,indent=2),"utf-8")
print(json.dumps(payload))
