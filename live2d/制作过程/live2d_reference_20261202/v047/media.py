from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
import os
import subprocess

root = Path(__file__).resolve().parent
renders = root / "实渲"
encoded = root / "V047_近侧手臂比例.mp4"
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

earlier=root.parent/"v046/实渲"

def view(file,box,size):
    fg=Image.open(file).convert("RGBA")
    clean=Image.alpha_composite(Image.new("RGBA",fg.size,(*background,255)),fg).convert("RGB")
    return clean.crop(box).resize(size,Image.Resampling.LANCZOS)

tile=(328,304)
pad=12
sheet=Image.new("RGB",(tile[0]*3+pad*4,725),(24,27,33))
d=ImageDraw.Draw(sheet)
d.text((pad,11),"近侧手臂比例｜V046 与 V047 同帧实渲",font=font(24),fill="white")
for i,(f,box) in enumerate(((137,(486,60,650,212)),(192,(475,46,639,198)),(217,(475,70,639,222)))):
    for j,folder in enumerate((earlier,renders)):
        x=pad+i*(tile[0]+pad)
        y=46+j*337
        d.text((x,y),f"V{46+j:03d} · 第 {f} 帧",font=font(16),fill=(225,231,238))
        sheet.paste(view(folder/f"frame_{f:04d}.png",box,tile),(x,y+25))
sheet.save(root/"V047_手臂前后对照.png")

