import asyncio
import json
import logging
from aiokafka import AIOKafkaProducer
from app.schemas.events import EnrichedEvent

logger = logging.getLogger(__name__)

class EventProducerAdapter:
    def __init__(self, name: str):
        self.name = name
        self.queue = asyncio.Queue()
        self.sent = 0
        self.confirmed = 0
        self.retried = 0
        self.failed = 0

class ProducerRegistry:
    def __init__(self, settings):
        self.settings = settings
        self.producer = None
        self.is_started = False
        self.adapters = {
            "web": EventProducerAdapter("WebEventProducer"),
            "mobile": EventProducerAdapter("MobileEventProducer"),
            "pos": EventProducerAdapter("PosEventProducer")
        }
        self.topic = settings.kafka_topic_customer_events
        self.dead_letter_topic = settings.kafka_topic_dead_letter_events

    async def start(self):
        self.producer = AIOKafkaProducer(
            bootstrap_servers=self.settings.kafka_bootstrap_servers,
            acks=self.settings.kafka_producer_acks,
            compression_type=self.settings.kafka_producer_compression,
            max_batch_size=16384,
            linger_ms=5,
            enable_idempotence=True,
            retry_backoff_ms=500
        )
        await self.producer.start()
        self.is_started = True
        logger.info("Kafka producer started")

    async def stop(self):
        if self.producer:
            await self.producer.stop()
            logger.info("Kafka producer stopped")
        self.is_started = False

    async def publish_event(self, enriched_event: EnrichedEvent, source: str):
        adapter = self.adapters.get(source)
        if not adapter:
            # Fallback for unknown sources
            adapter = self.adapters["web"]

        adapter.sent += 1
        
        event_dict = enriched_event.model_dump(mode="json")
        value_bytes = json.dumps(event_dict).encode('utf-8')
        key_bytes = enriched_event.user_id.encode('utf-8')

        retries = 0
        max_retries = self.settings.kafka_producer_max_retries

        while retries <= max_retries:
            try:
                await self.producer.send_and_wait(
                    topic=self.topic,
                    value=value_bytes,
                    key=key_bytes
                )
                adapter.confirmed += 1
                return True
            except Exception as e:
                retries += 1
                adapter.retried += 1
                logger.warning(f"Failed to publish event (attempt {retries}/{max_retries}): {e}")
                if retries <= max_retries:
                    await asyncio.sleep(0.5)

        adapter.failed += 1
        logger.error("Max retries reached; event was not confirmed by Kafka")
        return False

    def get_stats(self) -> dict:
        return {
            name: {
                "sent": adapter.sent,
                "confirmed": adapter.confirmed,
                "retried": adapter.retried,
                "failed": adapter.failed
            }
            for name, adapter in self.adapters.items()
        }
