"""Keyframe curve editing, snappy combat easing profiles, floor-grounding solver, procedural motion, and NLA layering."""

from __future__ import annotations

import math
from typing import Any, Callable

try:
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore
except ImportError:
    bpy = None  # type: ignore
    Vector = None  # type: ignore

from .common import deg_to_rad_vec, get_object


# Authentic Roblox / Anime combat easing profiles (beats uniform mushy Bezier!)
COMBAT_BEAT_PROFILES: dict[str, tuple[str, str]] = {
    "anticipation": ("CUBIC", "EASE_IN_OUT"),
    "windup": ("QUINT", "EASE_IN"),
    "strike": ("EXPO", "EASE_OUT"),
    "snap": ("QUINT", "EASE_OUT"),
    "hitstop": ("CONSTANT", "AUTO"),
    "recoil": ("BACK", "EASE_OUT"),
    "fall": ("QUAD", "EASE_IN"),
    "bounce": ("BOUNCE", "EASE_OUT"),
    "settle": ("QUAD", "EASE_IN_OUT"),
    "linear": ("LINEAR", "AUTO"),
}


def _apply_fcurve_interpolation(
    obj: Any,
    data_path_prefix: str,
    frame: int,
    interpolation: str,
    easing: str,
) -> None:
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fcurve in obj.animation_data.action.fcurves:
        if data_path_prefix and not fcurve.data_path.startswith(data_path_prefix):
            continue
        for kp in fcurve.keyframe_points:
            if abs(kp.co.x - frame) < 0.05:
                try:
                    kp.interpolation = interpolation.upper()
                except TypeError:
                    kp.interpolation = "BEZIER"
                try:
                    kp.easing = easing.upper()
                except TypeError:
                    pass


def handle_set_keyframes(params: dict[str, Any]) -> dict[str, Any]:
    """Insert object or pose-bone keyframes with explicit interpolation and easing."""
    obj = get_object(params["object_name"])
    bone_name = params.get("bone_name")
    keyframes = params.get("keyframes", [])
    if not keyframes:
        raise ValueError("keyframes list cannot be empty")

    target = obj
    dp_prefix = ""
    if bone_name:
        if obj.type != "ARMATURE":
            raise ValueError(f"Object {obj.name!r} is not an ARMATURE; cannot keyframe bone {bone_name!r}")
        pbone = obj.pose.bones.get(bone_name)
        if pbone is None:
            raise KeyError(f"Bone {bone_name!r} not found on armature {obj.name!r}")
        pbone.rotation_mode = "XYZ"
        target = pbone
        dp_prefix = f'pose.bones["{bone_name}"].'

    inserted = 0
    for kf in keyframes:
        frame = int(kf["frame"])
        beat = kf.get("beat")
        if beat and beat.lower() in COMBAT_BEAT_PROFILES:
            interp, easing = COMBAT_BEAT_PROFILES[beat.lower()]
        else:
            interp = kf.get("interpolation", "BEZIER")
            easing = kf.get("easing", "AUTO")

        if "location" in kf and kf["location"] is not None:
            target.location = tuple(float(v) for v in kf["location"])
            target.keyframe_insert(data_path="location", frame=frame)
            _apply_fcurve_interpolation(obj, f"{dp_prefix}location", frame, interp, easing)
            inserted += 1

        if "rotation_deg" in kf and kf["rotation_deg"] is not None:
            target.rotation_euler = deg_to_rad_vec(kf["rotation_deg"])
            target.keyframe_insert(data_path="rotation_euler", frame=frame)
            _apply_fcurve_interpolation(obj, f"{dp_prefix}rotation_euler", frame, interp, easing)
            inserted += 1

        if "scale" in kf and kf["scale"] is not None:
            s = kf["scale"]
            target.scale = (float(s), float(s), float(s)) if isinstance(s, (int, float)) else tuple(float(v) for v in s)
            target.keyframe_insert(data_path="scale", frame=frame)
            _apply_fcurve_interpolation(obj, f"{dp_prefix}scale", frame, interp, easing)
            inserted += 1

    action_name = params.get("action_name")
    if action_name and obj.animation_data and obj.animation_data.action:
        obj.animation_data.action.name = action_name

    return {
        "object_name": obj.name,
        "bone_name": bone_name,
        "action_name": obj.animation_data.action.name if (obj.animation_data and obj.animation_data.action) else None,
        "keyframes_inserted": inserted,
    }


def handle_apply_combat_easing_profile(params: dict[str, Any]) -> dict[str, Any]:
    """Apply snappy Roblox/anime easing curves (EXPO, QUINT, CONSTANT hitstops, BACK recoil) across objects by beat frame.

    `beats`: list of `{"frame": int, "style": "anticipation"|"windup"|"strike"|"snap"|"hitstop"|"recoil"|"fall"|"bounce"|"settle"}`
    Note: In Blender, keyframe `i`'s interpolation controls the segment FROM frame `i` TO frame `i+1`.
    """
    object_names = params.get("object_names", [])
    beats = params.get("beats", [])
    if not object_names or not beats:
        raise ValueError("Both object_names and beats must be non-empty")

    updated_keys = 0
    for name in object_names:
        obj = get_object(name)
        if not obj.animation_data or not obj.animation_data.action:
            continue
        for beat in beats:
            frame = int(beat["frame"])
            style = beat["style"].lower()
            if style not in COMBAT_BEAT_PROFILES:
                raise ValueError(f"Unknown combat beat style: {style!r}. Supported: {sorted(COMBAT_BEAT_PROFILES)}")
            interp, easing = COMBAT_BEAT_PROFILES[style]
            for fc in obj.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - frame) < 0.1:
                        kp.interpolation = interp
                        try:
                            kp.easing = easing
                        except TypeError:
                            pass
                        updated_keys += 1
                fc.update()

    return {
        "object_count": len(object_names),
        "beat_count": len(beats),
        "keyframes_updated": updated_keys,
    }


def handle_solve_ground_and_floor_clamp(params: dict[str, Any]) -> dict[str, Any]:
    """Eliminate floating feet AND underground floor-slicing across an entire animation!

    Evaluates the exact world-space bounding box of `mesh_names` on every frame in
    `[frame_start, frame_end]` and adjusts `root_object.location.z`:
      - mode="ground_snap": pins lowest mesh vertex cleanly onto `floor_z` (zero float & zero penetration)
      - mode="clamp_only": only lifts if `min_z < floor_z` (allows intentional jumps while blocking floor clipping)
    """
    root = get_object(params["root_object"])
    mesh_names = params.get("mesh_names", [])
    if not mesh_names:
        raise ValueError("mesh_names must contain at least one mesh object belonging to the character")

    floor_z = float(params.get("floor_z", 0.0))
    frame_start = int(params.get("frame_start", bpy.context.scene.frame_start))
    frame_end = int(params.get("frame_end", bpy.context.scene.frame_end))
    mode = params.get("mode", "ground_snap").lower()  # ground_snap | clamp_only
    jump_windows = params.get("jump_windows", [])  # list of [start_f, end_f] where only clamp_only applies

    scene = bpy.context.scene
    prev_frame = scene.frame_current
    mesh_objs = [get_object(m) for m in mesh_names]

    # Pre-sample raw root Z & compute per-frame vertical correction
    adjustments: list[tuple[int, float]] = []
    max_under = 0.0
    max_float = 0.0

    try:
        for f in range(frame_start, frame_end + 1):
            scene.frame_set(f)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            min_z = float("inf")
            for mobj in mesh_objs:
                ev = mobj.evaluated_get(depsgraph)
                mw = ev.matrix_world
                for corner in ev.bound_box:
                    wz = (mw @ Vector(corner)).z
                    if wz < min_z:
                        min_z = wz
            if min_z == float("inf"):
                continue

            if min_z < floor_z:
                max_under = max(max_under, floor_z - min_z)
            elif min_z > floor_z:
                max_float = max(max_float, min_z - floor_z)

            in_jump = any(int(w[0]) <= f <= int(w[1]) for w in jump_windows)
            eff_mode = "clamp_only" if in_jump else mode

            cur_root_z = float(root.evaluated_get(depsgraph).location.z)
            if eff_mode == "ground_snap":
                target_z = cur_root_z + (floor_z - min_z)
                adjustments.append((f, target_z))
            elif min_z < floor_z:
                target_z = cur_root_z + (floor_z - min_z)
                adjustments.append((f, target_z))
            else:
                adjustments.append((f, cur_root_z))

        # Write clean per-frame baked Z curve on root (leaving X and Y untouched!)
        if root.animation_data is None:
            root.animation_data_create()
        if root.animation_data.action is None:
            root.animation_data.action = bpy.data.actions.new(name=f"{root.name}_Action")

        action = root.animation_data.action
        # Remove old location.z fcurve if present so baked grounding is exact
        old_fc = next((fc for fc in action.fcurves if fc.data_path == "location" and fc.array_index == 2), None)
        if old_fc is not None:
            action.fcurves.remove(old_fc)

        z_fc = action.fcurves.new(data_path="location", index=2)
        z_fc.keyframe_points.add(len(adjustments))
        for idx, (f, tz) in enumerate(adjustments):
            kp = z_fc.keyframe_points[idx]
            kp.co = (float(f), float(tz))
            kp.interpolation = "LINEAR"
        z_fc.update()
    finally:
        scene.frame_set(prev_frame)

    return {
        "root_object": root.name,
        "frames_solved": len(adjustments),
        "floor_z": floor_z,
        "max_underground_fixed_m": round(max_under, 4),
        "max_float_fixed_m": round(max_float, 4),
    }


def handle_generate_procedural_motion(params: dict[str, Any]) -> dict[str, Any]:
    """Generate expressive animation curves (anticipation -> snap -> follow-through) for common motions."""
    obj = get_object(params["object_name"])
    motion = params["motion_type"].lower()
    bone_name = params.get("bone_name")
    frame_start = int(params.get("frame_start", 1))
    frame_end = int(params.get("frame_end", 60))
    intensity = float(params.get("intensity", 1.0))

    base_loc = list(obj.location)
    base_rot = [math.degrees(v) for v in obj.rotation_euler]
    duration = max(4, frame_end - frame_start)

    keyframes: list[dict[str, Any]] = []
    if motion == "combat_slash":
        f_windup = frame_start + int(duration * 0.30)
        f_impact = frame_start + int(duration * 0.45)
        f_follow = frame_start + int(duration * 0.65)
        keyframes = [
            {"frame": frame_start, "location": base_loc, "rotation_deg": base_rot, "beat": "anticipation"},
            {
                "frame": f_windup,
                "location": [base_loc[0] - 0.35 * intensity, base_loc[1] + 0.25 * intensity, base_loc[2] + 0.25 * intensity],
                "rotation_deg": [base_rot[0] - 35 * intensity, base_rot[1] - 25 * intensity, base_rot[2] - 75 * intensity],
                "beat": "strike",
            },
            {
                "frame": f_impact,
                "location": [base_loc[0] + 0.65 * intensity, base_loc[1] - 0.55 * intensity, base_loc[2] - 0.1 * intensity],
                "rotation_deg": [base_rot[0] + 25 * intensity, base_rot[1] + 20 * intensity, base_rot[2] + 105 * intensity],
                "beat": "recoil",
            },
            {
                "frame": f_follow,
                "location": [base_loc[0] + 0.72 * intensity, base_loc[1] - 0.60 * intensity, base_loc[2] - 0.16 * intensity],
                "rotation_deg": [base_rot[0] + 32 * intensity, base_rot[1] + 25 * intensity, base_rot[2] + 122 * intensity],
                "beat": "settle",
            },
            {"frame": frame_end, "location": base_loc, "rotation_deg": base_rot, "beat": "settle"},
        ]
    elif motion == "hover_idle":
        steps = max(4, int(params.get("cycles", 2)) * 4)
        for i in range(steps + 1):
            t = i / steps
            f = frame_start + int(round(t * duration))
            angle = t * math.pi * 2.0 * float(params.get("cycles", 2))
            keyframes.append(
                {
                    "frame": f,
                    "location": [base_loc[0], base_loc[1], base_loc[2] + math.sin(angle) * 0.22 * intensity],
                    "rotation_deg": [base_rot[0] + math.cos(angle) * 4.0 * intensity, base_rot[1] + math.sin(angle) * 4.0 * intensity, base_rot[2]],
                    "interpolation": "BEZIER",
                }
            )
    elif motion == "recoil_kick":
        f_kick = frame_start + max(2, int(duration * 0.15))
        f_rebound = frame_start + max(4, int(duration * 0.55))
        keyframes = [
            {"frame": frame_start, "location": base_loc, "rotation_deg": base_rot, "beat": "strike"},
            {
                "frame": f_kick,
                "location": [base_loc[0], base_loc[1] + 0.35 * intensity, base_loc[2] + 0.08 * intensity],
                "rotation_deg": [base_rot[0] + 18 * intensity, base_rot[1], base_rot[2]],
                "beat": "recoil",
            },
            {
                "frame": f_rebound,
                "location": [base_loc[0], base_loc[1] - 0.04 * intensity, base_loc[2] - 0.02 * intensity],
                "rotation_deg": [base_rot[0] - 3 * intensity, base_rot[1], base_rot[2]],
                "beat": "settle",
            },
            {"frame": frame_end, "location": base_loc, "rotation_deg": base_rot, "beat": "settle"},
        ]
    elif motion == "spin_charge":
        f_mid = frame_start + int(duration * 0.7)
        keyframes = [
            {"frame": frame_start, "rotation_deg": base_rot, "scale": [1.0, 1.0, 1.0], "beat": "windup"},
            {
                "frame": f_mid,
                "rotation_deg": [base_rot[0], base_rot[1], base_rot[2] + 720 * intensity],
                "scale": [1.0 + 0.25 * intensity] * 3,
                "beat": "recoil",
            },
            {
                "frame": frame_end,
                "rotation_deg": [base_rot[0], base_rot[1], base_rot[2] + 1080 * intensity],
                "scale": [1.0, 1.0, 1.0],
                "beat": "settle",
            },
        ]
    elif motion == "leap_impact":
        f_crouch = frame_start + int(duration * 0.18)
        f_apex = frame_start + int(duration * 0.55)
        f_land = frame_start + int(duration * 0.80)
        keyframes = [
            {"frame": frame_start, "location": base_loc, "scale": [1.0, 1.0, 1.0], "beat": "anticipation"},
            {
                "frame": f_crouch,
                "location": [base_loc[0], base_loc[1], base_loc[2] - 0.2 * intensity],
                "scale": [1.12, 1.12, 0.82],
                "beat": "strike",
            },
            {
                "frame": f_apex,
                "location": [base_loc[0], base_loc[1] - 1.4 * intensity, base_loc[2] + 1.8 * intensity],
                "scale": [0.9, 0.9, 1.18],
                "beat": "fall",
            },
            {
                "frame": f_land,
                "location": [base_loc[0], base_loc[1] - 2.6 * intensity, base_loc[2]],
                "scale": [1.22, 1.22, 0.75],
                "beat": "recoil",
            },
            {
                "frame": frame_end,
                "location": [base_loc[0], base_loc[1] - 2.6 * intensity, base_loc[2]],
                "scale": [1.0, 1.0, 1.0],
                "beat": "settle",
            },
        ]
    else:
        raise ValueError(
            f"Unknown motion_type: {motion!r}. Supported: combat_slash, hover_idle, recoil_kick, spin_charge, leap_impact."
        )

    res = handle_set_keyframes(
        {
            "object_name": obj.name,
            "bone_name": bone_name,
            "action_name": params.get("action_name", f"{obj.name}_{motion}"),
            "keyframes": keyframes,
        }
    )
    res["motion_type"] = motion
    return res


def handle_nla_layer_action(params: dict[str, Any]) -> dict[str, Any]:
    """Push an Action onto an NLA Track with blending, scaling, and repeat controls."""
    obj = get_object(params["object_name"])
    action_name = params["action_name"]
    action = bpy.data.actions.get(action_name)
    if action is None:
        raise KeyError(f"Action not found: {action_name!r}")

    if obj.animation_data is None:
        obj.animation_data_create()

    track_name = params.get("track_name", f"Track_{action_name}")
    track = obj.animation_data.nla_tracks.new()
    track.name = track_name

    start_frame = int(params.get("start_frame", 1))
    strip = track.strips.new(name=params.get("strip_name", action_name), start=start_frame, action=action)
    strip.blend_type = params.get("blend_type", "REPLACE").upper()
    strip.blend_in = float(params.get("blend_in", 4.0))
    strip.blend_out = float(params.get("blend_out", 4.0))
    strip.repeat = float(params.get("repeat", 1.0))
    strip.scale = float(params.get("scale", 1.0))

    return {
        "object_name": obj.name,
        "track_name": track.name,
        "strip_name": strip.name,
        "frame_start": strip.frame_start,
        "frame_end": strip.frame_end,
    }


def handle_apply_overlapping_action(params: dict[str, Any]) -> dict[str, Any]:
    """Offset non-impact keyframes across a character's joint hierarchy to create fluid kinematic wave & follow-through.

    Hips/pelvis lead (`-1..-2` frames), torso/shoulders drive (`0`), while head, elbows, forearms,
    off-hand, and sword wrist lag (`+1..+2` frames) — without shifting `protected_frames` (exact clashes/stabs).
    """
    object_offsets: dict[str, int] = params.get("object_offsets", {})
    protected = {int(f) for f in params.get("protected_frames", [])}
    min_frame = int(params.get("min_frame", bpy.context.scene.frame_start))
    max_frame = int(params.get("max_frame", bpy.context.scene.frame_end))

    shifted_total = 0
    for obj_name, delta in object_offsets.items():
        d = int(delta)
        if d == 0:
            continue
        obj = get_object(obj_name)
        if not obj.animation_data or not obj.animation_data.action:
            continue
        for fc in obj.animation_data.action.fcurves:
            # Snapshot original keyframe frames so shifts never cause collisions or ordering flips
            orig_xs = [kp.co.x for kp in fc.keyframe_points]
            for idx, kp in enumerate(fc.keyframe_points):
                x = orig_xs[idx]
                xi = int(round(x))
                if xi in protected or xi <= min_frame or xi >= max_frame:
                    continue
                new_x = x + d
                # Clamp safely inside neighbor bounds (at least 1.0 frame clearance)
                lo = (orig_xs[idx - 1] + 1.0) if idx > 0 else float(min_frame + 1)
                hi = (orig_xs[idx + 1] - 1.0) if idx < len(orig_xs) - 1 else float(max_frame - 1)
                if new_x < lo or new_x > hi:
                    continue
                shift = new_x - x
                kp.co.x += shift
                kp.handle_left.x += shift
                kp.handle_right.x += shift
                shifted_total += 1
            fc.update()

    return {
        "objects_processed": len(object_offsets),
        "keyframes_shifted": shifted_total,
        "protected_frames": sorted(protected),
    }


def handle_add_secondary_life_motion(params: dict[str, Any]) -> dict[str, Any]:
    """Layer organic breathing/combat readiness rhythm AND high-frequency clash-struggle / shock tremor.

    Uses non-destructive Blender F-Curve NOISE modifiers (for natural combat breathing/sway) plus
    explicit additive micro-tremor keys during clash-lock or impaled hitstop windows!
    """
    import random

    rng = random.Random(int(params.get("seed", 19)))
    added_breathing = 0
    added_tremor_keys = 0

    # 1. Subtle organic breathing / readiness life via F-Curve NOISE modifier (strength in radians)
    for b_cfg in params.get("breathing", []):
        obj = get_object(b_cfg["object_name"])
        if not obj.animation_data or not obj.animation_data.action:
            continue
        axis = int(b_cfg.get("axis", 0))  # 0=X pitch, 1=Y roll, 2=Z yaw
        amp_rad = math.radians(float(b_cfg.get("amplitude_deg", 2.2)))
        scale = float(b_cfg.get("period_frames", 18.0))
        frame_start = float(b_cfg.get("frame_start", bpy.context.scene.frame_start))
        frame_end = float(b_cfg.get("frame_end", bpy.context.scene.frame_end))

        fc = next(
            (f for f in obj.animation_data.action.fcurves if f.data_path == "rotation_euler" and f.array_index == axis),
            None,
        )
        if fc is None:
            continue
        mod = fc.modifiers.new(type="NOISE")
        mod.scale = scale
        mod.strength = amp_rad
        mod.phase = rng.uniform(0.0, 20.0)
        mod.use_restricted_range = True
        mod.frame_start = frame_start
        mod.frame_end = frame_end
        mod.blend_in = 4.0
        mod.blend_out = 4.0
        added_breathing += 1

    # 2. High-frequency power-struggle / shock tremor during clash holds & impale freezes!
    for tw in params.get("tremor_windows", []):
        f0 = int(tw["frame_start"])
        f1 = int(tw["frame_end"])
        amp_rad = math.radians(float(tw.get("amplitude_deg", 2.4)))
        objs = [get_object(n) for n in tw.get("object_names", [])]
        for obj in objs:
            if not obj.animation_data or not obj.animation_data.action:
                continue
            for axis in tw.get("axes", [0, 1, 2]):
                fc = next(
                    (f for f in obj.animation_data.action.fcurves if f.data_path == "rotation_euler" and f.array_index == int(axis)),
                    None,
                )
                if fc is None:
                    continue
                base_val = fc.evaluate(f0)
                for f in range(f0 + 1, f1):
                    # Alternate crisp micro-tremor around the held clash pose so blades visibly strain!
                    sign = 1.0 if ((f - f0) % 2 == 0) else -1.0
                    jitter = sign * amp_rad * rng.uniform(0.55, 1.0)
                    kp = fc.keyframe_points.insert(float(f), base_val + jitter)
                    kp.interpolation = "LINEAR"
                    added_tremor_keys += 1
                fc.update()

    return {
        "breathing_channels_added": added_breathing,
        "tremor_keyframes_added": added_tremor_keys,
    }


def get_handlers() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "set_keyframes": handle_set_keyframes,
        "apply_combat_easing_profile": handle_apply_combat_easing_profile,
        "apply_overlapping_action": handle_apply_overlapping_action,
        "add_secondary_life_motion": handle_add_secondary_life_motion,
        "solve_ground_and_floor_clamp": handle_solve_ground_and_floor_clamp,
        "generate_procedural_motion": handle_generate_procedural_motion,
        "nla_layer_action": handle_nla_layer_action,
    }
