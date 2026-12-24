"""Check release files and decode the two V107 films without opening Blender."""
import argparse
import csv
import hashlib
import json
import struct
from pathlib import Path

import cv2
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
RELEASE = ROOT / "Stage03"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def video_info(path):
    video = cv2.VideoCapture(str(path))
    if not video.isOpened():
        raise ValueError(f"Cannot open {path}")
    info = {
        "file": str(path.resolve().relative_to(ROOT)),
        "width": int(video.get(cv2.CAP_PROP_FRAME_WIDTH)),
        "height": int(video.get(cv2.CAP_PROP_FRAME_HEIGHT)),
        "fps": video.get(cv2.CAP_PROP_FPS),
        "frames": 0,
        "sha256": digest(path),
    }
    assert (info["width"], info["height"], info["fps"]) == (1920, 1080, 24), info
    return video, info


def inspect_films(main_path, close_path):
    main, full = video_info(main_path)
    close, crop = video_info(close_path)
    different = maximum = 0
    total = 0.0
    try:
        for frame in range(1, 1201):
            ok, source = main.read()
            assert ok, f"Main film ends before frame {frame}"
            full["frames"] += 1
            if frame <= 960:
                continue
            ok, sample = close.read()
            assert ok, f"Close-up ends before frame {frame - 960}"
            crop["frames"] += 1
            if not np.array_equal(source, sample):
                error = cv2.absdiff(source, sample)
                different += 1
                maximum = max(maximum, int(error.max()))
                total += float(error.mean())
        assert not main.read()[0] and not close.read()[0], "Unexpected extra frames"
    finally:
        main.release()
        close.release()
    return {
        "main": full,
        "close": crop,
        "tail_compared_frames": crop["frames"],
        "tail_different_frames": different,
        "tail_decoded_max_difference": maximum,
        "tail_decoded_mean_difference": total / crop["frames"],
    }


def inspect_assets(clip_specs):
    with (RELEASE / "Export/Rosalia_Base.glb").open("rb") as stream:
        magic, version, length = struct.unpack("<4sII", stream.read(12))
        assert magic == b"glTF" and version == 2 and length == stream.seek(0, 2)
        stream.seek(12)
        count, kind = struct.unpack("<I4s", stream.read(8))
        assert kind == b"JSON"
        gltf = json.loads(stream.read(count))
    calculated = {
        "meshes": len(gltf["meshes"]),
        "skins": len(gltf["skins"]),
        "animations": len(gltf.get("animations", [])),
        "materials": [material["name"] for material in gltf["materials"]],
    }
    assert calculated["meshes"] == 70 and calculated["animations"] == 0, calculated
    assert len(gltf["skins"][0]["joints"]) == 82
    gates = gltf["asset"]["extras"]["partGates"]
    mask = cv2.imread(str(RELEASE / "Textures/Rosalia_Coverage.png"), cv2.IMREAD_GRAYSCALE)
    index = json.loads((RELEASE / "Textures/Rosalia_Coverage.json").read_text())
    assert set(gates) == set(index["column_objects"])
    for col, part in enumerate(index["column_objects"]):
        gate = gates[part]
        assert gate["initial"] == bool(mask[0, col]), part
        if part.startswith("RS_FX_"):
            continue
        chain = part.split("_", 2)[-1] == "Chain"
        fraction = ".52" if chain else ".505"
        expression = gate["object_drivers"][0]["expression"]
        assert "turn >= 10" + fraction in expression and "turn >= 20" + fraction in expression, part
        change_frame = 30 if chain else 29
        for clip, from_view, to_view in (("Turn_Left_Back", "L", "B"), ("Turn_Back_Right", "B", "R")):
            start = index["clips"][clip]["first_row"]
            for frame in range(1, 56):
                visible = gate["view"] == (from_view if frame < change_frame else to_view)
                assert visible == bool(mask[start + frame - 1, col]), (clip, frame, part)
    calculated["visibility_drivers"] = len(gates)
    exchange = sorted((RELEASE / "Export").glob("*.fbx"))
    sources = sorted((RELEASE / "Animations").glob("*.blend"))
    assert {f.stem for f in exchange} == {f.stem for f in sources} == set(clip_specs)
    for path in exchange:
        with path.open("rb") as stream:
            assert stream.read(18) == b"Kaydara FBX Binary", path
    return {
        "release_base": digest(RELEASE / "Rosalia_Base.blend"),
        "glb": calculated,
        "fbx": {f.stem: digest(f) for f in exchange},
        "sources": {f.stem: digest(f) for f in sources},
    }


def inspect_coverage(clip_specs):
    texture = RELEASE / "Textures"
    mask = cv2.imread(str(texture / "Rosalia_Coverage.png"), cv2.IMREAD_GRAYSCALE)
    index = json.loads((texture / "Rosalia_Coverage.json").read_text())
    with (ROOT / "Review/Checks/动作显隐逐帧.csv").open(encoding="utf-8-sig") as stream:
        records = list(csv.DictReader(stream))
    names = index["column_objects"]
    assert mask.shape == (327, 70) and len(names) == len(set(names)) == 70
    assert len(records) == 327 and set(np.unique(mask)) == {0, 255}
    for i, row in enumerate(records):
        action, frame = row["动作"], int(row["本地帧"])
        start, end = clip_specs[action]["scene"]
        assert start <= frame <= end
        assert i == int(row["查找图行"]) == index["clips"][action]["first_row"] + frame - start
        active = {name for name, value in zip(names, mask[i]) if value}
        fx = {name for name in active if name.startswith("RS_FX_")}
        assert fx == set(row["可见特效"].split())
        if action.startswith("Fire_"):
            assert any(n.endswith("_Flash") for n in fx) == (3 <= frame <= 4)
            assert any(n.endswith("_Case") for n in fx) == (4 <= frame <= 9)
        else:
            assert not fx
    return list(mask.shape)


def inspect_inputs():
    inputs = []
    for line in (ROOT / "Review/Checks/输入校验.sha256").read_text().splitlines():
        expected, file = line.split("  ", 1)
        assert digest(ROOT.parents[2] / file) == expected, file
        inputs.append({"file": file, "sha256": expected})
    return inputs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", required=True, type=Path)
    parser.add_argument("--close", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=ROOT / "Review/三阶段交付核验.json")
    args = parser.parse_args()
    contract = ROOT.parents[1] / "制作文档/流程复核/V091_空间与动作基准.json"
    clips = json.loads(contract.read_text())["clips"]
    report = inspect_assets(clips)
    assert digest(ROOT / "Rosalia_Base.blend") == report["release_base"]
    report["coverage"] = inspect_coverage(clips)
    report["original_hashes"] = inspect_inputs()
    report.update(inspect_films(args.main, args.close))
    args.out.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    if report["tail_different_frames"]:
        raise SystemExit("主片与近景的片尾逐帧像素不一致")
    print(args.out)
