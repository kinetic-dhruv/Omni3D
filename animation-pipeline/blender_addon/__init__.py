"""Blender VFX & Animation Pipeline MCP Addon.

Runs a non-blocking TCP JSON-RPC bridge inside Blender's main thread via
`bpy.app.timers` so external AI agents (via the `blender-vfx-mcp` MCP server)
can safely orchestrate modeling, rigging, animation, VFX, physics, cinematics,
and preview rendering.
"""

from __future__ import annotations

import json
import queue
import socket
import struct
import threading
import traceback
from typing import Any, Callable

bl_info = {
    "name": "Blender VFX & Animation MCP Bridge",
    "author": "VFX Pipeline",
    "version": (0, 1, 0),
    "blender": (4, 0, 0),
    "location": "View3D > Sidebar > VFX MCP",
    "description": "TCP JSON-RPC bridge for AI-driven Model, Animation, VFX, Physics, and Cinematic pipelines via MCP",
    "category": "Interface",
}

try:
    import bpy  # type: ignore
except ImportError:  # Allows importing/testing protocol helpers outside Blender
    bpy = None  # type: ignore


HEADER_STRUCT = struct.Struct("!I")
MAX_MESSAGE_BYTES = 32 * 1024 * 1024  # 32 MiB


def send_framed_json(sock: socket.socket, payload: dict[str, Any]) -> None:
    """Send a length-prefixed UTF-8 JSON message over a TCP socket."""
    data = json.dumps(payload, default=str).encode("utf-8")
    sock.sendall(HEADER_STRUCT.pack(len(data)) + data)


def recv_framed_json(sock: socket.socket) -> dict[str, Any] | None:
    """Receive a length-prefixed UTF-8 JSON message from a TCP socket."""
    header = _recv_exact(sock, HEADER_STRUCT.size)
    if not header:
        return None
    (length,) = HEADER_STRUCT.unpack(header)
    if length <= 0 or length > MAX_MESSAGE_BYTES:
        raise ValueError(f"Invalid message frame length: {length}")
    body = _recv_exact(sock, length)
    if not body:
        return None
    return json.loads(body.decode("utf-8"))


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    chunks: list[bytes] = []
    remaining = size
    while remaining > 0:
        chunk = sock.recv(remaining)
        if not chunk:
            return b""
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def build_command_registry() -> dict[str, Callable[[dict[str, Any]], dict[str, Any]]]:
    """Assemble the complete command dispatch table from all pipeline handlers."""
    from .handlers import (
        animation,
        choreographer,
        cinematics,
        coordination,
        modeling,
        physics,
        rigging,
        scene,
        vfx,
    )

    registry: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}
    for module in (scene, modeling, rigging, animation, vfx, physics, cinematics, coordination, choreographer):
        registry.update(module.get_handlers())
    return registry


class BlenderMCPBridgeServer:
    """Background TCP server that marshals commands onto Blender's main thread."""

    def __init__(self, host: str = "127.0.0.1", port: int = 9876) -> None:
        self.host = host
        self.port = port
        self._running = False
        self._sock: socket.socket | None = None
        self._accept_thread: threading.Thread | None = None
        self._cmd_queue: queue.Queue[tuple[dict[str, Any], queue.Queue[dict[str, Any]]]] = queue.Queue()
        self._handlers: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {}
        self.last_command: str = "None"
        self.commands_processed: int = 0

    @property
    def is_running(self) -> bool:
        return self._running

    def start(self) -> None:
        if self._running:
            return
        self._handlers = build_command_registry()
        self._sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self._sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self._sock.bind((self.host, self.port))
        self._sock.listen(8)
        self._sock.settimeout(0.5)
        self._running = True

        self._accept_thread = threading.Thread(
            target=self._accept_loop,
            name="BlenderVFXMCPAccept",
            daemon=True,
        )
        self._accept_thread.start()

        if bpy is not None:
            bpy.app.timers.register(self._process_main_thread_queue, persistent=True)

    def stop(self) -> None:
        self._running = False
        if self._sock is not None:
            try:
                self._sock.close()
            except OSError:
                pass
            self._sock = None
        if bpy is not None and bpy.app.timers.is_registered(self._process_main_thread_queue):
            bpy.app.timers.unregister(self._process_main_thread_queue)

    def _accept_loop(self) -> None:
        while self._running and self._sock is not None:
            try:
                conn, _addr = self._sock.accept()
            except socket.timeout:
                continue
            except OSError:
                break
            threading.Thread(
                target=self._handle_client,
                args=(conn,),
                name="BlenderVFXMCPClient",
                daemon=True,
            ).start()

    def _handle_client(self, conn: socket.socket) -> None:
        with conn:
            conn.settimeout(120.0)
            while self._running:
                try:
                    request = recv_framed_json(conn)
                    if request is None:
                        break
                    reply_q: queue.Queue[dict[str, Any]] = queue.Queue(maxsize=1)
                    self._cmd_queue.put((request, reply_q))
                    response = reply_q.get(timeout=120.0)
                    send_framed_json(conn, response)
                except (ConnectionError, TimeoutError, OSError):
                    break
                except Exception as exc:
                    try:
                        send_framed_json(
                            conn,
                            {
                                "status": "error",
                                "error": str(exc),
                                "traceback": traceback.format_exc(),
                            },
                        )
                    except OSError:
                        break

    def _process_main_thread_queue(self) -> float | None:
        if not self._running:
            return None
        while not self._cmd_queue.empty():
            request, reply_q = self._cmd_queue.get_nowait()
            response = self.dispatch(request)
            reply_q.put(response)
        return 0.02  # 50 Hz poll rate on Blender main thread

    def dispatch(self, request: dict[str, Any]) -> dict[str, Any]:
        cmd = request.get("command", "")
        params = request.get("params", {}) or {}
        self.last_command = cmd
        if cmd == "ping":
            return {
                "status": "ok",
                "result": {
                    "pong": True,
                    "blender_version": list(bpy.app.version) if bpy is not None else None,
                    "available_commands": sorted(self._handlers.keys()),
                },
            }
        handler = self._handlers.get(cmd)
        if handler is None:
            return {
                "status": "error",
                "error": f"Unknown command: {cmd!r}",
                "available_commands": sorted(self._handlers.keys()),
            }
        try:
            result = handler(params)
            self.commands_processed += 1
            return {"status": "ok", "result": result}
        except Exception as exc:
            return {
                "status": "error",
                "error": str(exc),
                "traceback": traceback.format_exc(),
            }


_SERVER_INSTANCE: BlenderMCPBridgeServer | None = None


def get_server(host: str = "127.0.0.1", port: int = 9876) -> BlenderMCPBridgeServer:
    global _SERVER_INSTANCE
    if _SERVER_INSTANCE is None:
        _SERVER_INSTANCE = BlenderMCPBridgeServer(host=host, port=port)
    return _SERVER_INSTANCE


if bpy is not None:

    class VFXMCP_OT_StartServer(bpy.types.Operator):
        bl_idname = "vfx_mcp.start_server"
        bl_label = "Start VFX MCP Bridge"

        def execute(self, context: Any) -> set[str]:
            port = context.scene.vfx_mcp_port
            srv = get_server(port=port)
            srv.port = port
            try:
                srv.start()
                self.report({"INFO"}, f"VFX MCP Bridge listening on 127.0.0.1:{port}")
            except OSError as exc:
                self.report({"ERROR"}, f"Failed to start server: {exc}")
                return {"CANCELLED"}
            return {"FINISHED"}

    class VFXMCP_OT_StopServer(bpy.types.Operator):
        bl_idname = "vfx_mcp.stop_server"
        bl_label = "Stop VFX MCP Bridge"

        def execute(self, context: Any) -> set[str]:
            srv = get_server()
            srv.stop()
            self.report({"INFO"}, "VFX MCP Bridge stopped")
            return {"FINISHED"}

    class VFXMCP_PT_Panel(bpy.types.Panel):
        bl_label = "VFX & Animation MCP"
        bl_idname = "VFXMCP_PT_panel"
        bl_space_type = "VIEW_3D"
        bl_region_type = "UI"
        bl_category = "VFX MCP"

        def draw(self, context: Any) -> None:
            layout = self.layout
            srv = get_server()
            layout.prop(context.scene, "vfx_mcp_port")
            if srv.is_running:
                layout.label(text=f"Status: Running (:{srv.port})", icon="PLAY")
                layout.label(text=f"Commands: {srv.commands_processed}")
                layout.label(text=f"Last: {srv.last_command}")
                layout.operator("vfx_mcp.stop_server", icon="PAUSE")
            else:
                layout.label(text="Status: Stopped", icon="CANCEL")
                layout.operator("vfx_mcp.start_server", icon="PLAY")

    _CLASSES = (VFXMCP_OT_StartServer, VFXMCP_OT_StopServer, VFXMCP_PT_Panel)

    def register() -> None:
        bpy.types.Scene.vfx_mcp_port = bpy.props.IntProperty(
            name="Port",
            default=9876,
            min=1024,
            max=65535,
        )
        for cls in _CLASSES:
            bpy.utils.register_class(cls)

    def unregister() -> None:
        srv = get_server()
        srv.stop()
        for cls in reversed(_CLASSES):
            bpy.utils.unregister_class(cls)
        del bpy.types.Scene.vfx_mcp_port
