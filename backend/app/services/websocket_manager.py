import asyncio
import logging
from fastapi import WebSocket
from app.schemas.analytics import DashboardSnapshot

logger = logging.getLogger(__name__)

class WebSocketManager:
    def __init__(self):
        self.active_connections: set[WebSocket] = set()
        self._lock = asyncio.Lock()

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        async with self._lock:
            self.active_connections.add(websocket)

    async def send_snapshot(self, websocket: WebSocket, snapshot: DashboardSnapshot):
        try:
            await asyncio.wait_for(
                websocket.send_json(snapshot.model_dump(mode="json")), timeout=2.0
            )
        except Exception as e:
            logger.error(f"Failed to send initial snapshot: {e}")
            await self.disconnect(websocket)

    async def disconnect(self, websocket: WebSocket):
        async with self._lock:
            if websocket in self.active_connections:
                self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        async with self._lock:
            connections = list(self.active_connections)
            
        async def send(connection):
            try:
                await asyncio.wait_for(connection.send_json(message), timeout=1.0)
                return None
            except Exception as e:
                logger.warning(f"Failed to send message to websocket, removing: {e}")
                return connection

        results = await asyncio.gather(*(send(connection) for connection in connections))
        dead_connections = {connection for connection in results if connection is not None}
                
        if dead_connections:
            async with self._lock:
                for c in dead_connections:
                    if c in self.active_connections:
                        self.active_connections.remove(c)

    def get_connection_count(self) -> int:
        return len(self.active_connections)
