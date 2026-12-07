from pathlib import Path
from PIL import Image,ImageDraw
p=Path(__file__).resolve().parent/"renders"
keys=("torso","neck","arm_far","arm_near","gun","head_v032_face")
board=Image.new("RGB",(3*464,340*2),(45,48,52))
for i,k in enumerate(keys):
    im=Image.open(p/f"isolate_{k}.png").convert("RGBA").crop((918,130,1150,286)).resize((464,312))
    a=Image.new("RGBA",im.size,(45,48,52,255)); a.alpha_composite(im)
    x=i%3*464; y=i//3*340
    board.paste(a,(x,y))
    ImageDraw.Draw(board).text((x+7,y+317),k,fill="white")
board.save(p.parent/"occlusion_diagnostic.jpg",quality=95)
