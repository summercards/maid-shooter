from pathlib import Path
root=Path(__file__).resolve().parent
content=(root.parent/'v016/verify_repaint_v016.py').read_text('utf8')
content=content.replace('live2d_reference_atlas_v016.json','live2d_reference_atlas_v017.json')
content=content.replace('native_qa_v016.json','native_qa_v017.json')
content=content.replace('"renders_atlas"','"renders_candidate"')
i=content.index('for key in ("skirt_front"')
content=content[:i]+'''skirts=("skirt_front","skirt_back","skirt_lace","skirt_lace_back")
keys=(1,4,6,9)
for key in skirts+("skirt_edge","leg_right"):
    previous={o.name:o.hide_render for o in parts.values()}
    for o in parts.values():
        if o!=parts[key]:o.hide_render=True
    for f in keys:
        render(f"{key}_{f:02d}",f)
    for o in parts.values():
        o.hide_render=previous[o.name]
if not baseline:
    for key in skirts:
        part=parts[key]
        old=part.hide_render
        part.hide_render=True
        for f in keys:
            render(f"without_{key}_{f:02d}",f)
        part.hide_render=old
print("Blender skirt verification:",render_dir)
'''
(root/'verify_skirt_v017.py').write_text(content,encoding='utf8')

