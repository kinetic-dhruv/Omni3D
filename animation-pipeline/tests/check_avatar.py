"""blender -b --factory-startup --python-exit-code 1 -P tests/check_avatar.py"""

from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from blender_addon import build_command_registry

create = build_command_registry()["create_block_avatar"]
scene = bpy.context.scene
origin = (2, 3, 0.5)
for animated in [False, True]:
    result = create({"animate": animated, "location": origin})
    parts = {k: bpy.data.objects[v] for k, v in result["parts"].items()}
    for side in [".L", ".R"]:
        for digit in ("Thumb", "Index", "Middle", "Ring", "Pinky"):
            assert parts[digit + side].parent == parts["Wrist" + side]
    previous = {}
    raised = set()
    for frame in range(1, 146 if animated else 2):
        scene.frame_set(frame)
        graph = bpy.context.evaluated_depsgraph_get()
        planted = False
        for side in [".L", ".R"]:
            # The last ring of each continuous garment must track the distal
            # segment even at maximum flexion, including translated avatars.
            from mathutils import Vector

            for garment, joint, offset in (
                ("Sleeve", "Elbow", 0.314),
                ("Trousers", "Knee", 0.44),
            ):
                obj = parts[garment + side].evaluated_get(graph)
                ring = list(obj.data.vertices)[-24:]
                center = sum((v.co for v in ring), Vector()) / len(ring)
                target = parts[joint + side].matrix_world @ Vector((0, 0, -offset))
                assert (obj.matrix_world @ center - target).length < 1e-4, (
                    frame,
                    side,
                    garment,
                )
            sole = parts["Sole" + side].matrix_world
            assert sole[2][2] > 0.9999
            height = sole.translation.z - 0.037 - origin[2]
            assert height > -1e-5, (frame, side, height)
            planted |= height < 1e-5
            if height > 0.07:
                raised.add(side)
                assert sole.translation.y < previous[side], (frame, side)
            previous[side] = sole.translation.y
            assert 0 <= parts["Knee" + side].rotation_euler.x < 1.65
        assert planted, frame
        if animated and frame == 66:
            assert (
                parts["Wrist.L"].matrix_world.translation.z
                > parts["Shoulder.L"].matrix_world.translation.z
            )
    if animated:
        assert len(raised) == 2
print("Avatar checks passed")
