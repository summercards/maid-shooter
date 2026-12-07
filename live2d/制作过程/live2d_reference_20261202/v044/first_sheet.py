from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
o=Path(__file__).resolve().parent
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",17)
w,h=350,265
board=Image.new("RGB",(3*(w+9)+9,3*(h+32)+10),(27,32,39))
d=ImageDraw.Draw(board)
for i,f in enumerate((1,38,84,120,160,185,192,205,229)):
    src=Image.open(o/"初步实渲"/f"frame_{f:03d}.png").convert("RGBA").crop((239,8,805,535)).resize((w,h),Image.Resampling.LANCZOS)
    bg=Image.new("RGBA",src.size,(54,58,65,255));bg.alpha_composite(src)
    xy=(9+i%3*(w+9),8+i//3*(h+32))
    board.paste(bg,xy)
    d.text((xy[0]+4,xy[1]+h+4),str(f),font=font,fill="white")
board.save(o/"初步镜头对照.png",optimize=True)
