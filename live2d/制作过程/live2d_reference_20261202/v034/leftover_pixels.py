from pathlib import Path
from PIL import Image,ImageDraw
o=Path(__file__).resolve().parent
regions=[("torso",(1020,273,1100,329)),("hand_far",(1200,235,1280,291)),("arm_far",(1200,235,1280,291))]
board=Image.new("RGB",(1200,580),(50,54,60))
for j,entry in enumerate(regions):
 k,box=entry
 for i,path in enumerate([o/"原始单层"/f"{k}.png",o/"验收实渲/whole_01.png"]):
    im=Image.open(path).convert("RGBA").crop(box).resize((400,280),Image.Resampling.BICUBIC)
    bg=Image.new("RGBA",im.size,(62,67,75,255));bg.alpha_composite(im)
    dr=ImageDraw.Draw(bg,"RGBA")
    x0,y0,r,b=box
    for x in range(x0,r,5):
        ix=(x-x0)*5
        dr.line((ix,0,ix,bg.height),fill=(142,233,157,80));dr.text((ix+1,1),str(x),fill="white")
    for y in range((y0//5+1)*5,b,5):
        iy=(y-y0)*5
        dr.line((0,iy,bg.width,iy),fill=(142,233,157,80));dr.text((1,iy+1),str(y),fill="white")
    board.paste(bg,(j*400,300*i))
board.save(o/"腋下握持残边检查.jpg",quality=94)
