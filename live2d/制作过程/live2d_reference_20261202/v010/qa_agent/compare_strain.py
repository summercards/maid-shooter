"""Compare independent per-version garment strain reports by semantic layer and region."""
import argparse
import json
from pathlib import Path


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def pair(before, after):
    return {
        "before": before,
        "after": after,
        "delta": round(after - before, 6),
    }


def compare(before, after):
    exact_parameters = ("screen_canvas", "rest_frame", "frame_interval_inclusive", "roi_config")
    if any(before[key] != after[key] for key in exact_parameters):
        raise ValueError("Both reports must use the same canvas, frame interval, and source ROI configuration")
    selection_frames = {
        region["name"]: region.get("selection_frame", before["selection_frame"])
        for region in before["roi_config"]["regions"]
    }
    common = before["layers"].keys() & after["layers"].keys()
    output = {"before": before["file"], "after": after["file"], "layers": {}}
    for key in sorted(common):
        a, b = before["layers"][key], after["layers"][key]
        entry = {
            "vertex_count": pair(a["vertices"], b["vertices"]),
            "triangle_count": pair(a["triangles"], b["triangles"]),
            "regions": {},
        }
        for region in a["regions"]:
            old_region = a["regions"][region]
            new_region = b["regions"][region]
            marked = selection_frames[region]
            result = {
                "selection_frame": marked,
                "weighted_rest_area_px2": pair(old_region["weighted_rest_area_px2"], new_region["weighted_rest_area_px2"]),
            }
            if old_region["frames"] and new_region["frames"]:
                old_at = next(frame for frame in old_region["frames"] if frame["frame"] == marked)
                new_at = next(frame for frame in new_region["frames"] if frame["frame"] == marked)
                old_summary, new_summary = old_region["summary"], new_region["summary"]
                result.update({
                    "at_annotation": {
                        "sigma_max_p95": pair(old_at["singular_max"]["p95"], new_at["singular_max"]["p95"]),
                        "sigma_min_p05": pair(old_at["singular_min"]["p05"], new_at["singular_min"]["p05"]),
                        "edge_stretch_p95": pair(old_at["edge_max"]["p95"], new_at["edge_max"]["p95"]),
                        "triangle_area_ratio_p05": pair(old_at["signed_area_ratio"]["p05"], new_at["signed_area_ratio"]["p05"]),
                    },
                    "whole_loop": {
                        name: pair(old_summary[name], new_summary[name])
                        for name in (
                            "peak_sigma_max_p95", "lowest_sigma_min_p05",
                            "peak_edge_stretch_p95", "max_flipped_area_share",
                        )
                    },
                })
            entry["regions"][region] = result
        output["layers"][key] = entry
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    comparison = compare(read(args.before), read(args.after))
    args.output.write_text(json.dumps(comparison, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
