---
name: blender-vfx-pipeline
description: Studio-grade AI workflow for producing fast-paced 3D combat animations, articulated R6/R15 & humanoid rigs, multi-layer stylized VFX, floor-anchored movement collisions, rigid-body physics, and cinematic post-processing in Blender via the blender-vfx-mcp server.
---

# Blender Model + Animation + VFX MCP Pipeline

Use this 7-stage production workflow whenever creating an animated 3D shot, sword duel, or VFX sequence with `blender-vfx-mcp`.

## Stage 1 — Scene, Grounded Stage & Model Ingestion (Sockets First)
1. Call `ping_blender` to verify the Blender bridge (`127.0.0.1:9876`) is live.
2. Call `configure_scene` (`render_engine="EEVEE"`, `fps=30`, `motion_blur=True`, `world_color=[0.018, 0.024, 0.040]`, `world_strength=0.45`). Enable soft shadows, GTAO, and light contact shadows so feet anchor visually to the floor.
3. Call `create_grounded_arena_floor` to spawn a textured slate-tiled arena floor with ring markings, particle bounce collider, and a solid applied-scale passive `BOX` rigid-body slab underneath `z=0`.
4. Ingest external models from any model pipeline via `import_pipeline_model` (`.glb`, `.fbx`, `.obj`, `.usd`, `.blend`) or build props with `create_procedural_model`.
5. **Always register named sockets** (`register_socket`) on hands, weapon tips/bases, chest, head, and foot soles (`blade_base`, `blade_tip`, `chest`, `head`, `foot_R`, `foot_L`). Never guess world coordinates when live sockets can drive VFX.

## Stage 2 — Articulated Rigging & Character Shaders
- For Roblox/blocky stylized fighters, call `create_block_combat_rig(preset="R15")` (gives hip-pivoted `LowerTorso`/`UpperTorso`, deep-nested `UpperArm`/`Forearm` elbows, `Thigh`/`Shin` knees, `Sword` wrist grip, and pre-registered `chest`, `head`, `hand_R`, `foot_R`, `foot_L`, `blade_base`, `blade_mid`, `blade_tip` sockets).
- For realistic/organic characters, use `create_humanoid_rig(enable_ik=True)` + `bind_mesh_to_rig` + `attach_to_socket`.
- For glowing/energy characters, use `apply_vfx_shader(effect_type="rim_aura")` instead of flat emission so 3D anatomy and bevel shading stay vivid under AgX without washing out to flat salmon/white.

## Stage 3 — Fast-Paced Asymmetric Choreography & Secondary Life
- Keep combat **relentless and asymmetric** (120 frames / 4.0s with 3–4 varied clashes at different heights/positions — High-Mid, Low Parry, High Overhead, Forward Drive — instead of slow wide ping-pong resets).
- Turn lead shoulders into lunges/stabs (`pelvis_rot` / `torso_rot` Z-twist, straight braced rear leg, swept off-hand counterbalance).
- Apply snappy Roblox/anime easing curves via `apply_combat_easing_profile` (`windup` `QUINT_IN` → `strike` `EXPO_OUT` → `hitstop` `CONSTANT` → `recoil` `BACK_OUT` → `fall` `QUAD_IN` → `bounce` `BOUNCE_OUT`).
- Layer kinematic wave follow-through via `apply_overlapping_action` (hips `-1f`, torso `0f`, head/elbows/shins/sword `+1f`, always listing exact impact & extraction frames in `protected_frames`).
- Layer breathing rhythm & blade-lock / shock tremors via `add_secondary_life_motion`.

## Stage 4 — Floor Anchoring & Movement Collisions (Mandatory)
- Call `solve_character_collisions` across the full frame range (`1..frame_end`) with all fighters' `root_object`, `torso_object`, `mesh_names`, and `foot_sockets`:
  - Resolves character-vs-character body capsule separation (zero body overlap).
  - Anchors every fighter flush onto `floor_z=0` (zero floating & zero underground slicing).
  - Automatically spawns subtle directional footstep grit puffs, high-speed friction skid sparks, and heavy body-slam floor shockwaves + camera thump.
  - Assert `audit_passed == True` before continuing.
- For weapon disarming/defeat drops, call `drop_weapon_with_physics` to seamlessly detach the held weapon into a live Bullet `ACTIVE` rigid body that falls under gravity, clangs off the tiles with sparks, and settles flat.

## Stage 5 — Strict 3D Contact & Continuous Range Anti-Clip Gate (Mandatory)
- Call `verify_choreography_contacts(strict=True)` BEFORE spawning impact VFX:
  - `checks`: verify every sword clash (`segment_a` vs `segment_b`, `max_distance <= 0.26`) and strike/stab (`segment_a` vs `chest`, `max_distance <= 0.26`).
  - `forbidden_clip_checks`: use continuous `frame_start..frame_end` ranges to guarantee ZERO unintended blade-in-head or blade-in-chest clips across all approach/combat frames, and clean blade extraction before a defeated target collapses.

## Stage 6 — Snappy Multi-Layer VFX & Physics Stacking
1. **Forward-only slash trails**: `create_ribbon_trail(substeps=4, trail_length=0.42, fade_frames=4)` starting only on the forward acceleration frame (never during pullback windup!) + `create_crescent_slash_vfx` for signature sweeps.
2. **Synced clash & pierce bursts**: `spawn_synced_impact_vfx(impact_style="clash" | "pierce")`:
   - Clashes spawn snappy 3–5 frame razor X-flares, needle-sharp radial electric spikes (`r=0` center, zero donut hole), hollow shock rings (keeping crossed blades 100% readable!), EEVEE+Cycles colored sparks, ground shockwaves, impact flash lights, and camera shake.
   - Pierces spawn an exit thrust wind-cone along the blade axis, exit starburst, crimson spark jet, and hidden-until-impact directional rigid-body shards.
3. Call `bake_simulations()` to deterministically bake all rigid bodies and particle caches before rendering.

## Stage 7 — Dynamic Orbiting Camera, Compositor & Visual Audit
1. Direct with an **orbiting 3D camera** (`create_cinematic_camera` + dynamic angle keyframes around each clash, diagonal push-in on finishers, low wide victory shot — avoid flat 2D side-scrollers).
2. Add `setup_compositor_vfx` with HDR `FOG_GLOW`, subtle chromatic aberration, and multi-hit `impact_frames` (`flash` on clashes, `monochrome` on lethal finishers).
3. **Always visually inspect before final render**: call `render_preview` across anticipation, clash, post-clash (+4f), stab, extraction, and defeat frames. Fix any lingering VFX, clipping, or camera framing issues, then render MP4 or export via `export_pipeline_asset` (`GLB`, `FBX`, `USD`, `ALEMBIC`, `BLEND`).
