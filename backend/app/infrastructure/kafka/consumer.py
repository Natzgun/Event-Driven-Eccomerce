import asyncio
import json
import logging
from aiokafka import AIOKafkaConsumer

logger = logging.getLogger(__name__)


class AnalyticsConsumer:
    def __init__(self, group_id_prefix: str, topics: list[str], bootstrap_servers: str, startup_id: str):
        self.group_id = f"{group_id_prefix}-{startup_id}"
        self.topics = topics
        self.bootstrap_servers = bootstrap_servers
        self.consumer: AIOKafkaConsumer | None = None
        self._running = False

    @property
    def is_running(self) -> bool:
        return self._running and self.consumer is not None

    async def start(self, callback):
        self.consumer = AIOKafkaConsumer(
            *self.topics,
            bootstrap_servers=self.bootstrap_servers,
            group_id=self.group_id,
            # The dashboard represents the current simulation, not historical replay.
            auto_offset_reset="latest",
            enable_auto_commit=False,
            # Raw bytes — we decode manually for better error isolation
            value_deserializer=None,
        )
        await self.consumer.start()
        self._running = True
        logger.info(
            "AnalyticsConsumer started",
            extra={"group": self.group_id, "topics": self.topics},
        )

        try:
            while self._running:
                result = await self.consumer.getmany(timeout_ms=500, max_records=200)
                if not result:
                    await asyncio.sleep(0)  # yield control
                    continue

                for _tp, messages in result.items():
                    for msg in messages:
                        if not msg.value:
                            continue
                        try:
                            data = json.loads(msg.value.decode("utf-8"))
                            await callback(data)
                        except json.JSONDecodeError as e:
                            logger.warning(f"Invalid JSON from analytics topic: {e} | raw={msg.value[:200]}")
                        except Exception as e:
                            logger.error(f"Callback error processing analytics message: {e}", exc_info=True)

                # Commit offsets after the whole batch is processed
                await self.consumer.commit()

        except asyncio.CancelledError:
            logger.info("AnalyticsConsumer task cancelled — shutting down")
        except Exception as e:
            logger.error(f"AnalyticsConsumer fatal error: {e}", exc_info=True)
        finally:
            was_running = self._running
            self._running = False
            if self.consumer and was_running:
                # Only stop here if stop() was not already called externally
                try:
                    await self.consumer.stop()
                except Exception:
                    pass

    async def stop(self):
        """Called externally during application shutdown."""
        self._running = False
        if self.consumer:
            try:
                await self.consumer.stop()
            except Exception:
                pass
            self.consumer = None
