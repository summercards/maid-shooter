"""Reopen the packaged files from a different directory, with Python auto-execution disabled."""

import bpy, sys, json
from pathlib import Path

P = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
target = Path(sys.argv[sys.argv.index("--") + 2])


def opened(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    s = bpy.context.scene
    missing = [
        im.name
        for im in bpy.data.images
        if im.source == "FILE"
        and not im.packed_file
        and im.filepath
        and not Path(bpy.path.abspath(im.filepath, library=im.library)).is_file()
    ]
    assert not missing, missing
    if path.name != "Amber_Base.blend":
        assert len(bpy.data.libraries) == 1
        lib = bpy.data.libraries[0]
        assert Path(bpy.path.abspath(lib.filepath)).resolve() == P / "Amber_Base.blend"
    return s


data = {}
s = opened(P / "Amber_Base.blend")
assert not bpy.data.actions and not bpy.data.libraries
assert len(s["CharacterRig"].data.bones) == 99
data["base"] = {
    "actions": 0,
    "bones": len(s["CharacterRig"].data.bones),
    "packed_images": len([i for i in bpy.data.images if i.packed_file]),
}
for p in sorted((P / "Animations").glob("*.blend")):
    s = opened(p)
    r = s["CharacterRig"]
    assert r.animation_data.action.name == p.stem and len(bpy.data.actions) == 1
    assert s.render.fps == 24 and s.frame_start == 1
    s.frame_set(7)
    bpy.context.view_layer.update()
    assert all(
        fc.driver.is_valid for ob in s.objects if ob.animation_data for fc in ob.animation_data.drivers
    )
    assert all(not m.name.startswith("Cab.") for o in s.objects for m in o.modifiers)
    data[p.stem] = [1, s.frame_end, r.animation_data.action.name]
assert len(data) == 11
for mode, file in [("V107", "V107_Amber.blend"), ("close", "Idle_Left_贴顶特写.blend")]:
    s = opened(P / "Review/Car" / file)
    assert s["Amber_source"] == "Stage03" and s.frame_end == 1200 and s.render.fps == 24
    assert s.camera.data.dof.use_dof == (mode == "V107")
    assert "33 contact boundaries" in s["Amber_subframe"]
    anchor = json.loads((P / "Source/Car/roof_anchor.json").read_text())
    pin = s["AmberRoofAnchor"]
    assert pin.parent == s["AmberRoof"].parent and all(pin.lock_location) and not pin.animation_data
    assert max(abs(x - y) for x, y in zip(anchor["xyz"], pin.location)) < 1e-6
    mat = s["AmberRoof"].data.materials[0].node_tree
    sock = next(n for n in mat.nodes if n.label == "Tracked contact point").inputs[1]
    assert max(abs(x - y) for x, y in zip(sock.default_value, pin.location)) < 1e-6
    assert not any(
        fc.data_path == sock.path_from_id("default_value")
        for fc in mat.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
    )
    target_body = s["AmberBody"]
    fields = [
        fc
        for fc in target_body.animation_data.action.layers[0].strips[0].channelbags[0].fcurves
        if fc.data_path.startswith('modifiers["Cab.')
    ]
    assert len(fields) == 13
    for fc in fields:
        subs = [kp for kp in fc.keyframe_points if abs(kp.co[0] - round(kp.co[0])) > 0.001]
        assert len(subs) == 33 and all(abs(kp.co[1]) < 1e-7 for kp in subs)
        assert fc.evaluate(1053.5) == 0 and fc.evaluate(1068.5) == 0
    if mode == "close":
        assert s.use_preview_range and (s.frame_preview_start, s.frame_preview_end) == (1033, 1068)
    data[mode] = {}
    for f in [5, 14, 17, 330, 338, 341, 704, 705, 1043, 1050, 1053, 1054, 1061, 1063]:
        s.frame_set(f)
        g = bpy.context.evaluated_depsgraph_get()
        a = s["AmberBody"].evaluated_get(g)
        b = s["AmberRaw"].evaluated_get(g)
        assert len(a.data.vertices) == len(b.data.vertices)
        delta = max(
            ((u.co - v.co).length * 500 for u, v in zip(a.data.vertices, b.data.vertices)), default=0.0
        )
        if f in (14, 338, 1061, 1063):
            assert delta > 5
        if f == 1054:
            assert 0.25 < delta < 2.5
        if f in (5, 17, 330, 341, 704, 705, 1043, 1050, 1053):
            assert delta < 0.001
        data[mode][f] = [round(delta, 4), not s["AmberRoof"].hide_render]
assert data["V107"] == data["close"]
data["missing_files"] = 0
target.write_text(json.dumps(data, ensure_ascii=False, indent=2))
print("PASS", len(data))
