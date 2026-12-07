from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
import os
import subprocess

root = Path(__file__).resolve().parent
renders = root / "实渲"
encoded = root / "V046_背视裙摆与遮挡.mp4"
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
earlier=root.parent/"v045/实渲"

def composite(path):
    fg=Image.open(path).convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA",fg.size,(*background,255)),fg).convert("RGB")

assert ImageChops.difference(composite(earlier/"frame_0001.png"),rendered(1)).getbbox() is None
tile=(576,474)
pad=14
sheet=Image.new("RGB",(tile[0]*2+pad*3,563),(23,26,33))
d=ImageDraw.Draw(sheet)
d.text((pad,12),"同相位对照｜头部、胸腿遮挡、下摆",font=font(25),fill="white")
for i,(label,im) in enumerate((("V045 · 第 228 帧",composite(earlier/"frame_0228.png")),
                               ("V046 · 第 228 帧",rendered(228)))):
    x=pad+i*(tile[0]+pad)
    d.text((x,52),label,font=font(17),fill=font_gray)
    patch=im.crop((354,1,642,238)).resize(tile,Image.Resampling.LANCZOS)
    sheet.paste(patch,(x,80))
sheet.save(root/"V046_正背修正对照.png")

tw,th,gap=342,226,12
sheet=Image.new("RGB",(tw*3+gap*4,611),(23,26,33))
d=ImageDraw.Draw(sheet)
d.text((gap,12),"正背待机｜外裙上褶与右裙摆动",font=font(25),fill="white")
for i,(f,label) in enumerate(((192,"背视到位"),(200,"呼吸抬起"),(205,"上身高位"),
                              (213,"裙摆起势"),(217,"上褶与右侧上扬"),(224,"裙摆回落"))):
    row,col=divmod(i,3)
    x=gap+col*(tw+gap)
    y=55+row*(th+43)
    d.text((x,y),f"第 {f} 帧 · {label}",font=font(16),fill=font_gray)
    patch=rendered(f).crop((364,83,535,196)).resize((tw,th),Image.Resampling.LANCZOS)
    sheet.paste(patch,(x,y+25))
sheet.save(root/"V046_裙摆待机近景.png")
