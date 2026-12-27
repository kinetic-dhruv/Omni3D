"""FastMCP Server for the Blender Model, Animation, VFX, Physics, and Cinematic Pipeline."""

from __future__ import annotations

import json
from typing import Any, Literal

try:
    from mcp.server.mcpserver import MCPServer
except ImportError:
    from mcp.server.fastmcp import FastMCP as MCPServer  # type: ignore[no-redef]

from .client import BlenderBridgeClient
from .schemas import KeyframeItem, MaterialSpec, ShotBlueprint, SocketSpec

mcp = MCPServer(
    "blender-vfx-mcp",
    instructions=(
        "AI-driven 3D Model, Rigging, Animation, VFX, Physics, and Cinematic Pipeline for Blender. "
        "Follow the 6-stage workflow: (1) configure_scene & import/create models with sockets, "
        "(2) rig & bind meshes, (3) block primary animation & procedural motion, (4) apply hitstop/time-ramps, "
        "(5) attach socket-driven VFX (ribbons, particles, beams, shockwaves, impact lights) & physics, "
        "(6) direct camera, camera shake, compositor post-FX, and render_preview to visually verify."
    ),
)

_client: BlenderBridgeClient | None = None


def get_client() -> BlenderBridgeClient:
    global _client
    if _client is None:
        _client = BlenderBridgeClient()
    return _client


def set_client(client: BlenderBridgeClient) -> None:
    """Allow tests or custom integrations to inject a configured client."""
    global _client
    _client = client


def _call(command: str, params: dict[str, Any] | None = None) -> str:
    result = get_client().send_command(command, params or {})
    return json.dumps(result, indent=2, default=str)


# ---------------------------------------------------------------------------
# 1. Scene, Preview & Export Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def ping_blender() -> str:
    """Check connectivity to the Blender VFX MCP Bridge and list available Blender commands."""
    return _call("ping")


@mcp.tool()
def get_scene_state() -> str:
    """Inspect the active Blender scene: objects, rigs, animations, registered sockets, and timeline."""
    return _call("get_scene_state")


@mcp.tool()
def configure_scene(
    fps: int = 30,
    frame_start: int = 1,
    frame_end: int = 120,
    render_engine: Literal["EEVEE", "CYCLES"] = "EEVEE",
    resolution_x: int = 1920,
    resolution_y: int = 1080,
    samples: int = 32,
    motion_blur: bool = True,
    world_color: list[float] | None = None,
    world_strength: float = 0.25,
    clear_scene: bool = False,
) -> str:
    """Configure timeline, FPS, render engine (EEVEE Next / Cycles), motion blur, AgX, and dark VFX world."""
    params: dict[str, Any] = {
        "fps": fps,
        "frame_start": frame_start,
        "frame_end": frame_end,
        "render_engine": render_engine,
        "resolution_x": resolution_x,
        "resolution_y": resolution_y,
        "samples": samples,
        "motion_blur": motion_blur,
        "world_strength": world_strength,
        "clear_scene": clear_scene,
    }
    if world_color is not None:
        params["world_color"] = world_color
    return _call("configure_scene", params)


@mcp.tool()
def render_preview(
    frames: list[int] | None = None,
    frame_count: int = 4,
    width: int = 960,
    height: int = 540,
    output_dir: str = "/tmp/blender_vfx_previews",
    prefix: str = "preview",
) -> str:
    """Render key frames to PNG files so the AI can visually verify motion, framing, and VFX."""
    return _call(
        "render_preview",
        {
            "frames": frames,
            "frame_count": frame_count,
            "width": width,
            "height": height,
            "output_dir": output_dir,
            "prefix": prefix,
        },
    )


@mcp.tool()
def export_pipeline_asset(
    filepath: str,
    format: Literal["GLB", "FBX", "USD", "ALEMBIC", "BLEND"] = "GLB",
    export_animations: bool = True,
    apply_modifiers: bool = False,
) -> str:
    """Export the animated model/VFX scene to GLB, FBX, USD, Alembic, or .blend for downstream engines."""
    return _call(
        "export_pipeline_asset",
        {
            "filepath": filepath,
            "format": format,
            "export_animations": export_animations,
            "apply_modifiers": apply_modifiers,
        },
    )


@mcp.tool()
def execute_blender_python(code: str) -> str:
    """Advanced escape hatch: run custom bpy Python code inside Blender and return `result` variable."""
    return _call("execute_python", {"code": code})


# ---------------------------------------------------------------------------
# 2. Model Pipeline & Socket Registry Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def import_pipeline_model(
    filepath: str,
    asset_id: str | None = None,
    root_name: str | None = None,
    location: list[float] | None = None,
    rotation_deg: list[float] | None = None,
    scale: float | list[float] = 1.0,
    sockets: list[SocketSpec] | None = None,
) -> str:
    """Import a model from your external model pipeline (.glb/.fbx/.obj/.usd/.blend) with root & VFX sockets."""
    params: dict[str, Any] = {
        "filepath": filepath,
        "scale": scale,
        "sockets": [s.model_dump(exclude_none=True) for s in (sockets or [])],
    }
    if asset_id:
        params["asset_id"] = asset_id
    if root_name:
        params["root_name"] = root_name
    if location:
        params["location"] = location
    if rotation_deg:
        params["rotation_deg"] = rotation_deg
    return _call("import_pipeline_model", params)


@mcp.tool()
def create_procedural_model(
    name: str,
    primitive: Literal["cube", "sphere", "orb", "icosphere", "cylinder", "cone", "torus", "plane", "blade"] = "cube",
    location: list[float] | None = None,
    rotation_deg: list[float] | None = None,
    scale: list[float] | None = None,
    material: MaterialSpec | None = None,
    modifiers: list[dict[str, Any]] | None = None,
    sockets: list[SocketSpec] | None = None,
) -> str:
    """Create a procedural model/weapon/environment prop with modifiers, PBR/emissive shader, and VFX sockets."""
    params: dict[str, Any] = {
        "name": name,
        "primitive": primitive,
        "location": location or [0.0, 0.0, 0.0],
        "rotation_deg": rotation_deg or [0.0, 0.0, 0.0],
        "scale": scale or [1.0, 1.0, 1.0],
        "modifiers": modifiers or [],
        "sockets": [s.model_dump(exclude_none=True) for s in (sockets or [])],
    }
    if material is not None:
        params["material"] = material.model_dump(exclude_none=True)
    return _call("create_procedural_model", params)


@mcp.tool()
def register_socket(
    owner_name: str,
    socket_name: str,
    local_offset: list[float] | None = None,
    rotation_deg: list[float] | None = None,
    bone_name: str | None = None,
) -> str:
    """Register a named VFX/weapon attachment socket on a model or armature bone."""
    return _call(
        "register_socket",
        {
            "owner_name": owner_name,
            "socket_name": socket_name,
            "local_offset": local_offset or [0.0, 0.0, 0.0],
            "rotation_deg": rotation_deg or [0.0, 0.0, 0.0],
            "bone_name": bone_name,
        },
    )


@mcp.tool()
def attach_to_socket(
    child_name: str,
    socket_object: str,
    local_offset: list[float] | None = None,
    rotation_deg: list[float] | None = None,
) -> str:
    """Parent a weapon, prop, or VFX emitter onto a registered socket object."""
    return _call(
        "attach_to_socket",
        {
            "child_name": child_name,
            "socket_object": socket_object,
            "local_offset": local_offset or [0.0, 0.0, 0.0],
            "rotation_deg": rotation_deg or [0.0, 0.0, 0.0],
        },
    )


@mcp.tool()
def list_sockets(owner_name: str | None = None) -> str:
    """List all registered pipeline sockets (optionally filtered by owner object/rig)."""
    return _call("list_sockets", {"owner_name": owner_name} if owner_name else {})


# ---------------------------------------------------------------------------
# 3. Rigging & IK Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def create_block_avatar(
    name: str = "Pip", location: list[float] | None = None, animate: bool = True
) -> str:
    """Create a clothed segmented block avatar facing -Y with optional idle, wave and in-place walk (frames 1–144 at 24 fps)."""
    return _call("create_block_avatar", {"name": name, "location": location, "animate": animate})


@mcp.tool()
def create_block_combat_rig(
    name: str = "BlockFighter",
    preset: Literal["R6", "R15"] = "R6",
    facing_deg: float = -90.0,
    location: list[float] | None = None,
    body_color: list[float] | None = None,
    with_sword: bool = True,
    blade_length: float = 1.95,
    blade_color: list[float] | None = None,
    blade_emission_color: list[float] | None = None,
    blade_emission_strength: float = 5.5,
) -> str:
    """Create a hip-pivoted Roblox R6/R15-style block combat rig (zero waist detachment, animated head, weapon grip & sockets)."""
    return _call(
        "create_block_combat_rig",
        {
            "name": name,
            "preset": preset,
            "facing_deg": facing_deg,
            "location": location or [0.0, 0.0, 0.0],
            "body_color": body_color or [0.56, 0.59, 0.65, 1.0],
            "with_sword": with_sword,
            "blade_length": blade_length,
            "blade_color": blade_color or [0.80, 0.94, 1.0, 1.0],
            "blade_emission_color": blade_emission_color or [0.35, 0.82, 1.0, 1.0],
            "blade_emission_strength": blade_emission_strength,
        },
    )


@mcp.tool()
def create_humanoid_rig(
    name: str = "Hero_Rig",
    height: float = 1.8,
    location: list[float] | None = None,
    enable_ik: bool = True,
    create_default_sockets: bool = True,
) -> str:
    """Spawn a humanoid armature with hand/foot IK targets and default weapon/VFX sockets."""
    return _call(
        "create_humanoid_rig",
        {
            "name": name,
            "height": height,
            "location": location or [0.0, 0.0, 0.0],
            "enable_ik": enable_ik,
            "create_default_sockets": create_default_sockets,
        },
    )


@mcp.tool()
def bind_mesh_to_rig(
    mesh_name: str,
    armature_name: str,
    mode: Literal["ARMATURE_AUTO", "ARMATURE_ENVELOPE", "ARMATURE_NAME", "BONE"] = "ARMATURE_AUTO",
    bone_name: str | None = None,
) -> str:
    """Bind a model pipeline mesh to an armature using automatic weights or rigid bone parenting."""
    params: dict[str, Any] = {
        "mesh_name": mesh_name,
        "armature_name": armature_name,
        "mode": mode,
    }
    if bone_name:
        params["bone_name"] = bone_name
    return _call("bind_mesh_to_rig", params)


@mcp.tool()
def add_ik_constraint(
    armature_name: str,
    bone_name: str,
    target_object: str,
    target_bone: str | None = None,
    pole_object: str | None = None,
    pole_bone: str | None = None,
    chain_length: int = 2,
    influence: float = 1.0,
) -> str:
    """Attach an Inverse Kinematics (IK) constraint to an armature bone."""
    return _call(
        "add_ik_constraint",
        {
            "armature_name": armature_name,
            "bone_name": bone_name,
            "target_object": target_object,
            "target_bone": target_bone,
            "pole_object": pole_object,
            "pole_bone": pole_bone,
            "chain_length": chain_length,
            "influence": influence,
        },
    )


# ---------------------------------------------------------------------------
# 4. Animation & NLA Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def set_keyframes(
    object_name: str,
    keyframes: list[KeyframeItem],
    bone_name: str | None = None,
    action_name: str | None = None,
) -> str:
    """Insert object or pose-bone keyframes with explicit interpolation (BEZIER, EXPO, BACK, ELASTIC, BOUNCE) and easing."""
    return _call(
        "set_keyframes",
        {
            "object_name": object_name,
            "bone_name": bone_name,
            "action_name": action_name,
            "keyframes": [k.model_dump(exclude_none=True) for k in keyframes],
        },
    )


@mcp.tool()
def apply_combat_easing_profile(
    object_names: list[str],
    beats: list[dict[str, Any]],
) -> str:
    """Apply snappy Roblox/anime easing profiles (`anticipation`, `windup`, `strike`, `snap`, `hitstop`, `recoil`, `fall`, `bounce`, `settle`) across fighter parts."""
    return _call("apply_combat_easing_profile", {"object_names": object_names, "beats": beats})


@mcp.tool()
def apply_overlapping_action(
    object_offsets: dict[str, int],
    protected_frames: list[int] | None = None,
) -> str:
    """Offset non-impact keyframes across joints (pelvis leads -1f, torso 0f, head/elbows +1f, sword wrist +2f) for fluid kinematic follow-through."""
    return _call(
        "apply_overlapping_action",
        {
            "object_offsets": object_offsets,
            "protected_frames": protected_frames or [],
        },
    )


@mcp.tool()
def add_secondary_life_motion(
    breathing: list[dict[str, Any]] | None = None,
    tremor_windows: list[dict[str, Any]] | None = None,
    seed: int = 19,
) -> str:
    """Layer organic combat breathing/readiness rhythm and high-frequency clash-struggle / impale shock tremor onto characters."""
    return _call(
        "add_secondary_life_motion",
        {
            "breathing": breathing or [],
            "tremor_windows": tremor_windows or [],
            "seed": seed,
        },
    )


@mcp.tool()
def solve_ground_and_floor_clamp(
    root_object: str,
    mesh_names: list[str],
    floor_z: float = 0.0,
    frame_start: int | None = None,
    frame_end: int | None = None,
    mode: Literal["ground_snap", "clamp_only"] = "ground_snap",
    jump_windows: list[list[int]] | None = None,
) -> str:
    """Solve per-frame world bounding boxes so feet stay grounded and falls/collapses NEVER slice underground."""
    params: dict[str, Any] = {
        "root_object": root_object,
        "mesh_names": mesh_names,
        "floor_z": floor_z,
        "mode": mode,
        "jump_windows": jump_windows or [],
    }
    if frame_start is not None:
        params["frame_start"] = frame_start
    if frame_end is not None:
        params["frame_end"] = frame_end
    return _call("solve_ground_and_floor_clamp", params)


@mcp.tool()
def generate_procedural_motion(
    object_name: str,
    motion_type: Literal["combat_slash", "hover_idle", "recoil_kick", "spin_charge", "leap_impact"],
    frame_start: int = 1,
    frame_end: int = 60,
    intensity: float = 1.0,
    bone_name: str | None = None,
    action_name: str | None = None,
) -> str:
    """Generate expressive animation curves with anticipation, snap, overshoot, and follow-through."""
    return _call(
        "generate_procedural_motion",
        {
            "object_name": object_name,
            "motion_type": motion_type,
            "frame_start": frame_start,
            "frame_end": frame_end,
            "intensity": intensity,
            "bone_name": bone_name,
            "action_name": action_name,
        },
    )


@mcp.tool()
def nla_layer_action(
    object_name: str,
    action_name: str,
    start_frame: int = 1,
    blend_type: Literal["REPLACE", "ADD", "COMBINE"] = "REPLACE",
    blend_in: float = 4.0,
    blend_out: float = 4.0,
    repeat: float = 1.0,
    scale: float = 1.0,
) -> str:
    """Push an Action onto an NLA track for non-destructive animation layering and blending."""
    return _call(
        "nla_layer_action",
        {
            "object_name": object_name,
            "action_name": action_name,
            "start_frame": start_frame,
            "blend_type": blend_type,
            "blend_in": blend_in,
            "blend_out": blend_out,
            "repeat": repeat,
            "scale": scale,
        },
    )


# ---------------------------------------------------------------------------
# 5. Advanced VFX Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def create_particle_vfx(
    name: str = "VFX_Particles",
    preset: Literal["sparks", "embers", "magic_orbs", "debris", "smoke_wisps"] = "sparks",
    attach_to: str | None = None,
    at_contact: list[str] | None = None,
    location: list[float] | None = None,
    direction: list[float] | None = None,
    spread: float = 2.2,
    frame_start: int = 15,
    frame_end: int = 21,
    count: int = 180,
    lifetime: int = 24,
    speed: float = 7.5,
    color: list[float] | None = None,
    emission_strength: float = 22.0,
) -> str:
    """Create a directional, contact-synced HDR emissive particle burst."""
    return _call(
        "create_particle_vfx",
        {
            "name": name,
            "preset": preset,
            "attach_to": attach_to,
            "at_contact": at_contact,
            "location": location,
            "direction": direction,
            "spread": spread,
            "frame_start": frame_start,
            "frame_end": frame_end,
            "count": count,
            "lifetime": lifetime,
            "speed": speed,
            "color": color or [1.0, 0.65, 0.18],
            "emission_strength": emission_strength,
        },
    )


@mcp.tool()
def create_ribbon_trail(
    tip_target: str,
    base_target: str | None = None,
    name: str = "VFX_SlashRibbon",
    frame_start: int = 10,
    frame_end: int = 28,
    substeps: int = 4,
    trail_length: float = 0.42,
    width: float = 0.35,
    core_color: list[float] | None = None,
    edge_color: list[float] | None = None,
    emission_strength: float = 18.0,
    fade_frames: int = 8,
) -> str:
    """Sample sub-frame blade/socket trajectories to build a time-swept slash ribbon that strictly trails behind the moving blade."""
    return _call(
        "create_ribbon_trail",
        {
            "name": name,
            "tip_target": tip_target,
            "base_target": base_target,
            "frame_start": frame_start,
            "frame_end": frame_end,
            "substeps": substeps,
            "trail_length": trail_length,
            "width": width,
            "core_color": core_color or [0.85, 0.96, 1.0],
            "edge_color": edge_color or [0.15, 0.55, 1.0],
            "emission_strength": emission_strength,
            "fade_frames": fade_frames,
        },
    )


@mcp.tool()
def create_crescent_slash_vfx(
    name: str = "VFX_CrescentSlash",
    shape: Literal["crescent", "thrust_cone"] = "crescent",
    location: list[float] | None = None,
    direction: list[float] | None = None,
    rotation_deg: list[float] | None = None,
    frame_start: int = 15,
    duration: int = 10,
    radius: float = 2.1,
    arc_degrees: float = 150.0,
    sweep_degrees: float = 45.0,
    core_color: list[float] | None = None,
    edge_color: list[float] | None = None,
    emission_strength: float = 11.0,
) -> str:
    """Create a sculpted 3D anime/Roblox tapered crescent slash arc or piercing thrust wind-cone with alpha erosion."""
    params: dict[str, Any] = {
        "name": name,
        "shape": shape,
        "frame_start": frame_start,
        "duration": duration,
        "radius": radius,
        "arc_degrees": arc_degrees,
        "sweep_degrees": sweep_degrees,
        "core_color": core_color or [0.92, 0.98, 1.0],
        "edge_color": edge_color or [0.15, 0.58, 1.0],
        "emission_strength": emission_strength,
    }
    if location:
        params["location"] = location
    if direction:
        params["direction"] = direction
    if rotation_deg:
        params["rotation_deg"] = rotation_deg
    return _call("create_crescent_slash_vfx", params)


@mcp.tool()
def create_clash_burst_vfx(
    name: str = "VFX_ClashBurst",
    impact_frame: int = 28,
    location: list[float] | None = None,
    at_contact: list[str] | None = None,
    duration: int = 10,
    scale: float = 1.0,
    primary_color: list[float] | None = None,
    core_color: list[float] | None = None,
) -> str:
    """Create a multi-layered anime sword-clash burst (X-cross flares, radial electric bolts, shock ripple, and pressure dome)."""
    params: dict[str, Any] = {
        "name": name,
        "impact_frame": impact_frame,
        "duration": duration,
        "scale": scale,
        "primary_color": primary_color or [1.0, 0.78, 0.25],
        "core_color": core_color or [1.0, 0.98, 0.92],
    }
    if location:
        params["location"] = location
    if at_contact:
        params["at_contact"] = at_contact
    return _call("create_clash_burst_vfx", params)


@mcp.tool()
def create_beam_vfx(
    source_object: str,
    target_object: str,
    name: str = "VFX_Beam",
    frame_start: int = 15,
    frame_end: int = 55,
    radius: float = 0.12,
    core_color: list[float] | None = None,
    edge_color: list[float] | None = None,
    emission_strength: float = 28.0,
) -> str:
    """Create a dynamically stretched energy/laser beam locked between two sockets or objects."""
    return _call(
        "create_beam_vfx",
        {
            "name": name,
            "source_object": source_object,
            "target_object": target_object,
            "frame_start": frame_start,
            "frame_end": frame_end,
            "radius": radius,
            "core_color": core_color or [1.0, 0.95, 0.9],
            "edge_color": edge_color or [0.15, 0.6, 1.0],
            "emission_strength": emission_strength,
        },
    )


@mcp.tool()
def create_shockwave_vfx(
    impact_frame: int = 20,
    name: str = "VFX_Shockwave",
    shape: Literal["disc", "starburst", "ring", "dome"] = "disc",
    at_object: str | None = None,
    location: list[float] | None = None,
    normal: list[float] | None = None,
    ground_snap: bool = False,
    duration: int = 14,
    max_radius: float = 4.5,
    core_color: list[float] | None = None,
    edge_color: list[float] | None = None,
    emission_strength: float = 16.0,
) -> str:
    """Create a stylized shockwave (`disc`, `starburst`, `ring`, `dome`) with automatic floor-clip guard."""
    params: dict[str, Any] = {
        "name": name,
        "impact_frame": impact_frame,
        "shape": shape,
        "at_object": at_object,
        "location": location,
        "ground_snap": ground_snap,
        "duration": duration,
        "max_radius": max_radius,
        "core_color": core_color or [1.0, 0.94, 0.78],
        "edge_color": edge_color or [1.0, 0.42, 0.08],
        "emission_strength": emission_strength,
    }
    if normal:
        params["normal"] = normal
    return _call("create_shockwave_vfx", params)


@mcp.tool()
def apply_vfx_shader(
    object_name: str,
    effect_type: Literal["rim_aura", "dissolve", "energy_shield", "hologram", "plasma", "hit_flash"],
    object_names: list[str] | None = None,
    color: list[float] | None = None,
    base_color: list[float] | None = None,
    frame_start: int = 1,
    frame_end: int = 30,
    emission_strength: float = 8.5,
    intensity_keyframes: list[dict[str, Any]] | None = None,
) -> str:
    """Apply an animated procedural VFX shader (`rim_aura` keeps character silhouettes readable with glowing edges!)."""
    params: dict[str, Any] = {
        "object_name": object_name,
        "effect_type": effect_type,
        "color": color or [1.0, 0.10, 0.06],
        "frame_start": frame_start,
        "frame_end": frame_end,
        "emission_strength": emission_strength,
    }
    if object_names:
        params["object_names"] = object_names
    if base_color:
        params["base_color"] = base_color
    if intensity_keyframes:
        params["intensity_keyframes"] = intensity_keyframes
    return _call("apply_vfx_shader", params)


@mcp.tool()
def create_impact_light(
    impact_frame: int = 20,
    name: str = "VFX_ImpactLight",
    at_object: str | None = None,
    location: list[float] | None = None,
    peak_energy: float = 2500.0,
    decay_frames: int = 12,
    color: list[float] | None = None,
) -> str:
    """Spawn a dynamic flash point light synced to an impact frame with exponential decay."""
    return _call(
        "create_impact_light",
        {
            "name": name,
            "impact_frame": impact_frame,
            "at_object": at_object,
            "location": location,
            "peak_energy": peak_energy,
            "decay_frames": decay_frames,
            "color": color or [1.0, 0.75, 0.35],
        },
    )


# ---------------------------------------------------------------------------
# 6. Physics & Simulation Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def setup_rigid_body_destruction(
    name: str = "Destruction_Burst",
    location: list[float] | None = None,
    shard_count: int = 16,
    impact_frame: int = 20,
    blast_strength: float = 450.0,
    ground_object: str | None = None,
) -> str:
    """Create a triggered rigid-body destruction burst that shatters outward at impact_frame."""
    return _call(
        "setup_rigid_body_destruction",
        {
            "name": name,
            "location": location or [0.0, 0.0, 1.0],
            "shard_count": shard_count,
            "impact_frame": impact_frame,
            "blast_strength": blast_strength,
            "ground_object": ground_object,
        },
    )


@mcp.tool()
def setup_smoke_fire_sim(
    name: str = "VFX_FireSmoke",
    location: list[float] | None = None,
    domain_size: list[float] | None = None,
    flow_type: Literal["SMOKE", "FIRE", "BOTH"] = "BOTH",
    resolution: int = 64,
    frame_start: int = 15,
    frame_end: int = 75,
    emit_end: int = 30,
) -> str:
    """Set up a Mantaflow volumetric fire/smoke domain + animated inflow emitter with blackbody shading."""
    return _call(
        "setup_smoke_fire_sim",
        {
            "name": name,
            "location": location or [0.0, 0.0, 1.0],
            "domain_size": domain_size or [4.0, 4.0, 5.0],
            "flow_type": flow_type,
            "resolution": resolution,
            "frame_start": frame_start,
            "frame_end": frame_end,
            "emit_end": emit_end,
        },
    )


@mcp.tool()
def setup_cloth_sim(
    object_name: str,
    collider_object: str | None = None,
    pin_vertex_group: str | None = None,
    wind_strength: float = 4.0,
    wind_turbulence: float = 2.0,
) -> str:
    """Enable Cloth simulation on a cape/garment/banner mesh with optional collision and wind turbulence."""
    return _call(
        "setup_cloth_sim",
        {
            "object_name": object_name,
            "collider_object": collider_object,
            "pin_vertex_group": pin_vertex_group,
            "wind_strength": wind_strength,
            "wind_turbulence": wind_turbulence,
        },
    )


@mcp.tool()
def create_grounded_arena_floor(
    name: str = "Arena_Floor",
    size: float = 36.0,
    floor_z: float = 0.0,
    ring_radius: float = 4.6,
    tile_scale: float = 18.0,
    add_arena_ring: bool = True,
) -> str:
    """Create a visually grounded slate-tiled combat arena floor with subtle ring markings, particle bounce collider, and solid passive rigid-body floor slab."""
    return _call(
        "create_grounded_arena_floor",
        {
            "name": name,
            "size": size,
            "floor_z": floor_z,
            "ring_radius": ring_radius,
            "tile_scale": tile_scale,
            "add_arena_ring": add_arena_ring,
        },
    )


@mcp.tool()
def solve_character_collisions(
    characters: list[dict[str, Any]],
    floor_z: float = 0.0,
    frame_start: int | None = None,
    frame_end: int | None = None,
    spawn_movement_fx: bool = True,
    skid_speed_threshold: float = 2.8,
    ground_object: str | None = "Arena_Floor",
    camera_name: str | None = None,
) -> str:
    """Solve per-frame character floor anchoring, body-vs-body capsule collisions, grounded footstep/skid/body-slam FX, and run a full-timeline collision audit."""
    params: dict[str, Any] = {
        "characters": characters,
        "floor_z": floor_z,
        "spawn_movement_fx": spawn_movement_fx,
        "skid_speed_threshold": skid_speed_threshold,
        "ground_object": ground_object,
    }
    if frame_start is not None:
        params["frame_start"] = frame_start
    if frame_end is not None:
        params["frame_end"] = frame_end
    if camera_name is not None:
        params["camera_name"] = camera_name
    return _call("solve_character_collisions", params)


@mcp.tool()
def drop_weapon_with_physics(
    weapon_pivot: str,
    weapon_meshes: list[str],
    drop_frame: int,
    name: str = "Dropped_Weapon",
    ground_object: str = "Arena_Floor",
    floor_z: float = 0.0,
    release_velocity_offset: list[float] | None = None,
    spark_color: list[float] | None = None,
    spawn_clang_sparks: bool = True,
) -> str:
    """Detach a held weapon at drop_frame into a real Bullet Rigid-Body mesh that inherits hand momentum, falls, bounces off the floor with sparks, and settles physically flat."""
    params: dict[str, Any] = {
        "name": name,
        "weapon_pivot": weapon_pivot,
        "weapon_meshes": weapon_meshes,
        "drop_frame": drop_frame,
        "ground_object": ground_object,
        "floor_z": floor_z,
        "spawn_clang_sparks": spawn_clang_sparks,
    }
    if release_velocity_offset is not None:
        params["release_velocity_offset"] = release_velocity_offset
    if spark_color is not None:
        params["spark_color"] = spark_color
    return _call("drop_weapon_with_physics", params)


@mcp.tool()
def bake_simulations() -> str:
    """Bake all physics and particle point caches for deterministic playback and export."""
    return _call("bake_simulations")


# ---------------------------------------------------------------------------
# 7. Cinematics & Post-Processing Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def create_cinematic_camera(
    name: str = "Cine_Camera",
    preset: Literal["static", "dolly_in", "orbit", "crane_up"] = "dolly_in",
    location: list[float] | None = None,
    target_object: str | None = None,
    target_location: list[float] | None = None,
    focal_length: float = 38.0,
    use_dof: bool = True,
    fstop: float = 2.8,
    set_active: bool = True,
) -> str:
    """Create a cinematic tracked camera with motion preset and Depth of Field."""
    return _call(
        "create_cinematic_camera",
        {
            "name": name,
            "preset": preset,
            "location": location or [0.0, -7.0, 2.2],
            "target_object": target_object,
            "target_location": target_location or [0.0, 0.0, 1.0],
            "focal_length": focal_length,
            "use_dof": use_dof,
            "fstop": fstop,
            "set_active": set_active,
        },
    )


@mcp.tool()
def add_camera_shake(
    impact_frame: int = 20,
    duration: int = 16,
    amplitude: float = 0.25,
    camera_name: str | None = None,
    seed: int = 7,
) -> str:
    """Add trauma-decayed procedural camera shake starting at impact_frame without breaking camera tracking."""
    return _call(
        "add_camera_shake",
        {
            "camera_name": camera_name,
            "impact_frame": impact_frame,
            "duration": duration,
            "amplitude": amplitude,
            "seed": seed,
        },
    )


@mcp.tool()
def apply_hitstop_and_time_ramp(
    hitstop_frame: int,
    freeze_frames: int = 4,
    slowmo_frames: int = 0,
    slowmo_factor: float = 2.0,
    object_names: list[str] | None = None,
) -> str:
    """Dilate animation keyframes at hitstop_frame to create AAA/anime impact freeze-frames and slow-mo ramps."""
    return _call(
        "apply_hitstop_and_time_ramp",
        {
            "hitstop_frame": hitstop_frame,
            "freeze_frames": freeze_frames,
            "slowmo_frames": slowmo_frames,
            "slowmo_factor": slowmo_factor,
            "object_names": object_names,
        },
    )


@mcp.tool()
def setup_compositor_vfx(
    glare_type: Literal["FOG_GLOW", "STREAKS", "GHOSTS"] = "FOG_GLOW",
    glare_threshold: float = 1.5,
    chromatic_aberration: float = 0.007,
    impact_frame: int | None = None,
    impact_frames: list[Any] | None = None,
    impact_flash_exposure: float = 0.45,
    impact_dispersion: float = 0.032,
) -> str:
    """Configure Compositor with HDR Fog Glow, Chromatic Aberration, and Multi-Hit anime monochrome/contrast Impact Frames."""
    params: dict[str, Any] = {
        "glare_type": glare_type,
        "glare_threshold": glare_threshold,
        "chromatic_aberration": chromatic_aberration,
        "impact_frame": impact_frame,
        "impact_flash_exposure": impact_flash_exposure,
        "impact_dispersion": impact_dispersion,
    }
    if impact_frames:
        params["impact_frames"] = impact_frames
    return _call("setup_compositor_vfx", params)


# ---------------------------------------------------------------------------
# 8. 3D Contact Solver & Coordinated Impact VFX Tools
# ---------------------------------------------------------------------------


@mcp.tool()
def compute_contact_point(
    frame: int,
    object_a: str | None = None,
    object_b: str | None = None,
    segment_a: list[str] | None = None,
    segment_b: list[str] | None = None,
) -> str:
    """Evaluate exact live 3D closest point, distance, and unit vector between two points OR two 3D blade segments at `frame`."""
    return _call(
        "compute_contact_point",
        {
            "frame": frame,
            "object_a": object_a,
            "object_b": object_b,
            "segment_a": segment_a,
            "segment_b": segment_b,
        },
    )


@mcp.tool()
def verify_choreography_contacts(
    checks: list[dict[str, Any]],
    forbidden_clip_checks: list[dict[str, Any]] | None = None,
    strict: bool = False,
) -> str:
    """Batch-verify segment/point clashes & no-clip body clearance checks (`strict=True` raises on any failure)."""
    return _call(
        "verify_choreography_contacts",
        {
            "checks": checks,
            "forbidden_clip_checks": forbidden_clip_checks or [],
            "strict": strict,
        },
    )


@mcp.tool()
def spawn_synced_impact_vfx(
    source_object: str,
    target_object: str,
    impact_frame: int,
    name: str = "SyncedImpact",
    impact_style: Literal["clash", "pierce", "explosion"] = "clash",
    axis_start_object: str | None = None,
    axis_end_object: str | None = None,
    primary_color: list[float] | None = None,
    core_color: list[float] | None = None,
    ground_shockwave: bool = True,
    spawn_shards: bool = False,
    ground_object: str | None = None,
    camera_name: str | None = None,
    camera_shake_amplitude: float = 0.22,
) -> str:
    """Evaluate live 3D contact at `impact_frame` and spawn mathematically coordinated sparks, oriented rings, light, shards, and camera shake."""
    params: dict[str, Any] = {
        "name": name,
        "source_object": source_object,
        "target_object": target_object,
        "impact_frame": impact_frame,
        "impact_style": impact_style,
        "ground_shockwave": ground_shockwave,
        "spawn_shards": spawn_shards,
        "camera_shake_amplitude": camera_shake_amplitude,
    }
    if axis_start_object:
        params["axis_start_object"] = axis_start_object
    if axis_end_object:
        params["axis_end_object"] = axis_end_object
    if primary_color:
        params["primary_color"] = primary_color
    if core_color:
        params["core_color"] = core_color
    if ground_object:
        params["ground_object"] = ground_object
    if camera_name:
        params["camera_name"] = camera_name
    return _call("spawn_synced_impact_vfx", params)


# ---------------------------------------------------------------------------
# 9. Master Timeline Choreographer
# ---------------------------------------------------------------------------


@mcp.tool()
def choreograph_sequence(blueprint: ShotBlueprint) -> str:
    """Execute a complete declarative ShotBlueprint synchronizing models, rigs, animation, hitstops, contact checks, synced VFX, physics, camera, and compositor."""
    return _call("choreograph_sequence", blueprint.model_dump(exclude_none=True))


# ---------------------------------------------------------------------------
# MCP Resources & Prompts
# ---------------------------------------------------------------------------


@mcp.resource("blender://scene/state")
def resource_scene_state() -> str:
    """Live JSON snapshot of the Blender scene, objects, animations, and sockets."""
    return _call("get_scene_state")


@mcp.resource("blender://pipeline/sockets")
def resource_pipeline_sockets() -> str:
    """All registered VFX/weapon attachment sockets in the current scene."""
    return _call("list_sockets")


@mcp.resource("blender://vfx/presets")
def resource_vfx_presets() -> str:
    """Catalog of built-in animation, VFX, physics, and cinematic presets."""
    return json.dumps(
        {
            "procedural_motions": ["combat_slash", "hover_idle", "recoil_kick", "spin_charge", "leap_impact"],
            "particle_presets": ["sparks", "embers", "magic_orbs", "debris", "smoke_wisps"],
            "vfx_shaders": ["dissolve", "energy_shield", "hologram", "plasma", "hit_flash"],
            "camera_presets": ["static", "dolly_in", "orbit", "crane_up"],
            "export_formats": ["GLB", "FBX", "USD", "ALEMBIC", "BLEND"],
        },
        indent=2,
    )


@mcp.prompt()
def choreograph_combat_vfx_shot(hero_model_path: str = "", impact_frame: int = 24) -> str:
    """Guide the AI to produce a complete AAA combat slash + VFX + destruction + camera shake sequence."""
    source_step = (
        f"1. Import the hero model from `{hero_model_path}` via `import_pipeline_model` and register `hand_R`, `blade_base`, and `blade_tip` sockets."
        if hero_model_path
        else "1. Create a hero rig via `create_humanoid_rig` and a glowing blade via `create_procedural_model(primitive='blade')` with `blade_base` and `blade_tip` sockets attached to `SOCKET_Hero_Rig_hand_R`."
    )
    return (
        f"Build a 90-frame, 30fps cinematic combat VFX shot with peak impact at frame {impact_frame}:\n"
        f"{source_step}\n"
        "2. Call `configure_scene` (EEVEE, dark world `[0.015, 0.02, 0.035]`, motion_blur=True).\n"
        "3. Animate the weapon/arm with `generate_procedural_motion(motion_type='combat_slash')`.\n"
        f"4. Apply a 4-frame hitstop at frame {impact_frame} using `apply_hitstop_and_time_ramp`.\n"
        f"5. Layer VFX: `create_ribbon_trail` between `blade_base` & `blade_tip`, `create_shockwave_vfx` (ring) at frame {impact_frame}, "
        "`create_particle_vfx` (sparks, count=300), `create_impact_light`, and `setup_rigid_body_destruction`.\n"
        f"6. Direct with `create_cinematic_camera(preset='orbit')`, `add_camera_shake(impact_frame={impact_frame})`, and `setup_compositor_vfx(impact_frame={impact_frame})`.\n"
        f"7. Call `render_preview(frames=[10, {impact_frame - 2}, {impact_frame}, {impact_frame + 12}])` to inspect the result."
    )


def main() -> None:
    """Run the Blender VFX & Animation MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
