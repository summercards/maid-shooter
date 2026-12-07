from pathlib import Path
import traceback

import addon_utils
import bpy

work = Path(__file__).resolve().parent

def connect_review_instance():
    try:
        if not hasattr(bpy.types.Scene, "blendermcp_port"):
            addon_utils.enable("addon", default_set=False, persistent=False)
        scene=bpy.context.scene
        assert scene.name=="Live2D｜背面开枪循环 v004", scene.name
        scene.blendermcp_port=9877
        outcome=bpy.ops.blendermcp.start_server()
        assert 'FINISHED' in outcome
        (work/"mcp_v004_start.log").write_text(f"{scene.name} : 9877",encoding="utf8")
    except Exception:
        (work/"mcp_v004_start.log").write_text(traceback.format_exc(),encoding="utf8")
    return None

bpy.app.timers.register(connect_review_instance, first_interval=0.7)

