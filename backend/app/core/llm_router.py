import time
from typing import Optional, Dict, Any, AsyncGenerator
import httpx
from openai import AsyncOpenAI
from app.config import get_settings
from app.models import LLMConfig

settings = get_settings()


class LLMClient:
    def __init__(self, config: LLMConfig):
        self.config = config
        self.client = AsyncOpenAI(
            base_url=config.base_url,
            api_key=config.api_key or "no-key",
            timeout=httpx.Timeout(300.0, connect=30.0),
        )

    async def chat(
        self,
        messages: list,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        stream: bool = False,
    ) -> str:
        response = await self.client.chat.completions.create(
            model=self.config.model_name,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
        )
        if stream:
            full_content = ""
            async for chunk in response:
                if chunk.choices and chunk.choices[0].delta.content:
                    full_content += chunk.choices[0].delta.content
            return full_content
        return response.choices[0].message.content or ""

    async def test_connection(self) -> Dict[str, Any]:
        start = time.time()
        try:
            response = await self.client.chat.completions.create(
                model=self.config.model_name,
                messages=[{"role": "user", "content": "Hello"}],
                max_tokens=10,
            )
            latency = (time.time() - start) * 1000
            return {
                "success": True,
                "latency_ms": round(latency, 2),
                "model_info": response.model,
            }
        except Exception as e:
            return {
                "success": False,
                "latency_ms": round((time.time() - start) * 1000, 2),
                "model_info": str(e),
            }


class LLMRouter:
    def __init__(self):
        self.clients: Dict[str, LLMClient] = {}

    def register(self, config: LLMConfig):
        self.clients[str(config.id)] = LLMClient(config)

    def get_client(self, config_id: str) -> LLMClient:
        if config_id not in self.clients:
            raise ValueError(f"LLM config {config_id} not found")
        return self.clients[config_id]

    async def get_by_rank(self, rank: str, session=None) -> LLMClient:
        from sqlalchemy import select
        from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker

        if session is not None:
            result = await session.execute(
                select(LLMConfig).where(
                    LLMConfig.rank == rank,
                    LLMConfig.is_active == True
                ).order_by(LLMConfig.is_default.desc())
            )
            config = result.scalar_one_or_none()
            if not config:
                return self._get_fallback_client(rank)
            if str(config.id) not in self.clients:
                self.register(config)
            return self.clients[str(config.id)]

        # No session provided — create a fresh engine bound to the current loop
        # (needed in Celery workers where the module-level engine is on a different loop)
        engine = create_async_engine(settings.database_url)
        AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with AsyncSessionLocal() as session:
                result = await session.execute(
                    select(LLMConfig).where(
                        LLMConfig.rank == rank,
                        LLMConfig.is_active == True
                    ).order_by(LLMConfig.is_default.desc())
                )
                config = result.scalar_one_or_none()
                if not config:
                    return self._get_fallback_client(rank)
                if str(config.id) not in self.clients:
                    self.register(config)
                return self.clients[str(config.id)]
        finally:
            await engine.dispose()

    def _get_fallback_client(self, rank: str) -> LLMClient:
        if rank == "high":
            config = LLMConfig(
                id="fallback-high",
                name="Fallback High",
                provider_type="openai",
                base_url=settings.default_high_llm_url,
                api_key=settings.default_high_llm_key,
                model_name=settings.default_high_llm_model,
                rank="high",
            )
        elif rank == "medium":
            config = LLMConfig(
                id="fallback-medium",
                name="Fallback Medium",
                provider_type="openai",
                base_url=settings.default_medium_llm_url,
                api_key=settings.default_medium_llm_key,
                model_name=settings.default_medium_llm_model,
                rank="medium",
            )
        else:
            config = LLMConfig(
                id="fallback-low",
                name="Fallback Low",
                provider_type="openai",
                base_url=settings.default_low_llm_url,
                api_key=settings.default_low_llm_key,
                model_name=settings.default_low_llm_model,
                rank="low",
            )
        return LLMClient(config)


llm_router = LLMRouter()
