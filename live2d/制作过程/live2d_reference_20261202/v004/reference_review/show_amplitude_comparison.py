"""Arrange the same framed silhouette region across source and Blender phases."""
from pathlib import Path
import json
import argparse
from PIL import Image, ImageDraw, ImageFont

base=Path(__file__).resolve().parent
cli=argparse.ArgumentParser(description=__doc__)
cli.add_argument("reports",type=Path,nargs="+")
cli.add_argument("--output",type=Path,required=True)
a=cli.parse_args()
box=(283,19,631,218)
width,height=box[2]-box[0],box[3]-box[1]
row_top=42
gutter=8
cellw,cellh=width+gutter,height+25
labels=('Settle','Elbow drop','Skirt sweep','Crown rebound')
keys=('near_elbow','outer_skirt_left','head_crown')
reference_at=(17,20,22,24)
first=json.loads(a.reports[0].read_text(encoding='utf8'))
rows=[('Video reference',base/'frames',reference_at,None)]
for report in a.reports:
    data=json.loads(report.read_text(encoding='utf8'))
    seq=Path(data['sequence'])
    if not seq.is_absolute():
        seq=(report.parent/seq).resolve()
    frames=(1,*(data['comparison'][key]['candidate_peak_frame'] for key in keys))
    rows.append((report.stem.replace('_',' ').title(),seq,frames,data['registration']))
out=Image.new('RGB',(4*cellw+28,row_top+len(rows)*(cellh+12)+15),'#161d27')
draw=ImageDraw.Draw(out)
font=ImageFont.load_default(size=15)
bold=ImageFont.load_default(size=20)
for col,label in enumerate(labels):
    draw.text((16+col*cellw,12),label,fill='#f4ecf0',font=bold)
for rn,(label,seq,frames,reg) in enumerate(rows):
    row=row_top+rn*(cellh+12)
    for col,frame in enumerate(frames):
        left=16+col*cellw
        if reg is None:
            im=Image.open(seq/f'frame_{frame:03}.png').convert('RGB').crop(box)
            sub=f'{label}   f{frame}'
        else:
            s,dx,dy=reg['scale'],reg['x_offset'],reg['y_offset']
            dst_box=tuple(round(pos*s+offset) for pos,offset in zip(box,(dx,dy,dx,dy)))
            trans=Image.open(seq/f'frame_{frame:02}.png').convert('RGBA')
            trans=trans.crop(dst_box).resize((width,height),Image.Resampling.LANCZOS)
            im=Image.new('RGBA',trans.size,(7,233,5,255))
            im.alpha_composite(trans)
            im=im.convert('RGB')
            sub=f'{label}   f{frame}'
        out.paste(im,(left,row+18))
        draw.text((left,row),sub,fill='#d6dfea',font=font)
out.save(a.output)

