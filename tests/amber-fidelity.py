"""Compare the actual decoded neutral-pose textures against the user's original.
Run from root with the project's numpy, opencv and Pillow environment.  The first
run must use --baseline before replacement (or the archived v2.6 pair).
"""
from pathlib import Path
import argparse, hashlib, json, shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import cv2 as cv

root = Path(__file__).resolve().parents[1]
out = root / 'playtest-output/amber-fidelity'
out.mkdir(parents=True, exist_ok=True)
parser = argparse.ArgumentParser()
parser.add_argument('--baseline', action='store_true')
args = parser.parse_args()
atlas = root / 'public/riders/amber-talk.webp'
placement = root / 'src/amberParts.json'
if args.baseline:
    for path in (atlas, placement):
        if not (out/path.name).exists():
            shutil.copyfile(path, out/path.name)
source = root / 'live2d/Characters/Amber/Dialogue_NB3/Source/Amber.jpg'
ref = np.asarray(Image.open(source).convert('RGB').crop((0, 0, 746, 941)))
height, width, _ = ref.shape
y, x = np.mgrid[:height,:width]
# Estimate the original checkerboard from clean margins. Each row has the
# same two muted shades; sample by measured horizontal parity, excluding
# 2px next to cell boundaries. No pixels from the portrait are used.
parity = ((x*128//1670)%2).astype(int)
safe = (x<106)&((x*128%1670)>320)&((x*128%1670)<1350)
background = np.zeros_like(ref)
for phase in (0,1):
    for j in range(height):
        background[j,parity[j]==phase] = np.median(ref[j,safe[j]&(parity[j]==phase)],axis=0)
# Segment independently of both candidate alphas. The supplied JPEG has
# compression noise, so keep a conservative eroded interior and report the
# exterior band separately. Fill enclosed pale highlights of the illustration.
seed = ((ref.min(2)<208)|(np.ptp(ref,2)>13)).astype(np.uint8)
_, ids, sizes, _ = cv.connectedComponentsWithStats(seed)
mask = (ids == 1+sizes[1:,4].argmax()).astype(np.uint8)
mask = cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((3,3),np.uint8))
_, ids, sizes, _ = cv.connectedComponentsWithStats(1-mask)
mask[(sizes[ids,4]<500)|((sizes[ids,4]<1200)&(sizes[ids,1]>228))] = 1
core = cv.erode(mask,np.ones((11,11),'uint8'))>0
band = (cv.dilate(mask,np.ones((11,11),'uint8'))>0) & ~core
areas = {'interior':core,'face':core&(x>=280)&(x<426)&(y>=94)&(y<227),
         'hair_goggles':core&(x>=217)&(x<511)&(y>=18)&(y<97),
         'shoulder':core&(x>214)&(x<349)&(y>232)&(y<361),
         'shirt':core&(x>340)&(x<598)&(y>302)&(y<443),
         'rifle':core&(x>=223)&(y>=372)&(y<=782)&(y>.77*x+142)&(y<.77*x+307),
         'shorts':core&(x>=150)&(x<462)&(y>605)&(y<810),
         'contour_band':band}
assert core.sum()>150000
def render(tex_path, json_path):
    tex = Image.open(tex_path).convert('RGBA')
    meta = json.loads(json_path.read_text())
    scale = meta['scale']
    assert tex.size==(meta['width'],meta['height'])
    target = Image.new('RGBA',(round(760*scale),round(height*scale)))
    for name,m in meta['parts'].items():
        if name in {'blinkL','blinkR','voice'}:
            continue
        u,v = m['u'],m['v']
        w,h = round(m['w']*scale),round(m['h']*scale)
        assert 0<=u<u+w<=tex.width and 0<=v<v+h<=tex.height, name
        target.alpha_composite(tex.crop((u,v,u+w,v+h)), (round(m['x']*scale),round(m['y']*scale)))
    # No alignment, retargeting, colours or independent per-layer scaling.
    target = target.resize((760,height),Image.Resampling.LANCZOS).crop((0,0,width,height))
    alpha = np.asarray(target)[:,:,3]
    render = Image.fromarray(background)
    render.paste(target,(0,0),target)
    image = np.asarray(render)
    err = np.abs(ref.astype('i2')-image)
    result = {'atlas_sha256':hashlib.sha256(tex_path.read_bytes()).hexdigest(),
              'placement_sha256':hashlib.sha256(json_path.read_bytes()).hexdigest(),
              'opaque_interior_pct': round(100*float(np.mean(alpha[core]>=250)),4),
              'outside_extra_pixels':int(((alpha>128)&~core&~band).sum())}
    for name,region in areas.items():
        selected = err[region]
        result[name] = dict(pixels=len(selected),mean_abs_rgb=round(float(selected.mean()),3),
                            within_8_per_channel_pct=round(float(np.mean(selected.max(1)<=8)*100),3))
    return render, result

before,baseline = render(out/atlas.name,out/placement.name)
columns = [('原始立绘',Image.fromarray(ref)), ('修复前',before)]
metrics={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'before':baseline}
prefix='baseline' if args.baseline else 'comparison'
if not args.baseline:
    after,revised = render(atlas,placement)
    columns.append(('修复后',after))
    metrics['after']=revised
    after.save(out/'after.png')
else:
    before.save(out/'before.png')
    Image.fromarray((mask*255)).save(out/'mask.png')
def panel(boxes, path):
    w = boxes[0][2]-boxes[0][0]
    assert all(b[2]-b[0]==w for b in boxes)
    h = sum(b[3]-b[1] for b in boxes)
    gap=5
    board = Image.new('RGB',(len(columns)*(w+gap)-gap,64+h+gap*(len(boxes)-1)), '#211c30')
    d = ImageDraw.Draw(board)
    font_path=Path('/System/Library/Fonts/STHeiti Medium.ttc')
    font=ImageFont.truetype(str(font_path),29) if font_path.exists() else ImageFont.load_default(size=24)
    for i,(title,im) in enumerate(columns):
        x0=i*(w+gap)
        if not font_path.exists():title=['Original','Before','After'][i]
        d.text((x0+w/2,32),title,font=font,anchor='mm',fill='#ffcd74' if i==2 else '#fffaf0')
        y0=64
        for box in boxes:
            board.paste(im.crop(box),(x0,y0))
            y0+=box[3]-box[1]+gap
    board.save(out/path)
panel([(104,0,width,height)],prefix+'.png')
panel([(192,5,542,260),(210,229,560,422),(300,443,650,744)],prefix+'-details.png')
(out/(prefix+'.json')).write_text(json.dumps(metrics,indent=2)+'\n')
for k in ['before','after']:
    if k in metrics:
        print(k, {n:metrics[k][n]['mean_abs_rgb'] for n in areas},metrics[k]['opaque_interior_pct'])
if not args.baseline:
    assert revised['interior']['mean_abs_rgb']<baseline['interior']['mean_abs_rgb'], 'neutral texture does not improve over baseline'
    # Guard against replacing the painted visible pieces with separately
    # regenerated faces, sleeves, hair or weapons in a future rebuild.
    for name in ['face','shoulder','shirt','shorts']:
        assert revised[name]['mean_abs_rgb']==0, name+' differs from the source art'
    assert revised['interior']['mean_abs_rgb']<.1
    assert revised['contour_band']['mean_abs_rgb']<4
    assert revised['outside_extra_pixels']==0
