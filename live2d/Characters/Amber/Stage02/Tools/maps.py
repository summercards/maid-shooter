"""Projection guides in the approved camera plane. Extract calf profiles from the source alpha."""

from pathlib import Path
import json, numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter1d

P = Path(__file__).resolve().parents[1]
art = P.parent / "Rev03"
records = {r["key"]: r for r in json.load(open(art / "Art/slots.json"))}
profiles = {}
for view in "LBR":
    for side in "LR":
        key = view + "_Leg." + side
        r = records[key]
        x, y, w, h = r["rect"]
        a = np.asarray(Image.open(art / r["file"]))[:, :, 3] > 85
        lo = a.argmax(axis=1) + x
        hi = w - a[:, ::-1].argmax(axis=1) + x
        yy = np.arange(h) + y
        valid = np.flatnonzero(a.any(axis=1) & (yy > y + 39) & (yy < y + h - 23))

        def curve(z):
            p = gaussian_filter1d(np.interp(yy, yy[valid], z[valid]), 6)
            return np.round(p, 3).tolist()

        profiles[key] = [yy.tolist(), curve((lo + hi) / 2), curve((hi - lo) / 2)]
(P / "Source/sections.json").write_text(json.dumps(profiles, separators=(",", ":")))
(P / "Source/rects.json").write_text(json.dumps({k: r["rect"] for k, r in records.items()}, indent=1))
