from pathlib import Path
from PIL import Image, ImageDraw
o=Path(__file__).resolve().parent
board=Image.new("RGB",(1060,660),(30,34,38))
for j,version in enumerate(("v032","v033")):
    for i,f in enumerate((4,6,9)):
        base=o.parent/version/"renders"
        coords={4:(935,105,1046,212),6:(945,91,1056,198),9:(952,96,1063,203)}[f]
        a=Image.open(base/f"frame_{f:02d}.png").convert("RGBA").crop(coords)
        b=Image.new("RGBA",a.size,(53,57,62,255));b.alpha_composite(a)
        x,y=6+i*352,5+j*326
        board.paste(b.resize((344,300),Image.Resampling.BICUBIC),(x,y))
        ImageDraw.Draw(board).text((x+3,y+305),f"{version} F{f}",fill="white")
board.save(o/"缎带局部诊断.png")
