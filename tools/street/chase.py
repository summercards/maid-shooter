"""Export evaluated V109 transforms and independent Blender projection probes.

blender -b --factory-startup -t 5 live2d/V109_CoastalRun/CoastalRun_V109.blend --python-exit-code 1 -P tools/street/chase.py
"""
import json
from pathlib import Path


def frames(sequence=range(1,336)):
    import bpy
    from mathutils import Matrix, Vector
    from bpy_extras.object_utils import world_to_camera_view
    scene = bpy.context.scene
    camera = scene.camera
    road = bpy.data.objects['Truck • road position']
    truck = bpy.data.objects['Truck • suspension']
    rider = bpy.data.objects['Maid']
    assert scene.render.fps == 24 and camera.name == 'Camera • chase springs'
    assert camera.data.sensor_fit == 'HORIZONTAL' and camera.data.sensor_width == 36
    basis = Matrix(((1,0,0),(0,0,1),(0,-1,0)))

    def pose(obj):
        matrix = obj.matrix_world
        rotation = basis @ matrix.to_3x3().normalized()
        # Blender and Three cameras both look down local -Z. Mesh axes have
        # already been changed to Y-up by the glTF exporter.
        if obj != camera:
            rotation = rotation @ basis.transposed()
        q = rotation.to_quaternion()
        return [*(basis @ (matrix.translation-road.matrix_world.translation)), q.x,q.y,q.z,q.w]

    group = bpy.data.node_groups['Puppet projection • foot contact']
    drift = {}
    for obj in scene.objects:
        if obj.type=='MESH' and 'SceneDepthDrift' in obj.data.attributes:
            offsets = [item.value for item in obj.data.attributes['SceneDepthDrift'].data]
            assert max(offsets)==min(offsets)
            drift[obj.name]=round(offsets[0],6)
    for frame in sequence:
        scene.frame_set(frame)
        row = [*pose(camera),camera.data.lens,camera.data.shift_x,camera.data.shift_y,
               *pose(truck),*pose(rider),road.matrix_world.translation.x,
               rider.pose.bones['MaterialFrame'].location.x*1000,*rider.matrix_world.to_scale()]
        refs = []
        if frame < 249 or frame%10 == 0 or frame>=900:
            for obj,pt in [(rider,(0,0,0)),(rider,(0,0,1.6)),(truck,(.8,2,1.3)),(truck,(-.9,-1.9,.8))]:
                refs.extend(world_to_camera_view(scene,camera,obj.matrix_world@Vector(pt))[:2])
        row.extend(n.outputs[0].default_value for n in group.nodes if n.type=='VALUE')
        yield row,refs,drift


def save(data):
    root = Path(__file__).resolve().parents[2]
    def write(path,rows):
        (root/path).write_text(json.dumps(rows,separators=(',',':'))+'\n')
    poses, probes = {}, {}
    for f,(row,refs,drift) in enumerate(data,1):
        if f>335:break
        assert all(abs(x-1.09)<.00001 for x in row[26:29])
        poses[f]=[round(x,8) for x in row[:26]+row[29:]]
        if refs:probes[f]=[round(x,8) for x in refs]
    write('src/chase.json',dict(scale=1.09,drift=drift,frames=list(poses.values())))
    write('tests/projections.json',probes)


if __name__ == '__main__':
    save(frames())
