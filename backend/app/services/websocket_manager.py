import asyncio

from dataclasses import dataclass, field
from typing import Any

from fastapi import WebSocket


@dataclass(eq=False)
class ClientConnection:
    websocket: WebSocket
    match_id: str

    queue: asyncio.Queue = field(
        default_factory=lambda: asyncio.Queue(maxsize=256)
    )

    last_seq: int = 0
    overflowed: bool = False


class ConnectionManager:

    def __init__(self):
        self.connections: dict[
            str, set[ClientConnection]
        ] = {}

    def register(
        self,
        websocket: WebSocket,
        match_id: str,
        since: int = 0,
    ) -> ClientConnection:

        connection = ClientConnection(
            websocket=websocket,
            match_id=match_id,
            last_seq=since,
        )

        self.connections.setdefault(
            match_id, set()
        ).add(connection)

        return connection

    def disconnect(
        self,
        connection: ClientConnection,
    ) -> None:

        clients = self.connections.get(
            connection.match_id
        )

        if clients is None:
            return

        clients.discard(connection)

        if not clients:
            self.connections.pop(
                connection.match_id, None
            )

    def broadcast(
        self,
        match_id: str,
        message: dict[str, Any],
    ) -> None:

        clients = self.connections.get(
            match_id, set()
        )

        for connection in tuple(clients):

            if connection.overflowed:
                continue

            try:
                connection.queue.put_nowait(message)

            except asyncio.QueueFull:
                connection.overflowed = True

    def connection_count(
        self,
        match_id: str,
    ) -> int:

        return len(
            self.connections.get(match_id, set())
        )


manager = ConnectionManager()