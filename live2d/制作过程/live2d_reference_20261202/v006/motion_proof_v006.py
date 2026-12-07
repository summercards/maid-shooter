from pathlib import Path
import sys
sys.path.insert(0,str(Path("../_pydeps").resolve()))
from PIL import Image,ImageDraw,ImageFont

a=Path("../v004/matched/sequence")
b=Path("sequence")
def tile(folder,n,extent,shape):
    p=Image.new("RGBA",shape,"#333b49")
    q=Image.open(folder/f"frame_{n:02}.png").convert("RGBA").crop(extent).resize(shape,Image.Resampling.LANCZOS)
    p.alpha_composite(q)
    return p.convert("RGB")
font=lambda n: ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",n)
board=Image.new("RGB",(1288,1027),"#222936")
h=ImageDraw.Draw(board)
for c,(name,folder) in enumerate((("v005",a),("v006",b))):
    x=22+c*633
    h.text((x,19),name+" · 第 3 帧膝部受力",font=font(24),fill="#f4f6fa")
    board.paste(tile(folder,3,(620,284,1152,718),(610,490)),(x,57))
    for ri,n in enumerate((5,7)):
        y=572+ri*220
        h.text((x,y-13),f"第 {n} 帧 · 右裙与大腿接触",font=font(21),fill="#f4f6fa")
        board.paste(tile(folder,n,(766,186,1009,406),(397,162)),(x,y+22))
        board.paste(tile(folder,n,(900,303,971,415),(122,162)),(x+435,y+22))
board.save("skirt_leg_motion_qa_v006.png",optimize=True)

