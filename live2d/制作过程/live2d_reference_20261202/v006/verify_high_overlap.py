from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
paths=[root/"high_lift_review"/f"{name}.png" for name in ("full_21","underlayer_only_21")]
composite,bottom=(Image.open(p).convert("RGBA") for p in paths)
points=[(881,280),(886,281)]
errors=[max(abs(a-b) for a,b in zip(composite.getpixel(p),bottom.getpixel(p))) for p in points]
assert errors==[0,0], (errors,[composite.getpixel(p) for p in points],[bottom.getpixel(p) for p in points])
(root/"upper_right_seam_v006.json").write_text(json.dumps({"checked_points":points,"pixel_errors":errors}),encoding="utf8")
print(f"Peak right seam: {len(points)} probes match painted hip pixels exactly.")
