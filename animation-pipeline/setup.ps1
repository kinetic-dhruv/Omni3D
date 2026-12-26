$ErrorActionPreference = "Stop"
$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Dir

if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
    Write-Host "[setup] 'uv' not found. Installing uv..."
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
}

Write-Host "[setup] Creating virtual environment & installing blender-vfx-mcp..."
uv venv
uv pip install -e ".[dev]"

Write-Host "[setup] Running self-tests..."
uv run pytest -q

$EscapedDir = $Dir -replace '\\', '\\'
Write-Host ""
Write-Host "======================================================================"
Write-Host "  blender-vfx-mcp is READY!"
Write-Host "======================================================================"
Write-Host "1. In Blender 4.0+, install the addon ZIP:"
Write-Host "     $Dir\dist\blender_vfx_mcp_addon.zip"
Write-Host "   Enable 'Interface: Blender VFX & Animation MCP Bridge', press N in"
Write-Host "   the 3D Viewport -> 'VFX MCP' tab -> click 'Start VFX MCP Bridge'."
Write-Host ""
Write-Host "2. Paste this into ANY MCP-compatible AI client config:"
Write-Host @"
{
  "mcpServers": {
    "blender-vfx-mcp": {
      "command": "uv",
      "args": ["--directory", "$EscapedDir", "run", "blender-vfx-mcp"],
      "env": {
        "BLENDER_MCP_HOST": "127.0.0.1",
        "BLENDER_MCP_PORT": "9876"
      }
    }
  }
}
"@
Write-Host ""
Write-Host "3. Paste UNIVERSAL_AI_PROMPT.md into your AI's system prompt / project"
Write-Host "   instructions (or load skills/blender-vfx-pipeline/SKILL.md)."
Write-Host "======================================================================"
