"""Open saved linked files with scripts disabled and render designated frame numbers."""

import bpy, sys
from pathlib import Path

P = Path(__file__).resolve().parents[1]
out, *args = sys.argv[sys.argv.index("--") + 1 :]
for arg in args:
    name, selection = arg.split(":")
    bpy.ops.wm.open_mainfile(
        filepath=str(P / "Animations" / (name + ".blend")), load_ui=False, use_scripts=False
    )
    s = bpy.context.scene
    r = s["CharacterRig"]
    print("LOAD", s.name, r.override_library.reference.name, r.animation_data.action.name, flush=True)
    for f in range(1, s.frame_end + 1) if selection == "*" else map(int, selection.split(",")):
        s.frame_set(f)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        visible = [
            o.evaluated_get(dg)
            for o in s.objects
            if o.type == "MESH" and len(o.evaluated_get(dg).data.vertices)
        ]
        print(
            "FRAME",
            name,
            f,
            r["View"],
            len(visible),
            [
                (o.name, round(o.color[3], 2), round(o.data.vertices[0].co.x * 500 + 953, 1))
                for o in visible
                if o.name.endswith(("Shorts", "Head.S", "Prop")) or o.get("fx")
            ],
            flush=True,
        )
        s.render.filepath = str(Path(out) / f"{name}_{f:03}.png")
        bpy.ops.render.render(write_still=True)
