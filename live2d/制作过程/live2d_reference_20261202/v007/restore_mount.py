"""Recover the original pixels dropped along the right skirt attachment plate."""
from pathlib import Path
import json
import sys

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/"_pydeps"))
from PIL import Image,ImageDraw
import numpy as np

def restore_mount(target, row):
    atlas = target / row["file"]
    source = Image.open(root.parent / "reference_chroma_key.png").convert("RGBA")
    old = Image.open(atlas).convert("RGBA")
    roi = [(907,241),(914,231),(928,237),(942,254),(951,269),(952,294),(946,308),(939,289),(925,275),(916,253)]
    left, top, right, bottom = row["bbox"]
    mask = Image.new("1", old.size)
    ImageDraw.Draw(mask).polygon([(x-left,y-top) for x,y in roi],fill=1)
    a = np.asarray(old)
    b = np.asarray(source.crop((left,top,right,bottom)))
    repair = np.asarray(mask) & (a[:,:,3]<240) & (b[:,:,3]>=242)
    result = a.copy()
    result[repair] = b[repair]
    assert np.count_nonzero(repair) >= 150
    assert np.array_equal(result[~np.asarray(mask)],a[~np.asarray(mask)])
    Image.fromarray(result).save(atlas)
    row["patch_px"] = int(row.get("patch_px",0)) + int(np.count_nonzero(repair))
    row["replace_v006_raster"]=True
    row["right_skirt_mount_restored_source_px"]=int(np.count_nonzero(repair))
    print(f"Recovered {np.count_nonzero(repair)} original RGBA pixels at the right skirt attachment.")
