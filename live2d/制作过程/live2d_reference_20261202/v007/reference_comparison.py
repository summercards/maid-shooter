from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw,ImageFont

video=root.parent/"v004/rear_frames"
native=root/"final_renders"
poses=[
    (video/"rear_15.png",(296,63,507,228),"视频 0.625 秒 · 起势"),
    (video/"rear_39.png",(289,78,500,243),"视频 1.625 秒 · 抬摆参考"),
    (native/"frame_01.png",(568,130,990,460),"Blender 第 1 帧 · 原画轮廓"),
    (native/"frame_06.png",(557,140,979,470),"Blender 第 6 帧 · 浅衬到顶"),
]
panel=(388,303)
board=Image.new("RGB",(837,757),"#17202c")
d=ImageDraw.Draw(board)
header=ImageFont.truetype("C:/Windows/Fonts/msyhbd.ttc",27)
font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc",18)
d.text((23,13),"背视视频与固定身体后的裙摆对照",font=header,fill="#f1f4fa")
for i,(file,box,label) in enumerate(poses):
    x,y=23+(i%2)*403,83+(i//2)*337
    shot=Image.open(file).convert("RGBA").crop(box).resize(panel,Image.Resampling.LANCZOS)
    plate=Image.new("RGBA",panel,"#354153")
    plate.alpha_composite(shot)
    board.paste(plate.convert("RGB"),(x,y))
    d.text((x,y-28),label,font=font,fill="#e4eaf3")
board.save(root/"reference_to_render_v007.png",optimize=True)
