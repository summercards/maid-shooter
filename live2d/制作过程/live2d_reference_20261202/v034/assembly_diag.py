from pathlib import Path
from PIL import Image,ImageDraw
o=Path(__file__).resolve().parent
bounds=(963,165,1310,377)
board=Image.new("RGB",(1388,424),(62,65,69))
for x,(d,f) in enumerate((("原始单层",1),("验收实渲",1))):
    a=Image.open(o/d/f"whole_{f:02}.png").convert("RGBA").crop(bounds).resize((694,424))
    bg=Image.new("RGBA",a.size,(57,62,70,255));bg.alpha_composite(a)
    board.paste(bg,(x*694,0))
board.save(o/"装配首帧诊断.jpg",quality=96)
