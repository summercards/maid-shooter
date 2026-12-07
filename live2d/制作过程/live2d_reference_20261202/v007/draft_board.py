from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont
rows=[
("v006",root.parent/"v006/sequence",4),
("v007 draft",root/"draft_renders",4),
]
box=(565,135,988,448)
L,H=339,250
out=Image.new("RGB",(32+4*(L+9),2*(H+30)+25),"#222735")
draw=ImageDraw.Draw(out)
font=ImageFont.load_default(size=18)
for i,(label,base,_) in enumerate(rows):
    for j,n in enumerate((1,5,6,7)):
        frame=Image.open(base/f"frame_{n:02}.png").convert("RGBA")
        plate=Image.new("RGBA",(L,H),"#3a4250")
        plate.alpha_composite(frame.crop(box).resize((L,H),Image.Resampling.LANCZOS))
        x,y=16+j*(L+9),24+i*(H+29)
        out.paste(plate.convert("RGB"),(x,y))
        draw.text((x+7,y+H+3),f"{label}   f{n}",font=font,fill="white")
out.save(root/"draft_pose_plate.png")
