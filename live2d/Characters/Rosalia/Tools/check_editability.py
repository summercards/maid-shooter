"""Edit one hem key in a relocated copy, export it, and recover the edit from the FBX."""
import json
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np


root = Path(__file__).resolve().parents[1]
release = root / "Stage03"
sys.path.insert(0, str(release / "Tools"))
from attach_action import attach_action
from export_action import export_action


def reopen(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    return bpy.context.scene


def sample(scene):
    scene.frame_set(19)
    bpy.context.view_layer.update()
    graph = bpy.context.evaluated_depsgraph_get()
    result = {}
    for obj in scene.objects:
        part = obj.get("part")
        if part in {"L_Skirt.Outer.L", "L_Shoe.L", "L_Shoe.R"} and obj.parent == scene["CharacterRig"]:
            mesh = obj.evaluated_get(graph).data
            coord = np.empty(len(mesh.vertices) * 3, dtype=np.float32)
            mesh.vertices.foreach_get("co", coord)
            result[part] = coord.reshape(-1, 3)
    assert len(result) == 3
    return result


def delta(first, second):
    return {name: float(np.linalg.norm(co - second[name], axis=1).max()) for name, co in first.items()}


with TemporaryDirectory() as tmp:
    work = Path(tmp)
    anim = work / "Animations/Idle_Left.blend"
    anim.parent.mkdir()
    base = work / "Rosalia_Base.blend"
    shutil.copyfile(release / base.name, base)
    shutil.copyfile(release / "Animations" / anim.name, anim)
    scene = reopen(anim)
    initial = sample(scene)
    bone = scene["CharacterRig"].pose.bones["Hem.L"]
    bone.location.x += 0.032
    bone.keyframe_insert(data_path="location", index=0, frame=19, group=bone.name)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(anim), compress=True)
    scene = reopen(anim)
    edited = sample(scene)
    file = work / "Idle_Left.fbx"
    export_action(file)
    scene = reopen(base)
    assert len(bpy.data.actions) == 0
    attach_action(file)
    recovered = sample(scene)
    edit = delta(edited, initial)
    error = delta(edited, recovered)
    assert edit["L_Skirt.Outer.L"] > 0.030
    assert edit["L_Shoe.L"] == edit["L_Shoe.R"] == 0
    assert max(error.values()) < 0.00001
    evidence = {
        "clip": "Idle_Left", "frame": 19, "bone": "Hem.L", "location_x_delta_BU": 0.032,
        "source_peak_displacement_BU": edit, "FBX_recovery_peak_residual_BU": error,
    }
    target = root / "Review/Checks/单键编辑与回挂.json"
    target.write_text(json.dumps(evidence, ensure_ascii=False, indent=2))
    print("EDIT_ROUNDTRIP", evidence)
