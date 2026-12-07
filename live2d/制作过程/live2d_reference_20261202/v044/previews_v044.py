from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageChops
import os
import subprocess

root = Path(__file__).resolve().parent
renders = root / "实渲"
encoded = root / "V044_右后到正背.mp4"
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

width, height, gutter = 440, 247, 14
sheet = Image.new("RGB", (width*3+gutter*4, 626), (23, 26, 33))
d = ImageDraw.Draw(sheet)
d.text((14,12), "镜头左移与背视轮廓｜参考和 Blender 实渲", font=font(24), fill="white")
gray = (201, 208, 221)
for i, (f, ref, label) in enumerate([
    (1,0,"起点"), (137,136,"转视角中段"), (192,191,"正背到位"),
]):
    x = gutter+(width+gutter)*i
    v = Image.open(root/f"frame{ref:03d}.png").convert("RGB")
    sheet.paste(v.resize((width,height), Image.Resampling.LANCZOS),(x,78))
    d.text((x,49), f"参考视频 · {label} · {ref/fps:.2f} 秒", font=font(16), fill=gray)
    sheet.paste(rendered(f).resize((width,height), Image.Resampling.LANCZOS),(x,363))
    d.text((x,334), f"Blender · 第 {f} 帧", font=font(16), fill=gray)
sheet.save(root/"V044_镜头与轮廓对照.png")

detail = Image.new("RGB",(1076,580),(23,26,33))
d = ImageDraw.Draw(detail)
d.text((14,12),"第 7 帧与第 192 帧｜同一待机相位的裙摆与遮挡",font=font(24),fill="white")
for i,(f,label,bbox) in enumerate([
    (7,"右后侧 · 第 7 帧",(298,64,519,265)),
    (192,"正背 · 第 192 帧",(366,57,587,258)),
]):
    x=14+i*531
    d.text((x,52),label,font=font(16),fill=gray)
    detail.paste(rendered(f).crop(bbox).resize((528,480),Image.Resampling.LANCZOS),(x,82))
detail.save(root/"V044_裙摆透视对照.png")
