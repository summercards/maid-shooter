from pathlib import Path
p=Path(__file__).resolve().parent/"animate_v033.py"
s=p.read_text("utf-8")
s=s.replace('action.name="背面射击｜V033 发饰随动循环"','''# Use the V032 atlas layout. Only rear-hair color under the ribbon is repaired.
atlas=bpy.data.images.load(str(out/"live2d_head_atlas_v033.png"))
old_atlas=bpy.data.images["live2d_head_atlas_v032.png"]
atlas.colorspace_settings.name=old_atlas.colorspace_settings.name
atlas.alpha_mode=old_atlas.alpha_mode
atlas.pack()
atlas.filepath="//制作过程/live2d_reference_20261202/v033/live2d_head_atlas_v033.png"
atlas.packed_files[0].filepath=atlas.filepath
for mat in bpy.data.materials:
    if mat.use_nodes:
        for node in mat.node_tree.nodes:
            if node.type=="TEX_IMAGE" and node.image==old_atlas:
                node.image=atlas
for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=="IMAGE_EDITOR" and a.spaces.active.image==old_atlas:
            a.spaces.active.image=atlas
old_atlas.use_fake_user=True
action.name="背面射击｜V033 发饰随动循环"''')
s=s.replace('pb.rotation_euler.z=radians(degrees)','pb.rotation_euler.z=radians(degrees*(.83 if name.startswith("hair_bow_") else 1.))')
p.write_text(s,"utf-8")
