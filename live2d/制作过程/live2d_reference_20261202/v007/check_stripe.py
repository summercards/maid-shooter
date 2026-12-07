from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
paths=[
 ("still",root.parent/"reference_chroma_key.png"),
 ("v6 f5",root.parent/"v006/sequence/frame_05.png"),
 ("v7 f1",root/"draft_renders/frame_01.png"),
 ("v7 f5",root/"draft_renders/frame_05.png"),
 ("torso f5",root/"seam_probe/torso_05.png"),
 ("without edge",root/"seam_probe/no_edge_05.png"),
 ("without torso",root/"seam_probe/no_torso_05.png"),
]
box=(901,185,1016,322)
result=Image.new("RGB",(7*137,185),"#212b3b")
d=ImageDraw.Draw(result)
for i,(name,p) in enumerate(paths):
    im=Image.open(p).convert("RGBA")
    im=im.crop(box).resize((128,152))
    panel=Image.new("RGBA",im.size,"#2b5964")
    panel.alpha_composite(im)
    result.paste(panel.convert("RGB"),(i*137+4,4))
    d.text((i*137+7,160),name,fill="white")
result.save(root/"seam_shoulder_wine.png")
