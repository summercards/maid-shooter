from pathlib import Path
import bpy

root = Path(__file__).resolve().parent
scene = bpy.context.scene
palette = {
    "skirt_back": (.1,.18,.85,1), "skirt_front": (.55,.06,.06,1), "skirt_edge": (.58,.15,.68,1),
    "skirt_lace": (.93,.93,.87,1), "skirt_bow": (.38,.12,.31,1), "pelvis":(.07,.49,.2,1),
    "leg_left": (1.,.41,.18,1), "leg_right": (1.,.72,.20,1),
}
for obj in scene.objects:
    if "layer_id" not in obj:
        continue
    emission, = [node for node in obj.active_material.node_tree.nodes if node.type=="EMISSION"]
    socket=emission.inputs["Color"]
    for link in list(socket.links):
        obj.active_material.node_tree.links.remove(link)
    socket.default_value = palette.get(obj["layer_id"],(.34,.35,.38,1))
for frame in (1,45,53):
    scene.frame_set(frame)
    scene.render.filepath=str(root/f"validity_id_{frame}.png")
    bpy.ops.render.render(write_still=True)

