import json
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
sys.path.insert(0, str(root / "psd_deps"))

import numpy as np
from PIL import Image, ImageDraw, ImageFont

load = lambda name: Image.open(root / name).convert("RGBA")
source = load("reference_chroma_key.png")
rest = load("blender_rest.png")
joint = load("blender_joint_pose.png")
reference = np.asarray(source).astype(np.float32)
native = np.asarray(rest).astype(np.float32)
mask_ref, mask_native = reference[:,:,3] >= 128, native[:,:,3] >= 128
opaque = (reference[:,:,3] >= 254) & (native[:,:,3] >= 254)
abs_error = np.abs(reference[opaque,:3]-native[opaque,:3])
metrics = {
    "alpha_mask_iou": float((mask_ref&mask_native).sum() / (mask_ref|mask_native).sum()),
    "opaque_rgb_mae_255": float(abs_error.mean()),
    "opaque_rgb_p95_abs_error_255": float(np.percentile(abs_error,95)),
    "mean_alpha_abs_error_255": float(np.abs(reference[:,:,3]-native[:,:,3]).mean()),
}
(root / "blender_rest_alignment.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
print(json.dumps(metrics))
font_path = Path("C:/Windows/Fonts/msyh.ttc")
header = ImageFont.truetype(str(font_path), 25)
colors = {"paper":"#242731","label":"#f6f5f8","panel":"#373b47"}
# Same crop and scale for both orthographic frames.
bounds = (465,50,1325,918)
size = (530,535)
page = Image.new("RGB",(1132,624),colors["paper"])
draw = ImageDraw.Draw(page)
for i,(panel,label) in enumerate([(rest,"Blender  ·  原图对齐 / 第 1 帧"),(joint,"Blender  ·  关节试动 / 第 25 帧")]):
    x = 24 + i*554
    draw.text((x,20),label,font=header,fill=colors["label"])
    backdrop = Image.new("RGBA",size,colors["panel"])
    backdrop.alpha_composite(panel.crop(bounds).resize(size,Image.Resampling.LANCZOS))
    page.paste(backdrop.convert("RGB"),(x,64))
page.save(root / "blender_preview.png", optimize=True)

