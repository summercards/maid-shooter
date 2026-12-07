from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

root = Path(__file__).parent
canvas = Image.new('RGB', (1200, 940), '#f3f0ee')
draw = ImageDraw.Draw(canvas)
font = ImageFont.load_default(size=19)
panels = ((32, 23, 267, 209), (30, 304, 278, 499), (398, 73, 644, 479), (745, 73, 1032, 479))
columns = (52, 330, 610, 884)
background = (243, 240, 238)
source = Image.open(root / 'head_arm_legs_reference.png').convert('RGB')
blender = Image.open(root / 'blender_rest_crops.png').convert('RGB')
for image, title, top in ((source, 'SOURCE', 19), (blender, 'BLENDER', 480)):
    draw.text((20, top), title, fill='#362c35', font=font)
    draw.line(((20,top+29),(1180,top+29)), fill='#ccc5cb')
    for box, x in zip(panels, columns):
        crop = image.crop(box)
        if title == 'SOURCE':
            px = crop.load()
            for y in range(crop.height):
                for u in range(crop.width):
                    r, g, b = px[u, y]
                    if g > 146 and g > 1.68*max(r,b):
                        px[u, y] = background
        y = top + 37 + (406 - crop.height)//2
        canvas.paste(crop, (x,y))
canvas.save(root / 'blender_acceptance_input.png', optimize=True)
