import time
import asyncio

from src import log

class cache:
    def __init__(self, Log: log.log) -> None:
        self.Log = Log
        self.cache = {}
        self.timesleep: int = 60
        asyncio.create_task(self._unit())
    
    async def _unit(self) -> None:
        while True:
            now = time.monotonic()
            start_time = time.monotonic()
            for key, value in list(self.cache.items()):
                if value["TTL"]  <= now:
                    del self.cache[key]
            self.Log.write(f"Time for clear the cache : {time.monotonic() - start_time:.4f}s", "DEBUG")
            await asyncio.sleep(self.timesleep)
    
    def get(self, value):
        entry = self.cache.get(value, None)
        if entry:
            return entry["data"]
        else:
            return None
    
    def set(self, entry, value, TTL: float|int) -> None:
        self.cache[entry] = {"TTL": time.monotonic() + TTL, "data": value}