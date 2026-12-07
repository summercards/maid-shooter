import json
from pathlib import Path
from shutil import copytree

root = Path(__file__).resolve().parent
old = root / "high_lift_source/layers"
new = root / "final_layers/layers"
if not new.exists():
    copytree(old, new)
manifest = json.loads((old / "layers.json").read_text(encoding="utf-8-sig"))
by_id = {item["id"]: item for item in manifest["layers"]}
by_id["pelvis"]["order"], by_id["torso"]["order"] = by_id["torso"]["order"], by_id["pelvis"]["order"]
manifest["layers"].sort(key=lambda layer: layer["order"])
(new / "layers.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf8")
for script in ("build_high_v006.py", "verify_v006.py"):
    existing = (root / script).read_text(encoding="utf-8-sig").replace("high_lift_source", "final_layers")
    if script == "build_high_v006.py":
        existing = existing.replace("后片内衬〈右腿〈白衬裙〈红外裙〈包边", "后片内衬〈右腿〈躯干接边〈腰臀底片〈白衬裙〈红外裙〈包边")
    (root / script).write_text(existing, encoding="utf8")
