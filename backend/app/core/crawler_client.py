import asyncio
import httpx
from typing import Optional, Dict, Any
from app.config import get_settings

settings = get_settings()


class Crawl4AIClient:
    def __init__(self, base_url: str = None):
        self.base_url = base_url or settings.crawl4ai_url
        self.client = httpx.AsyncClient(timeout=httpx.Timeout(300.0, connect=30.0))

    async def crawl(
        self,
        url: str,
        js_code: Optional[str] = None,
        screenshot: bool = False,
        priority: int = 10,
    ) -> Dict[str, Any]:
        payload = {
            "urls": [url],
            "priority": priority,
            "screenshot": screenshot,
        }
        if js_code:
            payload["js_code"] = js_code

        response = await self.client.post(
            f"{self.base_url}/crawl",
            json=payload,
        )
        response.raise_for_status()
        data = response.json()

        if "task_id" in data:
            return await self._poll_task(data["task_id"])

        return data

    async def _poll_task(self, task_id: str, max_retries: int = 60) -> Dict[str, Any]:
        for _ in range(max_retries):
            response = await self.client.get(f"{self.base_url}/task/{task_id}")
            data = response.json()
            if data.get("status") in ["completed", "failed"]:
                return data
            await asyncio.sleep(2)
        return {"status": "timeout", "task_id": task_id}

    async def deep_crawl(
        self,
        url: str,
        max_depth: int = 2,
        max_pages: int = 10,
        strategy: str = "bfs",
    ) -> Dict[str, Any]:
        payload = {
            "urls": [url],
            "max_depth": max_depth,
            "max_pages": max_pages,
            "strategy": strategy,
        }
        response = await self.client.post(
            f"{self.base_url}/crawl",
            json=payload,
        )
        response.raise_for_status()
        return response.json()

    async def health(self) -> Dict[str, Any]:
        response = await self.client.get(f"{self.base_url}/health")
        return response.json()
