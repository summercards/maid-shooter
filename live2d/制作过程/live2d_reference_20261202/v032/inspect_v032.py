import bpy
for o in bpy.context.scene.objects:
 if o.type!="MESH" or not o.get("layer_id") or o.get("layer_id")=="head_v032_back":
  print(o.name,o.type,list(o.location),o.hide_viewport,o.hide_render, list(o.dimensions))
o=next(o for o in bpy.context.scene.objects if o.get("layer_id")=="head_v032_back")
m=o.data.materials[0]; print(o.hide_get(),o.hide_viewport,o.hide_render,[(x.name,x.hide_render,x.hide_viewport) for x in o.users_collection])
print([b.name for b in o.data.uv_layers]); print([(n.type,n.name, getattr(n,"uv_map",None),getattr(n,"attribute_name",None),getattr(n,"image",None)) for n in m.node_tree.nodes])
print([(l.from_node.name,l.from_socket.name,l.to_node.name,l.to_socket.name) for l in m.node_tree.links])
print("camera",bpy.context.scene.camera.location[:],bpy.context.scene.camera.data.clip_start,bpy.context.scene.camera.data.clip_end)
print("material slots",[(p.material_index) for p in o.data.polygons][:8],m.use_backface_culling)
