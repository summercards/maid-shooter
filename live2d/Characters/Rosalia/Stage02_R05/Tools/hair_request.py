"""Split the three registered R04 long-hair drawings, with a reversible crop."""
from pathlib import Path
from PIL import Image
import json
import subprocess
import sys

project = Path(__file__).resolve().parents[1]
source = project.parent / 'Stage02_R04'
assets = project/'Art/Candidates'
model = 'gemini-nano-banana-3'
cli = Path.home()/'.codex/skills/sofunny-image/scripts/sofunny-image.js'
rows = json.loads((source/'Art/slots.json').read_text())
boxes = {'L':(790,52,400), 'B':(690,38,300), 'R':(876,92,352)}
notes = {
    'L':'发根在右上。左上两道飞弧，左端回弯的细长尾，中间大波浪，近处斜向左下的浅色粗卷。',
    'B':'发根在右上。最上面向左掠过的细飞发，最左回勾，垂到左下方的最长亮色卷发，靠右下较短的小卷。',
    'R':'发根在左上。顶部往上拱的细发，右下最远的大圈，横跨中部下垂的大波浪，最靠近画面左下的小卷。'
}
def reference(view):
    x,y,width=boxes[view]
    canvas=Image.new('RGBA',(1672,941))
    for row in rows:
        if row['view']==view and row['name'] in ('Hair.Trail','Hair.Curl'):
            canvas.alpha_composite(Image.open(source/row['source']),tuple(row['rect'][:2]))
    height=width*3//4
    crop=canvas.crop((x,y,x+width,y+height))
    filename=assets/f'{view}_guide.png'
    crop.resize((1024,768),Image.Resampling.LANCZOS).save(filename)
    return filename,[x,y,width,height]
def request(view):
    filename,box=reference(view)
    prompt=('为同一角色的长卷发制作可独立摆动的四束头发，按前后互相遮挡的完整发束分成四张原位透明图层。'
            +notes[view]+'沿真实的发丝和高光边线走向拆开。每一层都由束发点连续延伸到各自的卷梢，仔细还原遮挡下面的延续部分。'
            '保留现有构图、颜色、笔触、线条、透明镂空、原大小和位置。不要整团重复、不要沿长度切段，不要发饰、脸、文字或背景。')
    record=dict(model=model,view=view,source='../Stage02_R04/Art/Layers/'+view,
                registered_crop=box,guide=filename.name,prompt=prompt,layer_count=4)
    (assets/f'{view}_request.json').write_text(json.dumps(record,ensure_ascii=False,indent=2))
    if '--generate' not in sys.argv:
        return
    args=['node',str(cli),'--input',str(filename),'--model',model,'--aspect-ratio','4:3','--image-size','1K',
          '--layer-decomposition','true','--layer-max-images','4','--thinking-level','high',
          '--background','transparent','--output',str(assets/f'{view}_split.png'),'--prompt',prompt]
    job=subprocess.run(args,capture_output=True,text=True)
    if job.returncode:
        print((job.stderr or job.stdout)[-900:],flush=True)
        raise SystemExit(job.returncode)
    result=json.loads(job.stdout)
    receipt={k:result[k] for k in ('model','protocol','returned_image_count','saved_image_count','response_id','usage') if k in result}
    receipt['files']=[path.name for path in sorted(assets.glob(view+'_split*'))]
    (assets/f'{view}_receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2))
    print(view,receipt.get('model'),receipt['files'],flush=True)
if __name__=='__main__':
    request(sys.argv[1])
