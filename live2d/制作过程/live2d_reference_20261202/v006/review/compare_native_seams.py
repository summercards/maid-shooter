from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
root=here.parents[1]
old=root/'v004'/'matched'/'sequence'
new=root/'v006'/'sequence'
regions=(
    ("Left and central scallops",(617,228,855,368)),
    ("Right hem and torso edge",(813,219,980,419)),
)
frames=(3,5,6,7)
font=ImageFont.load_default(size=17)
for title,box in regions:
    w,h=(box[2]-box[0])*2,(box[3]-box[1])*2
    panel=Image.new("RGB",((w+14)*2,len(frames)*(h+36)+40),"#29313e")
    draw=ImageDraw.Draw(panel)
    draw.text((10,9),title,fill="#eaeef4",font=font)
    for row,frame in enumerate(frames):
        for j,(ver,seq) in enumerate((("V5",old),("V6",new))):
            x,y=7+j*(w+14),35+row*(h+36)
            draw.text((x,y),f"{ver} / Frame {frame:02}",fill="#eff0f3",font=font)
            cut=Image.open(seq/f"frame_{frame:02d}.png").convert("RGBA")
            cut=cut.crop(box).resize((w,h),Image.Resampling.LANCZOS)
            panel.paste(cut,(x,y+27),cut)
    panel.save(here/f"seam_{title.split()[0].lower()}_v5_v6.png")
