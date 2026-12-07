from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
out=Path(__file__).parent
fig=Image.open(r'C:/Users/ZHUANG~1/AppData/Local/Temp/codex-clipboard-16f842a3-7ae7-44b3-986e-bf589968c0a3.png').convert('RGB')
p=out.parents[1]/'v007'/'source'/'03_pelvis.png'
v7=Image.open(p).convert('RGBA')
fig_coords=[(325,232),(336,211),(353,193),(373,196),(398,210),(417,224),(436,224),(451,212),(468,218),(487,228),(509,235),(529,231),(546,247),(565,251),(575,264),(579,275),(560,281),(537,280),(513,279),(492,282),(463,291),(441,308),(450,329),(436,316),(420,302),(398,282),(369,257),(344,244)]
canvas=Image.new('RGB',(1080,630),'#2cbcc1')
draw=ImageDraw.Draw(canvas)
font=ImageFont.load_default(size=25)
draw.text((54,42),'A  FIT TEMPLATE',fill='#16373c',font=font)
draw.text((590,42),'B  FABRIC AND SEAM',fill='#16373c',font=font)
# Keep the former costume patch silhouette. Remove body-tone pigment and use
# a cool flat grayscale value so only sewing, drape and silhouette are shown.
swatch=Image.new('RGBA',v7.size)
src, dst=v7.load(),swatch.load()
for y in range(v7.height):
    for x in range(v7.width):
        r,g,b,a=src[x,y]
        strength=int(round(.22*r+.56*g+.22*b))
        neutral=min(234,max(105,int(141+max(-70,strength-78)*.57)))
        dst[x,y]=(neutral+8,neutral+5,neutral+8,a)
swatch=swatch.resize((508,300),Image.Resampling.LANCZOS)
canvas.paste(swatch,(15,165),swatch)
poly=Image.new('L',fig.size)
ImageDraw.Draw(poly).polygon(fig_coords,fill=255)
box=(316,183,591,343)
sample=fig.crop(box).resize((478,278),Image.Resampling.LANCZOS)
sample_mask=poly.crop(box).resize(sample.size,Image.Resampling.LANCZOS)
canvas.paste(sample,(588,184),sample_mask)
canvas.save(out/'garment_only_guide.png')
