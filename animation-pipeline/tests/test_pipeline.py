"""Test suite for the Blender VFX & Animation Pipeline MCP server and TCP bridge."""

from __future__ import annotations

import json
import pathlib
import socket
import threading
import time

import pytest

from blender_addon import BlenderMCPBridgeServer, build_command_registry
from blender_vfx_mcp import server as mcp_server
from blender_vfx_mcp.client import BlenderBridgeClient, BlenderBridgeError
from blender_vfx_mcp.schemas import KeyframeItem, MaterialSpec, ShotBlueprint, SocketSpec


ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_command_registry_covers_all_pipeline_stages() -> None:
    registry = build_command_registry()
    expected = {
        # Scene & export
        "get_scene_state",
        "configure_scene",
        "render_preview",
        "export_pipeline_asset",
        "execute_python",
        # Modeling & sockets
        "import_pipeline_model",
        "create_procedural_model",
        "create_grounded_arena_floor",
        "register_socket",
        "attach_to_socket",
        "list_sockets",
        # Rigging
        "create_block_combat_rig",
        "create_humanoid_rig",
        "bind_mesh_to_rig",
        "add_ik_constraint",
        # Animation
        "set_keyframes",
        "apply_combat_easing_profile",
        "apply_overlapping_action",
        "add_secondary_life_motion",
        "solve_ground_and_floor_clamp",
        "generate_procedural_motion",
        "nla_layer_action",
        # VFX
        "create_particle_vfx",
        "create_ribbon_trail",
        "create_crescent_slash_vfx",
        "create_clash_burst_vfx",
        "create_beam_vfx",
        "create_shockwave_vfx",
        "apply_vfx_shader",
        "create_impact_light",
        # Physics
        "setup_rigid_body_destruction",
        "setup_smoke_fire_sim",
        "setup_cloth_sim",
        "solve_character_collisions",
        "drop_weapon_with_physics",
        "bake_simulations",
        # Cinematics
        "create_cinematic_camera",
        "add_camera_shake",
        "apply_hitstop_and_time_ramp",
        "setup_compositor_vfx",
        # Coordination & Contact Solver
        "compute_contact_point",
        "verify_choreography_contacts",
        "spawn_synced_impact_vfx",
        # Choreographer
        "choreograph_sequence",
    }
    missing = expected - set(registry.keys())
    assert not missing, f"Missing handlers in Blender addon registry: {missing}"


def test_example_blueprint_validates_against_schema() -> None:
    raw = json.loads((ROOT / "examples" / "combat_slash_blueprint.json").read_text(encoding="utf-8"))
    bp = ShotBlueprint.model_validate(raw)
    assert bp.shot_name == "Plasma_Blade_Impact_Shot"
    assert len(bp.procedural_models) == 2
    assert len(bp.ribbons) == 1
    assert len(bp.shockwaves) == 1
    assert len(bp.destructions) == 1
    assert bp.compositor is not None


def test_dry_run_mcp_tools_end_to_end() -> None:
    mcp_server.set_client(BlenderBridgeClient(dry_run=True))

    res_ping = json.loads(mcp_server.ping_blender())
    assert res_ping["dry_run"] is True
    assert res_ping["command"] == "ping"

    res_model = json.loads(
        mcp_server.create_procedural_model(
            name="CyberSword",
            primitive="blade",
            material=MaterialSpec(base_color=[0.1, 0.2, 0.9, 1.0], metallic=0.9, emission_strength=10.0),
            sockets=[SocketSpec(socket_name="blade_tip", local_offset=[0.0, 0.0, 0.7])],
        )
    )
    assert res_model["command"] == "create_procedural_model"
    assert res_model["params"]["sockets"][0]["socket_name"] == "blade_tip"

    res_kf = json.loads(
        mcp_server.set_keyframes(
            object_name="CyberSword",
            keyframes=[
                KeyframeItem(frame=1, location=[0.0, 0.0, 1.0], interpolation="BEZIER"),
                KeyframeItem(frame=20, location=[1.0, 0.0, 1.5], interpolation="EXPO", easing="EASE_OUT"),
            ],
        )
    )
    assert res_kf["command"] == "set_keyframes"
    assert len(res_kf["params"]["keyframes"]) == 2

    raw = json.loads((ROOT / "examples" / "combat_slash_blueprint.json").read_text(encoding="utf-8"))
    res_bp = json.loads(mcp_server.choreograph_sequence(ShotBlueprint.model_validate(raw)))
    assert res_bp["command"] == "choreograph_sequence"
    assert res_bp["params"]["shot_name"] == "Plasma_Blade_Impact_Shot"


def test_live_tcp_bridge_framing_and_dispatch() -> None:
    """Verify length-prefixed TCP JSON-RPC round-trip between client and addon bridge server."""
    # Find an ephemeral free port
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]

    srv = BlenderMCPBridgeServer(host="127.0.0.1", port=port)
    srv.start()

    # Simulate Blender's main-thread timer pumping the command queue
    stop_pump = threading.Event()

    def pump_loop() -> None:
        while not stop_pump.is_set():
            srv._process_main_thread_queue()
            time.sleep(0.01)

    pump_thread = threading.Thread(target=pump_loop, daemon=True)
    pump_thread.start()

    try:
        client = BlenderBridgeClient(host="127.0.0.1", port=port, dry_run=False, timeout=5.0)
        pong = client.send_command("ping")
        assert pong["pong"] is True
        assert "choreograph_sequence" in pong["available_commands"]

        with pytest.raises(BlenderBridgeError, match="Unknown command"):
            client.send_command("nonexistent_command_xyz")
    finally:
        stop_pump.set()
        srv.stop()
        pump_thread.join(timeout=2.0)
