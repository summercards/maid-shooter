from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
import os
import subprocess

root = Path(__file__).resolve().parent
renders = root / "实渲"
encoded = root / "V045_正背头部与裙摆.mp4"
ffmpeg = "C:/ffmpeg/bin/ffmpeg.exe"
fps = 24
background = (53, 56, 64)
size = (836, 470)
frames = list(range(1, 229))
assert len(list(renders.glob("frame_*.png"))) == len(frames)

def source_frame(f):
    return Image.open(renders / f"frame_{f:04d}.png").convert("RGBA")

def rendered(f):
    source = source_frame(f)
    gray = Image.new("RGBA", source.size, (*background, 255))
    return Image.alpha_composite(gray, source).convert("RGB")

def font(size):
    return ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", size)

assert ImageChops.difference(source_frame(192).convert("RGB"), source_frame(205).convert("RGB")).getbbox()
with subprocess.Popen(
    [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
     "-pixel_format", "rgb24", "-video_size", "836x470", "-framerate", str(fps),
     "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
     "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(encoded)],
    stdin=subprocess.PIPE,
) as ff:
    for frame in frames:
        ff.stdin.write(rendered(frame).tobytes())
    ff.stdin.close()
    assert ff.wait() == 0

font_gray=(215,222,233)
earlier=root.parent/"v044/实渲"
def composite(file):
    fg=Image.open(file).convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA",fg.size,(*background,255)),fg).convert("RGB")
old=composite(earlier/"frame_0228.png")
new=rendered(228)
assert ImageChops.difference(composite(earlier/"frame_0001.png"),rendered(1)).getbbox() is None
w,h,pad=576,472,14
sheet=Image.new("RGB",(pad*3+w*2,560),(23,26,33))
d=ImageDraw.Draw(sheet)
d.text((pad,12),"同一待机相位｜正背的头部、发层与裙摆弧线",font=font(25),fill="white")
for i,(label,im) in enumerate([("V044 · 第 228 帧",old),("V045 · 第 228 帧",new)]):
    x=pad+i*(w+pad)
    d.text((x,54),label,font=font(17),fill=font_gray)
    view=im.crop((357,0,645,236)).resize((w,h),Image.Resampling.LANCZOS)
    sheet.paste(view,(x,81))
sheet.save(root/"V045_正背头部与裙摆对照.png")

box=(376,116,471,183)
w,h,pad=266,188,12
sheet=Image.new("RGB",(w*4+pad*5,504),(23,26,33))
d=ImageDraw.Draw(sheet)
d.text((pad,12),"白衬左上褶｜伏低后上飘，后衬搭口同步",font=font(24),fill="white")
for i,(f,action) in enumerate([(202,"起势"),(210,"预摆"),(214,"上飘中"),(217,"接近最高"),
                                (219,"保留余摆"),(222,"开始回落"),(225,"逐渐收回"),(228,"回到起点")]):
    col,row=i%4,i//4
    x,y=pad+col*(w+pad),50+row*223
    d.text((x,y),f"第 {f} 帧 · {action}",font=font(16),fill=font_gray)
    sheet.paste(rendered(f).crop(box).resize((w,h),Image.Resampling.LANCZOS),(x,y+27))
sheet.save(root/"V045_白衬逐帧近景.png")
