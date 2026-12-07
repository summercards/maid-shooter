from pathlib import Path
from PIL import Image
here=Path(__file__).parent
img=Image.open(here.parents[1]/'v009'/'source'/'17_skirt_lace.png').convert('RGBA')
img.thumbnail((860,610),Image.Resampling.LANCZOS)
if img.width<840:
    ratio=850/img.width
    img=img.resize((850,round(img.height*ratio)),Image.Resampling.LANCZOS)
sheet=Image.new('RGB',(1024,1024),'#19bac2')
sheet.paste(img,((1024-img.width)//2,(1024-img.height)//2),img)
sheet.save(here/'petticoat_shape_guide.png')
