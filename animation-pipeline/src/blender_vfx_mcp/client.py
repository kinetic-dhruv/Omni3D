"""TCP JSON-RPC client for communicating with the Blender VFX & Animation MCP Addon."""

from __future__ import annotations

import json
import os
import socket
import struct
from typing import Any


HEADER_STRUCT = struct.Struct("!I")
MAX_MESSAGE_BYTES = 32 * 1024 * 1024


class BlenderBridgeError(RuntimeError):
    """Raised when the Blender bridge cannot be reached or returns an execution error."""


class BlenderBridgeClient:
    """Length-prefixed TCP JSON-RPC client for the Blender addon."""

    def __init__(
        self,
        host: str | None = None,
        port: int | None = None,
        timeout: float = 120.0,
        dry_run: bool | None = None,
    ) -> None:
        self.host = host or os.environ.get("BLENDER_MCP_HOST", "127.0.0.1")
        self.port = int(port or os.environ.get("BLENDER_MCP_PORT", "9876"))
        self.timeout = timeout
        if dry_run is None:
            self.dry_run = os.environ.get("BLENDER_MCP_DRY_RUN", "0") in ("1", "true", "TRUE", "yes")
        else:
            self.dry_run = dry_run

    def send_command(self, command: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        """Send a command to Blender and return the `result` payload."""
        payload = {"command": command, "params": params or {}}
        if self.dry_run:
            return {
                "dry_run": True,
                "command": command,
                "params": payload["params"],
            }

        try:
            with socket.create_connection((self.host, self.port), timeout=self.timeout) as sock:
                sock.settimeout(self.timeout)
                self._send_framed(sock, payload)
                response = self._recv_framed(sock)
        except OSError as exc:
            raise BlenderBridgeError(
                f"Cannot connect to Blender VFX MCP Bridge at {self.host}:{self.port}. "
                "Open Blender, enable 'Blender VFX & Animation MCP Bridge', and click "
                "'Start VFX MCP Bridge' in the 3D Viewport sidebar (VFX MCP tab)."
            ) from exc

        if response is None:
            raise BlenderBridgeError("Blender closed the connection before sending a response.")
        if response.get("status") != "ok":
            err = response.get("error", "Unknown Blender error")
            tb = response.get("traceback")
            detail = f"{err}\n{tb}" if tb else err
            raise BlenderBridgeError(f"Blender command '{command}' failed: {detail}")
        return response.get("result", {})

    @staticmethod
    def _send_framed(sock: socket.socket, payload: dict[str, Any]) -> None:
        raw = json.dumps(payload, default=str).encode("utf-8")
        sock.sendall(HEADER_STRUCT.pack(len(raw)) + raw)

    @staticmethod
    def _recv_framed(sock: socket.socket) -> dict[str, Any] | None:
        header = BlenderBridgeClient._recv_exact(sock, HEADER_STRUCT.size)
        if not header:
            return None
        (length,) = HEADER_STRUCT.unpack(header)
        if length <= 0 or length > MAX_MESSAGE_BYTES:
            raise BlenderBridgeError(f"Invalid frame length from Blender: {length}")
        body = BlenderBridgeClient._recv_exact(sock, length)
        if not body:
            return None
        return json.loads(body.decode("utf-8"))

    @staticmethod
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
