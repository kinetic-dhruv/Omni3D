#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

if ! command -v uv >/dev/null 2>&1; then
  echo "[setup] 'uv' not found. Installing uv..."
  curl -LsSf https://astral.sh/uv/install.sh | sh
  export PATH="$HOME/.local/bin:$PATH"
fi

echo "[setup] Creating virtual environment & installing blender-vfx-mcp..."
uv venv
uv pip install -e ".[dev]"

echo "[setup] Running self-tests..."
uv run pytest -q

echo ""
echo "======================================================================"
echo "  blender-vfx-mcp is READY!"
echo "======================================================================"
echo "1. In Blender 4.0+, install the addon ZIP:"
echo "     $DIR/dist/blender_vfx_mcp_addon.zip"
echo "   Enable 'Interface: Blender VFX & Animation MCP Bridge', press N in"
echo "   the 3D Viewport -> 'VFX MCP' tab -> click 'Start VFX MCP Bridge'."
echo ""
echo "2. Paste this into ANY MCP-compatible AI client config:"
cat <<EOF
{
  "mcpServers": {
    "blender-vfx-mcp": {
      "command": "uv",
      "args": ["--directory", "$DIR", "run", "blender-vfx-mcp"],
      "env": {
        "BLENDER_MCP_HOST": "127.0.0.1",
        "BLENDER_MCP_PORT": "9876"
      }
    }
  }
}
EOF
echo ""
echo "3. For best results with ANY AI, paste UNIVERSAL_AI_PROMPT.md into"
echo "   your AI's system prompt / project instructions (or load"
echo "   skills/blender-vfx-pipeline/SKILL.md)."
echo "======================================================================"
