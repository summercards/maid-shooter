from pathlib import Path
import json,sys
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
sys.path.insert(0,str(o.parent/"_pydeps"))
import numpy as np
base=json.loads((o/"probe_v032.json").read_text("utf-8"))
new=json.loads((o/"probe_v033.json").read_text("utf-8"))
assert base["mesh_identity"]==new["mesh_identity"]
assert base["atlases"]==new["atlases"]
assert base["muzzle_fx"]==new["muzzle_fx"]
assert base["scene_range"]==new["scene_range"] and base["fps"]==new["fps"]
assert base["bones"]=={k:new["bones"][k] for k in base["bones"]}
assert base["curves"]=={k:new["curves"][k] for k in base["curves"]}
assert len(new["curves"])-len(base["curves"])==8
pairs=[(base["samples"][str(i)],new["samples"][str(i)]) for i in range(49)]
assert all(a["other"]==b["other"] for a,b in pairs)
measure={}
for role in ("fringe","side","bow"):
    offset=[np.linalg.norm(np.asarray(b["roles"][role])[:,:2]-np.asarray(a["roles"][role])[:,:2],axis=1).max()
            for a,b in pairs]
    safe=[v["area"][role] for _,v in pairs]
    assert max(offset[0],offset[44],offset[48])<.0005, (role,offset[0],offset[44],offset[48])
    assert max(offset)>2.2
    measure[role]={"motion_px":round(float(max(offset)),3),"peak_frame":1+int(np.argmax(offset))/4,
                    "area_relative_to_rest":[round(min(a for a,b in safe),4),round(max(b for a,b in safe),4)]}
report={"motions":measure,"fps":new["fps"],"scene_range":new["scene_range"],"subframe_samples":len(pairs),
        "occlusion_clearance":min(v["occlusion"] for _,v in pairs),
        "preserved_curves":len(base["curves"]), "preserved_nonanimated_meshes":len(pairs[0][1]["other"]),
        "flash_key":{k:[(frame,round(v,4)) for frame,scale,v in rows] for k,rows in new["muzzle_fx"].items()}}
(o/"对比验收.json").write_text(json.dumps(report,ensure_ascii=False,indent=2),"utf-8")
print(json.dumps(report,ensure_ascii=False))
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",19)
box=(889,32,1190,290)
baseline=o.parent/"v032"/"renders"
current=o/"renders"
def frame(folder,f,region):
    im=Image.open(folder/f"frame_{f:02d}.png").convert("RGBA").crop(region)
    b=Image.new("RGBA",im.size,(57,61,69,255))
    b.alpha_composite(im)
    return b.convert("RGB")
head_loop=np.asarray(frame(current,1,box),np.int16)-np.asarray(frame(current,13,box),np.int16)
print("Head render loop max difference",int(np.abs(head_loop).max()))
assert np.abs(head_loop).max()<=2
def grid(path,items,columns,region,scale):
    w=round((region[2]-region[0])*scale)
    h=round((region[3]-region[1])*scale)
    bw,bh=w+12,h+41
    board=Image.new("RGB",(bw*columns+12,bh*((len(items)+columns-1)//columns)+12),(25,27,32))
    draw=ImageDraw.Draw(board)
    for i,(label,folder,f) in enumerate(items):
        x,y=(i%columns)*bw+12,(i//columns)*bh+12
        board.paste(frame(folder,f,region).resize((w,h),Image.Resampling.BICUBIC),(x,y))
        draw.text((x,y+h+5),label,font=font,fill=(227,230,234))
    board.save(path,optimize=True)
grid(o/"V033_发束动画前后对照.png",[(f"{label} · 第 {f} 帧",folder,f)
     for label,folder in (("V032",baseline),("V033",current)) for f in (4,6,9)],3,box,1.40)
grid(o/"V033_头部逐帧验收.png",[(f"第 {f:02d} 帧",current,f) for f in range(1,14)],4,box,1.19)
preview_box=(862,31,1385,370)
webp=[frame(current,f,preview_box).resize((680,441),Image.Resampling.BICUBIC) for f in range(1,13)]
duration=[round(1000*(i+1)/new["fps"])-round(1000*i/new["fps"]) for i in range(len(webp))]
webp[0].save(o/"V033_发束开枪循环.webp",save_all=True,append_images=webp[1:],duration=duration,
             loop=0,quality=94,method=5)
