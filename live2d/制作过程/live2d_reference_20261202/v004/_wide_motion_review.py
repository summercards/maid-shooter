from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import sys
p=Path(__file__).parent
src=Path(sys.argv[1]) if len(sys.argv)>1 else p/'sequence'
args=[int(a) for a in sys.argv[2:]] or [1,3,5,7,9,11]
dest=Image.new("RGBA",(1254,320*((len(args)+2)//3)),(45,55,70,255))
draw=ImageDraw.Draw(dest)
font=ImageFont.truetype('C:/Windows/Fonts/consola.ttf',17)
for i,f in enumerate(args):
 im=Image.open(src/f'frame_{f:02d}.png').convert("RGBA")
 x,y=(i%3)*418,(i//3)*320
 view=im.crop((598,124,1000,423))
 dest.alpha_composite(view,(x+8,y+17))
 draw.text((x+8,y+1),f'Frame {f:02d}',fill='white',font=font)
dest.save(p/'_wide_motion_review.png')

