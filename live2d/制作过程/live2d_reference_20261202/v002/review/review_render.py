from PIL import Image, ImageDraw, ImageFont
from pathlib import Path
import sys

out=Path(__file__).parent
first,second=[Path(p) for p in sys.argv[1:3]]
label_a,label_b=("REST","POSE") if len(sys.argv)<5 else sys.argv[3:5]
images=[Image.open(path).convert("RGBA") for path in (first,second)]
if images[0].size != images[1].size:
    raise SystemExit(f"Render sizes differ: {images[0].size} / {images[1].size}")
full=images[0].size
if full!=(1672,941):
    raise SystemExit(f"Expected source coordinates 1672×941, got {full}")
targets = [
    ("head_and_arm",(912,68,1309,373),"nape and hands"),
    ("skirt_and_lining",(610,132,985,436),"skirt and lining"),
    ("left_shoe",(481,778,608,904),"screen-left shoe"),
    ("right_shoe",(1057,778,1177,913),"screen-right shoe"),
]
font=ImageFont.load_default(size=18)
for slug,box,title in targets:
    scale=3 if "shoe" in slug else 2
    w=(box[2]-box[0])*scale
    h=(box[3]-box[1])*scale
    panel=Image.new("RGB",(2*w+28,h+66),"#2a3038")
    draw=ImageDraw.Draw(panel)
    draw.text((12,8),title,fill="white",font=font)
    for idx,(image,label) in enumerate(zip(images,(label_a,label_b))):
        crop=image.crop(box).resize((w,h),Image.Resampling.LANCZOS)
        x=8+idx*(w+12)
        draw.text((x,32),label,fill="#dbe2ed",font=font)
        panel.paste(crop,(x,58),crop)
    panel.save(out/f"{label_a.lower()}_{label_b.lower()}_{slug}.png")
