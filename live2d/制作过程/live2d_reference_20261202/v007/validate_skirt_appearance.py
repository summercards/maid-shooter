from pathlib import Path
import json,sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image
import numpy as np

r=root/"final_renders"
native=json.loads((root/"final_native.json").read_text(encoding="utf8"))
render=json.loads((root/"final_render_checks_v007.json").read_text(encoding="utf8"))
visible={}
for f in (1,6):
    pixels=[]
    for file in (r/f"frame_{f:02}.png",r/f"layers/no_lace_back_{f:02}.png"):
        pixels.append(np.asarray(Image.open(file).convert("RGBA")).astype(int))
    err=np.max(np.abs(pixels[0]-pixels[1]),axis=2)
    visible[str(f)]={"pixels_delta_ge_5":int(np.count_nonzero(err>=5)),
                    "pixels_delta_ge_20":int(np.count_nonzero(err>=20))}
report={"red_front_f5":render["stabilized_hem"]["skirt_front"]["5"],
        "pale_front_f6":render["stabilized_hem"]["skirt_lace"]["6"],
        "red_back_f5":render["stabilized_hem"]["skirt_back"]["5"],
        "pale_back_f6":render["stabilized_hem"]["skirt_lace_back"]["6"],
        "gap_tab_f5_xy_extent_px":native["poses"]["fire"]["per_frame_pelvis_relative_extents_px"]["5"]["skirt_back_gap"],
        "visible_rear_lining":visible}
assert visible["6"]["pixels_delta_ge_20"]>visible["1"]["pixels_delta_ge_20"]
assert render["source_rest"]["skirt_region_silhouette_iou"]>=.995
assert render["first_and_duplicate_rgba_equal"] and render["sole_crop_changed_pixels"]==[0,0]
(root/"skirt_appearance_validation_v007.json").write_text(json.dumps(report,indent=2),encoding="utf8")
print(json.dumps(report))
