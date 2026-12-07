"""Verify that two sealed layer bundles differ only in the intended layer orders."""
import json
from pathlib import Path
import sys


def read_parts(manifest_path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8-sig"))
    parts = {part["id"]: part for part in manifest["layers"]}
    if len(parts) != len(manifest["layers"]):
        raise ValueError("Layer identifiers must be unique")
    return manifest["canvas"], parts


def audit(before_path, after_path):
    before_size, before = read_parts(before_path)
    after_size, after = read_parts(after_path)
    if before_size != after_size or before.keys() != after.keys():
        raise ValueError("The canvas or layer IDs changed")
    swaps = {}
    for part_id, before_entry in before.items():
        after_entry = after[part_id]
        before_image = before_path.parent / before_entry["file"]
        after_image = after_path.parent / after_entry["file"]
        if before_image.read_bytes() != after_image.read_bytes():
            raise ValueError(f"Source PNG bytes changed for {part_id}")
        if before_entry["order"] != after_entry["order"]:
            swaps[part_id] = [before_entry["order"], after_entry["order"]]
    if swaps != {"pelvis": [4, 9], "torso": [9, 4]}:
        raise ValueError(f"Unexpected layer order changes: {swaps}")
    print(json.dumps({"source_pngs_bit_exact": len(before), "draw_order_swap": swaps}))


if __name__ == "__main__":
    audit(Path(sys.argv[1]), Path(sys.argv[2]))
