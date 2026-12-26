"""Shared Blender utility helpers for collections, objects, sockets, and shaders."""

from __future__ import annotations

import math
from typing import Any

try:
    import bpy  # type: ignore
    from mathutils import Euler, Matrix, Vector  # type: ignore
except ImportError:
    bpy = None  # type: ignore
    Euler = Matrix = Vector = None  # type: ignore


PIPELINE_SOCKET_PREFIX = "SOCKET_"


def ensure_collection(name: str, parent: Any = None) -> Any:
    """Get or create a Blender collection and link it to the scene or parent."""
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        target_parent = parent if parent is not None else bpy.context.scene.collection
        target_parent.children.link(col)
    return col


def link_to_collection(obj: Any, collection_name: str) -> None:
    """Move an object cleanly into a named pipeline collection."""
    col = ensure_collection(collection_name)
    for existing in list(obj.users_collection):
        existing.objects.unlink(obj)
    col.objects.link(obj)


def get_object(name: str) -> Any:
    """Return a Blender object by name or raise a clear KeyError."""
    obj = bpy.data.objects.get(name)
    if obj is None:
        raise KeyError(f"Object not found in Blender scene: {name!r}")
    return obj


def set_active_single(obj: Any) -> None:
    """Deselect all objects and make `obj` the sole active selected object."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def deg_to_rad_vec(rot_deg: list[float] | tuple[float, float, float]) -> tuple[float, float, float]:
    """Convert [rx, ry, rz] degrees to radians."""
    return (
        math.radians(float(rot_deg[0])),
        math.radians(float(rot_deg[1])),
        math.radians(float(rot_deg[2])),
    )


def ensure_material(name: str) -> Any:
    """Get or create a node-based Blender material."""
    mat = bpy.data.materials.get(name)
    if mat is None:
        mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    return mat


def assign_material(obj: Any, mat: Any) -> None:
    """Assign a material to slot 0 of an object."""
    if not hasattr(obj, "data") or obj.data is None or not hasattr(obj.data, "materials"):
        return
    if len(obj.data.materials) == 0:
        obj.data.materials.append(mat)
    else:
        obj.data.materials[0] = mat


def set_eevee_engine(scene: Any) -> str:
    """Select the modern EEVEE Next engine when available, falling back cleanly."""
    for candidate in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE"):
        try:
            scene.render.engine = candidate
            return candidate
        except TypeError:
            continue
    return scene.render.engine


def resolve_target_world_location(target_name: str, frame: int | None = None) -> tuple[float, float, float]:
    """Evaluate an object or socket's world-space location at an optional frame."""
    scene = bpy.context.scene
    prev_frame = scene.frame_current
    if frame is not None:
        scene.frame_set(int(frame))
    try:
        depsgraph = bpy.context.evaluated_depsgraph_get()
        obj = get_object(target_name)
        eval_obj = obj.evaluated_get(depsgraph)
        loc = eval_obj.matrix_world.translation
        return (float(loc.x), float(loc.y), float(loc.z))
    finally:
        if frame is not None:
            scene.frame_set(prev_frame)


def list_pipeline_sockets(owner_name: str | None = None) -> list[dict[str, Any]]:
    """Return all registered pipeline sockets in the scene."""
    sockets: list[dict[str, Any]] = []
    for obj in bpy.data.objects:
        if not obj.get("vfx_mcp_socket"):
            continue
        owner = obj.get("vfx_mcp_owner", obj.parent.name if obj.parent else "")
        if owner_name and owner != owner_name:
            continue
        sockets.append(
            {
                "socket_object": obj.name,
                "socket_name": obj.get("vfx_mcp_socket_name", obj.name),
                "owner": owner,
                "parent_bone": obj.parent_bone or None,
                "world_location": [round(v, 4) for v in obj.matrix_world.translation],
            }
        )
    return sockets
