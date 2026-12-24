from PIL import Image, ImageDraw
from pathlib import Path
import numpy as np,json,cv2
P=Path(__file__).resolve().parents[1]
sheet=Image.new('RGB',(1296,3*290),(30,34,47));d=ImageDraw.Draw(sheet)
rows=[]
for j,v in enumerate('LBR'):
 for k,p in enumerate(sorted((P/'Art/Candidates').glob(f'{v}_split*.png'))):
  im=Image.open(p);s=im.size;mode=im.mode;im=im.convert('RGBA');a=np.array(im);a[:,:,3]=np.where(a[:,:,3]>64,a[:,:,3],0);t=Image.fromarray(a);bb=t.getbbox()
  a=cv2.resize(a,(1672,941),interpolation=cv2.INTER_AREA)
  m=(a[:,:,3]>127);m0=np.array(Image.open(P/f'Source/{v}.png'))[:,:,3]>127
  n,o,stats,cen=cv2.connectedComponentsWithStats(m.astype('uint8'))
  good=np.where(stats[:,4]>50)[0];good=good[good>0]
  clean=np.isin(o,good);b=Image.fromarray(np.uint8(clean)*255).getbbox()
  t=t.crop(tuple([int(co*s[g%2]/[1672,941][g%2]) for g,co in enumerate(b)])) if b else t
  t.thumbnail((305,244));x=324*k+162-t.width//2;y=290*j+12+(244-t.height)//2;sheet.paste(t,(x,y),t.getchannel('A'));d.text((324*k+12,290*j+260),str(p.name)+' '+str(b),fill='#e7e5dd')
  rows.append(dict(file=p.name,mode=mode,canvas=s,alpha128_box=b,inside_reference=round((clean&m0).sum()/max(1,int(clean.sum())),4)))
sheet.save(P/'Review/Checks/Candidates.jpg',quality=94);(P/'Review/Checks/Candidates.json').write_text(json.dumps(rows,indent=1,ensure_ascii=False));print(rows)
