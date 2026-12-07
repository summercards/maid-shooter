import bpy,json
from collections import Counter
from pathlib import Path
p=Path(bpy.data.filepath).parent
patterns=Counter()
for prop in bpy.data.bl_rna.properties:
    if prop.type!="COLLECTION":
        continue
    for item in getattr(bpy.data,prop.identifier):
        if isinstance(item,bpy.types.ID) and getattr(item,"library_weak_reference",None):
            w=item.library_weak_reference
            patterns[(prop.identifier,Path(w.filepath).name,w.is_property_readonly("filepath"))]+=1
s=bpy.context.scene
print(json.dumps({"libraries":[[l.name,l.filepath] for l in bpy.data.libraries],
       "weak_refs":[[a,b,c,n] for (a,b,c),n in patterns.items()],
       "external_image_paths":[[i.name,i.filepath,bool(i.packed_file),i.users] for i in bpy.data.images if i.source in ("FILE","SEQUENCE","MOVIE")],
       "render":s.render.filepath},ensure_ascii=True))

