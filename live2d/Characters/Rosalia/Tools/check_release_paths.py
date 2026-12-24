"""Cold-open the final master and all ten editable action files from a relocated package."""
import json
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy


root = Path(__file__).resolve().parents[1]
release = root / "Stage03"
contract = root.parents[1] / "制作文档/流程复核/V091_空间与动作基准.json"
spec = json.loads(contract.read_text())["clips"]


def reopen(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    for img in bpy.data.images:
        if img.source == "FILE":
            resolved = Path(bpy.path.abspath(img.filepath, library=img.library)).resolve()
            assert img.packed_file or resolved.is_file(), (img.name, resolved)
    return bpy.context.scene


with TemporaryDirectory() as tmp:
    bundle = Path(tmp)
    for folder in ("Animations", "Textures", "Art/Poses"):
        shutil.copytree(release / folder, bundle / folder)
    base = bundle / "Rosalia_Base.blend"
    shutil.copyfile(release / base.name, base)
    scene = reopen(base)
    assert not bpy.data.libraries and not bpy.data.actions
    assert len(scene["CharacterRig"].data.bones) == 82
    report = {"base_local_actions": 0, "base_bones": 82, "clips": {}}
    for name, settings in spec.items():
        scene = reopen(bundle / "Animations" / f"{name}.blend")
        rig = scene["CharacterRig"]
        local = [action for action in bpy.data.actions if action.library is None]
        assert [action.name for action in local] == [name]
        assert rig.animation_data.action == local[0]
        linked = [Path(bpy.path.abspath(lib.filepath)).resolve() for lib in bpy.data.libraries]
        assert linked == [base.resolve()], (name, linked)
        assert scene.frame_current == 1 and scene.render.fps == 24
        assert [scene.frame_start, scene.frame_end] == settings["scene"]
        graph = bpy.context.evaluated_depsgraph_get()
        active = [obj for obj in scene.objects if obj.get("part") and len(obj.evaluated_get(graph).data.vertices)]
        angle = "LBR"[rig["View"]]
        assert len(active) == {"L": 22, "B": 19, "R": 23}[angle]
        assert all(obj["view"] == angle for obj in active)
        report["clips"][name] = {"relative_library": bpy.data.libraries[0].filepath, "first_view": angle,
            "visible_parts": len(active), "editable_action": local[0].name, "range": settings["scene"]}
    output = root / "Review/Checks/最终包迁移冷开.json"
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print("RELOCATED_CLIPS", len(report["clips"]))
