from fastapi import APIRouter, Request, WebSocket, WebSocketDisconnect
from app.schemas.analytics import DashboardSnapshot

router = APIRouter(tags=["dashboard"])


@router.get("/dashboard/snapshot", response_model=DashboardSnapshot)
async def get_snapshot(request: Request):
    snapshot_service = request.app.state.snapshot_service
    return await snapshot_service.get_snapshot()


@router.websocket("/ws/dashboard")
async def websocket_dashboard(websocket: WebSocket):
    """
    WebSocket endpoint for real-time dashboard updates.
    - Sends current snapshot immediately on connect.
    - Receives complete replacement snapshots after every analytical update.
    - Handles disconnections and slow clients gracefully.
    """
    ws_manager = websocket.app.state.websocket_manager
    snapshot_service = websocket.app.state.snapshot_service

    await ws_manager.connect(websocket)
    current_snapshot = await snapshot_service.get_snapshot()
    await ws_manager.send_snapshot(websocket, current_snapshot)

    try:
        # Keep the connection alive. We use receive_bytes instead of receive_text
        # so we handle both text ping frames and binary keepalives without blocking.
        # Any message from the client is accepted and discarded (ping/pong).
        while True:
            await websocket.receive()
    except WebSocketDisconnect:
        pass
    except Exception:
        pass
    finally:
        await ws_manager.disconnect(websocket)
