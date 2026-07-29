import asyncio
import httpx
import logging
import json
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class ApiClient:
    def __init__(self, base_url: str = "http://localhost:8000", batch_size: int = 50, flush_interval_sec: float = 1.0):
        self.base_url = base_url
        self.batch_size = batch_size
        self.flush_interval_sec = flush_interval_sec
        self.queue: asyncio.Queue = asyncio.Queue()
        self.worker_task: asyncio.Task | None = None
        self.client = httpx.AsyncClient(base_url=self.base_url, timeout=10.0)
        self.running = False

    def start(self):
        self.running = True
        self.worker_task = asyncio.create_task(self._worker())

    async def stop(self):
        self.running = False
        if self.worker_task:
            await self.worker_task
        await self.client.aclose()

    def enqueue_event(self, event: Dict[str, Any]):
        self.queue.put_nowait(event)

    async def _worker(self):
        batch: List[Dict[str, Any]] = []
        
        while self.running or not self.queue.empty():
            try:
                # Wait for next event or flush interval timeout
                event = await asyncio.wait_for(self.queue.get(), timeout=self.flush_interval_sec)
                batch.append(event)
                self.queue.task_done()
            except asyncio.TimeoutError:
                pass # Timeout, flush if we have anything
            except asyncio.CancelledError:
                break
                
            if len(batch) >= self.batch_size or (not self.queue.empty() == False and len(batch) > 0 and self.running == False):
                await self._flush(batch)
                batch = []
                
        # Final flush
        if batch:
            await self._flush(batch)

    async def _flush(self, batch: List[Dict[str, Any]]):
        if not batch:
            return
            
        try:
            payload = {"events": batch}
            response = await self.client.post("/api/v1/events/batch", json=payload)
            if response.status_code == 202:
                sample = json.dumps(batch[0], indent=2)
                logger.info(f"Successfully sent batch of {len(batch)} events. Sample event:\n{sample}")
            else:
                logger.error(f"Failed to send batch, status: {response.status_code}, error: {response.text}")
        except Exception as e:
            logger.error(f"Error sending batch to {self.base_url}: {e}")
            # If backend is completely down we just log it and drop to simulate fault tolerance
