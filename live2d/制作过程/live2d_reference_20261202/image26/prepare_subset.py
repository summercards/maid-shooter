from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageChops

directory = Path(__file__).parent
source_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r'C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-dcc84f93-5e9b-4827-82cc-af3f641db8e8.png')
output = Path(sys.argv[2]) if len(sys.argv) > 2 else directory / 'head_arm_legs_reference.png'
source = Image.open(source_path).convert('RGBA')
print(source.size)
if source.size != (1672, 941):
    source = source.resize((1672, 941), Image.Resampling.LANCZOS)
sheet = Image.new('RGB', (1104, 584), '#f4f1ef')
panels = (
    ((933, 58, 1168, 244), (32, 23), [(940, 58), (1167, 58), (1167, 218), (1129, 240), (1101, 243), (1076, 220), (1030, 217), (980, 213), (933, 206)]),
    ((1060, 170, 1308, 365), (30, 304), [(1103, 171), (1307, 171), (1307, 364), (1060, 364), (1060, 230), (1088, 246), (1107, 245), (1117, 217)]),
    ((470, 512, 716, 918), (398, 73), None),
    ((902, 512, 1189, 918), (745, 73), None),
)
for box, dest, polygon in panels:
    crop = source.crop(box)
    if polygon is None:
        sheet.paste(crop, dest, crop.getchannel('A'))
    else:
        clip = Image.new('L', crop.size, 0)
        ox, oy = box[:2]
        ImageDraw.Draw(clip).polygon([(x - ox, y - oy) for x, y in polygon], fill=255)
        sheet.paste(crop, dest, ImageChops.multiply(clip, crop.getchannel('A')))
sheet.save(output)

