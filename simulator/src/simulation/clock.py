import asyncio
from datetime import datetime, timedelta
import time

class VirtualClock:
    def __init__(self, virtual_start: datetime, simulated_seconds_per_real_second: float):
        self.virtual_start = virtual_start
        self.scale = simulated_seconds_per_real_second
        self.real_start = time.time()

    def get_time(self) -> datetime:
        real_elapsed = time.time() - self.real_start
        virtual_elapsed = real_elapsed * self.scale
        return self.virtual_start + timedelta(seconds=virtual_elapsed)

    async def sleep_until(self, target_time: datetime):
        now = self.get_time()
        if target_time <= now:
            return
        
        virtual_seconds_to_wait = (target_time - now).total_seconds()
        real_seconds_to_wait = virtual_seconds_to_wait / self.scale
        
        if real_seconds_to_wait > 0:
            await asyncio.sleep(real_seconds_to_wait)
