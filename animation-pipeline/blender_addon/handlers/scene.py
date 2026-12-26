"""Scene inspection, timeline configuration, preview rendering, and export handlers."""

from __future__ import annotations

import os
from typing import Any, Callable

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None  # type: ignore

from .common import list_pipeline_sockets, set_eevee_engine


def handle_get_scene_state(params: dict[str, Any]) -> dict[str, Any]:
    scene = bpy.context.scene
    objects = []
    for obj in scene.objects:
        objects.append(
            {
                "name": obj.name,
                "type": obj.type,
                "parent": obj.parent.name if obj.parent else None,
                "location": [round(v, 4) for v in obj.location],
                "rotation_euler": [round(v, 4) for v in obj.rotation_euler],
                "scale": [round(v, 4) for v in obj.scale],
                "has_animation": bool(obj.animation_data and obj.animation_data.action),
                "modifiers": [m.name for m in obj.modifiers],
                "asset_id": obj.get("vfx_mcp_asset_id"),
                "is_socket": bool(obj.get("vfx_mcp_socket")),
            }
        )
    return {
        "scene_name": scene.name,
        "fps": scene.render.fps,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "frame_current": scene.frame_current,
        "render_engine": scene.render.engine,
        "active_camera": scene.camera.name if scene.camera else None,
        "object_count": len(objects),
        "objects": objects,
        "sockets": list_pipeline_sockets(),
        "actions": [a.name for a in bpy.data.actions],
    }


def handle_configure_scene(params: dict[str, Any]) -> dict[str, Any]:
    scene = bpy.context.scene
    if params.get("clear_scene"):
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete(use_global=False)

    if "fps" in params:
        scene.render.fps = int(params["fps"])
    if "frame_start" in params:
        scene.frame_start = int(params["frame_start"])
    if "frame_end" in params:
        scene.frame_end = int(params["frame_end"])
    if "resolution_x" in params:
        scene.render.resolution_x = int(params["resolution_x"])
    if "resolution_y" in params:
        scene.render.resolution_y = int(params["resolution_y"])

    engine = params.get("render_engine", "EEVEE").upper()
    if engine == "CYCLES":
        scene.render.engine = "CYCLES"
        if "samples" in params:
            scene.cycles.samples = int(params["samples"])
        if hasattr(scene.cycles, "sample_clamp_indirect"):
            scene.cycles.sample_clamp_indirect = float(params.get("sample_clamp_indirect", 3.0))
    else:
        set_eevee_engine(scene)
        if "samples" in params and hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = int(params["samples"])
        if hasattr(scene.eevee, "use_bloom"):
            scene.eevee.use_bloom = bool(params.get("eevee_bloom", True))
            scene.eevee.bloom_threshold = float(params.get("bloom_threshold", 1.0))
            scene.eevee.bloom_intensity = float(params.get("bloom_intensity", 0.08))
        if hasattr(scene.eevee, "use_ssr"):
            scene.eevee.use_ssr = bool(params.get("eevee_ssr", True))

    # Enable motion blur and AgX color management for cinematic VFX look
    if params.get("motion_blur", True):
        scene.render.use_motion_blur = True
        scene.render.motion_blur_shutter = float(params.get("motion_blur_shutter", 0.5))

    if params.get("color_management", "AgX"):
        try:
            scene.view_settings.view_transform = params.get("color_management", "AgX")
        except TypeError:
            pass

    if "world_color" in params:
        world = scene.world or bpy.data.worlds.new("VFX_World")
        scene.world = world
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        if bg:
            rgba = list(params["world_color"])
            if len(rgba) == 3:
                rgba.append(1.0)
            bg.inputs[0].default_value = rgba
            bg.inputs[1].default_value = float(params.get("world_strength", 0.35))

    return {
        "fps": scene.render.fps,
        "frame_start": scene.frame_start,
        "frame_end": scene.frame_end,
        "render_engine": scene.render.engine,
        "resolution": [scene.render.resolution_x, scene.render.resolution_y],
    }


def handle_render_preview(params: dict[str, Any]) -> dict[str, Any]:
    """Render one or more key frames to PNG so the AI can visually inspect VFX & motion."""
    scene = bpy.context.scene
    output_dir = os.path.abspath(params.get("output_dir", "/tmp/blender_vfx_previews"))
    os.makedirs(output_dir, exist_ok=True)

    # Auto-bake physics/particles before jumping frames so rigid-body shards & sparks NEVER freeze!
    if params.get("bake_before_render", True):
        has_sim = bool(scene.rigidbody_world) or any(len(o.particle_systems) > 0 for o in scene.objects)
        if has_sim:
            if scene.rigidbody_world and scene.rigidbody_world.point_cache:
                scene.rigidbody_world.point_cache.frame_start = scene.frame_start
                scene.rigidbody_world.point_cache.frame_end = scene.frame_end
            try:
                bpy.ops.ptcache.free_bake_all()
                bpy.ops.ptcache.bake_all(bake=True)
            except Exception:
                pass

    frames = params.get("frames")
    if not frames:
        start, end = scene.frame_start, scene.frame_end
        count = max(1, int(params.get("frame_count", 4)))
        if count == 1:
            frames = [scene.frame_current]
        else:
            step = max(1, (end - start) // max(1, count - 1))
            frames = [min(end, start + i * step) for i in range(count)]

    prev_res_x = scene.render.resolution_x
    prev_res_y = scene.render.resolution_y
    prev_pct = scene.render.resolution_percentage
    prev_path = scene.render.filepath
    prev_fmt = scene.render.image_settings.file_format
    prev_frame = scene.frame_current

    rendered_files: list[str] = []
    try:
        scene.render.resolution_x = int(params.get("width", 960))
        scene.render.resolution_y = int(params.get("height", 540))
        scene.render.resolution_percentage = 100
        scene.render.image_settings.file_format = "PNG"

        prefix = params.get("prefix", "preview")
        for f in frames:
            frame_num = int(f)
            scene.frame_set(frame_num)
            filepath = os.path.join(output_dir, f"{prefix}_f{frame_num:04d}.png")
            scene.render.filepath = filepath
            bpy.ops.render.render(write_still=True)
            rendered_files.append(filepath)
    finally:
        scene.render.resolution_x = prev_res_x
        scene.render.resolution_y = prev_res_y
        scene.render.resolution_percentage = prev_pct
        scene.render.filepath = prev_path
        scene.render.image_settings.file_format = prev_fmt
        scene.frame_set(prev_frame)

    return {
        "rendered_frames": frames,
        "files": rendered_files,
        "output_dir": output_dir,
    }


def handle_export_pipeline_asset(params: dict[str, Any]) -> dict[str, Any]:
    """Export the animated scene/asset to GLB, FBX, USD, Alembic, or .blend."""
    filepath = os.path.abspath(params["filepath"])
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    fmt = params.get("format", "GLB").upper()

    if fmt == "GLB":
        bpy.ops.export_scene.gltf(
            filepath=filepath,
            export_format="GLB",
            export_animations=bool(params.get("export_animations", True)),
            export_apply=bool(params.get("apply_modifiers", False)),
        )
    elif fmt == "FBX":
        bpy.ops.export_scene.fbx(
            filepath=filepath,
            bake_anim=bool(params.get("export_animations", True)),
            add_leaf_bones=False,
        )
    elif fmt == "USD":
        bpy.ops.wm.usd_export(
            filepath=filepath,
            export_animation=bool(params.get("export_animations", True)),
        )
    elif fmt == "ALEMBIC":
        bpy.ops.wm.alembic_export(
            filepath=filepath,
            start=bpy.context.scene.frame_start,
            end=bpy.context.scene.frame_end,
        )
    elif fmt == "BLEND":
        bpy.ops.wm.save_as_mainfile(filepath=filepath)
    else:
        raise ValueError(f"Unsupported export format: {fmt!r}. Use GLB, FBX, USD, ALEMBIC, or BLEND.")

    return {"exported": filepath, "format": fmt}


def handle_execute_python(params: dict[str, Any]) -> dict[str, Any]:
    """Escape hatch for advanced custom bpy operations when needed."""
    code = params["code"]
    local_ns: dict[str, Any] = {"bpy": bpy, "result": None}
    exec(code, {"__builtins__": __builtins__, "bpy": bpy}, local_ns)
    return {"result": local_ns.get("result")}


def get_handlers() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "get_scene_state": handle_get_scene_state,
        "configure_scene": handle_configure_scene,
        "render_preview": handle_render_preview,
        "export_pipeline_asset": handle_export_pipeline_asset,
        "execute_python": handle_execute_python,
    }
