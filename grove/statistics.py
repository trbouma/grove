"""Hourly storage inventory, independent of traffic to the statistics page."""

import asyncio
import logging
import sqlite3
import time

from grove.store import BlobStore, StorageSummary

INTERVAL = 3600
logger = logging.getLogger(__name__)


class StatisticsWorker:
    def __init__(self, store: BlobStore) -> None:
        self.store = store
        self.snapshot: StorageSummary | None = None
        self.stopping = asyncio.Event()

    def remaining(self) -> float:
        if self.snapshot is None:
            return 0
        age = time.time() - self.snapshot.collected.timestamp()
        return INTERVAL - age if age >= 0 else 0

    @property
    def overdue(self) -> bool:
        return self.snapshot is not None and self.remaining() <= 0

    async def refresh(self) -> float:
        """Return the delay until the next check, including after a restart."""
        try:
            if self.snapshot is None:
                self.snapshot = await asyncio.to_thread(self.store.read_summary)
            if self.remaining() <= 0:
                self.snapshot = await asyncio.to_thread(self.store.collect_summary)
            return max(1, self.remaining())
        except sqlite3.Error:
            logger.warning("Storage statistics unavailable. Retaining last summary.")
            return INTERVAL

    async def run(self) -> None:
        while not self.stopping.is_set():
            delay = await self.refresh()
            try:
                await asyncio.wait_for(self.stopping.wait(), timeout=delay)
            except TimeoutError:
                pass
