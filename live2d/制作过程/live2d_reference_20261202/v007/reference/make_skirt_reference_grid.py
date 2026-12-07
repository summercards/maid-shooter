from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).parent
sources=out.parents[1]/"v004"/"reference_review"/"frames"
match=json.loads((out/'rear_reference_matches.json').read_text(encoding='utf8'))
meta=json.loads((out/'clipboard_metadata.json').read_text(encoding='utf-8-sig'))
sc=3
box=(294,72,509,228)
w,h=(box[2]-box[0])*sc,(box[3]-box[1])*sc
sheet=Image.new("RGB",(w*3,(h+30)*2),"#1f2932")
draw=ImageDraw.Draw(sheet)
font=ImageFont.load_default(size=16)
small=ImageFont.load_default(size=11)
for i,i_frame in enumerate((15,19,22,32,39,None)):
    ox,oy=i%3*w,i//3*(h+30)
    draw.text((ox+8,oy+6),f"source f{i_frame}" if i_frame is not None else 'figure 3 registered',fill="white",font=font)
    if i_frame is None:
        src=Image.new("RGB",(864,480),"#06e905")
        label=match[2]
        x,y,u,v=label['source_bbox']
        artwork=Image.open(meta[1]['FullName']).convert("RGB").resize((u-x,v-y),Image.Resampling.LANCZOS)
        src.paste(artwork,(x,y))
    else:
        src=Image.open(sources/f"frame_{i_frame:03d}.png")
    grid=src.crop(box).resize((w,h),Image.Resampling.LANCZOS)
    sheet.paste(grid,(ox,oy+28))
    for x in range(300,510,10):
        xx=ox+(x-box[0])*sc
        draw.line((xx,oy+28,xx,oy+28+h),fill="#5c7784")
        draw.text((xx+1,oy+33),str(x),fill="#fafafa",font=small,stroke_width=1,stroke_fill="#282828")
    for y in range(80,228,10):
        yy=oy+28+(y-box[1])*sc
        draw.line((ox,yy,ox+w,yy),fill="#5c7784")
        draw.text((ox+3,yy+2),str(y),fill="#fafafa",font=small,stroke_width=1,stroke_fill="#282828")
sheet.save(out/'skirt_motion_reference_grid.png')
