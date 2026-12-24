"""Resolve only shared vehicle/debris parts that V109 batched with road paint.
Call with the unmodified V109 blend as the Blender input. Do not save it.
The existing highway, traffic windows, contact shadows and textured bodies
are handled on the GLB side. No authored scene object is mutated here.
"""
import bpy, gzip, json, sys
from pathlib import Path
from mathutils import Vector
dst=Path(__file__).resolve().parents[3]/'live2d/Scenes/Frostline/Assets'
scene=bpy.context.scene
scene.frame_set(1)
groups={}
manifest=[]
for c in bpy.data.collections:
    if c.name[:2] not in ('02','09'):continue
    for o in c.objects:
        if (o.type!='MESH' or o.hide_render or not o.name.startswith(('Traffic •','Wreck ','Shoulder ')) or o.name.endswith('AO')):continue
        center=o.matrix_world @ (sum((Vector(p) for p in o.bound_box),Vector())/8)
        if not 3<=center.y<249:continue
        group='Strip'+str(int((center.y-3)//61.5))
        obj=groups.setdefault(group,dict(pos=[],normal=[],color=[],idx=[],cache={}))
        mesh=o.data
        mesh.calc_loop_triangles()
        world=o.matrix_world.copy()
        normal=world.to_3x3().inverted().transposed()
        begin=len(obj['idx'])
        for face in mesh.loop_triangles:
            mat=mesh.materials[face.material_index]
            if any(n.type=='TEX_IMAGE' and n.image and n.image.name in ('Salvage.jpg','contact.png.001','window.png.001') for n in mat.node_tree.nodes):continue
            rgb=tuple(round(u*255) for u in mat.diffuse_color[:3])
            for i in face.loops:
                v=world @ mesh.vertices[mesh.loops[i].vertex_index].co
                p=tuple(round(a*2048)/2048 for a in (v.x,v.z,-v.y))
                nn=(normal @ mesh.corner_normals[i].vector).normalized()
                norm=tuple(round(a*127) for a in (nn.x,nn.z,-nn.y))
                key=p+norm+rgb
                if key not in obj['cache']:
                    obj['cache'][key]=len(obj['pos'])//3
                    obj['pos'].extend(p)
                    obj['normal'].extend(norm)
                    obj['color'].extend(rgb)
                obj['idx'].append(obj['cache'][key])
        pts=[world @ v.co for v in mesh.vertices]
        manifest.append(dict(object=o.name,group=group,triangles=(len(obj['idx'])-begin)//3,limits=[[round(min(col),6),round(max(col),6)] for col in zip(*pts)]))
assert len(manifest)==60
for key,b in groups.items():
    b.pop('cache')
    print(key,len(b['pos'])//3,len(b['idx'])//3)
with gzip.open(dst/'references.json.gz','wt') as f: json.dump(groups,f,separators=(',',':'))
(dst/'reference-bounds.json').write_text(json.dumps(manifest,indent=1,ensure_ascii=False))
