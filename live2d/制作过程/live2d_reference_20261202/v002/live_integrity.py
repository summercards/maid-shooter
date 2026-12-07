import bpy
import json
summary = {"active": bpy.context.scene.name, "scenes": [], "screen": [a.type for a in bpy.context.screen.areas]}
for scene in bpy.data.scenes:
    parts = [obj for obj in scene.objects if "layer_id" in obj]
    summary["scenes"].append({"name": scene.name, "frame": scene.frame_current, "owner": scene.get("live2d_owner"),
                             "sha": scene.get("layer_manifest_sha256"), "parts": len(parts),
                             "vertices":sum(len(obj.data.vertices) for obj in parts)})
print(json.dumps(summary,ensure_ascii=True))

