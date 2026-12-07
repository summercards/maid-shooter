from pathlib import Path
import json
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).parent
items=json.loads((here/'clipboard_metadata.json').read_text(encoding='utf-8-sig'))
panel=Image.new("RGB",(1140,4*257),"#262b36")
font=ImageFont.load_default(size=16)
d=ImageDraw.Draw(panel)
for i,item in enumerate(items):
    src=Image.open(item['FullName']).convert("RGB")
    print(i,item['Name'],src.size)
    pos=((i%2)*570,(i//2)*257)
    d.text((pos[0]+7,pos[1]+7),f"{i}: {item['Name'][16:24]}  {src.size}",fill="white",font=font)
    src.thumbnail((550,226),Image.Resampling.LANCZOS)
    panel.paste(src,(pos[0]+8,pos[1]+30))
panel.save(here/'four_reference_discovery.png')
