"""Import an Rosalia skeleton FBX and assign its editable Action to the current character."""

import sys
from pathlib import Path

import bpy


def attach_action(path):
    scene = bpy.context.scene
    target = scene.get("CharacterRig")
    if target is None:
        raise ValueError(
            "Open Rosalia_Base.blend or one of its linked animation scenes first."
        )
    existing = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(
        filepath=str(path),
        anim_offset=0,
        ignore_leaf_bones=False,
        automatic_bone_orientation=False,
    )
    imported = set(bpy.data.objects) - existing
    try:
        rigs = [o for o in imported if o.type == "ARMATURE"]
        if (
            len(rigs) != 1
            or not rigs[0].animation_data
            or not rigs[0].animation_data.action
        ):
            raise ValueError("The file must contain one character rig and one action.")
        source = rigs[0]
        if set(source.data.bones.keys()) != set(target.data.bones.keys()):
            raise ValueError("The FBX bone names differ from the model.")
        for bone in source.data.bones:
            other = target.data.bones[bone.name]
            parent = bone.parent.name if bone.parent else ""
            if parent != (other.parent.name if other.parent else ""):
                raise ValueError(f"Bone parent mismatch for {bone.name}")
            error = max(
                abs(a - b)
                for row, ref in zip(bone.matrix_local, other.matrix_local)
                for a, b in zip(row, ref)
            )
            if error > 2e-5:
                raise ValueError(f"Bind pose mismatch for {bone.name}: {error}")
        clip = source.animation_data.action
        clip.name = path.stem
        for bone in target.pose.bones:
            bone.rotation_mode = "QUATERNION"
        chan = clip.layers[0].strips[0].channelbags[0].fcurves
        z = chan.find('pose.bones["MaterialFrame"].location', index=2)
        assert z and len(z.keyframe_points) > 0
        view = chan.new('["View"]', index=0)
        for key in z.keyframe_points:
            f, value = key.co
            assert abs(value - round(value)) < 0.0001 and round(value) in (0, 1, 2)
            view.keyframe_points.insert(f, round(value)).interpolation = "CONSTANT"
        for key in z.keyframe_points:
            key.interpolation = "CONSTANT"
        for fc in chan:
            if '["Flash"]' in fc.data_path:
                for k in fc.keyframe_points:
                    k.interpolation = "CONSTANT"
        anim = target.animation_data_create()
        anim.action = clip
        anim.action_slot = source.animation_data.action_slot
        scene.frame_start, scene.frame_end = map(round, clip.frame_range)
        scene.frame_set(scene.frame_start)
    finally:
        for obj in imported:
            bpy.data.objects.remove(obj, do_unlink=True)
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    return clip


if __name__ == "__main__":
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    if not args:
        raise ValueError("Specify a path to an action FBX after --")
    attach_action(Path(args[0]).resolve())
