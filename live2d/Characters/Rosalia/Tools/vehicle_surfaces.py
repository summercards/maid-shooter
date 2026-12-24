"""Intersect the sampled on-screen shoe and bodice positions with the V107 vehicle surfaces."""
from pathlib import Path
import json,bpy
from mathutils import Vector
P=Path(__file__).resolve().parents[1];D=P/'Review/Car'
s=bpy.context.scene;rows=json.loads((D/'原位替换.json').read_text());results={}
for v,entry in rows.items():
    s.frame_set(entry['frame']);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
    cam=s.camera.evaluated_get(dg);corners=cam.data.view_frame(scene=s)
    xs=[p.x for p in corners];ys=[p.y for p in corners];z=corners[0].z;r=results[v]={}
    for part,data in entry['contacts'].items():
        x,y=data['car_screen_px'];u=x/s.render.resolution_x;vp=1-y/s.render.resolution_y
        ray=cam.matrix_world.to_3x3() @ Vector((min(xs)+u*(max(xs)-min(xs)),min(ys)+vp*(max(ys)-min(ys)),z));ray.normalize()
        start=cam.matrix_world.translation;hits=[]
        for name in ('Lark103 • Deck and roof plan','Lark103 • Stamped liner and rail caps','V104 • Left idle • torso contact on roof','Lark • enamel panels'):
            node=s.objects[name].evaluated_get(dg);inv=node.matrix_world.inverted();direction=(inv.to_3x3()@ray).normalized()
            ok,hit,norm,index=node.ray_cast(inv@start,direction)
            if not ok:continue
            world=node.matrix_world@hit
            hits.append(dict(surface=name,face=index,local_BU=[round(t,5) for t in hit],local_normal=[round(t,5) for t in norm],camera_distance_BU=round((world-start).length,5),hidden=bool(node.hide_render)))
        r[part]=dict(in_camera_frame=bool(0<=u<=1 and 0<=vp<=1),screen_px=[x,y],vehicle_ray_hits=sorted(hits,key=lambda a:a['camera_distance_BU']))
        print('PROJECT',v,part,[(c['surface'],c['face'],c['hidden']) for c in hits])
(D/'车体表面投影.json').write_text(json.dumps(results,ensure_ascii=False,indent=2))
