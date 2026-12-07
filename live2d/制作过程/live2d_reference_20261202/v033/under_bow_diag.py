from pathlib import Path
from PIL import Image,ImageDraw
o=Path(__file__).resolve().parent
art=o.parent/"v032/分层发片"
region=(960,142,1023,210)
zoom=6
reg=(913,58)
c=tuple((v-reg[i%2])*4 for i,v in enumerate(region))
raws=[("back",Image.open(art/"01_back.png").crop(c)),
      ("bow",Image.open(art/"05_bow.png").crop(c)),
      ("F9",Image.open(o/"renders/frame_09.png").crop((960,142,1023,210)))]
board=Image.new("RGB",(3*(region[2]-region[0])*zoom,(region[3]-region[1])*zoom+20))
for i,(name,raw) in enumerate(raws):
    w=(region[2]-region[0])*zoom;h=(region[3]-region[1])*zoom
    src=raw.resize((w,h),Image.Resampling.BICUBIC).convert("RGBA")
    bg=Image.new("RGBA",src.size,(57,61,69,255));bg.alpha_composite(src)
    draw=ImageDraw.Draw(bg,"RGBA")
    for x in range(960,1023,5):
        xx=(x-960)*zoom
        draw.line((xx,0,xx,h),fill=(145,225,163,75));draw.text((xx+1,0),str(x),fill="white")
    for y in range(145,210,5):
        yy=(y-142)*zoom
        draw.line((0,yy,w,yy),fill=(145,225,163,75));draw.text((1,yy+1),str(y),fill="white")
    board.paste(bg,(i*w,0))
    ImageDraw.Draw(board).text((i*w+3,h+3),name,fill="white")
board.save(o/"底发接缝诊断.png")
