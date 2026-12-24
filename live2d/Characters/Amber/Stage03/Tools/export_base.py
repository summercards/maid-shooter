"""Build a self-contained Y-up glTF in memory. Keep all 86 meshes, including initially hidden views."""

import bpy, numpy as np, sys, struct, json
from pathlib import Path

P = Path(__file__).resolve().parents[1]
D = bpy.data
from mathutils import Matrix


def export_base(out):
    s = bpy.context.scene
    r = s["CharacterRig"]
    assert not D.actions and not D.libraries
    out.parent.mkdir(exist_ok=True, parents=True)
    s.frame_set(1)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    objects = [o for o in s.objects if o.type == "MESH"]
    info = {o.name: (len(o.evaluated_get(dg).data.vertices) > 0, list(o.color)) for o in objects}
    assert len(objects) == 86 and sum(v[0] for v in info.values()) == 30
    bpy.ops.object.select_all(action="DESELECT")
    r.select_set(True)
    bpy.context.view_layer.objects.active = r
    for mat in list(D.materials):
        if "MaterialID" not in mat:
            continue
        idx = int(mat["MaterialID"])
        mat.surface_render_method = "BLENDED"
        mat.use_backface_culling = False
        t = mat.node_tree
        t.nodes.clear()

        def node(name):
            return t.nodes.new("ShaderNode" + name)

        def read(filename, layer):
            n = node("TexImage")
            n.image = D.images[filename]
            uv = node("UVMap")
            uv.uv_map = layer
            t.links.new(uv.outputs[0], n.inputs[0])
            return n

        bs = node("BsdfPrincipled")
        bs.inputs["Roughness"].default_value = 0.94
        bs.inputs["Metallic"].default_value = 0
        c = read("Amber_Flash.png" if idx == 2 else "Amber_" + str(idx + 1) + "_Color.png", "AtlasUV")
        t.links.new(c.outputs[0], bs.inputs["Base Color"])
        t.links.new(c.outputs[1], bs.inputs["Alpha"])
        if idx < 2:
            n = read("Amber_Normal.png", "NormalUV")
            nm = node("NormalMap")
            nm.uv_map = "NormalUV"
            nm.inputs[0].default_value = 0.95
            t.links.new(n.outputs[0], nm.inputs["Color"])
            t.links.new(nm.outputs[0], bs.inputs["Normal"])
        t.links.new(bs.outputs[0], node("OutputMaterial").inputs[0])
    specs = {}
    total = 0
    for o in objects:
        o.hide_set(False)
        o.select_set(True)
        me = o.data
        N = len(me.vertices)
        active, col = info[o.name]
        controls = {}
        for mod in list(o.modifiers):
            if mod.type == "ARMATURE":
                continue
            path = mod.path_from_id("strength") if mod.type == "DISPLACE" else None
            if path:
                assert mod.space == "LOCAL" and not mod.texture and mod.mid_level == 0
                vg = o.vertex_groups[mod.vertex_group].index
                wt = np.array([sum(g.weight for g in v.groups if g.group == vg) for v in me.vertices])
                axis = "XYZ".index(mod.direction)
                fc = next(c for c in o.animation_data.drivers if c.data_path == path)
                # A unit target is the field evaluated at strength 128; the FBX controls supply the signed factor.
                controls[mod.name] = (
                    axis,
                    wt,
                    mod.strength,
                    fc.driver.expression,
                    {v.name: v.targets[0].data_path for v in fc.driver.variables},
                )
            o.modifiers.remove(mod)
        o.animation_data_clear()
        if o.get("fx"):
            o.scale = (1, 1, 1)
        if controls:
            basis = o.shape_key_add(name="Basis", from_mix=False)
            values = np.zeros(N * 3, "f")
            basis.data.foreach_get("co", values)
            bind = values.reshape(-1, 3)
            for n, (axis, wt, strength, exp, paths) in controls.items():
                if not np.any(wt):
                    continue
                peak = 128.0
                if n.startswith("Angle."):
                    import re

                    peak = float(re.findall(r"\*([-+]?\d+\.\d+)$", exp)[-1])
                sk = o.shape_key_add(name=n, from_mix=False)
                sk.slider_min = -10
                sk.slider_max = 10
                vs = bind.copy()
                vs[:, axis] += wt * peak
                sk.data.foreach_set("co", vs.ravel())
                sk.value = strength / peak if active else 0.0
                specs.setdefault(o.name, {})[n] = dict(expression=exp, variables=paths, divisor=peak)
                total += 1
        idx = int(me.materials[0]["MaterialID"])
        if idx != 2:
            uv = me.uv_layers.new(name="NormalUV", do_init=True)
            for a, b in zip(me.uv_layers["AtlasUV"].data, uv.data):
                b.uv = ((a.uv.x + idx) * 0.5, a.uv.y)
            me.uv_layers.active_index = 0
        rgba = np.ones((N, 4), "f")
        if active:
            vs = []
            for n in ["Coverage", "Sweep"]:
                a = me.attributes[n]
                assert a.domain == "POINT"
                x = np.empty(N, "f")
                a.data.foreach_get("value", x)
                vs.append(x)
            rgba[:, 3] = np.clip(vs[0] + 14 * col[0], 0, 1) * np.clip(vs[1] + col[3] * 2.6 - 0.8, 0, 1)
        else:
            rgba[:, 3] = 0
        if idx != 2:
            for n in ["Coverage", "Sweep"]:
                me.attributes[n].name = "_" + n.upper()
        att = me.color_attributes.new("BaseCoverage", "FLOAT_COLOR", "POINT")
        att.data.foreach_set("color", rgba.ravel())
        me.color_attributes.active_color = att
        o["initial_visible"] = active
    print("SCENE", len(objects), total, flush=True)
    bpy.context.view_layer.update()
    result = bpy.ops.export_scene.gltf(
        filepath=str(out),
        export_format="GLB",
        use_selection=True,
        export_extras=True,
        export_animations=False,
        export_yup=True,
        export_skins=True,
        export_rest_position_armature=True,
        export_def_bones=False,
        export_all_influences=True,
        export_texcoords=True,
        export_normals=True,
        export_morph=True,
        export_morph_normal=False,
        export_attributes=True,
        export_vertex_color="ACTIVE",
        export_apply=False,
    )
    assert result == {"FINISHED"}
    blob = out.read_bytes()
    size = struct.unpack_from("<I", blob, 12)[0]
    doc = json.loads(blob[20 : 20 + size])
    tail = blob[20 + size :]
    ix = sorted(range(3), key=lambda i: doc["materials"][i]["extras"]["MaterialID"])
    doc["materials"] = [doc["materials"][i] for i in ix]
    for m in doc["materials"]:
        m.update(alphaMode="BLEND", doubleSided=True)
    for mesh in doc["meshes"]:
        for p in mesh["primitives"]:
            p["material"] = ix.index(p["material"])
    doc["asset"]["extras"] = {
        "character": "Amber",
        "source": "Stage03",
        "view": "left",
        "fps": 24,
        "shapeDrivers": "../Source/ShapeDrivers.json",
    }
    raw = json.dumps(doc, ensure_ascii=False, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    out.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 20 + len(raw) + len(tail), len(raw), b"JSON") + raw + tail
    )
    (P / "Source/ShapeDrivers.json").write_text(json.dumps(specs, ensure_ascii=False, indent=1))
    print(
        "PASS",
        len(doc["meshes"]),
        [m["name"] for m in doc["materials"]],
        len(doc["skins"]),
        len(doc["images"]),
        out.stat().st_size,
    )


if __name__ == "__main__":
    export_base(
        Path(sys.argv[sys.argv.index("--") + 1]).resolve()
        if "--" in sys.argv
        else P / "Export/Amber_Base.glb"
    )
