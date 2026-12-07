import bpy,hashlib
from pathlib import Path
d=Path(__file__).resolve().parent
root=d.parents[2]
for path in (d/"v028_调整前现场.blend",root/"live2d_reference_puppet_v029.blend"):
  bpy.ops.wm.open_mainfile(filepath=str(path))
  print(path.name,
        [ [i.name,i.users,i.use_fake_user,i.filepath,hashlib.sha256(bytes(i.packed_file.data)).hexdigest()] for i in bpy.data.images if i.packed_file])

