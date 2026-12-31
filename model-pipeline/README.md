# Armature — Model Pipeline

The **Model Pipeline** handles bringing 3D models (from your own generators, asset libraries, or procedural kitbashing) into Blender with normalized transforms, PBR/HDR emissive materials, collision-ready stages, and **named Socket anchors** so the [`animation-pipeline`](../animation-pipeline/README.md) can attach weapons, trails, sparks, shockwaves, and contact checks dynamically.

## Core Capabilities

| Feature | MCP Tool / Handler | Purpose |
| :--- | :--- | :--- |
| **External Model Ingestion** | `import_pipeline_model` | Loads `.glb`, `.gltf`, `.fbx`, `.obj`, `.usd`/`.usda`/`.usdc`, or `.blend` under a clean root Empty with metadata tags and optional sockets. |
| **Procedural Kitbashing** | `create_procedural_model` | Builds stylized props/weapons (`cube`, `sphere`, `orb`, `icosphere`, `cylinder`, `cone`, `torus`, `plane`, `blade`) with modifiers and PBR/emissive materials. |
| **Grounded Combat Arena** | `create_grounded_arena_floor` | Spawns a tiled slate floor with grout bump, roughness breakup, glowing boundary ring, center duel line, particle bounce collider, and applied-scale passive `BOX` rigid-body slab. |
| **Socket Registry** | `register_socket`, `attach_to_socket`, `list_sockets` | Anchors `SOCKET_<owner>_<name>` Empties onto objects or armature bones so VFX & weapons track motion automatically. |
| **Multi-Format Export** | `export_pipeline_asset` | Exports finished animated assets back out to `GLB`, `FBX`, `USD`, `ALEMBIC`, or `.blend`. |

## Standard Asset Manifest Contract

External model pipelines can emit JSON matching [`schemas/asset_manifest.schema.json`](schemas/asset_manifest.schema.json) so any AI can ingest the asset in a single `import_pipeline_model` call:

```json
{
  "asset_id": "hero_fighter",
  "filepath": "/path/to/outputs/hero_fighter.glb",
  "scale": 1.0,
  "rotation_deg": [0.0, 0.0, 0.0],
  "sockets": [
    { "socket_name": "chest_center", "local_offset": [0.0, 0.0, 1.32] },
    { "socket_name": "head_center", "local_offset": [0.0, 0.0, 1.85] },
    { "socket_name": "hand_R", "local_offset": [0.68, 0.08, 1.15] },
    { "socket_name": "foot_R", "local_offset": [0.24, 0.0, 0.0] },
    { "socket_name": "foot_L", "local_offset": [-0.24, 0.0, 0.0] }
  ]
}
```

See [`examples/hero_fighter_manifest.json`](examples/hero_fighter_manifest.json) for a full character + weapon example.

## Reference Implementation

- [`modeling_handler.py`](modeling_handler.py) is the live Blender handler powering the model pipeline (mirrored from `animation-pipeline/blender_addon/handlers/modeling.py`).

## Recommended Socket Naming Conventions

For seamless interoperability with `animation-pipeline` (`solve_character_collisions`, `verify_choreography_contacts`, `spawn_synced_impact_vfx`, and `create_ribbon_trail`):

- **Characters**: `chest_center`, `head_center`, `hand_R`, `hand_L`, `foot_R`, `foot_L`
- **Melee Weapons**: `blade_base`, `blade_mid`, `blade_tip`
- **Ranged Weapons / Casts**: `muzzle`, `barrel_rear`
