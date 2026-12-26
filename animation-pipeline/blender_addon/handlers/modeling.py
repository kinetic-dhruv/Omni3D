"""Model pipeline integration, procedural kitbashing, PBR materials, and socket registry."""

from __future__ import annotations

import os
from typing import Any, Callable

try:
    import bpy  # type: ignore
except ImportError:
    bpy = None  # type: ignore

from .common import (
    PIPELINE_SOCKET_PREFIX,
    assign_material,
    deg_to_rad_vec,
    ensure_material,
    get_object,
    link_to_collection,
    list_pipeline_sockets,
    set_active_single,
)


def _apply_pbr_material(obj: Any, mat_cfg: dict[str, Any]) -> str:
    mat_name = mat_cfg.get("name") or f"{obj.name}_Mat"
    mat = ensure_material(mat_name)
    nodes = mat.node_tree.nodes
    bsdf = next((n for n in nodes if n.type == "BSDF_PRINCIPLED"), None)
    if bsdf is None:
        nodes.clear()
        bsdf = nodes.new("ShaderNodeBsdfPrincipled")
        out = nodes.new("ShaderNodeOutputMaterial")
        mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    if "base_color" in mat_cfg:
        rgba = list(mat_cfg["base_color"])
        if len(rgba) == 3:
            rgba.append(1.0)
        bsdf.inputs["Base Color"].default_value = rgba
    if "metallic" in mat_cfg:
        bsdf.inputs["Metallic"].default_value = float(mat_cfg["metallic"])
    if "roughness" in mat_cfg:
        bsdf.inputs["Roughness"].default_value = float(mat_cfg["roughness"])
    if "emission_color" in mat_cfg and "Emission Color" in bsdf.inputs:
        rgba = list(mat_cfg["emission_color"])
        if len(rgba) == 3:
            rgba.append(1.0)
        bsdf.inputs["Emission Color"].default_value = rgba
    if "emission_strength" in mat_cfg and "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = float(mat_cfg["emission_strength"])

    assign_material(obj, mat)
    return mat.name


def handle_import_pipeline_model(params: dict[str, Any]) -> dict[str, Any]:
    """Import an asset from an external model pipeline and normalize it for animation & VFX."""
    filepath = os.path.abspath(params["filepath"])
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Model file not found: {filepath}")

    ext = os.path.splitext(filepath)[1].lower()
    before_names = set(bpy.data.objects.keys())

    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=filepath)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=filepath)
    elif ext == ".obj":
        bpy.ops.wm.obj_import(filepath=filepath)
    elif ext in (".usd", ".usda", ".usdc", ".usdz"):
        bpy.ops.wm.usd_import(filepath=filepath)
    elif ext == ".blend":
        with bpy.data.libraries.load(filepath, link=False) as (data_from, data_to):
            data_to.objects = list(data_from.objects)
        for obj in data_to.objects:
            if obj is not None:
                bpy.context.scene.collection.objects.link(obj)
    else:
        raise ValueError(f"Unsupported model extension: {ext!r}")

    imported_objs = [bpy.data.objects[n] for n in bpy.data.objects.keys() if n not in before_names]
    asset_id = params.get("asset_id") or os.path.splitext(os.path.basename(filepath))[0]
    collection_name = params.get("collection", f"Asset_{asset_id}")

    # Create a clean root Empty so the entire imported hierarchy moves/animates as one unit
    root_name = params.get("root_name") or f"{asset_id}_Root"
    root = bpy.data.objects.new(root_name, None)
    root.empty_display_type = "PLAIN_AXES"
    root.empty_display_size = 0.5
    root["vfx_mcp_asset_id"] = asset_id
    root["vfx_mcp_source_path"] = filepath
    link_to_collection(root, collection_name)

    if "location" in params:
        root.location = tuple(float(v) for v in params["location"])
    if "rotation_deg" in params:
        root.rotation_euler = deg_to_rad_vec(params["rotation_deg"])
    if "scale" in params:
        s = params["scale"]
        root.scale = (float(s), float(s), float(s)) if isinstance(s, (int, float)) else tuple(float(v) for v in s)

    top_level = [o for o in imported_objs if o.parent is None or o.parent not in imported_objs]
    for obj in imported_objs:
        obj["vfx_mcp_asset_id"] = asset_id
        link_to_collection(obj, collection_name)
    for obj in top_level:
        obj.parent = root

    created_sockets: list[dict[str, Any]] = []
    for sock_spec in params.get("sockets", []):
        created_sockets.append(
            handle_register_socket(
                {
                    "owner_name": sock_spec.get("owner_name", root.name),
                    "socket_name": sock_spec["socket_name"],
                    "local_offset": sock_spec.get("local_offset", [0.0, 0.0, 0.0]),
                    "rotation_deg": sock_spec.get("rotation_deg", [0.0, 0.0, 0.0]),
                    "bone_name": sock_spec.get("bone_name"),
                }
            )
        )

    return {
        "asset_id": asset_id,
        "root_object": root.name,
        "collection": collection_name,
        "imported_objects": [o.name for o in imported_objs],
        "sockets": created_sockets,
    }


def handle_create_procedural_model(params: dict[str, Any]) -> dict[str, Any]:
    """Create a procedural mesh or VFX prop with modifiers, PBR material, and optional sockets."""
    name = params["name"]
    primitive = params.get("primitive", "cube").lower()
    location = tuple(float(v) for v in params.get("location", [0.0, 0.0, 0.0]))
    rotation = deg_to_rad_vec(params.get("rotation_deg", [0.0, 0.0, 0.0]))
    scale = tuple(float(v) for v in params.get("scale", [1.0, 1.0, 1.0]))

    if primitive == "cube":
        bpy.ops.mesh.primitive_cube_add(size=float(params.get("size", 1.0)), location=location, rotation=rotation)
    elif primitive in ("sphere", "orb"):
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=int(params.get("segments", 32)),
            ring_count=int(params.get("rings", 16)),
            radius=float(params.get("radius", 0.5)),
            location=location,
            rotation=rotation,
        )
    elif primitive == "icosphere":
        bpy.ops.mesh.primitive_ico_sphere_add(
            subdivisions=int(params.get("subdivisions", 3)),
            radius=float(params.get("radius", 0.5)),
            location=location,
            rotation=rotation,
        )
    elif primitive == "cylinder":
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=int(params.get("vertices", 32)),
            radius=float(params.get("radius", 0.5)),
            depth=float(params.get("depth", 2.0)),
            location=location,
            rotation=rotation,
        )
    elif primitive == "cone":
        bpy.ops.mesh.primitive_cone_add(
            vertices=int(params.get("vertices", 32)),
            radius1=float(params.get("radius", 0.5)),
            depth=float(params.get("depth", 2.0)),
            location=location,
            rotation=rotation,
        )
    elif primitive == "torus":
        bpy.ops.mesh.primitive_torus_add(
            major_radius=float(params.get("major_radius", 1.0)),
            minor_radius=float(params.get("minor_radius", 0.2)),
            location=location,
            rotation=rotation,
        )
    elif primitive == "plane":
        bpy.ops.mesh.primitive_plane_add(size=float(params.get("size", 10.0)), location=location, rotation=rotation)
    elif primitive == "blade":
        # Stylized sword/energy blade primitive with tip and guard sockets ready
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=location, rotation=rotation)
        scale = (0.08, 0.02, 1.4)
    else:
        raise ValueError(f"Unsupported primitive: {primitive!r}")

    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    obj["vfx_mcp_asset_id"] = params.get("asset_id", name)
    link_to_collection(obj, params.get("collection", "Models"))

    for mod_spec in params.get("modifiers", []):
        mtype = mod_spec["type"].upper()
        mod = obj.modifiers.new(name=mod_spec.get("name", mtype), type=mtype)
        for k, v in mod_spec.get("settings", {}).items():
            if hasattr(mod, k):
                setattr(mod, k, v)

    mat_name = None
    if "material" in params and params["material"]:
        mat_name = _apply_pbr_material(obj, params["material"])

    if params.get("smooth_shading", True):
        set_active_single(obj)
        try:
            bpy.ops.object.shade_smooth()
        except Exception:
            pass

    created_sockets: list[dict[str, Any]] = []
    for sock_spec in params.get("sockets", []):
        created_sockets.append(
            handle_register_socket(
                {
                    "owner_name": obj.name,
                    "socket_name": sock_spec["socket_name"],
                    "local_offset": sock_spec.get("local_offset", [0.0, 0.0, 0.0]),
                    "rotation_deg": sock_spec.get("rotation_deg", [0.0, 0.0, 0.0]),
                }
            )
        )

    return {
        "object_name": obj.name,
        "primitive": primitive,
        "material": mat_name,
        "sockets": created_sockets,
    }


def handle_register_socket(params: dict[str, Any]) -> dict[str, Any]:
    """Attach a named VFX/weapon anchor Empty to an object or armature bone."""
    owner = get_object(params["owner_name"])
    socket_name = params["socket_name"]
    full_name = f"{PIPELINE_SOCKET_PREFIX}{owner.name}_{socket_name}"

    existing = bpy.data.objects.get(full_name)
    if existing is not None:
        sock = existing
    else:
        sock = bpy.data.objects.new(full_name, None)
        sock.empty_display_type = "ARROWS"
        sock.empty_display_size = float(params.get("display_size", 0.2))
        link_to_collection(sock, "Sockets")

    sock.parent = owner
    bone_name = params.get("bone_name")
    if bone_name and owner.type == "ARMATURE":
        sock.parent_type = "BONE"
        sock.parent_bone = bone_name
    else:
        sock.parent_type = "OBJECT"

    sock.location = tuple(float(v) for v in params.get("local_offset", [0.0, 0.0, 0.0]))
    sock.rotation_euler = deg_to_rad_vec(params.get("rotation_deg", [0.0, 0.0, 0.0]))
    sock["vfx_mcp_socket"] = True
    sock["vfx_mcp_socket_name"] = socket_name
    sock["vfx_mcp_owner"] = owner.name

    return {
        "socket_object": sock.name,
        "socket_name": socket_name,
        "owner": owner.name,
        "bone_name": bone_name,
    }


def handle_attach_to_socket(params: dict[str, Any]) -> dict[str, Any]:
    """Attach a model, weapon, or VFX object to an existing registered socket."""
    child = get_object(params["child_name"])
    socket_obj = get_object(params["socket_object"])
    child.parent = socket_obj
    child.location = tuple(float(v) for v in params.get("local_offset", [0.0, 0.0, 0.0]))
    child.rotation_euler = deg_to_rad_vec(params.get("rotation_deg", [0.0, 0.0, 0.0]))
    return {
        "child": child.name,
        "socket_object": socket_obj.name,
    }


def handle_create_grounded_arena_floor(params: dict[str, Any]) -> dict[str, Any]:
    """Create a visually grounded, collision-ready combat arena floor with subtle slate tile grid,
    roughness breakup, arena ring markings, particle bounce collider, and solid passive rigid-body slab."""
    name = params.get("name", "Arena_Floor")
    size = float(params.get("size", 36.0))
    floor_z = float(params.get("floor_z", 0.0))
    ring_radius = float(params.get("ring_radius", 4.6))
    tile_scale = float(params.get("tile_scale", 18.0))
    tile_color_a = params.get("tile_color_a", [0.065, 0.072, 0.095, 1.0])
    tile_color_b = params.get("tile_color_b", [0.088, 0.096, 0.125, 1.0])
    grout_color = params.get("grout_color", [0.16, 0.20, 0.28, 1.0])
    ring_color = params.get("ring_color", [0.22, 0.52, 0.92, 1.0])

    bpy.ops.mesh.primitive_plane_add(size=size, location=(0.0, 0.0, floor_z))
    floor = bpy.context.active_object
    floor.name = name
    link_to_collection(floor, params.get("collection", "Models"))

    # Procedural tiled basalt/slate shader with subtle grout lines + roughness variation so feet & shadows read clearly!
    mat = ensure_material(f"{name}_TiledSlateMat")
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Metallic"].default_value = 0.28

    tex_coord = nodes.new("ShaderNodeTexCoord")

    brick = nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.0  # Clean square combat arena tiles
    brick.inputs["Color1"].default_value = tuple(tile_color_a)
    brick.inputs["Color2"].default_value = tuple(tile_color_b)
    brick.inputs["Mortar"].default_value = tuple(grout_color)
    brick.inputs["Scale"].default_value = tile_scale
    brick.inputs["Mortar Size"].default_value = 0.018
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Brick Width"].default_value = 0.5
    brick.inputs["Row Height"].default_value = 0.5
    links.new(tex_coord.outputs["UV"], brick.inputs["Vector"])

    # Subtle surface wear noise to break up specular reflections & emphasize floor plane
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 26.0
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.65
    links.new(tex_coord.outputs["UV"], noise.inputs["Vector"])

    rough_map = nodes.new("ShaderNodeMapRange")
    rough_map.clamp = True
    rough_map.inputs["From Min"].default_value = 0.25
    rough_map.inputs["From Max"].default_value = 0.78
    rough_map.inputs["To Min"].default_value = 0.20
    rough_map.inputs["To Max"].default_value = 0.42
    links.new(noise.outputs["Fac"], rough_map.inputs["Value"])

    # Subtle bump along tile grooves so lights catch floor edges cleanly
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.02
    links.new(brick.outputs["Fac"], bump.inputs["Height"])

    links.new(brick.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(rough_map.outputs["Result"], bsdf.inputs["Roughness"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    assign_material(floor, mat)

    # Particle bounce collider on the arena floor
    if not any(m.type == "COLLISION" for m in floor.modifiers):
        floor.modifiers.new(name="Arena_ParticleCollider", type="COLLISION")
        if hasattr(floor.collision, "damping_factor"):
            floor.collision.damping_factor = 0.42
            floor.collision.damping_random = 0.30
            floor.collision.friction_factor = 0.35

    # Ensure solid passive BOX rigid-body floor slab underneath so weapons & shards physically collide & bounce!
    from . import physics as physics_handlers

    scene = bpy.context.scene
    if scene.rigidbody_world is None:
        bpy.ops.rigidbody.world_add()
    slab_name = physics_handlers._ensure_thick_floor_collider(floor.name)

    created_markers: list[str] = []
    if params.get("add_arena_ring", True):
        bpy.ops.mesh.primitive_torus_add(
            major_segments=64,
            minor_segments=12,
            major_radius=ring_radius,
            minor_radius=0.032,
            location=(0.0, 0.0, floor_z + 0.008),
        )
        ring = bpy.context.active_object
        ring.name = f"{name}_BoundaryRing"
        ring.scale = (1.0, 1.0, 0.25)
        link_to_collection(ring, params.get("collection", "Models"))
        _apply_pbr_material(
            ring,
            {
                "name": f"{name}_RingMat",
                "base_color": ring_color,
                "metallic": 0.4,
                "roughness": 0.3,
                "emission_color": ring_color,
                "emission_strength": float(params.get("ring_emission", 1.8)),
            },
        )
        created_markers.append(ring.name)

        # Subtle center duel line right across X=0 so combat spacing & lunge distance read instantly
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, floor_z + 0.005))
        line = bpy.context.active_object
        line.name = f"{name}_CenterLine"
        line.scale = (0.04, ring_radius * 1.85, 0.008)
        link_to_collection(line, params.get("collection", "Models"))
        _apply_pbr_material(
            line,
            {
                "name": f"{name}_LineMat",
                "base_color": [0.18, 0.24, 0.36, 1.0],
                "metallic": 0.3,
                "roughness": 0.35,
                "emission_color": [0.20, 0.36, 0.62, 1.0],
                "emission_strength": 0.9,
            },
        )
        created_markers.append(line.name)

    return {
        "floor_object": floor.name,
        "rigid_body_slab": slab_name,
        "markers": created_markers,
        "floor_z": floor_z,
        "ring_radius": ring_radius,
    }


def handle_list_sockets(params: dict[str, Any]) -> dict[str, Any]:
    return {"sockets": list_pipeline_sockets(params.get("owner_name"))}


def get_handlers() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    return {
        "import_pipeline_model": handle_import_pipeline_model,
        "create_procedural_model": handle_create_procedural_model,
        "create_grounded_arena_floor": handle_create_grounded_arena_floor,
        "register_socket": handle_register_socket,
        "attach_to_socket": handle_attach_to_socket,
        "list_sockets": handle_list_sockets,
    }
