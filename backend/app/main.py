import uuid
import asyncio
import logging
from contextlib import asynccontextmanager
from contextlib import suppress
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import get_settings
from app.infrastructure.kafka.producer_registry import ProducerRegistry
from app.infrastructure.kafka.consumer import AnalyticsConsumer
from app.services.snapshot import SnapshotService
from app.services.websocket_manager import WebSocketManager
from app.services.ingestion import IngestionService
from app.api import events, dashboard, health
from app.schemas.analytics import MetricUpdate, AudienceMembership, AlertEvent

# Structured JSON logging
from pythonjsonlogger import jsonlogger
handler = logging.StreamHandler()
formatter = jsonlogger.JsonFormatter('%(asctime)s %(levelname)s %(name)s %(message)s')
handler.setFormatter(formatter)
logging.basicConfig(level=logging.INFO, handlers=[handler])
logger = logging.getLogger(__name__)


SNAPSHOT_BROADCAST_INTERVAL_SECONDS = 10


async def consumer_callback(app: FastAPI, data: dict):
    snapshot_service: SnapshotService = app.state.snapshot_service

    msg_type = data.get("message_type")
    if not msg_type:
        return

    try:
        if msg_type == "METRIC_UPDATE":
            await snapshot_service.update_metric(MetricUpdate(**data))
        elif msg_type == "AUDIENCE_MEMBERSHIP":
            await snapshot_service.update_audience(AudienceMembership(**data))
        elif msg_type == "ALERT":
            await snapshot_service.update_alert(AlertEvent(**data))

        # The publisher coalesces all Kafka updates into one 10-second snapshot.
        app.state.snapshot_dirty.set()
    except Exception as e:
        logger.error(f"Error processing consumer callback: {e}")


async def snapshot_publisher(app: FastAPI):
    """Publish one coherent dashboard snapshot per interval."""
    snapshot_service: SnapshotService = app.state.snapshot_service
    ws_manager: WebSocketManager = app.state.websocket_manager

    while True:
        await asyncio.sleep(SNAPSHOT_BROADCAST_INTERVAL_SECONDS)
        if not app.state.snapshot_dirty.is_set():
            continue

        app.state.snapshot_dirty.clear()
        snapshot = await snapshot_service.get_snapshot()
        await ws_manager.broadcast(snapshot.model_dump(mode="json"))


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    startup_id = str(uuid.uuid4())[:8]

    # Initialize services
    producer_registry = ProducerRegistry(settings)
    await producer_registry.start()
    
    snapshot_service = SnapshotService()
    websocket_manager = WebSocketManager()
    ingestion_service = IngestionService(producer_registry)

    app.state.producer_registry = producer_registry
    app.state.snapshot_service = snapshot_service
    app.state.websocket_manager = websocket_manager
    app.state.ingestion_service = ingestion_service
    app.state.snapshot_dirty = asyncio.Event()

    # Initialize Consumer
    topics = [
        settings.kafka_topic_metrics_events,
        settings.kafka_topic_audience_events,
        settings.kafka_topic_alert_events
    ]
    
    consumer = AnalyticsConsumer(
        group_id_prefix="dashboard-gateway",
        topics=topics,
        bootstrap_servers=settings.kafka_bootstrap_servers,
        startup_id=startup_id
    )
    app.state.analytics_consumer = consumer

    async def callback_wrapper(data):
        await consumer_callback(app, data)

    consumer_task = asyncio.create_task(consumer.start(callback_wrapper))
    snapshot_broadcast_task = asyncio.create_task(snapshot_publisher(app))

    yield

    # Shutdown
    consumer_task.cancel()
    with suppress(asyncio.CancelledError):
        await consumer_task
    snapshot_broadcast_task.cancel()
    with suppress(asyncio.CancelledError):
        await snapshot_broadcast_task
    await consumer.stop()
    await producer_registry.stop()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router, prefix="/api/v1")
app.include_router(events.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")

# Single uvicorn worker note
# To run: uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1
