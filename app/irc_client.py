"""Minimal asyncio IRC transport and DCC SEND receiver primitives."""

from __future__ import annotations

import asyncio
import os
import shlex
import socket
from pathlib import Path
from typing import AsyncIterator


class IRCClient:
    def __init__(
        self,
        host: str,
        port: int = 6667,
        nick: str = "xdcc-bridge",
    ) -> None:
        self.host = host
        self.port = port
        self.nick = nick
        self.reader: asyncio.StreamReader | None = None
        self.writer: asyncio.StreamWriter | None = None

    async def connect(self) -> None:
        self.reader, self.writer = await asyncio.open_connection(self.host, self.port)
        await self.send_raw(f"NICK {self.nick}")
        await self.send_raw(f"USER {self.nick} 0 * :XDCC Bridge")

    async def send_raw(self, line: str) -> None:
        if self.writer is None:
            raise RuntimeError("IRC connection is not open")
        self.writer.write(f"{line}\r\n".encode("utf-8"))
        await self.writer.drain()

    async def send_privmsg(self, target: str, message: str) -> None:
        await self.send_raw(f"PRIVMSG {target} :{message}")

    async def messages(self) -> AsyncIterator[str]:
        if self.reader is None:
            raise RuntimeError("IRC connection is not open")
        while line := await self.reader.readline():
            message = line.decode("utf-8", errors="replace").rstrip("\r\n")
            if message.startswith("PING "):
                await self.send_raw(f"PONG {message[5:]}")
            yield message

    async def receive_dcc(
        self,
        host: str,
        port: int,
        destination: Path,
        *,
        expected_size: int | None = None,
    ) -> None:
        """Receive a passive DCC SEND stream and acknowledge bytes as they arrive."""
        destination.parent.mkdir(parents=True, exist_ok=True)
        reader, writer = await asyncio.open_connection(host, port)
        received = 0
        try:
            with destination.open("wb") as output:
                while expected_size is None or received < expected_size:
                    chunk = await reader.read(
                        65536 if expected_size is None else min(65536, expected_size - received)
                    )
                    if not chunk:
                        break
                    output.write(chunk)
                    received += len(chunk)
                    writer.write((received & 0xFFFFFFFF).to_bytes(4, "big"))
                    await writer.drain()
            if expected_size is not None and received != expected_size:
                raise EOFError(f"DCC transfer ended at {received} of {expected_size} bytes")
        finally:
            writer.close()
            await writer.wait_closed()

    async def close(self) -> None:
        if self.writer is not None:
            self.writer.close()
            await self.writer.wait_closed()
            self.writer = None
            self.reader = None


def parse_dcc_send(message: str) -> tuple[str, str, int, int] | None:
    """Extract (nick, filename, IPv4 address, port) from a CTCP DCC SEND offer."""
    if " PRIVMSG " not in message or "\x01DCC SEND " not in message:
        return None
    prefix, _, payload = message.partition(" PRIVMSG ")
    nick = prefix.removeprefix(":").split("!", 1)[0]
    offer = payload.split("\x01DCC SEND ", 1)[1].split("\x01", 1)[0]
    try:
        parts = shlex.split(offer)
        if len(parts) < 3:
            return None
        filename, raw_ip, raw_port = parts[:3]
        ip = socket.inet_ntoa(int(raw_ip).to_bytes(4, "big"))
        port = int(raw_port)
        size = int(parts[3]) if len(parts) > 3 else 0
        if not 0 < port < 65536 or size < 0:
            return None
        return nick, os.path.basename(filename), ip, port
    except (ValueError, OverflowError):
        return None
