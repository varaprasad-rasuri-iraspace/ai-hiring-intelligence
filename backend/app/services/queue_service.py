"""Minimal Upstash REST queue wrapper."""

import logging
import urllib.parse
import httpx
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class QueueError(Exception):
    pass


class QueueService:
    def __init__(self):
        self.base_url = (settings.upstash_redis_rest_url or "").rstrip("/")
        self.token = settings.upstash_redis_rest_token or ""
        self.timeout = 15.0

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json",
        }

    def _require_config(self) -> None:
        if not self.base_url or not self.token:
            raise QueueError("Upstash Redis REST is not configured.")

    async def lpush(self, key: str, value: str) -> None:
        self._require_config()
        encoded = urllib.parse.quote(value, safe="")
        url = f"{self.base_url}/lpush/{key}/{encoded}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, headers=self._headers())
            if response.status_code >= 400:
                logger.error("Queue lpush failed: %s", response.text)
                raise QueueError("Failed to enqueue task.")

    async def rpop(self, key: str) -> str | None:
        self._require_config()
        url = f"{self.base_url}/rpop/{key}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, headers=self._headers())
            if response.status_code >= 400:
                logger.error("Queue rpop failed: %s", response.text)
                raise QueueError("Failed to pop task.")

            data = response.json()
            result = data.get("result")
            if result is None:
                return None
            return str(result)

    async def llen(self, key: str) -> int:
        self._require_config()
        url = f"{self.base_url}/llen/{key}"
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            response = await client.get(url, headers=self._headers())
            if response.status_code >= 400:
                logger.error("Queue llen failed: %s", response.text)
                raise QueueError("Failed to read queue length.")

            data = response.json()
            result = data.get("result", 0)
            try:
                return int(result)
            except (TypeError, ValueError):
                raise QueueError("Invalid queue length response.")
