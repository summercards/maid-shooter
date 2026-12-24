"""Publish a separate lit master; the approved motion files stay byte-identical."""

import bpy, sys, os
from pathlib import Path

P = Path(__file__).resolve().parents[1]
s = bpy.context.scene
D = bpy.data
assert not D.actions and not D.libraries and len(s["CharacterRig"].data.bones) == 99
assert Path(D.filepath).parent.name == "Stage02_R08"
bpy.context.preferences.filepaths.save_version = 0


def tex(name, space):
    path = P / "Textures" / ("Amber_" + name + ".png")
    im = D.images.load(str(path))
    im.colorspace_settings.name = space
    im.filepath = "//Textures/" + path.name
    im.use_fake_user = True
    im.pack(data=path.read_bytes(), data_len=path.stat().st_size)
    return im


normal = tex("Normal", "Non-Color")
coverage = tex("Coverage", "Non-Color")
flash = tex("Flash", "sRGB")


def add(t, typ, name, x, y):
    n = t.nodes.new("ShaderNode" + typ)
    n.location = x, y
    n.name = name
    n.label = name
    return n


for i, mname in enumerate(["M00_LeftBack", "M01_Right"]):
    m = D.materials[mname]
    m["MaterialID"] = i
    t = m.node_tree
    uv = t.nodes["UV Map"]
    albedo = t.nodes["Image Texture"]
    mix = t.nodes["Mix Shader"]
    uv.location = -1980, 260
    albedo.location = -1660, 260
    mapp = add(t, "Mapping", "Normal UV • " + str(i), -1610, -105)
    mapp.inputs["Scale"].default_value = (0.5, 1, 1)
    mapp.inputs["Location"].default_value = (0.5 * i, 0, 0)
    t.links.new(uv.outputs[0], mapp.inputs[0])
    read = add(t, "TexImage", "Tangent • 2048 × 1024", -1320, -80)
    read.image = normal
    t.links.new(mapp.outputs[0], read.inputs[0])
    n = add(t, "NormalMap", "Amber · Normal", -1018, -94)
    n.uv_map = "AtlasUV"
    n.inputs["Strength"].default_value = 0.95
    t.links.new(read.outputs[0], n.inputs["Color"])
    shade = add(t, "BsdfDiffuse", "Cloth • diffuse", -737, 0)
    t.links.new(albedo.outputs[0], shade.inputs["Color"])
    t.links.new(n.outputs["Normal"], shade.inputs["Normal"])
    lit = add(t, "MixShader", "Ambient ink + direct light", -428, 170)
    lit.inputs[0].default_value = 0.32
    em = t.nodes["Emission"]
    em.location = -745, 250
    t.links.new(em.outputs[0], lit.inputs[1])
    t.links.new(shade.outputs[0], lit.inputs[2])
    t.links.new(lit.outputs[0], mix.inputs[2])
    mix.location = 190, 464
    t.nodes["Material Output"].location = 476, 464
    t.nodes["Transparent BSDF"].location = -115, 405
    table = add(t, "TexImage", "Reference • per-frame gates", -1970, 1840)
    table.image = coverage
    table.interpolation = "Closest"
    # The per-instance drivers supply continuous coverage at subframes.
    m["CoverageData"] = "Amber_Coverage.png • Timeline.json / Coverage & Sweep"
    m.use_transparency_overlap = False
    if hasattr(m, "use_transparent_shadow"):
        m.use_transparent_shadow = False
# One unlit palette with three separately indexed UV swatches for the existing event geometry.
m = D.materials.new("M02_Flash")
m["MaterialID"] = m["material_ID"] = 2
m.use_nodes = True
t = m.node_tree
t.nodes.clear()
uv = add(t, "UVMap", "EventUV", -680, 0)
uv.uv_map = "AtlasUV"
texnode = add(t, "TexImage", "Event • palette", -480, 0)
texnode.image = flash
texnode.interpolation = "Closest"
em = add(t, "Emission", "Event", -100, 0)
em.inputs[1].default_value = 1.30
dest = add(t, "OutputMaterial", "Surface", 180, 0)
t.links.new(uv.outputs[0], texnode.inputs[0])
t.links.new(texnode.outputs[0], em.inputs[0])
t.links.new(em.outputs[0], dest.inputs[0])
for obj in s.objects:
    if not obj.get("fx"):
        continue
    mesh = obj.data
    attrib = mesh.uv_layers.new(name="AtlasUV")
    for poly in mesh.polygons:
        for j in poly.loop_indices:
            attrib.data[j].uv = ((poly.material_index + 0.5) / 3, 0.5)
        poly.material_index = 0
    mesh.materials.clear()
    mesh.materials.append(m)
for old in list(D.materials):
    if old.name.startswith("Pulse ") and old.users == 0:
        D.materials.remove(old)
for light in [o for o in s.objects if o.type == "LIGHT"]:
    light.data.use_shadow = False
s["CharacterRig"]["Revision"] = "Stage03 • R08 motion · registered normal"
D.texts["Amber · 操作说明"].write(
    "\n第三阶段。角色动画沿用 R08。材质 M00 和 M01 的 Amber · Normal 节点可调法线强度，回挂工具从 MaterialFrame 的局部 Z 还原视角。照明对照及导出说明见包根使用说明。"
)
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(P / "Amber_Base.blend"), compress=True, relative_remap=False)
print(
    "SAVED",
    [(i.name, i.filepath, tuple(i.size), bool(i.packed_file)) for i in D.images if i.source == "FILE"],
)
