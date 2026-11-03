from __future__ import annotations

from collections.abc import AsyncGenerator
from typing import Any

from fastapi import Request
from redis.asyncio import Redis

from forge_runtime.provider import Provider


class RedisServiceProvider(Provider):
    """Bind Redis client factory and FastAPI dependency.

    Config:
      url: str | Callable[[], str]
      client_kwargs: dict
      attach_to_app_state: bool (default True) — store on fastapi.state.redis
      bind_name: str (default "redis_factory")
      dependency_bind_name: str (default "get_redis")
    """

    provider_key = "redis"

    def register(self) -> None:
        url = self.config.get("url")
        if callable(url):
            url = url()
        if not url:
            raise ValueError("RedisServiceProvider requires config['url']")

        client_kwargs: dict[str, Any] = {"decode_responses": True}
        client_kwargs.update(self.config.get("client_kwargs") or {})
        bind_name = self.config.get("bind_name", "redis_factory")
        dep_bind = self.config.get("dependency_bind_name", "get_redis")
        attach = bool(self.config.get("attach_to_app_state", True))

        def create_redis() -> Redis:
            return Redis.from_url(str(url), **client_kwargs)

        self.app.bind(bind_name, create_redis)

        async def get_redis(request: Request) -> AsyncGenerator[Redis, None]:
            if attach and hasattr(request.app.state, "redis"):
                yield request.app.state.redis
            else:
                client = create_redis()
                try:
                    yield client
                finally:
                    await client.aclose()

        self.app.bind(dep_bind, get_redis)
        self.app.bind("redis_url", str(url))

        if attach:

            async def _startup(app: Any) -> None:
                app.state.redis = create_redis()

            async def _shutdown(app: Any) -> None:
                redis = getattr(app.state, "redis", None)
                if redis is not None:
                    await redis.aclose()

            # Prefer lifespan hooks registered via FastAPIServiceProvider config;
            # also attach classic events if fastapi already exists.
            if self.app.bound("fastapi"):
                fastapi = self.app.make("fastapi")
                fastapi.add_event_handler("startup", lambda: _startup(fastapi))
                fastapi.add_event_handler("shutdown", lambda: _shutdown(fastapi))
