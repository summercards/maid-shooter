"""Export all character views, skins, UVs, FX morphs and gate descriptors in a self-contained GLB."""

import json
import struct
from pathlib import Path

import bpy
import numpy as np

P = Path(__file__).resolve().parents[1]


def drivers(block):
    ad = block.animation_data
    if not ad:
        return []
    return [
        dict(
            path=fc.data_path,
            index=fc.array_index,
            expression=fc.driver.expression,
            variables={v.name: v.targets[0].data_path for v in fc.driver.variables},
        )
        for fc in ad.drivers
    ]


def export_base(path):
    s = bpy.context.scene
    r = s["CharacterRig"]
    assert not bpy.data.actions and not bpy.data.libraries
    bpy.ops.object.select_all(action="DESELECT")
    r.select_set(True)
    bpy.context.view_layer.objects.active = r
    s.frame_set(1)
    bpy.context.view_layer.update()
    g = bpy.context.evaluated_depsgraph_get()
    items = [o for o in s.objects if o.type == "MESH" and o.parent == r]
    gates = {
        o.name: dict(
            initial=bool(len(o.evaluated_get(g).data.vertices)),
            view=o["view"],
            object_drivers=drivers(o),
            shape_drivers=drivers(o.data.shape_keys) if o.data.shape_keys else [],
        )
        for o in items
    }
    for o in items:
        o.hide_set(False)
        o.select_set(True)
        for m in list(o.modifiers):
            if m.type == "MASK":
                m.driver_remove("invert_vertex_group")
                o.modifiers.remove(m)
        a = np.ones((len(o.data.vertices), 4), "f")
        if not gates[o.name]["initial"]:
            a[:, 3] = 0
        col = o.data.color_attributes.new(
            name="InitialVisibility", type="FLOAT_COLOR", domain="POINT"
        )
        col.data.foreach_set("color", a.ravel())
        o.data.color_attributes.active_color = col
        o["initial_visible"] = gates[o.name]["initial"]
    for m in bpy.data.materials:
        if "material_ID" not in m:
            continue
        idx = m["material_ID"]
        t = m.node_tree
        t.nodes.clear()

        def tex(filename, uvname):
            im = t.nodes.new("ShaderNodeTexImage")
            im.image = bpy.data.images[filename]
            uv = t.nodes.new("ShaderNodeUVMap")
            uv.uv_map = uvname
            t.links.new(uv.outputs[0], im.inputs[0])
            return im

        base = tex(
            f"Rosalia_{idx + 1}_Color.png" if idx < 2 else "Rosalia_FX.png", "AtlasUV"
        )
        p = t.nodes.new("ShaderNodeBsdfPrincipled")
        t.links.new(base.outputs[0], p.inputs["Base Color"])
        t.links.new(base.outputs[1], p.inputs["Alpha"])
        p.inputs["Roughness"].default_value = 0.93
        if idx < 2:
            normal = tex("Rosalia_Normal.png", "NormalUV")
            n = t.nodes.new("ShaderNodeNormalMap")
            n.uv_map = "NormalUV"
            t.links.new(normal.outputs[0], n.inputs["Color"])
            t.links.new(n.outputs[0], p.inputs["Normal"])
        t.links.new(p.outputs[0], t.nodes.new("ShaderNodeOutputMaterial").inputs[0])
    bpy.context.view_layer.update()
    bpy.ops.export_scene.gltf(
        filepath=str(path),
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
    blob = path.read_bytes()
    size = struct.unpack_from("<I", blob, 12)[0]
    data = json.loads(blob[20 : 20 + size])
    tail = blob[20 + size :]
    order = sorted(
        range(len(data["materials"])),
        key=lambda i: data["materials"][i]["extras"]["material_ID"],
    )
    data["materials"] = [data["materials"][i] for i in order]
    for m in data["materials"]:
        m.update(alphaMode="BLEND", doubleSided=True)
    for m in data["meshes"]:
        for prim in m["primitives"]:
            prim["material"] = order.index(prim["material"])
    data["asset"]["extras"] = dict(
        character="Rosalia", fps=24, defaultView="L", partGates=gates
    )
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()
    raw += b" " * (-len(raw) % 4)
    path.write_bytes(
        struct.pack(
            "<4sIII4s", b"glTF", 2, 20 + len(raw) + len(tail), len(raw), b"JSON"
        )
        + raw
        + tail
    )
    (P / "Review/Checks/GLB部件驱动.json").write_text(
        json.dumps(gates, ensure_ascii=False, indent=2)
    )


if __name__ == "__main__":
    export_base(P / "Export/Rosalia_Base.glb")
