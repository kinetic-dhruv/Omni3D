"""True 3D Segment-to-Segment Contact Solver, Choreography Gate, and Auto-Synced Multi-Layer Impact VFX Coordinator."""

from __future__ import annotations

from typing import Any, Callable

try:
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore
    from mathutils.geometry import intersect_line_line  # type: ignore
except ImportError:
    bpy = None  # type: ignore
    Vector = None  # type: ignore
    intersect_line_line = None  # type: ignore

from . import cinematics, physics, vfx
from .common import resolve_target_world_location


def _closest_points_on_segments(p1: Any, q1: Any, p2: Any, q2: Any) -> tuple[Any, Any, float]:
    """Return exact closest points (c1 on seg1, c2 on seg2, distance) between two 3D line segments."""
    d1 = q1 - p1
    d2 = q2 - p2
    r = p1 - p2
    a = d1.dot(d1)
    e = d2.dot(d2)
    f = d2.dot(r)

    if a <= 1e-8 and e <= 1e-8:
        return p1.copy(), p2.copy(), float((p1 - p2).length)
    if a <= 1e-8:
        s = 0.0
        t = max(0.0, min(1.0, f / e))
    else:
        c = d1.dot(r)
        if e <= 1e-8:
            t = 0.0
            s = max(0.0, min(1.0, -c / a))
        else:
            b = d1.dot(d2)
            denom = a * e - b * b
            s = max(0.0, min(1.0, (b * f - c * e) / denom)) if abs(denom) > 1e-8 else 0.0
            t = (b * s + f) / e
            if t < 0.0:
                t = 0.0
                s = max(0.0, min(1.0, -c / a))
            elif t > 1.0:
                t = 1.0
                s = max(0.0, min(1.0, (b - c) / a))

    c1 = p1 + d1 * s
    c2 = p2 + d2 * t
    return c1, c2, float((c1 - c2).length)


def _eval_contact(
    frame: int,
    object_a: str | None = None,
    object_b: str | None = None,
    segment_a: list[str] | None = None,
    segment_b: list[str] | None = None,
) -> dict[str, Any]:
    """Evaluate exact 3D contact between two points OR two 3D blade segments (or segment vs point)."""
    if segment_a and len(segment_a) == 2:
        a0 = Vector(resolve_target_world_location(segment_a[0], frame=frame))
        a1 = Vector(resolve_target_world_location(segment_a[1], frame=frame))
        if segment_b and len(segment_b) == 2:
            b0 = Vector(resolve_target_world_location(segment_b[0], frame=frame))
            b1 = Vector(resolve_target_world_location(segment_b[1], frame=frame))
            pa, pb, dist = _closest_points_on_segments(a0, a1, b0, b1)
            mode = "segment_segment"
            label_a = f"{segment_a[0]}..{segment_a[1]}"
            label_b = f"{segment_b[0]}..{segment_b[1]}"
        else:
            pb = Vector(resolve_target_world_location(object_b, frame=frame))
            pa, pb, dist = _closest_points_on_segments(a0, a1, pb, pb)
            mode = "segment_point"
            label_a = f"{segment_a[0]}..{segment_a[1]}"
            label_b = str(object_b)
    else:
        pa = Vector(resolve_target_world_location(object_a, frame=frame))
        pb = Vector(resolve_target_world_location(object_b, frame=frame))
        dist = float((pb - pa).length)
        mode = "point_point"
        label_a = str(object_a)
        label_b = str(object_b)

    diff = pb - pa
    direction = diff.normalized() if dist > 1e-6 else Vector((1.0, 0.0, 0.0))
    midpoint = pa.lerp(pb, 0.5)
    return {
        "frame": int(frame),
        "mode": mode,
        "object_a": label_a,
        "object_b": label_b,
        "location_a": [round(float(v), 4) for v in pa],
        "location_b": [round(float(v), 4) for v in pb],
        "midpoint": [round(float(v), 4) for v in midpoint],
        "distance": round(dist, 4),
        "direction": [round(float(v), 4) for v in direction],
    }


def handle_compute_contact_point(params: dict[str, Any]) -> dict[str, Any]:
    """Evaluate exact 3D world contact point & distance between two points or two 3D segments at `frame`."""
    return _eval_contact(
        frame=int(params["frame"]),
        object_a=params.get("object_a"),
        object_b=params.get("object_b"),
        segment_a=params.get("segment_a"),
        segment_b=params.get("segment_b"),
    )


def handle_verify_choreography_contacts(params: dict[str, Any]) -> dict[str, Any]:
    """Batch-verify planned clashes/stabs (must be <= max_distance) and optional forbidden body clips (must be >= min_distance)."""
    checks = params.get("checks", [])
    forbidden = params.get("forbidden_clip_checks", [])
    strict = bool(params.get("strict", False))

    results: list[dict[str, Any]] = []
    all_passed = True

    for chk in checks:
        info = _eval_contact(
            frame=int(chk["frame"]),
            object_a=chk.get("object_a"),
            object_b=chk.get("object_b"),
            segment_a=chk.get("segment_a"),
            segment_b=chk.get("segment_b"),
        )
        max_dist = float(chk.get("max_distance", 0.35))
        passed = info["distance"] <= max_dist
        if not passed:
            all_passed = False
        info["label"] = chk.get("label", f"contact_f{chk['frame']}")
        info["check_type"] = "contact"
        info["max_distance"] = max_dist
        info["passed"] = passed
        results.append(info)

    for fchk in forbidden:
        min_dist = float(fchk.get("min_distance", 0.32))
        if "frame_start" in fchk and "frame_end" in fchk:
            f0 = int(fchk["frame_start"])
            f1 = int(fchk["frame_end"])
            step = max(1, int(fchk.get("step", 2)))
            worst_info = None
            for f in range(f0, f1 + 1, step):
                cand = _eval_contact(
                    frame=f,
                    object_a=fchk.get("object_a"),
                    object_b=fchk.get("object_b"),
                    segment_a=fchk.get("segment_a"),
                    segment_b=fchk.get("segment_b"),
                )
                if worst_info is None or cand["distance"] < worst_info["distance"]:
                    worst_info = cand
            info = worst_info
        else:
            info = _eval_contact(
                frame=int(fchk["frame"]),
                object_a=fchk.get("object_a"),
                object_b=fchk.get("object_b"),
                segment_a=fchk.get("segment_a"),
                segment_b=fchk.get("segment_b"),
            )
        passed = info["distance"] >= min_dist
        if not passed:
            all_passed = False
        info["label"] = fchk.get("label", f"no_clip_f{info['frame']}")
        info["check_type"] = "no_clip"
        info["min_distance"] = min_dist
        info["passed"] = passed
        results.append(info)

    report = {
        "all_passed": all_passed,
        "check_count": len(results),
        "checks": results,
    }
    if strict and not all_passed:
        failed = [f"{c['label']} (f{c['frame']} dist={c['distance']}m)" for c in results if not c["passed"]]
        raise RuntimeError(f"Choreography contact verification failed: {', '.join(failed)}")
    return report


def handle_spawn_synced_impact_vfx(params: dict[str, Any]) -> dict[str, Any]:
    """Evaluate exact live 3D segment/point contact at `impact_frame` and spawn stylized, coordinated VFX."""
    name = params.get("name", "SyncedImpact")
    impact_frame = int(params["impact_frame"])
    style = params.get("impact_style", "clash").lower()
    primary_color = params.get("primary_color", [1.0, 0.72, 0.22] if style == "clash" else [1.0, 0.14, 0.08])
    core_color = params.get("core_color", [1.0, 0.96, 0.88])
    floor_z = float(params.get("floor_z", 0.04))
    ground_object = params.get("ground_object")

    contact = _eval_contact(
        frame=impact_frame,
        object_a=params.get("source_object"),
        object_b=params.get("target_object"),
        segment_a=params.get("segment_a"),
        segment_b=params.get("segment_b"),
    )
    pb = Vector(contact["location_b"])
    mid = Vector(contact["midpoint"])

    # Impact axis direction (prefer weapon base -> tip for accurate pierce exit vector)
    if params.get("direction"):
        axis_dir = Vector(tuple(float(v) for v in params["direction"])).normalized()
    elif params.get("axis_start_object") and params.get("axis_end_object"):
        ax0 = Vector(resolve_target_world_location(params["axis_start_object"], frame=impact_frame))
        ax1 = Vector(resolve_target_world_location(params["axis_end_object"], frame=impact_frame))
        diff = ax1 - ax0
        axis_dir = diff.normalized() if diff.length > 1e-6 else Vector(contact["direction"])
    else:
        axis_dir = Vector(contact["direction"])

    spawned: dict[str, Any] = {"contact": contact, "style": style}

    if style == "clash":
        # Directional +X-aligned crisp spark spray fanning upward/outward from exact blade crossing!
        spark_dir = Vector((0.0, -0.22, 1.0)).normalized()
        spawned["sparks"] = vfx.handle_create_particle_vfx(
            {
                "name": f"{name}_Sparks",
                "preset": "sparks",
                "location": [mid.x, mid.y, mid.z],
                "direction": [spark_dir.x, spark_dir.y, spark_dir.z],
                "spread": float(params.get("spark_spread", 3.4)),
                "frame_start": impact_frame,
                "frame_end": impact_frame + 2,
                "count": int(params.get("spark_count", 150)),
                "lifetime": int(params.get("spark_lifetime", 14)),
                "speed": float(params.get("spark_speed", 8.5)),
                "color": primary_color,
                "emission_strength": float(params.get("emission_strength", 18.0)),
                "collision_object": ground_object,
            }
        )
        # Snappy 3-5 frame anime clash burst right at the exact blade intersection (keeps blades vivid!)
        spawned["clash_burst"] = vfx.handle_create_clash_burst_vfx(
            {
                "name": f"{name}_ClashBurst",
                "location": [mid.x, mid.y, mid.z],
                "normal": [0.0, -1.0, 0.12],
                "impact_frame": impact_frame,
                "duration": int(params.get("clash_duration", 5)),
                "scale": float(params.get("clash_scale", 0.92)),
                "primary_color": primary_color,
                "core_color": core_color,
                "floor_z": floor_z,
            }
        )
        # Crisp 3-frame starburst core glint right at the metal crossing point!
        spawned["starburst"] = vfx.handle_create_shockwave_vfx(
            {
                "name": f"{name}_Starburst",
                "shape": "starburst",
                "location": [mid.x, mid.y - 0.14, mid.z],
                "normal": [0.0, -1.0, 0.12],
                "impact_frame": impact_frame,
                "duration": int(params.get("ring_duration", 4)),
                "max_radius": float(params.get("contact_ring_radius", 0.85)),
                "core_color": core_color,
                "edge_color": primary_color,
                "emission_strength": 11.0,
                "floor_clip_guard": True,
                "floor_z": floor_z,
            }
        )
        if params.get("ground_shockwave", True):
            spawned["ground_shockwave"] = vfx.handle_create_shockwave_vfx(
                {
                    "name": f"{name}_GroundDisc",
                    "shape": "disc",
                    "location": [mid.x, mid.y, floor_z],
                    "ground_snap": True,
                    "floor_z": floor_z,
                    "impact_frame": impact_frame,
                    "duration": int(params.get("ground_duration", 14)),
                    "max_radius": float(params.get("ground_radius", 3.8)),
                    "core_color": core_color,
                    "edge_color": primary_color,
                    "emission_strength": 12.0,
                }
            )
        spawned["light"] = vfx.handle_create_impact_light(
            {
                "name": f"{name}_Light",
                "location": [mid.x, mid.y - 0.35, mid.z],
                "impact_frame": impact_frame,
                "peak_energy": float(params.get("light_energy", 650.0)),
                "decay_frames": int(params.get("light_decay", 8)),
                "color": primary_color,
            }
        )

    elif style == "pierce":
        exit_offset = float(params.get("exit_offset", 0.38))
        exit_pos = pb + axis_dir * exit_offset

        # 1. Piercing thrust wind-cone blasting out the exit side along exact blade axis!
        spawned["thrust_cone"] = vfx.handle_create_crescent_slash_vfx(
            {
                "name": f"{name}_ThrustCone",
                "shape": "thrust_cone",
                "location": [exit_pos.x, exit_pos.y, exit_pos.z],
                "direction": [axis_dir.x, axis_dir.y, axis_dir.z],
                "frame_start": impact_frame,
                "duration": int(params.get("ring_duration", 12)),
                "length": float(params.get("cone_length", 2.0)),
                "base_radius": 0.42,
                "tip_radius": 0.05,
                "core_color": core_color,
                "edge_color": primary_color,
                "emission_strength": 13.0,
            }
        )
        # 2. Starburst flash right on the exit wound
        spawned["starburst"] = vfx.handle_create_shockwave_vfx(
            {
                "name": f"{name}_ExitStarburst",
                "shape": "starburst",
                "location": [exit_pos.x, exit_pos.y - 0.12, exit_pos.z],
                "normal": [0.0, -1.0, 0.12],
                "impact_frame": impact_frame,
                "duration": 8,
                "max_radius": 1.45,
                "core_color": core_color,
                "edge_color": primary_color,
                "emission_strength": 20.0,
                "floor_clip_guard": True,
                "floor_z": floor_z,
            }
        )
        # 3. High-velocity directional +X crimson exit spark jet!
        spawned["exit_sparks"] = vfx.handle_create_particle_vfx(
            {
                "name": f"{name}_ExitSparks",
                "preset": "sparks",
                "location": [exit_pos.x, exit_pos.y, exit_pos.z],
                "direction": [axis_dir.x, axis_dir.y, axis_dir.z + 0.12],
                "spread": float(params.get("spark_spread", 1.8)),
                "frame_start": impact_frame,
                "frame_end": impact_frame + 5,
                "count": int(params.get("spark_count", 240)),
                "lifetime": int(params.get("spark_lifetime", 26)),
                "speed": float(params.get("spark_speed", 11.0)),
                "color": primary_color,
                "emission_strength": float(params.get("emission_strength", 22.0)),
                "collision_object": ground_object,
            }
        )
        # 4. Stylized alpha-eroding radial ground blast disc (never slices underground!)
        if params.get("ground_shockwave", True):
            spawned["ground_shockwave"] = vfx.handle_create_shockwave_vfx(
                {
                    "name": f"{name}_GroundDisc",
                    "shape": "disc",
                    "location": [pb.x, pb.y, floor_z],
                    "ground_snap": True,
                    "floor_z": floor_z,
                    "impact_frame": impact_frame,
                    "duration": int(params.get("ground_duration", 18)),
                    "max_radius": float(params.get("ground_radius", 5.0)),
                    "core_color": core_color,
                    "edge_color": primary_color,
                    "emission_strength": 13.0,
                }
            )
        # 5. Hidden-until-impact directional exit shards
        if params.get("spawn_shards", True):
            spawned["shards"] = physics.handle_setup_rigid_body_destruction(
                {
                    "name": f"{name}_ExitShards",
                    "location": [exit_pos.x + axis_dir.x * 0.2, exit_pos.y + axis_dir.y * 0.2, exit_pos.z],
                    "direction": [axis_dir.x, axis_dir.y, axis_dir.z],
                    "shard_count": int(params.get("shard_count", 12)),
                    "impact_frame": impact_frame,
                    "blast_strength": float(params.get("blast_strength", 650.0)),
                    "shard_scale": float(params.get("shard_scale", 0.11)),
                    "hidden_until_impact": True,
                    "ground_object": ground_object,
                    "color": primary_color,
                    "emission_strength": 10.0,
                }
            )
        spawned["light"] = vfx.handle_create_impact_light(
            {
                "name": f"{name}_Light",
                "location": [pb.x, pb.y - 0.45, pb.z + 0.1],
                "impact_frame": impact_frame,
                "peak_energy": float(params.get("light_energy", 950.0)),
                "decay_frames": int(params.get("light_decay", 14)),
                "color": primary_color,
            }
        )

    else:  # explosion
        spawned["sparks"] = vfx.handle_create_particle_vfx(
            {
                "name": f"{name}_Sparks",
                "preset": "sparks",
                "location": [mid.x, mid.y, mid.z],
                "frame_start": impact_frame,
                "frame_end": impact_frame + 5,
                "count": int(params.get("spark_count", 260)),
                "lifetime": int(params.get("spark_lifetime", 28)),
                "speed": float(params.get("spark_speed", 9.0)),
                "color": primary_color,
                "emission_strength": 22.0,
                "collision_object": ground_object,
            }
        )
        spawned["ground_shockwave"] = vfx.handle_create_shockwave_vfx(
            {
                "name": f"{name}_GroundDisc",
                "shape": "disc",
                "location": [mid.x, mid.y, floor_z],
                "ground_snap": True,
                "floor_z": floor_z,
                "impact_frame": impact_frame,
                "duration": 18,
                "max_radius": float(params.get("ground_radius", 5.5)),
                "core_color": core_color,
                "edge_color": primary_color,
                "emission_strength": 14.0,
            }
        )
        spawned["light"] = vfx.handle_create_impact_light(
            {
                "name": f"{name}_Light",
                "location": [mid.x, mid.y, mid.z + 0.2],
                "impact_frame": impact_frame,
                "peak_energy": float(params.get("light_energy", 1400.0)),
                "decay_frames": 14,
                "color": primary_color,
            }
        )

    if params.get("camera_shake_amplitude", 0.0) > 0.0:
        spawned["camera_shake"] = cinematics.handle_add_camera_shake(
            {
                "camera_name": params.get("camera_name"),
                "impact_frame": impact_frame,
                "duration": int(params.get("camera_shake_duration", 12)),
                "amplitude": float(params["camera_shake_amplitude"]),
                "seed": impact_frame * 13 + 7,
            }
        )

    return spawned


def get_handlers() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "compute_contact_point": handle_compute_contact_point,
        "verify_choreography_contacts": handle_verify_choreography_contacts,
        "spawn_synced_impact_vfx": handle_spawn_synced_impact_vfx,
    }
