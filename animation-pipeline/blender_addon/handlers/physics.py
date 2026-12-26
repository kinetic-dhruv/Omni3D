"""Physics and simulation handlers: non-overlapping directional rigid-body destruction with thick floor collider,
Mantaflow smoke/fire, cloth, and deterministic cache baking."""

from __future__ import annotations

import math
import random
from typing import Any, Callable

try:
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore
except ImportError:
    bpy = None  # type: ignore
    Vector = None  # type: ignore

from .common import assign_material, ensure_material, get_object, link_to_collection, set_active_single
from .vfx import _resolve_contact_or_location


def _ensure_thick_floor_collider(ground_name: str) -> str:
    """Attach a hidden solid BOX passive rigid-body slab underneath thin planes so shards never tunnel."""
    slab_name = f"{ground_name}_RBSlab"
    existing = bpy.data.objects.get(slab_name)
    if existing is not None:
        return existing.name

    ground = get_object(ground_name)
    gz = float(ground.location.z)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ground.location.x, ground.location.y, gz - 0.5))
    slab = bpy.context.active_object
    slab.name = slab_name
    slab.scale = (40.0, 40.0, 1.0)
    link_to_collection(slab, "Physics_Destruction")

    set_active_single(slab)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.rigidbody.object_add(type="PASSIVE")
    slab.rigid_body.collision_shape = "BOX"
    slab.rigid_body.use_margin = True
    slab.rigid_body.collision_margin = 0.0
    slab.rigid_body.friction = 0.72
    slab.rigid_body.restitution = 0.28
    slab.hide_render = True
    slab.hide_viewport = True
    return slab.name


def handle_setup_rigid_body_destruction(params: dict[str, Any]) -> dict[str, Any]:
    """Create a triggered rigid-body destruction burst with visibility gating, non-overlapping spacing,
    thick floor collision, and directional cone blast impulse."""
    name = params.get("name", "Destruction_Burst")
    shard_count = int(params.get("shard_count", 12))
    impact_frame = int(params.get("impact_frame", 20))
    blast_strength = float(params.get("blast_strength", 600.0))
    shard_scale = float(params.get("shard_scale", 0.14))
    hidden_until_impact = bool(params.get("hidden_until_impact", True))

    location, direction = _resolve_contact_or_location(params, frame=impact_frame, default=[0.0, 0.0, 1.0])

    scene = bpy.context.scene
    if scene.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    if scene.rigidbody_world.point_cache:
        scene.rigidbody_world.point_cache.frame_start = scene.frame_start
        scene.rigidbody_world.point_cache.frame_end = scene.frame_end

    ground_name = params.get("ground_object")
    if ground_name:
        _ensure_thick_floor_collider(ground_name)

    shard_mat = None
    if params.get("color"):
        c = list(params["color"])
        while len(c) < 3:
            c.append(1.0)
        rgba = (float(c[0]), float(c[1]), float(c[2]), 1.0)
        shard_mat = ensure_material(f"{name}_ShardMat")
        nodes = shard_mat.node_tree.nodes
        links = shard_mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = rgba
        if "Emission Color" in bsdf.inputs and float(params.get("emission_strength", 0.0)) > 0.0:
            bsdf.inputs["Emission Color"].default_value = rgba
            bsdf.inputs["Emission Strength"].default_value = float(params["emission_strength"])
        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Compute orthonormal basis around `direction` so shards spawn forward in a clean non-overlapping cone
    d_vec = Vector(direction).normalized() if direction is not None else Vector((1.0, 0.0, 0.0))
    up = Vector((0.0, 0.0, 1.0)) if abs(d_vec.z) < 0.9 else Vector((0.0, 1.0, 0.0))
    right = d_vec.cross(up).normalized()
    ortho_up = right.cross(d_vec).normalized()

    rng = random.Random(int(params.get("seed", 42)))
    shards: list[str] = []
    origin = Vector(location)

    for i in range(shard_count):
        # Non-overlapping ring/cone layout forward along +d_vec (prevents initial collision pop-back!)
        ring = i // 6
        angle = (i / max(1, min(6, shard_count))) * math.pi * 2.0 + ring * 0.55
        radial = shard_scale * (1.8 + ring * 1.4) + rng.uniform(0.02, 0.08)
        fwd = shard_scale * (1.2 + ring * 2.0) + rng.uniform(0.0, 0.12)
        pos = origin + d_vec * fwd + (right * math.cos(angle) + ortho_up * math.sin(angle)) * radial

        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=shard_scale * rng.uniform(0.6, 1.15), location=(pos.x, pos.y, pos.z))
        shard = bpy.context.active_object
        shard.name = f"{name}_Shard_{i:02d}"
        shard.scale = (rng.uniform(0.6, 1.3), rng.uniform(0.5, 1.2), rng.uniform(0.4, 1.0))
        set_active_single(shard)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        link_to_collection(shard, "Physics_Destruction")
        if shard_mat is not None:
            assign_material(shard, shard_mat)

        set_active_single(shard)
        bpy.ops.rigidbody.object_add(type="ACTIVE")
        rb = shard.rigid_body
        rb.collision_shape = "CONVEX_HULL"
        rb.mass = rng.uniform(0.4, 1.6)
        rb.friction = 0.6
        rb.restitution = 0.28

        rb.kinematic = True
        rb.keyframe_insert("kinematic", frame=max(1, impact_frame - 1))
        rb.kinematic = False
        rb.keyframe_insert("kinematic", frame=impact_frame)

        if hidden_until_impact and impact_frame > 1:
            shard.hide_render = True
            shard.hide_viewport = True
            shard.keyframe_insert("hide_render", frame=1)
            shard.keyframe_insert("hide_viewport", frame=1)
            shard.keyframe_insert("hide_render", frame=impact_frame - 1)
            shard.keyframe_insert("hide_viewport", frame=impact_frame - 1)
            shard.hide_render = False
            shard.hide_viewport = False
            shard.keyframe_insert("hide_render", frame=impact_frame)
            shard.keyframe_insert("hide_viewport", frame=impact_frame)

        shards.append(shard.name)

    # Directional WIND + focused FORCE blast placed behind the shard cone so shards jet strictly forward along +d_vec!
    blast_loc = origin - d_vec * 0.55
    bpy.ops.object.effector_add(type="WIND", location=(blast_loc.x, blast_loc.y, blast_loc.z))
    blast = bpy.context.active_object
    blast.name = f"{name}_DirectionalBlast"
    blast.rotation_euler = d_vec.to_track_quat("Z", "Y").to_euler()
    blast.field.falloff_type = "CONE"
    blast.field.use_max_distance = True
    blast.field.distance_max = 3.5
    link_to_collection(blast, "Physics_Destruction")

    blast.field.strength = 0.0
    blast.field.keyframe_insert("strength", frame=max(1, impact_frame - 1))
    blast.field.strength = blast_strength
    blast.field.keyframe_insert("strength", frame=impact_frame)
    blast.field.strength = 0.0
    blast.field.keyframe_insert("strength", frame=impact_frame + 5)

    return {
        "destruction_name": name,
        "location": [round(v, 4) for v in location],
        "direction": [round(float(v), 4) for v in d_vec],
        "hidden_until_impact": hidden_until_impact,
        "shard_count": len(shards),
        "shards": shards,
        "blast_field": blast.name,
        "impact_frame": impact_frame,
    }


def handle_setup_smoke_fire_sim(params: dict[str, Any]) -> dict[str, Any]:
    """Set up a Mantaflow smoke/fire simulation domain, animated emitter, and volumetric blackbody shader."""
    name = params.get("name", "VFX_FireSmoke")
    location = tuple(float(v) for v in params.get("location", [0.0, 0.0, 1.0]))
    domain_size = tuple(float(v) for v in params.get("domain_size", [4.0, 4.0, 5.0]))
    flow_type = params.get("flow_type", "BOTH").upper()
    resolution = int(params.get("resolution", 64))
    frame_start = int(params.get("frame_start", 1))
    frame_end = int(params.get("frame_end", 60))

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(location[0], location[1], location[2] + domain_size[2] * 0.35))
    domain = bpy.context.active_object
    domain.name = f"{name}_Domain"
    domain.scale = domain_size
    link_to_collection(domain, "Physics_Fluid")

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=float(params.get("emitter_radius", 0.4)), location=location)
    emitter = bpy.context.active_object
    emitter.name = f"{name}_Emitter"
    emitter.hide_render = True
    link_to_collection(emitter, "Physics_Fluid")

    d_mod = domain.modifiers.new(name="FluidDomain", type="FLUID")
    d_mod.fluid_type = "DOMAIN"
    ds = d_mod.domain_settings
    ds.domain_type = "GAS"
    ds.resolution_max = resolution
    ds.use_adaptive_domain = True
    ds.use_noise = True
    ds.cache_frame_start = frame_start
    ds.cache_frame_end = frame_end

    mat = ensure_material(f"{name}_VolumeMat")
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    vol = nodes.new("ShaderNodeVolumePrincipled")
    vol.inputs["Color"].default_value = (0.22, 0.22, 0.24, 1.0)
    vol.inputs["Density"].default_value = float(params.get("smoke_density", 5.0))
    if "Blackbody Intensity" in vol.inputs:
        vol.inputs["Blackbody Intensity"].default_value = float(params.get("fire_intensity", 3.5))
    if "Temperature" in vol.inputs:
        vol.inputs["Temperature"].default_value = float(params.get("temperature", 1800.0))
    links.new(vol.outputs["Volume"], out.inputs["Volume"])
    assign_material(domain, mat)

    f_mod = emitter.modifiers.new(name="FluidFlow", type="FLUID")
    f_mod.fluid_type = "FLOW"
    fs = f_mod.flow_settings
    fs.flow_type = flow_type
    fs.flow_behavior = "INFLOW"
    fs.fuel_amount = float(params.get("fuel_amount", 1.5))
    fs.temperature = 2.0

    emit_end = int(params.get("emit_end", min(frame_end, frame_start + 15)))
    fs.use_inflow = False
    fs.keyframe_insert("use_inflow", frame=max(1, frame_start - 1))
    fs.use_inflow = True
    fs.keyframe_insert("use_inflow", frame=frame_start)
    fs.use_inflow = False
    fs.keyframe_insert("use_inflow", frame=emit_end)

    return {
        "sim_name": name,
        "domain_object": domain.name,
        "emitter_object": emitter.name,
        "flow_type": flow_type,
        "resolution": resolution,
        "frame_range": [frame_start, frame_end],
    }


def handle_setup_cloth_sim(params: dict[str, Any]) -> dict[str, Any]:
    """Add cloth simulation to a mesh (cape/banner/garment) with optional collision and wind."""
    obj = get_object(params["object_name"])
    cloth_mod = obj.modifiers.new(name="VFX_Cloth", type="CLOTH")
    cs = cloth_mod.settings
    cs.quality = int(params.get("quality", 6))
    cs.mass = float(params.get("mass", 0.3))
    if params.get("pin_vertex_group"):
        cs.vertex_group_mass = params["pin_vertex_group"]

    collider_name = params.get("collider_object")
    if collider_name:
        collider = get_object(collider_name)
        if not any(m.type == "COLLISION" for m in collider.modifiers):
            collider.modifiers.new(name="VFX_Collision", type="COLLISION")

    wind_obj_name = None
    wind_strength = float(params.get("wind_strength", 0.0))
    if wind_strength != 0.0:
        bpy.ops.object.effector_add(type="WIND", location=obj.location)
        wind = bpy.context.active_object
        wind.name = f"{obj.name}_Wind"
        wind.field.strength = wind_strength
        wind.field.noise = float(params.get("wind_turbulence", 2.0))
        link_to_collection(wind, "Physics_Cloth")
        wind_obj_name = wind.name

    return {
        "cloth_object": obj.name,
        "collider_object": collider_name,
        "wind_object": wind_obj_name,
    }


def _write_baked_axis_fcurve(obj: Any, axis_index: int, samples: list[tuple[int, float]]) -> None:
    if obj.animation_data is None:
        obj.animation_data_create()
    if obj.animation_data.action is None:
        obj.animation_data.action = bpy.data.actions.new(name=f"{obj.name}_Action")
    action = obj.animation_data.action
    old_fc = next((fc for fc in action.fcurves if fc.data_path == "location" and fc.array_index == axis_index), None)
    if old_fc is not None:
        action.fcurves.remove(old_fc)
    fc = action.fcurves.new(data_path="location", index=axis_index)
    fc.keyframe_points.add(len(samples))
    for idx, (f, val) in enumerate(samples):
        kp = fc.keyframe_points[idx]
        kp.co = (float(f), float(val))
        kp.interpolation = "LINEAR"
    fc.update()


def handle_solve_character_collisions(params: dict[str, Any]) -> dict[str, Any]:
    """Per-frame 3D floor-anchoring, character-vs-character body capsule separation,
    physics-driven footstep/skid/body-slam ground FX, and full-timeline collision audit.

    Eliminates floating feet, underground floor slicing, and fighter body interpenetration while
    automatically triggering grounded dust ripples, friction skid sparks, and floor-slam impacts.
    """
    from . import cinematics, vfx as vfx_handlers

    characters = params.get("characters", [])
    if not characters:
        raise ValueError("characters list cannot be empty")

    scene = bpy.context.scene
    fps = float(scene.render.fps or 30)
    floor_z = float(params.get("floor_z", 0.0))
    frame_start = int(params.get("frame_start", scene.frame_start))
    frame_end = int(params.get("frame_end", scene.frame_end))
    spawn_fx = bool(params.get("spawn_movement_fx", True))
    skid_speed_threshold = float(params.get("skid_speed_threshold", 2.8))
    ground_object = params.get("ground_object")
    camera_name = params.get("camera_name")
    allow_overlap_windows = params.get("allow_overlap_windows", [])

    prev_frame = scene.frame_current

    # Resolve Blender objects up front
    char_data: list[dict[str, Any]] = []
    for c in characters:
        root = get_object(c["root_object"])
        torso = get_object(c["torso_object"]) if c.get("torso_object") else root
        meshes = [get_object(m) for m in c.get("mesh_names", [])]
        foot_socks = [get_object(s) for s in c.get("foot_sockets", []) if bpy.data.objects.get(s)]
        char_data.append(
            {
                "name": c.get("name", root.name),
                "root": root,
                "torso": torso,
                "meshes": meshes,
                "foot_sockets": foot_socks,
                "radius": float(c.get("radius", 0.56)),
                "mass": max(0.1, float(c.get("mass", 1.0))),
                "jump_windows": c.get("jump_windows", []),
                "skid_color": c.get("skid_color", [0.88, 0.92, 1.0]),
                "dust_color": c.get("dust_color", [0.58, 0.64, 0.76]),
                "root_xy_samples": [],
                "root_z_samples": [],
            }
        )

    body_collisions_resolved = 0
    fx_spawned: dict[str, int] = {"footstep_dust": 0, "skid_sparks": 0, "body_slams": 0}
    max_floor_pen = 0.0
    max_body_overlap = 0.0

    try:
        # ------------------------------------------------------------------
        # PASS 1: Character-vs-Character Capsule Separation (Body Pushback)
        # ------------------------------------------------------------------
        xy_modified = [False] * len(char_data)
        for f in range(frame_start, frame_end + 1):
            scene.frame_set(f)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            in_allowed = any(int(w[0]) <= f <= int(w[1]) for w in allow_overlap_windows)

            # Current evaluated root XY and torso world center
            roots_xy = [Vector((cd["root"].evaluated_get(depsgraph).location.x, cd["root"].evaluated_get(depsgraph).location.y)) for cd in char_data]
            torsos = [cd["torso"].evaluated_get(depsgraph).matrix_world.translation.copy() for cd in char_data]

            if not in_allowed and len(char_data) > 1:
                for i in range(len(char_data)):
                    for j in range(i + 1, len(char_data)):
                        # Only collide if characters overlap vertically
                        if abs(torsos[i].z - torsos[j].z) > 1.35:
                            continue
                        dx = torsos[j].x - torsos[i].x
                        dy = torsos[j].y - torsos[i].y
                        dist = math.hypot(dx, dy)
                        min_sep = char_data[i]["radius"] + char_data[j]["radius"]
                        if dist < min_sep:
                            pen = min_sep - dist
                            nx, ny = (dx / dist, dy / dist) if dist > 1e-5 else (1.0, 0.0)
                            m_i, m_j = char_data[i]["mass"], char_data[j]["mass"]
                            w_i = m_j / (m_i + m_j)
                            w_j = m_i / (m_i + m_j)
                            roots_xy[i].x -= nx * pen * w_i
                            roots_xy[i].y -= ny * pen * w_i
                            roots_xy[j].x += nx * pen * w_j
                            roots_xy[j].y += ny * pen * w_j
                            xy_modified[i] = True
                            xy_modified[j] = True
                            body_collisions_resolved += 1

            for idx, cd in enumerate(char_data):
                cd["root_xy_samples"].append((f, float(roots_xy[idx].x), float(roots_xy[idx].y)))

        for idx, cd in enumerate(char_data):
            if xy_modified[idx]:
                _write_baked_axis_fcurve(cd["root"], 0, [(f, x) for f, x, _ in cd["root_xy_samples"]])
                _write_baked_axis_fcurve(cd["root"], 1, [(f, y) for f, _, y in cd["root_xy_samples"]])

        # ------------------------------------------------------------------
        # PASS 2: Exact Per-Frame Floor Anchoring (Zero Float & Zero Slicing)
        # ------------------------------------------------------------------
        for cd in char_data:
            cd["root_z_samples"] = []
            for f in range(frame_start, frame_end + 1):
                scene.frame_set(f)
                depsgraph = bpy.context.evaluated_depsgraph_get()
                min_z = float("inf")
                for mobj in cd["meshes"]:
                    ev = mobj.evaluated_get(depsgraph)
                    mw = ev.matrix_world
                    for corner in ev.bound_box:
                        wz = (mw @ Vector(corner)).z
                        if wz < min_z:
                            min_z = wz
                cur_z = float(cd["root"].evaluated_get(depsgraph).location.z)
                if min_z == float("inf"):
                    cd["root_z_samples"].append((f, cur_z))
                    continue
                in_jump = any(int(w[0]) <= f <= int(w[1]) for w in cd["jump_windows"])
                if not in_jump or min_z < floor_z:
                    cd["root_z_samples"].append((f, cur_z + (floor_z - min_z)))
                else:
                    cd["root_z_samples"].append((f, cur_z))
            _write_baked_axis_fcurve(cd["root"], 2, cd["root_z_samples"])

        # ------------------------------------------------------------------
        # PASS 3: Full-Timeline Continuous Audit + Ground-Contact Movement FX
        # ------------------------------------------------------------------
        prev_foot_pos: dict[tuple[int, int], Any] = {}
        prev_torso_z: dict[int, float] = {}
        last_step_fx: dict[tuple[int, int], int] = {}
        last_skid_fx: dict[int, int] = {}
        body_slammed: set[int] = set()

        step_events: list[dict[str, Any]] = []
        skid_events: list[dict[str, Any]] = []
        slam_events: list[dict[str, Any]] = []

        for f in range(frame_start, frame_end + 1):
            scene.frame_set(f)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            in_allowed = any(int(w[0]) <= f <= int(w[1]) for w in allow_overlap_windows)

            torso_positions: list[Any] = []
            for ci, cd in enumerate(char_data):
                # Audit floor penetration
                min_z = float("inf")
                for mobj in cd["meshes"]:
                    ev = mobj.evaluated_get(depsgraph)
                    mw = ev.matrix_world
                    for corner in ev.bound_box:
                        wz = (mw @ Vector(corner)).z
                        if wz < min_z:
                            min_z = wz
                if min_z < floor_z:
                    max_floor_pen = max(max_floor_pen, floor_z - min_z)

                tpos = cd["torso"].evaluated_get(depsgraph).matrix_world.translation.copy()
                torso_positions.append(tpos)

                if spawn_fx:
                    # Detect heavy body-slam onto floor (torso dropping rapidly from upright to supine floor level)
                    prev_tz = prev_torso_z.get(ci, tpos.z)
                    vz = (tpos.z - prev_tz) * fps
                    if ci not in body_slammed and prev_tz > floor_z + 0.58 and tpos.z <= floor_z + 0.58 and vz < -0.8:
                        body_slammed.add(ci)
                        slam_events.append({"char": cd, "frame": f, "pos": tpos.copy()})
                    prev_torso_z[ci] = tpos.z

                    # Detect footstep plants & high-speed friction skids from live sole sockets
                    for fi, fsock in enumerate(cd["foot_sockets"]):
                        fpos = fsock.evaluated_get(depsgraph).matrix_world.translation.copy()
                        prev_fp = prev_foot_pos.get((ci, fi))
                        if prev_fp is not None:
                            dv = fpos - prev_fp
                            speed_xy = math.hypot(dv.x, dv.y) * fps
                            h = fpos.z - floor_z
                            prev_h = prev_fp.z - floor_z

                            # Footstep strike onto floor
                            if h <= 0.14 and prev_h > 0.16 and (f - last_step_fx.get((ci, fi), -999)) >= 10:
                                last_step_fx[(ci, fi)] = f
                                step_events.append({"char": cd, "frame": f, "pos": fpos.copy()})

                            # High-speed grounded friction skid (recoil slide or dash brake!)
                            if h <= 0.16 and speed_xy >= skid_speed_threshold and (f - last_skid_fx.get(ci, -999)) >= 16:
                                last_skid_fx[ci] = f
                                skid_dir = Vector((-dv.x, -dv.y, 0.35))
                                if skid_dir.length > 1e-5:
                                    skid_dir.normalize()
                                else:
                                    skid_dir = Vector((0.0, 0.0, 1.0))
                                skid_events.append({"char": cd, "frame": f, "pos": fpos.copy(), "dir": skid_dir})
                        prev_foot_pos[(ci, fi)] = fpos

            # Audit body-vs-body overlap
            if not in_allowed and len(char_data) > 1:
                for i in range(len(char_data)):
                    for j in range(i + 1, len(char_data)):
                        if abs(torso_positions[i].z - torso_positions[j].z) > 1.35:
                            continue
                        dist = math.hypot(torso_positions[j].x - torso_positions[i].x, torso_positions[j].y - torso_positions[i].y)
                        min_sep = char_data[i]["radius"] + char_data[j]["radius"]
                        if dist < min_sep:
                            max_body_overlap = max(max_body_overlap, min_sep - dist)

        # Spawn subtle, physically grounded movement FX (crisp directional dust/grit puffs — NO glowing hula-hoop rings!)
        for idx, ev in enumerate(step_events[:8]):
            cd = ev["char"]
            p = ev["pos"]
            vfx_handlers.handle_create_particle_vfx(
                {
                    "name": f"FootstepDust_{cd['name']}_{idx:02d}_f{ev['frame']}",
                    "preset": "embers",
                    "location": [p.x, p.y, floor_z + 0.03],
                    "direction": [0.0, 0.0, 1.0],
                    "spread": 2.4,
                    "frame_start": ev["frame"],
                    "frame_end": ev["frame"] + 2,
                    "count": 14,
                    "lifetime": 9,
                    "speed": 2.1,
                    "particle_size": 0.014,
                    "color": cd["dust_color"],
                    "emission_strength": 2.2,
                    "collision_object": ground_object,
                }
            )
            fx_spawned["footstep_dust"] += 1

        for idx, ev in enumerate(skid_events[:8]):
            cd = ev["char"]
            p = ev["pos"]
            d = ev["dir"]
            vfx_handlers.handle_create_particle_vfx(
                {
                    "name": f"SkidSparks_{cd['name']}_{idx:02d}_f{ev['frame']}",
                    "preset": "sparks",
                    "location": [p.x, p.y, floor_z + 0.035],
                    "direction": [d.x, d.y, d.z],
                    "spread": 1.3,
                    "frame_start": ev["frame"],
                    "frame_end": ev["frame"] + 2,
                    "count": 26,
                    "lifetime": 9,
                    "speed": 4.6,
                    "particle_size": 0.009,
                    "color": cd["skid_color"],
                    "emission_strength": 10.5,
                    "collision_object": ground_object,
                }
            )
            fx_spawned["skid_sparks"] += 1

        for idx, ev in enumerate(slam_events):
            cd = ev["char"]
            p = ev["pos"]
            vfx_handlers.handle_create_shockwave_vfx(
                {
                    "name": f"BodySlamDust_{cd['name']}_{idx:02d}_f{ev['frame']}",
                    "shape": "disc",
                    "location": [p.x, p.y, floor_z + 0.02],
                    "ground_snap": True,
                    "floor_z": floor_z + 0.02,
                    "impact_frame": ev["frame"],
                    "duration": 10,
                    "max_radius": 2.0,
                    "core_color": [0.75, 0.56, 0.50],
                    "edge_color": cd["dust_color"],
                    "emission_strength": 2.2,
                }
            )
            vfx_handlers.handle_create_particle_vfx(
                {
                    "name": f"BodySlamSparks_{cd['name']}_{idx:02d}_f{ev['frame']}",
                    "preset": "embers",
                    "location": [p.x, p.y, floor_z + 0.08],
                    "direction": [0.0, 0.0, 1.0],
                    "spread": 3.6,
                    "frame_start": ev["frame"],
                    "frame_end": ev["frame"] + 3,
                    "count": 46,
                    "lifetime": 14,
                    "speed": 3.8,
                    "particle_size": 0.015,
                    "color": cd["skid_color"],
                    "emission_strength": 8.5,
                    "collision_object": ground_object,
                }
            )
            if camera_name:
                cinematics.handle_add_camera_shake(
                    {
                        "camera_name": camera_name,
                        "impact_frame": ev["frame"],
                        "duration": 7,
                        "amplitude": 0.12,
                        "seed": ev["frame"] * 17 + 3,
                    }
                )
            fx_spawned["body_slams"] += 1
    finally:
        scene.frame_set(prev_frame)

    return {
        "characters_solved": [cd["name"] for cd in char_data],
        "frame_range": [frame_start, frame_end],
        "body_collisions_resolved": body_collisions_resolved,
        "max_floor_penetration_m": round(max_floor_pen, 5),
        "max_body_overlap_m": round(max_body_overlap, 5),
        "movement_fx_spawned": fx_spawned,
        "audit_passed": (max_floor_pen <= 0.006 and max_body_overlap <= 0.015),
    }


def handle_drop_weapon_with_physics(params: dict[str, Any]) -> dict[str, Any]:
    """Detach a character's held weapon at `drop_frame` into a real Bullet Rigid-Body mesh
    that inherits hand release momentum, falls under gravity, collides & bounces off the arena floor,
    spawns metallic floor-clang sparks, and settles physically flat on `floor_z`."""
    from mathutils import Matrix  # type: ignore

    from . import vfx as vfx_handlers

    name = params.get("name", "Dropped_Weapon")
    weapon_pivot = get_object(params["weapon_pivot"])
    weapon_meshes = [get_object(m) for m in params["weapon_meshes"]]
    drop_frame = int(params["drop_frame"])
    ground_object = params.get("ground_object", "Arena_Floor")
    floor_z = float(params.get("floor_z", 0.0))
    release_offset = Vector(tuple(float(v) for v in params.get("release_velocity_offset", [0.05, 0.04, 0.02])))
    spark_color = params.get("spark_color", [1.0, 0.45, 0.16])

    scene = bpy.context.scene
    fps = float(scene.render.fps or 30)
    prev_frame = scene.frame_current

    if scene.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    if scene.rigidbody_world.point_cache:
        scene.rigidbody_world.point_cache.frame_start = scene.frame_start
        scene.rigidbody_world.point_cache.frame_end = scene.frame_end
    # High substeps prevent thin sword blades from ever tunneling through the floor collider!
    if hasattr(scene.rigidbody_world, "substeps_per_frame"):
        scene.rigidbody_world.substeps_per_frame = max(20, int(scene.rigidbody_world.substeps_per_frame))
    if hasattr(scene.rigidbody_world, "solver_iterations"):
        scene.rigidbody_world.solver_iterations = max(20, int(scene.rigidbody_world.solver_iterations))

    if ground_object and bpy.data.objects.get(ground_object):
        _ensure_thick_floor_collider(ground_object)

    try:
        # 1. Sample exact world matrices of the held weapon at drop_frame-2, drop_frame-1, drop_frame
        pivot_mats: dict[int, Any] = {}
        for sf in (max(1, drop_frame - 2), max(1, drop_frame - 1), drop_frame):
            scene.frame_set(sf)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            pivot_mats[sf] = weapon_pivot.evaluated_get(depsgraph).matrix_world.copy()

        # 2. Build a unified rigid-body copy of all weapon parts (preserving all material slots!)
        scene.frame_set(drop_frame)
        depsgraph = bpy.context.evaluated_depsgraph_get()
        pivot_mw = pivot_mats[drop_frame]

        copies: list[Any] = []
        for idx, mobj in enumerate(weapon_meshes):
            ev = mobj.evaluated_get(depsgraph)
            mesh_copy = bpy.data.meshes.new_from_object(ev)
            obj_copy = bpy.data.objects.new(f"{name}_Part_{idx}", mesh_copy)
            obj_copy.matrix_world = ev.matrix_world.copy()
            link_to_collection(obj_copy, "Physics_Destruction")
            copies.append(obj_copy)

        bpy.ops.object.select_all(action="DESELECT")
        for c in copies:
            c.select_set(True)
        bpy.context.view_layer.objects.active = copies[0]
        if len(copies) > 1:
            bpy.ops.object.join()
        phys_weapon = bpy.context.active_object
        phys_weapon.name = name

        # Center origin to geometry and apply rotation/scale so local axes == world axes at drop_frame!
        bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
        set_active_single(phys_weapon)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        bpy.context.view_layer.update()

        com_world_drop = phys_weapon.matrix_world.copy()
        pivot_to_com = pivot_mw.inverted() @ com_world_drop

        # 3. Seamless render visibility swap: hide hand-held meshes from drop_frame onward; show physics weapon!
        for mobj in weapon_meshes:
            mobj.hide_render = False
            mobj.hide_viewport = False
            mobj.keyframe_insert("hide_render", frame=1)
            mobj.keyframe_insert("hide_viewport", frame=1)
            mobj.keyframe_insert("hide_render", frame=max(1, drop_frame - 1))
            mobj.keyframe_insert("hide_viewport", frame=max(1, drop_frame - 1))
            mobj.hide_render = True
            mobj.hide_viewport = True
            mobj.keyframe_insert("hide_render", frame=drop_frame)
            mobj.keyframe_insert("hide_viewport", frame=drop_frame)

        phys_weapon.hide_render = True
        phys_weapon.keyframe_insert("hide_render", frame=1)
        phys_weapon.keyframe_insert("hide_render", frame=max(1, drop_frame - 1))
        phys_weapon.hide_render = False
        phys_weapon.keyframe_insert("hide_render", frame=drop_frame)

        # 4. Compute exact world min_z at drop_frame (rotation is identity now!) & guarantee strict clearance above floor slab!
        loc_drop = phys_weapon.location.copy()
        min_z_at_drop = min((phys_weapon.matrix_world @ Vector(c)).z for c in phys_weapon.bound_box)
        if min_z_at_drop < floor_z + 0.08:
            loc_drop.z += (floor_z + 0.08) - min_z_at_drop

        # Gentle damped release velocity (slides outward along arena tiles, NEVER launches skyward!)
        loc_prev = (pivot_mats[max(1, drop_frame - 1)] @ pivot_to_com).translation
        raw_vel = (loc_drop - loc_prev) * 0.25 + release_offset * 0.5
        xy_len = math.hypot(raw_vel.x, raw_vel.y)
        max_xy = float(params.get("max_release_speed_xy", 0.055))
        if xy_len > max_xy:
            raw_vel.x *= max_xy / xy_len
            raw_vel.y *= max_xy / xy_len
        raw_vel.z = max(-0.025, min(0.0, raw_vel.z))

        # Smooth kinematic handoff with zero teleportation
        start_loc = loc_drop - raw_vel * 2.0
        start_loc.z = max(loc_drop.z, start_loc.z)
        phys_weapon.location = start_loc
        phys_weapon.rotation_euler = (0.0, 0.0, 0.0)
        phys_weapon.keyframe_insert("location", frame=1)
        phys_weapon.keyframe_insert("rotation_euler", frame=1)

        for offset_i, sf in enumerate((max(1, drop_frame - 2), max(1, drop_frame - 1), drop_frame)):
            steps_back = 2 - offset_i
            p_loc = loc_drop - raw_vel * steps_back
            p_loc.z = max(loc_drop.z, p_loc.z)
            phys_weapon.location = p_loc
            phys_weapon.rotation_euler = (0.0, 0.0, 0.0)
            phys_weapon.keyframe_insert("location", frame=sf)
            phys_weapon.keyframe_insert("rotation_euler", frame=sf)

        if phys_weapon.animation_data and phys_weapon.animation_data.action:
            for fc in phys_weapon.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
                fc.update()

        # Attach ACTIVE Rigid Body switching from kinematic -> dynamic right after release frame!
        set_active_single(phys_weapon)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        bpy.ops.rigidbody.object_add(type="ACTIVE")
        rb = phys_weapon.rigid_body
        rb.collision_shape = "CONVEX_HULL"
        rb.mass = float(params.get("mass", 2.4))
        rb.friction = float(params.get("friction", 0.68))
        rb.restitution = float(params.get("restitution", 0.30))
        rb.linear_damping = 0.08
        rb.angular_damping = 0.16
        rb.use_margin = True
        rb.collision_margin = 0.004

        rb.kinematic = True
        rb.keyframe_insert("kinematic", frame=1)
        rb.keyframe_insert("kinematic", frame=drop_frame)
        rb.kinematic = False
        rb.keyframe_insert("kinematic", frame=drop_frame + 1)

        # Estimate exact first floor-clang impact frame from lowest blade vertex & spawn metallic sparks!
        min_drop_z = min((com_world_drop @ Vector(c)).z for c in phys_weapon.bound_box)
        drop_h = max(0.05, float(min_drop_z) - floor_z)
        t_fall = math.sqrt((2.0 * drop_h) / 9.81)
        clang_frame = min(scene.frame_end - 2, drop_frame + max(2, int(round(t_fall * fps))))
        clang_pos = com_world_drop.translation
        if params.get("spawn_clang_sparks", True):
            vfx_handlers.handle_create_particle_vfx(
                {
                    "name": f"{name}_FloorClangSparks",
                    "preset": "sparks",
                    "location": [clang_pos.x + release_offset.x * 2.5, clang_pos.y + release_offset.y * 2.5, floor_z + 0.05],
                    "direction": [0.0, 0.0, 1.0],
                    "spread": 3.0,
                    "frame_start": clang_frame,
                    "frame_end": clang_frame + 2,
                    "count": 36,
                    "lifetime": 14,
                    "speed": 4.8,
                    "particle_size": 0.010,
                    "color": spark_color,
                    "emission_strength": 13.0,
                    "collision_object": ground_object,
                }
            )
    finally:
        scene.frame_set(prev_frame)

    return {
        "physics_weapon": phys_weapon.name,
        "drop_frame": drop_frame,
        "estimated_clang_frame": clang_frame,
        "hidden_source_meshes": [m.name for m in weapon_meshes],
    }


def handle_bake_simulations(params: dict[str, Any]) -> dict[str, Any]:
    """Deterministically bake all rigid bodies and particle caches across the scene frame range."""
    scene = bpy.context.scene
    if scene.rigidbody_world and scene.rigidbody_world.point_cache:
        scene.rigidbody_world.point_cache.frame_start = scene.frame_start
        scene.rigidbody_world.point_cache.frame_end = scene.frame_end
    bpy.ops.ptcache.free_bake_all()
    bpy.ops.ptcache.bake_all(bake=True)
    return {"baked": True, "frame_start": scene.frame_start, "frame_end": scene.frame_end}


def get_handlers() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "setup_rigid_body_destruction": handle_setup_rigid_body_destruction,
        "setup_smoke_fire_sim": handle_setup_smoke_fire_sim,
        "setup_cloth_sim": handle_setup_cloth_sim,
        "solve_character_collisions": handle_solve_character_collisions,
        "drop_weapon_with_physics": handle_drop_weapon_with_physics,
        "bake_simulations": handle_bake_simulations,
    }
