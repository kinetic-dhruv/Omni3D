"""Run with blender -b -t 3 -P examples/avatar.py from animation-pipeline."""

import bpy
from pathlib import Path
from mathutils import Vector


from runpy import run_path

create_avatar = run_path(
    str(Path(__file__).resolve().parents[1] / "blender_addon/handlers/avatar.py")
)["create_avatar"]
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.frame_end = 144
sc.render.fps = 24
create_avatar({})
for f, label in [(1, "Idle"), (37, "Wave"), (97, "Walk in place")]:
    sc.timeline_markers.new(label, frame=f)
sc.world = bpy.data.worlds.new("Studio")
sc.world.color = (0.55, 0.65, 0.82)
bpy.ops.mesh.primitive_plane_add(size=200)
floor = bpy.context.object
mat = bpy.data.materials.new("Sky")
mat.diffuse_color = (0.39, 0.61, 0.73, 1)
floor.data.materials.append(mat)
for pos, power in [((-3, -4, 6), 520), ((2, 2, 4), 360)]:
    bpy.ops.object.light_add(type="AREA", location=pos)
    light = bpy.context.object
    light.data.energy = power
    light.data.size = 4
    light.rotation_euler = (
        (Vector((0, 0, 1)) - light.location).to_track_quat("-Z", "Y").to_euler()
    )
bpy.ops.object.camera_add(location=(3, -10, 3.5))
sc.camera = cam = bpy.context.object
cam.rotation_euler = (
    (Vector((0.12, 0, 1.46)) - cam.location).to_track_quat("-Z", "Y").to_euler()
)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 3.56
sc.render.engine = "CYCLES"
sc.cycles.use_denoising = False
sc.cycles.samples = 16
sc.render.use_persistent_data = True
sc.cycles.max_bounces = 2
sc.render.resolution_x = sc.render.resolution_y = 480
sc.render.filepath = "//frames/"
sc.frame_set(66)
bpy.ops.wm.save_as_mainfile(
    filepath=str(Path("examples/Pip.blend").resolve()), compress=True
)
