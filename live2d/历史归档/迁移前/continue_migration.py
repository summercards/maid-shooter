from pathlib import Path
from collections import Counter
import hashlib
import json
import re
import sys

target = Path(r"I:/工作项目/女仆射击/live2d").resolve(strict=True)
origin = Path(r"I:/工作项目/shellstrom2").resolve(strict=True)
stage = target / "历史归档/迁移前"
plan = json.loads((stage / "migration_plan.json").read_text("utf8"))
assert Path(plan["target"]) == target
old_art = origin / "ShellStorm2/art_source/characters/live2d_reference_study"
old_work = origin / "ShellStorm2-work/live2d_reference_20261202"
old_history = origin / "ShellStorm2-backup"
old_notes = origin / "ShellStorm2/docs/v0.1/development"
deferred = []
moved = Counter()
work_attempt = "--work" in sys.argv

def digest(path):
    with path.open("rb") as fd:
        return hashlib.file_digest(fd, "sha256").hexdigest()

def rename(source, destination, deep=False):
    assert source.resolve(strict=True) == source and not source.is_symlink()
    assert destination.parent.resolve(strict=True) == destination.parent
    assert source.is_relative_to(origin) and destination.is_relative_to(target)
    assert not destination.exists(), destination
    try:
        source.rename(destination)
    except PermissionError:
        if not deep or not source.is_dir():
            raise
        destination.mkdir()
        for item in sorted(source.iterdir()):
            try:
                rename(item, destination / item.name, deep=True)
            except OSError as exc:
                deferred.append({"source": str(item), "destination": str(destination / item.name), "error": str(exc)})
        if not any(source.iterdir()):
            source.rmdir()

for row in plan["moves"]:
    source = Path(row["from"])
    destination = target / row["to"]
    kind = row["class"]
    assert source.is_absolute() and source.drive == destination.drive == target.drive
    if kind == "制作源":
        assert source.parent == old_art and destination.parent == target
    elif kind == "制作过程":
        assert source == old_work and destination.parent == target / "制作过程"
        if not work_attempt:
            continue
    elif kind == "历史版本":
        assert source.parent == old_history and destination.parent == target / "历史归档"
        assert re.fullmatch(r"2026-12-(02|03|04)_live2d_reference(_v\d+)?", source.name)
    else:
        assert kind == "制作记录" and source.parent == old_notes and destination.parent == target / "制作记录"
        assert re.fullmatch(r"20[\d-]+_live2d_reference_puppet.*\.md", source.name)
    assert source.name==destination.name
    if not source.exists() and destination.exists():
        moved[kind] += 1
        continue
    try:
        rename(source, destination, deep=(kind=="制作过程"))
    except OSError as exc:
        deferred.append({"source": str(source), "destination": str(destination), "error": str(exc)})
    if not source.exists() and destination.exists():
        moved[kind] += 1
    print(json.dumps({"class":kind,"file":source.name,"moved":not source.exists()},ensure_ascii=True),flush=True)

for relative, entry in plan["current_assets"].items():
    path = target / relative
    assert path.stat().st_size == entry["bytes"] and digest(path) == entry["sha256"], path
if old_art.exists() and not any(old_art.iterdir()):
    old_art.rmdir()
result={"moves":sum(moved.values()),"historical_version_directories":moved["历史版本"],"notes":moved["制作记录"],
        "core_verified":len(plan["current_assets"]),"current_master":str(target/"live2d_reference_puppet_v022.blend"),
        "counts":dict(moved),"deferred":deferred}
record = "migration_complete.json" if result["moves"]==len(plan["moves"]) else "migration_partial.json"
(stage / record).write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
print(json.dumps(result,ensure_ascii=True),flush=True)

