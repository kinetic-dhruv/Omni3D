# Armature

**AI-driven 3D Model Pipeline + Animation & VFX Pipeline for Blender via MCP.**

Armature lets **any MCP-compatible AI** (Claude Desktop, Claude Code, Cursor, Windsurf, Cline, Antigravity, Gemini CLI, etc.) take 3D assets from any model pipeline—or generate procedural models & articulated rigs—and turn them into **fast-paced, physically grounded 3D animations with stylized VFX, movement collisions, rigid-body physics, and cinematic cameras** inside **Blender 4.0+ / 5.0+**.

---

## Repository Structure

```text
Armature/
├── README.md                              # You are here
├── .gitignore
├── model-pipeline/                        # 3D Model ingestion, procedural kitbash, arena & Socket Registry
│   ├── README.md
│   ├── modeling_handler.py                # Blender handler reference (import, procedural, arena, sockets)
│   ├── schemas/
│   │   └── asset_manifest.schema.json     # Standard JSON manifest contract for external model pipelines
│   └── examples/
│       └── hero_fighter_manifest.json     # Example character + weapon + socket manifest
├── animation-pipeline/                    # Complete blender-vfx-mcp server & Blender addon
│   ├── README.md
│   ├── UNIVERSAL_AI_PROMPT.md             # Copy-paste system prompt for ANY AI client
│   ├── setup.sh / setup.ps1               # One-command installers (macOS/Linux & Windows)
│   ├── dist/
│   │   └── blender_vfx_mcp_addon.zip      # Ready-to-install Blender 4.0+ addon
│   ├── src/blender_vfx_mcp/               # FastMCP server (40+ typed tools), schemas & TCP client
│   ├── blender_addon/                     # Main-thread safe bpy.app.timers bridge & 10 handler modules
│   ├── skills/blender-vfx-pipeline/       # SKILL.md workflow for skill-aware AI agents
│   ├── examples/
│   │   ├── combat_slash_blueprint.json    # Declarative ShotBlueprint example
│   │   └── sword_duel_showcase.py         # Full 120f fast-paced R15 sword duel showcase
│   └── tests/                             # Unit, MCP stdio handshake & live TCP bridge tests
└── worker/                                # Cloudflare Worker serving https://armature.kategar.click
    ├── wrangler.jsonc
    └── src/index.js
```

---

## Architecture

```text
External Model Pipeline (.glb/.fbx/.obj/.usd/.blend)
        │  Socket Registry contract (model-pipeline/schemas/asset_manifest.schema.json)
        ▼
Any AI Agent (Claude / Cursor / Windsurf / Cline / Antigravity / Gemini CLI)
        │  MCP (stdio)
        ▼
Armature Animation Pipeline  (animation-pipeline/src/blender_vfx_mcp/server.py)
        │  Length-prefixed TCP JSON-RPC (127.0.0.1:9876)
        ▼
Blender 4.0+ VFX MCP Bridge Addon  (blender_addon/)
  • Modeling & Sockets  • R6/R15 & Humanoid Rigging  • Combat Easing & Overlap
  • Floor Anchoring & Capsule Collisions  • Rigid-Body Weapon Drops & Destruction
  • Stylized VFX (Ribbons, Crescents, Clash Bursts, Rim Aura, Colored Sparks)
  • Orbiting 3D Cameras & Multi-Hit Compositor Impact Frames
        │
        ▼
Outputs: MP4 / PNG Previews / GLB / FBX / USD / Alembic / .blend
```

---

## One-Command Setup (Hosted at [`armature.kategar.click`](https://armature.kategar.click))

**macOS / Linux:**
```bash
curl -fsSL https://armature.kategar.click/install.sh | bash
```

**Windows (PowerShell):**
```powershell
irm https://armature.kategar.click/install.ps1 | iex
```

*(Clones or updates `Armature` into `~/Omni3D`, installs `uv` & Python dependencies, runs self-tests, and prints the ready-to-paste MCP JSON config for your machine. Fetch the universal AI prompt anytime at [`https://armature.kategar.click/prompt`](https://armature.kategar.click/prompt).)*

### 2. Install & start the Blender addon
1. Open **Blender 4.0+**.
2. Go to **Edit → Preferences → Add-ons → Install from Disk** and pick `~/Omni3D/animation-pipeline/dist/blender_vfx_mcp_addon.zip`.
3. Enable **Interface: Blender VFX & Animation MCP Bridge**.
4. In the 3D Viewport, press **`N`** → **VFX MCP** tab → click **Start VFX MCP Bridge** (default port `9876`).

### 3. Connect your AI
Paste the JSON snippet printed by `setup.sh` / `setup.ps1` into your AI's MCP config:

```json
{
  "mcpServers": {
    "blender-vfx-mcp": {
      "command": "uv",
      "args": ["--directory", "/ABSOLUTE/PATH/TO/Omni3D/animation-pipeline", "run", "blender-vfx-mcp"],
      "env": {
        "BLENDER_MCP_HOST": "127.0.0.1",
        "BLENDER_MCP_PORT": "9876"
      }
    }
  }
}
```

Then paste [`animation-pipeline/UNIVERSAL_AI_PROMPT.md`](animation-pipeline/UNIVERSAL_AI_PROMPT.md) into your AI's system prompt / project instructions (or load `animation-pipeline/skills/blender-vfx-pipeline/SKILL.md`).

---

## Pipelines Overview

- **[`model-pipeline/`](model-pipeline/README.md)** — Standardized ingestion for external 3D models (`.glb`, `.gltf`, `.fbx`, `.obj`, `.usd`, `.blend`), procedural kitbash primitives, grounded combat arena floor generation, the **Socket Registry** (`SOCKET_<owner>_<name>`), and multi-format export.
- **[`animation-pipeline/`](animation-pipeline/README.md)** — 40+ typed MCP tools for rigging (`R6`, articulated `R15`, IK humanoids), snappy anime/Roblox combat easing, overlapping action, breathing/tremor life motion, full-timeline floor anchoring & body collision solving, real Bullet rigid-body weapon drops, crisp 3–5 frame clash bursts, UV-masked slash trails, continuous anti-clip verification, orbiting cameras, and compositor impact frames.

---

## Running Tests

```bash
cd animation-pipeline
uv run pytest -v
```
