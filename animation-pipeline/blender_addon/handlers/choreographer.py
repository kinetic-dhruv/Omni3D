"""Master Timeline Choreographer: executes a full multi-stage Shot Blueprint in dependency order."""

from __future__ import annotations

from typing import Any, Callable

from . import animation, cinematics, coordination, modeling, physics, rigging, scene, vfx


def handle_choreograph_sequence(params: dict[str, Any]) -> dict[str, Any]:
    """Execute a complete declarative ShotBlueprint across model, rig, animation, VFX, physics, and cinematics."""
    report: dict[str, Any] = {
        "shot_name": params.get("shot_name", "Untitled_Shot"),
        "stages": {},
    }

    # 1. Scene setup
    if params.get("scene"):
        report["stages"]["scene"] = scene.handle_configure_scene(params["scene"])

    # 2. Models (imports from external model pipeline + procedural models)
    model_results: list[dict[str, Any]] = []
    for imp in params.get("import_models", []):
        model_results.append(modeling.handle_import_pipeline_model(imp))
    for proc in params.get("procedural_models", []):
        model_results.append(modeling.handle_create_procedural_model(proc))
    for sock in params.get("sockets", []):
        model_results.append(modeling.handle_register_socket(sock))
    for attach in params.get("attachments", []):
        model_results.append(modeling.handle_attach_to_socket(attach))
    if model_results:
        report["stages"]["models"] = model_results

    # 3. Rigs
    rig_results: list[dict[str, Any]] = []
    for rig_spec in params.get("rigs", []):
        rig_results.append(rigging.handle_create_humanoid_rig(rig_spec))
    for bind_spec in params.get("bindings", []):
        rig_results.append(rigging.handle_bind_mesh_to_rig(bind_spec))
    if rig_results:
        report["stages"]["rigs"] = rig_results

    # 4. Animations (keyframes, procedural motion, NLA)
    anim_results: list[dict[str, Any]] = []
    for kf_spec in params.get("keyframes", []):
        anim_results.append(animation.handle_set_keyframes(kf_spec))
    for pm_spec in params.get("procedural_motions", []):
        anim_results.append(animation.handle_generate_procedural_motion(pm_spec))
    for nla_spec in params.get("nla_strips", []):
        anim_results.append(animation.handle_nla_layer_action(nla_spec))
    if anim_results:
        report["stages"]["animations"] = anim_results

    # 5. Hitstop / Time-ramps (applied after base animation so VFX can lock onto final impact frames)
    time_results: list[dict[str, Any]] = []
    for hs_spec in params.get("hitstops", []):
        time_results.append(cinematics.handle_apply_hitstop_and_time_ramp(hs_spec))
    if time_results:
        report["stages"]["hitstops"] = time_results

    # 5b. Contact verification (ensures swords/limbs actually meet before spawning VFX)
    if params.get("contact_checks"):
        report["stages"]["contact_verification"] = coordination.handle_verify_choreography_contacts(
            {"checks": params["contact_checks"]}
        )

    # 6. Cinematics camera (created before synced_impacts so synced camera shakes attach to it)
    cine_results: dict[str, Any] = {}
    if params.get("camera"):
        cine_results["camera"] = cinematics.handle_create_cinematic_camera(params["camera"])

    # 7. Auto-Synced Multi-Layer Impact VFX (mathematically locked to live 3D contact points!)
    if params.get("synced_impacts"):
        report["stages"]["synced_impacts"] = [
            coordination.handle_spawn_synced_impact_vfx(si) for si in params["synced_impacts"]
        ]

    # 8. Individual VFX (particles, ribbons, beams, shockwaves, shaders, impact lights)
    vfx_results: list[dict[str, Any]] = []
    for p_spec in params.get("particles", []):
        vfx_results.append(vfx.handle_create_particle_vfx(p_spec))
    for r_spec in params.get("ribbons", []):
        vfx_results.append(vfx.handle_create_ribbon_trail(r_spec))
    for b_spec in params.get("beams", []):
        vfx_results.append(vfx.handle_create_beam_vfx(b_spec))
    for sw_spec in params.get("shockwaves", []):
        vfx_results.append(vfx.handle_create_shockwave_vfx(sw_spec))
    for sh_spec in params.get("vfx_shaders", []):
        vfx_results.append(vfx.handle_apply_vfx_shader(sh_spec))
    for lt_spec in params.get("impact_lights", []):
        vfx_results.append(vfx.handle_create_impact_light(lt_spec))
    if vfx_results:
        report["stages"]["vfx"] = vfx_results

    # 9. Physics (destruction, smoke/fire, cloth)
    phys_results: list[dict[str, Any]] = []
    for d_spec in params.get("destructions", []):
        phys_results.append(physics.handle_setup_rigid_body_destruction(d_spec))
    for sf_spec in params.get("smoke_fire", []):
        phys_results.append(physics.handle_setup_smoke_fire_sim(sf_spec))
    for cl_spec in params.get("cloth", []):
        phys_results.append(physics.handle_setup_cloth_sim(cl_spec))
    if params.get("bake_physics"):
        phys_results.append(physics.handle_bake_simulations({}))
    if phys_results:
        report["stages"]["physics"] = phys_results

    # 10. Camera shakes & Compositor
    if params.get("camera_shakes"):
        cine_results["shakes"] = [cinematics.handle_add_camera_shake(cs) for cs in params["camera_shakes"]]
    if params.get("compositor"):
        cine_results["compositor"] = cinematics.handle_setup_compositor_vfx(params["compositor"])
    if cine_results:
        report["stages"]["cinematics"] = cine_results

    # 9. Optional preview render
    if params.get("render_preview"):
        report["stages"]["preview"] = scene.handle_render_preview(params["render_preview"])

    return report


def get_handlers() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "choreograph_sequence": handle_choreograph_sequence,
    }
