from fastapi import APIRouter, Request

router = APIRouter(tags=["health"])


@router.get("/health/live")
async def live():
    """Liveness: process is running."""
    return {"status": "ok"}


@router.get("/health/ready")
async def ready(request: Request):
    """
    Readiness: Kafka producer and consumer are connected.
    Returns 200 if ready, 503 if not.
    """
    from fastapi.responses import JSONResponse

    producer_registry = request.app.state.producer_registry
    consumer = request.app.state.analytics_consumer
    kafka_ok = producer_registry.is_started and consumer.is_running

    stats = producer_registry.get_stats()
    snapshot = await request.app.state.snapshot_service.get_snapshot()

    payload = {
        "status": "ready" if kafka_ok else "degraded",
        "kafka": kafka_ok,
        "producer_stats": stats,
        "dashboard_data": snapshot.data_status,
        "virtual_time": snapshot.virtual_time.isoformat() if snapshot.virtual_time else None,
    }
    status_code = 200 if kafka_ok else 503
    return JSONResponse(content=payload, status_code=status_code)
