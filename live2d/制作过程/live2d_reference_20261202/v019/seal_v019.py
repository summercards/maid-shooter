from pathlib import Path
import bpy,hashlib,json
p=Path(bpy.data.filepath)
s=bpy.context.scene
assert p.name=="live2d_reference_puppet_v019.blend"
textures={n.image for o in s.objects if o.type=="MESH" for m in o.data.materials if m and m.node_tree
          for n in m.node_tree.nodes if n.type=="TEX_IMAGE" and n.image}
picture,=textures
fingerprint=hashlib.sha256(bytes(picture.packed_file.data)).hexdigest()
assert fingerprint==s["主贴图 SHA256"]
picture.filepath="//live2d_reference_atlas_v018.png"
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True,relative_remap=False)
print(json.dumps({"sealed":p.name,"external_reference":picture.filepath,"frame":s.frame_current}))

