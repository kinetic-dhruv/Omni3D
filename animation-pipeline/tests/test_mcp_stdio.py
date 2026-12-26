"""Integration test that launches the MCP server over real stdio and verifies tool discovery & calls."""

from __future__ import annotations

import asyncio
import json
import os
import pathlib
import sys

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


ROOT = pathlib.Path(__file__).resolve().parents[1]


@pytest.mark.asyncio
async def test_mcp_stdio_handshake_and_tools() -> None:
    env = os.environ.copy()
    env["BLENDER_MCP_DRY_RUN"] = "1"
    server_params = StdioServerParameters(
        command=sys.executable,
        args=["-m", "blender_vfx_mcp.server"],
        env=env,
        cwd=str(ROOT),
    )

    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            tools_resp = await session.list_tools()
            tool_names = {t.name for t in tools_resp.tools}
            assert "choreograph_sequence" in tool_names
            assert "import_pipeline_model" in tool_names
            assert "create_ribbon_trail" in tool_names
            assert "setup_rigid_body_destruction" in tool_names
            assert "setup_compositor_vfx" in tool_names
            assert len(tool_names) >= 25

            resources_resp = await session.list_resources()
            resource_uris = {str(r.uri) for r in resources_resp.resources}
            assert "blender://vfx/presets" in resource_uris

            # Call a real MCP tool over stdio
            call_res = await session.call_tool(
                "create_shockwave_vfx",
                {"impact_frame": 27, "shape": "ring", "max_radius": 6.5},
            )
            assert not call_res.is_error
            payload = json.loads(call_res.content[0].text)
            assert payload["dry_run"] is True
            assert payload["command"] == "create_shockwave_vfx"
            assert payload["params"]["impact_frame"] == 27
