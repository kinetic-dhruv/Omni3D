"""Armature creation, Roblox-style R6/R15 block combat rigs, mesh binding, and IK constraint handlers."""

from __future__ import annotations

import math
from typing import Any, Callable

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None  # type: ignore

from .common import assign_material, ensure_material, get_object, link_to_collection, set_active_single
from .avatar import create_avatar
from .modeling import handle_register_socket


def _beveled_block(name: str, dims: tuple[float, float, float], mesh_offset: tuple[float, float, float], bevel: float = 0.04) -> Any:
    """Create a beveled box whose object origin stays at (0,0,0) while its geometry is offset by `mesh_offset`."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=mesh_offset)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = dims
    bpy.ops.object.transform_apply(location=True, rotation=False, scale=True)
    bev = obj.modifiers.new(name="Bevel", type="BEVEL")
    bev.width = bevel
    bev.segments = 2
    return obj


def _make_standard_pbr(
    name: str,
    base_color: list[float],
    metallic: float = 0.12,
    roughness: float = 0.34,
    emission_color: list[float] | None = None,
    emission_strength: float = 0.0,
) -> Any:
    mat = ensure_material(name)
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    rgba = list(base_color)
    if len(rgba) == 3:
        rgba.append(1.0)
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Metallic"].default_value = float(metallic)
    bsdf.inputs["Roughness"].default_value = float(roughness)
    if emission_color is not None and "Emission Color" in bsdf.inputs:
        ec = list(emission_color)
        if len(ec) == 3:
            ec.append(1.0)
        bsdf.inputs["Emission Color"].default_value = ec
        bsdf.inputs["Emission Strength"].default_value = float(emission_strength)
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def handle_create_block_combat_rig(params: dict[str, Any]) -> dict[str, Any]:
    """Create a hip-pivoted Roblox R6/R15-style block combat rig with zero waist detachment,
    neck/head joint, shoulder/hip pivots, weapon grip pivot, and pre-registered VFX sockets.

    Hierarchy (Motor6D equivalent):
      Root (ground contact, world x/y/z & facing yaw)
        └── Pelvis (z = 0.96, hip center!)
              ├── Torso_Pivot (origin at waist bottom z=0; mesh spans z=0..1.00 -> NO waist rip!)
              │     ├── Head_Pivot (neck base z=1.00; mesh spans z=0..0.62)
              │     ├── ArmR_Pivot (shoulder +0.71, 0, 0.82) -> Weapon_R_Pivot -> Sword (base/mid/tip sockets)
              │     └── ArmL_Pivot (shoulder -0.71, 0, 0.82)
              ├── LegR_Pivot (hip +0.25, 0, 0.02; mesh spans z=-0.98..0.04)
              └── LegL_Pivot (hip -0.25, 0, 0.02; mesh spans z=-0.98..0.04)
    """
    name = params.get("name", "BlockFighter")
    preset = params.get("preset", "R6").upper()
    facing_deg = float(params.get("facing_deg", -90.0))  # -90 => local +Y faces world +X; +90 => faces -X
    location = tuple(float(v) for v in params.get("location", [0.0, 0.0, 0.0]))
    col = params.get("collection", f"Fighter_{name}")

    body_color = params.get("body_color", [0.56, 0.59, 0.65, 1.0])
    body_mat = _make_standard_pbr(
        f"{name}_BodyMat",
        body_color,
        metallic=float(params.get("metallic", 0.14)),
        roughness=float(params.get("roughness", 0.34)),
    )

    root = bpy.data.objects.new(f"{name}_Root", None)
    root.location = location
    root.rotation_euler = (0.0, 0.0, math.radians(facing_deg))
    link_to_collection(root, col)

    # Pelvis at exact hip height (z = 0.96)
    pelvis = bpy.data.objects.new(f"{name}_Pelvis", None)
    pelvis.location = (0.0, 0.0, 0.96)
    link_to_collection(pelvis, col)
    pelvis.parent = root

    if preset == "R15":
        # Articulated Roblox R15-style blocky combat rig:
        # LowerTorso (hips) -> UpperTorso (chest bend/twist) -> Head (neck)
        # UpperArm -> Forearm (ELBOW!) -> Weapon_R (WRIST!)
        # Thigh -> Shin (KNEE!)
        lower_torso = _beveled_block(f"{name}_LowerTorso", (0.94, 0.48, 0.38), (0.0, 0.0, 0.17), bevel=0.04)
        assign_material(lower_torso, body_mat)
        link_to_collection(lower_torso, col)
        lower_torso.parent = pelvis

        torso = _beveled_block(f"{name}_UpperTorso", (0.98, 0.52, 0.76), (0.0, 0.0, 0.34), bevel=0.045)
        assign_material(torso, body_mat)
        link_to_collection(torso, col)
        torso.parent = lower_torso
        torso.location = (0.0, 0.0, 0.28)

        head = _beveled_block(f"{name}_Head", (0.62, 0.62, 0.62), (0.0, 0.0, 0.31), bevel=0.065)
        assign_material(head, body_mat)
        link_to_collection(head, col)
        head.parent = torso
        head.location = (0.0, 0.0, 0.69)

        # Articulated Arms (UpperArm + Forearm deep-nested elbow joint to prevent bend gaps!)
        arm_r = _beveled_block(f"{name}_UpperArmR", (0.42, 0.44, 0.58), (0.0, 0.0, -0.23), bevel=0.04)
        assign_material(arm_r, body_mat)
        link_to_collection(arm_r, col)
        arm_r.parent = torso
        arm_r.location = (0.71, 0.0, 0.54)

        forearm_r = _beveled_block(f"{name}_ForearmR", (0.39, 0.41, 0.56), (0.0, 0.0, -0.19), bevel=0.04)
        assign_material(forearm_r, body_mat)
        link_to_collection(forearm_r, col)
        forearm_r.parent = arm_r
        forearm_r.location = (0.0, 0.0, -0.42)

        arm_l = _beveled_block(f"{name}_UpperArmL", (0.42, 0.44, 0.58), (0.0, 0.0, -0.23), bevel=0.04)
        assign_material(arm_l, body_mat)
        link_to_collection(arm_l, col)
        arm_l.parent = torso
        arm_l.location = (-0.71, 0.0, 0.54)

        forearm_l = _beveled_block(f"{name}_ForearmL", (0.39, 0.41, 0.56), (0.0, 0.0, -0.19), bevel=0.04)
        assign_material(forearm_l, body_mat)
        link_to_collection(forearm_l, col)
        forearm_l.parent = arm_l
        forearm_l.location = (0.0, 0.0, -0.42)

        # Articulated Legs (Thigh + Shin deep-nested knee joint to prevent bend gaps!)
        leg_r = _beveled_block(f"{name}_ThighR", (0.45, 0.48, 0.60), (0.0, 0.0, -0.27), bevel=0.04)
        assign_material(leg_r, body_mat)
        link_to_collection(leg_r, col)
        leg_r.parent = pelvis
        leg_r.location = (0.24, 0.0, 0.02)

        shin_r = _beveled_block(f"{name}_ShinR", (0.42, 0.45, 0.58), (0.0, 0.0, -0.20), bevel=0.04)
        assign_material(shin_r, body_mat)
        link_to_collection(shin_r, col)
        shin_r.parent = leg_r
        shin_r.location = (0.0, 0.0, -0.44)

        leg_l = _beveled_block(f"{name}_ThighL", (0.45, 0.48, 0.60), (0.0, 0.0, -0.27), bevel=0.04)
        assign_material(leg_l, body_mat)
        link_to_collection(leg_l, col)
        leg_l.parent = pelvis
        leg_l.location = (-0.24, 0.0, 0.02)

        shin_l = _beveled_block(f"{name}_ShinL", (0.42, 0.45, 0.58), (0.0, 0.0, -0.20), bevel=0.04)
        assign_material(shin_l, body_mat)
        link_to_collection(shin_l, col)
        shin_l.parent = leg_l
        shin_l.location = (0.0, 0.0, -0.44)

        weapon_parent = forearm_r
        weapon_offset = (0.0, 0.08, -0.39)
        chest_z = 0.36

        parts: dict[str, Any] = {
            "root": root.name,
            "pelvis": pelvis.name,
            "lower_torso": lower_torso.name,
            "torso": torso.name,
            "head": head.name,
            "arm_r": arm_r.name,
            "forearm_r": forearm_r.name,
            "arm_l": arm_l.name,
            "forearm_l": forearm_l.name,
            "leg_r": leg_r.name,
            "shin_r": shin_r.name,
            "leg_l": leg_l.name,
            "shin_l": shin_l.name,
            "meshes": [
                lower_torso.name,
                torso.name,
                head.name,
                arm_r.name,
                forearm_r.name,
                arm_l.name,
                forearm_l.name,
                leg_r.name,
                shin_r.name,
                leg_l.name,
                shin_l.name,
            ],
        }
    else:
        # Classic R6 hip-pivoted block rig
        torso = _beveled_block(f"{name}_Torso", (0.96, 0.50, 1.02), (0.0, 0.0, 0.49), bevel=0.045)
        assign_material(torso, body_mat)
        link_to_collection(torso, col)
        torso.parent = pelvis

        head = _beveled_block(f"{name}_Head", (0.62, 0.62, 0.62), (0.0, 0.0, 0.33), bevel=0.065)
        assign_material(head, body_mat)
        link_to_collection(head, col)
        head.parent = torso
        head.location = (0.0, 0.0, 1.00)

        arm_r = _beveled_block(f"{name}_ArmR", (0.42, 0.44, 0.96), (0.0, 0.0, -0.34), bevel=0.04)
        assign_material(arm_r, body_mat)
        link_to_collection(arm_r, col)
        arm_r.parent = torso
        arm_r.location = (0.71, 0.0, 0.82)

        arm_l = _beveled_block(f"{name}_ArmL", (0.42, 0.44, 0.96), (0.0, 0.0, -0.34), bevel=0.04)
        assign_material(arm_l, body_mat)
        link_to_collection(arm_l, col)
        arm_l.parent = torso
        arm_l.location = (-0.71, 0.0, 0.82)

        leg_r = _beveled_block(f"{name}_LegR", (0.45, 0.48, 0.98), (0.0, 0.0, -0.47), bevel=0.04)
        assign_material(leg_r, body_mat)
        link_to_collection(leg_r, col)
        leg_r.parent = pelvis
        leg_r.location = (0.24, 0.0, 0.02)

        leg_l = _beveled_block(f"{name}_LegL", (0.45, 0.48, 0.98), (0.0, 0.0, -0.47), bevel=0.04)
        assign_material(leg_l, body_mat)
        link_to_collection(leg_l, col)
        leg_l.parent = pelvis
        leg_l.location = (-0.24, 0.0, 0.02)

        weapon_parent = arm_r
        weapon_offset = (0.0, 0.10, -0.74)
        chest_z = 0.52

        parts = {
            "root": root.name,
            "pelvis": pelvis.name,
            "torso": torso.name,
            "head": head.name,
            "arm_r": arm_r.name,
            "arm_l": arm_l.name,
            "leg_r": leg_r.name,
            "leg_l": leg_l.name,
            "meshes": [torso.name, head.name, arm_r.name, arm_l.name, leg_r.name, leg_l.name],
        }

    # Register body sockets (chest, head_center, hand_R, foot_R, foot_L)
    sockets: dict[str, str] = {}
    sockets["chest"] = handle_register_socket(
        {"owner_name": torso.name, "socket_name": "chest_center", "local_offset": [0.0, 0.0, chest_z]}
    )["socket_object"]
    sockets["head"] = handle_register_socket(
        {"owner_name": head.name, "socket_name": "head_center", "local_offset": [0.0, 0.0, 0.31 if preset == "R15" else 0.33]}
    )["socket_object"]
    sockets["hand_R"] = handle_register_socket(
        {"owner_name": weapon_parent.name, "socket_name": "hand_R", "local_offset": list(weapon_offset)}
    )["socket_object"]
    if preset == "R15":
        sockets["foot_R"] = handle_register_socket(
            {"owner_name": shin_r.name, "socket_name": "foot_R", "local_offset": [0.0, 0.0, -0.49]}
        )["socket_object"]
        sockets["foot_L"] = handle_register_socket(
            {"owner_name": shin_l.name, "socket_name": "foot_L", "local_offset": [0.0, 0.0, -0.49]}
        )["socket_object"]
    else:
        sockets["foot_R"] = handle_register_socket(
            {"owner_name": leg_r.name, "socket_name": "foot_R", "local_offset": [0.0, 0.0, -0.96]}
        )["socket_object"]
        sockets["foot_L"] = handle_register_socket(
            {"owner_name": leg_l.name, "socket_name": "foot_L", "local_offset": [0.0, 0.0, -0.96]}
        )["socket_object"]

    # Optional sword attached to Motor6D-equivalent Weapon_R wrist pivot
    if params.get("with_sword", True):
        blade_length = float(params.get("blade_length", 1.95))
        hilt_mat = _make_standard_pbr(
            f"{name}_HiltMat",
            params.get("hilt_color", [0.10, 0.12, 0.16, 1.0]),
            metallic=0.88,
            roughness=0.22,
        )
        blade_col = params.get("blade_color", [0.80, 0.94, 1.0, 1.0])
        blade_em_col = params.get("blade_emission_color", [0.35, 0.82, 1.0, 1.0])
        blade_mat = _make_standard_pbr(
            f"{name}_BladeMat",
            blade_col,
            metallic=0.92,
            roughness=0.10,
            emission_color=blade_em_col,
            emission_strength=float(params.get("blade_emission_strength", 5.5)),
        )

        weapon_pivot = bpy.data.objects.new(f"{name}_Sword", None)
        weapon_pivot.location = weapon_offset
        link_to_collection(weapon_pivot, col)
        weapon_pivot.parent = weapon_parent

        hilt = _beveled_block(f"{name}_Hilt", (0.08, 0.30, 0.08), (0.0, 0.0, 0.0), bevel=0.014)
        assign_material(hilt, hilt_mat)
        link_to_collection(hilt, col)
        hilt.parent = weapon_pivot

        guard = _beveled_block(f"{name}_Guard", (0.36, 0.07, 0.12), (0.0, 0.16, 0.0), bevel=0.014)
        assign_material(guard, hilt_mat)
        link_to_collection(guard, col)
        guard.parent = weapon_pivot

        blade = _beveled_block(f"{name}_Blade", (0.11, blade_length, 0.04), (0.0, 0.20 + blade_length * 0.5, 0.0), bevel=0.008)
        assign_material(blade, blade_mat)
        link_to_collection(blade, col)
        blade.parent = weapon_pivot

        parts["sword"] = weapon_pivot.name
        parts["blade_mesh"] = blade.name
        parts["sword_meshes"] = [hilt.name, guard.name, blade.name]
        sockets["blade_base"] = handle_register_socket(
            {"owner_name": weapon_pivot.name, "socket_name": "blade_base", "local_offset": [0.0, 0.24, 0.0]}
        )["socket_object"]
        sockets["blade_mid"] = handle_register_socket(
            {"owner_name": weapon_pivot.name, "socket_name": "blade_mid", "local_offset": [0.0, 0.20 + blade_length * 0.55, 0.0]}
        )["socket_object"]
        sockets["blade_tip"] = handle_register_socket(
            {"owner_name": weapon_pivot.name, "socket_name": "blade_tip", "local_offset": [0.0, 0.20 + blade_length, 0.0]}
        )["socket_object"]

    return {
        "fighter_name": name,
        "preset": preset,
        "collection": col,
        "parts": parts,
        "sockets": sockets,
        "body_material": body_mat.name,
    }


def handle_create_humanoid_rig(params: dict[str, Any]) -> dict[str, Any]:
    """Create a clean humanoid armature with IK targets, IK pole bones, weapon grip bone, and default VFX sockets."""
    name = params.get("name", "Hero_Rig")
    height = float(params.get("height", 1.8))
    scale_f = height / 1.8
    origin = tuple(float(v) for v in params.get("location", [0.0, 0.0, 0.0]))

    arm_data = bpy.data.armatures.new(f"{name}_Data")
    arm_obj = bpy.data.objects.new(name, arm_data)
    arm_obj.location = origin
    arm_obj.show_in_front = True
    link_to_collection(arm_obj, params.get("collection", "Rigs"))

    set_active_single(arm_obj)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm_data.edit_bones

    def add_bone(bname: str, head: tuple[float, float, float], tail: tuple[float, float, float], parent: str | None = None, connect: bool = False) -> Any:
        b = eb.new(bname)
        b.head = (head[0] * scale_f, head[1] * scale_f, head[2] * scale_f)
        b.tail = (tail[0] * scale_f, tail[1] * scale_f, tail[2] * scale_f)
        if parent:
            b.parent = eb[parent]
            b.use_connect = connect
        return b

    add_bone("root", (0.0, 0.0, 0.0), (0.0, 0.0, 0.25))
    add_bone("pelvis", (0.0, 0.0, 0.92), (0.0, 0.0, 1.08), "root")
    add_bone("spine", (0.0, 0.0, 1.08), (0.0, 0.0, 1.32), "pelvis", True)
    add_bone("chest", (0.0, 0.0, 1.32), (0.0, 0.0, 1.50), "spine", True)
    add_bone("neck", (0.0, 0.0, 1.50), (0.0, 0.0, 1.60), "chest", True)
    add_bone("head", (0.0, 0.0, 1.60), (0.0, 0.0, 1.80), "neck", True)

    for side, sgn in (("L", 1.0), ("R", -1.0)):
        add_bone(f"shoulder_{side}", (0.08 * sgn, 0.0, 1.46), (0.20 * sgn, 0.0, 1.46), "chest")
        add_bone(f"upper_arm_{side}", (0.20 * sgn, 0.0, 1.46), (0.48 * sgn, 0.03, 1.44), f"shoulder_{side}", True)
        add_bone(f"forearm_{side}", (0.48 * sgn, 0.03, 1.44), (0.74 * sgn, 0.0, 1.44), f"upper_arm_{side}", True)
        add_bone(f"hand_{side}", (0.74 * sgn, 0.0, 1.44), (0.86 * sgn, 0.0, 1.44), f"forearm_{side}", True)
        add_bone(f"weapon_{side}", (0.80 * sgn, 0.0, 1.44), (0.80 * sgn, -0.30, 1.44), f"hand_{side}", False)

        add_bone(f"thigh_{side}", (0.11 * sgn, 0.0, 0.92), (0.11 * sgn, -0.03, 0.50), "pelvis")
        add_bone(f"shin_{side}", (0.11 * sgn, -0.03, 0.50), (0.11 * sgn, 0.0, 0.08), f"thigh_{side}", True)
        add_bone(f"foot_{side}", (0.11 * sgn, 0.0, 0.08), (0.11 * sgn, -0.18, 0.0), f"shin_{side}", True)

        # IK targets + Pole targets parented to root (prevents elbow/knee flipping!)
        add_bone(f"ik_hand_{side}", (0.74 * sgn, 0.0, 1.44), (0.74 * sgn, -0.15, 1.44), "root")
        add_bone(f"pole_elbow_{side}", (0.48 * sgn, 0.55, 1.44), (0.48 * sgn, 0.65, 1.44), "root")
        add_bone(f"ik_foot_{side}", (0.11 * sgn, 0.0, 0.08), (0.11 * sgn, -0.18, 0.08), "root")
        add_bone(f"pole_knee_{side}", (0.11 * sgn, -0.55, 0.50), (0.11 * sgn, -0.65, 0.50), "root")

    bpy.ops.object.mode_set(mode="OBJECT")

    if params.get("enable_ik", True):
        for side in ("L", "R"):
            handle_add_ik_constraint(
                {
                    "armature_name": arm_obj.name,
                    "bone_name": f"forearm_{side}",
                    "target_object": arm_obj.name,
                    "target_bone": f"ik_hand_{side}",
                    "pole_object": arm_obj.name,
                    "pole_bone": f"pole_elbow_{side}",
                    "pole_angle_deg": -90.0 if side == "R" else 90.0,
                    "chain_length": 2,
                }
            )
            handle_add_ik_constraint(
                {
                    "armature_name": arm_obj.name,
                    "bone_name": f"shin_{side}",
                    "target_object": arm_obj.name,
                    "target_bone": f"ik_foot_{side}",
                    "pole_object": arm_obj.name,
                    "pole_bone": f"pole_knee_{side}",
                    "pole_angle_deg": -90.0,
                    "chain_length": 2,
                }
            )

    sockets: list[dict[str, Any]] = []
    if params.get("create_default_sockets", True):
        for sname, bname in (
            ("hand_R", "hand_R"),
            ("hand_L", "hand_L"),
            ("weapon_R", "weapon_R"),
            ("chest", "chest"),
            ("head", "head"),
            ("foot_R", "foot_R"),
            ("foot_L", "foot_L"),
        ):
            sockets.append(
                handle_register_socket(
                    {
                        "owner_name": arm_obj.name,
                        "socket_name": sname,
                        "bone_name": bname,
                    }
                )
            )

    return {
        "armature_name": arm_obj.name,
        "bone_count": len(arm_obj.data.bones),
        "bones": [b.name for b in arm_obj.data.bones],
        "sockets": sockets,
    }


def handle_bind_mesh_to_rig(params: dict[str, Any]) -> dict[str, Any]:
    """Bind a model mesh to an armature using automatic weights or rigid bone parenting."""
    mesh_obj = get_object(params["mesh_name"])
    arm_obj = get_object(params["armature_name"])
    mode = params.get("mode", "ARMATURE_AUTO").upper()

    bpy.ops.object.select_all(action="DESELECT")
    mesh_obj.select_set(True)
    arm_obj.select_set(True)
    bpy.context.view_layer.objects.active = arm_obj

    if mode == "BONE":
        bone_name = params["bone_name"]
        mesh_obj.parent = arm_obj
        mesh_obj.parent_type = "BONE"
        mesh_obj.parent_bone = bone_name
    elif mode in ("ARMATURE_AUTO", "ARMATURE_ENVELOPE", "ARMATURE_NAME"):
        bpy.ops.object.parent_set(type=mode)
    else:
        raise ValueError(f"Unsupported bind mode: {mode!r}")

    return {"mesh": mesh_obj.name, "armature": arm_obj.name, "mode": mode}


def handle_add_ik_constraint(params: dict[str, Any]) -> dict[str, Any]:
    """Add an Inverse Kinematics (IK) constraint with optional pole target to a pose bone."""
    arm_obj = get_object(params["armature_name"])
    bone_name = params["bone_name"]
    pbone = arm_obj.pose.bones.get(bone_name)
    if pbone is None:
        raise KeyError(f"Pose bone {bone_name!r} not found on armature {arm_obj.name!r}")

    constraint = pbone.constraints.new(type="IK")
    constraint.name = params.get("constraint_name", f"IK_{bone_name}")
    constraint.target = get_object(params["target_object"])
    if params.get("target_bone"):
        constraint.subtarget = params["target_bone"]
    if params.get("pole_object"):
        constraint.pole_target = get_object(params["pole_object"])
        if params.get("pole_bone"):
            constraint.pole_subtarget = params["pole_bone"]
        if "pole_angle_deg" in params:
            constraint.pole_angle = math.radians(float(params["pole_angle_deg"]))
    constraint.chain_count = int(params.get("chain_length", 2))
    constraint.influence = float(params.get("influence", 1.0))

    return {
        "armature": arm_obj.name,
        "bone": bone_name,
        "constraint": constraint.name,
        "chain_length": constraint.chain_count,
    }


def get_handlers() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "create_block_avatar": create_avatar,
        "create_block_combat_rig": handle_create_block_combat_rig,
        "create_humanoid_rig": handle_create_humanoid_rig,
        "bind_mesh_to_rig": handle_bind_mesh_to_rig,
        "add_ik_constraint": handle_add_ik_constraint,
    }
