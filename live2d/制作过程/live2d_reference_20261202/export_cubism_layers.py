"""Write and round-trip check a Cubism texture PSD and render a layer contact sheet."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

VENDOR = Path(__file__).parent / "psd_deps"
if VENDOR.is_dir():
    sys.path.insert(0, str(VENDOR))

from PIL import Image, ImageCms, ImageDraw, ImageFont, ImageOps
import numpy as np
from psd_tools import PSDImage
from psd_tools.api.layers import PixelLayer
from psd_tools.constants import ColorMode, Resource
from psd_tools.psd.image_resources import ImageResource


def read_layers(manifest_path: Path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    canvas_size = tuple(manifest["canvas"])
    entries = sorted(manifest["layers"], key=lambda item: item["order"])
    names = {entry["id"] for entry in entries}
    orders = {entry["order"] for entry in entries}
    if not entries or len(names) != len(entries) or len(orders) != len(entries):
        raise ValueError("Layer IDs and draw orders must each be unique")

    layers = []
    for entry in entries:
        left, top, right, bottom = entry["bbox"]
        if not (0 <= left < right <= canvas_size[0] and 0 <= top < bottom <= canvas_size[1]):
            raise ValueError(f"Out-of-canvas bounds for {entry['id']}")
        with Image.open(manifest_path.parent / entry["file"]) as source:
            image = source.convert("RGBA")
        if image.size != (right - left, bottom - top) or image.getbbox() is None:
            raise ValueError(f"Invalid texture size or alpha for {entry['id']}")
        layers.append((entry, image))

    return canvas_size, layers


def compose(size, layers):
    merged = Image.new("RGBA", size)
    for entry, image in layers:
        merged.alpha_composite(image, dest=tuple(entry["bbox"][:2]))
    return merged


def write_psd(path: Path, merged, layers):
    psd = PSDImage.frompil(merged)
    # PSD records use a negative layer count to identify merged image transparency.
    psd._merged_alpha = True
    profile = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    psd.image_resources[Resource.ICC_PROFILE] = ImageResource(
        key=Resource.ICC_PROFILE, data=profile
    )
    for entry, image in layers:
        left, top = entry["bbox"][:2]
        psd.append(PixelLayer.frompil(image, psd, entry["id"], top=top, left=left))
    psd.save(path)


def verify_psd(path: Path, size, layers, merged):
    psd = PSDImage.open(path)
    profile = psd.image_resources.get_data(Resource.ICC_PROFILE)
    if psd.size != size or psd.color_mode != ColorMode.RGB or psd.depth != 8 or not profile:
        raise ValueError("PSD color, size, or ICC profile failed verification")
    if list(layer.name for layer in psd) != [entry["id"] for entry, _ in layers]:
        raise ValueError("PSD draw order or names differ from manifest")

    for layer, (entry, image) in zip(psd, layers, strict=True):
        if tuple(layer.bbox) != tuple(entry["bbox"]):
            raise ValueError(f"PSD bounds mismatch on {layer.name}")
        retrieved = layer.topil(apply_icc=False)
        if retrieved.mode != "RGBA" or retrieved.tobytes() != image.tobytes():
            raise ValueError(f"PSD raster or alpha mismatch on {layer.name}")

    flat = psd.topil(apply_icc=False)
    if flat is None or flat.mode != "RGBA":
        raise ValueError("PSD composite is missing transparency")
    difference = np.abs(np.asarray(flat, dtype=np.int16) - np.asarray(merged, dtype=np.int16))
    opacity = np.asarray(merged.getchannel("A"))
    visible = opacity > 0
    alpha_fraction = opacity[:, :, None].astype(np.float32) / 255
    maximum_weighted_rgb_error = float((difference[:, :, :3] * alpha_fraction).max())
    mean_visible_error = float(difference[visible][:, :3].mean())
    maximum_alpha_error = int(difference[:, :, 3].max())
    if maximum_weighted_rgb_error > 2 or maximum_alpha_error > 2:
        raise ValueError(
            f"PSD composite differs from the reference layer stack, "
            f"alpha-weighted RGB max={maximum_weighted_rgb_error:.3f} and alpha max={maximum_alpha_error}"
        )
    with Image.open(path) as independent_reader:
        independent_reader.load()
        if (
            independent_reader.mode != "RGBA"
            or independent_reader.size != size
        ):
            raise ValueError("Pillow could not independently decode the merged PSD image")
    return {
        "layers": len(layers),
        "canvas": size,
        "mode": "RGB",
        "bits_per_channel": psd.depth,
        "icc_srgb_embedded": True,
        "pillow_psd_merged_image_verified": True,
        "exact_raster_and_alpha_round_trip": True,
        "composite_alpha_weighted_rgb_max_error": round(maximum_weighted_rgb_error, 3),
        "composite_alpha_128_rgb_max_error": int(difference[opacity >= 128][:, :3].max(initial=0)),
        "composite_visible_rgb_mean_error": round(mean_visible_error, 3),
        "composite_alpha_max_error": maximum_alpha_error,
    }


def compare_reference(reference, merged):
    source = np.asarray(reference, dtype=np.int16)[:, :, :3]
    result = np.asarray(merged, dtype=np.int16)
    alpha = result[:, :, 3]
    green_advantage = source[:, :, 1] - np.maximum(source[:, :, 0], source[:, :, 2])
    # Deliberately ignore partially keyed contours and bright green bounce on the silhouette.
    strong_reference = green_advantage <= 30
    strong_background = (green_advantage >= 160) & (source[:, :, 1] >= 170)
    matched_interior = strong_reference & (alpha >= 250)
    if not strong_reference.any() or not matched_interior.any():
        raise ValueError("Reference comparison has no matching interior pixels")
    pixels = np.abs(result[:, :, :3] - source)[matched_interior]
    return {
        "source_foreground_criterion": "green_minus_max_red_blue <= 30",
        "source_background_criterion": "green >= 170 and green_minus_max_red_blue >= 160",
        "source_definite_foreground_px": int(strong_reference.sum()),
        "coverage_alpha_at_least_128_percent": round(100 * (alpha[strong_reference] >= 128).mean(), 3),
        "definite_background_alpha_at_least_128_px": int((strong_background & (alpha >= 128)).sum()),
        "opaque_foreground_rgb_mean_absolute_error": round(float(pixels.mean()), 3),
        "opaque_foreground_rgb_exact_percent": round(100 * float((pixels.max(axis=1) == 0).mean()), 3),
    }


def font(size, bold=False, mono=False):
    windows_fonts = Path(os.environ.get("SystemRoot", "C:/Windows")) / "Fonts"
    filename = "consola.ttf" if mono else ("msyhbd.ttc" if bold else "msyh.ttc")
    if (windows_fonts / filename).exists():
        return ImageFont.truetype(str(windows_fonts / filename), size)
    return ImageFont.load_default(size=size)


def checkerboard(size, step=18):
    tile = Image.new("RGB", (2 * step, 2 * step), "#243040")
    paint = ImageDraw.Draw(tile)
    paint.rectangle((0, 0, step - 1, step - 1), fill="#293749")
    paint.rectangle((step, step, 2 * step - 1, 2 * step - 1), fill="#293749")
    result = Image.new("RGB", size)
    for y in range(0, size[1], 2 * step):
        for x in range(0, size[0], 2 * step):
            result.paste(tile, (x, y))
    return result


def fit_art(surface, art, rectangle, margin):
    left, top, right, bottom = rectangle
    area_size = (right - left, bottom - top)
    backdrop = checkerboard(area_size)
    alpha_bounds = art.getchannel("A").getbbox()
    if alpha_bounds:
        thumbnail = ImageOps.contain(
            art.crop(alpha_bounds),
            (area_size[0] - 2 * margin, area_size[1] - 2 * margin),
            Image.Resampling.LANCZOS,
        )
        position = tuple((dimension - extent) // 2 for dimension, extent in zip(area_size, thumbnail.size))
        backdrop.paste(thumbnail, position, thumbnail)
    surface.paste(backdrop, (left, top))


def write_contact_sheet(path: Path, size, layers, merged, reference=None):
    columns, card_w, card_h, gap, margin = 5, 294, 221, 14, 34
    grid_top = 457
    rows = (len(layers) + columns - 1) // columns
    sheet_width = 2 * margin + columns * card_w + (columns - 1) * gap
    sheet_height = grid_top + rows * card_h + (rows - 1) * gap + margin
    page = Image.new("RGB", (sheet_width, sheet_height), "#141b26")
    draw = ImageDraw.Draw(page)
    draw.text((margin, 23), "2D 角色纹理分层", fill="#f7f3ef", font=font(42, bold=True))
    draw.text(
        (margin + 1, 90),
        f"{len(layers)} 个可编辑图层　·　原画坐标 {size[0]} × {size[1]}　·　8 位 sRGB",
        fill="#a7b4c6",
        font=font(20),
    )
    text_offset = 588
    if reference is not None:
        crop = merged.getchannel("A").getbbox()
        fit_art(page, reference.crop(crop).convert("RGBA"), (margin, 168, 399, 411), 8)
        fit_art(page, merged, (413, 168, 777, 411), 8)
        draw.text((margin, 124), "参考原画", fill="#f7f3ef", font=font(23, bold=True))
        draw.text((413, 124), "分层合成", fill="#f7f3ef", font=font(23, bold=True))
        text_offset = 807
    else:
        fit_art(page, merged, (margin, 137, 560, 411), 10)
    draw.text((text_offset, 143), "图层和补绘", fill="#f7f3ef", font=font(30, bold=True))
    cover_notes = [
        "下方按原画叠放顺序从底层到顶层排列。",
        "每张卡片独立缩放，便于查看透明边缘与补绘。",
    ]
    if any(entry.get("hidden_fill_px", 0) for entry, _ in layers):
        cover_notes.append("标注的补绘面积以源纹理像素计。")
    for line_index, line in enumerate(cover_notes):
        draw.text((text_offset, 205 + line_index * 38), line, fill="#bbc6d6", font=font(20))
    draw.line((margin, 432, sheet_width - margin, 432), fill="#394657", width=2)
    for index, (entry, art) in enumerate(layers):
        row, column = divmod(index, columns)
        left = margin + column * (card_w + gap)
        top = grid_top + row * (card_h + gap)
        draw.rounded_rectangle((left, top, left + card_w, top + card_h), 8, fill="#202b39")
        fit_art(page, art, (left + 8, top + 8, left + card_w - 8, top + 143), 8)
        name = entry.get("name") or entry["id"]
        draw.text((left + 12, top + 151), name, fill="#f7f3ef", font=font(18, bold=True))
        draw.text((left + 12, top + 180), entry["id"], fill="#a7b4c6", font=font(14, mono=True))
        hidden_pixels = entry.get("hidden_fill_px", 0)
        if hidden_pixels:
            draw.text(
                (left + card_w - 12, top + 200),
                f"补绘 {hidden_pixels:,} px",
                anchor="ra",
                fill="#e9bca0",
                font=font(12),
            )
    page.save(path)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--psd", required=True, type=Path)
    parser.add_argument("--sheet", required=True, type=Path)
    parser.add_argument("--report", required=True, type=Path)
    parser.add_argument("--reference", type=Path)
    args = parser.parse_args()
    size, layers = read_layers(args.manifest)
    merged = compose(size, layers)
    reference = None
    if args.reference is not None:
        with Image.open(args.reference) as source:
            reference = source.convert("RGB")
        if reference.size != size:
            raise ValueError("Source reference size differs from the layer canvas")

    for path in (args.psd, args.sheet, args.report):
        path.parent.mkdir(parents=True, exist_ok=True)
    temporary_psd = args.psd.with_suffix(".writing.psd")
    try:
        write_psd(temporary_psd, merged, layers)
        report = verify_psd(temporary_psd, size, layers, merged)
        if reference is not None:
            report["reference_alignment"] = compare_reference(reference, merged)
        write_contact_sheet(args.sheet, size, layers, merged, reference)
        temporary_psd.replace(args.psd)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    finally:
        temporary_psd.unlink(missing_ok=True)
    print(json.dumps(report))


if __name__ == "__main__":
    main()
