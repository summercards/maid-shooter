"""Prove editability with an isolated action copy. Only the temporary FBX is changed."""

import bpy, sys, numpy as np, tempfile, json
from pathlib import Path

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P / "Tools"))
from export_action import export_action
from attach_action import attach_action
from cab import co


def read(f):
    bpy.ops.wm.open_mainfile(filepath=str(f), load_ui=False, use_scripts=False)
    return bpy.context.scene


def capture(s):
    s.frame_set(10)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    result = {}
    for n in ["Hair.Back", "Shoe.L", "Shoe.R", "Shorts", "Body"]:
        ob = s.objects["AM_L_" + n].evaluated_get(dg)
        m = np.array(ob.matrix_world)
        result[n] = co(ob.data) @ m[:3, :3].T + m[:3, 3]
    return result


def diff(a, b):
    return {k: float(np.max(np.linalg.norm(x - b[k], axis=1)) * 500) for k, x in a.items()}


with tempfile.TemporaryDirectory() as td:
    s = read(P / "Animations/Idle_Left.blend")
    orig = capture(s)
    r = s["CharacterRig"]
    a = r.animation_data.action
    r.animation_data.action = a.copy()
    b = r.pose.bones["Hair"]
    b.location.x += 0.018
    b.keyframe_insert("location", index=0, frame=10)
    edit = capture(s)
    f = Path(td) / "Edited.fbx"
    export_action(f)
    s = read(P / "Amber_Base.blend")
    attach_action(f)
    returned = capture(s)
    change = diff(orig, returned)
    error = diff(edit, returned)
    print("EDIT", change, error, flush=True)
    assert (
        change["Hair.Back"] > 5
        and max(v for k, v in change.items() if k != "Hair.Back") < 0.005
        and max(error.values()) < 0.005
    )
    (P / "Review/Checks/编辑再导出.json").write_text(
        json.dumps(
            dict(
                frame=10,
                control="Hair.location.x",
                delta_BU=0.018,
                changed_px=change,
                reattached_error_px=error,
            ),
            indent=2,
        )
    )
    print("PASS")
for v, side in zip("LBR", ["Left", "Back", "Right"]):
    s = read(P / "Amber_Base.blend")
    attach_action(P / "Export" / ("Idle_" + side + ".fbx"))
    s.frame_set(1)
    s.render.resolution_percentage = 200
    s.render.film_transparent = True
    s.render.image_settings.file_format = "PNG"
    s.render.image_settings.color_mode = "RGBA"
    s.render.filepath = str(P / "Review/Art" / ("Amber_" + v + "_2x.png"))
    bpy.ops.render.render(write_still=True)
print("RENDER PASS")
