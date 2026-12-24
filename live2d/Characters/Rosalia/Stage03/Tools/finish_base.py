"""Publish the independent packed lighting master using existing albedo, armature and pose gates."""

import sys
from pathlib import Path

import bpy

P = Path(__file__).resolve().parents[1]
s = bpy.context.scene
d = bpy.data
assert (
    Path(d.filepath).resolve() == P.parent / "Stage02" / "Rosalia_Base.blend"
    and not d.actions
    and not d.libraries
)
assert len(s["CharacterRig"].data.bones) >= 82
bpy.context.preferences.filepaths.save_version = 0
normal = d.images.load(str(P / "Textures/Rosalia_Normal.png"))
normal.colorspace_settings.name = "Non-Color"
normal.pack()
normal.filepath = "//Textures/Rosalia_Normal.png"
for im in d.images:
    if im.source == "FILE" and im.name in ("L.png", "B.png", "R.png"):
        # The editable guides remain packed; keep their external counterpart available in a standalone package.
        path = P / "Art/Poses" / im.name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes((P.parent / "Art/Poses" / im.name).read_bytes())
for p, name in enumerate(("M00_LeftBack", "M01_Right")):
    m = d.materials[name]
    t = m.node_tree

    def node(kind, label, xy):
        n = t.nodes.new("ShaderNode" + kind)
        n.name = label
        n.label = label
        n.location = xy
        return n

    read = node("TexImage", "独立法线", (-520, -450))
    read.image = normal
    uv = node("UVMap", "NormalUV", (-790, -450))
    uv.uv_map = "NormalUV"
    t.links.new(uv.outputs[0], read.inputs[0])
    n = node("NormalMap", "Rosalia · Normal", (-295, -420))
    n.uv_map = "NormalUV"
    n.inputs["Strength"].default_value = 0.95
    t.links.new(read.outputs[0], n.inputs["Color"])
    pigment = next(
        n
        for n in t.nodes
        if n.type == "TEX_IMAGE" and n.image.name.endswith("Color.png")
    )
    shade = node("BsdfDiffuse", "绘制表面受光", (-53, -194))
    t.links.new(pigment.outputs[0], shade.inputs["Color"])
    t.links.new(n.outputs[0], shade.inputs["Normal"])
    alpha = next(n for n in t.nodes if n.type == "MIX_SHADER")
    em = next(n for n in t.nodes if n.type == "EMISSION")
    lit = node("MixShader", "Ambient ink + direct light", (215, 65))
    lit.inputs[0].default_value = 0
    t.links.new(em.outputs[0], lit.inputs[1])
    t.links.new(shade.outputs[0], lit.inputs[2])
    t.links.new(lit.outputs[0], alpha.inputs[2])
    alpha.location = (480, 230)
    next(n for n in t.nodes if n.type == "OUTPUT_MATERIAL").location = (700, 230)
    for o in s.objects:
        if o.type == "MESH" and o.active_material == m:
            uv2 = o.data.uv_layers.new(name="NormalUV", do_init=True)
            for src, dst in zip(o.data.uv_layers["AtlasUV"].data, uv2.data):
                dst.uv = ((src.uv.x + p) / 2, src.uv.y)
            o.data.uv_layers.active_index = 0
sys.path.insert(0, str(P.parent / "Stage02" / "Tools"))
from turn_visibility import configure

assert configure(s["CharacterRig"], s.objects) == 64
s["CharacterRig"]["Stage"] = 3
for lamp in (o for o in s.objects if o.type == "LIGHT"):
    lamp.data.use_shadow = False
bpy.ops.wm.save_as_mainfile(
    filepath=str(P / "Rosalia_Base.blend"), compress=True, relative_remap=False
)
