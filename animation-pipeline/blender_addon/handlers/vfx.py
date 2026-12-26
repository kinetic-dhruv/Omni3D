"""Advanced VFX engine: +X velocity-aligned sparks with color-over-life, stylized crescent slash meshes,
thrust wind-cones, starburst clash flares, alpha-eroding shockwave discs, rim-aura shaders, and impact lights."""

from __future__ import annotations

import math
from typing import Any, Callable

try:
    import bpy  # type: ignore
    from mathutils import Vector  # type: ignore
except ImportError:
    bpy = None  # type: ignore
    Vector = None  # type: ignore

from .common import (
    assign_material,
    ensure_material,
    get_object,
    link_to_collection,
    resolve_target_world_location,
    set_active_single,
)


def _rgba(color: list[float], alpha: float = 1.0) -> tuple[float, float, float, float]:
    c = list(color)
    while len(c) < 3:
        c.append(1.0)
    return (float(c[0]), float(c[1]), float(c[2]), float(c[3]) if len(c) > 3 else alpha)


def _resolve_contact_or_location(params: dict[str, Any], frame: int, default: list[float]) -> tuple[tuple[float, float, float], tuple[float, float, float] | None]:
    """Resolve exact 3D location & optional direction vector from `at_contact`, `at_object`, or explicit `location`."""
    direction: tuple[float, float, float] | None = None
    if params.get("direction"):
        d = Vector(tuple(float(v) for v in params["direction"]))
        if d.length > 1e-6:
            d.normalize()
            direction = (float(d.x), float(d.y), float(d.z))

    at_contact = params.get("at_contact")
    if at_contact and len(at_contact) == 2:
        p_a = Vector(resolve_target_world_location(at_contact[0], frame=frame))
        p_b = Vector(resolve_target_world_location(at_contact[1], frame=frame))
        ratio = float(params.get("contact_bias", 0.5))
        pos = p_a.lerp(p_b, ratio)
        diff = p_b - p_a
        if direction is None and diff.length > 1e-6:
            diff.normalize()
            direction = (float(diff.x), float(diff.y), float(diff.z))
        offset_along = float(params.get("offset_along_direction", 0.0))
        if offset_along != 0.0 and direction is not None:
            pos = pos + Vector(direction) * offset_along
        return (float(pos.x), float(pos.y), float(pos.z)), direction

    if params.get("at_object"):
        pos = Vector(resolve_target_world_location(params["at_object"], frame=frame))
        offset_along = float(params.get("offset_along_direction", 0.0))
        if offset_along != 0.0 and direction is not None:
            pos = pos + Vector(direction) * offset_along
        return (float(pos.x), float(pos.y), float(pos.z)), direction

    loc = params.get("location") or default
    return (float(loc[0]), float(loc[1]), float(loc[2])), direction


def _keyframe_visibility_window(obj: Any, start_frame: int, end_frame: int) -> None:
    """Strictly hide a VFX object outside [start_frame, end_frame] so it never leaks early or late."""
    if start_frame > 1:
        obj.hide_render = True
        obj.hide_viewport = True
        obj.keyframe_insert("hide_render", frame=1)
        obj.keyframe_insert("hide_viewport", frame=1)
        obj.keyframe_insert("hide_render", frame=start_frame - 1)
        obj.keyframe_insert("hide_viewport", frame=start_frame - 1)
    obj.hide_render = False
    obj.hide_viewport = False
    obj.keyframe_insert("hide_render", frame=start_frame)
    obj.keyframe_insert("hide_viewport", frame=start_frame)
    obj.keyframe_insert("hide_render", frame=end_frame)
    obj.keyframe_insert("hide_viewport", frame=end_frame)
    obj.hide_render = True
    obj.hide_viewport = True
    obj.keyframe_insert("hide_render", frame=end_frame + 1)
    obj.keyframe_insert("hide_viewport", frame=end_frame + 1)


def _set_curve_ease(obj: Any, data_path: str, frame: int, interpolation: str = "EXPO", easing: str = "EASE_OUT") -> None:
    if not obj.animation_data or not obj.animation_data.action:
        return
    for fc in obj.animation_data.action.fcurves:
        if fc.data_path != data_path:
            continue
        for kp in fc.keyframe_points:
            if abs(kp.co.x - frame) < 0.05:
                try:
                    kp.interpolation = interpolation
                except TypeError:
                    kp.interpolation = "BEZIER"
                try:
                    kp.easing = easing
                except TypeError:
                    pass


def _create_spark_cooling_material(name: str, color: list[float], strength: float = 18.0) -> Any:
    """Create an EEVEE+Cycles compatible spark shader with a hot tinted core and saturated glowing edge."""
    mat = ensure_material(name)
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "NONE"
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    em = nodes.new("ShaderNodeEmission")
    # Keep AgX bloom vivid without blowing saturated colors out to pure white
    em.inputs["Strength"].default_value = max(4.5, float(strength) * 0.55)

    # LayerWeight Facing works identically in EEVEE and Cycles (unlike ParticleInfo which is Cycles-only)
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (
        min(1.0, color[0] * 0.72 + 0.28),
        min(1.0, color[1] * 0.72 + 0.28),
        min(1.0, color[2] * 0.72 + 0.28),
        1.0,
    )
    el_mid = ramp.color_ramp.elements.new(0.32)
    el_mid.color = _rgba(color)
    ramp.color_ramp.elements[2].position = 1.0
    ramp.color_ramp.elements[2].color = (
        color[0] * 0.85,
        color[1] * 0.55,
        color[2] * 0.45,
        1.0,
    )
    links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    links.new(ramp.outputs["Color"], em.inputs["Color"])
    links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _create_fresnel_energy_material(
    name: str,
    core_color: list[float],
    edge_color: list[float],
    strength: float = 12.0,
    noise_scale: float = 6.0,
) -> Any:
    """Create a procedural Fresnel + Noise + Transparent/Emission VFX shader."""
    mat = ensure_material(name)
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "NONE"
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    mix_shader = nodes.new("ShaderNodeMixShader")
    transp = nodes.new("ShaderNodeBsdfTransparent")
    emission = nodes.new("ShaderNodeEmission")
    lw = nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.35

    mix_col = nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = _rgba(core_color)
    mix_col.inputs["B"].default_value = _rgba(edge_color)

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = float(noise_scale)
    noise.inputs["Detail"].default_value = 5.0

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.80
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    math_mul = nodes.new("ShaderNodeMath")
    math_mul.operation = "MULTIPLY"

    opacity_val = nodes.new("ShaderNodeValue")
    opacity_val.name = "VFX_Opacity"
    opacity_val.outputs[0].default_value = 1.0

    final_mul = nodes.new("ShaderNodeMath")
    final_mul.operation = "MULTIPLY"
    final_mul.use_clamp = True

    emission.inputs["Strength"].default_value = float(strength)

    links.new(lw.outputs["Facing"], mix_col.inputs["Factor"])
    links.new(mix_col.outputs["Result"], emission.inputs["Color"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(lw.outputs["Fresnel"], math_mul.inputs[0])
    links.new(ramp.outputs["Color"], math_mul.inputs[1])
    links.new(math_mul.outputs["Value"], final_mul.inputs[0])
    links.new(opacity_val.outputs["Value"], final_mul.inputs[1])
    links.new(final_mul.outputs["Value"], mix_shader.inputs["Fac"])
    links.new(transp.outputs["BSDF"], mix_shader.inputs[1])
    links.new(emission.outputs["Emission"], mix_shader.inputs[2])
    links.new(mix_shader.outputs["Shader"], out.inputs["Surface"])
    return mat


def _create_anime_slash_material(
    name: str,
    core_color: list[float],
    edge_color: list[float],
    strength: float,
    trail_length: float = 0.42,
    use_head_sweep: bool = True,
) -> tuple[Any, Any]:
    """Stylized anime/Roblox slash shader with TRUE [0..1] alpha erosion, curved dark-to-bright core, and zero pie-slice cutoffs."""
    mat = ensure_material(name)
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "NONE"
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    mix_shader = nodes.new("ShaderNodeMixShader")
    transp = nodes.new("ShaderNodeBsdfTransparent")
    emission = nodes.new("ShaderNodeEmission")
    emission.inputs["Strength"].default_value = float(strength)

    tex_coord = nodes.new("ShaderNodeTexCoord")
    sep_uv = nodes.new("ShaderNodeSeparateXYZ")
    links.new(tex_coord.outputs["UV"], sep_uv.inputs["Vector"])

    # Driver value: for sweeping ribbons = Trail_Head (0..1+len), for crescent meshes = Erosion_Progress (0..1)
    driver_node = nodes.new("ShaderNodeValue")
    driver_node.name = "Trail_Head" if use_head_sweep else "VFX_Erosion"
    driver_node.outputs[0].default_value = 0.0

    # Stretched anime wisp streaks along U (swing direction) with TRUE [0..1] alpha erosion!
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.8, 10.0, 1.0)
    links.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 4.5
    noise.inputs["Detail"].default_value = 4.0
    noise.inputs["Roughness"].default_value = 0.6
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])

    # Cross-blade gradient (UV.y): sharp razor white core near 0.78..0.95, crisp edge falloff at 1.0, soft inner fade to 0.0
    blade_ramp = nodes.new("ShaderNodeValToRGB")
    blade_ramp.color_ramp.elements[0].position = 0.0
    blade_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    el1 = blade_ramp.color_ramp.elements.new(0.55)
    el1.color = (0.45, 0.45, 0.45, 1.0)
    el2 = blade_ramp.color_ramp.elements.new(0.86)
    el2.color = (1.0, 1.0, 1.0, 1.0)
    blade_ramp.color_ramp.elements[3].position = 1.0
    blade_ramp.color_ramp.elements[3].color = (0.0, 0.0, 0.0, 1.0)
    links.new(sep_uv.outputs["Y"], blade_ramp.inputs["Fac"])

    # Anime color split: saturated colored outer rim -> bright white-hot razor core
    col_ramp = nodes.new("ShaderNodeValToRGB")
    col_ramp.color_ramp.elements[0].position = 0.18
    col_ramp.color_ramp.elements[0].color = (edge_color[0] * 0.25, edge_color[1] * 0.25, edge_color[2] * 0.25, 1.0)
    el_c1 = col_ramp.color_ramp.elements.new(0.55)
    el_c1.color = _rgba(edge_color)
    col_ramp.color_ramp.elements[2].position = 0.88
    col_ramp.color_ramp.elements[2].color = _rgba(core_color)
    links.new(blade_ramp.outputs["Color"], col_ramp.inputs["Fac"])
    links.new(col_ramp.outputs["Color"], emission.inputs["Color"])

    if use_head_sweep:
        # Soft leading edge (smoothstep over 0.04 UV) -> ZERO harsh straight pie-slice!
        sub_front = nodes.new("ShaderNodeMath")
        sub_front.operation = "SUBTRACT"
        links.new(driver_node.outputs["Value"], sub_front.inputs[0])
        links.new(sep_uv.outputs["X"], sub_front.inputs[1])

        front_soft = nodes.new("ShaderNodeMapRange")
        front_soft.clamp = True
        front_soft.interpolation_type = "SMOOTHSTEP"
        front_soft.inputs["From Min"].default_value = 0.0
        front_soft.inputs["From Max"].default_value = 0.045
        front_soft.inputs["To Min"].default_value = 0.0
        front_soft.inputs["To Max"].default_value = 1.0
        links.new(sub_front.outputs["Value"], front_soft.inputs["Value"])

        # Tail fade normalized by trail_length
        div_len = nodes.new("ShaderNodeMath")
        div_len.operation = "DIVIDE"
        div_len.inputs[1].default_value = max(0.08, float(trail_length))
        links.new(sub_front.outputs["Value"], div_len.inputs[0])

        tail_fade = nodes.new("ShaderNodeMapRange")
        tail_fade.clamp = True
        tail_fade.interpolation_type = "SMOOTHSTEP"
        tail_fade.inputs["From Min"].default_value = 0.0
        tail_fade.inputs["From Max"].default_value = 1.0
        tail_fade.inputs["To Min"].default_value = 1.0
        tail_fade.inputs["To Max"].default_value = 0.0
        links.new(div_len.outputs["Value"], tail_fade.inputs["Value"])

        # Alpha erosion: wispy streaks erode cleanly to 0 toward the tail!
        erode_sub = nodes.new("ShaderNodeMath")
        erode_sub.operation = "SUBTRACT"
        links.new(tail_fade.outputs["Result"], erode_sub.inputs[0])
        noise_scale_mul = nodes.new("ShaderNodeMath")
        noise_scale_mul.operation = "MULTIPLY"
        noise_scale_mul.inputs[1].default_value = 0.65
        links.new(noise.outputs["Fac"], noise_scale_mul.inputs[0])
        links.new(noise_scale_mul.outputs["Value"], erode_sub.inputs[1])

        erode_ramp = nodes.new("ShaderNodeMapRange")
        erode_ramp.clamp = True
        erode_ramp.inputs["From Min"].default_value = 0.02
        erode_ramp.inputs["From Max"].default_value = 0.35
        erode_ramp.inputs["To Min"].default_value = 0.0
        erode_ramp.inputs["To Max"].default_value = 1.0
        links.new(erode_sub.outputs["Value"], erode_ramp.inputs["Value"])

        m1 = nodes.new("ShaderNodeMath")
        m1.operation = "MULTIPLY"
        links.new(front_soft.outputs["Result"], m1.inputs[0])
        links.new(erode_ramp.outputs["Result"], m1.inputs[1])

        m2 = nodes.new("ShaderNodeMath")
        m2.operation = "MULTIPLY"
        m2.use_clamp = True
        links.new(m1.outputs["Value"], m2.inputs[0])
        links.new(blade_ramp.outputs["Color"], m2.inputs[1])
        links.new(m2.outputs["Value"], mix_shader.inputs["Fac"])
    else:
        # Crescent / Wind-cone alpha erosion: sharp tapered crescent silhouette dissolves via stylized streaks!
        u_taper = nodes.new("ShaderNodeValToRGB")
        u_taper.color_ramp.elements[0].position = 0.0
        u_taper.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        el_u1 = u_taper.color_ramp.elements.new(0.22)
        el_u1.color = (1.0, 1.0, 1.0, 1.0)
        el_u2 = u_taper.color_ramp.elements.new(0.88)
        el_u2.color = (1.0, 1.0, 1.0, 1.0)
        u_taper.color_ramp.elements[3].position = 1.0
        u_taper.color_ramp.elements[3].color = (0.0, 0.0, 0.0, 1.0)
        links.new(sep_uv.outputs["X"], u_taper.inputs["Fac"])

        base_mask = nodes.new("ShaderNodeMath")
        base_mask.operation = "MULTIPLY"
        links.new(u_taper.outputs["Color"], base_mask.inputs[0])
        links.new(blade_ramp.outputs["Color"], base_mask.inputs[1])

        # Multiply by noise and subtract erosion progress (0 -> 1)
        wispy = nodes.new("ShaderNodeMath")
        wispy.operation = "MULTIPLY"
        links.new(base_mask.outputs["Value"], wispy.inputs[0])
        noise_boost = nodes.new("ShaderNodeMapRange")
        noise_boost.clamp = True
        noise_boost.inputs["From Min"].default_value = 0.15
        noise_boost.inputs["From Max"].default_value = 0.85
        noise_boost.inputs["To Min"].default_value = 0.35
        noise_boost.inputs["To Max"].default_value = 1.0
        links.new(noise.outputs["Fac"], noise_boost.inputs["Value"])
        links.new(noise_boost.outputs["Result"], wispy.inputs[1])

        sub_erode = nodes.new("ShaderNodeMath")
        sub_erode.operation = "SUBTRACT"
        links.new(wispy.outputs["Value"], sub_erode.inputs[0])
        links.new(driver_node.outputs["Value"], sub_erode.inputs[1])

        cut = nodes.new("ShaderNodeMapRange")
        cut.clamp = True
        cut.inputs["From Min"].default_value = 0.0
        cut.inputs["From Max"].default_value = 0.18
        cut.inputs["To Min"].default_value = 0.0
        cut.inputs["To Max"].default_value = 1.0
        links.new(sub_erode.outputs["Value"], cut.inputs["Value"])
        links.new(cut.outputs["Result"], mix_shader.inputs["Fac"])

    links.new(transp.outputs["BSDF"], mix_shader.inputs[1])
    links.new(emission.outputs["Emission"], mix_shader.inputs[2])
    links.new(mix_shader.outputs["Shader"], out.inputs["Surface"])
    return mat, driver_node


def handle_create_particle_vfx(params: dict[str, Any]) -> dict[str, Any]:
    """Create velocity-aligned (+X axis!) directional sparks/embers/debris with color-over-life cooling."""
    name = params.get("name", "VFX_Particles")
    preset = params.get("preset", "sparks").lower()
    frame_start = int(params.get("frame_start", 1))
    frame_end = int(params.get("frame_end", frame_start + 5))
    count = int(params.get("count", 160))
    lifetime = int(params.get("lifetime", 22))
    color = params.get("color", [1.0, 0.65, 0.18])
    emission_strength = float(params.get("emission_strength", 20.0))

    loc, direction = _resolve_contact_or_location(params, frame=frame_start, default=[0.0, 0.0, 1.0])

    # Optional floor collision modifier so sparks bounce realistically off the arena floor
    collision_obj = params.get("collision_object")
    if collision_obj:
        cobj = get_object(collision_obj)
        if not any(m.type == "COLLISION" for m in cobj.modifiers):
            cmod = cobj.modifiers.new(name="VFX_SparkBounce", type="COLLISION")
            if hasattr(cobj.collision, "damping_factor"):
                cobj.collision.damping_factor = 0.45
                cobj.collision.damping_random = 0.35

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=float(params.get("emitter_radius", 0.05)))
    emitter = bpy.context.active_object
    emitter.name = f"{name}_Emitter"
    emitter.show_instancer_for_render = False
    emitter.show_instancer_for_viewport = False
    link_to_collection(emitter, "VFX")

    attach_to = params.get("attach_to")
    if attach_to:
        emitter.parent = get_object(attach_to)
        emitter.location = tuple(float(v) for v in params.get("local_offset", [0.0, 0.0, 0.0]))
    else:
        emitter.location = loc

    if direction is not None:
        d_vec = Vector(direction).normalized()
        emitter.rotation_euler = d_vec.to_track_quat("Z", "Y").to_euler()

    # CRITICAL FIX: Blender particle `rotation_mode='VEL'` aligns LOCAL +X along velocity!
    # Stretch along local +X and apply scale so fast sparks are razor-sharp streaks along their trajectory!
    p_radius = float(params.get("particle_size", 0.012 if preset == "sparks" else 0.028))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=p_radius)
    p_mesh = bpy.context.active_object
    p_mesh.name = f"{name}_Visual"
    if preset == "sparks":
        p_mesh.scale = (4.6, 0.36, 0.36)
    elif preset == "embers":
        p_mesh.scale = (1.6, 0.7, 0.7)
    elif preset == "debris":
        p_mesh.scale = (1.3, 0.85, 0.6)
    set_active_single(p_mesh)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    p_mesh.location = (0.0, 0.0, -100.0)
    link_to_collection(p_mesh, "VFX_Assets")

    mat = _create_spark_cooling_material(f"{name}_Mat", color, emission_strength)
    assign_material(p_mesh, mat)

    mod = emitter.modifiers.new(name=f"{name}_PS", type="PARTICLE_SYSTEM")
    ps = mod.particle_system
    s = ps.settings
    s.count = count
    s.frame_start = frame_start
    s.frame_end = frame_end
    s.lifetime = lifetime
    s.lifetime_random = 0.45
    s.render_type = "OBJECT"
    s.instance_object = p_mesh
    s.use_scale_instance = False
    s.particle_size = float(params.get("particle_scale", 1.0))
    s.size_random = 0.55
    s.use_rotations = True
    s.rotation_mode = "VEL"
    s.use_dynamic_rotation = True

    speed = float(params.get("speed", 8.0))
    spread = float(params.get("spread", 2.0))

    if direction is not None:
        s.normal_factor = speed * 0.2
        s.object_align_factor = (0.0, 0.0, speed)
        s.factor_random = spread
    else:
        s.normal_factor = speed
        s.factor_random = spread * 1.4

    if preset == "sparks":
        s.effector_weights.gravity = 0.95
        s.drag_factor = 0.05
    elif preset == "embers":
        s.effector_weights.gravity = -0.22
        s.brownian_factor = 1.4
    elif preset == "magic_orbs":
        s.effector_weights.gravity = 0.0
        s.brownian_factor = 1.8
    elif preset == "debris":
        s.effector_weights.gravity = 1.25
        s.angular_velocity_factor = 4.0
    else:
        s.effector_weights.gravity = -0.15

    return {
        "vfx_name": name,
        "emitter_object": emitter.name,
        "visual_object": p_mesh.name,
        "preset": preset,
        "location": [round(v, 4) for v in loc],
        "direction": [round(v, 4) for v in direction] if direction else None,
        "frame_start": frame_start,
        "frame_end": frame_end,
        "count": count,
    }


def handle_create_ribbon_trail(params: dict[str, Any]) -> dict[str, Any]:
    """Sample sub-frame blade trajectories to build an alpha-eroding stylized anime slash ribbon."""
    name = params.get("name", "VFX_SlashRibbon")
    tip_target = params["tip_target"]
    base_target = params.get("base_target")
    frame_start = int(params.get("frame_start", 1))
    frame_end = int(params.get("frame_end", 30))
    substeps = max(1, int(params.get("substeps", 4)))
    trail_length = float(params.get("trail_length", 0.38))
    fade_frames = max(2, int(params.get("fade_frames", 6)))
    width = float(params.get("width", 0.35))
    core_color = params.get("core_color", [0.88, 0.97, 1.0])
    edge_color = params.get("edge_color", [0.12, 0.52, 1.0])
    strength = float(params.get("emission_strength", 9.0))

    if frame_end <= frame_start:
        raise ValueError("frame_end must be greater than frame_start")

    scene = bpy.context.scene
    prev_frame = scene.frame_current
    prev_sub = scene.frame_subframe

    tip_pts: list[tuple[float, float, float]] = []
    base_pts: list[tuple[float, float, float]] = []
    total_steps = (frame_end - frame_start) * substeps

    try:
        tip_obj = get_object(tip_target)
        base_obj = get_object(base_target) if base_target else None
        for step in range(total_steps + 1):
            exact_f = frame_start + (step / substeps)
            int_f = int(math.floor(exact_f))
            sub_f = exact_f - int_f
            scene.frame_set(int_f, subframe=sub_f)
            depsgraph = bpy.context.evaluated_depsgraph_get()
            tp = tip_obj.evaluated_get(depsgraph).matrix_world.translation
            tip_pts.append((float(tp.x), float(tp.y), float(tp.z)))
            if base_obj is not None:
                bp = base_obj.evaluated_get(depsgraph).matrix_world.translation
                # Narrow inner edge slightly toward tip so ribbon reads as a sleek blade arc, not a wide sheet!
                bvec = Vector(bp).lerp(Vector(tp), float(params.get("inner_trim", 0.32)))
                base_pts.append((float(bvec.x), float(bvec.y), float(bvec.z)))
            else:
                base_pts.append((float(tp.x), float(tp.y), float(tp.z) - width))
    finally:
        scene.frame_set(prev_frame, subframe=prev_sub)

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []
    n = len(tip_pts)
    for i in range(n):
        verts.append(base_pts[i])
        verts.append(tip_pts[i])
        if i < n - 1:
            v0, v1 = i * 2, i * 2 + 1
            v2, v3 = (i + 1) * 2 + 1, (i + 1) * 2
            faces.append((v0, v1, v2, v3))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    uv_layer = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            vert_idx = mesh.loops[loop_idx].vertex_index
            step_idx = vert_idx // 2
            is_tip = vert_idx % 2
            uv_layer.data[loop_idx].uv = (step_idx / max(1, n - 1), float(is_tip))

    obj = bpy.data.objects.new(name, mesh)
    link_to_collection(obj, "VFX")

    mat, head_node = _create_anime_slash_material(
        f"{name}_Mat",
        core_color=core_color,
        edge_color=edge_color,
        strength=strength,
        trail_length=trail_length,
        use_head_sweep=True,
    )
    assign_material(obj, mat)

    head_node.outputs[0].default_value = 0.0
    head_node.outputs[0].keyframe_insert("default_value", frame=frame_start)
    head_node.outputs[0].default_value = 1.0
    head_node.outputs[0].keyframe_insert("default_value", frame=frame_end)
    head_node.outputs[0].default_value = 1.0 + trail_length + 0.06
    head_node.outputs[0].keyframe_insert("default_value", frame=frame_end + fade_frames)

    if mat.node_tree.animation_data and mat.node_tree.animation_data.action:
        for fc in mat.node_tree.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"

    _keyframe_visibility_window(obj, frame_start, frame_end + fade_frames)

    return {
        "vfx_name": obj.name,
        "samples": n,
        "substeps": substeps,
        "trail_length": trail_length,
        "frame_start": frame_start,
        "frame_end": frame_end,
        "fade_end": frame_end + fade_frames,
        "material": mat.name,
    }


def handle_create_crescent_slash_vfx(params: dict[str, Any]) -> dict[str, Any]:
    """Create a sculpted 3D anime/Roblox crescent slash arc OR thrust wind-cone with alpha erosion.

    This matches `@hazu0` / Roblox Studio MeshPart slash VFX: crisp curved geometry with tapered tips,
    dark-to-bright core coloring, fast sweep rotation, and directional alpha erosion.
    """
    name = params.get("name", "VFX_CrescentSlash")
    shape = params.get("shape", "crescent").lower()  # crescent | thrust_cone
    frame_start = int(params.get("frame_start", 15))
    duration = max(4, int(params.get("duration", 10)))
    core_color = params.get("core_color", [0.92, 0.98, 1.0])
    edge_color = params.get("edge_color", [0.15, 0.58, 1.0])
    strength = float(params.get("emission_strength", 11.0))

    loc, direction = _resolve_contact_or_location(params, frame=frame_start, default=[0.0, 0.0, 1.4])

    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []

    if shape == "thrust_cone":
        # Stylized piercing wind-tunnel / shock cone aligned along +Z (then rotated onto `direction`)
        segs = 32
        length = float(params.get("length", 2.4))
        r_front = float(params.get("tip_radius", 0.06))
        r_back = float(params.get("base_radius", 0.72))
        for i in range(segs + 1):
            ang = (i / segs) * math.pi * 2.0
            ca, sa = math.cos(ang), math.sin(ang)
            verts.append((ca * r_back, sa * r_back, 0.0))
            verts.append((ca * r_front, sa * r_front, length))
            if i < segs:
                v0, v1 = i * 2, i * 2 + 1
                v2, v3 = (i + 1) * 2 + 1, (i + 1) * 2
                faces.append((v0, v1, v2, v3))
    else:
        # Tapered 3D crescent blade arc in XY plane
        segs = 32
        arc_deg = float(params.get("arc_degrees", 150.0))
        outer_r = float(params.get("radius", 2.1))
        max_width = float(params.get("max_width", 0.72))
        half_arc = math.radians(arc_deg) * 0.5
        for i in range(segs + 1):
            t = i / segs
            ang = -half_arc + t * (2.0 * half_arc)
            # Taper width sharply to zero at both tips for an authentic anime crescent!
            taper = math.sin(t * math.pi) ** 0.75
            inner_r = max(0.15, outer_r - max_width * taper)
            ca, sa = math.cos(ang), math.sin(ang)
            verts.append((ca * inner_r, sa * inner_r, 0.0))
            verts.append((ca * outer_r, sa * outer_r, 0.0))
            if i < segs:
                v0, v1 = i * 2, i * 2 + 1
                v2, v3 = (i + 1) * 2 + 1, (i + 1) * 2
                faces.append((v0, v1, v2, v3))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()

    uv_layer = mesh.uv_layers.new(name="UVMap")
    n_pairs = len(verts) // 2
    for poly in mesh.polygons:
        for loop_idx in poly.loop_indices:
            v_idx = mesh.loops[loop_idx].vertex_index
            u = (v_idx // 2) / max(1, n_pairs - 1)
            v = float(v_idx % 2)
            uv_layer.data[loop_idx].uv = (u, v)

    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    link_to_collection(obj, "VFX")

    if shape == "thrust_cone" and direction is not None:
        obj.rotation_euler = Vector(direction).normalized().to_track_quat("Z", "Y").to_euler()
    elif params.get("rotation_deg"):
        r = params["rotation_deg"]
        obj.rotation_euler = (math.radians(r[0]), math.radians(r[1]), math.radians(r[2]))

    mat, erode_node = _create_anime_slash_material(
        f"{name}_Mat",
        core_color=core_color,
        edge_color=edge_color,
        strength=strength,
        use_head_sweep=False,
    )
    assign_material(obj, mat)

    # Explosive snap-in + rapid alpha erosion fade
    if shape == "thrust_cone":
        obj.scale = (0.15, 0.15, 0.25)
        obj.keyframe_insert("scale", frame=frame_start)
        _set_curve_ease(obj, "scale", frame_start, "EXPO", "EASE_OUT")
        obj.scale = (1.35, 1.35, 1.15)
        obj.keyframe_insert("scale", frame=frame_start + duration)
    else:
        sweep_deg = float(params.get("sweep_degrees", 45.0))
        base_rot = list(obj.rotation_euler)
        obj.scale = (0.65, 0.65, 0.65)
        obj.keyframe_insert("scale", frame=frame_start)
        _set_curve_ease(obj, "scale", frame_start, "EXPO", "EASE_OUT")
        obj.scale = (1.18, 1.18, 1.18)
        obj.keyframe_insert("scale", frame=frame_start + duration)

        obj.rotation_euler = (base_rot[0], base_rot[1], base_rot[2] - math.radians(sweep_deg * 0.5))
        obj.keyframe_insert("rotation_euler", frame=frame_start)
        _set_curve_ease(obj, "rotation_euler", frame_start, "EXPO", "EASE_OUT")
        obj.rotation_euler = (base_rot[0], base_rot[1], base_rot[2] + math.radians(sweep_deg * 0.5))
        obj.keyframe_insert("rotation_euler", frame=frame_start + duration)

    erode_node.outputs[0].default_value = 0.0
    erode_node.outputs[0].keyframe_insert("default_value", frame=frame_start)
    erode_node.outputs[0].default_value = 0.12
    erode_node.outputs[0].keyframe_insert("default_value", frame=frame_start + max(1, duration // 3))
    erode_node.outputs[0].default_value = 1.05
    erode_node.outputs[0].keyframe_insert("default_value", frame=frame_start + duration)

    _keyframe_visibility_window(obj, frame_start, frame_start + duration)

    return {
        "vfx_name": obj.name,
        "shape": shape,
        "location": [round(v, 4) for v in loc],
        "frame_start": frame_start,
        "end_frame": frame_start + duration,
    }


def handle_create_beam_vfx(params: dict[str, Any]) -> dict[str, Any]:
    """Create a dynamic two-point energy/laser beam with animated charge, fire, and decay."""
    name = params.get("name", "VFX_Beam")
    source_name = params["source_object"]
    target_name = params["target_object"]
    frame_start = int(params.get("frame_start", 1))
    frame_end = int(params.get("frame_end", 40))
    radius = float(params.get("radius", 0.12))
    core_color = params.get("core_color", [1.0, 0.95, 0.9])
    edge_color = params.get("edge_color", [0.15, 0.6, 1.0])
    strength = float(params.get("emission_strength", 24.0))

    src = get_object(source_name)
    dst = get_object(target_name)

    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius, depth=1.0, location=(0.0, 0.5, 0.0), rotation=(math.pi / 2.0, 0.0, 0.0))
    beam = bpy.context.active_object
    beam.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=False)
    link_to_collection(beam, "VFX")

    c_loc = beam.constraints.new(type="COPY_LOCATION")
    c_loc.target = src
    c_stretch = beam.constraints.new(type="STRETCH_TO")
    c_stretch.target = dst
    c_stretch.volume = "NO_VOLUME"

    mat = _create_fresnel_energy_material(f"{name}_Mat", core_color, edge_color, strength=strength, noise_scale=12.0)
    assign_material(beam, mat)

    f_fire = frame_start + max(1, int((frame_end - frame_start) * 0.12))
    f_decay = frame_end - max(2, int((frame_end - frame_start) * 0.2))
    for f, sxy in (
        (max(1, frame_start - 1), 0.001),
        (frame_start, 0.15),
        (f_fire, 1.25),
        (f_fire + 3, 1.0),
        (f_decay, 1.0),
        (frame_end, 0.001),
    ):
        beam.scale = (sxy, 1.0, sxy)
        beam.keyframe_insert(data_path="scale", frame=f)

    _keyframe_visibility_window(beam, frame_start, frame_end)

    return {
        "vfx_name": beam.name,
        "source_object": src.name,
        "target_object": dst.name,
        "frame_start": frame_start,
        "frame_end": frame_end,
    }


def _build_starburst_mesh(name: str, spikes: int = 8) -> Any:
    """Create a crisp 3D anime clash starburst / cross-flare mesh in XY plane."""
    verts: list[tuple[float, float, float]] = [(0.0, 0.0, 0.0)]
    faces: list[tuple[int, int, int]] = []
    pts = spikes * 2
    for i in range(pts):
        ang = (i / pts) * math.pi * 2.0
        # 4 primary long cross spikes + 4 secondary medium spikes
        if i % 4 == 0:
            r = 1.0
        elif i % 2 == 0:
            r = 0.58
        else:
            r = 0.11
        verts.append((math.cos(ang) * r, math.sin(ang) * r, 0.0))
    for i in range(pts):
        a = 1 + i
        b = 1 + ((i + 1) % pts)
        faces.append((0, a, b))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mesh


def _build_radial_disc_mesh(name: str, inner_r: float = 0.45, outer_r: float = 1.0, segs: int = 40) -> Any:
    """Create a UV-mapped flat radial shockwave ring-disc (U=angle, V=inner 0 -> outer 1) for stylized anime ground bursts."""
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []
    for i in range(segs + 1):
        ang = (i / segs) * math.pi * 2.0
        ca, sa = math.cos(ang), math.sin(ang)
        verts.append((ca * inner_r, sa * inner_r, 0.0))
        verts.append((ca * outer_r, sa * outer_r, 0.0))
        if i < segs:
            v0, v1 = i * 2, i * 2 + 1
            v2, v3 = (i + 1) * 2 + 1, (i + 1) * 2
            faces.append((v0, v1, v2, v3))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv.data[li].uv = ((vi // 2) / segs, float(vi % 2))
    return mesh


def handle_create_shockwave_vfx(params: dict[str, Any]) -> dict[str, Any]:
    """Create a stylized shockwave (`disc`, `starburst`, `ring`, or `dome`) with floor-clip guard."""
    name = params.get("name", "VFX_Shockwave")
    impact_frame = int(params.get("impact_frame", 15))
    duration = max(3, int(params.get("duration", 14)))
    max_radius = float(params.get("max_radius", 4.5))
    shape = params.get("shape", "disc").lower()  # disc | starburst | ring | dome
    core_color = params.get("core_color", [1.0, 0.94, 0.78])
    edge_color = params.get("edge_color", [1.0, 0.42, 0.08])
    strength = float(params.get("emission_strength", 16.0))
    floor_z = float(params.get("floor_z", 0.04))

    loc, direction = _resolve_contact_or_location(params, frame=impact_frame, default=[0.0, 0.0, floor_z])
    if params.get("ground_snap"):
        loc = (loc[0], loc[1], floor_z)

    # Determine orientation normal
    normal = params.get("normal")
    if not normal and params.get("align_to_direction") and direction is not None:
        normal = list(direction)

    # FLOOR-CLIP GUARD: if a tilted/vertical ring or disc would slice underground, cap max_radius cleanly!
    if params.get("floor_clip_guard", True) and not params.get("ground_snap") and normal is not None:
        n_vec = Vector(tuple(float(v) for v in normal)).normalized()
        vertical_span_factor = math.sqrt(max(0.0, 1.0 - n_vec.z * n_vec.z))
        if vertical_span_factor > 0.15:
            clearance = max(0.25, loc[2] - floor_z - 0.05)
            max_radius = min(max_radius, clearance / vertical_span_factor)

    if shape == "starburst":
        mesh = _build_starburst_mesh(name, spikes=int(params.get("spikes", 8)))
        obj = bpy.data.objects.new(name, mesh)
        obj.location = loc
        link_to_collection(obj, "VFX")
        mat = _create_fresnel_energy_material(f"{name}_Mat", core_color, edge_color, strength=strength, noise_scale=2.0)
        # Starbursts should be blazing solid emission fading via VFX_Opacity
        nodes = mat.node_tree.nodes
        links = mat.node_tree.links
        nodes.clear()
        out = nodes.new("ShaderNodeOutputMaterial")
        mix_s = nodes.new("ShaderNodeMixShader")
        tr = nodes.new("ShaderNodeBsdfTransparent")
        em = nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = _rgba(core_color)
        em.inputs["Strength"].default_value = strength
        op = nodes.new("ShaderNodeValue")
        op.name = "VFX_Opacity"
        op.outputs[0].default_value = 1.0
        links.new(op.outputs["Value"], mix_s.inputs["Fac"])
        links.new(tr.outputs["BSDF"], mix_s.inputs[1])
        links.new(em.outputs["Emission"], mix_s.inputs[2])
        links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
        assign_material(obj, mat)
        erode_node = None
    elif shape == "disc":
        mesh = _build_radial_disc_mesh(name, inner_r=0.42, outer_r=1.0, segs=44)
        obj = bpy.data.objects.new(name, mesh)
        obj.location = loc
        link_to_collection(obj, "VFX")
        mat, erode_node = _create_anime_slash_material(
            f"{name}_Mat",
            core_color=core_color,
            edge_color=edge_color,
            strength=strength,
            use_head_sweep=False,
        )
        assign_material(obj, mat)
    elif shape == "dome":
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0, location=loc)
        obj = bpy.context.active_object
        obj.name = name
        link_to_collection(obj, "VFX")
        mat = _create_fresnel_energy_material(f"{name}_Mat", core_color, edge_color, strength=strength, noise_scale=5.0)
        assign_material(obj, mat)
        erode_node = None
    else:  # ring
        minor_r = float(params.get("ring_thickness", 0.04))
        bpy.ops.mesh.primitive_torus_add(major_segments=48, minor_segments=16, major_radius=1.0, minor_radius=minor_r, location=loc)
        obj = bpy.context.active_object
        obj.name = name
        link_to_collection(obj, "VFX")
        mat = _create_fresnel_energy_material(f"{name}_Mat", core_color, edge_color, strength=strength, noise_scale=5.0)
        assign_material(obj, mat)
        erode_node = None

    if normal:
        n_vec = Vector(tuple(float(v) for v in normal))
        if n_vec.length > 1e-6:
            obj.rotation_euler = n_vec.normalized().to_track_quat("Z", "Y").to_euler()

    # Animate scale with snappy EXPO_OUT expansion
    if shape == "starburst":
        obj.scale = (0.15, 0.15, 0.15)
        obj.keyframe_insert("scale", frame=impact_frame)
        _set_curve_ease(obj, "scale", impact_frame, "EXPO", "EASE_OUT")
        obj.scale = (max_radius, max_radius, max_radius)
        obj.keyframe_insert("scale", frame=impact_frame + max(1, duration // 3))
        obj.scale = (max_radius * 0.2, max_radius * 0.2, max_radius * 0.2)
        obj.keyframe_insert("scale", frame=impact_frame + duration)
    else:
        obj.scale = (0.18, 0.18, 0.18)
        obj.keyframe_insert("scale", frame=impact_frame)
        _set_curve_ease(obj, "scale", impact_frame, "EXPO", "EASE_OUT")
        end_scale = (max_radius, max_radius, max_radius if shape == "dome" else 0.15)
        obj.scale = end_scale
        obj.keyframe_insert("scale", frame=impact_frame + duration)

    if erode_node is not None:
        erode_node.outputs[0].default_value = 0.0
        erode_node.outputs[0].keyframe_insert("default_value", frame=impact_frame)
        erode_node.outputs[0].default_value = 1.05
        erode_node.outputs[0].keyframe_insert("default_value", frame=impact_frame + duration)
    else:
        op_node = mat.node_tree.nodes.get("VFX_Opacity")
        if op_node is not None:
            op_node.outputs[0].default_value = 1.0
            op_node.outputs[0].keyframe_insert("default_value", frame=impact_frame)
            op_node.outputs[0].default_value = 0.0
            op_node.outputs[0].keyframe_insert("default_value", frame=impact_frame + duration)

    _keyframe_visibility_window(obj, impact_frame, impact_frame + duration)

    return {
        "vfx_name": obj.name,
        "shape": shape,
        "location": [round(v, 4) for v in loc],
        "impact_frame": impact_frame,
        "end_frame": impact_frame + duration,
        "max_radius": round(max_radius, 4),
    }


def handle_apply_vfx_shader(params: dict[str, Any]) -> dict[str, Any]:
    """Apply an animated procedural VFX shader (`rim_aura`, `dissolve`, `energy_shield`, `hologram`, `plasma`, `hit_flash`).

    `rim_aura` keeps character silhouettes & shading 100% readable under AgX with glowing Fresnel edges!
    """
    obj_names = params.get("object_names") or [params["object_name"]]
    effect = params["effect_type"].lower()
    color = params.get("color", [1.0, 0.10, 0.06])
    base_color = params.get("base_color", [0.22, 0.025, 0.025])
    frame_start = int(params.get("frame_start", 1))
    frame_end = int(params.get("frame_end", 30))
    strength = float(params.get("emission_strength", 8.5))

    mat_name = params.get("material_name") or f"{obj_names[0]}_VFX_{effect}"
    mat = ensure_material(mat_name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")

    if effect == "rim_aura":
        # Shaded dark/rich PBR core + glowing Fresnel rim aura -> readable 3D anatomy, zero AgX salmon washout!
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = _rgba(base_color)
        bsdf.inputs["Metallic"].default_value = float(params.get("metallic", 0.25))
        bsdf.inputs["Roughness"].default_value = float(params.get("roughness", 0.30))

        lw = nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = float(params.get("rim_blend", 0.42))

        ramp = nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.22
        ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)
        ramp.color_ramp.elements[1].position = 0.85
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        links.new(lw.outputs["Facing"], ramp.inputs["Fac"])

        intensity = nodes.new("ShaderNodeValue")
        intensity.name = "Aura_Intensity"
        intensity.outputs[0].default_value = strength

        mul = nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        links.new(ramp.outputs["Color"], mul.inputs[0])
        links.new(intensity.outputs["Value"], mul.inputs[1])

        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = _rgba(color)
            links.new(mul.outputs["Value"], bsdf.inputs["Emission Strength"])

        # Optional keyframe schedule for intensity (e.g., flare on stab -> fade out on defeat!)
        for kf in params.get("intensity_keyframes", []):
            intensity.outputs[0].default_value = float(kf["value"])
            intensity.outputs[0].keyframe_insert("default_value", frame=int(kf["frame"]))

        links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    elif effect == "dissolve":
        if hasattr(mat, "blend_method"):
            mat.blend_method = "CLIP"
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.15, 0.17, 0.22, 1.0)
        transp = nodes.new("ShaderNodeBsdfTransparent")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = float(params.get("noise_scale", 7.0))
        prog = nodes.new("ShaderNodeValue")
        prog.name = "Dissolve_Progress"
        prog.outputs[0].default_value = 0.0
        prog.outputs[0].keyframe_insert("default_value", frame=frame_start)
        prog.outputs[0].default_value = 1.0
        prog.outputs[0].keyframe_insert("default_value", frame=frame_end)
        gt = nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        links.new(noise.outputs["Fac"], gt.inputs[0])
        links.new(prog.outputs["Value"], gt.inputs[1])
        mix_vis = nodes.new("ShaderNodeMixShader")
        links.new(gt.outputs["Value"], mix_vis.inputs["Fac"])
        links.new(transp.outputs["BSDF"], mix_vis.inputs[1])
        links.new(bsdf.outputs["BSDF"], mix_vis.inputs[2])
        links.new(mix_vis.outputs["Shader"], out.inputs["Surface"])

    elif effect in ("energy_shield", "hologram", "plasma"):
        mat = _create_fresnel_energy_material(
            mat_name,
            core_color=color,
            edge_color=[min(1.0, c * 1.4) for c in color[:3]],
            strength=strength,
            noise_scale=14.0 if effect == "hologram" else 6.0,
        )
    elif effect == "hit_flash":
        em = nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = _rgba(color)
        em.inputs["Strength"].default_value = 0.0
        em.inputs["Strength"].keyframe_insert("default_value", frame=max(1, frame_start - 1))
        em.inputs["Strength"].default_value = strength
        em.inputs["Strength"].keyframe_insert("default_value", frame=frame_start)
        em.inputs["Strength"].default_value = 0.0
        em.inputs["Strength"].keyframe_insert("default_value", frame=frame_end)
        links.new(em.outputs["Emission"], out.inputs["Surface"])
    else:
        raise ValueError(f"Unsupported effect_type: {effect!r}. Use rim_aura, dissolve, energy_shield, hologram, plasma, hit_flash.")

    for oname in obj_names:
        assign_material(get_object(oname), mat)
    return {"objects": obj_names, "effect_type": effect, "material": mat.name}


def handle_create_impact_light(params: dict[str, Any]) -> dict[str, Any]:
    """Create a dynamic VFX flash light synced to an impact frame & optional live 3D contact point."""
    name = params.get("name", "VFX_ImpactLight")
    impact_frame = int(params.get("impact_frame", 15))
    decay_frames = int(params.get("decay_frames", 10))
    peak_energy = float(params.get("peak_energy", 900.0))
    color = params.get("color", [1.0, 0.78, 0.35])

    loc, _ = _resolve_contact_or_location(params, frame=impact_frame, default=[0.0, 0.0, 1.5])

    ldata = bpy.data.lights.new(name=f"{name}_Data", type="POINT")
    ldata.color = tuple(float(v) for v in color[:3])
    ldata.shadow_soft_size = float(params.get("radius", 0.30))
    lobj = bpy.data.objects.new(name=name, object_data=ldata)
    lobj.location = loc
    link_to_collection(lobj, "VFX_Lights")

    ldata.energy = 0.0
    ldata.keyframe_insert("energy", frame=max(1, impact_frame - 1))
    ldata.energy = peak_energy
    ldata.keyframe_insert("energy", frame=impact_frame)
    ldata.energy = peak_energy * 0.25
    ldata.keyframe_insert("energy", frame=impact_frame + max(2, decay_frames // 3))
    ldata.energy = 0.0
    ldata.keyframe_insert("energy", frame=impact_frame + decay_frames)

    return {
        "light_name": lobj.name,
        "location": [round(v, 4) for v in loc],
        "impact_frame": impact_frame,
        "peak_energy": peak_energy,
        "decay_frames": decay_frames,
    }


def _build_cross_flare_mesh(name: str, arm_length: float = 2.6, arm_width: float = 0.14) -> Any:
    """Build an iconic anime/Roblox X-cross lens flare diamond pair in the XY plane."""
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []
    # 3 crossing razor diamonds: main X-bars (+35deg, -35deg) + crisp horizontal anamorphic streak (0deg)
    bars = (
        (math.radians(34.0), arm_length * 0.92, arm_width * 0.95),
        (math.radians(-34.0), arm_length * 0.92, arm_width * 0.95),
        (0.0, arm_length * 1.15, arm_width * 0.55),
    )
    for ang, length, width in bars:
        ca, sa = math.cos(ang), math.sin(ang)
        px, py = -sa * width, ca * width
        lx, ly = ca * length, sa * length
        base = len(verts)
        verts.extend([(-lx, -ly, 0.0), (px, py, 0.0), (lx, ly, 0.0), (-px, -py, 0.0)])
        faces.append((base, base + 1, base + 2, base + 3))
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mesh


def _build_clash_lightning_mesh(name: str, ray_count: int = 10, radius: float = 1.65) -> Any:
    """Build sleek, needle-sharp anime clash electric spikes starting cleanly from center (zero donut hole)."""
    import random

    rng = random.Random(hash(name) & 0xFFFF)
    verts: list[tuple[float, float, float]] = []
    faces: list[tuple[int, int, int, int]] = []

    for i in range(ray_count):
        base_ang = (i / ray_count) * math.pi * 2.0 + rng.uniform(-0.16, 0.16)
        ray_len = radius * rng.uniform(0.55, 1.15)
        segs = 3
        pts: list[tuple[float, float]] = []
        for s in range(segs + 1):
            t = s / segs
            # Start right at r=0.0 so there is NEVER a black circular donut hole in the middle!
            r = t * ray_len
            jitter = rng.uniform(-0.08, 0.08) if 0 < s < segs else 0.0
            ca, sa = math.cos(base_ang), math.sin(base_ang)
            pts.append((ca * r - sa * jitter, sa * r + ca * jitter))

        for s in range(segs):
            x0, y0 = pts[s]
            x1, y1 = pts[s + 1]
            dx, dy = x1 - x0, y1 - y0
            ln = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / ln, dx / ln
            # Razor-thin needle taper (half as thick as before, tapering to a needle point)
            w0 = 0.022 * (1.0 - (s / segs) * 0.72)
            w1 = 0.022 * (1.0 - ((s + 1) / segs) * 0.94)
            idx = len(verts)
            verts.extend(
                [
                    (x0 - nx * w0, y0 - ny * w0, 0.0),
                    (x0 + nx * w0, y0 + ny * w0, 0.0),
                    (x1 + nx * w1, y1 + ny * w1, 0.0),
                    (x1 - nx * w1, y1 - ny * w1, 0.0),
                ]
            )
            faces.append((idx, idx + 1, idx + 2, idx + 3))

    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    return mesh


def _make_animated_flat_emission(name: str, color: list[float], strength: float) -> tuple[Any, Any]:
    """Create a crisp emission/transparent shader with an animatable `VFX_Opacity` driver."""
    mat = ensure_material(name)
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    if hasattr(mat, "shadow_method"):
        mat.shadow_method = "NONE"
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    mix_s = nodes.new("ShaderNodeMixShader")
    tr = nodes.new("ShaderNodeBsdfTransparent")
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = _rgba(color)
    em.inputs["Strength"].default_value = float(strength)
    op = nodes.new("ShaderNodeValue")
    op.name = "VFX_Opacity"
    op.outputs[0].default_value = 1.0
    links.new(op.outputs["Value"], mix_s.inputs["Fac"])
    links.new(tr.outputs["BSDF"], mix_s.inputs[1])
    links.new(em.outputs["Emission"], mix_s.inputs[2])
    links.new(mix_s.outputs["Shader"], out.inputs["Surface"])
    return mat, op


def handle_create_clash_burst_vfx(params: dict[str, Any]) -> dict[str, Any]:
    """Create a crisp, snappy (3-5 frame) anime/Roblox sword-clash burst right at the blade intersection:
      1. Razor-thin X-cross lens flare streaks (clears in 3-4 frames so blades stay vivid!)
      2. Needle-sharp radial electric arcs starting at r=0 (clears in 3-4 frames — ZERO lingering spider-webs!)
      3. Thin hollow expanding shockwave ring (NEVER a milky opaque snowball hiding the crossed swords!)
    """
    name = params.get("name", "VFX_ClashBurst")
    impact_frame = int(params.get("impact_frame", 28))
    duration = max(4, min(6, int(params.get("duration", 5))))
    scale = float(params.get("scale", 1.0))
    primary_color = params.get("primary_color", [1.0, 0.72, 0.18])
    core_color = params.get("core_color", [1.0, 0.98, 0.92])
    floor_z = float(params.get("floor_z", 0.04))

    loc, _ = _resolve_contact_or_location(params, frame=impact_frame, default=[0.0, 0.0, 1.5])
    cam_normal = Vector(tuple(float(v) for v in params.get("normal", [0.0, -1.0, 0.12]))).normalized()
    flare_loc = (loc[0] + cam_normal.x * 0.12, loc[1] + cam_normal.y * 0.12, loc[2] + cam_normal.z * 0.12)
    cam_rot = cam_normal.to_track_quat("Z", "Y").to_euler()

    created: list[str] = []

    # 1. Razor-Thin 3-Frame X-Cross Lens Flare Core + Colored Outer Halo
    for suffix, col, mult_s, strength, dur_f in (
        ("CrossFlare_Core", core_color, 0.85 * scale, 10.5, 3),
        ("CrossFlare_Halo", primary_color, 1.08 * scale, 6.5, 4),
    ):
        mesh = _build_cross_flare_mesh(f"{name}_{suffix}", arm_length=1.45, arm_width=0.042 if "Core" in suffix else 0.075)
        obj = bpy.data.objects.new(f"{name}_{suffix}", mesh)
        obj.location = flare_loc
        obj.rotation_euler = cam_rot
        link_to_collection(obj, "VFX")
        mat, op = _make_animated_flat_emission(f"{name}_{suffix}_Mat", col, strength)
        assign_material(obj, mat)

        obj.scale = (0.35 * mult_s, 0.35 * mult_s, 1.0)
        obj.keyframe_insert("scale", frame=impact_frame)
        _set_curve_ease(obj, "scale", impact_frame, "EXPO", "EASE_OUT")
        obj.scale = (1.05 * mult_s, 1.05 * mult_s, 1.0)
        obj.keyframe_insert("scale", frame=impact_frame + 1)
        obj.scale = (0.08 * mult_s, 1.18 * mult_s, 1.0)
        obj.keyframe_insert("scale", frame=impact_frame + dur_f)

        op.outputs[0].default_value = 0.92
        op.outputs[0].keyframe_insert("default_value", frame=impact_frame)
        op.outputs[0].default_value = 0.65
        op.outputs[0].keyframe_insert("default_value", frame=impact_frame + 1)
        op.outputs[0].default_value = 0.0
        op.outputs[0].keyframe_insert("default_value", frame=impact_frame + dur_f)
        _keyframe_visibility_window(obj, impact_frame, impact_frame + dur_f)
        created.append(obj.name)

    # 2. Snappy 3-Frame Needle-Sharp Electric Clash Spikes (ZERO lingering spider-web, ZERO black center hole!)
    bolts_dur = 3
    bolts_mesh = _build_clash_lightning_mesh(f"{name}_Bolts", ray_count=10, radius=1.25 * scale)
    bolts = bpy.data.objects.new(f"{name}_Bolts", bolts_mesh)
    bolts.location = flare_loc
    bolts.rotation_euler = cam_rot
    link_to_collection(bolts, "VFX")
    b_mat, b_op = _make_animated_flat_emission(f"{name}_Bolts_Mat", primary_color, 11.5)
    assign_material(bolts, b_mat)

    bolts.scale = (0.45, 0.45, 1.0)
    bolts.keyframe_insert("scale", frame=impact_frame)
    _set_curve_ease(bolts, "scale", impact_frame, "EXPO", "EASE_OUT")
    bolts.scale = (1.05, 1.05, 1.0)
    bolts.keyframe_insert("scale", frame=impact_frame + 1)
    bolts.scale = (0.20, 0.20, 1.0)
    bolts.keyframe_insert("scale", frame=impact_frame + bolts_dur)

    b_op.outputs[0].default_value = 0.95
    b_op.outputs[0].keyframe_insert("default_value", frame=impact_frame)
    b_op.outputs[0].default_value = 0.60
    b_op.outputs[0].keyframe_insert("default_value", frame=impact_frame + 1)
    b_op.outputs[0].default_value = 0.0
    b_op.outputs[0].keyframe_insert("default_value", frame=impact_frame + bolts_dur)
    _keyframe_visibility_window(bolts, impact_frame, impact_frame + bolts_dur)
    created.append(bolts.name)

    # 3. Thin Hollow Expanding Shockwave Ring (transparent center keeps crossed swords 100% crisp & readable!)
    ripple_res = handle_create_shockwave_vfx(
        {
            "name": f"{name}_ShockRing",
            "shape": "ring",
            "ring_thickness": 0.028,
            "location": [loc[0], loc[1], loc[2]],
            "normal": [cam_normal.x, cam_normal.y, cam_normal.z],
            "impact_frame": impact_frame,
            "duration": duration,
            "max_radius": 1.45 * scale,
            "core_color": core_color,
            "edge_color": primary_color,
            "emission_strength": 9.5,
            "floor_clip_guard": True,
            "floor_z": floor_z,
        }
    )
    created.append(ripple_res["vfx_name"])

    return {
        "vfx_name": name,
        "location": [round(v, 4) for v in loc],
        "impact_frame": impact_frame,
        "end_frame": impact_frame + duration,
        "created_objects": created,
    }


def get_handlers() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "create_particle_vfx": handle_create_particle_vfx,
        "create_ribbon_trail": handle_create_ribbon_trail,
        "create_crescent_slash_vfx": handle_create_crescent_slash_vfx,
        "create_clash_burst_vfx": handle_create_clash_burst_vfx,
        "create_beam_vfx": handle_create_beam_vfx,
        "create_shockwave_vfx": handle_create_shockwave_vfx,
        "apply_vfx_shader": handle_apply_vfx_shader,
        "create_impact_light": handle_create_impact_light,
    }
