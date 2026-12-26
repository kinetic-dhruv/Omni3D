"""Pydantic v2 schemas for the Blender VFX & Animation Pipeline MCP server."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class SocketSpec(BaseModel):
    socket_name: str = Field(..., description="Logical socket name, e.g. 'blade_tip', 'muzzle', 'hand_R'")
    owner_name: str | None = Field(None, description="Owner object or armature name (optional when nested under model)")
    bone_name: str | None = Field(None, description="Armature bone name if attaching socket to a rig bone")
    local_offset: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)
    rotation_deg: list[float] = Field(default_factory=lambda: [0.0, 0.0, 0.0], min_length=3, max_length=3)


class MaterialSpec(BaseModel):
    name: str | None = None
    base_color: list[float] = Field(default_factory=lambda: [0.5, 0.5, 0.5, 1.0])
    metallic: float = Field(0.0, ge=0.0, le=1.0)
    roughness: float = Field(0.4, ge=0.0, le=1.0)
    emission_color: list[float] | None = None
    emission_strength: float = Field(0.0, ge=0.0)


class KeyframeItem(BaseModel):
    frame: int = Field(..., ge=0)
    location: list[float] | None = Field(None, min_length=3, max_length=3)
    rotation_deg: list[float] | None = Field(None, min_length=3, max_length=3)
    scale: list[float] | float | None = None
    interpolation: Literal["BEZIER", "LINEAR", "CONSTANT", "BOUNCE", "ELASTIC", "BACK", "EXPO"] = "BEZIER"
    easing: Literal["AUTO", "EASE_IN", "EASE_OUT", "EASE_IN_OUT"] = "AUTO"


class ShotBlueprint(BaseModel):
    """Declarative multi-stage Shot Blueprint synchronizing models, rigs, animation, VFX, physics, and camera."""

    shot_name: str = Field("Hero_VFX_Shot", description="Human-readable shot identifier")
    scene: dict[str, Any] | None = Field(None, description="Scene config (fps, frame_start, frame_end, render_engine, world_color)")
    import_models: list[dict[str, Any]] = Field(default_factory=list, description="External pipeline models to import (.glb/.fbx/.obj/.usd/.blend)")
    procedural_models: list[dict[str, Any]] = Field(default_factory=list, description="Procedural meshes/props to spawn")
    sockets: list[dict[str, Any]] = Field(default_factory=list, description="Named VFX/weapon sockets to register")
    attachments: list[dict[str, Any]] = Field(default_factory=list, description="Objects to attach to sockets")
    rigs: list[dict[str, Any]] = Field(default_factory=list, description="Humanoid rigs to spawn")
    bindings: list[dict[str, Any]] = Field(default_factory=list, description="Mesh-to-rig bindings")
    keyframes: list[dict[str, Any]] = Field(default_factory=list, description="Explicit keyframe tracks")
    procedural_motions: list[dict[str, Any]] = Field(default_factory=list, description="Procedural motion presets (combat_slash, leap_impact, etc.)")
    nla_strips: list[dict[str, Any]] = Field(default_factory=list, description="NLA layered strips")
    hitstops: list[dict[str, Any]] = Field(default_factory=list, description="Hitstop freeze-frame and slow-mo time ramps")
    contact_checks: list[dict[str, Any]] = Field(default_factory=list, description="3D contact distance checks to verify choreography alignment")
    synced_impacts: list[dict[str, Any]] = Field(default_factory=list, description="Auto-synced multi-layer impact VFX locked to live 3D contacts")
    particles: list[dict[str, Any]] = Field(default_factory=list, description="Particle VFX bursts")
    ribbons: list[dict[str, Any]] = Field(default_factory=list, description="Motion-sampled slash/energy ribbons")
    beams: list[dict[str, Any]] = Field(default_factory=list, description="Dynamic two-point energy/laser beams")
    shockwaves: list[dict[str, Any]] = Field(default_factory=list, description="Expanding shockwave rings/domes")
    vfx_shaders: list[dict[str, Any]] = Field(default_factory=list, description="Animated VFX shaders (dissolve, energy_shield, hologram, hit_flash)")
    impact_lights: list[dict[str, Any]] = Field(default_factory=list, description="Dynamic impact flash lights")
    destructions: list[dict[str, Any]] = Field(default_factory=list, description="Triggered rigid-body destruction bursts")
    smoke_fire: list[dict[str, Any]] = Field(default_factory=list, description="Mantaflow fire/smoke simulations")
    cloth: list[dict[str, Any]] = Field(default_factory=list, description="Cloth simulations with wind/collision")
    bake_physics: bool = Field(False, description="Bake all physics point caches after setup")
    camera: dict[str, Any] | None = Field(None, description="Cinematic camera rig configuration")
    camera_shakes: list[dict[str, Any]] = Field(default_factory=list, description="Trauma-decayed camera shakes on impact frames")
    compositor: dict[str, Any] | None = Field(None, description="Compositor Glare/Chromatic Aberration/Impact Flash config")
    render_preview: dict[str, Any] | None = Field(None, description="Optional keyframe preview render config")
