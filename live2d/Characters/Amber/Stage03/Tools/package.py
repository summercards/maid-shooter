"""Verify portable files, or build a release and reopen its extracted copy. No Blender needed."""

import argparse, csv, hashlib, json, re, zipfile
from pathlib import Path
from motion import clips

P = Path(__file__).resolve().parents[1]
name = "Amber_Stage03"
manifest = "交付清单.json"
checks = "Review/Checks/"


def digest(p):
    h = hashlib.sha256()
    with p.open("rb") as fp:
        for part in iter(lambda: fp.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rows(path, count):
    with path.open(encoding="utf-8-sig", newline="") as f:
        out = list(csv.DictReader(f))
    assert len(out) == count, (path, len(out))
    return out


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def review(root):
    c = root / checks
    assert {f.stem for f in (root / "Animations").glob("*.blend")} == set(clips)
    assert {f.stem for f in (root / "Export").glob("*.fbx")} == set(clips)
    assert (root / "Export/Amber_Base.glb").read_bytes()[:4] == b"glTF"
    for pattern, count in (
        ("**/*.blend", 13),
        ("Export/*.glb", 1),
        ("Textures/*.png", 7),
        ("Art/Layers/*.png", 83),
        ("Art/Masks/*.png", 166),
        ("Art/Originals/*.png", 14),
        ("Art/*.ora", 6),
    ):
        assert len(list(root.glob(pattern))) == count, pattern
    info = read(root / "Source/Timeline.json")
    assert len(info["parts"]) == len(set(info["parts"])) == 83
    assert [x[:2] for x in info["frames"].values()] == [
        [n, i] for n, end in clips.items() for i in range(1, end + 1)
    ]
    assert sum(map(len, read(root / "Source/ShapeDrivers.json").values())) == 275
    for row in rows(root / "部件登记表.csv", 83):
        assert row["部件"] in info["parts"]
        for f in [row["源图层或文件"], *row["可见或补画依据与遮罩"].split(" + ")[-2:]]:
            assert (root / f).is_file(), f
    for row in rows(c / "发件来源校验.csv", 14):
        assert digest(root / "Art/Originals" / (row["part"] + ".png")) == row["sha"]
    for f in ["逐帧几何", "逐帧画面对照", "交付件逐帧"]:
        data = rows(c / (f + ".csv"), 327)
        assert {(r["动作"], int(r.get("帧", r.get("本地帧")))) for r in data} == {
            tuple(v[:2]) for v in info["frames"].values()
        }
    assert max(float(r["最大顶点差BU"]) for r in data) < 2e-5
    assert max(float(r["轮廓异或像素"]) for r in rows(c / "光照响应.csv", 720)) == 0
    rows(root / "Review/Car/回挂帧间接触.csv", 33)
    rows(root / "Review/Car/镜头动作来源.csv", 1200)
    for page in [1, 2]:
        assert read(c / f"Atlas_{page}.json")["通过"]
    media = {f.name: f for f in root.glob("Review/**/*.mp4")}
    meta = {}
    for k in ("动作", "车载", "光照"):
        meta.update(read(c / (k + "解码.json")))
    assert len(media) == 15 and set(media) == set(meta)
    for file, v in meta.items():
        assert v["fps"] == 24 and v["decoded"] and digest(media[file]) == v["sha256"], file
    assert all(meta[n + "_5s.mp4"]["frames"] == 120 for n in clips)
    assert meta["Amber_十段回挂对照_50s.mp4"]["frames"] == 1200
    assert meta["Amber_三姿法线同轨对照_30s.mp4"]["frames"] == 720
    for file in root.rglob("*.md"):
        for link in re.findall(r"\]\(([^)]+)\)", file.read_text(encoding="utf-8")):
            assert (file.parent / link).resolve().is_relative_to(root) and (
                file.parent / link
            ).exists(), (file, link)


def verify(root):
    files = read(root / manifest)["files"]
    for rel, entry in files.items():
        f = root / rel
        assert (
            f.resolve().is_relative_to(root)
            and f.stat().st_size == entry["bytes"]
            and digest(f) == entry["sha256"]
        ), rel
    review(root)
    print("PASS", len(files), "files + manifest, 15 videos, 327 frames, 13 scenes", flush=True)


def build(dirpath, baseline):
    assert not dirpath.is_relative_to(P) and not (dirpath / name).exists()
    record = {}
    for folder, ext in [("Animations", "*.blend"), ("Textures", "Amber_[12]_*.png")]:
        for f in sorted((P / folder).glob(ext)):
            rel = f.relative_to(P)
            sha = digest(f)
            assert sha == digest(baseline / rel)
            record[str(rel)] = sha
    assert len(record) == 14
    write(P / checks / "动作与彩页一致性.json", dict(reference=baseline.name, identical=record))
    files = {}
    for f in sorted(P.rglob("*")):
        if (
            not f.is_file()
            or f.name in [manifest, "交付检查.json"]
            or f.suffix in {".zip", ".pyc", ".blend1", ".tmp"}
            or any(part.startswith(".") or part == "__pycache__" for part in f.relative_to(P).parts)
        ):
            continue
        assert not f.is_symlink()
        files[str(f.relative_to(P))] = {"bytes": f.stat().st_size, "sha256": digest(f)}
    write(P / manifest, dict(character="Amber", stage="03", blender="5.2.2 LTS", files=files))
    review(P)
    folder = dirpath / name
    dest = P / (name + "_完整交付.zip")
    tmp = dest.with_suffix(".tmp")
    with zipfile.ZipFile(tmp, "w", allowZip64=True) as z:
        for rel in [manifest, *files]:
            f = P / rel
            method = (
                zipfile.ZIP_STORED
                if f.suffix in {".jpg", ".png", ".mp4", ".ora", ".blend", ".glb"}
                else zipfile.ZIP_DEFLATED
            )
            z.write(f, name + "/" + rel, compress_type=method)
    with zipfile.ZipFile(tmp) as z:
        assert len(z.namelist()) == len(files) + 1 and z.testzip() is None
        z.extractall(dirpath)
    verify(folder)
    tmp.replace(dest)
    out = dict(
        file=dest.name,
        bytes=dest.stat().st_size,
        sha256=digest(dest),
        entries=1 + len(files),
        crc_verified=True,
        extracted_sha256_verified=True,
    )
    write(P / checks / "交付检查.json", out)
    print(out, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Do not run with -O")
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", type=Path, help="extract to a new directory outside this package")
    parser.add_argument("--baseline", type=Path, default=P.parent / "Stage02_R08")
    args = parser.parse_args()
    if args.build:
        build(args.build.resolve(), args.baseline.resolve())
    else:
        verify(P)
