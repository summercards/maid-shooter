from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
a=Image.open(root/"resolved_hip_art.png").convert("RGBA")
p=Image.new("RGBA",a.size,"#344153")
p.alpha_composite(a)
p.convert("RGB").resize((510,302),Image.Resampling.LANCZOS).save(root/"current_origin_preview.png")
