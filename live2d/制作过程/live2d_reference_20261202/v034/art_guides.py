from pathlib import Path
from PIL import Image,ImageDraw
o=Path(__file__).resolve().parent
for label,name in (("bow","腰后蝴蝶结_重绘原稿.png"),("gun","枪械_重绘原稿.png")):
    im=Image.open(o/name).convert("RGBA")
    print(label,im.size,im.getbbox())
    thumb=im.resize((im.width//2,im.height//2))
    bg=Image.new("RGBA",thumb.size,(64,68,75,255));bg.alpha_composite(thumb)
    dr=ImageDraw.Draw(bg,"RGBA")
    for x in range(0,im.width,100):
        dr.line((x//2,0,x//2,thumb.height),fill=(148,222,160,100));dr.text((x//2+1,2),str(x),fill="white")
    for y in range(0,im.height,100):
        dr.line((0,y//2,thumb.width,y//2),fill=(148,222,160,100));dr.text((1,y//2+1),str(y),fill="white")
    bg.convert("RGB").save(o/f"{label}_源图网格.jpg",quality=96)
source=o.parents[2]/"参考素材/角色原画.png"
box=(989,169,1310,372)
layernames=("arm_near","hand_near","hand_far","torso","gun")
base=Image.new("RGB",(3*642,3*427),(43,48,55))
for i,img in enumerate([Image.open(o/"原始单层"/f"whole_{f:02}.png") for f in (1,3,6,9)]+[Image.open(o/"原始单层"/f"{k}.png") for k in layernames]):
    q=img.convert("RGBA").crop(box).resize((642,406))
    bg=Image.new("RGBA",q.size,(69,72,77,255));bg.alpha_composite(q)
    x=i%3*642;y=i//3*427
    base.paste(bg,(x,y))
    ImageDraw.Draw(base).text((x+4,y+409),f"F{(1,3,6,9)[i]}" if i<4 else layernames[i-4],fill="white")
base.save(o/"ArmGunAssembly.jpg",quality=94)
