"""Export the active Blender character Action as a skeleton-only FBX."""

import sys
from pathlib import Path

import bpy
from mathutils import Matrix


def key_pose(rig, frame):
    for bone in rig.pose.bones:
        rotation = {
            "QUATERNION": "rotation_quaternion",
            "AXIS_ANGLE": "rotation_axis_angle",
        }.get(bone.rotation_mode, "rotation_euler")
        for path in ("location", rotation, "scale"):
            bone.keyframe_insert(path, frame=frame, group=bone.name)


def export_action(filepath):
    scene = bpy.context.scene
    rig = scene.get("CharacterRig")
    if (
        rig is None
        or rig.type != "ARMATURE"
        or not rig.animation_data
        or not rig.animation_data.action
    ):
        raise ValueError(
            "Open a character animation file and select its Action before exporting."
        )
    if rig.mode != "OBJECT":
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    filepath.parent.mkdir(parents=True, exist_ok=True)
    # A skeleton-only FBX has no skin cluster to supply a separate bind pose.
    # Supply its rest TRS outside the clip range, while sampling the real keys inside it.
    ad = rig.animation_data
    original = ad.action
    slot = ad.action_slot
    current = scene.frame_current
    # View is a discrete object property. Carry it in the free Z axis of
    # the non-deforming MaterialFrame control so the FBX stands alone.
    views = []
    for f in range(scene.frame_start, scene.frame_end + 1):
        scene.frame_set(f)
        assert (
            abs(rig.pose.bones["MaterialFrame"].location.z - round(rig["View"])) < 1e-4
        )
        views.append((f, int(rig["View"])))
    temporary = original.copy()
    try:
        ad.action = temporary
        ad.action_slot = temporary.slots[slot.identifier]
        ctrl = rig.pose.bones["MaterialFrame"]
        for f, view in views:
            ctrl.location.z = view
            ctrl.keyframe_insert("location", index=2, frame=f, group="MaterialFrame")
        scene.frame_set(scene.frame_start)
        key_pose(rig, scene.frame_start)
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        key_pose(rig, scene.frame_start - 1)
        scene.frame_set(scene.frame_start - 1)
        result = bpy.ops.export_scene.fbx(
            filepath=str(filepath),
            use_selection=True,
            object_types={"ARMATURE"},
            axis_forward="-Z",
            axis_up="Y",
            primary_bone_axis="Y",
            secondary_bone_axis="X",
            add_leaf_bones=False,
            use_armature_deform_only=False,
            bake_anim=True,
            bake_anim_use_all_bones=True,
            bake_anim_use_all_actions=False,
            bake_anim_use_nla_strips=False,
            bake_anim_force_startend_keying=True,
            bake_anim_step=1.0,
            bake_anim_simplify_factor=0.0,
        )
    finally:
        ad.action = original
        ad.action_slot = slot
        bpy.data.actions.remove(temporary)
        scene.frame_set(current)
    if result != {"FINISHED"}:
        raise RuntimeError(f"FBX export failed: {result}")


if __name__ == "__main__":
    clip_file = Path(bpy.data.filepath)
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    output = (
        Path(args[0])
        if args
        else clip_file.parent.parent / "Export" / (clip_file.stem + ".fbx")
    )
    export_action(output)
