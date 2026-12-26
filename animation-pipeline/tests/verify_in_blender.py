"""End-to-end verification script executed INSIDE real Blender (`blender --background --python`)."""

from __future__ import annotations

import json
import os
import sys
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import bpy  # type: ignore

from blender_addon import build_command_registry


def run_cmd(registry: dict, cmd: str, params: dict | None = None) -> dict:
    print(f"[TEST] Running command: {cmd}")
    res = registry[cmd](params or {})
    print(f"  [OK] {cmd} -> keys={list(res.keys())}")
    return res


def main() -> None:
    print(f"=== Blender {bpy.app.version_string} VFX Pipeline Verification ===")
    registry = build_command_registry()
    out_dir = ROOT / "dist" / "test_outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. Execute the full example ShotBlueprint
    blueprint = json.loads((ROOT / "examples" / "combat_slash_blueprint.json").read_text(encoding="utf-8"))
    bp_res = run_cmd(registry, "choreograph_sequence", blueprint)
    assert set(bp_res["stages"].keys()) >= {"scene", "models", "animations", "hitstops", "vfx", "physics", "cinematics"}

    # 2. Test Humanoid Rig, IK, Socket Attachment, Beam, Shaders, Smoke/Fire, Cloth
    rig_res = run_cmd(registry, "create_humanoid_rig", {"name": "Hero_Rig", "height": 1.8, "location": [-1.2, 0.0, 0.0]})
    assert rig_res["bone_count"] > 10
    assert len(rig_res["sockets"]) == 6

    orb_res = run_cmd(
        registry,
        "create_procedural_model",
        {
            "name": "Energy_Orb",
            "primitive": "icosphere",
            "location": [1.5, -1.0, 1.8],
            "material": {"name": "OrbMat", "base_color": [0.2, 0.9, 1.0, 1.0], "emission_color": [0.2, 0.9, 1.0, 1.0], "emission_strength": 15.0},
        },
    )
    run_cmd(
        registry,
        "create_beam_vfx",
        {
            "name": "Hero_Beam",
            "source_object": "SOCKET_Hero_Rig_hand_R",
            "target_object": orb_res["object_name"],
            "frame_start": 10,
            "frame_end": 50,
            "radius": 0.08,
        },
    )
    for effect in ("dissolve", "energy_shield", "hologram", "plasma", "hit_flash"):
        run_cmd(
            registry,
            "apply_vfx_shader",
            {
                "object_name": orb_res["object_name"],
                "effect_type": effect,
                "color": [0.2, 0.85, 1.0],
                "frame_start": 5,
                "frame_end": 30,
            },
        )

    # Cloth
    cape = run_cmd(registry, "create_procedural_model", {"name": "Hero_Cape", "primitive": "plane", "size": 1.0, "location": [-1.2, 0.3, 1.3]})
    run_cmd(
        registry,
        "setup_cloth_sim",
        {
            "object_name": cape["object_name"],
            "collider_object": "Arena_Floor",
            "wind_strength": 3.5,
        },
    )

    # 3. Inspect scene state & sockets
    state = run_cmd(registry, "get_scene_state")
    assert state["object_count"] >= 20
    assert len(state["sockets"]) >= 8

    # 4. NLA Layering test
    run_cmd(
        registry,
        "generate_procedural_motion",
        {"object_name": "Energy_Orb", "motion_type": "hover_idle", "frame_start": 1, "frame_end": 60, "action_name": "Orb_Hover"},
    )
    run_cmd(
        registry,
        "nla_layer_action",
        {"object_name": "Energy_Orb", "action_name": "Orb_Hover", "start_frame": 1, "blend_type": "REPLACE"},
    )

    # 5. Export .blend and .glb and test re-importing from the exported .glb (simulating external model pipeline!)
    blend_path = str(out_dir / "combat_slash_test.blend")
    glb_path = str(out_dir / "energy_orb_export.glb")
    run_cmd(registry, "export_pipeline_asset", {"filepath": blend_path, "format": "BLEND"})
    assert os.path.exists(blend_path) and os.path.getsize(blend_path) > 0

    # Export just one simple mesh to test import_pipeline_model round-trip
    bpy.ops.object.select_all(action="DESELECT")
    bpy.data.objects["Energy_Orb"].select_set(True)
    bpy.context.view_layer.objects.active = bpy.data.objects["Energy_Orb"]
    bpy.ops.export_scene.gltf(filepath=glb_path, export_format="GLB", use_selection=True, export_animations=True)
    assert os.path.exists(glb_path) and os.path.getsize(glb_path) > 0

    imp_res = run_cmd(
        registry,
        "import_pipeline_model",
        {
            "filepath": glb_path,
            "asset_id": "pipeline_orb",
            "location": [3.0, 0.0, 1.5],
            "sockets": [{"socket_name": "core", "local_offset": [0.0, 0.0, 0.0]}],
        },
    )
    assert imp_res["asset_id"] == "pipeline_orb"
    assert len(imp_res["sockets"]) == 1

    # 6. Execute custom bpy python escape hatch
    py_res = run_cmd(registry, "execute_python", {"code": "result = len(bpy.data.objects)"})
    assert isinstance(py_res["result"], int) and py_res["result"] > 20

    # 7. Smoke/Fire Mantaflow setup check (run last due to Ubuntu 4.0.2 packaged Mantaflow depsgraph issue)
    run_cmd(
        registry,
        "setup_smoke_fire_sim",
        {
            "name": "Blast_Fire",
            "location": [0.55, -0.5, 0.8],
            "domain_size": [3.0, 3.0, 4.0],
            "resolution": 24,
            "frame_start": 27,
            "frame_end": 60,
        },
    )

    print(f"=== ALL BLENDER VERIFICATION CHECKS PASSED! Saved: {blend_path} ===")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        traceback.print_exc()
        sys.exit(1)
