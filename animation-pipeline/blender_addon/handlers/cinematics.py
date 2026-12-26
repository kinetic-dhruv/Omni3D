"""Cinematic camera directing, multi-impact trauma shake, unified hitstop/time-ramps, and multi-hit anime impact frames."""

from __future__ import annotations

import math
import random
from typing import Any, Callable

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None  # type: ignore

from .common import get_object, link_to_collection


def handle_create_cinematic_camera(params: dict[str, Any]) -> dict[str, Any]:
    """Create a cinematic camera with tracking rig, motion preset, and optional Depth of Field."""
    name = params.get("name", "Cine_Camera")
    preset = params.get("preset", "dolly_in").lower()
    location = list(float(v) for v in params.get("location", [0.0, -7.0, 2.2]))
    target_name = params.get("target_object")
    focal_length = float(params.get("focal_length", 38.0))
    frame_start = int(params.get("frame_start", bpy.context.scene.frame_start))
    frame_end = int(params.get("frame_end", bpy.context.scene.frame_end))

    cam_data = bpy.data.cameras.new(f"{name}_Data")
    cam_data.lens = focal_length
    cam_data.clip_end = 1000.0
    cam_obj = bpy.data.objects.new(name, cam_data)
    cam_obj.location = tuple(location)
    link_to_collection(cam_obj, "Cameras")

    if target_name:
        target_obj = get_object(target_name)
    else:
        target_obj = bpy.data.objects.new(f"{name}_Target", None)
        target_obj.location = tuple(float(v) for v in params.get("target_location", [0.0, 0.0, 1.0]))
        link_to_collection(target_obj, "Cameras")

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target_obj
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    if params.get("use_dof", False):
        cam_data.dof.use_dof = True
        cam_data.dof.focus_object = target_obj
        cam_data.dof.aperture_fstop = float(params.get("fstop", 2.8))

    if preset == "dolly_in":
        cam_obj.location = tuple(location)
        cam_obj.keyframe_insert("location", frame=frame_start)
        cam_obj.location = (location[0] * 0.65, location[1] * 0.55, location[2] * 0.92)
        cam_obj.keyframe_insert("location", frame=frame_end)
    elif preset == "orbit":
        radius = math.hypot(location[0] - target_obj.location.x, location[1] - target_obj.location.y) or 6.0
        arc_deg = float(params.get("orbit_degrees", 90.0))
        steps = 8
        for i in range(steps + 1):
            t = i / steps
            f = frame_start + int(round(t * (frame_end - frame_start)))
            ang = math.radians(-90.0 + arc_deg * t)
            cam_obj.location = (
                target_obj.location.x + math.cos(ang) * radius,
                target_obj.location.y + math.sin(ang) * radius,
                location[2],
            )
            cam_obj.keyframe_insert("location", frame=f)
    elif preset == "crane_up":
        cam_obj.location = (location[0], location[1], max(0.4, location[2] - 1.2))
        cam_obj.keyframe_insert("location", frame=frame_start)
        cam_obj.location = (location[0], location[1] * 0.85, location[2] + 2.2)
        cam_obj.keyframe_insert("location", frame=frame_end)

    if params.get("set_active", True):
        bpy.context.scene.camera = cam_obj

    return {
        "camera_name": cam_obj.name,
        "target_object": target_obj.name,
        "preset": preset,
        "focal_length": focal_length,
        "is_active": bpy.context.scene.camera == cam_obj,
    }


def handle_add_camera_shake(params: dict[str, Any]) -> dict[str, Any]:
    """Bake trauma-decayed procedural camera shake onto a shared camera ShakeRig starting at impact_frame."""
    cam_name = params.get("camera_name") or (bpy.context.scene.camera.name if bpy.context.scene.camera else None)
    if not cam_name:
        raise ValueError("No camera_name provided and no active scene camera found")
    cam = get_object(cam_name)

    impact_frame = int(params.get("impact_frame", 15))
    duration = int(params.get("duration", 12))
    amplitude = float(params.get("amplitude", 0.22))
    seed = int(params.get("seed", 7))

    rig_name = f"{cam.name}_ShakeRig"
    shake_rig = bpy.data.objects.get(rig_name)
    if shake_rig is None:
        shake_rig = bpy.data.objects.new(rig_name, None)
        shake_rig.location = (0.0, 0.0, 0.0)
        link_to_collection(shake_rig, "Cameras")
        prev_parent = cam.parent
        shake_rig.parent = prev_parent
        cam.parent = shake_rig

    rng = random.Random(seed)
    shake_rig.location = (0.0, 0.0, 0.0)
    shake_rig.keyframe_insert("location", frame=max(1, impact_frame - 1))

    for i in range(duration + 1):
        t = i / max(1, duration)
        decay = (1.0 - t) ** 2
        mag = amplitude * decay
        shake_rig.location = (
            rng.uniform(-mag, mag),
            rng.uniform(-mag * 0.4, mag * 0.4),
            rng.uniform(-mag, mag),
        )
        shake_rig.keyframe_insert("location", frame=impact_frame + i)

    shake_rig.location = (0.0, 0.0, 0.0)
    shake_rig.keyframe_insert("location", frame=impact_frame + duration + 1)

    return {
        "camera_name": cam.name,
        "shake_rig": shake_rig.name,
        "impact_frame": impact_frame,
        "duration": duration,
        "amplitude": amplitude,
    }


def _shift_action_after(action: Any, hitstop_frame: int, freeze_frames: int, slowmo_frames: int, slowmo_factor: float) -> None:
    for fcurve in action.fcurves:
        for kp in reversed(fcurve.keyframe_points):
            x = kp.co.x
            if x > hitstop_frame:
                delta = float(freeze_frames)
                if slowmo_frames > 0 and slowmo_factor > 1.0:
                    if x <= hitstop_frame + slowmo_frames:
                        delta += (x - hitstop_frame) * (slowmo_factor - 1.0)
                    else:
                        delta += slowmo_frames * (slowmo_factor - 1.0)
                kp.co.x += delta
                kp.handle_left.x += delta
                kp.handle_right.x += delta
        fcurve.update()


def handle_apply_hitstop_and_time_ramp(params: dict[str, Any]) -> dict[str, Any]:
    """Globally dilate keyframes across objects, shaders, particle emitters, and compositor to keep VFX 100% in sync."""
    object_names = params.get("object_names") or [o.name for o in bpy.context.scene.objects if o.animation_data and o.animation_data.action]
    hitstop_frame = int(params["hitstop_frame"])
    freeze_frames = int(params.get("freeze_frames", 4))
    slowmo_frames = int(params.get("slowmo_frames", 0))
    slowmo_factor = float(params.get("slowmo_factor", 2.0))
    sync_vfx = bool(params.get("sync_vfx", True))

    affected: list[str] = []
    for name in object_names:
        obj = get_object(name)
        if obj.animation_data and obj.animation_data.action:
            _shift_action_after(obj.animation_data.action, hitstop_frame, freeze_frames, slowmo_frames, slowmo_factor)
            affected.append(obj.name)

    if sync_vfx:
        # Also shift shader node-tree actions (Trail_Head, erosion, aura intensity) & particle timings!
        for mat in bpy.data.materials:
            if mat.use_nodes and mat.node_tree and mat.node_tree.animation_data and mat.node_tree.animation_data.action:
                _shift_action_after(mat.node_tree.animation_data.action, hitstop_frame, freeze_frames, slowmo_frames, slowmo_factor)
        for ps in bpy.data.particles:
            if ps.frame_start > hitstop_frame:
                ps.frame_start += freeze_frames
            if ps.frame_end > hitstop_frame:
                ps.frame_end += freeze_frames
        scene = bpy.context.scene
        if scene.use_nodes and scene.node_tree and scene.node_tree.animation_data and scene.node_tree.animation_data.action:
            _shift_action_after(scene.node_tree.animation_data.action, hitstop_frame, freeze_frames, slowmo_frames, slowmo_factor)

    return {
        "hitstop_frame": hitstop_frame,
        "freeze_frames": freeze_frames,
        "slowmo_frames": slowmo_frames,
        "sync_vfx": sync_vfx,
        "affected_objects": affected,
    }


def handle_setup_compositor_vfx(params: dict[str, Any]) -> dict[str, Any]:
    """Build a stylized anime/Roblox Compositor graph: Fog Glow, Chromatic Aberration, and Multi-Hit Impact Frames.

    Supports `impact_frames`: list of ints OR dicts (`{"frame": 28, "style": "flash"|"monochrome", "exposure": 0.45, "dispersion": 0.025}`).
    """
    scene = bpy.context.scene
    scene.use_nodes = True
    tree = scene.node_tree
    nodes = tree.nodes
    links = tree.links
    nodes.clear()

    rl = nodes.new("CompositorNodeRLayers")
    glare = nodes.new("CompositorNodeGlare")
    glare.glare_type = params.get("glare_type", "FOG_GLOW")
    glare.quality = "HIGH"
    glare.threshold = float(params.get("glare_threshold", 1.5))
    glare.mix = float(params.get("glare_mix", 0.0))
    if hasattr(glare, "size"):
        glare.size = int(params.get("glare_size", 7))

    base_disp = float(params.get("chromatic_aberration", 0.007))
    lens = nodes.new("CompositorNodeLensdist")
    lens.use_fit = True
    lens.inputs["Dispersion"].default_value = base_disp

    # Hue/Sat + Bright/Contrast node for crisp 1-2 frame anime monochrome/high-contrast impact frames!
    hsv = nodes.new("CompositorNodeHueSat")
    hsv.inputs["Saturation"].default_value = 1.0

    bc = nodes.new("CompositorNodeBrightContrast")
    bc.inputs["Bright"].default_value = 0.0
    bc.inputs["Contrast"].default_value = float(params.get("base_contrast", 4.0))

    base_exp = float(params.get("base_exposure", 0.0))
    exposure = nodes.new("CompositorNodeExposure")
    exposure.inputs["Exposure"].default_value = base_exp

    # Normalize single `impact_frame` or multi-hit `impact_frames`
    impacts: list[dict[str, Any]] = []
    if params.get("impact_frames"):
        for item in params["impact_frames"]:
            if isinstance(item, int):
                impacts.append({"frame": item, "style": "flash"})
            else:
                impacts.append(dict(item))
    elif params.get("impact_frame") is not None:
        impacts.append(
            {
                "frame": int(params["impact_frame"]),
                "style": params.get("impact_style", "flash"),
                "exposure": float(params.get("impact_flash_exposure", 0.45)),
                "dispersion": float(params.get("impact_dispersion", 0.032)),
            }
        )

    # Sort impacts chronologically and keyframe tight 1-3 frame anime impact punches
    base_contrast = float(params.get("base_contrast", 4.0))
    for imp_cfg in sorted(impacts, key=lambda x: int(x["frame"])):
        imp = int(imp_cfg["frame"])
        istyle = str(imp_cfg.get("style", "flash")).lower()
        flash_exp = float(imp_cfg.get("exposure", 0.45 if istyle == "flash" else 0.35))
        flash_disp = float(imp_cfg.get("dispersion", 0.028 if istyle == "flash" else 0.042))
        hold = int(imp_cfg.get("hold_frames", 1))

        # Baseline just before impact
        exposure.inputs["Exposure"].default_value = base_exp
        exposure.inputs["Exposure"].keyframe_insert("default_value", frame=max(1, imp - 1))
        lens.inputs["Dispersion"].default_value = base_disp
        lens.inputs["Dispersion"].keyframe_insert("default_value", frame=max(1, imp - 1))
        hsv.inputs["Saturation"].default_value = 1.0
        hsv.inputs["Saturation"].keyframe_insert("default_value", frame=max(1, imp - 1))
        bc.inputs["Contrast"].default_value = base_contrast
        bc.inputs["Contrast"].keyframe_insert("default_value", frame=max(1, imp - 1))

        # Peak impact frame(s)
        exposure.inputs["Exposure"].default_value = flash_exp
        exposure.inputs["Exposure"].keyframe_insert("default_value", frame=imp)
        lens.inputs["Dispersion"].default_value = flash_disp
        lens.inputs["Dispersion"].keyframe_insert("default_value", frame=imp)
        if istyle == "monochrome":
            hsv.inputs["Saturation"].default_value = 0.08
            bc.inputs["Contrast"].default_value = 42.0
        else:
            hsv.inputs["Saturation"].default_value = 1.15
            bc.inputs["Contrast"].default_value = 18.0
        hsv.inputs["Saturation"].keyframe_insert("default_value", frame=imp)
        bc.inputs["Contrast"].keyframe_insert("default_value", frame=imp)

        # Crisp snap back to normal after hold
        ret_f = imp + hold
        hsv.inputs["Saturation"].default_value = 1.0
        hsv.inputs["Saturation"].keyframe_insert("default_value", frame=ret_f + 1)
        bc.inputs["Contrast"].default_value = base_contrast
        bc.inputs["Contrast"].keyframe_insert("default_value", frame=ret_f + 1)
        exposure.inputs["Exposure"].default_value = base_exp
        exposure.inputs["Exposure"].keyframe_insert("default_value", frame=ret_f + 3)
        lens.inputs["Dispersion"].default_value = base_disp
        lens.inputs["Dispersion"].keyframe_insert("default_value", frame=ret_f + 4)

    comp = nodes.new("CompositorNodeComposite")

    links.new(rl.outputs["Image"], glare.inputs["Image"])
    links.new(glare.outputs["Image"], lens.inputs["Image"])
    links.new(lens.outputs["Image"], hsv.inputs["Image"])
    links.new(hsv.outputs["Image"], bc.inputs["Image"])
    links.new(bc.outputs["Image"], exposure.inputs["Image"])
    links.new(exposure.outputs["Image"], comp.inputs["Image"])

    return {
        "compositor_enabled": True,
        "glare_type": glare.glare_type,
        "chromatic_aberration": base_disp,
        "impact_frames": [int(i["frame"]) for i in impacts],
    }


def get_handlers() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "create_cinematic_camera": handle_create_cinematic_camera,
        "add_camera_shake": handle_add_camera_shake,
        "apply_hitstop_and_time_ramp": handle_apply_hitstop_and_time_ramp,
        "setup_compositor_vfx": handle_setup_compositor_vfx,
    }
