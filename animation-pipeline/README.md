# Blender Model, Animation & VFX Pipeline MCP Server (`blender-vfx-mcp`)

Give **any AI** (Claude Desktop, Claude Code, Cursor, Windsurf, Cline, Antigravity, Gemini CLI, OpenAI MCP clients, etc.) the ability to direct **fast-paced 3D combat animations, articulated rigs, stylized anime/game VFX, floor-anchored collisions, rigid-body physics, and cinematic cameras** directly inside **Blender 4.0+ / 5.0+** over the **Model Context Protocol (MCP)**.

Works out of the box with both built-in Roblox-style R6/R15 & humanoid rigs **and** external models from any 3D model pipeline (`.glb`, `.fbx`, `.obj`, `.usd`, `.blend`).

---

## 3-Step Setup (Works With Any AI)

### Step 1 — Install the MCP Server (requires Python 3.10+ and [`uv`](https://docs.astral.sh/uv/))

**macOS / Linux:**
```bash
cd blender-vfx-mcp
./setup.sh
```

**Windows (PowerShell):**
```powershell
cd blender-vfx-mcp
.\setup.ps1
```

*(Or manually: `uv venv && uv pip install -e ".[dev]"`)*

### Step 2 — Install & Start the Blender Addon

1. Open **Blender 4.0+**.
2. Go to **Edit → Preferences → Add-ons → Install from Disk** and select `dist/blender_vfx_mcp_addon.zip`.
3. Enable **Interface: Blender VFX & Animation MCP Bridge**.
4. In the 3D Viewport, press **`N`** → click the **VFX MCP** tab → click **Start VFX MCP Bridge** (listens locally on `127.0.0.1:9876`).

### Step 3 — Connect ANY AI Client

Add `blender-vfx-mcp` to your AI's MCP config (replace `/ABSOLUTE/PATH/TO/blender-vfx-mcp` with where you unzipped this folder):

#### Claude Desktop / Antigravity / Windsurf / Cline (`mcp_config.json` / `claude_desktop_config.json`)
```json
{
  "mcpServers": {
    "blender-vfx-mcp": {
      "command": "uv",
      "args": ["--directory", "/ABSOLUTE/PATH/TO/blender-vfx-mcp", "run", "blender-vfx-mcp"],
      "env": {
        "BLENDER_MCP_HOST": "127.0.0.1",
        "BLENDER_MCP_PORT": "9876"
      }
    }
  }
}
```

#### Cursor (`.cursor/mcp.json`)
Use the exact same JSON block above in `.cursor/mcp.json` (or Cursor Settings → MCP → Add New MCP Server).

#### Claude Code (CLI)
```bash
claude mcp add blender-vfx-mcp -- uv --directory /ABSOLUTE/PATH/TO/blender-vfx-mcp run blender-vfx-mcp
```

#### Teach Your AI the Studio Workflow (Recommended!)
- If your AI supports Agent Skills (Antigravity, Claude Code, Cursor, Codex, etc.), drop `skills/blender-vfx-pipeline/` into its skills folder.
- For **any other AI** (ChatGPT, Claude Desktop Projects, custom agents), paste [`UNIVERSAL_AI_PROMPT.md`](UNIVERSAL_AI_PROMPT.md) into the system prompt / project instructions!

---

## What Your AI Can Do (40+ Typed MCP Tools)

| Stage | MCP Tools |
| :--- | :--- |
| **Scene & Stage** | `ping_blender`, `get_scene_state`, `configure_scene`, `create_grounded_arena_floor`, `render_preview`, `export_pipeline_asset`, `execute_blender_python` |
| **Model Pipeline & Sockets** | `import_pipeline_model` (`.glb`/`.fbx`/`.obj`/`.usd`/`.blend`), `create_procedural_model`, `register_socket`, `attach_to_socket`, `list_sockets` |
| **Rigging & IK** | `create_block_combat_rig` (`R6` / articulated `R15` with sole/weapon sockets), `create_humanoid_rig`, `bind_mesh_to_rig`, `add_ik_constraint` |
| **Combat Animation** | `set_keyframes`, `apply_combat_easing_profile`, `apply_overlapping_action`, `add_secondary_life_motion`, `solve_ground_and_floor_clamp`, `generate_procedural_motion`, `nla_layer_action` |
| **Stylized & Real-Time VFX** | `create_particle_vfx` (EEVEE+Cycles colored sparks), `create_ribbon_trail` (sub-frame UV-masked), `create_crescent_slash_vfx`, `create_clash_burst_vfx`, `create_beam_vfx`, `create_shockwave_vfx`, `apply_vfx_shader` (`rim_aura`, `dissolve`, `energy_shield`, `hologram`, `plasma`, `hit_flash`), `create_impact_light` |
| **Collisions & Physics** | `solve_character_collisions` (floor anchoring, body separation, footstep/skid/body-slam FX, full-timeline audit), `drop_weapon_with_physics` (Bullet rigid-body drop + clang sparks), `setup_rigid_body_destruction`, `setup_smoke_fire_sim`, `setup_cloth_sim`, `bake_simulations` |
| **3D Contact Verification** | `compute_contact_point`, `verify_choreography_contacts` (strict segment-to-segment clashes + continuous `frame_start..frame_end` anti-clip gate), `spawn_synced_impact_vfx` |
| **Cinematics & Post-FX** | `create_cinematic_camera`, `add_camera_shake`, `apply_hitstop_and_time_ramp`, `setup_compositor_vfx` (HDR Fog Glow + multi-hit anime monochrome/flash impact frames) |
| **One-Shot Master** | `choreograph_sequence` (executes a full declarative `ShotBlueprint` JSON) |

---

## Included Reference Examples

- `examples/combat_slash_blueprint.json` — Declarative `ShotBlueprint` JSON demonstrating a full model + slash + VFX + destruction shot.
- `examples/sword_duel_showcase.py` — Complete 120-frame (4-second) fast-paced R15 sword duel script (4 varied clashes, guard break, fencing stab pierce, orbiting anime camera, floor anchoring, movement collisions, and rigid-body weapon drop). Run headless directly in Blender:
  ```bash
  blender --background --python examples/sword_duel_showcase.py -- output_duel.mp4
  ```
  *(On headless Linux servers without a display, prefix with `xvfb-run -a -s "-screen 0 1280x720x24"` for EEVEE.)*

## Plugging In External Models

Pass any `.glb`, `.fbx`, `.obj`, `.usd`, or `.blend` from an external model generator/pipeline straight into `import_pipeline_model`:

```json
{
  "filepath": "/path/to/my_model_pipeline/hero.glb",
  "asset_id": "hero_fighter",
  "sockets": [
    { "socket_name": "hand_R", "local_offset": [0.45, 0.0, 1.15] },
    { "socket_name": "chest", "local_offset": [0.0, 0.0, 1.35] },
    { "socket_name": "foot_R", "local_offset": [0.18, 0.0, 0.0] },
    { "socket_name": "foot_L", "local_offset": [-0.18, 0.0, 0.0] }
  ]
}
```

## Verify Installation

```bash
uv run pytest -v
```

### Pip, an articulated block avatar

Open [Pip.blend](examples/Pip.blend) and play frames 1–144 at 24 fps.
The timeline marks idle (1), wave (37) and an in-place walk (97).
Frame 145 matches the initial pose for looping. Use the camera view for the studio composition.

Call `create_block_avatar(name="Pip", location=[0, 0, 0], animate=True)`
to add the character to an existing scene. The root sits at floor level and faces
−Y. The tool returns a collection and a map of part names. Set `animate=False`
for an unkeyed figure. The tool leaves the scene camera, lighting and playback
rate alone. Use the example file for the complete studio setup.

Rotate the shoulder, elbow, wrist, hip, knee and ankle empties to pose each side.
Each sleeve and trouser leg uses a single tapered mesh with a weighted Hook
modifier across the joint. Keep those modifiers live for posing. Finger pivots
control curl and spread. The supplied motion uses an analytic two-link leg
solve on flat ground. Extreme manual poses can still fold the fabric.

From the animation-pipeline directory, rebuild the example or test both
static and animated characters in a fresh Blender process.

```sh
blender -b --factory-startup --python-exit-code 1 -P examples/avatar.py
blender -b --factory-startup --python-exit-code 1 -P tests/check_avatar.py
```
